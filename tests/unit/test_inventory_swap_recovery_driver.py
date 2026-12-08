"""T636 unit-only fixtures; no network, shared cache, live preflight or browser."""
import _paths
import asyncio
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
import test_inventory_swap_recovery as d
import bridge
import standalone


def bundle():
    r = d.read(d.ROOT/'docs/evidence/t634-inventory-swap-actual01/report.json')
    p = d.read(d.ROOT/'docs/evidence/t634-root-verification-01.json')
    return r,deepcopy(r['terminal_state']),p,dict(report_sha=d.REPORT_SHA,
        terminal_sha=p['terminal_sha256'],source_commit=d.BASE_COMMIT)


def baseline():
    r,s,p,kw = bundle(); ref,h = d.baseline_reference(r,s,p,**kw)
    state = deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    state['world']['inventory_operation'] = state['world']['inventory_previous'] = None
    return ref,state


def delta(row):
    return bytes([0x85,row['slot'],1])+struct.pack('<HHBBIBB',*(row[k] for k in
        ('item','count','option','option_level','duration','synergy','synergy_level')))


class Client:
    def __init__(self,b):
        self.b=b; self.sends=[]; self.aborts=0; self.drift=None
        self.character=dict(slot=2,name='1707120702',type=0)
        self.zone=SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=self.abort)))
    def abort(self): self.aborts+=1
    async def send_guarded(self,payload,guard):
        if self.drift: self.drift()
        if not guard(): raise OSError('Unit write gate rejected')
        self.sends.append(payload); self.b.trace('send','zone',payload[0],len(payload))


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.output=Path(self.tmp.name).resolve()
        for m in (bridge,standalone):
            p=patch.object(m,'RUNTIME',self.output); p.start(); self.addCleanup(p.stop)
        p=patch.object(socket,'socket',side_effect=AssertionError('Unit network forbidden')); p.start(); self.addCleanup(p.stop)
        self.timers=[]
    async def asyncTearDown(self):
        for timer in self.timers: timer.close()
    def probe(self):
        ref,s=baseline(); b=d.Probe(self.output)
        b.epoch=250; b.world=deepcopy(s['world']); b.latest={r['slot']:deepcopy(r) for r in s['latest']}
        b.phase='online'; b.ready=b.loaded=b.desired=True; b.client=Client(b); b.seen.add(0x68)
        b._starter_reward_bind(); b.task=self.timers.append
        return b,ref
    def intent(self,b):
        s=deepcopy(b.state())
        return d.live.expected_post(d.TRANSFER,s,b.epoch,dict(request_id='00000000-0000-4000-8000-000000000001'),plan=s)
    async def start(self,b):
        body=self.intent(b); b.arm(body); await b.transfer_inventory(body); return body
    async def cut(self,b):
        row=d.live.swap_inventory(b.plan['world']['inventory'])['pocket']['3']
        with self.assertRaisesRegex(ConnectionResetError,'Controlled cut'): await b.on_packet(delta(row),10)
    async def test_production_source85_applied_then_buffered_target_discarded(self):
        b,ref=self.probe(); await self.start(b); reached=[]
        target=d.live.swap_inventory(ref['inventory'])['pocket']['4']
        async def frames():
            await b.on_packet(delta(d.live.swap_inventory(ref['inventory'])['pocket']['3']),10)
            reached.append('target'); await b.on_packet(delta(target),11)
        with self.assertRaisesRegex(ConnectionResetError,'Controlled cut'): await frames()
        self.assertEqual(reached,[]); self.assertEqual(b.bound_operation._observed,{3})
        self.assertEqual(b.bound_operation._changed,{'3'}); self.assertTrue(b.bound_operation._gateway_write_gate_passed)
        self.assertEqual(b.cut['operation']['status'],'pending')
        self.assertEqual(b.world['inventory']['pocket']['3']['item'],5905)
        self.assertEqual(b.world['inventory']['pocket']['4'],ref['inventory']['pocket']['4'])
        self.assertEqual(b.client.sends,[bytes.fromhex('830003040100')]); self.assertEqual(b.client.aborts,1)
        self.assertEqual(json.loads((self.output/'cut.json').read_text()),b.cut)
    async def test_target_first_or_wrong85_fails_after_actual_projection(self):
        for which in ('target','unchanged','other'):
            b,ref=self.probe(); await self.start(b)
            row=deepcopy(d.live.swap_inventory(ref['inventory'])['pocket']['4'] if which=='target'
                else ref['inventory']['pocket']['3' if which=='unchanged' else '5'])
            with self.subTest(which=which),self.assertRaises(d.old.BoundaryError): await b.on_packet(delta(row),10)
            self.assertEqual(b.world['inventory']['pocket'][str(row['slot'])],row)
            self.assertIsNone(b.cut); self.assertFalse(b.desired); self.assertEqual(len(b.client.sends),1)
    async def test_old_context_and_full_preimage_drift_send_zero(self):
        for kind in ('epoch','world','client','zone','gold','other_slot','target','pet'):
            b,ref=self.probe(); body=self.intent(b); b.arm(body); original=b.client
            if kind=='epoch': b.epoch+=1
            elif kind=='world': b.world=deepcopy(b.world)
            elif kind=='client': b.client=Client(b)
            elif kind=='zone': b.client.zone=Client(b).zone
            elif kind=='gold': b.world['player']['gold']+=1
            elif kind=='other_slot': b.world['inventory']['pocket']['1']['count']-=1
            elif kind=='target': b.world['inventory']['pocket']['4']['item']=5906
            else: b.world['pets']['1:0']['level']+=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError): await b.transfer_inventory(body)
            self.assertEqual(original.sends,[]); self.assertEqual(b.transfer_sends,0)
    async def test_real_write_lock_preimage_drift_does_not_pass_gate(self):
        b,ref=self.probe(); body=self.intent(b); b.arm(body)
        b.client.drift=lambda:b.world['inventory']['pocket']['1'].update(count=98)
        await b.transfer_inventory(body)
        self.assertFalse(b.bound_operation._gateway_write_gate_passed); self.assertEqual(b.transfer_sends,0)
        self.assertEqual(b.bound_operation._state,'unconfirmed'); self.assertIsNone(b.cut)
    async def test_zero_write_preexisting85_cannot_create_cut(self):
        b,ref=self.probe(); body=self.intent(b); b.arm(body)
        # Unit-only low-level setup models an actual receive before guard execution.
        operation=d.old.InventoryTransfer(body['request_id'],3,4,1,b.world['inventory']['pocket'])
        operation._gateway_write_gate_passed=False; b.bound_operation=b.inventory_intent=operation
        b.inventory_requests[operation.request_id]=dict(operation.public(),status='pending')
        with self.assertRaises(d.old.BoundaryError):
            await b.on_packet(delta(d.live.swap_inventory(ref['inventory'])['pocket']['3']),10)
        self.assertEqual(operation._observed,set()); self.assertEqual(b.transfer_sends,0); self.assertIsNone(b.cut)
    async def test_old_context_does_not_abort_replacement_zone(self):
        b,ref=self.probe(); await self.start(b); original=b.client; b.client=Client(b)
        with self.assertRaises(d.old.BoundaryError):
            await b.on_packet(delta(d.live.swap_inventory(ref['inventory'])['pocket']['3']),10)
        self.assertEqual(original.aborts,0); self.assertEqual(b.client.aborts,0)
    async def test_recovery_preserves_real_unknown_history_never_upgrades_or_replays(self):
        b,ref=self.probe(); await self.start(b); await self.cut(b)
        b.set_phase('reconnecting',reason='ConnectionResetError')
        self.assertEqual(b.bound_operation._state,'unconfirmed')
        self.assertEqual(b.prior_intent_evidence['operation']['status'],'unconfirmed')
        # Unit-only new snapshot; production restore_inventory_history remains unmocked.
        _,s=baseline(); b.epoch+=1; b.client=Client(b); b.world=deepcopy(s['world'])
        b.world['inventory']=d.live.swap_inventory(ref['inventory']); b.inventory_intent=None; b.inventory_requests={}
        b.ready=b.loaded=True; b.phase='online'; b.restore_inventory_history()
        d.verify_recovered(b,ref)
        self.assertEqual(b.bound_operation._observed,{3}); self.assertEqual(b.client.sends,[])
        with self.assertRaises(AssertionError): await b.transfer_inventory(b.intent)
        b.world['inventory_previous']['operation']['status']='confirmed'
        with self.assertRaises(AssertionError): d.verify_recovered(b,ref)
    async def test_bad_count_bool_extra_field_and_source_rejected_before_send(self):
        for key,value in (('count',True),('count',2),('source_slot',4),('extra',1),('epoch',249)):
            b,ref=self.probe(); body=self.intent(b); body[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError): b.arm(body)
            self.assertEqual(b.client.sends,[])


class InputsTests(unittest.TestCase):
    def test_actual_t634_final_full_baseline_read_only(self):
        r,s,p,kw=bundle(); before=deepcopy(r)
        ref,h=d.baseline_reference(r,s,p,**kw)
        self.assertEqual(r,before); self.assertEqual(ref['inventory']['pocket']['3']['item'],5904)
        self.assertEqual(len(ref['pets']),6); self.assertEqual(h['terminal_retry'],1)
        self.assertEqual(d.sha(d.ROOT/'docs/evidence/t634-inventory-swap-actual01/report.json'),d.REPORT_SHA)
    def test_historical249_retry1_never_counts_as_fresh(self):
        _,s,_,_=bundle()
        with self.assertRaises(AssertionError): d.t.offline(s,249)
        s['retry']=0
        with self.assertRaises(AssertionError): d.t.offline(s,249)
        s['transport']['last_close']=None; d.t.offline(s,249)
    def test_input_and_proof_changes_rejected(self):
        for key,value in (('terminal_sha256','0'*64),('normal_close',False),('actual85',3),('full_other_assets_verified',False)):
            r,s,p,kw=bundle(); p[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError): d.baseline_reference(r,s,p,**kw)
        with self.assertRaises(AssertionError): d.main([])
        a=SimpleNamespace(source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest=d.digest({}))
        with patch.object(d,'hashes',return_value={}),patch.object(d.t,'head',return_value='a'*40):
            with self.assertRaises(AttributeError): d.preflight(a)
    def test_frozen_input_sha_rechecked_before_write(self):
        a=SimpleNamespace(source_commit='a'*40,baseline_report=__file__,baseline_report_sha256='0'*64)
        with patch.object(d,'hashes',return_value={}),patch.object(d.t,'head',return_value='a'*40):
            with self.assertRaisesRegex(AssertionError,'Frozen input'): d.frozen_inputs(a,{})
    def test_exact_budget_no_resync_resend_or_automatic_swapback(self):
        for forbidden in (d.TRANSFER,d.SELECT,d.LOGIN,d.live.RESYNC,'/api/inventory/use'):
            b=d.Budget()
            for path in (d.LOGIN,d.SELECT,d.TRANSFER): b.claim(path,{}, {})
            with self.subTest(path=forbidden),self.assertRaises(AssertionError): b.claim(forbidden,{}, {})
            self.assertTrue(b.poisoned); b.claim(d.LOGOUT,{}, {})
            with self.assertRaises(AssertionError): b.claim(d.LOGOUT,{}, {})
        b=d.Budget()
        with self.assertRaises(AssertionError): b.claim(d.LOGIN,{'unexpected':True},{})


if __name__=='__main__': unittest.main()

