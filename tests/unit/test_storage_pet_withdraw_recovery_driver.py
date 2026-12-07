"""T539 synthetic transport only: temporary runtime before init; sockets banned."""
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

SPEC = importlib.util.spec_from_file_location('t539_probe',_paths.ROOT/'tests/browser/test_storage_pet_withdraw_recovery.py')
probe = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(probe)


def inventory_body(rows):
    return bytes((0x68,len(rows)))+b''.join(bytes((r['slot'],))+packet(r,'pocket')[3:] for r in rows.values())+b'\x00'


def catalog(stored=True):
    source = probe.baseline()[2]; raw = bytes.fromhex(source['record_hex'])
    row = (b'\x00'+raw[2:4]+raw[4:29].split(b'\0')[0]+b'\0'
        +struct.pack('<HBBBHB',source['level'],source['sex'],raw[91],0,0,source['variant'])) if stored else b''
    return b'\xf8\x09\x00\x3c'+bytes((int(stored),))+row+b'\x3c\x00'+struct.pack('<I',4199999900)


class BoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')); guard.start(); self.addCleanup(guard.stop)
        with patch.object(test_standalone,'StandaloneBridge',probe.Probe): await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.reference,self.protected,self.target = probe.baseline(); b = self.b; b.target_reference = deepcopy(self.target)
        b._selected_character = deepcopy(probe.IDENTITY); b.client.character.update(**probe.IDENTITY,type=0); b.client.zone_connections = 1
        b.world.update(deepcopy(self.reference)); self.environment()
        b.pet_snapshot = PetSnapshot(); b.reset_owner_pet_entry(); b.reset_starter_reward_entry(); b.reset_storage_entry()
        b.gold_context = (b.epoch,b.client,b.world)
        b.entry_packets = [r for r in b.entry_packets if r['opcode'] == 0x66]; b.initial_entry_complete.clear()
        for row in self.reference['pets'].values(): await self.receive(b'\x67'+bytes.fromhex(row['record_hex']))
        await self.receive(inventory_body(self.reference['inventory']['pocket']))
        b.client.zone.trace = b.trace; b.install_send_guard(b.client); b.zone_sends.clear(); self.frames.clear(); b.desired = True
        await b.api_post('/api/storage/open',dict(epoch=b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog()); f = b.storage_session_view()
        await b.api_post('/api/storage/pet_detail',dict(epoch=b.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],
            generation=f['generation'],revision=f['state']['revision'],slot=0,expected=deepcopy(f['state']['catalog']['pets']['0'])))
        await self.receive(b'\xf8\x07\x08\x00'+bytes.fromhex(self.target['record_hex'])); f = b.storage_session_view()
        row = f['state']['pet_details']['0']
        self.obj = dict(epoch=b.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],direction='withdraw',source_slot=0,expected_source={k:row[k] for k in ('record_hex','raw_hash')})
        self.destination = b'\x67\x01\x05'+bytes.fromhex(row['record_hex'])[2:]
        b.asset_reference = deepcopy(probe.verify_assets(b,self.reference))

    def environment(self):
        b = self.b; b.world['entities'] = {'5:7':dict(key='5:7',id=7,kind=5,resource=84,cell=[72,82])}
        b.latest[0].update(cell=[75,91],target=[75,91],position_valid=True,position_requires_resync=False,budget=4)
        b.world['combat'] = {'target':None}; b.motion_proof = True; b.width = b.height = 256; b.flags = bytes(65536)
        b.world['map_collision'] = dict(status='active',epoch=b.epoch,map='057',width=256,height=256,flags_b64=base64.b64encode(b.flags).decode())

    async def asyncTearDown(self): await fixture.PetSummonSessionTests.asyncTearDown(self)
    async def receive(self,body): await self.b.on_packet(body,200+self.b.skill_rx_seq)
    async def send(self):
        self.b.arm(self.obj); result = await self.b.api_post('/api/storage/pet',self.obj); self.assertEqual(result['status'],'pending')
    async def cut(self,body=None):
        await self.send()
        with self.assertRaises(ConnectionResetError): await self.receive(body or self.destination)
        self.assertIsNotNone(self.b.cut)

    async def test_actual_production67_cut_blocks_buffered_F80700(self):
        await self.send(); previous = self.b.skill_rx_seq; dispatched = []
        async def buffer():
            for body in (self.destination,b'\xf8\x07\x00\x00'):
                dispatched.append(body); await self.receive(body)
        with self.assertRaises(ConnectionResetError): await buffer()
        self.assertEqual(dispatched,[self.destination]); self.assertTrue(self.aborted)
        c = self.b.cut; op = c['operation']; self.assertEqual((op['status'],op['destination_observed'],op['source_observed']),('pending',True,False))
        self.assertEqual(c['receive_sequence'],previous+1); self.assertEqual(c['write_barrier'],previous)
        self.assertEqual(c['body_hex'],self.destination.hex()); self.assertEqual(c['source_intent'],self.obj)
        self.assertEqual(c['storage']['state'],c['source_storage_state']); self.assertIn('1:5',c['public']['pets'])
        self.assertNotIn('1:5',c['source_public']['pets']); self.assertEqual(c['state']['storage_pet_operation'],op)
        self.assertEqual([r['opcode'] for r in self.b.entry_packets],[0x66,*([0x67]*5),0x68])
        self.assertEqual(self.b.operation_packets[-1]['phase'],'operation'); self.assertEqual(len(self.frames),3)

    async def test_actual_time_four_bytes_saved_full(self):
        raw = bytearray(self.destination); raw[97:101] = b'\x01\x02\x03\x04'; await self.cut(bytes(raw))
        self.assertEqual(self.b.cut['record_comparison']['packet_time_offsets'],[96,97,98,99])
        self.assertEqual(self.b.cut['operation']['destination_record_hex'],raw[1:].hex())
        self.assertEqual(self.b.world['pets']['1:5']['record_hex'],raw[1:].hex())
        self.assertEqual(self.b.cut['source_intent']['expected_source'],self.obj['expected_source'])

    async def test_source_F80700_first_stops(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xf8\x07\x00\x00')
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired); self.assertTrue(self.aborted)

    async def test_refusal_stops_no_replay(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(b'\xf8\x07\x06')
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'rejected')
        with self.assertRaises(AssertionError): await self.b.transfer_storage_pet(self.obj)

    async def test_non_time_destination_difference_rejected(self):
        await self.send(); raw = bytearray(self.destination); raw[93] ^= 1
        with self.assertRaises(probe.BoundaryError): await self.receive(bytes(raw))
        self.assertIsNone(self.b.cut); self.assertEqual(self.b.storage_pet_operation_view()['status'],'conflict')

    async def test_non_target_full_assets_changed_before_cut(self):
        await self.send(); self.b.world['inventory']['pocket']['2']['count'] -= 1
        with self.assertRaises(probe.BoundaryError): await self.receive(self.destination)
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_attempt_consumed_before_validation(self):
        self.b.arm(self.obj); self.b.storage_state.pet_details['0']['raw_hash'] = '0'*64
        with self.assertRaises(ValueError): await self.b.transfer_storage_pet(self.obj)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_pet(self.obj)
        self.assertEqual(self.b.f7_writes['withdraw'],0)

    async def lock_change(self,source):
        self.b.arm(self.obj); lock = self.b.client.zone.lock; await lock.acquire()
        task = asyncio.create_task(self.b.transfer_storage_pet(self.obj))
        for _ in range(20):
            await asyncio.sleep(0)
            if self.b.storage_pet_pending: break
        if source: self.b.storage_state.pet_details['0']['raw_hash'] = '0'*64
        else: self.b.world['inventory']['pocket']['2']['count'] -= 1
        lock.release(); await task
        self.assertEqual(self.b.f7_writes['withdraw'],0); self.assertFalse(self.b.desired)

    async def test_write_lock_source_revalidation(self): await self.lock_change(True)
    async def test_write_lock_full_assets_revalidation(self): await self.lock_change(False)

    async def test_cancel_drain_consumes_attempt(self):
        entered = asyncio.Event()
        async def block(): entered.set(); await asyncio.Event().wait()
        self.drain_hook = block; self.b.arm(self.obj); task = asyncio.create_task(self.b.transfer_storage_pet(self.obj))
        await asyncio.wait_for(entered.wait(),1); task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(self.b.f7_writes['withdraw'],1)
        with self.assertRaises(AssertionError): await self.b.transfer_storage_pet(self.obj)

    async def test_forbidden_actions_and_old_ids(self):
        for change in [*(dict(request_id=r) for r in probe.OLD_IDS),dict(direction='deposit'),dict(source_slot=5),dict(target_slot=5),
                       dict(expected_source=self.obj['expected_source']|{'raw_hash':'0'*64})]:
            with self.assertRaises(AssertionError): self.b.arm(self.obj|change)
        for body in (b'\x72',bytes.fromhex('f707060105'),bytes.fromhex('f707060201'),bytes.fromhex('f7070a0164000000')):
            with self.assertRaises(AssertionError): await self.b.client.send_guarded(body,lambda:True)
        await self.send()
        with self.assertRaises(AssertionError): await self.b.client.send_guarded(bytes.fromhex('f707060200'),lambda:True)

    async def test_unique_current_detail_required(self):
        self.b.observed_packets = [p for p in self.b.observed_packets if not p.get('body_hex','').startswith('f8070800')]
        with self.assertRaisesRegex(AssertionError,'Unique fresh'): self.b.arm(self.obj)
        self.assertFalse(self.b.attempted)

    async def test_missing_boundary_timeout_and_extra_reconnect_stop(self):
        await self.send()
        async def immediate(_): pass
        with patch('storage_pet_session.asyncio.sleep',immediate): await self.timers.pop()
        self.assertFalse(self.b.desired); self.assertIsNone(self.b.cut)

    async def test_full68_is_not_ACK(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError): await self.receive(inventory_body(self.reference['inventory']['pocket']))
        self.assertIsNone(self.b.cut)

    async def test_nonallowlisted_body_never_saved_before_or_during_operation(self):
        body = b'\x00synthetic-private-payload'
        await self.receive(body)
        self.assertNotIn('body_hex',self.b.observed_packets[-1])
        self.assertEqual(self.b.observed_packets[-1]['size'],len(body))
        await self.send(); await self.receive(body)
        self.assertNotIn('body_hex',self.b.operation_packets[-1])
        self.assertNotIn(body.hex(),json.dumps(self.b.observed_packets+self.b.operation_packets))
        with self.assertRaises(ConnectionResetError): await self.receive(self.destination)
        self.assertEqual(self.b.operation_packets[-1]['body_hex'],self.destination.hex())

    async def test_identity_drift_stops_without_cut(self):
        await self.send(); self.b.client.character['name'] = 'wrong'
        with self.assertRaises(probe.BoundaryError): await self.receive(self.destination)
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired); self.assertTrue(self.aborted)

    async def test_stale_sequence_cannot_supply_cut(self):
        await self.send(); self.b.skill_rx_seq -= 1
        # Production owner can change, but stale observer cannot claim evidence.
        with self.assertRaises(probe.BoundaryError): await self.receive(self.destination)
        self.assertIsNone(self.b.cut); self.assertFalse(self.b.desired)

    async def test_owned_abort_never_replacement_zone(self):
        await self.send(); old = self.b.client.zone
        self.b.client.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=lambda:self.fail('Replacement aborted'))))
        with self.assertRaises(probe.BoundaryError): await self.receive(self.destination)
        self.assertFalse(self.aborted); self.b.client.zone = old

    async def test_cut_file_and_checkpoint_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            self.b.output = Path(directory).resolve(); await self.send()
            self.b.checkpoint = lambda:(_ for _ in ()).throw(OSError('synthetic disk'))
            with self.assertRaises(OSError): await self.receive(self.destination)
            self.assertEqual(probe.read_json(self.b.output/'cut.json'),self.b.cut)
            self.assertTrue(self.aborted); self.assertFalse(self.b.desired); self.b.output = None

    async def test_reentry_six67_empty08_old_receipt_isolated(self):
        await self.cut(); b = self.b; old = b.storage_pet_pending
        b.set_phase('reconnecting'); self.assertTrue(b.desired); b.epoch += 1; b.entry_generation += 1
        b.ready = b.loaded = False; b.phase = 'entering'; b.world = None
        entry = json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())
        body = bytearray(next(bytes.fromhex(x) for x in entry['entry_packets'] if x.startswith('66')))
        body[7:20] = probe.IDENTITY['name'].encode().ljust(13,b'\0'); body[20] = 0
        await self.receive(bytes(body)); b.world.update({k:deepcopy(v) for k,v in self.reference.items() if k != 'pets'})
        self.environment(); b.reset_owner_pet_entry()
        for row in self.reference['pets'].values(): await self.receive(b'\x67'+bytes.fromhex(row['record_hex']))
        await self.receive(self.destination); await self.receive(inventory_body(self.reference['inventory']['pocket']))
        b.seen.update({0x66,0x68,0x4a,0x46,0x44,0xce}); b.ready = b.loaded = True; b.phase = 'online'; b.retry = b.withdraw_retry+1
        probe.verify_assets(b,b.asset_reference,withdrawn=True); probe.verify_history(b)
        await b.api_post('/api/storage/open',dict(epoch=b.epoch,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=84))
        await self.receive(catalog(False)); probe.verify_history(b)
        async def immediate(_): pass
        timers,self.timers = self.timers,[]; self.aborted = False
        with patch('storage_pet_session.asyncio.sleep',immediate):
            for timer in timers: await timer
        b._recover_storage(old['context'],old); probe.verify_history(b); self.assertFalse(self.aborted)
        self.assertEqual([r['opcode'] for r in b.entry_packets if r['epoch'] == b.epoch],[0x66,*([0x67]*6),0x68])
        self.assertEqual(len(self.frames),4); self.assertEqual(b.f7_writes,dict(open=2,withdraw=1,pet_detail=1))
        b.last_connection_close = dict(epoch=b.cut['epoch'],complete=True,roles=['login','manager','zone'])
        b.selections = [dict(automatic=False),dict(automatic=True)]; b.zone_sends['105'] = 2
        probe.verify_recovered(b,b.asset_reference,b.world['entities']['5:7'])
        for attr,bad in [('retry',b.retry+1),('entry_packets',b.entry_packets+[b.entry_packets[-2]])]:
            original = getattr(b,attr); setattr(b,attr,bad)
            with self.assertRaises(AssertionError): probe.verify_recovered(b,b.asset_reference,b.world['entities']['5:7'])
            setattr(b,attr,original)
        b._storage_pet_result['source_observed'] = True
        with self.assertRaises(AssertionError): probe.verify_history(b)
        b.set_phase('reconnecting'); self.assertFalse(b.desired)


class OfflineTests(unittest.IsolatedAsyncioTestCase):
    def test_baseline_and_all_nonaddress_nontime_bytes(self):
        reference,_,source = probe.baseline(); original = probe.read_json(probe.ROOT/probe.REPORT)['cut']['source_public']['pets']['1:5']
        for offset in range(120):
            value = deepcopy(reference); row = deepcopy(original); raw = bytearray.fromhex(row['record_hex']); raw[offset] ^= 1
            row.update(record_hex=raw.hex(),raw_hash=probe.hashlib.sha256(raw).hexdigest()); row['origin'].update(record_hex=row['record_hex'],raw_hash=row['raw_hash'])
            value['pets']['1:5'] = row
            if 96 <= offset < 100: probe.compare_assets(reference,value,withdrawn=True,source=source)
            else:
                with self.subTest(offset=offset),self.assertRaises((AssertionError,ValueError)): probe.compare_assets(reference,value,withdrawn=True,source=source)
        value = deepcopy(reference); value['pets']['1:5'] = deepcopy(original); value['pets']['1:5']['stats'][0] += 1
        with self.assertRaises(AssertionError): probe.compare_assets(reference,value,withdrawn=True,source=source)
        for offset in (92,96,97,98,99,100):
            value = deepcopy(reference); row = value['pets']['1:0']; raw = bytearray.fromhex(row['record_hex']); raw[offset] ^= 1
            row.update(record_hex=raw.hex(),raw_hash=probe.hashlib.sha256(raw).hexdigest()); row['origin'].update(record_hex=row['record_hex'],raw_hash=row['raw_hash'])
            with self.assertRaises(AssertionError): probe.compare_assets(reference,value)

    async def test_help_digest_preflight_no_probe_registry_socket_output(self):
        sources = probe.hashes(); checked = []
        argv = ['--preflight-only','--exclusive-root-lease','--allow-one-real-withdraw','--gateway-stopped',
            '--stopped-gateway-pid','99080','--source-commit','synthetic-head','--source-digest',probe.source_digest(sources),
            '--offline-state',str(probe.ROOT/probe.OFFLINE),'--offline-state-sha256',probe.OFFLINE_SHA,
            '--expected-offline-epoch','142','--expected-close-epoch','141','--output','var/t539-offline-preflight-test']
        def committed(command,**kwargs):
            self.assertEqual(command[:2],['git','show']); name = command[2].split(':',1)[1]; checked.append(name); return (probe.ROOT/name).read_bytes()
        with patch.object(probe,'commit',return_value='synthetic-head'),patch.object(probe.subprocess,'check_output',side_effect=committed), \
             patch.object(probe,'Probe',side_effect=AssertionError('Constructor forbidden')), \
             patch.object(probe,'persistent_epoch',side_effect=AssertionError('Registry forbidden')), \
             patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')):
            await probe.main(argv); self.assertEqual(set(checked),set(sources))
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit): probe.parser().parse_args(['--help'])
            with contextlib.redirect_stdout(io.StringIO()) as out: await probe.main(['--print-source-digest'])
            self.assertIn('source_digest',json.loads(out.getvalue()))
            for flag,value in (('--expected-offline-epoch','139'),('--expected-close-epoch','138'),('--stopped-gateway-pid','99081'),
                               ('--output','var/not-t539'),('--offline-state-sha256','0'*64)):
                bad = list(argv); bad[bad.index(flag)+1] = value
                with self.subTest(flag=flag),self.assertRaises(AssertionError): await probe.main(bad)
            with patch.object(probe.subprocess,'check_output',return_value=b'changed'),self.assertRaisesRegex(AssertionError,'Committed'): await probe.main(argv)
            with self.assertRaisesRegex(AssertionError,'Duplicate'): await probe.main(['--print-source-digest']*2)
            with self.assertRaisesRegex(AssertionError,'Digest cannot execute'): await probe.main(['--print-source-digest','--gateway-stopped'])
        state = probe.read_json(probe.ROOT/probe.OFFLINE); state['retry'] = 0
        with self.assertRaises(AssertionError): probe.verify_offline(state,142,141)
        self.assertFalse((probe.ROOT/'var/t539-offline-preflight-test').exists())
        self.assertTrue(set(probe.OWN)|set(probe.PINS) <= sources.keys())
        self.assertTrue({'gateway/standalone.py','gateway/storage_pet_session.py','tests/browser/test_storage_gold_recovery.py',
            'tests/browser/test_storage_pet_deposit_recovery.py','tools/check_storage_pet_live.py'} <= sources.keys())

    def test_wrapper_no_ssh_for_offline_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); marker = root/'ssh-called'; fake = root/'ssh'
            fake.write_text('#!/bin/sh\ntouch "'+str(marker)+'"\nexit 99\n'); fake.chmod(0o755)
            env = dict(os.environ,PATH=str(root)+':'+os.environ['PATH'],LRMM_PYTHON=sys.executable,PYTHONDONTWRITEBYTECODE='1')
            for args,code in ((['--help'],0),(['--print-source-digest'],0),([],1)):
                result = subprocess.run(['sh',str(probe.ROOT/probe.OWN[2]),*args],env=env,capture_output=True,text=True,timeout=10)
                self.assertEqual(result.returncode,code,result.stderr); self.assertFalse(marker.exists())

    def test_budget_and_frozen_inputs(self):
        good = dict(attempted=True,cut={'epoch':143},f7_writes=dict(open=2,withdraw=1,pet_detail=1),f7_sends=dict(open=2,withdraw=1,pet_detail=1),
            read_attempts=dict(open=2,pet_detail=1),trace_queue=[],send_epochs=[143],zone_sends={'105':2,'247':4})
        probe.verify_final_budget(SimpleNamespace(**good))
        for change in (dict(zone_sends={'105':2,'247':5}),dict(send_epochs=[143,144]),dict(read_attempts=dict(open=2,pet_detail=2))):
            with self.assertRaises(AssertionError): probe.verify_final_budget(SimpleNamespace(**(good|change)))
        args = SimpleNamespace(offline_state=Path('offline'),offline_state_sha256='sha')
        with patch.object(probe,'hashes',return_value={'a':'one'}),patch.object(probe,'commit',return_value='head'),patch.object(probe,'sha',return_value='sha'):
            probe.frozen_inputs(args,{'a':'one'},'head')
            with self.assertRaises(AssertionError): probe.frozen_inputs(args,{'a':'two'},'head')

    async def test_cleanup_complete_and_incomplete(self):
        for complete in (True,False):
            b = SimpleNamespace(armed=True,desired=True,epoch=144,client=SimpleNamespace(connections=[]),tasks=[],phase='online',world={},ready=True,last_connection_close=None)
            async def logout():
                b.last_connection_close = dict(epoch=144,complete=complete,roles=['login','manager','zone'])
                b.client=b.world=None; b.ready=False; b.phase='offline'; b.epoch=145
            b.logout=logout; report=dict(status='passed'); recorded=[]
            await probe.cleanup_owned(b,report,recorded.append)
            self.assertTrue(report['ended_offline']); self.assertEqual(report['normal_close_verified'],complete)
            self.assertEqual(report['status'],'passed' if complete else 'failed'); self.assertEqual(recorded,['before_normal_close','final_offline'])


if __name__ == '__main__': unittest.main()
