"""T668 offline SYNTHETIC fixtures, no network/browser/shared cache/live claim.
Historical T664 data is only a seed; all edited packets/reports/outcomes are synthetic.
"""
import _paths
import argparse
from copy import copy, deepcopy
import contextlib
import hashlib
import io
import json
from pathlib import Path
import socket
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_pet_synthesis_execute_live as d
import test_core_revive_return_live_driver as seed

ID='33333333-3333-4333-8333-333333333333'


def queried():
    s=seed.query_state();s['epoch']=668;s['world']['map_collision']['epoch']=668;s['world']['player']['cell']=deepcopy(s['latest'][0]['cell'])
    s['world']['pet_operation']=None;s['pet_revive_scroll_operation']=None;s['pet_synthesis_operation']=None;s['pet_synthesis_operations']=[]
    life=d.PetLifecycle(s['epoch'])
    for i,p in enumerate(s['world']['pets'].values(),1):life.apply(b'\x67'+bytes.fromhex(p['record_hex']),s['epoch'],i)
    s['world']['pets']=d._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=7
    f=s['pet_synthesis_service'];a,b=s['world']['pets']['1:0'],s['world']['pets']['1:1']
    r=dict(request_id=seed.ID2,main_slot=0,sub_slot=1,main_generation=a['generation'],sub_generation=b['generation'],service_revision=1,effective_rate=50,skill_level=1,base_rate=50,min_loss=3,loss_span=4)
    f['result']=r;f['candidate']=dict(query_request_id=r['request_id'],main_slot=0,sub_slot=1,main_generation=a['generation'],sub_generation=b['generation'],fee=2600,gold=2827812,affordable=True,price_profile=d.quote(17,9,100)['price_profile'],profile_id=d.synthesis_profile(a,b,r)['profile_id'])
    s['packet_counts']={'zone:send:155':1,'zone:receive:156':1,'zone:send:193':1,'zone:receive:194':1,'zone:receive:103':7}
    return s


def pack_inventory(s):
    out=b'\x68'
    for group in ('pocket','equipment'):
        rows=s['world']['inventory'][group];out+=bytes((len(rows),))
        for p in rows.values():out+=struct.pack('<BHHBBIBB',*(p[k] for k in ('slot','item','count','option','option_level','duration','synergy','synergy_level')))
    return out


def initial_raw(s):
    # SYNTHETIC modified historical66 plus synthetic new entry bodies.
    old=[json.loads(x) for x in (d.ROOT/d.prior.CONT_RAW).read_text().splitlines()]
    packet=bytearray.fromhex(next(r['data'] for r in old if r['data'].startswith('66')))
    w=s['world'];p=w['player'];struct.pack_into('<H',packet,5,p['entity_id']);struct.pack_into('<H',packet,7+14,57)
    packet[7+16:7+18]=bytes(p['cell']);struct.pack_into('<I',packet,7+20,p['gold'])
    packets=[bytes(packet),b'\x44\x0a'+struct.pack('<10H',*d.core.techniques(s)),pack_inventory(s)]
    packets += [b'\x67'+bytes.fromhex(p['record_hex']) for p in w['pets'].values()]
    return [dict(epoch=s['epoch'],received_ms=1000+i,data=b.hex()) for i,b in enumerate(packets)]


def fixture(outcome='success'):
    before=queried();body=d.expected_post(d.EXECUTE,before,before['epoch'],dict(request_id=ID));raw=initial_raw(before)
    raw.append(dict(epoch=668,received_ms=1020,data=bytes((0xc2,50,1,50,3,4)).hex()))
    life=d.PetLifecycle(668)
    for i,r in enumerate(raw[:-1],1):
        if r['data'].startswith('67'):life.apply(bytes.fromhex(r['data']),668,i)
    p=d.synthesis_profile(body['expected_main'],body['expected_sub'],body['expected_query']);p.pop('profile_id');p.update(min_loss=3,loss_span=4)
    snap=life.snapshot();model=d.PetSynthesisIntent(ID,0,1,life,expected_main=snap['records']['1:0'],expected_sub=snap['records']['1:1'],service=body['expected_service'],expected_service=body['expected_service'],profile=p,fee=2600,gold=2827812,sequence=len(raw))
    events=[dict(type='pet_synthesis_service',epoch=668,id=before['last_event_id'],state=deepcopy(before['pet_synthesis_service']))]
    after=deepcopy(before);packets=[b'\x91\0',b'\x91\1']
    if outcome=='success':
        new=bytearray.fromhex(before['world']['pets']['1:0']['record_hex']);struct.pack_into('<H',new,2,269);struct.pack_into('<H',new,35,26);packets.append(b'\x67'+new)
    packets += [struct.pack('<BI',0xbe,2825212),struct.pack('<BHBBH',0xa3,269 if outcome=='success' else 0,0,1,2 if outcome=='success' else 1)]
    gold=2827812
    for packet in packets:
        seq=len(raw)+1;stamp=1100+seq;raw.append(dict(epoch=668,received_ms=stamp,data=packet.hex()));pre=copy(life);oldgold=gold
        after['last_event_id']+=1
        if packet[0] in (0x91,0x67):
            life.apply(packet,668,seq);after['world']['pets']=d._rows(life.snapshot()['records']);after['world']['pet_roster_revision']=life.snapshot()['revision']
            events.append(dict(type='owner_pets',epoch=668,id=after['last_event_id'],opcode=packet[0],sequence=seq,revision=life.snapshot()['revision'],pets=deepcopy(after['world']['pets']),received_ms=stamp))
        elif packet[0]==0xbe:
            gold=2825212;after['world']['player']['gold']=gold;events.append(dict(type='gold',epoch=668,id=after['last_event_id'],gold=gold,received_ms=stamp))
        model.observe(packet,pre,life,668,seq,gold_before=oldgold,gold_after=gold)
    techniques=d.validate_synthesis_technique_growth(d.core.techniques(before),packets[-1],expected_skill=1)
    after['world']['synthesis_techniques']=techniques
    op={**model.public(),'status':'confirmed','evidence':model.evidence(),'outcome':outcome,'synthesis_techniques_before':d.core.techniques(before),'synthesis_techniques_after':techniques,'technique_growth_verified':True}
    after['pet_synthesis_operation']=op
    for type_,extra in (('pet_synthesis_operation',dict(operation=op)),('synthesis_techniques',dict(values=techniques,complete=True))):
        after['last_event_id']+=1;events.append(dict(type=type_,epoch=668,id=after['last_event_id'],**deepcopy(extra)))
    for packet in packets:
        k='zone:receive:'+str(packet[0]);after['packet_counts'][k]=after['packet_counts'].get(k,0)+1
    after['packet_counts']['zone:send:160']=1
    return before,after,body,events,raw


def args():
    return argparse.Namespace(before_epoch=667,source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest='b'*64,gateway_pid=123,
        root_lease_sha256='c'*64,offline_state_sha256='d'*64,max_seconds=600,baseline_report_sha256='e'*64,baseline_proof_sha256='f'*64)


def run(folder):return d.Run(args(),{},queried(),Path(folder))


def baseline_files(folder):
    """Synthetic passed T666-shaped evidence to exercise every offline gate."""
    folder=Path(folder); query=queried();qbody=dict(epoch=668,request_id=seed.ID2,expected_service=deepcopy(query['pet_synthesis_service']['service']),main_slot=0,sub_slot=1,expected_main=deepcopy(query['world']['pets']['1:0']),expected_sub=deepcopy(query['world']['pets']['1:1']))
    s=deepcopy(query);s['epoch']=669;s['retry']=1;s['pet_synthesis_service'].update(service=None,pending=None,result=None,candidate=None);s['packet_counts']={'zone:receive:68':1}
    raw=initial_raw(s);raw.append(dict(epoch=668,received_ms=1020,data='c23201320304'));(folder/'transition-packets.ndjson').write_text(''.join(json.dumps(x)+'\n' for x in raw))
    events=[dict(type='entry',epoch=669,id=1,map='057',cell=s['world']['player']['cell'],entity_id=s['world']['player']['entity_id']),
        dict(type='protocol',epoch=669,id=2,role='zone',direction='receive',opcode=102),
        dict(type='inventory',epoch=669,id=3,inventory=s['world']['inventory']),
        dict(type='quests_state',epoch=669,id=4,complete=True,quests=s['world']['quests']),
        dict(type='synthesis_techniques',epoch=669,id=5,complete=True,values=d.core.techniques(s))]
    events.append(dict(type='pet_synthesis_service',epoch=668,id=query['last_event_id'],state=deepcopy(query['pet_synthesis_service'])))
    query_before=deepcopy(query);query_before['last_event_id']-=1
    terminal=dict(mode='standalone',epoch=670,retry=1,phase='offline',ready=False,connected=False,world=None,pending=None,character_selection=None,transport=dict(zone_connections=0,handoffs=[],last_close=dict(epoch=669,complete=True,roles=['login','manager','zone'])))
    report=dict(tool='T666',status='passed',continuation_mode='after_t664_actual01',actual_game_server=True,real_browser=True,synthetic_events=False,source_commit='a'*40,
        query_verified=True,recovery_verified=True,cancel_zero_POST=True,cancel_zero_A0=True,normal_close_verified=True,ended_offline=True,protected_assets_verified=True,root_action_required=False,errors=[],actual_A0_verified=False,
        requests=[dict(path=p,body=dict(slot=2,name='1707120702') if p==d.SELECT else {}) for p in (d.LOGIN,d.SELECT,d.OPEN,d.QUERY,d.CLOSE,d.RESYNC,d.LOGOUT)],
        query=dict(before=query_before,after=query,body=qbody,eligible=True),steps=[dict(step='before_normal_close',state=s)],terminal_state=terminal,close_identity=dict(attempt=669,public=669,zones=1,retry=1),events=events,
        recovery=dict(no_old_POST_replay=True,full_assets_verified=True,old_query_isolated=True))
    rp=folder/'report.json';rp.write_text(json.dumps(report));proof=dict(status='verified_effective_synthesis_query_and_recovery',report_sha256=d.sha(rp),source_commit='a'*40,full_assets_recovered=True,effective_query_verified=True,cancel_zero_A0=True,normal_close=True,raw_sha256=d.sha(folder/'transition-packets.ndjson'))
    pp=folder/'proof.json';pp.write_text(json.dumps(proof));a=args();a.baseline_report=str(rp);a.baseline_proof=str(pp);a.baseline_report_sha256=d.sha(rp);a.baseline_proof_sha256=d.sha(pp)
    return a,report,proof


def repin(a,report,proof):
    Path(a.baseline_report).write_text(json.dumps(report));a.baseline_report_sha256=d.sha(Path(a.baseline_report));proof['report_sha256']=a.baseline_report_sha256
    Path(a.baseline_proof).write_text(json.dumps(proof));a.baseline_proof_sha256=d.sha(Path(a.baseline_proof))


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('No network in offline tests'));p.start();self.addCleanup(p.stop)
    def test_exact_normal_ui_intent_and_fixed_recipe(self):
        s=queried();body=d.expected_post(d.EXECUTE,s,668,dict(request_id=ID))
        self.assertEqual(body['expected_fee'],2600);self.assertEqual(body['expected_profile'],'t655-type2-208-21-269-v1')
        self.assertEqual(set(body),{'epoch','request_id','expected_service','expected_query','main_slot','sub_slot','expected_main','expected_sub','expected_fee','expected_gold','expected_profile'})
        for field in ('effective_rate','skill_level'):
            a=deepcopy(s);a['pet_synthesis_service']['result'][field]=0
            with self.assertRaises(AssertionError):d.expected_post(d.EXECUTE,a,668,dict(request_id=ID))
        for kind in ('gold','fee','tax','profile','sex','prior','equipment','epoch'):
            a=deepcopy(s)
            if kind=='gold':a['world']['player']['gold']+=1
            if kind=='fee':a['pet_synthesis_service']['candidate']['fee']+=1
            if kind=='tax':a['pet_synthesis_service']['service']['tax_ratio_raw']=99
            if kind=='profile':a['pet_synthesis_service']['candidate']['profile_id']='invented'
            if kind=='sex':a['world']['pets']['1:1']['sex']=0
            if kind=='prior':a['pet_synthesis_operation']={'status':'unconfirmed'}
            if kind=='equipment':a['world']['inventory']['equipment']={'0':{}}
            if kind=='epoch':a['epoch']+=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.expected_post(d.EXECUTE,a,668,dict(request_id=ID))
    def test_actual_raw_model_success_and_random_failure_dual_delete(self):
        for outcome,count in (('success',6),('failure',5)):
            b,a,body,e,r=fixture(outcome);result=d.operation_result(b,a,body,e,r)
            self.assertEqual(result['receipt']['outcome'],outcome);self.assertEqual(len(a['world']['pets']),count)
            self.assertEqual(a['world']['player']['gold'],2825212)
    def test_every_incomplete_result_prefix_cannot_confirm(self):
        b,a,body,e,r=fixture()
        for n in range(1,6):
            with self.subTest(n=n),self.assertRaises((AssertionError,ValueError)):d.operation_result(b,a,body,e,r[:-n])
        for opcode in ('91','67','be','a3'):
            index=next(i for i in range(len(r)-5,len(r)) if r[i]['data'].startswith(opcode))
            with self.assertRaises((AssertionError,ValueError)):d.operation_result(b,a,body,e,r[:index]+r[index+1:])
    def test_wrong_order_raw_and_sse_binding_rejected(self):
        b,a,body,e,r=fixture()
        for kind in ('order','timestamp','generation','revision','missing_sse','c2','9c_count','9c_sse','duplicate_a3','epoch'):
            aa,ee,rr=deepcopy(a),deepcopy(e),deepcopy(r);bb=deepcopy(b)
            if kind=='order':rr[-5],rr[-4]=rr[-4],rr[-5]
            if kind=='timestamp':rr[-5]['received_ms']+=1
            if kind=='generation':ee[1]['pets']['1:2']['generation']+=1
            if kind=='revision':ee[1]['revision']+=1
            if kind=='missing_sse':ee.pop(1)
            if kind=='c2':rr[-6]['data']='c20001320304'
            if kind=='9c_count':bb['packet_counts']['zone:receive:156']=0
            if kind=='9c_sse':ee.pop(0)
            if kind=='duplicate_a3':rr.append(deepcopy(rr[-1]))
            if kind=='epoch':aa['epoch']+=1
            with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):d.operation_result(bb,aa,body,ee,rr)
    def test_technique_and_receipt_independently_checked(self):
        b,a,body,e,r=fixture()
        for kind in ('a3_experience','a3_skill','world','non_target_technique','receipt','receipt_sse','projection_sse','short_reject'):
            aa,ee,rr=deepcopy(a),deepcopy(e),deepcopy(r)
            if kind=='a3_experience':rr[-1]['data']=struct.pack('<BHBBH',0xa3,269,0,1,3).hex()
            if kind=='a3_skill':rr[-1]['data']=struct.pack('<BHBBH',0xa3,269,0,2,2).hex()
            if kind=='world':aa['world']['synthesis_techniques'][0]+=1
            if kind=='non_target_technique':aa['world']['synthesis_techniques'][3]+=1
            if kind=='receipt':aa['pet_synthesis_operation']['request_id']='wrong'
            if kind=='receipt_sse':ee.pop(-2)
            if kind=='projection_sse':ee.pop(-1)
            if kind=='short_reject':rr[-1]['data']='a30000'
            with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):d.operation_result(b,aa,body,ee,rr)
    def test_all_protected_assets_not_only_pet_and_gold(self):
        b,a,body,e,r=fixture()
        for kind in ('inventory','other_pet','hp','skill_points','quests','equipment','gold','packet_count'):
            aa=deepcopy(a);w=aa['world']
            if kind=='inventory':w['inventory']['pocket']['2']['count']-=1
            if kind=='other_pet':w['pets']['1:6']['hp']-=1
            if kind=='hp':w['player']['hp']-=1
            if kind=='skill_points':w['skill_points']+=1
            if kind=='quests':w['quests']['2']=3
            if kind=='equipment':w['inventory']['equipment']['0']={}
            if kind=='gold':w['player']['gold']+=1
            if kind=='packet_count':aa['packet_counts']['zone:send:160']=2
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.operation_result(b,aa,body,e,r)
    def test_snapshot_cannot_repair_or_fill_old_result(self):
        b,a,body,e,r=fixture()
        for code in ('440a'+'0000'*10,'680000',r[0]['data']):
            rr=deepcopy(r);rr.insert(-1,dict(epoch=668,received_ms=9999,data=code))
            with self.assertRaises(AssertionError):d.operation_result(b,a,body,e,rr)
    def test_budget_one_a0_poison_no_retry_safe_resync_logout(self):
        budget=d.Budget()
        for path in (d.LOGIN,d.SELECT,d.OPEN,d.QUERY,d.EXECUTE):budget.claim(path,{},{})
        with self.assertRaises(AssertionError):budget.claim(d.EXECUTE,{},{})
        self.assertTrue(budget.poisoned);budget.claim(d.RESYNC,dict(epoch=668),dict(epoch=668));budget.claim(d.LOGOUT,{},{})
        self.assertEqual(budget.counts[d.EXECUTE],1)
        for path in (d.EXECUTE,d.QUERY,d.LOGIN,d.RESYNC):
            with self.assertRaises(AssertionError):budget.claim(path,{},{})
    def test_forbidden_paths_movement_limits_and_frozen_expected(self):
        for path in (d.prior.SCROLL,d.prior.RECALL,'/api/attack','/api/shop/buy','/api/core/pickup','/api/npc/open','/api/quests/action'):
            with self.assertRaises(AssertionError):d.Budget().claim(path,{},{})
        budget=d.Budget();budget.claim(d.LOGIN,{},{});budget.claim(d.SELECT,{},{})
        for _ in range(8):budget.claim(d.MOVE,{},{})
        with self.assertRaises(AssertionError):budget.claim(d.MOVE,{},{})
        with self.assertRaises(AssertionError):d.Budget().claim(d.LOGIN,{'a':True},{'a':1})
    def test_raw_prefix_is_read_only_exact_and_filters_non_auth(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'raw';prefix=b'{"old":true}\n';tail=json.dumps(dict(epoch=668,received_ms=1,data='440a'+'0000'*10)).encode()+b'\n'
            p.write_bytes(prefix+tail);a=argparse.Namespace(raw_capture=str(p),raw_prefix_bytes=len(prefix),raw_prefix_sha256=hashlib.sha256(prefix).hexdigest())
            self.assertEqual(len(d.current_raw(a)),1);self.assertEqual(p.read_bytes(),prefix+tail)
            p.write_bytes(prefix[:-1]+b'x'+tail)
            with self.assertRaises(AssertionError):d.current_raw(a)
            p.write_bytes(prefix+tail[:-1])
            with self.assertRaises(AssertionError):d.current_raw(a)
            p.write_bytes(prefix[:2])
            with self.assertRaises(AssertionError):d.current_raw(a)
        self.assertEqual(d.raw_rows(b'{"epoch":668,"received_ms":1,"data":"6a00"}\n'),[])
    def test_current_raw_new66_actual_cell_inventory_pet_and44(self):
        s=queried();raw=initial_raw(s);self.assertEqual(d.entry_raw(s,raw)['cell'],s['world']['player']['cell'])
        for kind in ('cell','inventory','pet','technique','duplicate66'):
            a,rr=deepcopy(s),deepcopy(raw)
            if kind=='cell':a['world']['player']['cell'][0]+=1
            if kind=='inventory':a['world']['inventory']['pocket']['2']['count']-=1
            if kind=='pet':a['world']['pets'].pop('1:1')
            if kind=='technique':a['world']['synthesis_techniques'][0]+=1
            if kind=='duplicate66':rr.append(rr[0])
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.entry_raw(a,rr)
    def test_baseline_actual_shape_full_assets_not_proof_booleans_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,r,p=baseline_files(tmp);self.assertEqual(d.baseline(a)['world']['player']['cell'],r['steps'][0]['state']['world']['player']['cell'])
            for kind in ('partial','synthetic','cancel','recovery','gold','source','slot','techniques','close','raw_hash','old_query','missing_c2_sse'):
                aa,rr,pp=deepcopy(a),deepcopy(r),deepcopy(p);s=rr['steps'][0]['state']
                if kind=='partial':rr['status']='partial'
                if kind=='synthetic':rr['synthetic_events']=True
                if kind=='cancel':rr['cancel_zero_A0']=False
                if kind=='recovery':rr['recovery']['full_assets_verified']=False
                if kind=='gold':s['world']['player']['gold']-=1
                if kind=='source':s['world']['pets']['1:1']['sex']=0
                if kind=='slot':next(x for x in rr['requests'] if x['path']==d.SELECT)['body']['slot']=0
                if kind=='techniques':s['world']['synthesis_techniques'][0]=1
                if kind=='close':rr['terminal_state']['transport']['last_close']['complete']=False
                if kind=='raw_hash':pp['raw_sha256']='0'*64
                if kind=='old_query':s['pet_synthesis_service']['result']={'request_id':'old'}
                if kind=='missing_c2_sse':rr['events'].pop()
                repin(aa,rr,pp)
                with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):d.baseline(aa)
    def test_preflight_root_lease_baseline_and_raw_prefix_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,r,p=baseline_files(tmp);a.before_epoch=670;a.exclusive_root_lease=True;a.raw_capture=str((Path(tmp)/'journal').resolve());Path(a.raw_capture).write_bytes(b'')
            a.raw_prefix_bytes=0;a.raw_prefix_sha256=hashlib.sha256(b'').hexdigest();a.source_digest=d.digest({})
            offline=deepcopy(r['terminal_state']);offline['retry']=0;offline['transport']['last_close']=None
            a.offline_state=str(Path(tmp)/'offline.json');Path(a.offline_state).write_text(json.dumps(offline));a.offline_state_sha256=d.sha(Path(a.offline_state))
            lease=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',source_commit=a.source_commit,loaded_gateway_commit=a.source_commit,source_digest=a.source_digest,gateway_pid=a.gateway_pid,before_offline_epoch=670,offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',baseline_report_sha256=a.baseline_report_sha256,baseline_proof_sha256=a.baseline_proof_sha256,raw_capture=a.raw_capture,raw_prefix_bytes=0,raw_prefix_sha256=a.raw_prefix_sha256,purpose='T668 synthetic test only',expected_end='synthetic')
            a.root_lease=str(Path(tmp)/'lease.json')
            def write(value):Path(a.root_lease).write_text(json.dumps(value));a.root_lease_sha256=d.sha(Path(a.root_lease))
            write(lease)
            with patch.object(d,'hashes',return_value={}),patch.object(d,'head',return_value=a.source_commit):
                self.assertEqual(d.preflight(a)[1]['epoch'],669)
                for key,value in (('status','released'),('slot',1),('baseline_report_sha256','0'*64),('raw_prefix_bytes',1),('raw_capture','/tmp/other'),('source_digest','0'*64)):
                    wrong=deepcopy(lease);wrong[key]=value;write(wrong)
                    with self.subTest(key=key),self.assertRaises(AssertionError):d.preflight(a)
    def test_audit_recovery_forbids_economic_replay_and_missing_entry_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=globals()['run'](tmp);s=queried();run.report['resync_started']=True
            s['packet_counts']={**{'zone:receive:'+str(x):1 for x in (0x66,0x68,0x43,0x44)},'zone:receive:103':7,'zone:send:100':1,'zone:send:105':1}
            with patch.object(d.paid,'transport',return_value=dict(zone_connections=1,handoffs=[])):
                run.audit(s)
                for code in (0xa0,0xc3,0x8c,0xc1,0x9b,0x81,0x7a):
                    wrong=deepcopy(s);wrong['packet_counts']['zone:send:'+str(code)]=1
                    with self.subTest(code=code),self.assertRaises(AssertionError):run.audit(wrong)
                wrong=deepcopy(s);wrong['packet_counts']['zone:receive:68']=0
                with self.assertRaises(AssertionError):run.audit(wrong)
    def test_entry_uses_actual_new66_cell_not_historical_guess(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=globals()['run'](tmp);s=queried();run.epoch=668;run.reference={k:deepcopy(s['world'][k]) for k in d.FIELDS}
            s['world']['player']['cell']=[131,97];s['latest'][0].update(cell=[131,97],target=[131,97],position_valid=True);s['latest'][0].pop('request_id',None)
            raw=initial_raw(s);run.sync_events=lambda x:None;run.inspect=lambda x:x;run.snapshot=lambda *x:None;run.view=lambda x:None;run.shot=lambda x:None
            run.report['events']=[dict(type='owner_pets',epoch=668,opcode=0x67,pets=s['world']['pets']) for _ in range(7)]
            with patch.object(d.q,'entry_events',return_value={}),patch.object(d.core,'technique_entry',return_value={}),patch.object(d,'current_raw',return_value=raw):run.entry(s,initial=True)
            self.assertEqual(run.reference['player']['cell'],[131,97]);self.assertEqual(run.report['entries'][0]['raw']['cell'],[131,97])
    def test_help_digest_offline_no_browser(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as exit_:d.main(['--help'])
            self.assertEqual(exit_.exception.code,0);self.assertEqual(d.main(['--print-source-digest']),0)
        with self.assertRaises(AssertionError):d.main(['--print-source-digest','--execute-synthesis-live'])
    def test_receipt_unchanged_recovery_mock_boundary(self):
        # Exercise production recovery orchestration without a browser or any HTTP.
        with tempfile.TemporaryDirectory() as tmp:
            run=globals()['run'](tmp);b,a,body,e,r=fixture('failure');run.reference={k:deepcopy(a['world'][k]) for k in d.FIELDS};run.epoch=run.attempt=668
            run.first_techniques=d.core.techniques(a);run.report['execution_verified']=True;run.report['execution']={'receipt':a['pet_synthesis_operation']}
            fresh=deepcopy(a);fresh['epoch']=669;fresh['retry']=1;fresh['pet_synthesis_operation']=dict(a['pet_synthesis_operation'],prior_session=True);fresh['pet_synthesis_operations']=[]
            fresh['pet_synthesis_service'].update(service=None,pending=None,result=None,candidate=None,uncertain=False)
            run.inspect=lambda x:x;run.state=lambda:a;run.sync_events=lambda x:None;run.snapshot=lambda *x:None;run.shot=lambda *x:None;run.panel=lambda *x:None
            run.entry=lambda x:None;run.wait_auth=lambda **kw:(fresh,{'accepted':True});run.page=Mock()
            def dispatch(*x):run.armed=None;run.report['requests'].append({'path':d.RESYNC});return dict(resyncing=True,epoch=668)
            run.page.evaluate.side_effect=dispatch
            with patch.object(d,'saved_path',return_value=[fresh['world']['player']['cell']]):run.recover()
            self.assertTrue(run.report['recovery_verified']);self.assertTrue(run.report['recovery']['old_receipt_not_upgraded'])
            fresh['pet_synthesis_operation']['status']='rejected';run.epoch=run.attempt=668;run.retry=0;run.report['requests']=[]
            with patch.object(d,'saved_path',return_value=[fresh['world']['player']['cell']]),self.assertRaises(AssertionError):run.recover()
    def test_failed_execution_remains_unconfirmed_and_cleanup_ownership_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=globals()['run'](tmp);run.budget.counts={d.LOGIN:1,d.SELECT:1,d.EXECUTE:1};self.assertTrue(run.unresolved())
            run.owned=True;s=queried();s['epoch']=999;run.state=lambda:s;run.page=Mock()
            with self.assertRaises(AssertionError):run.cleanup()
            run.page.evaluate.assert_not_called();self.assertTrue(run.owned)


if __name__=='__main__':unittest.main()
