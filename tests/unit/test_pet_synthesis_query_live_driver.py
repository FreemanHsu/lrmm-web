"""T649 narrow offline safety and binding tests; no browser/network/real server."""
import _paths
import argparse
import contextlib
import io
import json
from copy import deepcopy
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_pet_synthesis_query_live as d

OPEN_ID='11111111-1111-4111-8111-111111111111'
QUERY_ID='22222222-2222-4222-8222-222222222222'


def state():
    r=d.read(d.ROOT/d.REPORT)
    s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    s['pet_synthesis_capabilities']={'28':dict(map='057',open=True,query=True,read_only=True)}
    s['pet_synthesis_service']=dict(service=None,pending=None,result=None,uncertain=False,revision=0)
    return s


def service_state():
    s=state(); n=d.npc(s)
    s['pet_synthesis_service'].update(service=dict(service='pet_synthesis',npc=n['id'],resource=28,mode=1,
        tax_ratio_raw=100,request_id=OPEN_ID,revision=1),revision=1)
    return s


def body(s): return d.expected_post(d.QUERY,s,s['epoch'],dict(request_id=QUERY_ID))


def with_result(s,b):
    s=deepcopy(s)
    s['pet_synthesis_service']['result']=dict(request_id=QUERY_ID,main_slot=0,sub_slot=1,
        main_generation=b['expected_main']['generation'],sub_generation=b['expected_sub']['generation'],
        service_revision=b['expected_service']['revision'],effective_rate=0,skill_level=0,base_rate=0,min_loss=3,loss_span=4)
    return s


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('Offline tests: no network'));p.start();self.addCleanup(p.stop)
    def test_frozen_t644_assets_and_fresh267_are_distinct(self):
        ref=d.historical();self.assertEqual(ref['player']['gold'],1717867)
        self.assertEqual(ref['player']['cell'],[130,97]);self.assertEqual([ref['pets']['1:'+str(i)]['variant'] for i in range(6)],[0,0,0,1,1,1])
        terminal=d.read(d.ROOT/d.REPORT)['terminal_state']
        with self.assertRaises(AssertionError):d.offline(terminal,267)
        terminal['retry']=0;terminal['transport']['last_close']=None;d.offline(terminal,267)
    def test_complete_query_body_and_close_uses_open_id(self):
        s=service_state();b=body(s)
        self.assertEqual(set(b),{'epoch','request_id','expected_service','main_slot','sub_slot','expected_main','expected_sub'})
        self.assertEqual(b['expected_main'],s['world']['pets']['1:0']);self.assertEqual(b['expected_sub'],s['world']['pets']['1:1'])
        self.assertEqual(d.expected_post(d.CLOSE,s,s['epoch'],{}),dict(epoch=s['epoch'],request_id=OPEN_ID))
        s['world']['pets']['1:1']['variant']=1
        with self.assertRaises(AssertionError):body(s)
    def test_only057_near_actual_resource28_no_navigation(self):
        s=state();self.assertEqual(d.npc(s)['resource'],28)
        for kind in ('absent','far','map','mode'):
            wrong=deepcopy(s)
            if kind=='absent':wrong['world']['entities']={}
            if kind=='far':wrong['latest'][0].update(cell=[0,0],target=[0,0])
            if kind=='map':wrong['world']['map']='023'
            if kind=='mode':wrong['pet_synthesis_capabilities']['28']['read_only']=False
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.npc(wrong)
        self.assertNotIn(d.paid.MOVE,d.POSTS)
    def test_five_raw_c2_fields_and_full_binding(self):
        s=service_state();b=body(s);s=with_result(s,b);self.assertEqual(d.query_result(s,b)['effective_rate'],0)
        for key,value in [('request_id',OPEN_ID),('main_slot',1),('main_generation',-1),('service_revision',-1),('effective_rate',255),('min_loss',256)]:
            wrong=deepcopy(s);wrong['pet_synthesis_service']['result'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):d.query_result(wrong,b)
        wrong=deepcopy(s);wrong['pet_synthesis_service']['result']['gold']=3300
        with self.assertRaises(AssertionError):d.query_result(wrong,b)
        wrong=deepcopy(s);wrong['epoch']+=1
        with self.assertRaises(AssertionError):d.query_result(wrong,b)
        wrong=deepcopy(s);wrong['world']['pets']['1:0']['raw_hash']='0'*64
        with self.assertRaises(AssertionError):d.query_result(wrong,b)
    def test_single_ordered_budget_and_payload_integrity(self):
        s=service_state();b=body(s);budget=d.Budget()
        bodies={d.LOGIN:dict(select_character=True),d.SELECT:dict(epoch=266,selection_id='x',slot=2,name='1707120702'),
            d.OPEN:dict(epoch=266,request_id=OPEN_ID,npc_key=d.npc(s)['key'],expected_resource=28),d.QUERY:b,
            d.CLOSE:dict(epoch=266,request_id=OPEN_ID),d.RESYNC:dict(epoch=266),d.LOGOUT:{}}
        for p in (*d.ORDER,d.LOGOUT):budget.claim(p,bodies[p],bodies[p])
        self.assertEqual(budget.counts,{p:1 for p in d.POSTS})
        with self.assertRaises(AssertionError):budget.claim(d.QUERY,b,b)
        budget=d.Budget();budget.claim(d.LOGIN,bodies[d.LOGIN],bodies[d.LOGIN]);budget.poisoned=True
        budget.claim(d.LOGOUT,{},{});self.assertEqual(budget.counts,{d.LOGIN:1,d.LOGOUT:1})
        for path in (d.paid.MOVE,'/api/pets/synthesis/execute',d.QUERY,d.RESYNC):
            with self.subTest(path=path),self.assertRaises(AssertionError):d.Budget().claim(path,{}, {})
        budget=d.Budget()
        for p in d.ORDER[:3]:budget.claim(p,bodies[p],bodies[p])
        changed=deepcopy(b);changed['expected_main']['level']+=1
        with self.assertRaises(AssertionError):budget.claim(d.QUERY,changed,b)
        self.assertTrue(budget.poisoned)
    def test_protected_assets_no_payment_or_position_exception(self):
        s=state();ref=d.historical();d.assets(ref,s)
        for field in ('gold','inventory','pet','position','combat','receipt'):
            wrong=deepcopy(s)
            if field=='gold':wrong['world']['player']['gold']-=1
            if field=='inventory':wrong['world']['inventory']['pocket']['2']['count']-=1
            if field=='pet':wrong['world']['pets']['1:1']['variant']=1
            if field=='position':wrong['world']['player']['cell']=[129,97]
            if field=='combat':wrong['world']['combat']['events']=[dict(source='3:'+str(s['world']['player']['entity_id']),damage=0)]
            if field=='receipt':wrong['pet_revive_operation']['status']='confirmed'
            with self.subTest(field=field),self.assertRaises(AssertionError):d.assets(ref,wrong)
    def test_packet_audit_rejects_a0_movement_and_extra_query(self):
        s=state();run=object.__new__(d.Run);run.service_counts={d.OPEN:0,d.QUERY:0};run.audit(s)
        for code in (114,159,160,193):
            wrong=deepcopy(s);wrong['packet_counts']['zone:send:'+str(code)]=1
            with self.subTest(code=code),self.assertRaises(AssertionError):run.audit(wrong)
        for code in (155,156,193,194):s['packet_counts']['zone:'+('send:' if code in (155,193) else 'receive:')+str(code)]=1
        run.service_counts={d.OPEN:1,d.QUERY:1};run.audit(s)
        s['packet_counts']['zone:receive:194']=2
        with self.assertRaises(AssertionError):run.audit(s)
    def test_cleanup_attempt_identity_and_explicit_adapter_bindings(self):
        with tempfile.TemporaryDirectory() as directory:
            a=argparse.Namespace(before_epoch=267,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
                root_lease_sha256='b'*64,offline_state_sha256='c'*64)
            s=state();s.update(epoch=268,retry=0);s['transport']['last_close']=None
            run=d.Run(a,{},d.historical(),Path(directory));run.owned=True;run.epoch=run.attempt=268
            run.budget.counts={d.LOGIN:1};run.state=Mock(return_value=s);run.page=Mock()
            final=deepcopy(d.read(d.ROOT/d.REPORT)['terminal_state']);final.update(epoch=269,retry=0)
            final['transport']['last_close']=dict(epoch=268,complete=True,roles=['login','manager','zone'])
            run.wait=Mock(return_value=final);run.cleanup();self.assertTrue(run.report['ended_offline'])
            self.assertEqual(run.report['close_identity']['attempt'],268)
            final['transport']['last_close']['epoch']=266
            with self.assertRaises(AssertionError):d.offline(final,269,attempt=268,zones=1)
        self.assertIs(d.Run.guard.__globals__['expected_post'],d.expected_post)
        self.assertIs(d.Run.wait.__globals__['assets'],d.assets)
        self.assertIs(d.Run.fresh_gateway.__globals__['offline'],d.offline)
        self.assertIs(d.Run.wait_auth,d.t.Run.wait_auth)
        self.assertIsNot(d.paid.Run.guard.__globals__['expected_post'],d.expected_post)
    def test_preflight_binds_pid_digest_serial_and_actual_fresh_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);fresh=deepcopy(d.read(d.ROOT/d.REPORT)['terminal_state'])
            fresh['retry']=0;fresh['transport']['last_close']=None
            offline=root/'fresh.json';offline.write_text(json.dumps(fresh));lease=root/'lease.json'
            source={'driver':'a'*64};commit='b'*40
            row=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
                source_commit=commit,loaded_gateway_commit=commit,source_digest=d.digest(source),gateway_pid=123,
                before_offline_epoch=267,offline_state_sha256=d.sha(offline),account_ref='configured test account (not emitted)',
                baseline_report_sha256=d.PINS[d.REPORT],baseline_proof_sha256=d.PINS[d.PROOF],purpose='T649 root owned',expected_end='offline')
            lease.write_text(json.dumps(row))
            a=argparse.Namespace(source_commit=commit,loaded_gateway_commit=commit,source_digest=d.digest(source),
                gateway_pid=123,before_epoch=267,exclusive_root_lease=True,offline_state=str(offline),
                offline_state_sha256=d.sha(offline),root_lease=str(lease),root_lease_sha256=d.sha(lease))
            with patch.object(d,'hashes',return_value=source),patch.object(d,'head',return_value=commit):
                self.assertEqual(d.preflight(a)[0],source)
                for key,value in [('gateway_pid',124),('source_digest','0'*64),('serial','wrong'),('status','released')]:
                    wrong=dict(row);wrong[key]=value;lease.write_text(json.dumps(wrong));a.root_lease_sha256=d.sha(lease)
                    with self.subTest(key=key),self.assertRaises(AssertionError):d.preflight(a)
    def test_cli_offline_no_implicit_execution(self):
        with self.assertRaises(AssertionError):d.main([])
        with self.assertRaises(AssertionError):d.main(['--print-source-digest','--execute-pet-synthesis-query-live'])
        with patch.object(d.Run,'execute',side_effect=AssertionError('No browser')):
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as caught:d.main(['--help'])
            self.assertEqual(caught.exception.code,0)


if __name__=='__main__':unittest.main()
