"""T618 synthetic offline contract tests; never opens a browser or game socket."""
import argparse
from copy import deepcopy
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

d=load('t618','tests/browser/test_pet_leaf_collection_live.py')
f=load('t613_fixture','tests/unit/test_natural_leaf_live_driver.py')
from pet_view import PetView
from owner_pet_session import _rows


def row(view,generation):return _rows({'x':dict(generation=generation,projection=view.public())})['x']


def state():
    s=f.state()
    s['world']['pets']={key:row(PetView.from_packet(b'\x67'+bytes.fromhex(v['record_hex'])),v['generation']) for key,v in s['world']['pets'].items()}
    raw=bytearray.fromhex(s['world']['pets'].pop('1:0')['record_hex'])
    raw[0:2]=bytes((0,0));raw[30]=0
    pet=PetView.from_packet(b'\x67'+raw);s['world']['pets']['0:0']=row(pet,7)
    s['world']['pet_roster_revision']=6
    s['latest'].append(dict(s['latest'][0],slot=1,active_slot=0,generation=7))
    return s


def reference(s):return {k:deepcopy(s['world'][k]) for k in d.FIELDS}


def pet_events(s,new,opcode=0xbd,identity=101):
    return [dict(type='owner_pets',id=identity,epoch=s['epoch'],revision=7,pets=deepcopy(new),opcode=opcode,sequence=identity,received_ms=1000+identity,
        actors_added=[],actors_removed=[],pending_cancelled_slots=[])]


def run(out):
    s=state();a=argparse.Namespace(before_epoch=500,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256='c'*64,
        preparation_report_sha256='d'*64,preparation_terminal_sha256='c'*64,preparation_proof_sha256='e'*64,
        preparation_source_commit='f'*40,saved_cells=[[50,50]])
    return d.Run(a,{},reference(s),Path(out))


def prepared_input():
    s=state();terminal=dict(mode='standalone',epoch=502,retry=0,phase='offline',ready=False,connected=False,
        world=None,pending=None,character_selection=None,transport=dict(zone_connections=0,handoffs=[],
        last_close=dict(epoch=501,complete=True,roles=['login','manager','zone'])))
    report=dict(tool='T616',status='passed',actual_game_server=True,real_browser=True,synthetic_events=False,
        source_commit='f'*40,source_verified_before=True,source_verified_after=True,preparation_confirmed=True,
        pet_summoned=True,ended_offline=True,normal_close_verified=True,errors=[],root_action_required=False,
        offline_state=terminal,close_identity=dict(public=501,attempt=501,retry=0,zones=1),steps=[dict(step='before_normal_close',state=s)])
    proof=dict(report_sha256='a'*64,terminal_sha256='b'*64,source_commit='f'*40,full_other_assets_verified=True,preparation_confirmed=True)
    args=dict(report_sha='a'*64,terminal_sha='b'*64,source_commit='f'*40)
    return report,terminal,proof,args


class DriverTests(unittest.TestCase):
    def test_t613_policy_isolation(self):
        s=state();f.enemy(s);self.assertEqual(f.d.expected_post(d.ATTACK,s,501,{},enemy=d.q.target(s,'4:8',()))['actor'],3)
        self.assertNotIn(d.RECALL,f.d.POSTS);self.assertIn(d.RECALL,d.q.POSTS)

    def test_preparation_uses_actual_complete_current_assets(self):
        r,t,p,a=prepared_input();ref,cells=d.preparation_reference(r,t,p,**a)
        self.assertEqual(cells,[[50,50]]);self.assertEqual(ref,reference(r['steps'][0]['state']))
        r['steps'][0]['state']['world']['inventory']['pocket']['2']['count']=8
        ref,_=d.preparation_reference(r,t,p,**a);self.assertEqual(ref['inventory']['pocket']['2']['count'],8)

    def test_preparation_rejects_failed_unfrozen_or_missing_root_binding(self):
        for key,value in [('status','partial'),('source_verified_before',False),('source_verified_after',False),
            ('pet_summoned',False),('synthetic_events',True),('preparation_confirmed',False),('source_commit','0'*40)]:
            r,t,p,a=prepared_input();r[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):d.preparation_reference(r,t,p,**a)
        for key in ('report_sha256','terminal_sha256','source_commit','full_other_assets_verified','preparation_confirmed'):
            r,t,p,a=prepared_input();p[key]=None
            with self.subTest(key=key),self.assertRaises(AssertionError):d.preparation_reference(r,t,p,**a)

    def test_preparation_rejects_duplicate_state_wrong_close_or_layout(self):
        for problem in ('duplicate','terminal','active1','leaf','unhealthy'):
            r,t,p,a=prepared_input();s=r['steps'][0]['state']
            if problem=='duplicate':r['steps']*=2
            if problem=='terminal':t=deepcopy(t);t['epoch']+=1
            if problem=='active1':s['world']['pets']['0:1']=s['world']['pets'].pop('0:0')
            if problem=='leaf':s['world']['inventory']['pocket']['13']=dict(slot=13,item=357,count=1)
            if problem=='unhealthy':s['world']['player']['hp']=1
            with self.subTest(problem=problem),self.assertRaises(AssertionError):d.preparation_reference(r,t,p,**a)

    def test_attack_only_actor0_and_current_generation(self):
        s=state();e=f.enemy(s);binding=d.q.target(s,e['key'],())
        body=d.expected_post(d.ATTACK,s,501,{},enemy=binding)
        self.assertEqual(body,dict(epoch=501,target='4:8',actor=0))
        e['entry_generation']+=1
        with self.assertRaises(AssertionError):d.expected_post(d.ATTACK,s,501,{},enemy=binding)

    def test_one_attack_one_recall_one_recovery_and_no_replay(self):
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{})
        body=dict(epoch=501,target='4:8',actor=0);b.claim(d.ATTACK,body,body,token=(501,'4:8',7))
        recall=dict(request_id='t618-offline-test');b.claim(d.RECALL,recall,recall);b.claim(d.RESYNC,{}, {})
        with self.assertRaises(AssertionError):b.claim(d.RECALL,recall,recall)
        self.assertTrue(b.poisoned)
        with self.assertRaises(AssertionError):b.claim(d.PICKUP,{}, {},token=(502,8,4))
        b.claim(d.LOGOUT,{},{});self.assertEqual(b.counts[d.RECALL],1)

    def test_second_attack_and_owner_body_rejected(self):
        for body in (dict(epoch=501,target='4:8',actor=3),dict(epoch=501,target='4:8',actor=0)):
            b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{})
            expected=dict(epoch=501,target='4:8',actor=0)
            if body['actor']==0:b.claim(d.ATTACK,body,expected,token=(501,'4:8',7))
            with self.assertRaises(AssertionError):b.claim(d.ATTACK,body,expected,token=(501,'4:8',7))

    def test_actual_bd_requires_exact_full_pet_projection(self):
        s=state();ref=reference(s);old=s['world']['pets']['0:0'];view=PetView.from_packet(b'\x67'+bytes.fromhex(old['record_hex']))
        updated=row(view.updated_stat(10,old['hp']-1),7);s['world']['pets']['0:0']=updated;s['last_event_id']=102;s['world']['pet_roster_revision']=7
        events=pet_events(s,s['world']['pets']);events.append(dict(type='vitals',id=102,epoch=501,actor_kind=0,index=10,value=updated['hp']))
        d.assets(ref,s,events)
        for key,value in [('generation',8),('resource',341),('budget',99),('equipment_items',[1,0,0]),('experience','999')]:
            bad=deepcopy(s);bad['world']['pets']['0:0'][key]=value;ev=pet_events(bad,bad['world']['pets'])
            with self.subTest(key=key),self.assertRaises(AssertionError):d.assets(ref,bad,ev)
        with self.assertRaises(AssertionError):d.assets(ref,s,[])

    def test_unrelated_pocket_or_inventory_change_rejected(self):
        s=state();ref=reference(s);s['world']['pets']['1:1']['level']+=1
        with self.assertRaises(AssertionError):d.assets(ref,s)
        s=state();ref=reference(s);s['world']['inventory']['pocket']['2']['count']-=1
        with self.assertRaises(AssertionError):d.assets(ref,s)

    def test_pet_growth_needs_death_and_preserves_origin_and_equipment(self):
        s=state();ref=reference(s);p=s['world']['pets']['0:0']
        # Synthetic explicit future T619 schema, not a real packet claim.
        for r in (p,ref['pets']['0:0']):r.update(experience='0',base_experience='0',next_experience='100')
        p.update(experience='20',provenance='experience',projection_revision=1);s['last_event_id']=105;s['world']['pet_roster_revision']=7
        rows=f.events(s)
        for e in rows:
            if e['type']=='attack_requested':e['actor']=0
            if e['type']=='combat':e['source']='0:'+str(s['world']['player']['entity_id'])
        rows+=pet_events(s,s['world']['pets'],opcode=0xb6,identity=104)
        d.assets(ref,s,rows)
        with self.assertRaises(AssertionError):d.assets(ref,s,rows[-1:])
        bad=deepcopy(s);bad['world']['pets']['0:0']['origin']['raw_hash']='0'*64
        with self.assertRaises(AssertionError):d.assets(ref,bad,rows[:-1]+pet_events(s,bad['world']['pets'],opcode=0xb6,identity=104))

    def test_owner_bd_still_requires_authoritative_evidence(self):
        s=state();ref=reference(s);s['world']['player']['hp']-=3;s['world']['player']['stats'][10]-=3;s['last_event_id']=101
        e=dict(type='vitals',id=101,epoch=501,actor_kind=3,index=10,value=s['world']['player']['hp'])
        d.assets(ref,s,[e])
        with self.assertRaises(AssertionError):d.assets(ref,s,[])

    def test_cross_entry_only_known_raw_time_exception(self):
        s=state();before=s['world']['pets'];after=deepcopy(before)
        for key,pet in after.items():
            raw=bytearray.fromhex(pet['record_hex']);raw[96:100]=b'\x11\x22\x33\x44';after[key]=row(PetView.from_packet(b'\x67'+raw),pet['generation']+10)
        d.cross_pets(before,after)
        raw=bytearray.fromhex(after['0:0']['record_hex']);raw[92]^=1;after['0:0']=row(PetView.from_packet(b'\x67'+raw),17)
        with self.assertRaises(AssertionError):d.cross_pets(before,after)

    def test_recall_requires_complete53_conversion67_chain(self):
        s=state();pets=s['world']['pets'];old=pets['0:0'];retired={}
        removed=deepcopy(pets);removed.pop('0:0')
        actual=d.apply_pet_event(pets,retired,dict(pets=removed,opcode=0x53,sequence=101,received_ms=1101),None)
        view=PetView.from_packet(b'\x67'+bytes.fromhex(old['record_hex'])).converted(1,0,[0,0,0])
        converted=deepcopy(removed);converted['1:0']=row(view,8)
        actual=d.apply_pet_event(actual,retired,dict(pets=converted,opcode=0x8e,sequence=102,received_ms=1102),None)
        raw=bytearray.fromhex(old['record_hex']);raw[0]=1
        final=deepcopy(removed);final['1:0']=row(PetView.from_packet(b'\x67'+raw),9)
        self.assertEqual(d.apply_pet_event(actual,retired,dict(pets=final,opcode=0x67,sequence=103,received_ms=1103),None),final)
        self.assertEqual(set(final),{'1:'+str(i) for i in range(6)})
        wrong=deepcopy(final);wrong['1:0']['equipment_items'][0]=7
        with self.assertRaises(AssertionError):d.apply_pet_event(actual,{},dict(pets=wrong,opcode=0x67,sequence=103,received_ms=1103),None)
        with self.assertRaises(AssertionError):d.apply_pet_event(pets,{},dict(pets=final,opcode=0x67,sequence=103,received_ms=1103),None)

    def test_attribution_only_pet_positive_death_and_new357(self):
        fight,rows=f.fight();owner='3:'+str(fight['before']['world']['player']['entity_id']);pet='0:'+str(fight['before']['world']['player']['entity_id'])
        for e in rows:
            if e.get('type')=='combat':e['source']=pet
            if e.get('type')=='attack_requested':e['actor']=0
        saved=deepcopy(rows);values=d.attributed_drops(fight,rows)
        self.assertEqual(values[0]['own_hits'][0]['source'],pet);self.assertEqual(rows,saved)
        for problem in ('owner','other','death','distance','old'):
            r=deepcopy(rows);b=deepcopy(fight)
            if problem=='owner':r[1]['source']=owner
            if problem=='other':r[1]['source']='0:999'
            if problem=='death':r.insert(3,dict(type='entity_state',id=103,epoch=501,status=1,key='4:999'))
            if problem=='distance':r[-1]['drop']['cell']=[1,1]
            if problem=='old':b['before']['world']['drops']['8']=r[-1]['drop']
            with self.subTest(problem=problem),self.assertRaises(AssertionError):d.attributed_drops(b,r)
        self.assertEqual(d.attributed_drops(fight,rows[:-1]),[])

    def test_audit_allows_only_actual_recall_packet(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();r.audit(s);s['packet_counts']['zone:send:140']=1
            with self.assertRaises(AssertionError):r.audit(s)
            r.report['requests'].append(dict(path=d.RECALL,attempt=501));r.audit(s)
            s['packet_counts']['zone:send:141']=1
            with self.assertRaises(AssertionError):r.audit(s)

    def test_fight_checks_normal_pet_only_ui_and_stops_on_time_limit(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();f.enemy(s);r.page=Mock();r.inspect=Mock(side_effect=lambda s:s);r.state=Mock(return_value=s)
            r.panel=Mock();r.snapshot=Mock();r.shot=Mock();r.stop=Mock()
            r.page.locator.side_effect=lambda name:Mock(is_checked=Mock(return_value=name=='#pets-attack'))
            r.click=Mock(side_effect=lambda *args:setattr(r,'attack_deadline',0))
            with self.assertRaisesRegex(d.q.Partial,'no_bounded_kill'):r.fight(d.q.target(s,'4:8',()))
            r.click.assert_called_once_with('#battle-attack',d.ATTACK,s);r.stop.assert_called_once()
            selectors=[x.args[0] for x in r.page.locator.call_args_list]
            self.assertIn('#owner-attack',selectors);self.assertIn('#pets-attack',selectors)
            self.assertLessEqual(r.report['fights'][0]['deadline_monotonic']-r.report['fights'][0]['started_monotonic'],20)

    def test_three_candidates_twentyfour_segments_remain_bounded(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();e=f.enemy(s);e['cell']=[200,200]
            r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s);r.walk=Mock()
            with self.assertRaisesRegex(d.q.Partial,'twentyfour'):r.approach_enemy()
            self.assertEqual(r.walk.call_count,24)
            r.walk.reset_mock();r.walk.side_effect=lambda goal:e.update(entry_generation=e['entry_generation']+1)
            with self.assertRaisesRegex(d.q.Partial,'three_precombat_candidates'):r.approach_enemy()
            self.assertEqual(r.walk.call_count,3)


if __name__=='__main__':unittest.main()
