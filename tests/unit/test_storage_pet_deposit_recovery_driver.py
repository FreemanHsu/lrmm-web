"""T535 synthetic transport, temporary runtime and banned sockets; no live claims."""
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
from pet_snapshot import PetSnapshot

SPEC = importlib.util.spec_from_file_location('t535_probe',_paths.ROOT/'tests/browser/test_storage_pet_deposit_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


def inventory_body(rows):
    return bytes((0x68,len(rows)))+b''.join(bytes((r['slot'],))+packet(r,'pocket')[3:] for r in rows.values())+b'\x00'


def catalog(stored=False):
    # Synthetic directory: only summary fields with proven record mappings.
    source = probe.baseline()[0]['pets']['1:5']
    raw = bytes.fromhex(source['record_hex'])
    row = (b'\x00'+raw[2:4]+raw[4:29].split(b'\0')[0]+b'\0'
           +struct.pack('<HBBBHB',source['level'],source['sex'],raw[91],0,0,source['variant'])) if stored else b''
    return b'\xf8\x09\x00\x3c'+bytes((int(stored),))+row+b'\x3c\x00'+struct.pack('<I',4199999900)


class BoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Ban sockets before construction; fixture replaces both runtime globals
        # and map files with its own TemporaryDirectory before production init.
        guard = patch.object(socket,'socket',side_effect=AssertionError('Network forbidden'))
        guard.start(); self.addCleanup(guard.stop)
        with patch.object(test_standalone,'StandaloneBridge',probe.Probe):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.reference,self.protected = probe.baseline()
        b = self.b
        b._selected_character = deepcopy(probe.IDENTITY)
        b.client.character.update(**probe.IDENTITY,type=0)
        b.client.zone_connections = 1
        b.world.update(deepcopy(self.reference))
        b.world['entities'] = {'5:7':dict(key='5:7',id=7,kind=5,resource=84,cell=[72,82])}
        b.latest[0].update(cell=[75,91],target=[75,91],position_valid=True,position_requires_resync=False,budget=4)
        b.world['combat'] = {'target':None}
        b.motion_proof = True
        b.width = b.height = 256
        b.flags = bytes(65536)
        b.world['map_collision'] = dict(status='active',epoch=b.epoch,map='057',width=256,height=256,
            flags_b64=base64.b64encode(b.flags).decode())
        b.pet_snapshot = PetSnapshot()
        b.reset_owner_pet_entry(); b.reset_starter_reward_entry(); b.reset_storage_entry()
        b.gold_context = (b.epoch,b.client,b.world)
        b.entry_packets = [r for r in b.entry_packets if r['opcode'] == 0x66]
        for row in self.reference['pets'].values(): await self.receive(b'\x67'+bytes.fromhex(row['record_hex']))
        await self.receive(inventory_body(self.reference['inventory']['pocket']))
        b.client.zone.trace = b.trace
        b.install_send_guard(b.client)
        b.zone_sends.clear(); self.frames.clear()
        b.desired = True
        await b.api_post('/api/storage/open',dict(epoch=b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog())
        f = b.storage_session_view()
        row = b.world['pets']['1:5']
        self.obj = dict(epoch=b.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],direction='deposit',source_slot=5,
            expected_source={k:row[k] for k in ('record_hex','generation','projection_revision')})
        self.f8 = b'\xf8\x07\x01\x00'+bytes.fromhex(row['record_hex'])
        self.b.asset_reference = deepcopy(probe.verify_assets(b,self.reference))

    async def asyncTearDown(self): await fixture.PetSummonSessionTests.asyncTearDown(self)
    async def receive(self,body): await self.b.on_packet(body,200+self.b.skill_rx_seq)
    async def send(self):
        self.b.arm(self.obj)
        result = await self.b.api_post('/api/storage/pet',self.obj)
        self.assertEqual(result['status'],'pending')
        return result
    async def cut(self):
        await self.send()
        with self.assertRaises(ConnectionResetError): await self.receive(self.f8)
        self.assertIsNotNone(self.b.cut)

    async def test_production_F80701_reduction_blocks_same_buffer91_and_keeps_source(self):
        await self.send(); previous = self.b.skill_rx_seq; dispatched = []
        async def buffer():
            for body in (self.f8,b'\x91\x05'):
                dispatched.append(body); await self.receive(body)
        with self.assertRaises(ConnectionResetError): await buffer()
        self.assertEqual(dispatched,[self.f8]); self.assertTrue(self.aborted)
        c = self.b.cut; op = c['operation']
        self.assertEqual((op['status'],op['destination_observed'],op['source_observed']),('pending',True,False))
        self.assertEqual(c['body_hex'],self.f8.hex()); self.assertEqual(c['receive_sequence'],previous+1)
        self.assertEqual(c['write_barrier'],previous)
        self.assertEqual(c['public']['pets'],self.b.asset_reference['pets'])
        self.assertEqual(c['source_intent'],self.obj); self.assertIn('1:5',self.b.world['pets'])
        self.assertFalse(c['storage']['state']['complete']); self.assertEqual(c['storage']['state']['catalog'],probe.CATALOG)
        self.assertEqual(c['state']['storage_pet_operation'],op)
        self.assertEqual(self.b.f7_writes,self.b.f7_sends); self.assertEqual(len(self.frames),2)

    async def test_cut_file_retains_complete_actual_observation(self):
        with tempfile.TemporaryDirectory() as directory:
            self.b.output = Path(directory).resolve()
            await self.cut()
            saved = probe.read_json(self.b.output/'cut.json')
            self.assertEqual(saved,self.b.cut)
            self.assertEqual(saved['state']['world']['pets'],saved['public']['pets'])
            self.assertEqual(saved['source_storage_state']['catalog'],probe.CATALOG)
            self.assertIn('storage_pet_operation',(self.b.output/'events.ndjson').read_text())
            self.b.output = None

    async def test_non_target_assets_changed_before_F8_never_cut(self):
        await self.send(); self.b.world['inventory']['pocket']['2']['count'] -= 1
        with self.assertRaises(probe.BoundaryError): await self.receive(self.f8)
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_same_entry_raw_metadata_and_time_remain_strict(self):
        original = deepcopy(self.b.world['pets'])
        for key,field in (('1:0','generation'),('1:5','projection_revision')):
            self.b.world['pets'][key][field] += 1
            with self.assertRaises((AssertionError,ValueError)): probe.verify_assets(self.b,self.b.asset_reference)
            self.b.world['pets'] = deepcopy(original)
        row = self.b.world['pets']['1:5']; raw = bytearray.fromhex(row['record_hex']); raw[96] ^= 1
        row.update(record_hex=raw.hex(),raw_hash=probe.hashlib.sha256(raw).hexdigest())
        row['origin'].update(record_hex=row['record_hex'],raw_hash=row['raw_hash'])
        # Cross-entry would permit this packet time change, same-entry cannot.
        with self.assertRaisesRegex(AssertionError,'Same-entry'): probe.verify_assets(self.b,self.b.asset_reference)
        self.b.world['pets'] = original

    async def test_missing_npc_bounded_no_additional_read(self):
        self.b.world['entities'].clear()
        with self.assertRaises(TimeoutError): await probe.read_store(self.b,.01)
        self.assertEqual(self.b.read_attempts,dict(open=1,pet_detail=0))

    async def test_91_first_is_terminal_even_though_real_source_removed(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\x91\x05')
        self.assertNotIn('1:5',self.b.world['pets']); self.assertIsNone(self.b.cut)
        self.assertFalse(self.b.desired); self.assertTrue(self.aborted)

    async def test_missed_boundary_confirmed_is_failed_experiment(self):
        await self.send()
        await probe.base.StandaloneBridge.on_packet(self.b,b'\x91\x05',300)
        with self.assertRaises(probe.BoundaryError): await self.receive(self.f8)
        self.assertIsNone(self.b.cut); self.assertEqual(self.b.storage_pet_operation_view()['status'],'confirmed')

    async def test_refusal_is_preserved_and_no_replay(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xf8\x07\x06')
        op = self.b.storage_pet_operation_view()
        self.assertEqual((op['status'],op['raw_result']),('rejected',6)); self.assertIsNone(self.b.cut)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_pet(self.obj)

    async def test_wrong_destination_or_non_time_raw_conflicts(self):
        await self.send()
        bad = bytearray(self.f8); bad[4+92] ^= 1
        with self.assertRaises(probe.BoundaryError): await self.receive(bytes(bad))
        self.assertIsNone(self.b.cut); self.assertEqual(self.b.storage_pet_operation_view()['status'],'conflict')

    async def test_only_destination_time_difference_saved_in_full(self):
        await self.send(); changed = bytearray(self.f8); changed[100:104] = b'\x01\x02\x03\x04'
        with self.assertRaises(ConnectionResetError): await self.receive(bytes(changed))
        self.assertEqual(self.b.cut['record_comparison']['packet_time_offsets'],[96,97,98,99])
        self.assertEqual(self.b.cut['operation']['destination_record_hex'],bytes(changed[4:]).hex())
        self.assertEqual(self.b.world['pets']['1:5']['record_hex'],self.obj['expected_source']['record_hex'])

    async def test_stale_sequence_cannot_cut(self):
        await self.send(); self.b.skill_rx_seq -= 1
        await self.receive(self.f8)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.b.storage_pet_operation_view()['destination_observed'])
        async def immediate(_): pass
        with patch('storage_pet_session.asyncio.sleep',immediate): await self.timers.pop()
        self.assertFalse(self.b.desired)

    async def test_full68_before_cut_is_uncertain_not_source_ACK(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(inventory_body(self.reference['inventory']['pocket']))
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.storage_pet_operation_view()['source_observed'])

    async def test_no_evidence_timeout_stops_automatic_retry(self):
        await self.send()
        async def immediate(_): pass
        with patch('storage_pet_session.asyncio.sleep',immediate): await self.timers.pop()
        self.assertFalse(self.b.desired); self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'unconfirmed')

    async def test_attempt_consumed_before_validation_await(self):
        self.b.arm(self.obj); self.b.world['pets']['1:5']['projection_revision'] += 1
        with self.assertRaises(ValueError): await self.b.transfer_storage_pet(self.obj)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_pet(self.obj)
        self.assertEqual(self.b.f7_writes['deposit'],0)

    async def test_write_lock_revalidates_original_source(self):
        self.b.arm(self.obj); lock = self.b.client.zone.lock; await lock.acquire()
        task = asyncio.create_task(self.b.transfer_storage_pet(self.obj))
        for _ in range(20):
            await asyncio.sleep(0)
            if self.b.storage_pet_pending: break
        self.b.world['pets']['1:5']['projection_revision'] += 1
        lock.release(); await task
        self.assertEqual(self.b.f7_writes['deposit'],0); self.assertFalse(self.b.desired)

    async def test_write_lock_revalidates_all_assets(self):
        self.b.arm(self.obj); lock = self.b.client.zone.lock; await lock.acquire()
        task = asyncio.create_task(self.b.transfer_storage_pet(self.obj))
        for _ in range(20):
            await asyncio.sleep(0)
            if self.b.storage_pet_pending: break
        self.b.world['inventory']['pocket']['2']['count'] -= 1
        lock.release(); await task
        self.assertEqual(self.b.f7_writes['deposit'],0); self.assertFalse(self.b.desired)

    async def test_cancelled_drain_consumes_write_and_attempt(self):
        entered = asyncio.Event()
        async def block(): entered.set(); await asyncio.Event().wait()
        self.drain_hook = block; self.b.arm(self.obj)
        task = asyncio.create_task(self.b.transfer_storage_pet(self.obj))
        await asyncio.wait_for(entered.wait(),1); task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(self.b.f7_writes['deposit'],1)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_pet(self.obj)

    async def test_owned_abort_does_not_touch_replacement_zone(self):
        await self.send(); old = self.b.client.zone
        self.b.client.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=lambda:self.fail('Replacement aborted'))))
        with self.assertRaises(probe.BoundaryError): await self.receive(self.f8)
        self.assertFalse(self.aborted); self.b.client.zone = old

    async def test_checkpoint_failure_stops_recovery_and_aborts(self):
        await self.send(); self.b.checkpoint = lambda:(_ for _ in ()).throw(OSError('synthetic disk'))
        with self.assertRaises(OSError): await self.receive(self.f8)
        self.assertTrue(self.aborted); self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)

    async def test_guard_blocks_other_economy_move_wrong_pet_and_early_detail(self):
        for body in (b'\x72',bytes.fromhex('f707060200'),bytes.fromhex('f707060104'),
                     bytes.fromhex('f707060300'),bytes.fromhex('f7070a0164000000')):
            with self.assertRaises(AssertionError): await self.b.client.send_guarded(body,lambda:True)
        await self.send()
        with self.assertRaises(AssertionError): await self.b.client.send_guarded(bytes.fromhex('f707060105'),lambda:True)
        self.assertEqual(self.b.f7_writes['deposit'],1)

    async def test_old_UUIDs_wrong_direction_and_stale_source_refused(self):
        for change in [*(dict(request_id=rid) for rid in probe.OLD_IDS),dict(direction='withdraw'),dict(source_slot=4),
                       dict(expected_source=self.obj['expected_source']|{'projection_revision':999})]:
            with self.assertRaises(AssertionError): self.b.arm(self.obj|change)
        self.assertFalse(self.b.attempted)

    async def test_exactly_one_controlled_reentry(self):
        await self.cut(); self.b.set_phase('reconnecting'); self.assertTrue(self.b.desired)
        self.b.epoch += 1; self.b.set_phase('reconnecting'); self.assertFalse(self.b.desired)
        self.assertIsNotNone(self.b.boundary_failure)

    async def test_actual_reentry_five67_68_new08_detail_never_backfills_old_receipt(self):
        await self.cut(); b = self.b; old = b.storage_pet_pending
        b.set_phase('reconnecting'); b.epoch += 1; b.entry_generation += 1
        b.ready = b.loaded = False; b.phase = 'entering'; b.world = None
        # Real production66 reset with an offline fixture frame. Identity/assets
        # below are synthetic test setup; its fixed name field is rewritten to
        # test same-character receipt isolation, never presented as live evidence.
        entry = json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())
        body = bytearray(next(bytes.fromhex(x) for x in entry['entry_packets'] if x.startswith('66')))
        body[7:20] = probe.IDENTITY['name'].encode().ljust(13,b'\0'); body[20] = 0
        await self.receive(bytes(body))
        b.world.update({k:deepcopy(v) for k,v in self.reference.items() if k != 'pets'})
        b.world['entities'] = {'5:7':dict(key='5:7',id=7,kind=5,resource=84,cell=[72,82])}
        b.latest[0].update(cell=[75,91],target=[75,91],position_valid=True,position_requires_resync=False,budget=4)
        b.reset_owner_pet_entry()
        for key,row in self.reference['pets'].items():
            if key != '1:5': await self.receive(b'\x67'+bytes.fromhex(row['record_hex']))
        await self.receive(inventory_body(self.reference['inventory']['pocket']))
        b.seen.update({0x66,0x68,0x4a,0x46,0x44,0xce}); b.ready = b.loaded = True; b.phase = 'online'
        b.world['map_collision'] = dict(status='active',epoch=b.epoch,map='057',width=256,height=256,
            flags_b64=base64.b64encode(b.flags).decode())
        b.retry = b.deposit_retry+1
        probe.verify_assets(b,b.asset_reference,deposited=True); probe.verify_history(b)
        await b.api_post('/api/storage/open',dict(epoch=b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog(True)); probe.verify_history(b)
        f = b.storage_session_view()
        await b.api_post('/api/storage/pet_detail',dict(epoch=b.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],
            generation=f['generation'],revision=f['state']['revision'],slot=0,expected=deepcopy(f['state']['catalog']['pets']['0'])))
        raw = b'\x02\x00'+bytes.fromhex(self.obj['expected_source']['record_hex'])[2:]
        await self.receive(b'\xf8\x07\x08\x00'+raw)
        probe.verify_store(b,b.world['entities']['5:7'],deposited=True,detail=True)
        probe.verify_history(b)
        async def immediate(_): pass
        timers,self.timers = self.timers,[]; self.aborted = False
        with patch('storage_pet_session.asyncio.sleep',immediate):
            for timer in timers: await timer
        b._recover_storage(old['context'],old); probe.verify_history(b)
        self.assertFalse(self.aborted); self.assertEqual(len(self.frames),4)
        self.assertEqual(b.f7_writes,dict(open=2,deposit=1,pet_detail=1))
        self.assertEqual([r['opcode'] for r in b.entry_packets if r['epoch']==b.epoch],[0x66,*([0x67]*5),0x68])
        # Inject required lifecycle attestations only for the final validator.
        b.last_connection_close = dict(epoch=b.cut['epoch'],complete=True,roles=['login','manager','zone'])
        b.selections = [dict(automatic=False),dict(automatic=True)]; b.zone_sends['105'] = 2
        probe.verify_recovered(b,b.asset_reference,b.world['entities']['5:7'])
        for attribute,invalid in (('retry',b.retry+1),('last_connection_close',dict(epoch=b.cut['epoch'],complete=False,roles=['login','manager','zone'])),
                                  ('entry_packets',[r for r in b.entry_packets if not (r['epoch']==b.epoch and r['opcode']==0x68)])):
            saved = getattr(b,attribute); setattr(b,attribute,invalid)
            with self.subTest(attribute=attribute),self.assertRaises(AssertionError):
                probe.verify_recovered(b,b.asset_reference,b.world['entities']['5:7'])
            setattr(b,attribute,saved)
        for field,value in (('stored_gold',4199999901),('pet_capacity',40),('item_capacity',40)):
            saved=b.storage_state.catalog[field]; b.storage_state.catalog[field]=value
            with self.subTest(field=field),self.assertRaises(AssertionError):
                probe.verify_store(b,b.world['entities']['5:7'],deposited=True,detail=True)
            b.storage_state.catalog[field]=saved
        saved=deepcopy(b.storage_state.pet_details['0'])
        b.storage_state.pet_details['0']['record_hex']='0201'+saved['record_hex'][4:]
        with self.assertRaises(AssertionError): probe.verify_store(b,b.world['entities']['5:7'],deposited=True,detail=True)
        b.storage_state.pet_details['0']=saved
        frozen = deepcopy(b.cut['operation']); self.assertFalse(frozen['source_observed'])
        b._storage_pet_result['source_observed'] = True
        with self.assertRaisesRegex(AssertionError,'backfilled'): probe.verify_history(b)


class OfflineTests(unittest.IsolatedAsyncioTestCase):
    def test_pinned_latest_preimage_protected_rows_and_offline(self):
        reference,protected = probe.baseline()
        self.assertEqual(reference['player']['gold'],9100); self.assertEqual(len(protected),2)
        self.assertEqual(len(probe.OLD_IDS),4); self.assertEqual(bytes.fromhex(reference['pets']['1:5']['record_hex'])[96:100],b'\x28\0\0\0')
        state = probe.read_json(probe.ROOT/probe.OFFLINE); probe.verify_offline(state,139,138)
        for change in (dict(world={}),dict(retry=True),dict(retry=1),dict(connected=True),dict(ready=True),
                       dict(transport=dict(zone_connections=1,last_close=state['transport']['last_close']))):
            with self.subTest(change=change),self.assertRaises(AssertionError): probe.verify_offline(state|change,139,138)
        with self.assertRaises(AssertionError): probe.verify_offline(state,137,136)
        with patch.object(probe,'sha',return_value='changed'),self.assertRaises(AssertionError): probe.baseline()

    def test_historical_target_time_allowed_other_raw_and_business_strict(self):
        reference,_ = probe.baseline()
        def altered(key,offset):
            value = deepcopy(reference); row=value['pets'][key]; raw=bytearray.fromhex(row['record_hex']);raw[offset]^=1
            row.update(record_hex=raw.hex(),raw_hash=probe.hashlib.sha256(raw).hexdigest())
            row['origin'].update(record_hex=row['record_hex'],raw_hash=row['raw_hash'])
            return value
        for offset in range(120):
            value = altered('1:5',offset)
            if 96<=offset<100: probe.compare_assets(reference,value)
            else:
                with self.subTest(offset=offset),self.assertRaises((AssertionError,ValueError)): probe.compare_assets(reference,value)
        for offset in (92,96,97,98,99,100):
            with self.subTest(offset=offset),self.assertRaises(AssertionError): probe.compare_assets(reference,altered('1:0',offset))
        value=deepcopy(reference);value['pets']['1:5']['stats'][0]+=1
        with self.assertRaises(AssertionError): probe.compare_assets(reference,value)
        value=deepcopy(reference);value['player']['stats'][11]=14
        probe.compare_assets(reference,value)

    async def test_help_digest_invalid_args_are_offline(self):
        with patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
             patch.object(probe,'persistent_epoch',side_effect=AssertionError('Registry forbidden')), \
             patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit): probe.parser().parse_args(['--help'])
            with contextlib.redirect_stdout(io.StringIO()) as out: await probe.main(['--print-source-digest'])
            self.assertIn('source_digest',json.loads(out.getvalue()))
            with self.assertRaisesRegex(AssertionError,'Explicit root lease'): await probe.main([])
            with self.assertRaisesRegex(AssertionError,'Duplicate'): await probe.main(['--print-source-digest']*2)
            with self.assertRaisesRegex(AssertionError,'Digest cannot execute'): await probe.main(['--print-source-digest','--gateway-stopped'])

    def test_hashes_cover_all_local_helpers_gateway_four_files_and_fixed_evidence(self):
        sources = probe.hashes()
        self.assertTrue(set(probe.OWN)|set(probe.PINS) <= sources.keys())
        self.assertTrue({'gateway/standalone.py','gateway/storage_pet_session.py','gateway/storage_pet.py',
            'tests/browser/test_storage_gold_recovery.py','tests/browser/test_storage_stack_deposit_recovery.py',
            'tests/browser/test_skill_allocation_recovery.py','tools/check_storage_pet_live.py'} <= sources.keys())
        self.assertFalse(any('/var/' in n or 'config-cache' in n for n in sources))

    async def test_preflight_is_pure_checks_each_git_file_full_offline_and_fixed_epochs(self):
        sources = probe.hashes(); checked=[]
        argv = ['--preflight-only','--exclusive-root-lease','--allow-one-real-deposit','--gateway-stopped',
            '--stopped-gateway-pid','99080','--source-commit','synthetic-head','--source-digest',probe.source_digest(sources),
            '--offline-state',str(probe.ROOT/probe.OFFLINE),'--offline-state-sha256',probe.OFFLINE_SHA,
            '--expected-offline-epoch','139','--expected-close-epoch','138','--output','var/t535-offline-preflight-test']
        def committed(command,**kwargs):
            self.assertEqual(command[:2],['git','show']);name=command[2].split(':',1)[1]; checked.append(name)
            return (probe.ROOT/name).read_bytes()
        with patch.object(probe,'commit',return_value='synthetic-head'),patch.object(probe.subprocess,'check_output',side_effect=committed), \
             patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
             patch.object(probe,'persistent_epoch',side_effect=AssertionError('Registry forbidden')), \
             patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
            await probe.main(argv); self.assertEqual(set(checked),set(sources))
            for flag,value in (('--stopped-gateway-pid','99081'),('--expected-offline-epoch','137'),('--expected-close-epoch','136'),
                               ('--timeout','61'),('--output','var/not-t535'),('--offline-state-sha256','0'*64)):
                bad=list(argv)
                if flag in bad:bad[bad.index(flag)+1]=value
                else:bad.extend([flag,value])
                with self.subTest(flag=flag),self.assertRaises(AssertionError): await probe.main(bad)
            with patch.object(probe.subprocess,'check_output',return_value=b'changed'),self.assertRaisesRegex(AssertionError,'Committed'):
                await probe.main(argv)
        self.assertFalse((probe.ROOT/'var/t535-offline-preflight-test').exists())

    def test_wrapper_help_digest_invalid_args_do_not_start_ssh(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);marker=root/'ssh-called';fake=root/'ssh'
            fake.write_text('#!/bin/sh\ntouch "'+str(marker)+'"\nexit 99\n');fake.chmod(0o755)
            env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH'],LRMM_PYTHON=sys.executable,PYTHONDONTWRITEBYTECODE='1')
            for args,code in ((['--help'],0),(['--print-source-digest'],0),([],1),(['--print-source-digest','--gateway-stopped'],1)):
                result=subprocess.run(['sh',str(probe.ROOT/probe.OWN[2]),*args],env=env,capture_output=True,text=True,timeout=10)
                self.assertEqual(result.returncode,code,result.stderr);self.assertFalse(marker.exists())

    def test_final_budget_rejects_extras(self):
        good=dict(attempted=True,cut={'epoch':140},f7_writes=dict(open=2,deposit=1,pet_detail=1),f7_sends=dict(open=2,deposit=1,pet_detail=1),
            read_attempts=dict(open=2,pet_detail=1),trace_queue=[],send_epochs=[140],zone_sends={'105':2,'247':4})
        probe.verify_final_budget(SimpleNamespace(**good))
        for change in (dict(attempted=False),dict(zone_sends={'105':2,'247':4,'114':1}),dict(send_epochs=[140,141]),
                       dict(f7_writes=dict(open=3,deposit=1,pet_detail=1)),dict(read_attempts=dict(open=2,pet_detail=2))):
            with self.subTest(change=change),self.assertRaises(AssertionError): probe.verify_final_budget(SimpleNamespace(**(good|change)))

    def test_frozen_source_head_and_offline_input(self):
        args=SimpleNamespace(offline_state=Path('offline'),offline_state_sha256='offline-sha')
        with patch.object(probe,'hashes',return_value={'a':'one'}) as hashes,patch.object(probe,'commit',return_value='head') as head, \
             patch.object(probe,'sha',return_value='offline-sha') as sha:
            probe.frozen_inputs(args,{'a':'one'},'head')
            for mocked,bad,good in ((hashes,{'a':'two'},{'a':'one'}),(head,'changed','head'),(sha,'changed','offline-sha')):
                mocked.return_value=bad
                with self.assertRaises(AssertionError):probe.frozen_inputs(args,{'a':'one'},'head')
                mocked.return_value=good

    async def test_cleanup_records_real_complete_or_incomplete_close(self):
        for complete in (True,False):
            b=SimpleNamespace(armed=True,desired=True,epoch=141,client=SimpleNamespace(connections=[]),tasks=[],
                phase='online',world={},ready=True,last_connection_close=None)
            async def logout():
                b.last_connection_close=dict(epoch=141,complete=complete,roles=['login','manager','zone'])
                b.client=b.world=None;b.ready=False;b.phase='offline'
            b.logout=logout;report=dict(status='passed');recorded=[]
            await probe.cleanup_owned(b,report,recorded.append)
            self.assertTrue(report['ended_offline']);self.assertEqual(report['normal_close_verified'],complete)
            self.assertEqual(report['status'],'passed' if complete else 'failed')
            self.assertEqual(recorded,['before_normal_close','final_offline'])


if __name__=='__main__': unittest.main()
