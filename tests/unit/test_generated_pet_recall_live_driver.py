"""T679 offline: actual T676 baseline; all new entries/recalls are synthetic."""
import _paths
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import socket
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_generated_pet_recall_live as d

UUID='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'

def fixture(*,pocket=False,source=None,epoch=316):
    """Explicit synthetic reentry, derived from actual immutable record bytes."""
    r=d.read(d.ROOT/d.REPORT);base=d.baseline() if source is None else source
    s=deepcopy(next(v['state'] for v in r['steps'] if v['step']=='entry_314'));s['epoch']=epoch
    events=[deepcopy(e) for e in r['events'] if e.get('epoch')==314 and e['id']<=s['last_event_id']]
    raw=[deepcopy(v) for v in d.raw_rows((d.ROOT/d.RAW).read_bytes()) if v['data'][:2] in ('66','67','68','43','44')]
    pet=base['world']['pets']['1:0' if pocket else '0:0'];packet=bytearray.fromhex(pet['origin']['record_hex'])
    packet[0:2]=bytes((1 if pocket else 0,0));packet[30]=pet['variant'];packet[61]=0
    struct.pack_into('<14H',packet,62,*pet['stats']);packet[100]=pet['synergy']
    life=d.x.PetLifecycle(epoch)
    for row in raw:
        row['epoch']=epoch
        if row['data'].startswith('670100'):row['data']='67'+packet.hex()
    for e in events:
        e['epoch']=epoch
        if e['type']=='owner_pets':
            row=next(v for v in raw if v['received_ms']==e['received_ms'] and int(v['data'][:2],16)==e['opcode'])
            life.apply(bytes.fromhex(row['data']),epoch,e['sequence']);e['pets']=d.x._rows(life.snapshot()['records']);e['revision']=life.snapshot()['revision']
    s['world']['pets']=d.x._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
    if not pocket:
        m=deepcopy(base['latest'][1]);m.pop('request_id',None);m['generation']=s['world']['pets']['0:0']['generation'];m['cell']=m['target']=s['world']['player']['cell'];s['latest'].append(m)
    return s,events,raw,life


def append(s,events,raw,life,body):
    seq=life.snapshot()['last_sequence']+1;eventid=max(e['id'] for e in events)+1;ms=raw[-1]['received_ms']+1
    life.apply(body,s['epoch'],seq);snap=life.snapshot();s['world']['pets']=d.x._rows(snap['records']);s['world']['pet_roster_revision']=snap['revision'];s['last_event_id']=eventid
    events.append(dict(type='owner_pets',epoch=s['epoch'],id=eventid,sequence=seq,received_ms=ms,revision=snap['revision'],opcode=body[0],pets=deepcopy(s['world']['pets'])))
    raw.append(dict(epoch=s['epoch'],received_ms=ms,data=body.hex()));key='zone:receive:'+str(body[0]);s['packet_counts'][key]=s['packet_counts'].get(key,0)+1


def recalled(*,retired_update=False):
    s,e,r,life=fixture();before=deepcopy(s);body=d.expected_post(d.RECALL,s,s['epoch'],dict(request_id=UUID))
    target=bytearray.fromhex(s['world']['pets']['0:0']['record_hex']);target[0]=1
    append(s,e,r,life,b'\x53\x00')
    if retired_update:
        append(s,e,r,life,struct.pack('<BBBH',0xbd,0,10,4));struct.pack_into('<H',target,82,4)
    append(s,e,r,life,struct.pack('<BBBIII',0x8e,0,0,0,0,0));append(s,e,r,life,b'\x67'+target)
    op=dict(kind='pet_recall',request_id=UUID,epoch=s['epoch'],active_slot=0,pocket_slot=0,source_generation=body['expected_source']['generation'],status='confirmed')
    s['world']['pet_operation']=op;s['packet_counts']['zone:send:140']=1;s['last_event_id']+=1
    e.append(dict(type='pet_operation',epoch=s['epoch'],id=s['last_event_id'],operation=deepcopy(op)))
    return before,s,body,e,r,life


def args():return argparse.Namespace(before_epoch=317,max_seconds=600,source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest='b'*64,gateway_pid=123,root_lease_sha256='c'*64,offline_state_sha256='d'*64)


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('Offline T679 prohibits sockets'));p.start();self.addCleanup(p.stop)
    def test_actual_baseline_pins_zero_recall_saved_active(self):
        s=d.baseline();self.assertEqual(s['epoch'],314);self.assertEqual(set(s['world']['pets']),d.ACTIVE)
        self.assertEqual(s['world']['pets']['0:0']['stats'][10:12],[3,3]);self.assertEqual(s['world']['player']['gold'],2825212)
        self.assertEqual(len(s['world']['inventory']['pocket']),12)
        with patch.dict(d.PINS,{d.RAW:'0'*64}),self.assertRaises(AssertionError):d.baseline()
    def test_actual316_pre66_bc_has_no_owner_event_and_new_baseline_is4(self):
        r=d.read(d.ROOT/d.CONT_REPORT);raw=d.raw_rows((d.ROOT/d.CONT_RAW).read_bytes())
        s=r['steps'][-1]['state'];proof=d.replay(s,r['events'],raw)
        self.assertEqual(proof['pre_entry_raw'],raw[:1])
        self.assertEqual(proof['initial_pets']['0:0']['stats'][10:12],[3,3])
        self.assertEqual(d.continuation_baseline()['world']['pets']['0:0']['stats'][10:12],[4,4])
        self.assertEqual([v['path'] for v in r['requests']],[d.LOGIN,d.SELECT,d.LOGOUT])
        with patch.dict(d.CONT_PINS,{d.CONT_RAW:'0'*64}),self.assertRaises(AssertionError):d.continuation_baseline()
    def test_pre66_exception_cannot_hide_unknown_duplicate_or_post66_body(self):
        r=d.read(d.ROOT/d.CONT_REPORT);raw=d.raw_rows((d.ROOT/d.CONT_RAW).read_bytes());s=r['steps'][-1]['state']
        for kind in ('duplicate','bad_hp','other_slot','unknown','post66','missing66'):
            rows=deepcopy(raw)
            if kind=='duplicate':rows.insert(0,deepcopy(rows[0]))
            if kind=='bad_hp':
                b=bytearray.fromhex(rows[0]['data']);b[22]^=1;rows[0]['data']=b.hex()
            if kind=='other_slot':rows[0]['data']='bc01'+rows[0]['data'][4:]
            if kind=='unknown':rows[0]['data']='8f000000000000'
            if kind=='post66':rows[0],rows[1]=rows[1],rows[0]
            if kind=='missing66':rows.pop(1)
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.replay(s,r['events'],rows)
    def test_saved_active_full_six_new67_budget0_and_raw(self):
        s,e,r,_=fixture();proof=d.replay(s,e,r);d.cross_pets(d.baseline()['world']['pets'],proof['initial_pets']);d.x.entry_raw(s,r)
        self.assertEqual(s['world']['pets']['0:0']['budget'],0);self.assertEqual(len(proof['raw']),6)
    def test_saved_stats_identity_non_target_and_unknown_raw_change_rejected(self):
        s,e,r,_=fixture()
        for key,offset in [('0:0',82),('0:0',2),('0:0',92),('1:2',82),('1:2',61)]:
            pets=deepcopy(s['world']['pets']);row=pets[key];packet=bytearray.fromhex(row['record_hex']);packet[offset]^=1
            pets[key]=d.x._rows({'p':dict(generation=row['generation'],projection=d.leaf.PetView.from_packet(b'\x67'+packet).public())})['p']
            with self.subTest(key=key,offset=offset),self.assertRaises(AssertionError):d.cross_pets(d.baseline()['world']['pets'],pets)
    def test_passive_actual_body_required_current_full_bc_and_bd(self):
        s,e,r,life=fixture();initial=deepcopy(s)
        append(s,e,r,life,struct.pack('<BB14HB',0xbc,0,*s['world']['pets']['0:0']['stats'],0))
        append(s,e,r,life,struct.pack('<BBBH',0xbd,0,10,4))
        proof=d.replay(s,e,r);d.cross_pets(d.baseline()['world']['pets'],proof['initial_pets'])
        self.assertEqual(s['world']['pets']['0:0']['hp'],4)
        for kind in ('raw','revision','sequence','epoch','non_target','projection','extra_raw'):
            a,ee,rr=deepcopy(s),deepcopy(e),deepcopy(r)
            if kind=='raw':rr.pop()
            if kind=='revision':ee[-1]['revision']+=1
            if kind=='sequence':ee[-1]['sequence']=0
            if kind=='epoch':ee[-1]['epoch']-=1
            if kind=='non_target':ee[-1]['pets']['1:2']['hp']-=1;a['world']['pets']['1:2']['hp']-=1
            if kind=='projection':a['world']['pets']['0:0']['hp']=5
            if kind=='extra_raw':rr.insert(-1,dict(epoch=s['epoch'],received_ms=rr[-1]['received_ms']-.5,data='bd000a0400'))
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.replay(a,ee,rr)
    def test_recall_unique_53_8e_new67_firstempty0(self):
        before,s,body,e,r,_=recalled();self.assertEqual(d.operation_result(before,s,body,e,r,d.RECALL)['status'],'confirmed')
        self.assertEqual(d.replay(s,e,r)['phase'],[0x53,0x8e,0x67])
        for kind in ('53','8e','67','receipt','old_epoch','extra8c','old_source','new67_hp'):
            a,ee,rr,b=deepcopy(s),deepcopy(e),deepcopy(r),deepcopy(body)
            if kind in ('53','8e','67'):rr=[v for i,v in enumerate(rr) if not(i>=10 and v['data'].startswith(kind))]
            if kind=='receipt':ee=[v for v in ee if v['type']!='pet_operation']
            if kind=='old_epoch':a['epoch']-=1
            if kind=='extra8c':a['packet_counts']['zone:send:140']=2
            if kind=='old_source':b['expected_source']['hp']=2
            if kind=='new67_hp':rr[-1]['data']=rr[-1]['data'][:166]+'ffff'+rr[-1]['data'][170:]
            with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):d.operation_result(before,a,b,ee,rr,d.RECALL)
    def test_retired_target_bd_requires_matching_recalled67(self):
        before,s,body,e,r,_=recalled(retired_update=True)
        self.assertEqual(d.operation_result(before,s,body,e,r,d.RECALL)['status'],'confirmed')
        self.assertEqual(s['world']['pets']['1:0']['hp'],4)
        with self.assertRaises(AssertionError):d.replay(s,e,[v for v in r if not v['data'].startswith('bd')])
    def test_entry_must_be_active_and_never_inherit_old8f(self):
        s,e,r,_=fixture()
        for kind in ('missing_pet','pocket_source','8f','duplicate_pet'):
            a,ee,rr=deepcopy(s),deepcopy(e),deepcopy(r)
            if kind=='missing_pet':ee=[v for v in ee if not(v['type']=='owner_pets' and v['revision']==3)]
            if kind=='pocket_source':rr[next(i for i,v in enumerate(rr) if v['data'].startswith('670000'))]['data']='67'+d.baseline()['world']['pets']['0:0']['origin']['record_hex']
            if kind=='8f':rr.insert(-1,dict(epoch=s['epoch'],received_ms=rr[-1]['received_ms']-.5,data='8f000000000000'))
            if kind=='duplicate_pet':rr[next(i for i,v in enumerate(rr) if v['data'].startswith('670102'))]['data']=next(v['data'] for v in rr if v['data'].startswith('670103'))
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.replay(a,ee,rr)
    def test_recovered_fullsix_has_no_active_or_old_recall_replay(self):
        before,s,body,e,r,_=recalled();after,events,raw,_=fixture(pocket=True,source=s,epoch=317)
        proof=d.replay(after,events,raw,entry_layout=d.POCKET);d.cross_pets(s['world']['pets'],proof['initial_pets'])
        with self.assertRaises(AssertionError):d.replay(after,events,raw)
        with self.assertRaises(AssertionError):d.cross_pets(before['world']['pets'],proof['initial_pets'])
    def test_protected_assets_and44_rejected(self):
        before,s,body,e,r,_=recalled()
        for kind in ('gold','inventory','techniques'):
            a=deepcopy(s)
            if kind=='gold':a['world']['player']['gold']+=1
            if kind=='inventory':a['world']['inventory']['pocket']['2']['count']-=1
            if kind=='techniques':a['world']['synthesis_techniques'][0]+=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.operation_result(before,a,body,e,r,d.RECALL)
    def test_only_five_posts_single_attempt_poison_and_owned_close(self):
        b=d.Budget()
        for path in (*d.ORDER,d.LOGOUT):b.claim(path,{},{})
        for path in (d.RECALL,d.RESYNC,d.LOGIN,d.LOGOUT):
            with self.assertRaises(AssertionError):b.claim(path,{},{})
        for path in (d.g.SUMMON,d.g.MOVE,'/api/attack','/api/pets/revive/scroll',d.x.EXECUTE,d.RESYNC):
            b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{})
            with self.assertRaises(AssertionError):b.claim(path,{},{})
            with self.assertRaises(AssertionError):b.claim(d.RECALL,{},{})
            b.claim(d.LOGOUT,{},{})
        b=d.Budget()
        for path in (d.LOGIN,d.SELECT,d.RECALL):b.claim(path,{},{})
        b.poisoned=True
        with self.assertRaises(AssertionError):b.claim(d.RECALL,{},{})
        with self.assertRaises(AssertionError):b.claim(d.RESYNC,{},{})
        b.claim(d.LOGOUT,{},{})
    def test_all_forbidden_endpoints_and_incomplete_source_rejected(self):
        s=fixture()[0]
        for path in (d.g.SUMMON,d.g.MOVE,'/api/attack','/api/core/pickup','/api/pets/revive/scroll',d.x.OPEN,d.x.QUERY,d.x.EXECUTE):
            with self.assertRaises(AssertionError):d.expected_post(path,s,s['epoch'],{})
        for key,val in (('stats_current',False),('status',1),('equipment_durations',[1,0,0])):
            a=deepcopy(s);a['world']['pets']['0:0'][key]=val
            with self.assertRaises(AssertionError):d.expected_post(d.RECALL,a,a['epoch'],dict(request_id=UUID))
    def test_preview_cancel_before_final_select_and_immediate_single_submit(self):
        before,after,body,events,raw,_=recalled();order=[]
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=316;preview=deepcopy(before);preview['world']['pets']['0:0']['hp']=2;preview['world']['pets']['0:0']['stats'][10]=2
            run.state=lambda:preview;run.inspect=lambda s:s
            run.panel=lambda s:None;run.snapshot=lambda *a:order.append('snapshot');run.shot=lambda s:order.append('shot');run.frozen=lambda:order.append('frozen')
            run.sync_events=lambda s:None;run.page=Mock();run.wait=lambda predicate:after;run.report['events']=events
            run.page.locator.return_value.select_option.side_effect=lambda *a:order.append('select')
            run.page.locator.return_value.click.side_effect=lambda *a:order.append('cancel')
            def click(selector,path,state):order.append('submit');run.report['requests'].append(dict(path=path,body=body))
            run.click=click;run.dispatch_before=before
            with patch.object(d,'current_raw',return_value=raw):run.operation()
            self.assertEqual(order[:6],['select','shot','cancel','frozen','select','submit'])
            self.assertTrue(run.report['recall_confirmed']);self.assertEqual(run.report['cancel_zero_POST'],[d.RECALL])
            self.assertEqual(run.report['recall']['before'],before);self.assertNotEqual(run.report['recall']['before'],preview)
    def test_actual_guard_rechecks_source_and_captures_dispatch_preimage(self):
        s=fixture()[0];body=d.expected_post(d.RECALL,s,s['epoch'],dict(request_id=UUID))
        with tempfile.TemporaryDirectory() as tmp:
            for stale in (False,True):
                run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=run.attempt=s['epoch'];run.retry=0
                run.before=s;run.reference=s['world'];run.armed=d.RECALL;run.frozen=lambda:None;run.inspect=lambda s:s
                run.save=lambda:None;run.safe_save=lambda:None
                current=deepcopy(s)
                if stale:current['world']['pets']['0:0']['hp']=4;current['world']['pets']['0:0']['stats'][10]=4
                run.state=lambda:current
                for path in (d.LOGIN,d.SELECT):run.budget.claim(path,{},{})
                route=Mock();route.request.url=d.ORIGIN+d.RECALL;route.request.method='POST';route.request.post_data_json=body
                run.guard(route)
                if stale:
                    route.abort.assert_called_once();route.continue_.assert_not_called();self.assertTrue(run.budget.poisoned)
                    self.assertEqual(run.report['requests'],[])
                else:
                    route.continue_.assert_called_once();route.abort.assert_not_called()
                    self.assertEqual(run.dispatch_before,current);self.assertEqual(run.report['requests'][0]['body'],body)
    def test_owned_cleanup_refuses_foreign_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.owned=True;s=fixture()[0];s['epoch']=999;run.state=lambda:s;run.page=Mock()
            with self.assertRaises(AssertionError):run.cleanup()
            run.page.evaluate.assert_not_called()
    def test_fresh_preflight_exact_lease_boundary_and600_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp).resolve();a=args();a.exclusive_root_lease=True;a.source_digest=d.digest({})
            a.raw_capture=str(folder/'raw');Path(a.raw_capture).write_bytes(b'');a.raw_prefix_bytes=0;a.raw_prefix_sha256=hashlib.sha256(b'').hexdigest()
            a.offline_state=str(folder/'offline');a.root_lease=str(folder/'lease')
            fresh=d.read(d.ROOT/d.CONT_REPORT)['terminal_state'];fresh['retry']=0;fresh['transport']['last_close']=None
            Path(a.offline_state).write_text(json.dumps(fresh));a.offline_state_sha256=d.sha(Path(a.offline_state))
            lease=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',source_commit=a.source_commit,
                loaded_gateway_commit=a.source_commit,source_digest=a.source_digest,gateway_pid=a.gateway_pid,before_offline_epoch=317,
                offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',historical_evidence_sha256={**d.PINS,**d.CONT_PINS},
                raw_capture=a.raw_capture,raw_prefix_bytes=0,raw_prefix_sha256=a.raw_prefix_sha256,purpose='T679 synthetic test',expected_end='offline')
            def write(v):Path(a.root_lease).write_text(json.dumps(v));a.root_lease_sha256=d.sha(Path(a.root_lease))
            write(lease)
            with patch.object(d,'head',return_value=a.source_commit),patch.object(d,'hashes',return_value={}):
                self.assertEqual(d.preflight(a)[1]['epoch'],316)
                for key in ('historical_evidence_sha256','gateway_pid','raw_prefix_sha256','before_offline_epoch','purpose'):
                    bad=deepcopy(lease);bad[key]=None if key!='purpose' else 'T676';write(bad)
                    with self.subTest(key=key),self.assertRaises(AssertionError):d.preflight(a)
                write(lease);a.max_seconds=601
                with self.assertRaises(AssertionError):d.preflight(a)
                a.max_seconds=600;a.before_epoch=316
                with self.assertRaises(AssertionError):d.preflight(a)
                a.before_epoch=317;Path(a.raw_capture).write_text(json.dumps(dict(epoch=318,received_ms=1,data='5300'))+'\n')
                with self.assertRaises(AssertionError):d.preflight(a)
    def test_new66_coordinate_and_saved_entry_without_mocking_pet_proof(self):
        s,e,raw,_=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=s['epoch'];run.sync_events=lambda s:None;run.inspect=lambda s:s
            run.snapshot=lambda *a:None;run.view=lambda s:None;run.shot=lambda s:None;run.report['events']=e
            with patch.object(d,'current_raw',return_value=raw):run.entry(s,initial=True)
            self.assertEqual(run.reference['player']['cell'],s['world']['player']['cell'])
            self.assertEqual(run.report['entries'][-1]['lifecycle']['initial_pets'],s['world']['pets'])
    def test_new_entry_can_prove_passive_bd_after_saved_active67(self):
        s,e,raw,life=fixture();append(s,e,raw,life,struct.pack('<BBBH',0xbd,0,10,4))
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=s['epoch'];run.sync_events=lambda s:None;run.inspect=lambda s:s
            run.snapshot=lambda *a:None;run.view=lambda s:None;run.shot=lambda s:None;run.report['events']=e
            with patch.object(d,'current_raw',return_value=raw):run.entry(s,initial=True)
            self.assertEqual(run.reference['pets']['0:0']['hp'],4)
            self.assertEqual(run.report['entries'][-1]['lifecycle']['initial_pets']['0:0']['hp'],3)
    def test_mock_resync_no_replay_old_receipt_isolation(self):
        before=fixture()[0];after=deepcopy(before);after['epoch']=317;after['retry']=1
        with tempfile.TemporaryDirectory() as tmp:
            run=d.Run(args(),{},d.baseline(),Path(tmp));run.epoch=run.attempt=316;run.retry=0;run.inspect=lambda s:s;run.state=lambda:before
            run.sync_events=lambda s:None;run.snapshot=lambda *a:None;run.entry=lambda s:None;run.display=lambda s:None
            run.wait_auth=lambda **kw:(after,{'accepted':True});run.page=Mock()
            def dispatch(*a):run.armed=None;run.report['requests'].append(dict(path=d.RESYNC));return dict(resyncing=True,epoch=316)
            run.page.evaluate.side_effect=dispatch;run.recover();self.assertTrue(run.report['recovery_verified'])
            self.assertEqual([v['path'] for v in run.report['requests']],[d.RESYNC])
            run.display=d.g.Run.display.__get__(run);run.report['recall']=dict(receipt=dict(kind='pet_recall',status='confirmed',epoch=316))
            run.shot=lambda *a:None;before['world']['pet_operation']=dict(run.report['recall']['receipt'],prior_session=True);run.display('recovered')
            before['world']['pet_operation']['epoch']=317
            with self.assertRaises(AssertionError):run.display('recovered')
    def test_help_offline(self):
        import contextlib,io
        with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as e:d.main(['--help'])
        self.assertEqual(e.exception.code,0)

if __name__=='__main__':unittest.main()
