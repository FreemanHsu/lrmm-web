"""T660 synthetic/offline boundary tests; never opens browser/network."""
import _paths
import argparse
import base64
from copy import deepcopy
import contextlib
import io
from pathlib import Path
import socket
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_synthesis_core_live as d
from pet_view import PetView
from owner_pet_session import _rows

UUID='11111111-1111-4111-8111-111111111111'
DROP=dict(id=7,kind=1,resource=21,variant=0,cell=[150,205],generation=17)


def state():
    r=d.read(d.ROOT/d.REPORT)
    s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    s['world'].update(map='023',synthesis_techniques=[0]*10,synthesis_techniques_complete=True)
    s['world']['drops']={'7':deepcopy(DROP)}
    s['world']['entities']={'4:2':dict(key='4:2',id=2,kind=4,resource=21,level=9,hp=20,max_hp=20,cell=[150,205],entry_generation=5,status=0)}
    return s


def active(s):
    p=s['world']['pets'].pop('1:'+str(d.SUMMON_SLOT));raw=bytearray.fromhex(p['record_hex']);raw[:2]=bytes((0,0))
    s['world']['pets']['0:0']=_rows({'x':dict(generation=7,projection=PetView.from_packet(b'\x67'+raw).public())})['x']
    s['world']['pet_roster_revision']=7
    return s


def acquisition(sex=0):
    before=active(state());after=deepcopy(before);body=dict(epoch=before['epoch'],request_id=UUID,expected=deepcopy(DROP))
    key='1:'+str(d.SUMMON_SLOT)
    raw=bytearray.fromhex(before['world']['pets']['1:0']['record_hex']);raw[:4]=struct.pack('<BBH',1,d.SUMMON_SLOT,21);raw[29]=sex
    pet=_rows({'x':dict(generation=8,projection=PetView.from_packet(b'\x67'+raw).public())})['x']
    after['world']['pets'][key]=pet
    op=dict(kind='pickup_core',request_id=UUID,drop=deepcopy(DROP),status='confirmed');after['world']['inventory_operation']=op
    after['packet_counts']['zone:send:129']=before['packet_counts'].get('zone:send:129',0)+1
    rows=[dict(type='owner_pets',opcode=103,pets=deepcopy(after['world']['pets'])),
        dict(type='pickup',actor='3:'+str(before['world']['player']['entity_id']),drop_id=7),dict(type='inventory_operation',operation=deepcopy(op))]
    for i,e in enumerate(rows):e.update(epoch=before['epoch'],id=before['last_event_id']+i+1)
    return before,after,body,rows


def run(out):
    a=argparse.Namespace(before_epoch=270,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
        root_lease_sha256='b'*64,offline_state_sha256='c'*64,max_kills=30,max_seconds=900)
    return d.Run(a,{},d.historical(),Path(out))


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('Offline test forbids network'));p.start();self.addCleanup(p.stop)
    def test_baseline_and_missing44_rejected(self):
        r=d.historical();self.assertEqual(r['pets']['1:0']['level'],17)
        s=state();self.assertEqual(d.techniques(s),[0]*10)
        for value in (None,[],[0]*9,[0]*9+[True],[0]*9+[65536]):
            s['world']['synthesis_techniques']=value
            with self.assertRaises(AssertionError):d.techniques(s)
    def test_actual44_count_and_current_array_without_generic_protocol(self):
        s=state();s['packet_counts']['zone:receive:68']=1
        e=dict(type='synthesis_techniques',epoch=s['epoch'],complete=True,values=[0]*10)
        self.assertEqual(d.technique_entry(s,[e])['receive_count'],1)
        for change in ('count','missing','epoch','values','incomplete'):
            a=deepcopy(s);rows=[deepcopy(e)]
            if change=='count':a['packet_counts']['zone:receive:68']=0
            if change=='missing':rows=[]
            if change=='epoch':rows[0]['epoch']-=1
            if change=='values':rows[0]['values'][0]=1
            if change=='incomplete':rows[0]['complete']=False
            with self.subTest(change=change),self.assertRaises(AssertionError):d.technique_entry(a,rows)
    def test_pointer_selection_retry_never_replays_sent_or_unknown_request(self):
        s=state();ui=dict(pending=0,liveReady=True,selected='4:2',sameContext=True)
        self.assertTrue(d.undispatched_selection(s,deepcopy(s),1,1,None,ui,[]))
        for field,value in [('epoch',s['epoch']+1),('retry',s['retry']+1),('pending',{'id':1}),('latest',[])]:
            a=deepcopy(s);a[field]=value
            self.assertFalse(d.undispatched_selection(s,a,1,1,None,ui,[]))
        self.assertFalse(d.undispatched_selection(s,s,1,2,None,ui,[]))
        self.assertFalse(d.undispatched_selection(s,s,1,1,'4:2',ui,[]))
        self.assertFalse(d.undispatched_selection(s,s,1,1,None,ui,['guard error']))
    def test_original_spawn_regions_do_not_require_collision_spawn_labels(self):
        s=d.saved_start();frozen=deepcopy(s)
        regions=d.read(d.ROOT/'tests/fixtures/023-synthesis-spawn-regions.json')
        # Unit tests must also run in a clean checkout without generated maps.
        with patch.object(d,'read',return_value={'region_metadata':regions}):goals=d.layer1_goals(s)
        self.assertTrue(goals);self.assertEqual(s,frozen)
        meta=struct.unpack('<65536H',base64.b64decode(s['world']['map_collision']['metadata_b64']))
        self.assertTrue(all(meta[x*256+y]==0 for x,y in goals))
        self.assertTrue(all((143<=x<=167 and 198<=y<=215) or (79<=x<=106 and 194<=y<=215) for x,y in goals))
    def test_saved_owner_position_with_active_pet_does_not_drop_original_state(self):
        s=d.saved_start();frozen=deepcopy(s)
        path=d.saved_owner_path(s);self.assertEqual(path,[[106,184]])
        self.assertEqual(s,frozen);self.assertEqual(len(s['latest']),2)
    def test_bend_allows_one_adjacent_detour_with_both_actual_native_paths(self):
        s=d.read(d.ROOT/d.ROUTE_REPORT)['steps'][-1]['state'];plan=d.navigation(s,[143,198])
        self.assertEqual(plan['target'],[98,176])
        self.assertEqual(plan['path'][0],[99,175]);self.assertEqual(plan['request_path_from_reported'][0],[105,172])
        self.assertEqual(len(plan['path']),2);self.assertEqual(len(plan['request_path_from_reported']),9)
        pet=d.pet_paths(s,[99,175]);self.assertEqual(pet['reported']['status'],'ok');self.assertEqual(pet['paced_reference']['status'],'ok')
    def test_core_approach_never_clicks_drop_as_intermediate_segment(self):
        s=d.read(d.ROOT/d.FIRST_BATTLE_REPORT)['steps'][-1]['state'];cell=[105,184];goal=d.adjacent_goal(s,cell);plan=d.navigation(s,goal)
        self.assertNotEqual(plan['target'],cell);self.assertNotEqual(plan['target'],s['latest'][0]['target'])
        self.assertLessEqual(d.distance(goal,cell),1)
    def test_passive_bc_requires_actual_contiguous_evidence_and_preserves_gold(self):
        r=d.read(d.ROOT/d.RESUME_REPORT);before=r['fights'][0]['after'];after=r['steps'][-1]['state']
        kwargs=dict(floor=before['last_event_id'],revision=before['world']['pet_roster_revision'])
        a=d.passive_assets(before['world'],after,r['events'],**kwargs)
        self.assertEqual(a['pets']['0:0']['hp'],130)
        with self.assertRaises(AssertionError):d.passive_assets(before['world'],after,[],**kwargs)
        wrong=deepcopy(after);wrong['world']['player']['gold']+=1
        with self.assertRaises(AssertionError):d.passive_assets(before['world'],wrong,r['events'],**kwargs)
    def test_confirmed_prior_active_pet_budget_without_summon_replay(self):
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{});b.prepared=True;b.claim(d.ATTACK,{},{})
        self.assertNotIn(d.SUMMON,b.counts)
    def test_target_wrong_epoch_generation_resource_rejected(self):
        s=active(state());binding=d.target(s,'4:2');plan=dict(enemy=binding)
        b=d.expected_post(d.ATTACK,s,s['epoch'],{},plan)
        self.assertEqual(b,dict(epoch=s['epoch'],actor=0,generation=7,target='4:2',expected_target=dict(resource=21,entry_generation=5)))
        with self.assertRaises(AssertionError):d.expected_post(d.ATTACK,s,s['epoch']+1,{},plan)
        for field,value in [('entry_generation',6),('resource',22),('id',3)]:
            wrong=deepcopy(s);wrong['world']['entities']['4:2'][field]=value
            with self.assertRaises(AssertionError):d.expected_post(d.ATTACK,wrong,s['epoch'],{},plan)
    def test_core_generation_and_exact_body(self):
        s=state();b=d.expected_post(d.CORE,s,s['epoch'],dict(request_id=UUID),dict(drop=DROP))
        self.assertEqual(b['expected'],DROP)
        s['world']['drops']['7']['generation']+=1
        with self.assertRaises(AssertionError):d.expected_post(d.CORE,s,s['epoch'],dict(request_id=UUID),dict(drop=DROP))
    def test_summon_current_full_health_slot1_and_full_source(self):
        s=state();b=d.expected_post(d.SUMMON,s,s['epoch'],dict(request_id=UUID))
        self.assertEqual(b['expected_source'],s['world']['pets']['1:1']);self.assertEqual(b['expected_source']['hp'],131)
        self.assertEqual(b['pocket_slot'],1);self.assertEqual(b['expected_source']['level'],16)
        self.assertIsNone(b['expected_target']);self.assertEqual(b['active_slot'],0)
    def test_unknown_result_cleanup_only_no_retry(self):
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{});b.claim(d.SUMMON,{},{});b.claim(d.ATTACK,{},{});b.claim(d.CORE,{},{});b.poisoned=True
        for path in (d.CORE,d.ATTACK,d.MOVE,d.RESYNC):
            with self.assertRaises(AssertionError):b.claim(path,{}, {})
        b.claim(d.LOGOUT,{},{});self.assertEqual(b.counts[d.CORE],1)
    def test_no_owned_login_cannot_close_and_no_replay_after_resync(self):
        with self.assertRaises(AssertionError):d.Budget().claim(d.LOGOUT,{}, {})
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{});b.claim(d.RESYNC,{}, {})
        with self.assertRaises(AssertionError):b.claim(d.SUMMON,{}, {})
        b.claim(d.LOGOUT,{}, {})
    def test_attack_budget_30_move_budget300(self):
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{});b.claim(d.SUMMON,{}, {})
        for _ in range(30):b.claim(d.ATTACK,{}, {})
        with self.assertRaises(AssertionError):b.claim(d.ATTACK,{}, {})
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{}, {})
        for _ in range(300):b.claim(d.MOVE,{}, {})
        with self.assertRaises(AssertionError):b.claim(d.MOVE,{}, {})
    def test_core_dual_evidence_same_sex_retained_and_partial_classification(self):
        before,after,body,rows=acquisition()
        result=d.core_receipt(before,after,body,rows);self.assertFalse(result['opposite_sex_pair'])
        self.assertEqual(d.classify(result,True),'passed');self.assertEqual(d.classify(None,True),'partial');self.assertEqual(d.classify(result,False),'partial')
        self.assertTrue(d.core_receipt(*acquisition(1))['opposite_sex_pair'])
        for i in range(3):
            with self.assertRaises(AssertionError):d.core_receipt(before,after,body,rows[:i]+rows[i+1:])
        for mutate in ('wrong_actor','old_epoch','unconfirmed'):
            a=deepcopy(after);ev=deepcopy(rows)
            if mutate=='wrong_actor':ev[1]['actor']='3:999'
            if mutate=='old_epoch':a['epoch']+=1
            if mutate=='unconfirmed':a['world']['inventory_operation']['status']='unconfirmed'
            with self.assertRaises(AssertionError):d.core_receipt(before,a,body,ev)
    def test_full_asset_protection_and_cross_entry(self):
        s=state();ref={k:deepcopy(s['world'][k]) for k in d.FIELDS};d.peaceful(ref,s,cross_entry=True)
        for key in ('gold','hp'):
            wrong=deepcopy(s);wrong['world']['player'][key]+=1
            with self.assertRaises(AssertionError):d.peaceful(ref,wrong)
        wrong=deepcopy(s);wrong['world']['pets']['1:0']['level']+=1
        with self.assertRaises(AssertionError):d.peaceful(ref,wrong,cross_entry=True)
    def test_own_death_late_damage_new_core_and_competitor_rejection(self):
        before=active(state());before['world']['drops']={};before['last_event_id']=100
        binding=d.target(before,'4:2');after=deepcopy(before)
        after.update(last_event_id=104,bridge_ms=3200)
        after['world']['entities']['4:2'].update(hp=0,status=1)
        after['world']['drops']={'7':deepcopy(DROP)}
        rows=[dict(type='attack_requested',actor=0,target='4:2',bridge_ms=1000),
            dict(type='entity_state',key='4:2',status=1,cell=DROP['cell'],bridge_ms=1100),
            dict(type='drop',drop=deepcopy(DROP),bridge_ms=1110),
            dict(type='combat',source='0:'+str(before['world']['player']['entity_id']),target='4:2',damage=20,bridge_ms=1133)]
        for i,e in enumerate(rows):e.update(id=101+i,epoch=before['epoch'])
        cores,batch=d.attributed_core(before,after,binding,rows)
        self.assertEqual(cores,[DROP]);self.assertTrue(batch['complete']);self.assertEqual(batch['finishing_hits'][0]['id'],104)
        for kind in ('competitor','old_drop','replacement','late_drop'):
            a=deepcopy(before);b=deepcopy(after);ev=deepcopy(rows)
            if kind=='competitor':ev[-1]['source']='3:999'
            if kind=='old_drop':a['world']['drops']={'7':deepcopy(DROP)}
            if kind=='replacement':b['world']['entities']['4:2']['entry_generation']+=1
            if kind=='late_drop':ev[2]['bridge_ms']=3201
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.attributed_core(a,b,binding,ev)
    def test_only_unexposed_owner_xp_may_disappear_at_new66(self):
        s=state();ref={k:deepcopy(s['world'][k]) for k in d.FIELDS};ref['player']['experience']=123
        d.peaceful(ref,s,cross_entry=True)
        with self.assertRaises(AssertionError):d.peaceful(ref,s)
        s['world']['player'].pop('gold')
        with self.assertRaises(AssertionError):d.peaceful(ref,s,cross_entry=True)
    def test_four_forward_gates_use_actual_metadata_and_no_mutation(self):
        for name,(gate,box,destination) in d.GATES.items():
            s=state();s['world']['map']=name;c=s['world']['map_collision'];c.update(map=name,epoch=s['epoch'])
            c['flags_b64']=base64.b64encode(bytes(65536)).decode();meta=bytearray(131072);x,y=box[0],box[2]
            struct.pack_into('<H',meta,2*(x*256+y),gate);c['metadata_b64']=base64.b64encode(meta).decode()
            s['latest'][0].update(cell=[x-4,y],target=[x-4,y]);s['bridge_ms']=s['latest'][0]['received_ms']
            frozen=deepcopy(s);p=d.navigation(s,[x,y],gate=gate)
            self.assertEqual(s,frozen);self.assertIn([x,y],p['path']);self.assertEqual(p['target'],[x,y])
    def test_cleanup_withholds_foreign_epoch_or_character(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=r.attempt=300;r.current_map='023';r.retry=0;r.page=Mock()
            r.budget.counts={d.LOGIN:1,d.SELECT:1};s=state();s.update(epoch=301,retry=0);r.state=Mock(return_value=s)
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()
            s['epoch']=300;s['world']['player']['name']='foreign'
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()
    def test_help_digest_do_not_construct_or_execute_browser(self):
        with patch.object(d.Run,'execute',side_effect=AssertionError('No browser')),contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as e:d.main(['--help'])
            self.assertEqual(e.exception.code,0);self.assertEqual(d.main(['--print-source-digest']),0)
            with self.assertRaises(AssertionError):d.main(['--print-source-digest','--execute-synthesis-core-live'])


if __name__=='__main__':unittest.main()
