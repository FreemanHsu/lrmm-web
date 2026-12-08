"""T477 offline production-dispatch/real Connection guard tests; no sockets."""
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

SPEC = importlib.util.spec_from_file_location('storage_deposit_recovery_probe',
    _paths.ROOT / 'tests/browser/test_storage_deposit_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


def ordinary(slot=3):
    return dict(slot=slot,item=5904,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)


def catalog(target=None):
    return (bytes.fromhex('f80900280028') + bytes((int(target is not None),))
        + (struct.pack('<BHH',target,5904,1) if target is not None else b'') + struct.pack('<I',4200000000))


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
        self.b.world['inventory'] = dict(pocket={'3':ordinary()},equipment={})
        self.b.world['entities'] = {'5:7':dict(key='5:7',id=7,kind=5,resource=84,cell=[72,82])}
        self.b.latest[0].update(cell=[75,92],target=[75,92],position_valid=True,position_requires_resync=False)
        self.b.motion_proof = True
        self.b.width = self.b.height = 256
        self.b.flags = bytes(65536)
        self.b.world['map_collision'] = dict(status='active',epoch=self.b.epoch,map='057',width=256,height=256,
            flags_b64=base64.b64encode(self.b.flags).decode())
        self.b.reset_owner_pet_entry()
        self.b.reset_starter_reward_entry()
        self.b.reset_storage_entry()
        self.b.client.zone.trace = self.b.trace
        self.b.install_send_guard(self.b.client)
        self.b.zone_sends.clear(); self.frames.clear()
        self.b.desired = True
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog())
        f = self.b.storage_session_view()
        self.obj = dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],
            generation=f['generation'],revision=f['state']['revision'],direction='deposit',source_slot=3,
            quantity=1,expected_source=ordinary())

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self,body):
        await self.b.on_packet(body,200+self.b.skill_rx_seq)

    async def send(self):
        self.b.arm(self.obj)
        result = await self.b.api_post('/api/storage/item',self.obj)
        self.assertEqual(result['status'],'pending')
        self.assertEqual(self.b.f7_writes,dict(open=1,detail=0,deposit=1))
        return result

    async def cut(self):
        await self.send()
        with self.assertRaises(ConnectionResetError):
            await self.receive(packet(ordinary(0)))
        self.assertIsNotNone(self.b.cut)

    async def test_production_destination_apply_raises_before_buffered85(self):
        await self.send()
        dispatched = []
        async def buffered():
            for body in (packet(ordinary(0)),packet(None,'pocket',0,3)):
                dispatched.append(body[0]); await self.receive(body)
        with self.assertRaises(ConnectionResetError): await buffered()
        self.assertEqual(dispatched,[0xf8])
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['inventory']['pocket'],{'3':ordinary()})
        self.assertEqual(self.b.storage_state.item_details,{'0':ordinary(0)})
        op = self.b.cut['operation']
        self.assertEqual((op['status'],op['source_observed'],op['destination_observed'],op['target_slot']),('pending',False,True,0))
        self.assertEqual(self.b.f7_writes,self.b.f7_sends)
        self.assertEqual(len(self.frames),2)

    async def test_server_chosen_target_is_not_assumed_zero(self):
        await self.send()
        with self.assertRaises(ConnectionResetError): await self.receive(packet(ordinary(7)))
        self.assertEqual(self.b.cut['operation']['target_slot'],7)

    async def test_source_first_stops_without_waiting_for_confirmation_or_retry(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(packet(None,'pocket',0,3))
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)
        self.assertTrue(self.aborted)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)
        self.assertEqual(len(self.frames),2)

    async def test_already_confirmed_result_is_failed_experiment(self):
        await self.send()
        # Supply first source through actual production directly to model a missed cut.
        await probe.base.StandaloneBridge.on_packet(self.b,packet(None,'pocket',0,3),201)
        with self.assertRaises(probe.BoundaryError): await self.receive(packet(ordinary(0)))
        self.assertEqual(self.b.storage_operation_view()['status'],'confirmed')
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_rejected_and_conflicting_packets_never_authorize_cut(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xf8\x05\x02')
        self.assertEqual(self.b.storage_operation_view()['status'],'rejected')
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_wrong_target_attributes_conflict(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(packet(dict(ordinary(0),option=1)))
        self.assertEqual(self.b.storage_operation_view()['status'],'conflict')
        self.assertIsNone(self.b.cut)

    async def test_gold_change_conflicts_without_retry(self):
        await self.send()
        self.b.gold_context = (self.b.epoch,self.b.client,self.b.world)
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xbe'+struct.pack('<I',8999))
        self.assertEqual(self.b.storage_operation_view()['status'],'conflict')
        self.assertIsNone(self.b.cut)

    async def test_stale_zone_does_not_abort_replacement(self):
        await self.send()
        old = self.b.client.zone
        self.b.client.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(
            abort=lambda: self.fail('Replacement was aborted'))))
        with self.assertRaises(probe.BoundaryError): await self.receive(packet(ordinary(0)))
        self.assertFalse(self.aborted)
        self.b.client.zone = old

    async def test_attempt_consumed_before_validation_failure(self):
        self.b.arm(self.obj)
        self.b.world['inventory']['pocket']['3']['count'] = 2
        with self.assertRaises(ValueError): await self.b.transfer_storage_item(self.obj)
        self.b.world['inventory']['pocket']['3']['count'] = 1
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)
        with self.assertRaises(AssertionError): self.b.arm(self.obj)
        self.assertEqual(self.b.f7_writes['deposit'],0)

    async def test_cancelled_drain_retains_single_write_budget(self):
        entered = asyncio.Event()
        async def block():
            entered.set(); await asyncio.Event().wait()
        self.drain_hook = block
        self.b.arm(self.obj)
        task = asyncio.create_task(self.b.transfer_storage_item(self.obj))
        await asyncio.wait_for(entered.wait(),1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(self.b.f7_writes['deposit'],1)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)
        self.assertEqual(len(self.frames),2)

    async def test_write_guard_blocks_withdraw_purchase_and_second_deposit(self):
        for payload in (bytes.fromhex('f7070402030100'),bytes.fromhex('f7070101'),b'\x72'):
            with self.assertRaises(AssertionError): await self.b.client.send_guarded(payload,lambda:True)
        await self.send()
        with self.assertRaises(AssertionError): await self.b.client.send_guarded(bytes.fromhex('f7070401030100'),lambda:True)
        self.assertEqual(self.b.f7_writes['deposit'],1)

    async def test_checkpoint_failure_aborts_owned_and_disables_reconnect(self):
        await self.send()
        self.b.checkpoint = lambda: (_ for _ in ()).throw(OSError('synthetic disk'))
        with self.assertRaises(OSError): await self.receive(packet(ordinary(0)))
        self.assertTrue(self.aborted); self.assertFalse(self.b.desired)
        self.assertIsNotNone(self.b.boundary_failure)

    async def test_full68_new_open_detail_late_timers_never_backfill_old_receipt(self):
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
        await self.receive(bytes.fromhex('680000'))
        probe.verify_history(self.b)
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog(0))
        f = self.b.storage_session_view()
        await self.b.api_post('/api/storage/detail',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),
            session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],slot=0,expected=dict(item=5904,count=1)))
        await self.receive(bytes.fromhex('f8050800') + packet(ordinary(0))[4:])
        self.assertEqual(self.b.world['inventory']['pocket'],{})
        self.assertEqual(self.b.storage_state.item_details,{'0':ordinary(0)})
        probe.verify_history(self.b)
        async def immediate(_): pass
        self.aborted = False
        timers,self.timers = self.timers,[]
        with patch('storage_item_session.asyncio.sleep',immediate):
            for timer in timers: await timer
        self.b._recover_storage_item(old)
        probe.verify_history(self.b)
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.f7_writes,dict(open=2,detail=1,deposit=1))
        self.assertEqual(len(self.frames),4)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)

    async def test_missing_boundary_timer_seals_uncertainty_no_second_attempt(self):
        await self.send()
        async def immediate(_): pass
        with patch('storage_item_session.asyncio.sleep',immediate): await self.timers.pop()
        self.assertEqual(self.b.storage_operation_view()['status'],'unconfirmed')
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_item(self.obj)
        self.assertEqual(self.b.f7_writes['deposit'],1)

    async def test_transport_failure_without_cut_cannot_reconnect(self):
        await self.send()
        self.b.set_phase('reconnecting',reason='EOFError')
        self.assertFalse(self.b.desired)
        self.assertIsNotNone(self.b.boundary_failure)
        self.assertIsNone(self.b.cut)

    async def test_controlled_cut_allows_one_recovery_only(self):
        await self.cut()
        self.b.set_phase('reconnecting',reason='ConnectionResetError')
        self.assertTrue(self.b.desired)
        self.b.epoch += 1
        self.b.set_phase('reconnecting',reason='EOFError')
        self.assertFalse(self.b.desired)
        self.assertIsNotNone(self.b.boundary_failure)

    async def test_missing_npc_wait_is_bounded_and_zero_extra_read(self):
        self.b.world['entities'].clear()
        with self.assertRaises(TimeoutError): await probe.read_store(self.b,.01)
        self.assertEqual(self.b.read_attempts,dict(open=1,detail=0))

    async def test_old_confirmed_uuid_and_withdraw_intent_rejected(self):
        for change in (dict(request_id=next(iter(probe.OLD_IDS))),dict(direction='withdraw')):
            with self.assertRaises(AssertionError): self.b.arm(self.obj | change)
        self.assertFalse(self.b.attempted)


class OfflineTests(unittest.IsolatedAsyncioTestCase):
    async def test_import_help_digest_bad_arguments_never_construct_or_network(self):
        with patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
             patch.object(probe,'persistent_epoch',side_effect=AssertionError('Journal forbidden')), \
             patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit): probe.parser().parse_args(['--help'])
            with contextlib.redirect_stdout(io.StringIO()) as out: await probe.main(['--print-source-digest'])
            self.assertIn('source_digest',json.loads(out.getvalue()))
            with self.assertRaisesRegex(AssertionError,'Explicit root lease'): await probe.main([])
            with self.assertRaisesRegex(AssertionError,'Pinned source digest'):
                await probe.main(['--exclusive-root-lease','--allow-one-real-deposit','--gateway-stopped'])
            with self.assertRaisesRegex(AssertionError,'Duplicate'): await probe.main(['--print-source-digest','--print-source-digest'])
            with self.assertRaisesRegex(AssertionError,'Digest cannot execute'):
                await probe.main(['--print-source-digest','--allow-one-real-deposit'])

    def test_actual_pinned_assets_and_position_no_evasion_old_prerequisites(self):
        reference,protected = probe.baseline()
        self.assertEqual(reference['player']['cell'],[75,92])
        self.assertEqual(reference['player']['gold'],9000)
        self.assertTrue(probe.storage.ordinary(reference['inventory']['pocket']['3'],3))
        self.assertEqual(len(protected),2)
        with patch.object(probe,'sha',return_value='changed'),self.assertRaises(AssertionError): probe.baseline()

    def test_latest_offline_epoch_is_variable_but_complete_close_is_mandatory(self):
        for epoch in (104,106,110):
            state = dict(mode='standalone',phase='offline',epoch=epoch,connected=False,ready=False,world=None,retry=0,
                transport=dict(last_close=dict(epoch=epoch-1,complete=True,roles=['login','manager','zone'])))
            probe.verify_offline(state,epoch,epoch-1)
            state['transport']['last_close']['complete'] = False
            with self.assertRaises(AssertionError): probe.verify_offline(state,epoch,epoch-1)

    def test_hashes_cover_all_driver_production_and_dynamic_helpers(self):
        sources = probe.hashes()
        self.assertTrue(set(probe.OWN) | set(probe.PINS) <= sources.keys())
        self.assertTrue({'gateway/client.py','gateway/storage_item_session.py','gateway/standalone.py',
            'tests/browser/test_skill_allocation_recovery.py','tests/browser/test_character_selection_live.py',
            'tools/check_storage_live.py'} <= sources.keys())
        self.assertFalse(any('/var/' in key or 'config-cache' in key for key in sources))

    def test_final_budget_rejects_extra_read_economic_write_or_cleanup_action(self):
        good = dict(attempted=True,cut={'epoch':105},f7_writes=dict(open=2,detail=1,deposit=1),
            f7_sends=dict(open=2,detail=1,deposit=1),read_attempts=dict(open=2,detail=1),trace_queue=[],
            send_epochs=[105],zone_sends={'105':2,'247':4})
        probe.verify_final_budget(SimpleNamespace(**good))
        for change in (dict(f7_writes=dict(open=2,detail=1,deposit=2)),dict(f7_sends=dict(open=1,detail=2,deposit=1)),
            dict(read_attempts=dict(open=3,detail=1)),dict(trace_queue=[('deposit',105)]),dict(send_epochs=[105,106]),
            dict(zone_sends={'105':2,'247':4,'114':1}),dict(attempted=False)):
            with self.subTest(change=change),self.assertRaises(AssertionError): probe.verify_final_budget(SimpleNamespace(**(good|change)))

    def test_shell_help_digest_bad_optin_never_starts_ssh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); marker = root/'ssh-called'; fake = root/'ssh'
            fake.write_text('#!/bin/sh\ntouch "'+str(marker)+'"\nexit 99\n'); fake.chmod(0o755)
            env = dict(os.environ,PATH=str(root)+':'+os.environ['PATH'],LRMM_PYTHON=sys.executable,PYTHONDONTWRITEBYTECODE='1')
            for args,code in ((['--help'],0),(['--print-source-digest'],0),([],1),(['--print-source-digest','--gateway-stopped'],1)):
                result = subprocess.run(['sh',str(probe.ROOT/probe.OWN[2]),*args],env=env,capture_output=True,text=True,timeout=10)
                self.assertEqual(result.returncode,code,result.stderr); self.assertFalse(marker.exists())

    def test_frozen_input_changes_fail_before_action(self):
        args = SimpleNamespace(offline_state=Path('offline'),offline_state_sha256='offline-sha')
        with patch.object(probe,'hashes',return_value={'a':'one'}) as hashes, \
             patch.object(probe,'commit',return_value='head') as head,patch.object(probe,'sha',return_value='offline-sha') as sha:
            probe.frozen_inputs(args,{'a':'one'},'head')
            for mocked,bad,good in ((hashes,{'a':'two'},{'a':'one'}),(head,'changed','head'),(sha,'changed','offline-sha')):
                mocked.return_value = bad
                with self.assertRaises(AssertionError): probe.frozen_inputs(args,{'a':'one'},'head')
                mocked.return_value = good

    def test_current_assets_require_unique_target_and_stable_other_fields(self):
        reference,_ = probe.baseline()
        current = deepcopy(reference); del current['inventory']['pocket']['3']
        expected = deepcopy(current)
        probe.storage.stable(expected,current)
        for mutate in (lambda v:v['player'].update(gold=8999),
                       lambda v:v['inventory']['pocket'].update({'4':ordinary(4)}),
                       lambda v:v['pets'].pop(next(iter(v['pets'])))):
            bad = deepcopy(current); mutate(bad)
            with self.assertRaises(AssertionError): probe.storage.stable(expected,bad)
        current['player']['stats'][11] = 15
        probe.storage.stable(expected,current)

    def recovered_endpoint(self):
        reference,_ = probe.baseline()
        world = deepcopy(reference)
        world.update(combat={'target':None},pickup_pending={})
        del world['inventory']['pocket']['3']
        receipt = dict(kind='storage_item',request_id='synthetic-cut',epoch=105,session_id='old-open',generation=1,
            direction='deposit',source_slot=3,quantity=1,item=5904,expected_source=ordinary(),
            status='pending',source_observed=False,destination_observed=True,target_slot=0)
        expected = dict(receipt,status='unconfirmed',prior_session=True)
        cat = deepcopy(probe.CATALOG); cat['items'] = {'0':dict(slot=0,item=5904,count=1)}
        flow = dict(session_id='fresh-open',generation=1,npc_key='5:7',resource=84,closed=False,uncertain=False,pending=None,
            state=dict(epoch=106,generation=1,npc_key='5:7',resource=84,complete=True,revision=2,catalog=cat,
                       item_details={'0':ordinary(0)}))
        npc = dict(key='5:7',kind=5,id=7,resource=84,cell=[72,82])
        world['entities'] = {'5:7':deepcopy(npc)}
        world['map_collision'] = dict(status='active',epoch=106,map='057',width=256,height=256,
            flags_b64=base64.b64encode(bytes(65536)).decode())
        state = dict(world=world,epoch=106,storage_session=flow,pending=None,
            storage_capabilities={'84':dict(open=True,map='057',item_ids=[5904])},
            latest=[dict(slot=0,cell=[75,92],target=[75,92],position_valid=True,position_requires_resync=False,budget=4)])
        bridge = SimpleNamespace(world=world,phase='online',ready=True,loaded=True,seen={0x66,0x68},pending=None,
            _selected_character=deepcopy(probe.IDENTITY),client=SimpleNamespace(character=dict(**probe.IDENTITY,type=0)),
            epoch=106,retry=1,deposit_retry=0,entry_generation=9,cut=dict(epoch=105,entry_generation=3,operation=receipt),
            last_connection_close=dict(epoch=105,complete=True,roles=['login','manager','zone']),
            selections=[dict(automatic=False),dict(automatic=True)],
            entry_packets=[dict(opcode=0x66,epoch=106),dict(opcode=0x68,epoch=106)],
            storage_item_pending=None,storage_item_requests={},storage_operation_view=lambda:deepcopy(expected),
            storage_operations_view=lambda:[deepcopy(expected)],storage_purchase_operation_view=lambda:None,
            storage_purchase_operations_view=lambda:[],state=lambda:state,
            attempted=True,f7_writes=dict(open=2,detail=1,deposit=1),f7_sends=dict(open=2,detail=1,deposit=1),
            read_attempts=dict(open=2,detail=1),trace_queue=[],send_epochs=[105],zone_sends={'105':2,'247':4})
        return bridge,reference,npc,expected

    def test_full_recovered_endpoint_accepts_real_retry_one_and_natural_mp(self):
        bridge,reference,npc,_ = self.recovered_endpoint()
        probe.verify_recovered(bridge,reference,npc)
        bridge.world['player']['stats'][11] = 15
        probe.verify_recovered(bridge,reference,npc)

    def test_full_recovered_endpoint_rejects_duplication_missing_item_or_other_assets(self):
        mutations = [lambda b:b.world['inventory']['pocket'].update({'3':ordinary()}),
            lambda b:b.world['player'].update(gold=8999),
            lambda b:b.world['player'].update(cell=[92,112]),
            lambda b:b.state()['storage_session']['state']['item_details'].clear(),
            lambda b:b.state()['storage_session']['state']['catalog'].update(stored_gold=1),
            lambda b:b.world['pets'].pop(next(iter(b.world['pets']))),
            lambda b:b.entry_packets.pop(),lambda b:b.last_connection_close.update(complete=False),
            lambda b:setattr(b,'retry',2)]
        for mutation in mutations:
            bridge,reference,npc,_ = self.recovered_endpoint(); mutation(bridge)
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError): probe.verify_recovered(bridge,reference,npc)

    def test_old_context_flags_target_and_status_cannot_be_backfilled(self):
        for change in (dict(status='confirmed'),dict(source_observed=True),dict(epoch=106),
            dict(session_id='fresh-open'),dict(generation=2),dict(target_slot=1),dict(prior_session=False)):
            bridge,reference,npc,receipt = self.recovered_endpoint(); receipt.update(change)
            with self.subTest(change=change),self.assertRaisesRegex(AssertionError,'backfilled'):
                probe.verify_recovered(bridge,reference,npc)


if __name__ == '__main__': unittest.main()
