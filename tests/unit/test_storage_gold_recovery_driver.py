"""T517 offline production dispatcher/write-lock tests; no live sockets/accounts."""
import _paths
import asyncio
import base64
import contextlib
from copy import deepcopy
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

import test_standalone
import test_pet_summon_session as fixture
from test_storage_item_session import packet

SPEC = importlib.util.spec_from_file_location('storage_gold_recovery_probe',
    _paths.ROOT/'tests/browser/test_storage_gold_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
ordinary = probe.ordinary
BE = bytes.fromhex('be8c230000')
F8 = b'\xf8\x0b\x01'+struct.pack('<I',4199999900)


def catalog(stored=4200000000):
    return bytes.fromhex('f809003c003c00')+struct.pack('<I',stored)


class BoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone,'StandaloneBridge',probe.Probe):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        guard = patch.object(socket,'socket',side_effect=AssertionError('Network forbidden'))
        guard.start(); self.addCleanup(guard.stop)
        self.b._selected_character = deepcopy(probe.IDENTITY)
        self.b.client.character.update(**probe.IDENTITY,type=0)
        self.b.world['player'].update(name=probe.IDENTITY['name'],type=0,gold=9000)
        self.b.world['map'] = '057'
        self.b.world['inventory'] = dict(pocket={'2':ordinary(2,10)},equipment={})
        self.b.world['entities'] = {'5:7':dict(key='5:7',id=7,kind=5,resource=84,cell=[72,82])}
        self.b.latest[0].update(cell=[75,91],target=[75,91],position_valid=True,position_requires_resync=False)
        self.b.motion_proof = True
        self.b.width = self.b.height = 256
        self.b.flags = bytes(65536)
        self.b.world['map_collision'] = dict(status='active',epoch=self.b.epoch,map='057',width=256,height=256,
            flags_b64=base64.b64encode(self.b.flags).decode())
        self.b.reset_owner_pet_entry(); self.b.reset_starter_reward_entry(); self.b.reset_storage_entry()
        self.b.gold_context = (self.b.epoch,self.b.client,self.b.world)
        self.b.client.zone.trace = self.b.trace
        self.b.install_send_guard(self.b.client)
        self.b.zone_sends.clear(); self.frames.clear()
        self.b.desired = True
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog())
        f = self.b.storage_session_view()
        self.obj = dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],
            generation=f['generation'],revision=f['state']['revision'],direction='withdraw',amount=100,
            expected_gold=9000,expected_stored_gold=4200000000)

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self,body):
        await self.b.on_packet(body,200+self.b.skill_rx_seq)

    async def send(self):
        self.b.arm(self.obj)
        result = await self.b.api_post('/api/storage/gold',self.obj)
        self.assertEqual(result['status'],'pending')
        self.assertEqual(self.b.f7_writes,dict(open=1,withdraw=1))
        return result

    async def cut(self):
        await self.send()
        with self.assertRaises(ConnectionResetError): await self.receive(BE)
        self.assertIsNotNone(self.b.cut)

    def install_full_assets(self):
        reference,_ = probe.baseline()
        self.b.world.update(deepcopy(reference))
        self.b.world['combat'] = {'target':None}
        self.b.world['pickup_pending'] = {}
        self.b.ready = self.b.loaded = True
        self.b.phase = 'online'; self.b.seen.update({0x66,0x68})
        self.b.entry_packets = [dict(opcode=op,epoch=self.b.epoch) for op in [0x66,*([0x67]*6),0x68]]
        self.b.asset_reference = deepcopy(reference)
        probe.verify_assets(self.b,reference)

    async def test_full_assets_frozen_across_production_BE_cut(self):
        self.install_full_assets()
        await self.cut()
        probe.verify_assets(self.b,self.b.asset_reference,withdrawn=True)
        self.assertEqual(len(self.b.cut['inventory']['pocket']),12)
        self.assertEqual(self.b.cut['public']['pets'],self.b.asset_reference['pets'])
        self.assertEqual(self.b.cut['storage']['state']['catalog'],probe.CATALOG)

    async def test_actual_BE_reducer_then_raise_blocks_buffered_F80B(self):
        await self.send()
        previous = self.b.skill_rx_seq
        dispatched = []
        async def buffered():
            for body in (BE,F8):
                dispatched.append(body[0]); await self.receive(body)
        with self.assertRaises(ConnectionResetError): await buffered()
        self.assertEqual(dispatched,[0xbe]); self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['player']['gold'],9100)
        self.assertEqual(self.b.storage_state.catalog,probe.CATALOG)
        cut = self.b.cut; op = cut['operation']
        self.assertEqual((op['status'],op['gold_observed'],op['stored_gold_observed']),('pending',True,False))
        self.assertEqual(cut['receive_sequence'],previous+1)
        self.assertEqual(cut['write_barrier'],previous)
        self.assertEqual(cut['body_hex'],BE.hex())
        self.assertEqual(self.b.f7_writes,self.b.f7_sends); self.assertEqual(len(self.frames),2)

    async def test_non_target_raw_pet_change_before_BE_seals(self):
        self.install_full_assets(); await self.send()
        self.b.world['pets']['1:0']['generation'] += 1
        with self.assertRaises(probe.BoundaryError): await self.receive(BE)
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_F80B_first_stops_without_replay(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(F8)
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired); self.assertTrue(self.aborted)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_gold(self.obj)
        self.assertEqual(len(self.frames),2)

    async def test_missed_cut_already_confirmed_is_failed_experiment(self):
        await self.send()
        await probe.base.StandaloneBridge.on_packet(self.b,F8,201)
        with self.assertRaises(probe.BoundaryError): await self.receive(BE)
        self.assertEqual(self.b.storage_gold_operation_view()['status'],'confirmed')
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_shared_refusal_conflicts_and_never_authorizes_cut(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xf8\x05\x04')
        receipt = self.b.storage_gold_operation_view()
        self.assertEqual(receipt['status'],'conflict'); self.assertEqual(receipt['raw_result'],4)
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)
        self.assertIsNone(self.b.storage_operation_view())

    async def test_wrong_balance_conflicts(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xbe'+struct.pack('<I',9099))
        self.assertEqual(self.b.storage_gold_operation_view()['status'],'conflict')
        self.assertIsNone(self.b.cut)

    async def test_no_change_BE_is_not_evidence_and_timeout_stops(self):
        await self.send()
        await self.receive(b'\xbe'+struct.pack('<I',9000))
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.b.storage_gold_operation_view()['gold_observed'])
        async def immediate(_): pass
        with patch('storage_gold_session.asyncio.sleep',immediate): await self.timers.pop()
        self.assertEqual(self.b.storage_gold_operation_view()['status'],'unconfirmed')
        self.assertFalse(self.b.desired)

    async def test_stale_sequence_cannot_authorize_cut(self):
        await self.send()
        previous = self.b.skill_rx_seq
        self.b.skill_rx_seq = previous-1
        with self.assertRaises(probe.BoundaryError): await self.receive(BE)
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_stale_zone_does_not_abort_replacement(self):
        await self.send()
        old = self.b.client.zone
        self.b.client.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=lambda:self.fail('Replacement aborted'))))
        with self.assertRaises(probe.BoundaryError): await self.receive(BE)
        self.assertFalse(self.aborted); self.b.client.zone = old

    async def test_attempt_consumed_before_first_await_validation_failure(self):
        self.b.arm(self.obj); self.b.world['player']['gold'] = 9001
        with self.assertRaises(ValueError): await self.b.transfer_storage_gold(self.obj)
        self.b.world['player']['gold'] = 9000
        with self.assertRaises(AssertionError): await self.b.transfer_storage_gold(self.obj)
        with self.assertRaises(AssertionError): self.b.arm(self.obj)
        self.assertEqual(self.b.f7_writes['withdraw'],0)

    async def test_write_lock_guard_rechecks_preimage(self):
        self.b.arm(self.obj)
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.b.transfer_storage_gold(self.obj))
        for _ in range(10):
            await asyncio.sleep(0)
            if self.b.storage_gold_pending: break
        self.b.world['player']['gold'] = 9001
        lock.release(); await task
        self.assertEqual(self.b.f7_writes['withdraw'],0)
        self.assertFalse(self.b.desired)

    async def test_cancelled_drain_consumes_only_write_budget(self):
        entered = asyncio.Event()
        async def block(): entered.set(); await asyncio.Event().wait()
        self.drain_hook = block
        self.b.arm(self.obj)
        task = asyncio.create_task(self.b.transfer_storage_gold(self.obj))
        await asyncio.wait_for(entered.wait(),1); task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(self.b.f7_writes['withdraw'],1)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_gold(self.obj)
        self.assertEqual(len(self.frames),2)

    async def test_guard_blocks_extra_economy_details_moves_second_withdraw(self):
        for payload in (bytes.fromhex('f7070a0164000000'),bytes.fromhex('f7070a0265000000'),
                        bytes.fromhex('f7070101'),b'\x72',bytes.fromhex('f7070403000200')):
            with self.assertRaises(AssertionError): await self.b.client.send_guarded(payload,lambda:True)
        await self.send()
        with self.assertRaises(AssertionError): await self.b.client.send_guarded(bytes.fromhex('f7070a0264000000'),lambda:True)
        self.assertEqual(self.b.f7_writes['withdraw'],1)

    async def test_checkpoint_failure_disables_recovery_and_aborts_owned(self):
        await self.send()
        self.b.checkpoint = lambda:(_ for _ in ()).throw(OSError('synthetic disk'))
        with self.assertRaises(OSError): await self.receive(BE)
        self.assertTrue(self.aborted); self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)

    async def test_fresh68_catalog_and_old_timers_never_backfill_prior_receipt(self):
        self.install_full_assets(); await self.cut()
        inventory = deepcopy(self.b.world['inventory'])
        old = self.b.storage_gold_pending
        self.b.set_phase('reconnecting')
        self.b.epoch += 1; self.b.entry_generation += 1
        self.b.world = deepcopy(self.b.world)
        self.b.reset_skill_entry(); self.b.reset_skill_effect_entry()
        self.b.reset_shop_entry(); self.b.reset_shop_purchase_entry(); self.b.reset_storage_entry()
        self.b.reset_owner_pet_entry(); self.b.reset_pet_summon_entry(); self.b.reset_pet_revive_entry(); self.b.reset_pet_synthesis_entry()
        self.b.reset_starter_reward_entry()
        self.b.gold_context = (self.b.epoch,self.b.client,self.b.world)
        self.b.ready = True; self.b.phase = 'online'
        self.b.world['map_collision'].update(epoch=self.b.epoch,status='active')
        rows = inventory['pocket']
        body = bytes((0x68,len(rows)))+b''.join(bytes((r['slot'],))+packet(r,'pocket')[3:] for r in rows.values())+b'\x00'
        await self.receive(body); probe.verify_history(self.b)
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog(4199999900)); probe.verify_history(self.b)
        self.assertEqual(self.b.world['inventory'],inventory)
        self.assertEqual(self.b.storage_state.catalog,probe.AFTER_CATALOG)
        self.assertEqual(self.b.world['player']['gold'],9100)
        async def immediate(_): pass
        self.aborted = False
        timers,self.timers = self.timers,[]
        with patch('storage_gold_session.asyncio.sleep',immediate):
            for timer in timers: await timer
        self.b._recover_storage(old['context'],old)
        probe.verify_history(self.b); self.assertFalse(self.aborted)
        self.assertEqual(self.b.f7_writes,dict(open=2,withdraw=1)); self.assertEqual(len(self.frames),3)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_gold(self.obj)

    async def test_uncontrolled_and_second_recovery_are_terminal(self):
        await self.send(); self.b.set_phase('reconnecting',reason='EOFError')
        self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)

    async def test_cut_authorizes_exactly_one_reentry(self):
        await self.cut(); self.b.set_phase('reconnecting')
        self.assertTrue(self.b.desired)
        self.b.epoch += 1; self.b.set_phase('reconnecting')
        self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)

    async def test_all_four_old_UUIDs_wrong_direction_amount_refused(self):
        for change in [*(dict(request_id=rid) for rid in probe.OLD_IDS),dict(direction='deposit'),dict(amount=101)]:
            with self.assertRaises(AssertionError): self.b.arm(self.obj|change)
        self.assertFalse(self.b.attempted)

    async def test_missing_npc_is_bounded_without_extra_reads(self):
        self.b.world['entities'].clear()
        with self.assertRaises(TimeoutError): await probe.read_store(self.b,.01)
        self.assertEqual(self.b.read_attempts,dict(open=1))


class OfflineTests(unittest.IsolatedAsyncioTestCase):
    async def test_help_digest_bad_args_never_construct_registry_or_network(self):
        with patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
             patch.object(probe,'persistent_epoch',side_effect=AssertionError('Registry forbidden')), \
             patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit): probe.parser().parse_args(['--help'])
            with contextlib.redirect_stdout(io.StringIO()) as out: await probe.main(['--print-source-digest'])
            self.assertIn('source_digest',json.loads(out.getvalue()))
            with self.assertRaisesRegex(AssertionError,'Explicit root lease'): await probe.main([])
            with self.assertRaisesRegex(AssertionError,'Duplicate'): await probe.main(['--print-source-digest','--print-source-digest'])
            with self.assertRaisesRegex(AssertionError,'Digest cannot execute'):
                await probe.main(['--print-source-digest','--allow-one-real-withdraw'])

    def test_actual_pinned_T514_preimage_and_complete_offline(self):
        reference,protected = probe.baseline()
        self.assertEqual(reference['player']['gold'],9000); self.assertEqual(reference['inventory']['pocket']['2'],ordinary(2,10))
        self.assertEqual(len(protected),2); self.assertEqual(len(probe.OLD_IDS),4)
        state = probe.read_json(probe.ROOT/probe.REPORT)['terminal_state']
        probe.verify_offline(state,131,130)
        for change in (dict(world={}),dict(connected=True),dict(ready=True),dict(retry=1),dict(retry=True),
                       dict(transport=dict(last_close=dict(epoch=130,complete=True,roles=['login','manager','zone']),zone_connections=1))):
            with self.subTest(change=change),self.assertRaises(AssertionError): probe.verify_offline(state|change,131,130)
        with self.assertRaises(AssertionError): probe.verify_offline(state,129,128)
        with patch.object(probe,'sha',return_value='changed'),self.assertRaises(AssertionError): probe.baseline()

    def test_hashes_pin_production_helpers_and_evidence(self):
        sources = probe.hashes()
        self.assertTrue(set(probe.OWN)|set(probe.PINS) <= sources.keys())
        self.assertTrue({'gateway/client.py','gateway/standalone.py','gateway/storage_gold_session.py',
            'tests/browser/test_storage_deposit_recovery.py','tests/browser/test_skill_allocation_recovery.py',
            'tools/check_storage_gold_live.py'} <= sources.keys())
        self.assertFalse(any('/var/' in n or 'config-cache' in n for n in sources))

    def test_final_budget_rejects_extra_action(self):
        good = dict(attempted=True,cut={'epoch':132},f7_writes=dict(open=2,withdraw=1),f7_sends=dict(open=2,withdraw=1),
                    read_attempts=dict(open=2),trace_queue=[],send_epochs=[132],zone_sends={'105':2,'247':3})
        probe.verify_final_budget(SimpleNamespace(**good))
        for change in (dict(f7_writes=dict(open=2,withdraw=2)),dict(read_attempts=dict(open=3)),dict(trace_queue=[('withdraw',132)]),
                       dict(send_epochs=[132,133]),dict(zone_sends={'105':2,'247':3,'114':1}),dict(attempted=False)):
            with self.subTest(change=change),self.assertRaises(AssertionError): probe.verify_final_budget(SimpleNamespace(**(good|change)))

    def test_wrapper_help_digest_invalid_args_never_start_ssh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); marker = root/'ssh-called'; fake = root/'ssh'
            fake.write_text('#!/bin/sh\ntouch "'+str(marker)+'"\nexit 99\n'); fake.chmod(0o755)
            env = dict(os.environ,PATH=str(root)+':'+os.environ['PATH'],LRMM_PYTHON=sys.executable,PYTHONDONTWRITEBYTECODE='1')
            for args,code in ((['--help'],0),(['--print-source-digest'],0),([],1),(['--print-source-digest','--gateway-stopped'],1)):
                result = subprocess.run(['sh',str(probe.ROOT/probe.OWN[2]),*args],env=env,capture_output=True,text=True,timeout=10)
                self.assertEqual(result.returncode,code,result.stderr); self.assertFalse(marker.exists())

    def test_frozen_inputs_source_commit_and_offline_sha(self):
        args = SimpleNamespace(offline_state=Path('offline'),offline_state_sha256='offline-sha')
        with patch.object(probe,'hashes',return_value={'a':'one'}) as hashes, \
             patch.object(probe,'commit',return_value='head') as head,patch.object(probe,'sha',return_value='offline-sha') as sha:
            probe.frozen_inputs(args,{'a':'one'},'head')
            for mocked,bad,good in ((hashes,{'a':'two'},{'a':'one'}),(head,'changed','head'),(sha,'changed','offline-sha')):
                mocked.return_value = bad
                with self.assertRaises(AssertionError): probe.frozen_inputs(args,{'a':'one'},'head')
                mocked.return_value = good

    async def test_valid_preflight_is_pure_and_frozen_latest_HTTP_required(self):
        # Synthetic full offline input exercises structure without reading a live
        # runtime file. Only this test substitutes its digest for the pinned HTTP.
        with tempfile.TemporaryDirectory() as directory:
            offline = Path(directory).resolve()/'offline.json'
            offline.write_text(json.dumps(probe.read_json(probe.ROOT/probe.REPORT)['terminal_state']))
            digest = probe.sha(offline); sources = probe.hashes()
            argv = ['--preflight-only','--exclusive-root-lease','--allow-one-real-withdraw','--gateway-stopped','--stopped-gateway-pid','84394',
                '--source-commit','synthetic-commit','--source-digest',probe.source_digest(sources),
                '--offline-state',str(offline),'--offline-state-sha256',digest,
                '--expected-offline-epoch','131','--expected-close-epoch','130','--output','var/t517-offline-preflight-test']
            def committed_bytes(command,**kwargs):
                self.assertEqual(command[:2],['git','show']); return (probe.ROOT/command[2].split(':',1)[1]).read_bytes()
            with patch.object(probe,'commit',return_value='synthetic-commit'),patch.object(probe,'OFFLINE_SHA',digest), \
                 patch.object(probe.subprocess,'check_output',side_effect=committed_bytes), \
                 patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
                 patch.object(probe,'persistent_epoch',side_effect=AssertionError('Registry forbidden')), \
                 patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
                await probe.main(argv)
                for flag,value in (('--stopped-gateway-pid','84395'),('--expected-offline-epoch','132'),
                                   ('--expected-close-epoch','129'),('--timeout','61'),('--output','var/not-t517')):
                    bad=list(argv)
                    if flag in bad: bad[bad.index(flag)+1]=value
                    else: bad += [flag,value]
                    with self.subTest(flag=flag),self.assertRaises(AssertionError): await probe.main(bad)
                offline.write_text('{}')
                with self.assertRaisesRegex(AssertionError,'offline state SHA'): await probe.main(argv)
            self.assertFalse((probe.ROOT/'var/t517-offline-preflight-test').exists())

    def recovered_endpoint(self):
        reference,_ = probe.baseline()
        world = deepcopy(reference); world['player']['gold'] = 9100
        world.update(combat={'target':None},pickup_pending={})
        from storage_gold import StorageGoldTransfer
        pure = StorageGoldTransfer('synthetic-cut','withdraw',100,9000,4200000000,80)
        pure.observe_gold(9100,81)
        receipt = dict(pure.public(),epoch=132,session_id='old-open',generation=1,revision=1,npc_key='5:7',npc_resource=84)
        expected = dict(receipt,status='unconfirmed',reason='incomplete_evidence',prior_session=True)
        flow = dict(session_id='fresh-open',generation=1,npc_key='5:7',resource=84,closed=False,uncertain=False,pending=None,
            state=dict(epoch=133,generation=1,npc_key='5:7',resource=84,complete=True,revision=1,
                       catalog=deepcopy(probe.AFTER_CATALOG),item_details={}))
        npc = dict(key='5:7',kind=5,id=7,resource=84,cell=[72,82])
        world['entities'] = {'5:7':deepcopy(npc)}
        world['map_collision'] = dict(status='active',epoch=133,map='057',width=256,height=256,
            flags_b64=base64.b64encode(bytes(65536)).decode())
        state = dict(world=world,epoch=133,storage_session=flow,pending=None,
            storage_capabilities=deepcopy(probe.gold.CAPABILITIES),
            latest=[dict(slot=0,cell=[75,91],target=[75,91],position_valid=True,position_requires_resync=False,budget=4)])
        bridge = SimpleNamespace(world=world,phase='online',ready=True,loaded=True,seen={0x66,0x68},pending=None,
            _selected_character=deepcopy(probe.IDENTITY),client=SimpleNamespace(character=dict(**probe.IDENTITY,type=0)),
            epoch=133,retry=1,withdraw_retry=0,entry_generation=9,cut=dict(epoch=132,entry_generation=3,operation=receipt),
            last_connection_close=dict(epoch=132,complete=True,roles=['login','manager','zone']),
            selections=[dict(automatic=False),dict(automatic=True)],entry_packets=[dict(opcode=op,epoch=133) for op in [0x66,*([0x67]*6),0x68]],
            storage_gold_pending=None,storage_gold_requests={},storage_gold_operation_view=lambda:deepcopy(expected),
            storage_gold_operations_view=lambda:[],storage_operation_view=lambda:None,storage_operations_view=lambda:[],
            storage_purchase_operation_view=lambda:None,storage_purchase_operations_view=lambda:[],state=lambda:state,
            storage_state=SimpleNamespace(catalog=flow['state']['catalog']),
            attempted=True,f7_writes=dict(open=2,withdraw=1),f7_sends=dict(open=2,withdraw=1),
            read_attempts=dict(open=2),trace_queue=[],send_epochs=[132],zone_sends={'105':2,'247':3})
        return bridge,reference,npc,expected

    def test_complete_endpoint_conservation_and_crossentry_natural_MP(self):
        bridge,reference,npc,_ = self.recovered_endpoint()
        bridge.world['player']['stats'][11] = 14
        probe.verify_recovered(bridge,reference,npc)
        self.assertEqual(bridge.world['player']['stats'][11],14)
        self.assertEqual(bridge.world['player']['gold'],9100)
        self.assertEqual(bridge.storage_state.catalog['stored_gold'],4199999900)

    def test_endpoint_missing_assets_balance_or_close_fails(self):
        mutations = [lambda b:b.world['inventory']['pocket']['2'].update(count=9),
            lambda b:b.world['player'].update(gold=9000),lambda b:b.world['player'].update(cell=[92,112]),
            lambda b:b.storage_state.catalog['items'].update({'0':dict(slot=0,item=8115,count=1)}),
            lambda b:b.storage_state.catalog.update(stored_gold=4200000000),
            lambda b:b.world['pets'].pop('1:0'),lambda b:b.entry_packets.pop(2),
            lambda b:b.last_connection_close.update(complete=False),lambda b:setattr(b,'retry',2),
            lambda b:b.world['inventory']['pocket']['0'].update(duration=10799),
            lambda b:b.world['skills'][0].update(allocated_sp=5),lambda b:b.world['quests'].update({'1':{}}),
            lambda b:b.world['pets']['1:0']['stats'].__setitem__(11,34),
            lambda b:b.world['pets']['1:0'].update(record_hex='00',raw_hash='changed'),
            lambda b:b.state()['storage_session']['state']['item_details'].update({'0':ordinary(0,1)}),
            lambda b:b.state()['storage_capabilities']['84'].update(gold=False)]
        for mutate in mutations:
            bridge,reference,npc,_ = self.recovered_endpoint(); mutate(bridge)
            with self.subTest(mutate=mutate),self.assertRaises((AssertionError,ValueError)): probe.verify_recovered(bridge,reference,npc)

    def test_old_receipt_exact_context_flags_and_empty_current_history(self):
        for change in (dict(status='confirmed'),dict(stored_gold_observed=True),dict(gold_observed=False),dict(epoch=133),
                       dict(session_id='fresh-open'),dict(generation=2),dict(request_id='another'),dict(prior_session=False)):
            bridge,reference,npc,receipt = self.recovered_endpoint(); receipt.update(change)
            with self.subTest(change=change),self.assertRaisesRegex(AssertionError,'backfilled'):
                probe.verify_recovered(bridge,reference,npc)
        bridge,reference,npc,receipt = self.recovered_endpoint()
        bridge.storage_gold_operations_view = lambda:[deepcopy(receipt)]
        with self.assertRaisesRegex(AssertionError,'backfilled'): probe.verify_recovered(bridge,reference,npc)

    def test_same_entry_all_actual_raw_freeze(self):
        for mutate in (lambda b:b.world['pets']['1:0'].update(generation=999),
                       lambda b:b.world['pets']['1:0'].update(record_hex='00'),
                       lambda b:b.world['player']['stats'].__setitem__(11,14)):
            bridge,reference,npc,_ = self.recovered_endpoint()
            probe.verify_recovered(bridge,reference,npc); mutate(bridge)
            with self.assertRaises((AssertionError,ValueError)): probe.verify_recovered(bridge,reference,npc)

    async def test_cleanup_always_preserves_actual_complete_or_incomplete_close(self):
        for complete in (True,False):
            bridge = SimpleNamespace(armed=True,desired=True,epoch=133,client=SimpleNamespace(connections=[]),tasks=[],
                phase='online',world={},ready=True,last_connection_close=None)
            async def logout():
                bridge.last_connection_close=dict(epoch=133,complete=complete,roles=['login','manager','zone'])
                bridge.client=bridge.world=None;bridge.ready=False;bridge.phase='offline'
            bridge.logout=logout
            report=dict(status='passed'); recorded=[]
            await probe.cleanup_owned(bridge,report,recorded.append)
            self.assertEqual(report['close']['complete'],complete)
            self.assertEqual(report['normal_close_verified'],complete)
            self.assertEqual(report['status'],'passed' if complete else 'failed')
            self.assertEqual(recorded,['before_normal_close','final_offline'])


if __name__ == '__main__': unittest.main()
