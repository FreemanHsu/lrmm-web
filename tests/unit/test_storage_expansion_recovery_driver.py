"""T489 offline actual production reducer/Connection guard tests; no sockets."""
import _paths
import asyncio
import base64
import contextlib
from copy import deepcopy
import importlib.util
import io
import hashlib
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

SPEC = importlib.util.spec_from_file_location('storage_expansion_recovery_probe',
    _paths.ROOT/'tests/browser/test_storage_expansion_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)

def catalog(capacity=50):
    return bytes((0xf8,9,0,capacity,0,capacity,0))+struct.pack('<I',4200000000)

F803 = bytes.fromhex('f803013232')
BE = b'\xbe'+struct.pack('<I',probe.GOLD_BEFORE-probe.PRICE)

class BoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        fixture_clock=dict(utc='2026-12-07T17:00:00+00:00',monotonic_ms=100)
        with patch.object(test_standalone,'StandaloneBridge',probe.Probe), patch.object(probe,'observed_clock',return_value=fixture_clock):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        guard=patch.object(socket,'socket',side_effect=AssertionError('Network forbidden'))
        guard.start();self.addCleanup(guard.stop)
        reference,protected=probe.baseline()
        reference.update(epoch=self.b.epoch,_duration_clock=probe.observed_clock())
        self.b.reference=reference;self.b.protected=protected
        self.b._selected_character=deepcopy(probe.IDENTITY)
        self.b.client.character.update(**probe.IDENTITY,type=0)
        self.b.world.update(deepcopy(reference));self.b.world.pop('epoch',None)
        self.b.world.update(combat={'target':None},pickup_pending={})
        self.b.world['entities']={'5:4':dict(key='5:4',id=4,kind=5,resource=89,cell=[134,137])}
        self.b.latest[0].update(cell=[144,127],target=[144,127],position_valid=True,position_requires_resync=False)
        self.b.motion_proof=True;self.b.width=self.b.height=256;self.b.flags=bytes(65536)
        self.b.world['map_collision']=dict(status='active',epoch=self.b.epoch,map='111',width=256,height=256,
            flags_b64=base64.b64encode(self.b.flags).decode())
        self.b.entry_packets=[dict(opcode=op,epoch=self.b.epoch,entry_generation=self.b.entry_generation) for op in (0x66,*([0x67]*8),0x68)]
        self.b.entry_packets[-1].update(clock=deepcopy(reference['_duration_clock']),received_ms=0,inventory=deepcopy(reference['inventory']))
        self.b.reset_owner_pet_entry();self.b.world['pets']=deepcopy(reference['pets']);self.b.reset_starter_reward_entry();self.b.reset_storage_entry()
        self.b.client.zone.trace=self.b.trace;self.b.install_send_guard(self.b.client)
        self.b.zone_sends.clear();self.frames.clear();self.b.desired=True
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:4',expected_resource=89))
        await self.receive(catalog())
        await self.b.api_post('/api/storage/quote',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:4',expected_resource=89))
        await self.receive(bytes((0xf8,2,4))+struct.pack('<I',probe.PRICE))
        f=self.b.storage_session_view()
        self.obj=dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],
            generation=f['generation'],revision=f['state']['revision'],expected_quote=f['quote'],expected_gold=probe.GOLD_BEFORE)
        self.b.gold_context=(self.b.epoch,self.b.client,self.b.world)

    async def asyncTearDown(self):await fixture.PetSummonSessionTests.asyncTearDown(self)
    async def receive(self,body):await self.b.on_packet(body,probe.time.monotonic_ns()/1e6)
    async def send(self):
        self.b.arm(self.obj)
        result=await self.b.api_post('/api/storage/purchase',self.obj)
        self.assertEqual(result['status'],'pending')
        return result
    async def cut(self):
        await self.send()
        with self.assertRaises(ConnectionResetError):await self.receive(F803)
        self.assertIsNotNone(self.b.cut)

    async def test_production_f803_applies_then_raise_blocks_buffered_be(self):
        await self.send();dispatched=[]
        async def buffered():
            for body in (F803,BE):dispatched.append(body[0]);await self.receive(body)
        with self.assertRaises(ConnectionResetError):await buffered()
        self.assertEqual(dispatched,[0xf8]);self.assertTrue(self.aborted)
        op=self.b.cut['operation']
        self.assertEqual((op['status'],op['reply_observed'],op['gold_received'],op['gold_observed']),('pending',True,False,False))
        self.assertEqual(self.b.world['player']['gold'],probe.GOLD_BEFORE)
        self.assertEqual(self.b.storage_state.catalog,probe.CATALOG)
        self.assertEqual(self.b.f7_writes,self.b.f7_sends);self.assertEqual(len(self.frames),3)

    async def test_same_entry_timer_change_stops_before_purchase_write(self):
        for domain,slot in (('pocket','0'),('equipment','1')):
            row=self.b.world['inventory'][domain][slot];original=row['duration'];row['duration']-=1
            with self.subTest(domain=domain),self.assertRaises(AssertionError):self.b.arm(self.obj)
            self.assertEqual(self.b.f7_writes['purchase'],0);self.assertFalse(self.b.attempted)
            row['duration']=original

    async def test_be_first_stops_no_retry(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError):await self.receive(BE)
        self.assertIsNone(self.b.cut);self.assertFalse(self.b.desired)
        with self.assertRaises(AssertionError):await self.b.purchase_storage(self.obj)

    async def test_missed_cut_already_confirmed_is_failed_experiment(self):
        await self.send()
        await probe.base.StandaloneBridge.on_packet(self.b,F803,201)
        with self.assertRaises(probe.BoundaryError):await self.receive(BE)
        self.assertEqual(self.b.storage_purchase_operation_view()['status'],'confirmed')
        self.assertIsNone(self.b.cut);self.assertFalse(self.b.desired)

    async def test_rejection_and_wrong_capacity_stop(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError):await self.receive(b'\xf8\x03\x02')
        self.assertEqual(self.b.storage_purchase_operation_view()['status'],'rejected')
        self.assertIsNone(self.b.cut);self.assertFalse(self.b.desired)

    async def test_wrong_old_capacity_conflict(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError):await self.receive(bytes.fromhex('f803013c3c'))
        self.assertEqual(self.b.storage_purchase_operation_view()['status'],'conflict')
        self.assertIsNone(self.b.cut)

    async def test_asset_change_before_cut_fail_closed(self):
        await self.send();self.b.world['pets']['1:0']['equipment_durations'][0]+=1
        with self.assertRaises(probe.BoundaryError):await self.receive(F803)
        self.assertIsNone(self.b.cut);self.assertFalse(self.b.desired)

    async def test_attempt_consumed_before_await_validation_failure(self):
        self.b.arm(self.obj);self.b.storage_quote['price']=1
        with self.assertRaises(ValueError):await self.b.purchase_storage(self.obj)
        with self.assertRaises(AssertionError):await self.b.purchase_storage(self.obj)
        with self.assertRaises(AssertionError):self.b.arm(self.obj)
        self.assertEqual(self.b.f7_writes['purchase'],0)

    async def test_cancelled_drain_consumes_attempt(self):
        entered=asyncio.Event()
        async def block():entered.set();await asyncio.Event().wait()
        self.drain_hook=block;self.b.arm(self.obj)
        task=asyncio.create_task(self.b.purchase_storage(self.obj));await asyncio.wait_for(entered.wait(),1);task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        self.assertEqual(self.b.f7_writes['purchase'],1)
        with self.assertRaises(AssertionError):await self.b.purchase_storage(self.obj)

    async def test_guard_blocks_transfers_movement_extra_quote_purchase(self):
        for payload in (bytes.fromhex('f7040401030100'),bytes.fromhex('f7040402000100'),b'\x72',bytes.fromhex('f7040100')):
            with self.assertRaises(AssertionError):await self.b.client.send_guarded(payload,lambda:True)
        await self.send()
        with self.assertRaises(AssertionError):await self.b.client.send_guarded(bytes.fromhex('f7040101'),lambda:True)

    async def test_checkpoint_failure_disables_recovery(self):
        await self.send();self.b.checkpoint=lambda:(_ for _ in ()).throw(OSError('synthetic'))
        with self.assertRaises(OSError):await self.receive(F803)
        self.assertTrue(self.aborted);self.assertFalse(self.b.desired)

    async def test_stale_zone_not_aborted(self):
        await self.send();old=self.b.client.zone
        self.b.client.zone=SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=lambda:self.fail('replacement aborted'))))
        with self.assertRaises(probe.BoundaryError):await self.receive(F803)
        self.assertFalse(self.aborted);self.b.client.zone=old

    async def test_single_reply_becomes_real_conflict_and_fresh68_08_do_not_backfill(self):
        await self.cut();old=self.b.storage_purchase_pending
        self.b.set_phase('reconnecting');self.assertEqual(self.b.storage_purchase_operation_view()['status'],'conflict')
        self.b.epoch+=1;self.b.entry_generation+=1;self.b.world=deepcopy(self.b.world)
        self.b.world['player']['gold']-=probe.PRICE
        self.b.reset_skill_entry();self.b.reset_skill_effect_entry();self.b.reset_shop_entry();self.b.reset_shop_purchase_entry()
        self.b.reset_storage_entry();self.b.reset_owner_pet_entry();self.b.reset_pet_summon_entry();self.b.reset_pet_revive_entry(); self.b.reset_pet_synthesis_entry();self.b.reset_starter_reward_entry()
        self.b.ready=True;self.b.phase='online';self.b.world['map_collision'].update(epoch=self.b.epoch,status='active')
        # Feed actual production complete68 with all pinned records; no snapshot mock.
        def record(row):return struct.pack('<HHBBIBB',*[row[k] for k in ('item','count','option','option_level','duration','synergy','synergy_level')])
        raw=b'\x68'
        for domain in ('pocket','equipment'):
            rows=self.b.world['inventory'][domain];raw+=bytes((len(rows),))
            for slot,row in rows.items():raw+=bytes((int(slot),))+record(row)
        await self.receive(raw);probe.verify_history(self.b)
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=str(uuid.uuid4()),npc_key='5:4',expected_resource=89))
        await self.receive(catalog(60));probe.verify_history(self.b)
        self.assertEqual(self.b.storage_state.catalog,probe.AFTER_CATALOG)
        async def immediate(_):pass
        self.aborted=False;timers,self.timers=self.timers,[]
        with patch('storage_purchase_session.asyncio.sleep',immediate):
            for timer in timers:await timer
        self.b._recover_storage(old['context'],old);probe.verify_history(self.b)
        self.assertFalse(self.aborted);self.assertEqual(len(self.frames),4)
        with self.assertRaises(AssertionError):await self.b.purchase_storage(self.obj)

    async def test_no_cut_timeout_stops_recovery(self):
        await self.send()
        async def immediate(_):pass
        with patch('storage_purchase_session.asyncio.sleep',immediate):await self.timers.pop()
        self.assertEqual(self.b.storage_purchase_operation_view()['status'],'unconfirmed')
        self.assertFalse(self.b.desired);self.assertIsNone(self.b.cut)

    async def test_only_one_controlled_recovery(self):
        await self.cut();self.b.set_phase('reconnecting');self.assertTrue(self.b.desired)
        self.b.epoch+=1;self.b.set_phase('reconnecting');self.assertFalse(self.b.desired)

    async def test_uncontrolled_recovery_sealed(self):
        self.b.set_phase('reconnecting');self.assertFalse(self.b.desired)

    async def test_old_id_wrong_quote_and_fake_history_refused(self):
        for change in (dict(request_id=probe.OLD_PURCHASE_ID),dict(expected_gold=9000),dict(expected_quote=dict(self.obj['expected_quote'],current_state=3))):
            with self.assertRaises(AssertionError):self.b.arm(self.obj|change)
        self.b._storage_purchase_result={'request_id':probe.OLD_PURCHASE_ID,'epoch':self.b.epoch}
        self.b._storage_purchase_character=self.b._purchase_character()
        with self.assertRaises(AssertionError):self.b.arm(self.obj)

    async def test_slot0_explicit_then_automatic_selection_protects_all_roster_rows(self):
        rows=probe.read_json(probe.ROOT/'docs/evidence/t483-storage-expansion-02/report.json')['listed_full_rows']
        self.b._selected_character=None
        self.b.client._selection_refreshing=False
        pending=asyncio.create_task(self.b.choose_character(self.b.client,deepcopy(rows)))
        for _ in range(10):
            await asyncio.sleep(0)
            if self.b.character_selection is not None:break
        selection=self.b.character_selection
        await self.b.select_character(dict(epoch=self.b.epoch,selection_id=selection['selection_id'],**probe.IDENTITY))
        self.assertEqual(await pending,probe.IDENTITY)
        self.assertEqual(await self.b.choose_character(self.b.client,deepcopy(rows)),probe.IDENTITY)
        self.assertEqual([r['automatic'] for r in self.b.selections],[False,True])
        for slot in (0,1,2):
            bad=deepcopy(rows);bad[slot]['stats'][0]+=1
            with self.assertRaises(AssertionError):await self.b.choose_character(self.b.client,bad)

    async def test_missing_npc_bounded(self):
        self.b.world['entities'].clear()
        with self.assertRaises(TimeoutError):await probe.read_store(self.b,.01)
        self.assertEqual(self.b.read_attempts,dict(open=1,quote=1))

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
                await probe.main(['--exclusive-root-lease','--allow-one-real-purchase','--gateway-stopped'])
            with self.assertRaisesRegex(AssertionError,'Duplicate'): await probe.main(['--print-source-digest','--print-source-digest'])
            with self.assertRaisesRegex(AssertionError,'Digest cannot execute'):
                await probe.main(['--print-source-digest','--allow-one-real-purchase'])

    def test_abbreviated_cli_options_refused(self):
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
            probe.parser().parse_args(['--exclusive-root'])

    def test_pinned_t483_before_assets_and_authoritative_saved_target(self):
        reference,protected=probe.baseline()
        self.assertEqual(reference['player']['cell'],[144,127]);self.assertEqual(reference['player']['gold'],probe.GOLD_BEFORE)
        self.assertEqual(len(reference['pets']),8);self.assertEqual(len(reference['inventory']['equipment']),11)
        self.assertEqual(len(reference['inventory']['pocket']),20);self.assertEqual(len(protected),2)
        with patch.object(probe,'sha',return_value='changed'),self.assertRaises(AssertionError):probe.baseline()

    def test_hashes_pin_driver_production_helpers_and_actual_t483_evidence(self):
        sources = probe.hashes()
        self.assertTrue(set(probe.OWN)|set(probe.PINS) <= sources.keys())
        self.assertTrue({'gateway/client.py','gateway/standalone.py','gateway/storage_item_session.py',
            'tests/browser/test_storage_deposit_recovery.py','tests/browser/test_skill_allocation_recovery.py',
            'tools/check_storage_live.py'} <= sources.keys())
        self.assertFalse(any('/var/' in name or 'config-cache' in name for name in sources))

    def test_final_budget_rejects_extra_read_write_or_move(self):
        good = dict(attempted=True,cut={'epoch':110},f7_writes=dict(open=2,quote=1,purchase=1),
            f7_sends=dict(open=2,quote=1,purchase=1),read_attempts=dict(open=2,quote=1),trace_queue=[],
            send_epochs=[110],zone_sends={'105':2,'247':4})
        probe.verify_final_budget(SimpleNamespace(**good))
        for change in (dict(f7_writes=dict(open=2,quote=1,purchase=2)),dict(f7_sends=dict(open=1,quote=2,purchase=1)),
            dict(read_attempts=dict(open=3,quote=1)),dict(trace_queue=[('purchase',110)]),dict(send_epochs=[110,111]),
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
        state = probe.read_json(probe.ROOT/'docs/evidence/t483-storage-expansion-02/report.json')['last_terminal_state']
        probe.verify_offline(state,116,115)
        state['retry']=1;probe.verify_offline(state,116,115)
        for change in (dict(world={}),dict(connected=True),dict(ready=True),dict(retry=True),dict(retry=-1),
                       dict(transport=dict(last_close=dict(epoch=115,complete=False,roles=['login','manager','zone'])))):
            with self.subTest(change=change),self.assertRaises(AssertionError): probe.verify_offline(state|change,116,115)
        with self.assertRaises(AssertionError): probe.verify_offline(state,117,116)

    async def test_valid_preflight_stops_before_registry_constructor_or_network(self):
        with tempfile.TemporaryDirectory() as directory:
            offline = Path(directory).resolve()/'offline.json'
            offline.write_text(json.dumps(probe.read_json(probe.ROOT/'docs/evidence/t489-expansion-recovery-01/report.json')['terminal_state']))
            sources = probe.hashes()
            argv = ['--preflight-only','--exclusive-root-lease','--allow-one-real-purchase','--gateway-stopped',
                '--source-commit','synthetic-commit','--source-digest',probe.source_digest(sources),
                '--offline-state',str(offline),'--offline-state-sha256',probe.sha(offline),
                '--expected-offline-epoch','118','--expected-close-epoch','117',
                '--output','var/t489-offline-preflight-test','--gateway-owner-pid','12345']
            def committed_bytes(command,**kwargs):
                self.assertEqual(command[:2],['git','show'])
                return (probe.ROOT/command[2].split(':',1)[1]).read_bytes()
            with patch.object(probe,'commit',return_value='synthetic-commit'), \
                 patch.object(probe.subprocess,'check_output',side_effect=committed_bytes), \
                 patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
                 patch.object(probe,'persistent_epoch',side_effect=AssertionError('Registry forbidden')), \
                 patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
                await probe.main(argv)
                unknown=probe.read_json(offline);unknown['epoch']=120;unknown['transport']['last_close']['epoch']=119
                offline.write_text(json.dumps(unknown))
                extra=list(argv)
                for flag,value in (('--expected-offline-epoch','120'),('--expected-close-epoch','119'),
                    ('--offline-state-sha256',probe.sha(offline))):extra[extra.index(flag)+1]=value
                with self.assertRaisesRegex(AssertionError,'exact offline118'):await probe.main(extra)
                offline.write_text('{}')
                with self.assertRaisesRegex(AssertionError,'offline state SHA'): await probe.main(argv)
            self.assertFalse((probe.ROOT/'var/t489-offline-preflight-test').exists())

    def recovered_endpoint(self):
        reference,_=probe.baseline();world=deepcopy(reference);world['player']['gold']-=probe.PRICE
        world.update(combat={'target':None},pickup_pending={})
        receipt=dict(kind='storage_purchase',request_id='synthetic-cut',epoch=117,session_id='old-open',generation=1,
            revision=1,npc_key='5:4',npc_resource=89,quote=dict(current_state=4,price=probe.PRICE),
            catalog_before=dict(unowned=0,pet_capacity=50,item_capacity=50),gold_before=probe.GOLD_BEFORE,
            expected_gold_after=probe.GOLD_BEFORE-probe.PRICE,status='pending',reply_observed=True,gold_received=False,
            gold_observed=False,raw_result=1,capacity_refresh_required=False)
        expected=dict(receipt,status='conflict',prior_session=True)
        flow=dict(session_id='fresh-open',generation=1,npc_key='5:4',resource=89,closed=False,uncertain=False,pending=None,
            state=dict(epoch=118,generation=1,npc_key='5:4',resource=89,complete=True,revision=1,catalog=deepcopy(probe.AFTER_CATALOG),item_details={}))
        npc=dict(key='5:4',kind=5,id=4,resource=89,cell=[134,137]);world['entities']={'5:4':deepcopy(npc)}
        world['map_collision']=dict(status='active',epoch=118,map='111',width=256,height=256,flags_b64=base64.b64encode(bytes(65536)).decode())
        state=dict(world=world,epoch=118,storage_session=flow,pending=None,storage_capabilities={'89':dict(open=True,map='111',item_ids=[5904])},
            latest=[dict(slot=0,cell=[144,127],target=[144,127],position_valid=True,position_requires_resync=False,budget=5)])
        bridge=SimpleNamespace(world=world,phase='online',ready=True,loaded=True,seen={0x66,0x68},pending=None,
            _selected_character=deepcopy(probe.IDENTITY),client=SimpleNamespace(character=dict(**probe.IDENTITY,type=0)),
            epoch=118,retry=1,purchase_retry=0,entry_generation=9,cut=dict(epoch=117,entry_generation=3,operation=receipt),
            last_connection_close=dict(epoch=117,complete=True,roles=['login','manager','zone']),
            selections=[dict(automatic=False),dict(automatic=True)],
            entry_packets=[dict(opcode=op,epoch=118) for op in (0x66,*([0x67]*8),0x68)],
            storage_purchase_pending=None,storage_purchase_requests={},storage_purchase_operation_view=lambda:deepcopy(expected),
            storage_purchase_operations_view=lambda:[],storage_operation_view=lambda:None,storage_operations_view=lambda:[],state=lambda:state,
            attempted=True,f7_writes=dict(open=2,quote=1,purchase=1),f7_sends=dict(open=2,quote=1,purchase=1),
            read_attempts=dict(open=2,quote=1),trace_queue=[],send_epochs=[117],zone_sends={'105':2,'247':4})
        clock=dict(utc='2026-12-07T17:00:01+00:00',monotonic_ms=1000)
        reference.update(epoch=117,_duration_clock=dict(utc='2026-12-07T17:00:00+00:00',monotonic_ms=0))
        bridge.duration_start=deepcopy(reference['_duration_clock']);bridge.duration_comparisons=[]
        bridge.entry_packets[-1].update(clock=clock,received_ms=1000,inventory=deepcopy(world['inventory']))
        return bridge,reference,npc,expected

    def test_complete_endpoint_natural_vitals_projection_allowed_raw_records_strict(self):
        b,r,n,_=self.recovered_endpoint();probe.verify_recovered(b,r,n)
        b.world['player']['stats'][11]-=1;b.world['pets']['0:0']['stats'][11]-=1
        b.world['pets']['0:0']['projection_revision']+=1
        probe.verify_recovered(b,r,n)
        b.world['pets']['0:0']['record_hex']='00'
        with self.assertRaises((AssertionError,ValueError)):probe.verify_recovered(b,r,n)

    @staticmethod
    def synthetic_raw_change(row,offset,data):
        # Construct test-only received records. Production never synthesizes67.
        raw=bytearray.fromhex(row['record_hex']);raw[offset:offset+len(data)]=data
        record_hex=bytes(raw).hex();digest=hashlib.sha256(raw).hexdigest()
        row.update(record_hex=record_hex,raw_hash=digest)
        row['origin'].update(record_hex=record_hex,raw_hash=digest)

    def test_fresh_active_current_hp_mp_bytes_only_and_original_reports_untouched(self):
        before,_=probe.baseline();after=deepcopy(before)
        for key in ('0:0','0:1','0:2'):
            row=after['pets'][key]
            self.synthetic_raw_change(row,82,struct.pack('<HH',row['stats'][12],row['stats'][13]))
            row['stats'][10:12]=row['stats'][12:14];row['hp']=row['stats'][10]
        frozen_before,frozen_after=deepcopy(before),deepcopy(after)
        probe.stable_assets(before,after,fresh_entry=True)
        self.assertEqual(before,frozen_before);self.assertEqual(after,frozen_after)
        with self.assertRaisesRegex(AssertionError,'Same-entry'):probe.stable_assets(before,after,fresh_entry=False)
        # Fresh actual records are frozen for the purchase window.
        probe.stable_assets(after,deepcopy(after),fresh_entry=False)

    def test_all_other_116_active_raw_bytes_are_protected(self):
        before,_=probe.baseline()
        for offset in (*range(82),*range(86,120)):
            after=deepcopy(before);row=after['pets']['0:0'];raw=bytes.fromhex(row['record_hex'])
            self.synthetic_raw_change(row,offset,bytes((raw[offset]^1,)))
            with self.subTest(offset=offset),self.assertRaises((AssertionError,ValueError)):
                probe.stable_assets(before,after,fresh_entry=True)

    def test_raw_hash_nested_origin_bounds_and_pocket_hp_mp_remain_strict(self):
        before,_=probe.baseline()
        mutations=[lambda row:row.update(raw_hash='0'*64),lambda row:row['origin'].update(raw_hash='0'*64),
            lambda row:row['origin'].update(slot=2),lambda row:self.synthetic_raw_change(row,82,b'\xff\xff'),
            lambda row:self.synthetic_raw_change(row,84,b'\xff\xff')]
        for change in mutations:
            after=deepcopy(before);change(after['pets']['0:0'])
            with self.subTest(change=change),self.assertRaises((AssertionError,ValueError)):
                probe.stable_assets(before,after,fresh_entry=True)
        after=deepcopy(before);row=after['pets']['1:0']
        self.synthetic_raw_change(row,82,struct.pack('<H',row['stats'][10]-1))
        row['stats'][10]-=1;row['hp']-=1
        with self.assertRaisesRegex(AssertionError,'pocket raw67'):probe.stable_assets(before,after,fresh_entry=True)

    def test_endpoint_rejects_asset_ownership_timer_gold_capacity_and_entry_drift(self):
        changes=[lambda b:b.world['player'].update(gold=probe.GOLD_BEFORE),lambda b:b.world['player'].update(cell=[170,119]),
            lambda b:b.world['pets'].pop('0:0'),lambda b:b.world['pets']['1:0']['equipment_durations'].__setitem__(0,1),
            lambda b:b.world['pets']['0:0']['origin'].update(raw_hash='changed'),lambda b:b.world['inventory']['equipment']['11'].update(duration=0),
            lambda b:b.state()['storage_session']['state']['catalog'].update(item_capacity=50),
            lambda b:b.state()['storage_session']['state']['catalog'].update(stored_gold=1),lambda b:b.entry_packets.pop(),
            lambda b:b.entry_packets.pop(1),lambda b:b.last_connection_close.update(complete=False),lambda b:setattr(b,'retry',2)]
        for change in changes:
            b,r,n,_=self.recovered_endpoint();change(b)
            with self.subTest(change=change),self.assertRaises(AssertionError):probe.verify_recovered(b,r,n)

    def test_old_conflict_receipt_flags_context_never_backfilled(self):
        for change in (dict(status='confirmed'),dict(status='unconfirmed'),dict(gold_received=True),dict(gold_observed=True),
            dict(epoch=118),dict(session_id='fresh-open'),dict(generation=2),dict(prior_session=False)):
            b,r,n,receipt=self.recovered_endpoint();receipt.update(change)
            with self.subTest(change=change),self.assertRaisesRegex(AssertionError,'backfilled'):probe.verify_recovered(b,r,n)

class DurationTests(unittest.TestCase):
    def setUp(self):
        self.before,_=probe.baseline()
        self.failed=probe.read_json(probe.ROOT/'docs/evidence/t489-expansion-recovery-01/report.json')
        self.after=deepcopy(self.failed['steps'][0]['public'])
        # Report-wide windows bound real68; no missing packet timestamp is invented.
        self.budget=probe.interval_budget(self.before['_duration_clock']['intervals'])

    def test_real_failed_report_nine_duration_deltas_and_raw_pets_unchanged(self):
        old,new=deepcopy(self.before),deepcopy(self.after)
        changes=probe.stable_assets(self.before,self.after,fresh_entry=True,budget=self.budget)
        self.assertEqual([(r['domain'],r['delta_seconds']) for r in changes],
            [('pocket',1037)]*6+[('equipment',9)]*3)
        self.assertEqual(self.budget['wall_seconds'],1042)
        self.assertEqual(self.budget['online_seconds'],16)
        self.assertEqual(self.before,old);self.assertEqual(self.after,new)
        self.assertIsNone(self.budget['monotonic_seconds'])
        self.assertTrue(all(row['record_hex']==self.after['pets'][key]['record_hex'] for key,row in self.before['pets'].items()))
        with self.assertRaisesRegex(AssertionError,'Same-entry'):
            probe.stable_assets(self.before,self.after,fresh_entry=False,budget=self.budget)

    def test_forbidden_durations_identity_quantity_attributes_and_expiry(self):
        changes=[('pocket','0','duration',2331325),('pocket','0','duration',2331324-1043),
            ('equipment','1','duration',2577981-17),('pocket','11','duration',1799),
            ('pocket','1','duration',1),('equipment','11','duration',0),
            ('pocket','0','count',2),('pocket','0','option',1),('equipment','1','synergy_level',23),
            ('pocket','0','item',9999),('pocket','0','slot',1),('pocket','0','duration',True)]
        for domain,slot,key,value in changes:
            after=deepcopy(self.after);after['inventory'][domain][slot][key]=value
            with self.subTest(change=(domain,slot,key,value)),self.assertRaises(AssertionError):
                probe.stable_assets(self.before,after,fresh_entry=True,budget=self.budget)
        after=deepcopy(self.after);after['inventory']['pocket'].pop('0')
        with self.assertRaises(AssertionError):probe.stable_assets(self.before,after,fresh_entry=True,budget=self.budget)
        for identity in (9999,8593):
            before,after=deepcopy(self.before),deepcopy(self.after)
            before['inventory']['pocket']['0']['item']=after['inventory']['pocket']['0']['item']=identity
            with self.subTest(identity=identity),self.assertRaisesRegex(AssertionError,'Unknown/untimed'):
                probe.stable_assets(before,after,fresh_entry=True,budget=self.budget)
        with patch.dict(probe.TIMED_TYPES,{940:3}),self.assertRaises(AssertionError):
            probe.stable_assets(self.before,self.after,fresh_entry=True,budget=self.budget)

    def test_clock_intervals_exclude_offline_time_and_reject_drift_reversal_missing(self):
        old=dict(utc='2026-12-07T17:00:00+00:00',monotonic_ms=1000)
        new=dict(utc='2026-12-07T17:00:03.200000+00:00',monotonic_ms=4200)
        budget=probe.duration_budget(old,new)
        self.assertEqual((budget['wall_seconds'],budget['online_seconds']),(5,5))
        for bad in (dict(new,monotonic_ms=6200),dict(new,monotonic_ms=0),dict(new,monotonic_ms=float('nan')),
            dict(new,utc='2026-12-07T16:59:59+00:00'),dict(new,utc='2026-12-07T17:00:03.200000')):
            with self.subTest(bad=bad),self.assertRaises(AssertionError):probe.duration_budget(old,bad)
        start=dict(utc='2026-12-08T17:00:00+00:00',monotonic_ms=1000)
        end=dict(utc='2026-12-08T17:00:01+00:00',monotonic_ms=2000)
        budget=probe.duration_budget(self.before['_duration_clock'],end,start)
        self.assertEqual(budget['online_seconds'],18)
        self.assertGreater(budget['wall_seconds'],86400)
        with self.assertRaises(AssertionError):probe.duration_budget(self.before['_duration_clock'],end)

    def test_recovery_keeps_before_gold_and_all_assets_then_freezes_actual68(self):
        b,r,n,_=OfflineTests().recovered_endpoint()
        # Actual fresh68 is the source; only known timers change, no synthetic
        # raw pet record. This is an offline fixture, not a live observation.
        for domain,slot in (('pocket','0'),('equipment','1')):
            b.world['inventory'][domain][slot]['duration']-=1
        b.entry_packets[-1]['inventory']=deepcopy(b.world['inventory'])
        probe.verify_recovered(b,r,n)
        self.assertEqual(len(b.duration_comparisons),1)
        probe.verify_recovered(b,r,n)
        self.assertEqual(len(b.duration_comparisons),1)
        b.world['inventory']['pocket']['0']['duration']-=1
        with self.assertRaisesRegex(AssertionError,'after actual complete68'):probe.verify_recovered(b,r,n)
        b.world['inventory']=deepcopy(b.entry_packets[-1]['inventory'])
        b.world['player']['gold']+=1
        with self.assertRaises(AssertionError):probe.verify_recovered(b,r,n)

    def test_new_pins_and_historical_evidence_are_frozen(self):
        self.assertTrue(set(probe.DURATION_PINS)<=probe.hashes().keys())
        with patch.object(probe,'sha',return_value='bad'),self.assertRaises(AssertionError):probe.historical_clock()

if __name__ == '__main__':unittest.main()
