"""T673 offline boundaries. Actual archived packets plus labelled synthetic mocks.
Socket creation is forbidden; no Chrome, API, SQL, configuration or cache writes.
"""
import _paths
import argparse
from copy import deepcopy
import contextlib
import hashlib
import io
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_synthesis_partner_cycle_live as d
from pet_view import PetView
from owner_pet_session import _rows

UUID='11111111-1111-4111-8111-111111111111'


def history():
    return [d.read(d.ROOT/d.REPORT),d.read(d.ROOT/d.PROOF),d.raw_rows((d.ROOT/d.RAW).read_bytes())]


def state():
    return deepcopy(next(x['state'] for x in d.read(d.ROOT/d.REPORT)['steps'] if x['step']=='before_normal_close'))


def args():
    return argparse.Namespace(before_epoch=313,source_commit='a'*40,loaded_gateway_commit='a'*40,
        source_digest='b'*64,gateway_pid=123,root_lease_sha256='c'*64,offline_state_sha256='d'*64,
        max_seconds=900,max_kills=30,raw_capture='/tmp/t673-synthetic-absent',raw_prefix_bytes=0,raw_prefix_sha256='e'*64)


def run(folder):return d.Run(args(),{},state(),Path(folder))


def synthetic_active():
    s=state();s['world']['map']='023';p=s['world']['pets'].pop('1:6')
    raw=bytearray.fromhex(p['record_hex']);raw[:2]=bytes((0,0))
    s['world']['pets']['0:0']=_rows({'x':dict(generation=7,projection=PetView.from_packet(b'\x67'+raw).public())})['x']
    s['world']['entities']={'4:2':dict(key='4:2',id=2,kind=4,resource=21,level=9,hp=20,max_hp=20,cell=[150,205],entry_generation=5,status=0)}
    return s


def synthetic_acquisition():
    before=synthetic_active();after=deepcopy(before)
    actual=d.read(d.ROOT/'docs/evidence/t660-core-actual08/report.json')['acquisition']
    drop=dict(id=7,kind=1,resource=21,variant=1,cell=[150,205],generation=17)
    body=dict(epoch=before['epoch'],request_id=UUID,expected=drop)
    pet=deepcopy(actual['new_pet']);after['world']['pets']['1:1']=pet
    op=dict(kind='pickup_core',request_id=UUID,drop=drop,status='confirmed');after['world']['inventory_operation']=op
    after['packet_counts']['zone:send:129']=before['packet_counts'].get('zone:send:129',0)+1
    rows=[dict(type='owner_pets',opcode=103,pets=deepcopy(after['world']['pets'])),
        dict(type='pickup',actor='3:'+str(before['world']['player']['entity_id']),drop_id=7),dict(type='inventory_operation',operation=deepcopy(op))]
    for i,e in enumerate(rows):e.update(epoch=before['epoch'],id=before['last_event_id']+i+1)
    return before,after,body,rows


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('T673 offline socket prohibition'));p.start();self.addCleanup(p.stop)
    def test_actual_t670_complete_baseline_and_no_stale_sources(self):
        s=d.baseline();self.assertEqual(s['epoch'],312);self.assertEqual(set(s['world']['pets']),d.POCKETS)
        self.assertEqual((s['world']['player']['gold'],s['world']['pets']['1:6']['experience']),(2825212,'29269'))
        self.assertEqual(s['world']['pets']['1:0']['hp'],0);self.assertEqual(d.core.techniques(s),d.recovered.TECHNIQUES)
        self.assertNotIn('1:1',s['world']['pets']);self.assertEqual(d.SUMMON_SLOT,6)
    def test_history_mutations_and_missing_actual_packets_rejected(self):
        for field in ('gold','inventory','other_pet','techniques','old_source','failed','extra_action'):
            r,p,raw=history();s=next(x['state'] for x in r['steps'] if x['step']=='before_normal_close')
            if field=='gold':s['world']['player']['gold']+=1
            if field=='inventory':s['world']['inventory']['pocket']['2']['count']+=1
            if field=='other_pet':s['world']['pets']['1:2']['hp']-=1
            if field=='techniques':s['world']['synthesis_techniques'][1]+=1
            if field=='old_source':s['world']['pets']['1:1']=deepcopy(s['world']['pets']['1:6'])
            if field=='failed':r['status']='failed'
            if field=='extra_action':r['requests'].append({'path':'/api/pets/synthesis/execute'})
            with self.subTest(field=field),self.assertRaises(AssertionError):d.historical_reference(r,p,raw)
        for code in ('66','67','68','44'):
            h=history();h[-1].pop(next(i for i,r in enumerate(h[-1]) if r['data'].startswith(code)))
            with self.subTest(missing=code),self.assertRaises(AssertionError):d.historical_reference(*h)
    def test_slot6_summon_exact_source_and_generation_not_old_slot1(self):
        s=state();s['world']['map']='023';body=d.expected_post(d.SUMMON,s,312,dict(request_id=UUID))
        self.assertEqual((body['pocket_slot'],body['active_slot']),(6,0));self.assertEqual(body['expected_source'],s['world']['pets']['1:6'])
        for change in ('old_slot','stale_generation','source_hp'):
            b=deepcopy(body)
            if change=='old_slot':b['pocket_slot']=1
            if change=='stale_generation':b['expected_source']['generation']-=1
            if change=='source_hp':b['expected_source']['hp']-=1
            budget=d.Budget();budget.claim(d.LOGIN,{},{});budget.claim(d.SELECT,{},{})
            with self.subTest(change=change),self.assertRaises(AssertionError):budget.claim(d.SUMMON,b,body)
        for field,value in [('map','057'),('extra_pet',None),('active',None),('variant',1)]:
            a=deepcopy(s)
            if field=='map':a['world']['map']=value
            if field=='extra_pet':a['world']['pets']['1:1']=deepcopy(a['world']['pets']['1:6'])
            if field=='active':a['world']['pets']['0:0']=a['world']['pets'].pop('1:6')
            if field=='variant':a['world']['pets']['1:6']['variant']=value
            with self.subTest(field=field),self.assertRaises((AssertionError,ValueError)):d.expected_post(d.SUMMON,a,312,dict(request_id=UUID))
    def test_first_core_stops_hunt_and_unknown_never_retries(self):
        def ready():
            b=d.Budget()
            for path in (d.LOGIN,d.SELECT,d.SUMMON,d.ATTACK,d.STOP,d.CORE):b.claim(path,{},{})
            return b
        b=ready();b.claim(d.RESYNC,{},{});b.claim(d.LOGOUT,{},{})
        for path in (d.MOVE,d.STOP,d.ATTACK,d.CORE,d.SUMMON):
            b=ready()
            with self.subTest(path=path),self.assertRaises(AssertionError):b.claim(path,{},{})
            with self.assertRaises(AssertionError):b.claim(d.RESYNC,{},{})
            b.claim(d.LOGOUT,{},{})
        for forbidden in ('/api/pets/revive/scroll','/api/pets/recall','/api/pets/synthesis/execute','/api/npc/open','/api/pickup'):
            with self.subTest(forbidden=forbidden),self.assertRaises(AssertionError):d.expected_post(forbidden,state(),312,{})
        b=d.Budget(1)
        for path in (d.LOGIN,d.SELECT,d.SUMMON,d.ATTACK):b.claim(path,{},{})
        with self.assertRaises(AssertionError):b.claim(d.ATTACK,{},{})
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{})
        for _ in range(299):b.claim(d.MOVE,{},{})
        b.claim(d.STOP,{},{})
        with self.assertRaises(AssertionError):b.claim(d.MOVE,{},{})
    def test_reused_acquisition_requires_current67_own87_and_receipt(self):
        before,after,body,rows=synthetic_acquisition()
        got=d.core.core_receipt(before,after,body,rows)
        self.assertEqual(got['new_key'],'1:1');self.assertEqual(got['new_pet']['resource'],21)
        for i in range(3):
            with self.subTest(missing=i),self.assertRaises(AssertionError):d.core.core_receipt(before,after,body,rows[:i]+rows[i+1:])
        for field in ('epoch','owner','extra81','prior'):
            a=deepcopy(after);e=deepcopy(rows)
            if field=='epoch':a['epoch']+=1
            if field=='owner':e[1]['actor']='3:999'
            if field=='extra81':a['packet_counts']['zone:send:129']+=1
            if field=='prior':a['world']['inventory_operation']['prior_session']=True
            with self.subTest(field=field),self.assertRaises(AssertionError):d.core.core_receipt(before,a,body,e)
    def test_exact_pointer_non_dispatch_boundary_includes_full_assets(self):
        s=state();ui=dict(pending=0,liveReady=True,sameContext=True)
        self.assertTrue(d.undispatched_pointer(s,deepcopy(s),1,1,None,ui,[]))
        for field in ('epoch','retry','motion','pending','send72','receive75','gold','pet','context','errors','http'):
            a=deepcopy(s);u=deepcopy(ui);errors=[];count=1
            if field in ('epoch','retry'):a[field]+=1
            if field=='motion':a['latest'][0]['generation']+=1
            if field=='pending':a['pending']={'request_id':1}
            if field in ('send72','receive75'):a['packet_counts']['zone:'+('send:114' if field=='send72' else 'receive:117')]=1
            if field=='gold':a['world']['player']['gold']+=1
            if field=='pet':a['world']['pets']['1:6']['hp']-=1
            if field=='context':u['sameContext']=False
            if field=='errors':errors=['synthetic']
            if field=='http':count=2
            with self.subTest(field=field):self.assertFalse(d.undispatched_pointer(s,a,1,count,None,u,errors))
    def test_actual_gate_navigation_uses_current_six_pets_and_finite_hitboxes(self):
        s=state();before=deepcopy(s);gate,bounds,target=d.GATES['057']
        plan=d.navigation(s,[bounds[0],bounds[2]],gate=gate)
        self.assertGreaterEqual(len(plan['path']),2);self.assertLessEqual(len(plan['path']),17);self.assertEqual(s,before)
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.page=Mock();r.page.evaluate.side_effect=[False,True];r.center=lambda cell:None
            with patch.dict(r.navigation_plan.__globals__,navigation=Mock(side_effect=[dict(target=[1,2]),dict(target=[2,3])])):
                self.assertEqual(r.navigation_plan(s,[1,2])['target'],[2,3])
            r.page.evaluate.side_effect=None;r.page.evaluate.return_value=False
            with patch.dict(r.navigation_plan.__globals__,navigation=Mock(return_value=dict(target=[1,2]))):
                with self.assertRaises(AssertionError):r.navigation_plan(s,[1,2])
            self.assertEqual(r.page.evaluate.call_count,10)
    def test_entry_uses_current_raw66_and_all_six67(self):
        r0=d.read(d.ROOT/d.REPORT);s=deepcopy(next(x['state'] for x in r0['steps'] if x['step']=='entry_312'))
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.epoch=r.attempt=312;r.retry=s['retry'];r.page=Mock();r.collect=lambda:None
            r.snapshot=lambda *x:None;r.view=lambda *x:None;r.shot=lambda *x:None;r.report['events']=r0['events']
            with patch.object(d,'current_raw',return_value=history()[-1]):r.entry(s,initial=True)
            self.assertEqual(r.report['entries'][-1]['raw']['pet_count'],6)
            a=deepcopy(s);a['latest'][0]['cell']=[131,97];r.entry_pending=True
            with self.assertRaises(AssertionError):r.entry(a,initial=True)
    def test_no_drop_partial_but_recovery_still_required_in_normal_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.page=Mock();s=state();s['world']['map']='023';r.state=lambda:s;r.fresh_gateway=lambda x:None
            r.snapshot=lambda *x:None;r.observe=lambda:None;r.wait_auth=lambda **kw:(s,{})
            r.entry=lambda *a,**kw:None;r.wait=lambda *a,**kw:s;r.walk=lambda:setattr(r,'current_map','023')
            r.summon=Mock();r.hunt=Mock();r.recover=Mock(side_effect=RuntimeError('synthetic recovery reached'))
            r.click=lambda *a:None
            with patch.object(d,'expected_post',return_value={}):
                with self.assertRaisesRegex(RuntimeError,'synthetic recovery reached'):r.normal()
            r.summon.assert_called_once();r.hunt.assert_called_once();r.recover.assert_called_once()
            self.assertEqual(d.core.classify(None,True),'partial')
    def test_hunt_stops_first_drop_without_sex_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);s=synthetic_active();r.inspect=lambda x:x;r.state=lambda:s;r.page=Mock()
            drop={'id':7};r.fight=Mock(return_value=drop);r.acquire=Mock()
            with patch.object(d.core,'layer1_goals',return_value=[[150,205]]),patch.object(d.core,'pet_paths',return_value={}):r.hunt()
            r.fight.assert_called_once();r.acquire.assert_called_once_with(drop);self.assertEqual(r.report['stop_reason'],'core_acquired')
    def test_audit_forbids_recall_revive_economic_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);s=state();r.audit(s)
            for direction,code in [('send',0xc3),('send',0x8c),('send',0xa0),('send',0xa6),('receive',0xa4),('receive',0xa3),('receive',0x8e)]:
                a=deepcopy(s);a['packet_counts'][f'zone:{direction}:{code}']=1
                with self.subTest(direction=direction,code=code),self.assertRaises(AssertionError):r.audit(a)
    def test_changed_ownership_forbids_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.owned=True;s=state();s['epoch']=999;r.state=lambda:s;r.page=Mock()
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called();self.assertTrue(r.owned)
    def test_raw_suffix_keeps_hunt_evidence_and_rejects_changed_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'raw';prefix=b'{"epoch":1,"received_ms":1,"data":"9100"}\n';p.write_bytes(prefix)
            a=args();a.raw_capture=str(p);a.raw_prefix_bytes=len(prefix);a.raw_prefix_sha256=hashlib.sha256(prefix).hexdigest()
            rows=[dict(epoch=314,received_ms=i,data=f'{code:02x}00') for i,code in enumerate((0x70,0x77,0x87,0x67,0xb6,0xb8,0xbd,0xbe))]
            p.write_bytes(prefix+b''.join((json.dumps(x)+'\n').encode() for x in rows));self.assertEqual(d.current_raw(a),rows)
            p.write_bytes(b' '+p.read_bytes()[1:])
            with self.assertRaises(AssertionError):d.current_raw(a)
    def test_mock_production_recovery_no_replay_or_old_receipt_repair(self):
        # Synthetic transport only; actual entry/raw/full-assets path is covered above.
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);before=synthetic_active();after=deepcopy(before)
            r.epoch=r.attempt=before['epoch'];r.retry=before['retry'];r.current_map='023'
            after['epoch']+=1;after['retry']+=1;after['world']['pet_operation']=None
            r.inspect=lambda x:x;r.state=Mock(side_effect=[before,after]);r.collect=lambda:None;r.snapshot=lambda *x:None
            r.entry=lambda x:None;r.wait_auth=lambda **kw:(after,{'accepted':True});r.page=Mock()
            def dispatch(*x):
                r.armed=None;r.report['requests'].append({'path':d.RESYNC})
                return {'resyncing':True,'epoch':before['epoch']}
            r.page.evaluate.side_effect=dispatch
            with patch.object(d.core,'saved_owner_path',return_value=[after['world']['player']['cell']]):r.recover()
            self.assertTrue(r.report['recovery_verified']);self.assertTrue(r.report['recovery']['no_old_ACK_repair'])
            self.assertFalse(r.report['recovery']['owner_experience_save_verified'])
            self.assertEqual([x['path'] for x in r.report['requests']],[d.RESYNC])
            r.epoch=r.attempt=before['epoch'];r.retry=before['retry'];r.state=Mock(side_effect=[before,after])
            after['world']['inventory_operation']={'status':'confirmed','prior_session':True}
            with patch.object(d.core,'saved_owner_path',return_value=[after['world']['player']['cell']]):
                with self.assertRaises(AssertionError):r.recover()
            self.assertFalse(r.report['recovery_verified'])
            after['world']['inventory_operation']=None;after['world']['pet_operation']={'status':'confirmed'}
            r.epoch=r.attempt=before['epoch'];r.retry=before['retry'];r.state=Mock(side_effect=[before,after])
            with patch.object(d.core,'saved_owner_path',return_value=[after['world']['player']['cell']]):
                with self.assertRaises(AssertionError):r.recover()
            self.assertFalse(r.report['recovery_verified'])
    def test_raw_archive_failure_cannot_leave_a_passed_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.report['status']='passed'
            with patch.object(d.core.Run,'execute',return_value=0),patch.object(d,'current_raw',side_effect=AssertionError('synthetic changed prefix')):r.execute()
            self.assertEqual(r.report['status'],'failed');self.assertIn('raw_archive_error',r.report)

    def test_root_source_lease_raw_binding_and_finite_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp).resolve();a=args();a.exclusive_root_lease=True;a.source_digest=d.digest({})
            a.offline_state=str(folder/'offline.json');a.root_lease=str(folder/'lease.json');a.raw_capture=str(folder/'raw')
            a.raw_prefix_bytes=0;a.raw_prefix_sha256=hashlib.sha256(b'').hexdigest();Path(a.raw_capture).write_bytes(b'')
            s=deepcopy(next(x['state'] for x in d.read(d.ROOT/d.REPORT)['steps'] if x['step']=='fresh_gateway'));s['epoch']=313
            Path(a.offline_state).write_text(json.dumps(s));a.offline_state_sha256=d.sha(Path(a.offline_state))
            lease=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
                source_commit=a.source_commit,loaded_gateway_commit=a.source_commit,source_digest=a.source_digest,gateway_pid=a.gateway_pid,
                before_offline_epoch=313,offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
                historical_evidence_sha256=d.PINS,raw_capture=a.raw_capture,raw_prefix_bytes=0,raw_prefix_sha256=a.raw_prefix_sha256,
                purpose='T673 synthetic offline unit only',expected_end='owned offline')
            def write(v):Path(a.root_lease).write_text(json.dumps(v));a.root_lease_sha256=d.sha(Path(a.root_lease))
            write(lease)
            with patch.object(d,'hashes',return_value={}),patch.object(d,'head',return_value=a.source_commit):
                self.assertEqual(d.preflight(a)[1]['epoch'],312)
                for key in ('owner','status','serial','historical_evidence_sha256','source_digest','raw_prefix_sha256','gateway_pid'):
                    b=deepcopy(lease);b[key]='synthetic-wrong';write(b)
                    with self.subTest(key=key),self.assertRaises(AssertionError):d.preflight(a)
                write(lease)
                for key,value in [('max_seconds',901),('max_kills',31),('before_epoch',312)]:
                    b=deepcopy(a);setattr(b,key,value)
                    with self.subTest(key=key),self.assertRaises(AssertionError):d.preflight(b)
    def test_cli_help_digest_without_browser_or_optional_cache(self):
        with patch.object(d.Run,'execute',side_effect=AssertionError('No browser')):
            with contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as ex:d.main(['--help'])
            self.assertEqual(ex.exception.code,0)
            with contextlib.redirect_stdout(io.StringIO()) as buf:self.assertEqual(d.main(['--print-source-digest']),0)
            self.assertRegex(buf.getvalue().strip(),r'^[0-9a-f]{64}$')
            with self.assertRaises(AssertionError):d.main(['--print-source-digest','--execute-partner-cycle-live'])


if __name__=='__main__':unittest.main()
