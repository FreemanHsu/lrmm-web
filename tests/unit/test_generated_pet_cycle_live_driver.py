"""T676 offline: actual T670 history plus explicitly synthetic controls."""
import _paths
import argparse
from copy import deepcopy
from pathlib import Path
import socket
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_generated_pet_cycle_live as d


def fixture():
    r=d.read(d.ROOT/d.REPORT);s=deepcopy(next(v['state'] for v in r['steps'] if v['step']=='entry_312'))
    events=[deepcopy(e) for e in r['events'] if e.get('epoch')==312 and e['id']<=s['last_event_id']]
    raw=[v for v in d.raw_rows((d.ROOT/d.RAW).read_bytes()) if v['epoch']==312];life=d.x.PetLifecycle(312)
    for e in events:
        if e['type']=='owner_pets':
            row=next(v for v in raw if v['received_ms']==e['received_ms'] and int(v['data'][:2],16)==e['opcode'])
            life.apply(bytes.fromhex(row['data']),312,e['sequence'])
    return s,events,raw,life


def append(s,events,raw,life,body):
    seq=(life.snapshot()['last_sequence'] or 0)+1;eventid=max(e['id'] for e in events)+1;ms=raw[-1]['received_ms']+1
    life.apply(body,312,seq);snap=life.snapshot();s['world']['pets']=d.x._rows(snap['records']);s['world']['pet_roster_revision']=snap['revision'];s['last_event_id']=eventid
    events.append(dict(type='owner_pets',epoch=312,id=eventid,sequence=seq,received_ms=ms,revision=snap['revision'],opcode=body[0],pets=deepcopy(s['world']['pets'])))
    raw.append(dict(epoch=312,received_ms=ms,data=body.hex()));key='zone:receive:'+str(body[0]);s['packet_counts'][key]=s['packet_counts'].get(key,0)+1


def receipt(s,events,body,path):
    op=dict(kind='pet_summon' if path==d.SUMMON else 'pet_recall',epoch=312,request_id=body['request_id'],source_generation=body['expected_source']['generation'],active_slot=0,pocket_slot=0,status='confirmed')
    s['world']['pet_operation']=op;s['packet_counts']['zone:send:'+str(141 if path==d.SUMMON else 140)]=1;s['last_event_id']+=1
    events.append(dict(type='pet_operation',epoch=312,id=s['last_event_id'],operation=deepcopy(op)))


def summon():
    s,events,raw,life=fixture();before=deepcopy(s);body=d.expected_post(d.SUMMON,s,312,dict(request_id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'))
    append(s,events,raw,life,struct.pack('<BBBI',0x8f,0,0,0));pet=s['world']['pets']['0:0']
    append(s,events,raw,life,struct.pack('<BB14HB',0xbc,0,*pet['stats'],pet['synergy']))
    receipt(s,events,body,d.SUMMON);return before,s,body,events,raw,life


def args():return argparse.Namespace(before_epoch=313,max_seconds=600,source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest='b'*64,gateway_pid=123,root_lease_sha256='c'*64,offline_state_sha256='d'*64)


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('Offline T676 prohibits sockets'));p.start();self.addCleanup(p.stop)
    def test_actual_t670_complete_baseline(self):
        s=d.baseline();self.assertEqual(s['epoch'],312);self.assertEqual(s['world']['pets']['1:0']['hp'],0)
        self.assertEqual(s['world']['player']['gold'],2825212);self.assertEqual(len(s['world']['pets']),6)
    def test_actual_entry_raw_owner_replay(self):
        s,e,r,_=fixture();self.assertEqual(len(d.replay(s,e,r)),6)
    def test_zero_hp_actual67_synthetic_short8f_bc_confirm(self):
        before,s,body,e,r,_=summon();self.assertEqual(s['world']['pets']['0:0']['hp'],0)
        self.assertEqual(d.operation_result(before,s,body,e,r,d.SUMMON)['status'],'confirmed');self.assertEqual(len(bytes.fromhex(r[-2]['data'])),7)
    def test_missing_bc_and_wrong_bindings_cannot_confirm(self):
        before,s,body,events,raw,_=summon()
        for kind in ('body','owner','receipt','wrongepoch','wrongrequest','long8f'):
            e,r,a=deepcopy(events),deepcopy(raw),deepcopy(s)
            if kind=='body':r.pop(-1)
            if kind=='owner':e=[v for v in e if v.get('opcode')!=0xbc]
            if kind=='receipt':e=[v for v in e if v['type']!='pet_operation']
            if kind=='wrongepoch':a['epoch']+=1
            if kind=='wrongrequest':a['world']['pet_operation']['request_id']='x'
            if kind=='long8f':r[-2]['data']+='00'*8
            with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):d.operation_result(before,a,body,e,r,d.SUMMON)
    def test_bound_bd_can_raise_zero_hp_without_local_heal(self):
        before,s,body,events,raw,life=summon();append(s,events,raw,life,struct.pack('<BBBH',0xbd,0,10,2))
        d.replay(s,events,raw);self.assertEqual(s['world']['pets']['0:0']['hp'],2)
        for bad in ('no_body','revision_gap','sequence','other_pet','unproved_hp','oldstream'):
            a,e,r=deepcopy(s),deepcopy(events),deepcopy(raw)
            if bad=='no_body':r.pop()
            if bad=='revision_gap':e[-1]['revision']+=1
            if bad=='sequence':e[-1]['sequence']=0
            if bad=='other_pet':e[-1]['pets']['1:2']['hp']-=1;a['world']['pets']['1:2']['hp']-=1
            if bad=='unproved_hp':a['world']['pets']['0:0']['hp']=3
            if bad=='oldstream':e[-1]['epoch']=311
            with self.subTest(bad=bad),self.assertRaises(AssertionError):d.replay(a,e,r)
    def test_full_assets_non_target_protected(self):
        before,s,body,e,r,_=summon()
        for key in ('gold','inventory','techniques','other_pet'):
            a=deepcopy(s)
            if key=='gold':a['world']['player']['gold']+=1
            if key=='inventory':a['world']['inventory']['pocket']['2']['count']-=1
            if key=='techniques':a['world']['synthesis_techniques'][0]+=1
            if key=='other_pet':a['world']['pets']['1:6']['hp']-=1
            with self.subTest(key=key),self.assertRaises(AssertionError):d.operation_result(before,a,body,e,r,d.SUMMON)
    def test_recall_53_8e_new67_first_empty0(self):
        original,s,_,e,r,life=summon();before=deepcopy(s)
        body=d.expected_post(d.RECALL,s,312,dict(request_id='bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'))
        append(s,e,r,life,b'\x53\x00');append(s,e,r,life,struct.pack('<BBBIII',0x8e,0,0,0,0,0))
        append(s,e,r,life,bytes.fromhex('67'+original['world']['pets']['1:0']['record_hex']));receipt(s,e,body,d.RECALL)
        self.assertEqual(d.operation_result(before,s,body,e,r,d.RECALL)['pocket_slot'],0)
        for op in (0x53,0x8e,0x67):
            bad=[v for i,v in enumerate(r) if not(i>=10 and int(v['data'][:2],16)==op)]
            with self.subTest(op=op),self.assertRaises(AssertionError):d.operation_result(before,s,body,e,bad,d.RECALL)
    def test_zero_hp_move_rejected_and_forbidden_posts(self):
        before,s,body,e,r,_=summon()
        with self.assertRaises(AssertionError):d.expected_post(d.MOVE,s,312,{},plan={'actors':[{'slot':0},{'slot':1}]})
        for path in ('/api/attack','/api/core/pickup','/api/pets/revive/scroll',d.x.OPEN,d.x.QUERY,d.x.EXECUTE):
            with self.assertRaises(AssertionError):d.expected_post(path,s,312,{})
    def test_budget_order_two_moves_single_ops_poison_close(self):
        b=d.Budget()
        for path in (d.LOGIN,d.SELECT,d.SUMMON,d.MOVE,d.MOVE,d.RECALL,d.RESYNC,d.LOGOUT):b.claim(path,{},{})
        with self.assertRaises(AssertionError):b.claim(d.SUMMON,{},{})
        for forbidden in (d.RESYNC,d.RECALL,d.MOVE):
            b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{})
            with self.assertRaises(AssertionError):b.claim(forbidden,{},{})
            with self.assertRaises(AssertionError):b.claim(d.SUMMON,{},{})
            b.claim(d.LOGOUT,{},{})
        b=d.Budget()
        for path in (d.LOGIN,d.SELECT,d.SUMMON,d.MOVE,d.MOVE):b.claim(path,{},{})
        with self.assertRaises(AssertionError):b.claim(d.MOVE,{},{})
    def test_owned_close_refuses_foreign_epoch(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=d.Run(args(),{},d.baseline(),Path(tmp));s=fixture()[0];s['epoch']=999;r.owned=True;r.state=lambda:s;r.page=Mock()
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()
    def test_native_short057_path_uses_current66(self):
        state=d.baseline();start=state['world']['player']['cell'];plan=d.navigation(state,[start[0]+3,start[1]])
        self.assertEqual(plan['path'][0],start);self.assertLessEqual(len(plan['path']),9)
        self.assertEqual(plan['path'][-1],plan['target']);self.assertGreater(len(plan['request_path_from_reported']),1)
    def test_movement_raw_sse_pair_without_invented_pet_position_flag(self):
        # Actual historical SSE fields, synthetic raw serialization for this test only.
        report=d.read(d.ROOT/'docs/evidence/t660-core-actual08/report.json');walk=report['walks'][0]
        events=[deepcopy(walk['actual_wire_update']),deepcopy(walk['actual_pet_wire_update'])];raw=[]
        for event in events:
            if event['slot']==0:body=struct.pack('<BBBBBI',0x75,*event['cell'],*event['target'],event['deadline'])
            else:body=struct.pack('<BBBBBBI',0x76,event['budget'],*event['cell'],*event['target'],event['deadline'])
            raw.append(dict(epoch=289,received_ms=event['received_ms'],data=body.hex()))
        before=dict(epoch=289,retry=0,last_event_id=events[0]['id']-1)
        after=dict(epoch=289,retry=0,pending=None,latest=events)
        plan=dict(actors=[dict(slot=e['slot'],generation=e['generation'],target=e['target']) for e in events])
        response=dict(epoch=289,request_id=events[0]['request_id'])
        self.assertEqual(len(d.movement_evidence(before,after,plan,response,events,raw)),2)
        for kind in ('raw','request','generation','pet_event'):
            e,r,a=deepcopy(events),deepcopy(raw),deepcopy(after)
            if kind=='raw':r.pop()
            if kind=='request':e[-1]['request_id']+=1
            if kind=='generation':a['latest'][1]['generation']+=1
            if kind=='pet_event':e.pop()
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.movement_evidence(before,a,plan,response,e,r)
    def test_normal_ui_cancel_is_zero_post_then_single_submit(self):
        before,after,body,events,raw,_=summon()
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=312;run.state=lambda:before;run.inspect=lambda s:s
            run.panel=lambda s:None;run.snapshot=lambda *a:None;run.shot=lambda s:None;run.sync_events=lambda s:None
            run.page=Mock();run.wait=lambda predicate:after;run.report['events']=events
            def click(selector,path,state):run.report['requests'].append(dict(path=path,body=body))
            run.click=click
            with patch.object(d,'current_raw',return_value=raw):run.operation(d.SUMMON)
            self.assertEqual(run.report['cancel_zero_POST'],[d.SUMMON]);self.assertEqual(len(run.report['requests']),1)
            self.assertTrue(run.report['summon_confirmed']);run.page.locator.assert_any_call('#pet-summon-cancel')
    def test_bounded_zero_hp_wait_returns_partial_without_dispatch(self):
        before,state,body,events,raw,_=summon()
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=312;run.state=lambda:state;run.inspect=lambda s:s
            run.report['summon']=dict(before=before);run.report['events']=events;run.page=Mock();run.end=100
            with patch.object(d.time,'monotonic',return_value=50),patch.object(d,'current_raw',return_value=raw):
                self.assertFalse(run.health_wait())
            self.assertFalse(run.report['passive_hp_observed']);self.assertIn('partial_reason',run.report)
            self.assertEqual(run.report['requests'],[]);run.page.evaluate.assert_not_called()
    def test_mock_resync_one_post_old_receipt_not_rebound(self):
        before=fixture()[0];after=deepcopy(before);after['epoch']=313;after['retry']=3
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=run.attempt=312;run.retry=2
            run.inspect=lambda s:s;run.state=lambda:before;run.sync_events=lambda s:None;run.snapshot=lambda *a:None
            run.entry=lambda s:None;run.display=lambda s:None;run.wait_auth=lambda **kw:(after,{'accepted':True});run.page=Mock()
            def dispatch(*a):run.armed=None;run.report['requests'].append(dict(path=d.RESYNC));return dict(resyncing=True,epoch=312)
            run.page.evaluate.side_effect=dispatch;run.recover();self.assertTrue(run.report['recovery_verified'])
            self.assertEqual([v['path'] for v in run.report['requests']],[d.RESYNC])
            run.display=d.Run.display.__get__(run);run.report['recall']=dict(receipt=dict(kind='pet_recall',status='confirmed'))
            run.shot=lambda *a:None;before['world']['pet_operation']=dict(kind='pet_recall',status='confirmed',prior_session=True)
            run.display('recovered');before['world']['pet_operation']['epoch']=313
            with self.assertRaises(AssertionError):run.display('recovered')
    def test_fresh_preflight_lease_raw_prefix_deadline_and_pins(self):
        import hashlib,json
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp).resolve();a=args();a.exclusive_root_lease=True;a.source_digest=d.digest({})
            a.raw_capture=str(folder/'raw');Path(a.raw_capture).write_bytes(b'');a.raw_prefix_bytes=0;a.raw_prefix_sha256=hashlib.sha256(b'').hexdigest()
            a.offline_state=str(folder/'offline');a.root_lease=str(folder/'lease')
            fresh=d.read(d.ROOT/d.REPORT)['terminal_state'];fresh['retry']=0;fresh['transport']['last_close']=None
            Path(a.offline_state).write_text(json.dumps(fresh));a.offline_state_sha256=d.sha(Path(a.offline_state))
            lease=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
                source_commit=a.source_commit,loaded_gateway_commit=a.source_commit,source_digest=a.source_digest,gateway_pid=a.gateway_pid,
                before_offline_epoch=313,offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
                historical_evidence_sha256=d.PINS,raw_capture=a.raw_capture,raw_prefix_bytes=0,raw_prefix_sha256=a.raw_prefix_sha256,purpose='T676 synthetic test',expected_end='offline')
            def write(value):Path(a.root_lease).write_text(json.dumps(value));a.root_lease_sha256=d.sha(Path(a.root_lease))
            write(lease)
            with patch.object(d,'head',return_value=a.source_commit),patch.object(d,'hashes',return_value={}):
                self.assertEqual(d.preflight(a)[1]['epoch'],312)
                for key in ('historical_evidence_sha256','gateway_pid','raw_prefix_sha256','before_offline_epoch'):
                    bad=deepcopy(lease);bad[key]=None;write(bad)
                    with self.subTest(key=key),self.assertRaises(AssertionError):d.preflight(a)
                write(lease);a.max_seconds=601
                with self.assertRaises(AssertionError):d.preflight(a)
                a.max_seconds=600;a.before_epoch=312
                with self.assertRaises(AssertionError):d.preflight(a)
    def test_entry_uses_new66_not_historical_coordinate(self):
        state=fixture()[0];state['world']['player']['cell']=[131,97];state['latest'][0].update(cell=[131,97],target=[131,97])
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=312;run.sync_events=lambda s:None;run.inspect=lambda s:s
            run.snapshot=lambda *a:None;run.view=lambda s:None;run.shot=lambda s:None
            run.report['events']=[dict(type='owner_pets',epoch=312,opcode=0x67,pets=state['world']['pets']) for _ in range(6)]
            with patch.object(d.q,'entry_events',return_value={}),patch.object(d.core,'technique_entry',return_value={}),patch.object(d,'current_raw',return_value=[]),patch.object(d.x,'entry_raw',return_value={}),patch.object(d,'replay',return_value=[]):
                run.entry(state,initial=True)
            self.assertEqual(run.reference['player']['cell'],[131,97])
    def test_cli_help_offline(self):
        import contextlib,io
        with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as e:d.main(['--help'])
        self.assertEqual(e.exception.code,0)

if __name__=='__main__':unittest.main()
