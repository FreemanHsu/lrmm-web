"""T641 finite offline counterexamples; never browser/network/preflight."""
import _paths
import argparse
import base64
from copy import deepcopy
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_pet_revive_payment_live as d


def state():return deepcopy(next(x['state'] for x in d.read(d.ROOT/d.REPORT)['steps'] if x['step']=='before_normal_close'))
def reference(s):return {k:deepcopy(s['world'][k]) for k in d.FIELDS}
def service_state(tax=100):
    s=state();s['world']['map']='057';s['world']['map_collision'].update(map='057',epoch=s['epoch'])
    s['latest'][0].update(cell=[110,108],target=[110,108]);s['world']['player']['cell']=[110,108]
    s['world']['entities']={'5:7':dict(key='5:7',kind=5,id=7,resource=28,cell=[119,108],entry_generation=8)}
    s['pet_revive_capabilities']={'28':dict(map='057',open=True,read_only=False,single_revive=True)}
    s['world']['map_collision']['flags_b64']=base64.b64encode(bytes(65536)).decode()
    v=dict(service='pet_revive',npc=7,mode=0,tax_ratio_raw=tax,resource=28,request_id='11111111-1111-4111-8111-111111111111',revision=1)
    rows=[]
    for slot in range(1,6):
        p=s['world']['pets']['1:'+str(slot)]
        rows.append(dict(pocket_slot=slot,source_generation=p['generation'],level=p['level'],
            fee=(d.BASES[p['level']]*tax+50)//100,price_profile=d.QUOTE_PROFILE,affordable=True))
    s['pet_revive_service']=dict(service=v,quotes=rows,pending=None,uncertain=False)
    return s

def body(s):return d.expected_post(d.PAY,s,s['epoch'],dict(request_id='22222222-2222-4222-8222-222222222222'))
def receipt(b):
    v=b['expected_service']
    return dict(kind='pet_revive',request_id=b['request_id'],pocket_slot=1,source_generation=b['expected_source']['generation'],
        epoch=b['epoch'],npc=v['npc'],resource=28,tax_ratio_raw=v['tax_ratio_raw'],service_request_id=v['request_id'],
        service_revision=v['revision'],fee=b['expected_fee'],gold_before=b['expected_gold'],status='confirmed')


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('Offline tests: network forbidden'));p.start();self.addCleanup(p.stop)
    def test_frozen_baseline_and_fresh_are_distinct(self):
        r=d.historical();self.assertEqual(r['player']['gold'],1719915);self.assertEqual(r['pets']['1:1']['level'],16)
        s=d.read(d.ROOT/d.TERMINAL)
        with self.assertRaises(AssertionError):d.offline(s,257)
        s['retry']=0;s['transport']['last_close']=None;d.offline(s,257)
    def test_four_gate_native_routes_use_explicit_metadata(self):
        self.assertEqual([d.GATES[k][2] for k in d.GATES],['059','017','003','057'])
        for map_,(attr,bounds,_) in d.GATES.items():
            s=state();c=s['world']['map_collision'];s['world']['map']=map_;c.update(map=map_,epoch=s['epoch'])
            c['flags_b64']=base64.b64encode(bytes(65536)).decode();metadata=bytearray(131072)
            x,y=bounds[0],bounds[2];metadata[2*(x*256+y):2*(x*256+y)+2]=attr.to_bytes(2,'little')
            c['metadata_b64']=base64.b64encode(metadata).decode();s['latest'][0].update(cell=[x-4,y],target=[x-4,y])
            s['bridge_ms']=s['latest'][0]['received_ms'];p=d.navigation(s,[x,y],gate=attr)
            self.assertEqual(p['target'],[x,y]);self.assertLessEqual(len(p['request_path_from_reported']),49)
            with self.assertRaises(AssertionError):d.navigation(s,[x,y],gate=199)
    def test_057_saved_path_uses_current_collision_adapter(self):
        s=service_state();s['world']['map_collision']['metadata_b64']=base64.b64encode(bytes(131072)).decode()
        self.assertEqual(d.saved_path(s),[[110,108]])
        self.assertIs(d.saved_path.__globals__['collision'],d.collision)
        self.assertIs(d.Run.response.__globals__['POSTS'],d.POSTS)
        self.assertIn('已完整确认',(d.ROOT/'tests/browser/test_pet_revive_payment_live.py').read_text())
    def test_handoff_chain_supports_four_gates_and_rejects_disorder(self):
        s=state();h=[]
        for i in range(4):h.append(dict(from_port=20167+i%2,to_port=20168-i%2,received_ms=10+i*2,authenticated_ms=11+i*2))
        s['transport'].update(zone_connections=5,handoffs=h,zone_port=20167);d.transport(s)
        s['transport']['handoffs'][2]['from_port']=20168
        with self.assertRaises(AssertionError):d.transport(s)
    def test_five_quotes_tax_range_alive_exclusion_and_zero_fee(self):
        for tax in (0,1,100,255):
            s=service_state(tax);rows=d.quotes(s);self.assertEqual([v['pocket_slot'] for v in rows],[1,2,3,4,5])
            self.assertEqual(rows[0]['fee'],(1024*tax+50)//100)
        s=service_state();s['pet_revive_service']['quotes'][0]['fee']+=1
        with self.assertRaises(AssertionError):d.quotes(s)
        with self.assertRaises(AssertionError):body(service_state(0))
    def test_exact_payment_body_and_single_budget_cleanup(self):
        s=service_state();b=body(s)
        self.assertEqual(set(b),{'epoch','request_id','pocket_slot','expected_source','expected_service','expected_fee','expected_gold'})
        self.assertEqual(b['expected_fee'],1024);self.assertEqual(b['pocket_slot'],1)
        budget=d.Budget();budget.claim(d.LOGIN,{},{});budget.claim(d.SELECT,{},{});
        budget.claim(d.OPEN,{'request_id':'open'},{'request_id':'open'});budget.claim(d.PAY,b,b)
        with self.assertRaises(AssertionError):budget.claim(d.PAY,b,b)
        budget.claim(d.LOGOUT,{},{});self.assertEqual(budget.counts[d.PAY],1)
        changed=deepcopy(b);changed['pocket_slot']=2
        other=d.Budget()
        with self.assertRaises(AssertionError):other.claim(d.PAY,changed,b)
    def test_cancel_and_refresh_cannot_spend_or_replay(self):
        budget=d.Budget();budget.claim(d.LOGIN,{},{});budget.claim(d.SELECT,{},{});
        budget.claim(d.OPEN,{'request_id':'open'},{'request_id':'open'});before=deepcopy(budget.counts)
        # Cancel has no API; an attempted unrelated POST poisons rather than consumes.
        with self.assertRaises(AssertionError):budget.claim('/api/pets/revive/cancel',{}, {})
        self.assertEqual(budget.counts,before)
        with self.assertRaises(AssertionError):budget.claim(d.PAY,{'request_id':'pay'},{'request_id':'pay'})
        budget.claim(d.LOGOUT,{}, {})
        budget=d.Budget();budget.counts={d.LOGIN:1,d.SELECT:1,d.OPEN:1,d.PAY:1,d.CLOSE:1};budget.claim(d.RESYNC,{}, {})
        with self.assertRaises(AssertionError):budget.claim(d.PAY,{}, {})
    def test_partial_be_allowed_but_a4_alone_not_success(self):
        s=service_state();ref=reference(s);ref['_payment']=1024;d.assets(ref,s)
        s['world']['player']['gold']-=1024;d.assets(ref,s)
        s['world']['pets']['1:1']=d.scroll.revived_row(s['world']['pets']['1:1']);d.assets(ref,s)
        s['world']['player']['gold']+=1024
        with self.assertRaises(AssertionError):d.assets(ref,s)
    def test_receipt_requires_double_evidence_and_exact_identity(self):
        before=service_state();b=body(before);after=deepcopy(before);op=receipt(b)
        after.update(pet_revive_operation=op,pet_revive_operations=[op]);d.payment_receipt(after,b)
        floor=before['last_event_id'];epoch=b['epoch']
        events=[dict(type='gold',epoch=epoch,id=floor+1,gold=b['expected_gold']-b['expected_fee']),
            dict(type='owner_pets',epoch=epoch,id=floor+2,opcode=164),dict(type='pet_revive_operation',epoch=epoch,id=floor+3,operation=op)]
        d.payment_events(before,after,b,events)
        for subset in (events[:1],events[1:],events[:1]+events[2:]):
            with self.assertRaises(AssertionError):d.payment_events(before,after,b,subset)
        events[1]['id']=floor
        with self.assertRaises(AssertionError):d.payment_events(before,after,b,events)
        for status in ('pending','unconfirmed','conflict'):
            after['pet_revive_operation']=dict(op,status=status)
            with self.assertRaises(AssertionError):d.payment_receipt(after,b)
        after['pet_revive_operation']=dict(op,prior_session=True)
        with self.assertRaises(AssertionError):d.payment_receipt(after,b)
    def test_new67_saved_target_and_timer_only(self):
        from owner_pet_session import _rows
        from pet_view import PetView
        s=state();before=s['world']['pets'];before['1:1']=d.scroll.revived_row(before['1:1']);after=deepcopy(before)
        raw=bytearray.fromhex(before['1:1']['record_hex']);raw[30]=0;raw[96]^=1
        after['1:1']=_rows({'1:1':dict(generation=9,projection=PetView.from_packet(b'\x67'+raw).public())})['1:1']
        d.saved_pets(before,after)
        for index in (30,37,61,100):
            wrong=bytearray(raw);wrong[index]^=1
            other=deepcopy(after);other['1:1']=_rows({'1:1':dict(generation=9,projection=PetView.from_packet(b'\x67'+wrong).public())})['1:1']
            with self.subTest(index=index),self.assertRaises((AssertionError,ValueError)):d.saved_pets(before,other)
    def test_owner_zero_damage_and_other_asset_drift_stop(self):
        s=state();ref=reference(s);s['world']['combat']['events']=[dict(source='3:'+str(s['world']['player']['entity_id']),damage=0)]
        with self.assertRaises(AssertionError):d.assets(ref,s)
        s=state();s['world']['inventory']['pocket']['2']['count']-=1
        with self.assertRaises(AssertionError):d.assets(ref,s)
    def test_cleanup_binds_attempt_not_public_epoch(self):
        with tempfile.TemporaryDirectory() as directory:
            a=argparse.Namespace(before_epoch=257,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
                root_lease_sha256='b'*64,offline_state_sha256='c'*64)
            s=state();s.update(epoch=262,retry=0);s['world']['map']='057';s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
            s['packet_counts'].update({'zone:receive:176':4,'zone:receive:177':0,'zone:send:100':1,'zone:receive:101':1})
            r=d.Run(a,{},reference(s),Path(directory));r.owned=True;r.epoch=262;r.attempt=258;r.gates=4;r.current_map='057'
            r.budget.counts={d.LOGIN:1};r.state=Mock(return_value=s);r.page=Mock()
            final=d.read(d.ROOT/d.TERMINAL);final.update(epoch=263,retry=0)
            final['transport']['last_close']=dict(epoch=258,complete=True,roles=['login','manager','zone'])
            r.wait=Mock(return_value=final);r.cleanup();self.assertTrue(r.report['ended_offline'])
            self.assertEqual(r.report['close_identity']['attempt'],258)
            final['transport']['last_close']['epoch']=262
            with self.assertRaises(AssertionError):d.offline(final,263,attempt=258,zones=1)
    def test_no_implicit_execution_or_old_module_mutation(self):
        with self.assertRaises(AssertionError):d.main([])
        with self.assertRaises(AssertionError):d.main(['--print-source-digest','--execute-paid-revive-live'])
        self.assertNotEqual(d.GATES,d.old.GATES);self.assertEqual(d.old.MAX_MOVES,160)
        self.assertIs(d.Run.wait_auth,d.t.Run.wait_auth)


if __name__=='__main__':unittest.main()
