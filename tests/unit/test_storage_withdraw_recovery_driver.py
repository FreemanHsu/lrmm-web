"""T482 offline actual production reducer/Connection guard tests; no sockets."""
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

SPEC = importlib.util.spec_from_file_location('storage_withdraw_recovery_probe',
    _paths.ROOT/'tests/browser/test_storage_withdraw_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
ordinary = probe.ordinary


def catalog(occupied=True):
    return (bytes.fromhex('f80900280028') + bytes((int(occupied),))
        + (struct.pack('<BHH',0,5904,1) if occupied else b'') + struct.pack('<I',4200000000))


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
        self.b.world['inventory'] = dict(pocket={},equipment={})
        self.b.world['entities'] = {'5:7':dict(key='5:7',id=7,kind=5,resource=84,cell=[72,82])}
        self.b.latest[0].update(cell=[75,92],target=[75,92],position_valid=True,position_requires_resync=False)
        self.b.motion_proof = True
        self.b.width = self.b.height = 256
        self.b.flags = bytes(65536)
        self.b.world['map_collision'] = dict(status='active',epoch=self.b.epoch,map='057',width=256,height=256,
            flags_b64=base64.b64encode(self.b.flags).decode())
        self.b.reset_owner_pet_entry(); self.b.reset_starter_reward_entry(); self.b.reset_storage_entry()
        self.b.client.zone.trace = self.b.trace
        self.b.install_send_guard(self.b.client)
        self.b.zone_sends.clear(); self.frames.clear()
        self.b.desired = True
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog())
        f = self.b.storage_session_view()
        await self.b.api_post('/api/storage/detail',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),
            session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],slot=0,expected=dict(item=5904,count=1)))
        await self.receive(bytes.fromhex('f8050800')+packet(ordinary(0))[4:])
        f = self.b.storage_session_view()
        self.obj = dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],
            generation=f['generation'],revision=f['state']['revision'],direction='withdraw',source_slot=0,
            quantity=1,expected_source=ordinary(0))

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self,body):
        await self.b.on_packet(body,200+self.b.skill_rx_seq)

    async def send(self):
        self.b.arm(self.obj)
        result = await self.b.api_post('/api/storage/item',self.obj)
        self.assertEqual(result['status'],'pending')
        self.assertEqual(self.b.f7_writes,dict(open=1,detail=1,withdraw=1))
        return result

    async def cut(self,target=3):
        await self.send()
        with self.assertRaises(ConnectionResetError): await self.receive(packet(ordinary(target),'pocket'))
        self.assertIsNotNone(self.b.cut)

    async def test_production85_applied_then_raise_blocks_buffered_f8(self):
        await self.send()
        dispatched = []
        async def buffered():
            for body in (packet(ordinary(3),'pocket'),packet(None,'store',0,0)):
                dispatched.append(body[0]); await self.receive(body)
        with self.assertRaises(ConnectionResetError): await buffered()
        self.assertEqual(dispatched,[0x85]); self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['inventory']['pocket'],{'3':ordinary(3)})
        self.assertEqual(self.b.storage_state.item_details,{'0':ordinary(0)})
        op = self.b.cut['operation']
        self.assertEqual((op['status'],op['source_observed'],op['destination_observed'],op['target_slot']),('pending',False,True,3))
        self.assertEqual(self.b.f7_writes,self.b.f7_sends)
        self.assertEqual(len(self.frames),3)

    async def test_server_chosen_target79_not_hardcoded3(self):
        await self.cut(79)
        self.assertEqual(self.b.cut['operation']['target_slot'],79)

    async def test_source_first_stops_without_retry(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(packet(None,'store',0,0))
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired); self.assertTrue(self.aborted)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)
        self.assertEqual(len(self.frames),3)

    async def test_missed_cut_already_confirmed_is_failed_experiment(self):
        await self.send()
        await probe.base.StandaloneBridge.on_packet(self.b,packet(None,'store',0,0),201)
        with self.assertRaises(probe.BoundaryError): await self.receive(packet(ordinary(3),'pocket'))
        self.assertEqual(self.b.storage_operation_view()['status'],'confirmed')
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_refusal_never_authorizes_cut(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xf8\x05\x02')
        self.assertEqual(self.b.storage_operation_view()['status'],'rejected')
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_wrong_target_attributes_conflict(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(packet(dict(ordinary(3),option=1),'pocket'))
        self.assertEqual(self.b.storage_operation_view()['status'],'conflict'); self.assertIsNone(self.b.cut)

    async def test_gold_change_conflicts(self):
        await self.send()
        self.b.gold_context = (self.b.epoch,self.b.client,self.b.world)
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xbe'+struct.pack('<I',8999))
        self.assertEqual(self.b.storage_operation_view()['status'],'conflict'); self.assertIsNone(self.b.cut)

    async def test_stale_zone_does_not_abort_replacement(self):
        await self.send()
        old = self.b.client.zone
        self.b.client.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=lambda:self.fail('Replacement aborted'))))
        with self.assertRaises(probe.BoundaryError): await self.receive(packet(ordinary(3),'pocket'))
        self.assertFalse(self.aborted)
        self.b.client.zone = old

    async def test_attempt_consumed_before_first_await_validation_failure(self):
        self.b.arm(self.obj)
        self.b.storage_state.item_details['0']['count'] = 2
        with self.assertRaises(ValueError): await self.b.transfer_storage_item(self.obj)
        self.b.storage_state.item_details['0']['count'] = 1
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)
        with self.assertRaises(AssertionError): self.b.arm(self.obj)
        self.assertEqual(self.b.f7_writes['withdraw'],0)

    async def test_cancelled_drain_consumes_only_write_budget(self):
        entered = asyncio.Event()
        async def block(): entered.set(); await asyncio.Event().wait()
        self.drain_hook = block
        self.b.arm(self.obj)
        task = asyncio.create_task(self.b.transfer_storage_item(self.obj))
        await asyncio.wait_for(entered.wait(),1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(self.b.f7_writes['withdraw'],1)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)
        self.assertEqual(len(self.frames),3)

    async def test_guard_blocks_deposit_purchase_move_extra_detail_second_withdraw(self):
        for payload in (bytes.fromhex('f7070401030100'),bytes.fromhex('f7070101'),b'\x72',bytes.fromhex('f7070403000100')):
            with self.assertRaises(AssertionError): await self.b.client.send_guarded(payload,lambda:True)
        await self.send()
        with self.assertRaises(AssertionError): await self.b.client.send_guarded(bytes.fromhex('f7070402000100'),lambda:True)
        self.assertEqual(self.b.f7_writes['withdraw'],1)

    async def test_checkpoint_failure_disables_recovery_and_aborts_owned(self):
        await self.send()
        self.b.checkpoint = lambda:(_ for _ in ()).throw(OSError('synthetic disk'))
        with self.assertRaises(OSError): await self.receive(packet(ordinary(3),'pocket'))
        self.assertTrue(self.aborted); self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)

    async def test_full68_explicit_empty_catalog_and_late_timers_do_not_backfill(self):
        await self.cut()
        old = self.b.storage_item_pending
        self.b.set_phase('reconnecting')
        self.b.epoch += 1; self.b.entry_generation += 1
        self.b.world = deepcopy(self.b.world)
        self.b.reset_skill_entry(); self.b.reset_skill_effect_entry()
        self.b.reset_shop_entry(); self.b.reset_shop_purchase_entry(); self.b.reset_storage_entry()
        self.b.reset_owner_pet_entry(); self.b.reset_pet_summon_entry(); self.b.reset_pet_revive_entry(); self.b.reset_pet_synthesis_entry()
        self.b.reset_starter_reward_entry()
        self.b.ready = True; self.b.phase = 'online'
        self.b.world['map_collision'].update(epoch=self.b.epoch,status='active')
        # Full 68: one complete ordinary5904 pocket record, then zero equipment.
        await self.receive(bytes.fromhex('680103')+packet(ordinary(3),'pocket')[3:]+b'\x00')
        probe.verify_history(self.b)
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog(False))
        self.assertEqual(self.b.world['inventory']['pocket'],{'3':ordinary(3)})
        self.assertEqual(self.b.storage_state.item_details,{})
        self.assertEqual(self.b.storage_state.catalog,probe.EMPTY_CATALOG)
        probe.verify_history(self.b)
        async def immediate(_): pass
        self.aborted = False
        timers,self.timers = self.timers,[]
        with patch('storage_item_session.asyncio.sleep',immediate):
            for timer in timers: await timer
        self.b._recover_storage_item(old)
        probe.verify_history(self.b)
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.f7_writes,dict(open=2,detail=1,withdraw=1)); self.assertEqual(len(self.frames),4)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)

    async def test_missing_cut_timer_does_not_authorize_reconnect(self):
        await self.send()
        async def immediate(_): pass
        with patch('storage_item_session.asyncio.sleep',immediate): await self.timers.pop()
        self.assertEqual(self.b.storage_operation_view()['status'],'unconfirmed')
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)

    async def test_uncontrolled_transport_failure_sealed(self):
        await self.send()
        self.b.set_phase('reconnecting',reason='EOFError')
        self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)

    async def test_only_one_controlled_recovery(self):
        await self.cut()
        self.b.set_phase('reconnecting',reason='ConnectionResetError')
        self.assertTrue(self.b.desired)
        self.b.epoch += 1
        self.b.set_phase('reconnecting',reason='EOFError')
        self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)

    async def test_old_deposit_id_wrong_direction_and_fabricated_history_refused(self):
        for change in (dict(request_id=probe.DEPOSIT_ID),dict(direction='deposit'),dict(source_slot=1)):
            with self.assertRaises(AssertionError): self.b.arm(self.obj|change)
        self.b._storage_item_history = [dict(request_id=probe.DEPOSIT_ID,status='unconfirmed')]
        with self.assertRaises(AssertionError): self.b.arm(self.obj)
        self.assertFalse(self.b.attempted)

    async def test_missing_npc_is_bounded_without_extra_reads(self):
        self.b.world['entities'].clear()
        with self.assertRaises(TimeoutError): await probe.read_store(self.b,.01)
        self.assertEqual(self.b.read_attempts,dict(open=1,detail=1))


class OfflineTests(unittest.IsolatedAsyncioTestCase):
    async def test_help_digest_bad_args_never_construct_registry_or_network(self):
        with patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
             patch.object(probe,'persistent_epoch',side_effect=AssertionError('Registry forbidden')), \
             patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit): probe.parser().parse_args(['--help'])
            with contextlib.redirect_stdout(io.StringIO()) as out: await probe.main(['--print-source-digest'])
            self.assertIn('source_digest',json.loads(out.getvalue()))
            with self.assertRaisesRegex(AssertionError,'Explicit root lease'): await probe.main([])
            with self.assertRaisesRegex(AssertionError,'Pinned source digest'):
                await probe.main(['--exclusive-root-lease','--allow-one-real-withdraw','--gateway-stopped'])
            with self.assertRaisesRegex(AssertionError,'Duplicate'): await probe.main(['--print-source-digest','--print-source-digest'])
            with self.assertRaisesRegex(AssertionError,'Digest cannot execute'):
                await probe.main(['--print-source-digest','--allow-one-real-withdraw'])

    def test_actual_pinned_t477_preimage_without_reusing_request(self):
        reference,protected = probe.baseline()
        self.assertEqual(reference['player']['cell'],[75,92]); self.assertEqual(reference['player']['gold'],9000)
        self.assertEqual(len(reference['inventory']['pocket']),11); self.assertNotIn('3',reference['inventory']['pocket'])
        self.assertEqual(len(protected),2); self.assertIn(probe.DEPOSIT_ID,probe.OLD_IDS)
        with patch.object(probe,'sha',return_value='changed'),self.assertRaises(AssertionError): probe.baseline()

    def test_hashes_pin_driver_production_helpers_and_four_actual_t477_evidence(self):
        sources = probe.hashes()
        self.assertTrue(set(probe.OWN)|set(probe.PINS) <= sources.keys())
        self.assertTrue({'gateway/client.py','gateway/standalone.py','gateway/storage_item_session.py',
            'tests/browser/test_storage_deposit_recovery.py','tests/browser/test_skill_allocation_recovery.py',
            'tools/check_storage_live.py'} <= sources.keys())
        self.assertFalse(any('/var/' in name or 'config-cache' in name for name in sources))

    def test_final_budget_rejects_extra_read_write_or_move(self):
        good = dict(attempted=True,cut={'epoch':110},f7_writes=dict(open=2,detail=1,withdraw=1),
            f7_sends=dict(open=2,detail=1,withdraw=1),read_attempts=dict(open=2,detail=1),trace_queue=[],
            send_epochs=[110],zone_sends={'105':2,'247':4})
        probe.verify_final_budget(SimpleNamespace(**good))
        for change in (dict(f7_writes=dict(open=2,detail=1,withdraw=2)),dict(f7_sends=dict(open=1,detail=2,withdraw=1)),
            dict(read_attempts=dict(open=3,detail=1)),dict(trace_queue=[('withdraw',110)]),dict(send_epochs=[110,111]),
            dict(zone_sends={'105':2,'247':4,'114':1}),dict(attempted=False)):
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

    def test_complete_offline_accepts_real_retry_one_and_rejects_partial_close(self):
        state = probe.read_json(probe.ROOT/'docs/evidence/t477-deposit-01/report.json')['terminal_state']
        probe.verify_offline(state,109,108)
        self.assertEqual(state['retry'],1)
        for change in (dict(world={}),dict(connected=True),dict(ready=True),dict(retry=True),dict(retry=-1),
                       dict(transport=dict(last_close=dict(epoch=108,complete=False,roles=['login','manager','zone'])))):
            with self.subTest(change=change),self.assertRaises(AssertionError): probe.verify_offline(state|change,109,108)
        with self.assertRaises(AssertionError): probe.verify_offline(state,110,109)

    async def test_valid_preflight_stops_before_registry_constructor_or_network(self):
        with tempfile.TemporaryDirectory() as directory:
            offline = Path(directory).resolve()/'offline.json'
            offline.write_text(json.dumps(probe.read_json(probe.ROOT/'docs/evidence/t477-deposit-01/report.json')['terminal_state']))
            sources = probe.hashes()
            argv = ['--preflight-only','--exclusive-root-lease','--allow-one-real-withdraw','--gateway-stopped',
                '--source-commit','synthetic-commit','--source-digest',probe.source_digest(sources),
                '--offline-state',str(offline),'--offline-state-sha256',probe.sha(offline),
                '--expected-offline-epoch','109','--expected-close-epoch','108',
                '--output','var/t482-offline-preflight-test']
            def committed_bytes(command,**kwargs):
                self.assertEqual(command[:2],['git','show'])
                return (probe.ROOT/command[2].split(':',1)[1]).read_bytes()
            with patch.object(probe,'commit',return_value='synthetic-commit'), \
                 patch.object(probe.subprocess,'check_output',side_effect=committed_bytes), \
                 patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
                 patch.object(probe,'persistent_epoch',side_effect=AssertionError('Registry forbidden')), \
                 patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
                await probe.main(argv)
                offline.write_text('{}')
                with self.assertRaisesRegex(AssertionError,'offline state SHA'): await probe.main(argv)
            self.assertFalse((probe.ROOT/'var/t482-offline-preflight-test').exists())

    def recovered_endpoint(self,target=3):
        reference,_ = probe.baseline()
        world = deepcopy(reference)
        world.update(combat={'target':None},pickup_pending={})
        world['inventory']['pocket'][str(target)] = ordinary(target)
        receipt = dict(kind='storage_item',request_id='synthetic-cut',epoch=110,session_id='old-open',generation=1,
            direction='withdraw',source_slot=0,quantity=1,item=5904,expected_source=ordinary(0),
            status='pending',source_observed=False,destination_observed=True,target_slot=target)
        expected = dict(receipt,status='unconfirmed',prior_session=True)
        flow = dict(session_id='fresh-open',generation=1,npc_key='5:7',resource=84,closed=False,uncertain=False,pending=None,
            state=dict(epoch=111,generation=1,npc_key='5:7',resource=84,complete=True,revision=1,
                       catalog=deepcopy(probe.EMPTY_CATALOG),item_details={}))
        npc = dict(key='5:7',kind=5,id=7,resource=84,cell=[72,82])
        world['entities'] = {'5:7':deepcopy(npc)}
        world['map_collision'] = dict(status='active',epoch=111,map='057',width=256,height=256,
            flags_b64=base64.b64encode(bytes(65536)).decode())
        state = dict(world=world,epoch=111,storage_session=flow,pending=None,
            storage_capabilities={'84':dict(open=True,map='057',item_ids=[5904])},
            latest=[dict(slot=0,cell=[75,92],target=[75,92],position_valid=True,position_requires_resync=False,budget=4)])
        bridge = SimpleNamespace(world=world,phase='online',ready=True,loaded=True,seen={0x66,0x68},pending=None,
            _selected_character=deepcopy(probe.IDENTITY),client=SimpleNamespace(character=dict(**probe.IDENTITY,type=0)),
            epoch=111,retry=1,withdraw_retry=0,entry_generation=9,cut=dict(epoch=110,entry_generation=3,operation=receipt),
            last_connection_close=dict(epoch=110,complete=True,roles=['login','manager','zone']),
            selections=[dict(automatic=False),dict(automatic=True)],entry_packets=[dict(opcode=0x66,epoch=111),dict(opcode=0x68,epoch=111)],
            storage_item_pending=None,storage_item_requests={},storage_operation_view=lambda:deepcopy(expected),
            storage_operations_view=lambda:[deepcopy(expected)],storage_purchase_operation_view=lambda:None,
            storage_purchase_operations_view=lambda:[],state=lambda:state,
            attempted=True,f7_writes=dict(open=2,detail=1,withdraw=1),f7_sends=dict(open=2,detail=1,withdraw=1),
            read_attempts=dict(open=2,detail=1),trace_queue=[],send_epochs=[110],zone_sends={'105':2,'247':4})
        return bridge,reference,npc,expected

    def test_complete_endpoint_actual_target79_and_natural_mp(self):
        bridge,reference,npc,_ = self.recovered_endpoint(79)
        probe.verify_recovered(bridge,reference,npc)
        bridge.world['player']['stats'][11] = 15
        probe.verify_recovered(bridge,reference,npc)

    def test_endpoint_rejects_duplicate_missing_moved_item_or_other_assets(self):
        mutations = [lambda b:b.world['inventory']['pocket'].update({'79':ordinary(79)}),
            lambda b:b.world['inventory']['pocket'].pop('3'),lambda b:b.world['player'].update(gold=8999),
            lambda b:b.world['player'].update(cell=[92,112]),lambda b:b.state()['storage_session']['state']['catalog']['items'].update({'0':dict(slot=0,item=5904,count=1)}),
            lambda b:b.state()['storage_session']['state']['catalog'].update(stored_gold=1),
            lambda b:b.world['pets'].pop(next(iter(b.world['pets']))),lambda b:b.entry_packets.pop(),
            lambda b:b.last_connection_close.update(complete=False),lambda b:setattr(b,'retry',2),
            lambda b:b.cut['operation'].update(target_slot=80)]
        for mutation in mutations:
            bridge,reference,npc,_ = self.recovered_endpoint(); mutation(bridge)
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError): probe.verify_recovered(bridge,reference,npc)

    def test_old_receipt_context_flags_and_target_never_backfilled(self):
        for change in (dict(status='confirmed'),dict(source_observed=True),dict(epoch=111),
            dict(session_id='fresh-open'),dict(generation=2),dict(target_slot=1),dict(prior_session=False)):
            bridge,reference,npc,receipt = self.recovered_endpoint(); receipt.update(change)
            with self.subTest(change=change),self.assertRaisesRegex(AssertionError,'backfilled'):
                probe.verify_recovered(bridge,reference,npc)


if __name__ == '__main__': unittest.main()
