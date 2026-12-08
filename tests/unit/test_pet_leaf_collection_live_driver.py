"""T618 synthetic offline contract tests; never opens a browser or game socket."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import struct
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
    s['latest'].append(dict(s['latest'][0],slot=1,active_slot=0,generation=7,motion_revision=0,position_source='owner_stationary_report'))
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



def preflight_inputs(out):
    report,terminal,proof,_=prepared_input()
    # T616 used an owned recovery: historical closed process retained retry1.
    terminal['retry']=1;report['close_identity']['retry']=1;report['steps'][0]['state']['retry']=1
    fresh=deepcopy(terminal);fresh['retry']=0;fresh['transport']['last_close']=None
    a=argparse.Namespace(before_epoch=terminal['epoch'],gateway_pid=123,exclusive_root_lease=True,
        source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest=d.digest({}),preparation_source_commit='f'*40)
    def save(name,value):
        path=Path(out)/(name+'.json');path.write_text(json.dumps(value))
        setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
    save('preparation_terminal',terminal);save('preparation_report',report)
    proof.update(report_sha256=a.preparation_report_sha256,terminal_sha256=a.preparation_terminal_sha256)
    save('preparation_proof',proof);save('offline_state',fresh)
    lease=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=a.source_commit,
        loaded_gateway_commit=a.source_commit,gateway_pid=123,before_offline_epoch=a.before_epoch,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
        purpose='T618 synthetic offline unit only',expected_end='test only')
    save('root_lease',lease)
    return a,fresh,terminal


class DriverTests(unittest.TestCase):
    def test_preflight_separates_historical_retry_close_from_fresh_gateway(self):
        with tempfile.TemporaryDirectory() as out:
            a,fresh,terminal=preflight_inputs(out)
            with patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value=a.source_commit):
                source,ref=d.preflight(a)
            self.assertEqual(source,{})
            self.assertEqual(terminal['retry'],1);self.assertIsNotNone(terminal['transport']['last_close'])
            self.assertEqual(fresh['retry'],0);self.assertIsNone(fresh['transport']['last_close'])
            self.assertNotEqual(a.offline_state,a.preparation_terminal)
            self.assertNotEqual(a.offline_state_sha256,a.preparation_terminal_sha256)
            self.assertEqual(ref['pets']['0:0']['resource'],208)
            r=d.Run(a,source,ref,Path(out));r.fresh_gateway(fresh)
            self.assertIn('offline_state',r.report['input_bindings'])
            with self.assertRaises(AssertionError):r.fresh_gateway(terminal)

    def test_preflight_rejects_historical_state_as_fresh_and_wrong_epoch_or_sha(self):
        for problem in ('history','retry','close','epoch','lease_history_sha','fresh_sha'):
            with self.subTest(problem=problem),tempfile.TemporaryDirectory() as out:
                a,fresh,terminal=preflight_inputs(out)
                if problem=='history':fresh=terminal
                if problem=='retry':fresh['retry']=1
                if problem=='close':fresh['transport']['last_close']=terminal['transport']['last_close']
                if problem=='epoch':fresh['epoch']+=1
                path=Path(a.offline_state);path.write_text(json.dumps(fresh));a.offline_state_sha256=d.sha(path)
                lease=d.read(Path(a.root_lease));lease['offline_state_sha256']=a.preparation_terminal_sha256 if problem=='lease_history_sha' else a.offline_state_sha256
                Path(a.root_lease).write_text(json.dumps(lease));a.root_lease_sha256=d.sha(Path(a.root_lease))
                if problem=='fresh_sha':a.offline_state_sha256='0'*64
                with patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value=a.source_commit),self.assertRaises(AssertionError):d.preflight(a)

    def test_normal_real_login_guard_accepts_only_attested_fresh_state(self):
        class StopAfterLogin(Exception):pass
        with tempfile.TemporaryDirectory() as out:
            a,fresh,_=preflight_inputs(out)
            with patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value=a.source_commit):source,ref=d.preflight(a)
            r=d.Run(a,source,ref,Path(out));r.page=Mock();r.state=Mock(return_value=fresh);r.observe=Mock()
            r.wait_auth=Mock(side_effect=StopAfterLogin)
            route=Mock();route.request.url=d.q.ORIGIN+d.LOGIN;route.request.method='POST';route.request.post_data_json=dict(select_character=True)
            r.page.locator.return_value.click.side_effect=lambda:r.guard(route)
            response=Mock();response.value.status=200
            r.page.expect_response.return_value.__enter__=Mock(return_value=response)
            r.page.expect_response.return_value.__exit__=Mock(return_value=False)
            with patch.object(d.q,'hashes',return_value={}),patch.object(d.q,'head',return_value=a.source_commit),self.assertRaises(StopAfterLogin):r.normal()
            route.continue_.assert_called_once();route.abort.assert_not_called()
            self.assertEqual(r.budget.counts,{d.LOGIN:1});self.assertTrue(r.owned)
            self.assertEqual(next(v['state'] for v in r.report['steps'] if v['step']=='fresh_gateway'),fresh)

    def test_normal_and_guard_reject_stale_terminal_without_network(self):
        for stage in ('normal','guard'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as out:
                a,fresh,terminal=preflight_inputs(out)
                with patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value=a.source_commit):source,ref=d.preflight(a)
                r=d.Run(a,source,ref,Path(out));r.page=Mock();r.state=Mock(return_value=terminal);r.observe=Mock()
                if stage=='normal':
                    with self.assertRaises(AssertionError):r.normal()
                    r.observe.assert_not_called();r.page.locator.assert_not_called()
                else:
                    route=Mock();route.request.url=d.q.ORIGIN+d.LOGIN;route.request.method='POST';route.request.post_data_json=dict(select_character=True)
                    r.armed=d.LOGIN;r.before=fresh;r.guard(route)
                    route.abort.assert_called_once();route.continue_.assert_not_called();self.assertTrue(r.budget.poisoned)
                self.assertFalse(r.budget.counts);self.assertFalse(r.owned)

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
        self.assertEqual(body,dict(epoch=501,target='4:8',actor=0,generation=7))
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

    def test_production_lifecycle_growth_and_recall_replays_full_projection(self):
        from pet_lifecycle import PetLifecycle
        s=state();life=PetLifecycle(501);sequence=0
        for value in s['world']['pets'].values():
            sequence+=1;life.apply(b'\x67'+bytes.fromhex(value['record_hex']),501,sequence)
        s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
        ref=reference(s);old=deepcopy(s['world']['pets']['0:0']);events=f.events(s)
        for e in events:
            if e['type']=='attack_requested':e['actor']=0
            if e['type']=='combat':e['source']='0:'+str(s['world']['player']['entity_id'])
        stats=old['stats'];updated=[v+1 for v in stats]
        xp=2**53+17;base=2**53+10;next_xp=2**53+100
        body67=bytearray.fromhex(old['origin']['record_hex']);body67[0:2]=bytes((1,0))
        struct.pack_into('<H',body67,35,17);struct.pack_into('<3Q',body67,37,xp,base,next_xp)
        struct.pack_into('<14H',body67,62,*updated)
        bodies=(struct.pack('<BBQ',0xb6,0,xp),struct.pack('<BBHHQQ14H',0xb8,0,17,0xbeef,base,next_xp,*updated),
            b'\x53\0',b'\x8e\0\0'+bytes(12),b'\x67'+body67)
        for body in bodies:
            sequence+=1;life.apply(body,501,sequence)
            event=dict(type='owner_pets',id=104+len(events)-3,epoch=501,opcode=body[0],sequence=sequence,received_ms=1000+sequence,
                revision=life.snapshot()['revision'],pets=_rows(life.snapshot()['records']))
            events.append(event)
        s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision'];s['last_event_id']=events[-1]['id']
        d.assets(ref,s,events)
        self.assertEqual(s['world']['pets']['1:0']['experience'],str(xp));self.assertEqual(s['world']['pets']['1:0']['level'],17)
        bad=deepcopy(events);bad[3]['opcode']=0xbd
        with self.assertRaises(AssertionError):d.assets(ref,s,bad)
        bad=deepcopy(events);bad[4]['sequence']=bad[3]['sequence']
        with self.assertRaises(AssertionError):d.assets(ref,s,bad)
        bad=deepcopy(events);bad[4]['revision']+=1
        with self.assertRaises(AssertionError):d.assets(ref,s,bad)

    def test_pet_actual76_does_not_require_owner_position_flags(self):
        s=state();m=s['latest'][1];m.update(motion_revision=1)
        m.pop('position_valid');m.pop('position_requires_resync');m.pop('position_source')
        self.assertEqual(d.pet_navigation(s,[55,50])['planning_cell'],[50,50])
        d.pet_paths(s,[55,50]);self.assertNotIn('position_valid',m)
        m['generation']+=1
        with self.assertRaises(AssertionError):d.pet_navigation(s,[55,50])

    def test_joint_move_intent_binds_both_actual_generations(self):
        s=state();target=[55,50];plan=dict(target=target,actors=[dict(slot=m['slot'],generation=m['generation'],target=target) for m in s['latest']])
        body=d.expected_post(d.MOVE,s,501,{},plan=plan)
        self.assertEqual(body['actors'],plan['actors']);self.assertEqual([a['slot'] for a in body['actors']],[0,1])
        plan['actors'][1]['generation']+=1
        with self.assertRaises(AssertionError):d.expected_post(d.MOVE,s,501,{},plan=plan)

    def test_one_finite_joint_walk_requires_real75_and76(self):
        for missing_pet in (False,True):
            with self.subTest(missing_pet=missing_pet),tempfile.TemporaryDirectory() as out:
                r=run(out);before=state();after=deepcopy(before);target=[55,50];result=dict(request_id=900,epoch=501)
                after['last_event_id']=110;after['packet_counts'].update({'zone:receive:117':1,'zone:receive:118':0 if missing_pet else 1})
                rows=[]
                for m in after['latest']:
                    m.update(target=target,received_ms=1100,motion_revision=1,request_id=900)
                    if m['slot']==1:m.pop('position_valid');m.pop('position_requires_resync');m.pop('position_source')
                    rows.append(dict(m,type='wire_update',epoch=501,id=105+m['slot']))
                r.page=Mock();r.state=Mock(return_value=before);r.inspect=Mock(side_effect=lambda s:s)
                r.pace=Mock(return_value=before);r.wait=Mock(return_value=after);r.collect=Mock();r.report['events']=rows
                def evaluate(*args):r.armed=None;return result
                r.page.evaluate.side_effect=evaluate
                with patch.object(d.q,'navigation',return_value=dict(target=target)),patch.object(d,'pet_paths',return_value={}):
                    if missing_pet:
                        with self.assertRaisesRegex(AssertionError,'unique76'):r.walk(target)
                    else:
                        r.walk(target);self.assertEqual(len(r.report['walks'][0]['actual_wire_updates']),2)
                        self.assertEqual(r.page.evaluate.call_args.args[1],[target,target])

    def test_partial_no_target_recall_then_recovery_and_normal_close(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();r.page=Mock();r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s)
            r.observe=Mock();r.snapshot=Mock();r.click=Mock();r.wait_auth=Mock(return_value=(s,{}));r.wait=Mock(return_value=s);r.entry=Mock()
            r.approach_enemy=Mock(side_effect=d.q.Partial('no_current197_in_finite_search'));r.recall=Mock();r.recover=Mock()
            r.available_drops=Mock(return_value=[]);r.close_normal=Mock();r.pickup=Mock()
            with patch.object(r,'fresh_gateway'),patch.object(d,'expected_post'):r.normal()
            r.recall.assert_called_once();r.recover.assert_called_once_with(via_drop=None);r.close_normal.assert_called_once();r.pickup.assert_not_called()
            self.assertEqual(r.report['status'],'partial');self.assertFalse(r.report['collection_confirmed'])
            self.assertEqual(r.report['stop_reason'],'no_current197_in_finite_search')

    def test_unknown_recall_retains_full_partial_and_never_recovers_or_picks(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();r.page=Mock();r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s)
            r.observe=Mock();r.click=Mock();r.wait_auth=Mock(return_value=(s,{}));r.wait=Mock(return_value=s);r.entry=Mock()
            r.approach_enemy=Mock(side_effect=d.q.Partial('bounded_no_target'));r.recall=Mock(side_effect=AssertionError('Unknown receipt'))
            r.cleanup=Mock();r.recover=Mock();r.pickup=Mock();r.close_normal=Mock()
            with patch.object(r,'fresh_gateway'),patch.object(d,'expected_post'):r.normal()
            r.recall.assert_called_once();r.cleanup.assert_called_once();r.recover.assert_not_called();r.pickup.assert_not_called();r.close_normal.assert_not_called()
            self.assertEqual(r.report['status'],'partial');self.assertEqual(r.report['stop_reason'],'recall_not_confirmed')
            self.assertEqual(next(v['state'] for v in r.report['steps'] if v['step']=='partial_before_owned_close'),s)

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
