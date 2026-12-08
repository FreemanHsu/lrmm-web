"""T644 offline synthetic transport only; production payment/BE/owner dispatch.
No network/config/browser/cache access; archived full T641 assets are read-only.
"""
import _paths
import asyncio
import base64
from copy import deepcopy
import json
from pathlib import Path
import socket
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import importlib.util
spec=importlib.util.spec_from_file_location('t644_recovery_driver',_paths.ROOT/'tests/browser/test_pet_revive_payment_recovery.py')
d=importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
import bridge
import standalone
from client import Connection, GameClient

UUID='00000000-0000-4000-8000-000000000001'
QUERY='00000000-0000-4000-8000-000000000002'


def baseline():
    r=d.read(d.ROOT/d.REPORT)
    return deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.output=Path(self.tmp.name).resolve()
        for m in (bridge,standalone):
            p=patch.object(m,'RUNTIME',self.output); p.start(); self.addCleanup(p.stop)
        p=patch.object(socket,'socket',side_effect=AssertionError('Unit network forbidden')); p.start(); self.addCleanup(p.stop)
        self.timers=[]; self.frames=[]; self.aborts=[]
    async def asyncTearDown(self):
        for timer in self.timers: timer.close()
    def client(self,b):
        token=object()
        async def drain():
            hook=getattr(self,'drain_hook',None)
            if hook: await hook()
        writer=SimpleNamespace(write=self.frames.append,drain=drain,transport=SimpleNamespace(abort=lambda:self.aborts.append(token)))
        zone=Connection(None,writer,0,'zone',b.trace)
        c=SimpleNamespace(zone=zone,_closed=False,character=dict(slot=2,name='1707120702',type=0,pets=[]))
        c.send_guarded=lambda payload,guard:GameClient.send_guarded(c,payload,guard)
        return c,token
    async def install(self,b,s,epoch):
        b.client,token=self.client(b); b.epoch=epoch; b.entry_generation+=1
        b.world=deepcopy(s['world']); b.latest={x['slot']:deepcopy(x) for x in s['latest']}
        c=b.world['map_collision']; c.update(epoch=epoch,entry_generation=b.entry_generation)
        b.width=b.height=256; b.flags=base64.b64decode(c['flags_b64']); b.phase='online'
        b.ready=b.loaded=b.desired=True; b.seen=set(standalone.REQUIRED); b.packet_counts={}
        b.task=self.timers.append; b._starter_reward_bind()
        records=deepcopy(b.world['pets']); b.reset_owner_pet_entry(); b.reset_pet_revive_entry()
        from pet_snapshot import PetSnapshot
        b.pet_snapshot=PetSnapshot()
        for row in records.values(): await b.on_packet(b'\x67'+bytes.fromhex(row['record_hex']),10)
        b.pet_snapshot.finish(); b.world['pets_snapshot_complete']=True
        b.gold_context=(b.epoch,b.client,b.world)
        return token
    async def probe(self):
        b=d.Probe(self.output); await self.install(b,baseline(),265)
        s=b.state(); body=d.live.expected_post(d.OPEN,s,b.epoch,dict(request_id=QUERY))
        await b.api_post(d.OPEN,body)
        n=d.live.npc(b.state(),near=True)
        await b.on_packet(bytes([0x9c,n['id'],0,100]),11)
        self.frames.clear()
        return b,{k:deepcopy(b.world[k]) for k in d.live.FIELDS}
    async def start(self,b):
        body=d.payment_body(b.state(),UUID); b.arm(body); await b.api_post(d.PAY,body); return body
    async def cut(self,b):
        with self.assertRaisesRegex(ConnectionResetError,'Controlled cut'):
            await b.on_packet(b'\xbe'+struct.pack('<I',1717867),12)
    async def test_production_be_applied_pending_and_buffered_a4_discarded(self):
        b,ref=await self.probe(); body=await self.start(b); reached=[]
        async def batch():
            await b.on_packet(b'\xbe'+struct.pack('<I',1717867),12)
            reached.append('A4'); await b.on_packet(b'\xa4\x02',13)
        with self.assertRaisesRegex(ConnectionResetError,'Controlled cut'): await batch()
        self.assertEqual(reached,[]); self.assertEqual(b.world['player']['gold'],1717867)
        self.assertEqual(b.world['pets'],ref['pets']); self.assertEqual(b.cut['operation']['status'],'pending')
        self.assertTrue(b.bound_operation['pure']._gold_observed); self.assertIsNone(b.bound_operation['pure']._state)
        self.assertEqual(len(self.frames),1)  # Connection wrote one real encoded frame to the synthetic writer.
        self.assertEqual(b.bound_operation['pure'].payload,bytes([0x9f,body['expected_service']['npc'],100,2]))
        self.assertEqual(b.payment_sends,1); self.assertEqual(len(self.aborts),1)
        self.assertEqual(d.read(self.output/'cut.json'),b.cut)
    async def test_be_inside_real_drain_cut_seals_history_without_completed_trace(self):
        for late_trace in (False,True):
            b,ref=await self.probe()
            state=baseline(); state['world']['player']['gold']=1717867
            raw=bytearray.fromhex(state['world']['pets']['1:2']['record_hex']); raw[30]=0
            state['world']['pets']['1:2']['record_hex']=raw.hex()
            async def drain_be():
                try: await b.on_packet(b'\xbe'+struct.pack('<I',1717867),12)
                except ConnectionResetError:
                    if not late_trace: raise
                    b.set_phase('reconnecting',reason='ConnectionResetError')
                    await self.install(b,state,266)
                    # Return normally: the real Connection now invokes its late trace.
            self.drain_hook=drain_be
            body=await self.start(b)
            self.drain_hook=None
            self.assertEqual(len(self.frames),1); self.assertEqual(b.guard_approved,1)
            self.assertEqual(b.payment_sends,int(late_trace)); self.assertEqual(b.cut['payment_sends'],0)
            self.assertEqual(b.cut['operation']['status'],'pending')
            self.assertEqual(b.prior_intent_evidence['status'],'unconfirmed')
            self.assertEqual(b.bound_operation['pure']._state,'unconfirmed')
            if not late_trace: await self.install(b,state,266)
            d.verify_recovered(b,ref)
            self.assertEqual(b.send_trace_timing,
                [dict(write_epoch=265,observed_epoch=266,after_cut=True)] if late_trace else [])
            with self.assertRaises(AssertionError): await b.api_post(d.PAY,body)
            self.assertEqual(len(self.frames),1)
    async def test_be_while_waiting_real_write_lock_never_cuts_or_writes(self):
        b,ref=await self.probe(); body=d.payment_body(b.state(),UUID); b.arm(body)
        await b.client.zone.lock.acquire()
        pending=asyncio.create_task(b.api_post(d.PAY,body))
        try:
            while b.bound_operation is None: await asyncio.sleep(0)
            with self.assertRaises(d.old.BoundaryError):
                await b.on_packet(b'\xbe'+struct.pack('<I',1717867),12)
        finally: b.client.zone.lock.release()
        await pending
        self.assertIsNone(b.cut); self.assertEqual(b.guard_approved,0)
        self.assertEqual(self.frames,[]); self.assertEqual(b.payment_sends,0)
        self.assertEqual(b.bound_operation['receipt']['result']['status'],'unconfirmed')
    async def test_a4_first_or_wrong_first_be_is_not_requested_cut(self):
        for frame in (b'\xa4\x02',b'\xbe'+struct.pack('<I',1717866),b'\xbe'+struct.pack('<I',1718891)):
            b,ref=await self.probe(); await self.start(b)
            with self.subTest(frame=frame.hex()),self.assertRaises(d.old.BoundaryError): await b.on_packet(frame,12)
            self.assertIsNone(b.cut); self.assertFalse(b.desired); self.assertEqual(b.payment_sends,1)
    async def test_exact_current_preimage_and_single_invocation(self):
        for change in ('gold','bag','other_pet','target','epoch','client','zone'):
            b,ref=await self.probe(); body=d.payment_body(b.state(),UUID); b.arm(body)
            if change=='gold': b.world['player']['gold']-=1
            elif change=='bag': b.world['inventory']['pocket']['2']['count']-=1
            elif change=='other_pet': b.world['pets']['1:0']['hp']-=1
            elif change=='target': b.world['pets']['1:2']['generation']+=1
            elif change=='epoch': b.epoch+=1
            elif change=='client': b.client,_=self.client(b)
            else: b.client.zone=self.client(b)[0].zone
            with self.subTest(change=change),self.assertRaises(AssertionError): await b.api_post(d.PAY,body)
            self.assertEqual(b.payment_sends,0)
        b,ref=await self.probe(); body=await self.start(b)
        with self.assertRaises(AssertionError): await b.api_post(d.PAY,body)
        self.assertEqual(b.payment_sends,1)
    async def test_owned_abort_never_closes_replacement(self):
        b,ref=await self.probe(); await self.start(b); b.client,_=self.client(b)
        self.aborts.clear()
        with self.assertRaises(d.old.BoundaryError): await b.on_packet(b'\xbe'+struct.pack('<I',1717867),12)
        self.assertEqual(self.aborts,[])
    async def test_actual_history_reset_never_upgrades_and_only_target2_changes(self):
        b,ref=await self.probe(); await self.start(b); await self.cut(b)
        b.set_phase('reconnecting',reason='ConnectionResetError')
        self.assertEqual(b.prior_intent_evidence['status'],'unconfirmed')
        state=baseline(); state['world']['player']['gold']=1717867
        raw=bytearray.fromhex(state['world']['pets']['1:2']['record_hex']); raw[30]=0
        state['world']['pets']['1:2']['record_hex']=raw.hex()
        await self.install(b,state,266)
        d.verify_recovered(b,ref)
        self.assertEqual(b.payment_sends,1); self.assertEqual(b.state()['pet_revive_operations'],[])
        for change in ('gold','bag','other_pet','target','history'):
            saved=deepcopy(b.world); history=deepcopy(b.pet_revive_operation)
            if change=='gold': b.world['player']['gold']+=1
            elif change=='bag': b.world['inventory']['pocket']['4']['item']+=1
            elif change=='other_pet': b.world['pets']['1:1']['hp']-=1
            elif change=='target': b.world['pets']['1:2']['variant']=1
            else: b.pet_revive_operation['status']='confirmed'
            with self.subTest(change=change),self.assertRaises(AssertionError): d.verify_recovered(b,ref)
            b.world=saved; b.pet_revive_operation=history
        with self.assertRaises(AssertionError): await b.api_post(d.PAY,b.intent)
    async def test_positive_current_quote_target_and_full_source_only(self):
        b,ref=await self.probe(); s=deepcopy(b.state()); body=d.payment_body(s,UUID)
        self.assertEqual(body['pocket_slot'],2); self.assertEqual(body['expected_fee'],1024)
        for field,value in (('pocket_slot',1),('expected_fee',True),('extra',1),('epoch',264)):
            invalid=deepcopy(body); invalid[field]=value
            with self.subTest(field=field),self.assertRaises(AssertionError): b.arm(invalid)
        s['pet_revive_service']['service']['tax_ratio_raw']=0
        for q in s['pet_revive_service']['quotes']: q['fee']=0
        with self.assertRaises(AssertionError): d.payment_body(s,UUID)


class InputsTests(unittest.TestCase):
    def test_pinned_full_baseline_and_historical_not_fresh(self):
        ref,h=d.historical(); self.assertEqual(ref['player']['gold'],1718891)
        self.assertEqual(ref['inventory']['pocket']['2']['count'],9)
        self.assertEqual(ref['inventory']['pocket']['3']['item'],5905)
        self.assertEqual(ref['pets']['1:2']['variant'],1)
        with self.assertRaises(AssertionError): d.live.offline(d.read(d.ROOT/d.TERMINAL),264)
        with patch.dict(d.PINS,{d.PROOF:'0'*64}):
            with self.assertRaises(AssertionError): d.historical()
    def test_no_replay_no_resync_budget_cleanup_only(self):
        for forbidden in (d.PAY,d.OPEN,d.SELECT,d.LOGIN,d.live.RESYNC,d.live.MOVE):
            b=d.Budget()
            for path in (d.LOGIN,d.SELECT,d.OPEN,d.PAY): b.claim(path,{}, {})
            with self.assertRaises(AssertionError): b.claim(forbidden,{}, {})
            self.assertTrue(b.poisoned); b.claim(d.LOGOUT,{}, {})
            with self.assertRaises(AssertionError): b.claim(d.LOGOUT,{}, {})
    def test_source_input_pid_lease_boundary_and_no_implicit_execution(self):
        with self.assertRaises(AssertionError): d.main([])
        with tempfile.TemporaryDirectory() as tmp:
            fresh=d.read(d.ROOT/d.TERMINAL); fresh['retry']=0; fresh['transport']['last_close']=None
            state=Path(tmp)/'state.json'; state.write_text(json.dumps(fresh)); lease=Path(tmp)/'lease.json'
            a=SimpleNamespace(source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest=d.digest({}),
                before_epoch=264,probe_pid=321,exclusive_root_lease=True,offline_state=str(state),
                offline_state_sha256=d.sha(state),root_lease=str(lease))
            proof=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
                source_commit=a.source_commit,loaded_gateway_commit=a.source_commit,probe_pid=321,before_offline_epoch=264,
                offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
                baseline_source_commit=d.BASE_COMMIT,baseline_bindings=d.PINS,purpose='T644',expected_end='normal owned close')
            lease.write_text(json.dumps(proof)); a.root_lease_sha256=d.sha(lease)
            with patch.object(d,'hashes',return_value={}),patch.object(d.t,'head',return_value='a'*40):
                d.preflight(a)
                a.probe_pid=322
                with self.assertRaises(AssertionError): d.preflight(a)
                a.probe_pid=321; a.offline_state_sha256='0'*64
                with self.assertRaises(AssertionError): d.preflight(a)


if __name__=='__main__': unittest.main()
