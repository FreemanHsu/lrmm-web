"""T613 offline synthetic differential tests; no live browser/network/credentials."""
import argparse
import base64
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import Mock,patch
import uuid

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t613',ROOT/'tests/browser/test_natural_leaf_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)


def state():
    r=d.read(ROOT/'docs/evidence/t609-quest2-017-live-02/report.json')
    s=deepcopy(next(v['state'] for v in r['steps'] if v['step']=='before_normal_close'))
    s.update(epoch=501,retry=0,last_event_id=100,bridge_ms=1000)
    s['world'].update(map='023',entities={},drops={},inventory_operation=None,inventory_previous=None)
    s['world']['player']['cell']=[50,50];s['world']['combat']['target']=None
    s['world']['map_collision'].update(map='023',epoch=501,flags_b64=base64.b64encode(bytes(65536)).decode(),
        metadata_b64=base64.b64encode(bytes(131072)).decode())
    s['latest']=[dict(slot=0,generation=0,cell=[50,50],target=[50,50],position_valid=True,
        position_requires_resync=False,budget=2,deadline=0,received_ms=1000)]
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,'zone:receive:104':1,'zone:receive:67':1}
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    return s


def enemy(s):
    value=dict(key='4:8',kind=4,id=8,resource=197,entry_generation=7,level=11,hp=30,max_hp=30,
        cell=[55,50],target=[55,50],received_ms=1000,status=0)
    s['world']['entities'][value['key']]=value;return value


def leaf(s):
    value=dict(id=8,kind=0,item=357,count=1,cell=[55,50],generation=4)
    s['world']['drops']['8']=deepcopy(value);return value


def events(s):
    owner='3:'+str(s['world']['player']['entity_id'])
    return [dict(type='attack_requested',actor=3,target='4:8',id=101,epoch=501,bridge_ms=1010),
        dict(type='combat',source=owner,target='4:8',damage=30,id=102,epoch=501,bridge_ms=1020),
        dict(type='entity_state',key='4:8',status=1,cell=[55,50],id=103,epoch=501,bridge_ms=1030)]


def fight():
    before=state();value=enemy(before);after=deepcopy(before);after['last_event_id']=110
    after['world']['entities']['4:8'].update(hp=0,status=1)
    drop=leaf(after);rows=events(before)+[dict(type='drop',id=104,epoch=501,bridge_ms=1040,drop=drop)]
    return dict(before=before,after=after,target=d.target(before,value['key'],()),kill_verified=True),rows


def run(out):
    s=state();a=argparse.Namespace(before_epoch=500,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256='c'*64,
        route_report_sha256='d'*64,route_terminal_sha256='c'*64,route_proof_sha256='e'*64,
        route_source_commit='f'*40,saved_cells=[[50,50]])
    return d.Run(a,{}, {k:deepcopy(s['world'][k]) for k in d.FIELDS},Path(out))


def claim(b,path,token=None,**body):b.claim(path,body,body,token=token)


def started():
    b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT);return b


ARCHIVE='2b2b2fba646e80e5819d448bb4a4c31152a8e944'


def archive(relative):
    # Immutable root-owned actual evidence, read-only even before integration.
    return d.subprocess.check_output(['git','show',ARCHIVE+':docs/evidence/'+relative],cwd=ROOT)


LATEST_ARCHIVE='aa1be378104459f5632ec57307afc93fd628fcb4'


def archive2(relative):
    return d.subprocess.check_output(['git','show',LATEST_ARCHIVE+':docs/evidence/'+relative],cwd=ROOT)


def normal_partial_inputs(out):
    a=argparse.Namespace()
    for name,relative in zip(d.PARTIAL_INPUTS,('t613-natural-leaf-actual02/report.json',
            't613-offline-final-state-02.json','t613-root-verification-02.json')):
        path=Path(out)/(name+'.json');path.write_bytes(archive2(relative));setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
    report=json.loads(Path(a.partial_report).read_bytes());a.partial_source_commit=report['source_commit']
    a.route_source_commit=report['route_source_commit']
    for name in ('route_report','route_terminal','route_proof'):setattr(a,name+'_sha256',report['input_bindings'][name]['sha256'])
    route=json.loads(archive('t612-quest2-leaf-route-live-02/report.json'))
    current=next(x['state'] for x in route['steps'] if x['step']=='before_normal_close')
    return a,{k:deepcopy(current['world'][k]) for k in d.FIELDS}


def closed(epoch,zones):return dict(epoch=epoch,complete=True,roles=['login','manager']+['zone']*zones)


def auth_state(epoch,retry,phase,close):
    s=state();s.update(epoch=epoch,retry=retry,phase=phase,ready=phase=='online',connected=phase!='reconnecting')
    if phase!='online':s['world']=None
    s['transport'].update(last_close=deepcopy(close),zone_connections=int(phase=='online'),manager_login_result=1 if phase in ('online','selecting') else None)
    return s


def auth_events(epoch,retry):
    return [dict(type='login_status',id=10,epoch=epoch,stage='manager_auth',shape='valid',result=0),
        dict(type='phase',id=12,epoch=epoch,phase='reconnecting',retry=retry+1,reason='LoginRejected'),
        dict(type='login_status',id=18,epoch=epoch+1,stage='manager_auth',shape='valid',result=1)]


def continuation_inputs(out):
    paths=dict(continuation_report='t613-natural-leaf-actual01/report.json',
        continuation_before_close='t613-before-root-close.json',continuation_terminal='t613-offline-final-state-01.json',
        continuation_root_close='t613-root-close-01.json',continuation_proof='t613-root-verification-01.json',
        continuation_lifecycle='t613-natural-leaf-actual01/login-lifecycle.json')
    a=argparse.Namespace()
    for name,path in paths.items():
        file=Path(out)/(name+'.json');file.write_bytes(archive(path));setattr(a,name,str(file));setattr(a,name+'_sha256',d.sha(file))
    report=json.loads(Path(a.continuation_report).read_bytes())
    a.continuation_source_commit=report['source_commit'];a.route_source_commit=report['route_source_commit']
    for name,binding in report['input_bindings'].items():setattr(a,name+'_sha256',binding['sha256'])
    route=json.loads(archive('t612-quest2-leaf-route-live-02/report.json'))
    s=next(x['state'] for x in route['steps'] if x['step']=='before_normal_close')
    return a,{k:deepcopy(s['world'][k]) for k in d.FIELDS}


class NaturalLeafTests(unittest.TestCase):
    def test_current_resource197_has_no_spawn_box_filter(self):
        s=state();e=enemy(s);e['cell']=[51,51]
        with tempfile.TemporaryDirectory() as out:
            r=run(out);self.assertEqual(r.candidates(s)[0]['entity'],e)
            e['cell']=[80,80];self.assertEqual(r.candidates(s)[0]['entity'],e)
            s['world']['entities']['4:8']['resource']=201;self.assertEqual(r.candidates(s),[])

    def test_target_generation_and_full_hp_identity_required(self):
        s=state();e=enemy(s);binding=d.target(s,e['key'],())
        for key,val in [('entry_generation',8),('max_hp',31),('resource',201),('level',12)]:
            bad=deepcopy(s);bad['world']['entities'][e['key']][key]=val
            with self.assertRaises(AssertionError):d.target(bad,e['key'],(),binding)
        e['hp']=0
        with self.assertRaises(AssertionError):d.target(s,e['key'],())

    def test_one_fight_pickup_recovery_budget_and_no_consumables(self):
        b=started();claim(b,d.ATTACK,token=(501,'4:8',7));claim(b,d.STOP);claim(b,d.RESYNC)
        claim(b,d.PICKUP,token=(502,8,9),request_id=str(uuid.uuid4()))
        with self.assertRaises(AssertionError):claim(b,d.PICKUP,token=(502,9,10),request_id=str(uuid.uuid4()))
        self.assertTrue(b.poisoned);claim(b,d.LOGOUT)
        for path in (d.ATTACK,d.RESYNC):
            b=started();claim(b,path,token=(501,'4:8',7))
            with self.assertRaises(AssertionError):claim(b,path,token=(501,'4:9',8))
        for path in ('/api/inventory/use-hp','/api/player/allocate','/api/core/pickup','/api/pets/summon'):
            b=started()
            with self.assertRaises(AssertionError):claim(b,path)

    def test_forty_movement_stop_limit(self):
        b=started()
        for _ in range(39):claim(b,d.MOVE)
        claim(b,d.STOP)
        with self.assertRaises(AssertionError):claim(b,d.MOVE)

    def test_current_native_saved_path_not_historical_position(self):
        s=state();s['latest'][0]['target']=[52,50]
        self.assertEqual(d.saved_path(s),[[50,50],[51,50],[52,50]])
        s['latest'][0]['position_requires_resync']=True
        with self.assertRaises(AssertionError):d.saved_path(s)

    def test_dual_native_and_navigation_refuse_actual_gate_cells(self):
        s=state();proof=d.attack_paths(s,[55,50]);self.assertEqual(proof['goal'],[55,50])
        attrs=[0]*65536;attrs[53*256+50]=101
        s['world']['map_collision']['metadata_b64']=base64.b64encode(struct.pack('<65536H',*attrs)).decode()
        with self.assertRaises(AssertionError):d.attack_paths(s,[55,50])
        s['latest'][0]['position_requires_resync']=True
        with self.assertRaises(AssertionError):d.navigation(s,[55,50])

    def test_layer4_search_uses_real_metadata_not_spawn_or_virtual_wall(self):
        s=state();attrs=[0]*65536
        for cell in ((60,50),(60,51),(70,50),(80,50)):attrs[cell[0]*256+cell[1]]=4
        s['world']['map_collision']['metadata_b64']=base64.b64encode(struct.pack('<65536H',*attrs)).decode()
        self.assertEqual(d.layer4_goals(s),[[60,50],[70,50],[80,50]])
        self.assertEqual(d.layer4_goals(state()),[])

    def test_attribution_requires_own_damage_unique_death_new_nearby357(self):
        f,rows=fight();result=d.attributed_drops(f,rows)
        self.assertEqual(len(result),1);self.assertEqual(result[0]['drop']['item'],357)
        for mutation in ('foreign_damage','old_drop','late','far','reused','other_death','no_death'):
            a,b=deepcopy(f),deepcopy(rows)
            if mutation=='foreign_damage':b[1]['source']='3:999'
            if mutation=='old_drop':leaf(a['before'])
            if mutation=='late':b[-1]['bridge_ms']=4000
            if mutation=='far':b[-1]['drop']['cell']=[90,90]
            if mutation=='reused':b.append(dict(b[-1],id=105))
            if mutation=='other_death':b.insert(2,dict(b[2],key='4:9'))
            if mutation=='no_death':b=[e for e in b if e['type']!='entity_state']
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError):d.attributed_drops(a,b)

    def test_mixed_core_and_other_item_not_pickable_no_drop_is_partial(self):
        f,rows=fight();rows[-1]['drop']=dict(id=8,kind=1,resource=197,variant=1,cell=[55,50],generation=4)
        self.assertEqual(d.attributed_drops(f,rows),[])
        rows[-1]['drop'].update(kind=0,item=3704,count=1)
        self.assertEqual(d.attributed_drops(f,rows),[])
        self.assertEqual(d.classify([],True,None),'partial')
        self.assertEqual(d.classify([1],True,None),'passed')

    def test_only_own_attributed_drop_can_survive_recovery_reselection(self):
        f,rows=fight();s=deepcopy(f['after']);s['epoch']=502;s['world']['drops']['8']['generation']=1
        with tempfile.TemporaryDirectory() as out:
            r=run(out);self.assertEqual(r.available_drops(s),[])
            r.report['attributed_drops']=d.attributed_drops(f,rows);r.report['events']=rows+[dict(type='drop',id=105,epoch=502,drop=deepcopy(s['world']['drops']['8']))]
            self.assertEqual(len(r.available_drops(s)),1)
            s['world']['drops']['8']['cell']=[56,50];self.assertEqual(r.available_drops(s),[])
            s['world']['drops']['8']['cell']=[55,50]
            r.report['events'].append(dict(type='drop_removed',id=105,epoch=501,drop_id=8))
            with self.assertRaises(AssertionError):r.available_drops(s)

    def test_full_inventory_dual85_own87_and_current_receipt(self):
        before=state();value=leaf(before);after=deepcopy(before);after['last_event_id']=110
        row=dict(slot=13,item=357,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        after['world']['inventory']['pocket']['13']=row
        body=dict(epoch=501,request_id=str(uuid.uuid4()),expected=value)
        op=dict(kind='pickup_item',request_id=body['request_id'],drop=value,status='confirmed',slot=13,
            item_observed=row,own_pickup_observed=True,recovery_required=False,reason=None)
        after['world']['inventory_operation']=op
        for k in ('zone:send:129','zone:receive:133','zone:receive:135'):after['packet_counts'][k]=1
        rows=[dict(type='inventory_delta',id=101,epoch=501,slot=13,item=row),
            dict(type='pickup',id=102,epoch=501,actor='3:'+str(before['world']['player']['entity_id']),drop_id=8),
            dict(type='inventory_operation',id=103,epoch=501,operation=op)]
        self.assertEqual(d.receipt(before,after,body,rows),op)
        for missing in ('inventory_delta','pickup','inventory_operation'):
            with self.assertRaises(AssertionError):d.receipt(before,after,body,[e for e in rows if e['type']!=missing])
        bad=deepcopy(after);bad['world']['inventory']['pocket']['0']['count']+=1
        with self.assertRaises(AssertionError):d.receipt(before,bad,body,rows)
        bad=deepcopy(after);bad['world']['inventory_operation']['prior_session']=True
        with self.assertRaises(AssertionError):d.receipt(before,bad,body,rows)

    def test_server_growth_ledger_never_excuses_unknown_assets(self):
        s=state();reference={k:deepcopy(s['world'][k]) for k in d.FIELDS};s['last_event_id']=110
        rows=events(s)+[dict(type='player_growth',id=104,epoch=501,actor_kind=3,experience='5500'),
            dict(type='gold',id=105,epoch=501,gold=s['world']['player']['gold']+123)]
        s['world']['player'].update(experience='5500',gold=s['world']['player']['gold']+123)
        d.assets(reference,s,rows)
        for missing in ('attack_requested','combat','entity_state','player_growth','gold'):
            with self.assertRaises(AssertionError):d.assets(reference,s,[e for e in rows if e['type']!=missing])
        for key in ('free_points','level'):
            bad=deepcopy(s);bad['world']['player'][key]+=1
            with self.assertRaises(AssertionError):d.assets(reference,bad,rows)
        bad=deepcopy(s);bad['world']['inventory']['pocket']['12']['count']-=1
        with self.assertRaises(AssertionError):d.assets(reference,bad,rows)

    def test_actual_b8_growth_sp_and_hp_chain_preserves_every_other_field(self):
        r=d.read(ROOT/'docs/evidence/t587-quest-collection-live-01/report.json')
        before=next(x['state'] for x in r['steps'] if x['step'].startswith('entry_'))
        after=next(x['state'] for x in r['steps'] if x['step']=='before_resync')
        reference={k:deepcopy(before['world'][k]) for k in d.FIELDS};current=deepcopy(after)
        reference['map']=current['world']['map']='023';reference['quests']=current['world']['quests']={'1':2,'2':1}
        d.assets(reference,current,r['events'])

    def test_health_threshold_and_position_taint_block_business(self):
        s=state();s['world']['player']['hp']=22
        self.assertFalse(d.healthy(s))
        with self.assertRaises(AssertionError):d.expected_post(d.MOVE,s,501,{},dict(target=[51,50]))
        self.assertEqual(d.expected_post(d.STOP,s,501,{}),dict(epoch=501))
        self.assertEqual(d.expected_post(d.RESYNC,s,501,{}),dict(epoch=501))

    def test_new_recovery_snapshot_does_not_repair_receipt_and_keeps_full_pets(self):
        before=state();after=deepcopy(before)
        old,unexposed=d.recovered_assets(before,after,before['world']['inventory']['pocket'])
        self.assertEqual(old['pets'],after['world']['pets']);self.assertEqual(unexposed,{})
        after['world']['inventory_previous']=dict(operation={'status':'confirmed'})
        with self.assertRaises(AssertionError):d.prior_receipt(None,after)
        after['world']['pets']['1:0']['hp']-=1
        with self.assertRaises(AssertionError):d.recovered_assets(before,after,before['world']['inventory']['pocket'])

    def test_actual_route_binding_source_terminal_and_root_review(self):
        s=state();s['transport']['last_close']=dict(epoch=500,complete=True,roles=['login','manager','zone'])
        terminal=dict(mode='standalone',epoch=502,phase='offline',retry=0,ready=False,connected=False,
            world=None,pending=None,character_selection=None,transport=dict(zone_connections=0,handoffs=[],
                last_close=dict(epoch=501,complete=True,roles=['login','manager','zone'])))
        report=dict(tool='T612',status='passed',actual_game_server=True,real_browser=True,synthetic_events=False,
            source_commit='f'*40,source_sha256={},source_digest=d.digest({}),source_hashes_stable=True,
            protected_assets_verified=True,route_verified=True,recovery_verified=True,ended_offline=True,
            normal_close_verified=True,root_action_required=False,errors=[],terminal_state=terminal,
            close_identity=dict(public=501,attempt=501,zones=1,retry=0),steps=[dict(step='before_normal_close',state=s)])
        proof=dict(report_sha256='a'*64,terminal_sha256='b'*64,source_commit='f'*40,
            full_other_assets_verified=True,route_verified=True,recovery_verified=True)
        args=dict(report_sha='a'*64,terminal_sha='b'*64,source_commit='f'*40)
        reference,cells=d.route_reference(report,terminal,proof,**args)
        self.assertEqual(reference['quests'],{'1':2,'2':1});self.assertEqual(cells,[[50,50]])
        for key,val in [('status','partial'),('source_commit','0'*40),('synthetic_events',True),('recovery_verified',False)]:
            bad=deepcopy(report);bad[key]=val
            with self.assertRaises(AssertionError):d.route_reference(bad,terminal,proof,**args)
        for key in ('report_sha256','terminal_sha256','source_commit','full_other_assets_verified'):
            bad=deepcopy(proof);bad[key]=None
            with self.assertRaises(AssertionError):d.route_reference(report,terminal,bad,**args)
        bad=deepcopy(terminal);bad['epoch']+=1
        with self.assertRaises(AssertionError):d.route_reference(report,bad,proof,**args)

    def test_automatic_cleanup_unknown_pickup_can_only_logout(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.budget.poisoned=True
            with self.assertRaises(AssertionError):r.budget.claim(d.PICKUP,{}, {},token=(502,8,4))
            self.assertFalse(r.budget.counts)

    def test_unexplained_sp_change_is_not_natural_growth(self):
        s=state();reference={k:deepcopy(s['world'][k]) for k in d.FIELDS};s['last_event_id']=110
        s['world']['skill_points']+=1
        rows=events(s)+[dict(type='skills_state',id=105,epoch=501,complete=True,
            skills=s['world']['skills'],skill_points=s['world']['skill_points'])]
        with self.assertRaises(AssertionError):d.assets(reference,s,rows)

    def test_precombat_reselects_fresh_generation_but_never_after_dispatch(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();e=enemy(s);binding=d.target(s,e['key'],())
            r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s);r.walk=Mock()
            self.assertEqual(r.approach_enemy(binding),binding);r.walk.assert_not_called()
            e['entry_generation']+=1
            selected=r.approach_enemy(binding)
            self.assertEqual(selected['entry_generation'],8)
            self.assertEqual(len(r.report['precombat_search']['candidates']),2)
            self.assertTrue(r.report['precombat_search']['lost'][0]['navigation_only'])
            with self.assertRaises(AssertionError):d.target(s,e['key'],(),binding)
            d.target(s,e['key'],(),selected)
            r.budget=started();claim(r.budget,d.ATTACK,token=(501,'4:8',8))
            with self.assertRaisesRegex(AssertionError,'dispatched attack'):r.approach_enemy(selected)

    def test_precombat_total_twentyfour_segments_and_three_candidates(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();e=enemy(s);e['cell']=[200,200]
            r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s);r.walk=Mock()
            with self.assertRaisesRegex(d.Partial,'twentyfour'):r.approach_enemy()
            self.assertEqual(r.walk.call_count,24);self.assertEqual(r.report['precombat_search']['segments'],24)
            r.walk.reset_mock();r.walk.side_effect=lambda goal:e.update(entry_generation=e['entry_generation']+1)
            with self.assertRaisesRegex(d.Partial,'three_precombat_candidates'):r.approach_enemy()
            self.assertEqual(r.walk.call_count,3);self.assertEqual(len(r.report['precombat_search']['candidates']),3)

    def test_actual02_lost197_cell_is_only_a_navigation_goal(self):
        report=json.loads(archive2('t613-natural-leaf-actual02/report.json'))
        s=next(x['state'] for x in report['steps'] if x['step']=='before_resync')
        binding=report['approach_obstacles'][-1]['target']
        self.assertNotIn(binding['entity']['key'],s['world']['entities'])
        goal=binding['entity']['cell'];plan=d.navigation(s,goal)
        self.assertTrue(plan['request_path_from_reported']);self.assertEqual(goal,[205,77])
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s)
            r.walk=Mock(side_effect=d.Partial('offline_stop_before_navigation'))
            with self.assertRaisesRegex(d.Partial,'offline_stop_before_navigation'):r.approach_enemy(binding)
            r.walk.assert_called_once_with(goal)
            search=r.report['precombat_search'];self.assertEqual(search['navigation'][0]['basis'],'last_observed197_cell_navigation_only')
            self.assertNotIn('selected_current_target',search);self.assertEqual(r.report['fights'],[])

    def test_normal_partial_actual02_supplies_latest220_without_failed01_files(self):
        with tempfile.TemporaryDirectory() as out:
            args,reference=normal_partial_inputs(out)
            world,cells,terminal=d.normal_partial_reference(args,reference)
            self.assertEqual(terminal['epoch'],220);self.assertEqual(cells,[[175,84]])
            self.assertEqual(world['player']['gold'],282476);self.assertEqual(world['quests'],{'1':2,'2':1})
            self.assertEqual(set(d.input_names(args)),{'route_report','route_terminal','route_proof',*d.PARTIAL_INPUTS})
            self.assertFalse(hasattr(args,'continuation_report'))

    def test_normal_partial_preflight_uses_latest_terminal_and_one_baseline_only(self):
        with tempfile.TemporaryDirectory() as out:
            a,_=normal_partial_inputs(out)
            for name,relative in zip(('route_report','route_terminal','route_proof'),
                    ('t612-quest2-leaf-route-live-02/report.json','t612-offline-final-state-02.json','t612-root-verification.json')):
                file=Path(out)/(name+'.json');file.write_bytes(archive(relative));setattr(a,name,str(file))
            a.source_commit=a.loaded_gateway_commit='a'*40;a.source_digest=d.digest({})
            a.gateway_pid=123;a.before_epoch=220;a.exclusive_root_lease=True
            lease=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=a.source_commit,
                loaded_gateway_commit=a.source_commit,gateway_pid=123,before_offline_epoch=220,
                offline_state_sha256=a.partial_terminal_sha256,account_ref='configured test account (not emitted)',
                purpose='T613 synthetic offline preflight test only',expected_end='test only')
            file=Path(out)/'lease.json';file.write_text(json.dumps(lease));a.root_lease=str(file);a.root_lease_sha256=d.sha(file)
            with patch.object(d,'head',return_value='a'*40),patch.object(d,'hashes',return_value={}):
                _,reference=d.preflight(a)
                self.assertEqual(a.offline_state,a.partial_terminal);self.assertEqual(a.offline_state_sha256,a.partial_terminal_sha256)
                self.assertEqual(a.saved_cells,[[175,84]]);self.assertEqual(reference['player']['gold'],282476)
                a.before_epoch=212
                with self.assertRaises(AssertionError):d.preflight(a)
                a.before_epoch=220;old,_=continuation_inputs(out)
                for name in d.CONTINUATION_INPUTS:
                    setattr(a,name,getattr(old,name));setattr(a,name+'_sha256',getattr(old,name+'_sha256'))
                a.continuation_source_commit=old.continuation_source_commit
                with self.assertRaisesRegex(AssertionError,'one latest partial'):d.preflight(a)

    def test_normal_partial_rejects_economic_failed_or_unbound_baselines(self):
        for problem in ('source','route','report_sha','terminal_sha','failed','attack','pickup','poison','assets','terminal'):
            with self.subTest(problem=problem),tempfile.TemporaryDirectory() as out:
                args,reference=normal_partial_inputs(out)
                if problem=='source':args.partial_source_commit='0'*40
                elif problem=='route':args.route_source_commit='0'*40
                elif problem=='report_sha':args.partial_report_sha256='0'*64
                elif problem=='terminal_sha':args.partial_terminal_sha256='0'*64
                elif problem=='terminal':
                    file=Path(args.partial_terminal);value=json.loads(file.read_bytes());value['epoch']+=1;file.write_text(json.dumps(value))
                else:
                    file=Path(args.partial_report);value=json.loads(file.read_bytes())
                    if problem=='failed':value['status']='failed'
                    if problem=='attack':value['fights']=[dict(target='cannot_ignore')]
                    if problem=='pickup':value['pickups']=[dict(receipt='cannot_ignore')]
                    if problem=='poison':value['budget']['poisoned']=True
                    if problem=='assets':next(x['state'] for x in value['steps'] if x['step']=='before_normal_close')['world']['player']['gold']+=1
                    file.write_text(json.dumps(value))
                with self.assertRaises(AssertionError):d.normal_partial_reference(args,reference)

    def test_no_b0_b1_or_pet_economic_packets_in_session_audit(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();d.Run.audit(r,s)
            for key in ('zone:receive:176','zone:receive:177','zone:send:132','zone:send:187','zone:send:143'):
                bad=deepcopy(s);bad['packet_counts'][key]=1
                with self.assertRaises(AssertionError):d.Run.audit(r,bad)

    def test_actual01_stalled_native_approach_continues_safe_navigation(self):
        r=json.loads(archive('t613-natural-leaf-actual01/report.json'))
        s=next(x['state'] for x in r['steps'] if x['step']=='before_resync')
        binding=d.target(s,'4:175',())
        with self.assertRaises(AssertionError):d.attack_paths(s,binding['entity']['cell'])
        plan=d.navigation(s,binding['entity']['cell'])
        self.assertEqual(plan['target'],[196,66]);self.assertEqual(plan['planning_cell'],[208,66])
        with tempfile.TemporaryDirectory() as out:
            driver=run(out);driver.state=Mock(return_value=s);driver.inspect=Mock(side_effect=lambda s:s)
            driver.walk=Mock(side_effect=d.Partial('test_stop_after_next_valid_move_plan'))
            with self.assertRaisesRegex(d.Partial,'test_stop_after_next_valid_move_plan'):driver.approach_enemy(binding)
            driver.walk.assert_called_once_with([203,78]);self.assertEqual(len(driver.report['approach_obstacles']),1)

    def test_partial_reason_survives_recovery_exception(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();r.page=Mock();r.observe=Mock();r.state=Mock(return_value=s)
            r.click=Mock();r.wait_auth=Mock(return_value=(s,{}));r.wait=Mock(return_value=s);r.entry=Mock()
            r.inspect=Mock(side_effect=lambda s:s);r.candidates=Mock(return_value=[])
            r.recover=Mock(side_effect=AssertionError('synthetic recovery failure'));r.snapshot=Mock()
            with patch.object(d,'offline'),patch.object(d,'expected_post'),patch.object(d,'layer4_goals',return_value=[]):
                with self.assertRaisesRegex(AssertionError,'synthetic recovery failure'):r.normal()
            saved=json.loads((Path(out)/'report.json').read_text())
            self.assertEqual(saved['stop_reason_before_recovery'],'no_current197_in_finite_search')
            self.assertEqual(saved['stop_reason'],'no_current197_in_finite_search')

    def test_initial_authentication_single_extra_with_exact_failed_close(self):
        first=700;events=auth_events(first,0)
        s=auth_state(first,1,'reconnecting',None);s['transport']['last_close']=closed(first,0)
        closes={};self.assertFalse(d.auth_progress(s,events,closes,start_epoch=first,start_retry=0,goal='selecting')['accepted'])
        s=auth_state(first+1,1,'selecting',closed(first,0))
        result=d.auth_progress(s,events,closes,start_epoch=first,start_retry=0,goal='selecting')
        self.assertTrue(result['accepted']);self.assertTrue(result['extra_used'])
        self.assertEqual(result['actual_closes'],{str(first):closed(first,0)})

    def test_authentication_no_retry_normal_initial_and_owned_recovery(self):
        e=[dict(type='login_status',id=3,epoch=701,stage='manager_auth',shape='valid',result=1)]
        s=auth_state(701,0,'selecting',None)
        result=d.auth_progress(s,e,{},start_epoch=701,start_retry=0,goal='selecting')
        self.assertFalse(result['extra_used'])
        origin=closed(700,1);s=auth_state(701,1,'online',origin)
        result=d.auth_progress(s,e,{},start_epoch=701,start_retry=1,origin_close=origin)
        self.assertEqual(result['actual_closes'],{'700':origin})

    def test_owned_authentication_extra_requires_both_actual_closes(self):
        first=701;origin=closed(700,1);events=auth_events(first,1);closes={}
        pending=auth_state(first,1,'login',origin)
        self.assertFalse(d.auth_progress(pending,events,closes,start_epoch=first,start_retry=1,origin_close=origin)['accepted'])
        success=auth_state(first+1,2,'online',closed(first,0))
        result=d.auth_progress(success,events,closes,start_epoch=first,start_retry=1,origin_close=origin)
        self.assertEqual(result['actual_closes'],{'700':origin,'701':closed(first,0)})
        with self.assertRaisesRegex(AssertionError,'original owned connection close'):
            d.auth_progress(success,events,{},start_epoch=first,start_retry=1,origin_close=origin)

    def test_authentication_rejects_nonzero_reason_zone_business_and_second_exception(self):
        first=701;origin=closed(700,1);base=auth_events(first,1);success=auth_state(first+1,2,'online',closed(first,0))
        for problem in ('missing0','code2','bad_reason','zone','select','partial_close','third_epoch','used_extra','bad_success','bad_shape'):
            s=deepcopy(success);events=deepcopy(base);closes={'700':origin};extra=True
            if problem=='missing0':events=events[1:]
            if problem=='code2':events[0]['result']=2
            if problem=='bad_reason':events[1]['reason']='OSError'
            if problem=='zone':events.insert(1,dict(type='protocol',id=11,epoch=first,role='zone',direction='receive',opcode=101))
            if problem=='select':events.insert(1,dict(type='protocol',id=11,epoch=first,role='manager',direction='send',opcode=6))
            if problem=='partial_close':s['transport']['last_close']['complete']=False
            if problem=='third_epoch':s['epoch']+=1
            if problem=='used_extra':extra=False
            if problem=='bad_success':events[-1]['result']=2
            if problem=='bad_shape':events[0]['shape']='invalid'
            with self.subTest(problem=problem),self.assertRaises(AssertionError):
                d.auth_progress(s,events,closes,start_epoch=first,start_retry=1,origin_close=origin,extra_available=extra)

    def test_actual01_missing_original_close_cannot_pass_new_authentication_gate(self):
        before=json.loads(archive('t613-before-root-close.json'));events=json.loads(archive('t613-natural-leaf-actual01/login-lifecycle.json'))
        for e in events:
            if e['type']=='login_status':e['shape']='valid'
        with self.assertRaisesRegex(AssertionError,'original owned connection close'):
            d.auth_progress(before,events,{},start_epoch=214,start_retry=1,origin_close=closed(213,1))

    def test_root_reviewed_actual01_continuation_is_separate_from_passed_route(self):
        with tempfile.TemporaryDirectory() as out:
            args,reference=continuation_inputs(out)
            world,cells,terminal=d.continuation_reference(args,reference)
            self.assertEqual(cells,[[208,66]]);self.assertEqual(terminal['epoch'],216)
            self.assertEqual(world['quests'],{'1':2,'2':1});self.assertEqual(world['player']['gold'],282476)
            self.assertEqual(len(d.input_names(args)),9)
            original=args.continuation_report_sha256;args.continuation_report_sha256='0'*64
            with self.assertRaises(AssertionError):d.continuation_reference(args,reference)
            args.continuation_report_sha256=original
            report=json.loads(Path(args.continuation_report).read_bytes());report['status']='passed'
            Path(args.continuation_report).write_text(json.dumps(report))
            with self.assertRaisesRegex(AssertionError,'failed precombat'):d.continuation_reference(args,reference)

    def test_continuation_rejects_wrong_terminal_source_assets_or_route(self):
        for problem in ('source','route','gold','terminal'):
            with self.subTest(problem=problem),tempfile.TemporaryDirectory() as out:
                args,reference=continuation_inputs(out)
                if problem=='source':args.continuation_source_commit='0'*40
                if problem=='route':args.route_source_commit='0'*40
                if problem=='gold':
                    p=Path(args.continuation_before_close);v=json.loads(p.read_bytes());v['world']['player']['gold']+=1;p.write_text(json.dumps(v))
                if problem=='terminal':
                    p=Path(args.continuation_terminal);v=json.loads(p.read_bytes());v['epoch']+=1;p.write_text(json.dumps(v))
                with self.assertRaises(AssertionError):d.continuation_reference(args,reference)

    def test_early_observer_captures_manager_events_before_any_roster(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.page=Mock();r.observe();observer=r.page.evaluate.call_args[0][0]
            script="""const vm=require('vm'),assert=require('node:assert/strict');
const code=JSON.parse(require('fs').readFileSync(0,'utf8'));
let source;class EventSource{constructor(url){assert.equal(url,'/api/events');this.handlers={};source=this}
addEventListener(k,f){this.handlers[k]=f}}
const context={EventSource,structuredClone};context.window=context;vm.createContext(context);
vm.runInContext('('+code+')()',context);source.handlers.open();assert(context.t613ObserverOpen);
for(const event of [{id:1,epoch:700,type:'phase',phase:'login',retry:0},
{id:2,epoch:700,type:'protocol',role:'manager',direction:'send',opcode:0,bytes:42},
{id:3,epoch:700,type:'login_status',stage:'manager_auth',shape:'valid',result:0}])source.handlers.message({data:JSON.stringify(event)});
assert.equal(context.t613Events.length,3);assert.equal(context.t613Events[2].result,0);
assert.equal(context.t613LastSeen,3);assert.equal(context.t613Overflow,false);
context.t613Events.length=16384;source.handlers.message({data:JSON.stringify({id:4,type:'phase',phase:'characters'})});
assert.equal(context.t613Events.length,16384);assert.equal(context.t613Overflow,true);
"""
            d.subprocess.run(['node','-e',script],input=json.dumps(observer),text=True,check=True,cwd=ROOT)

    def test_verified_extra_authentication_allows_only_exact_owned_cleanup(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=auth_state(503,2,'online',closed(502,0))
            r.auth_cleanup_proof=dict(accepted=True,epoch=503,retry=2,predecessor_close=closed(502,0))
            self.assertEqual(r.authentication_cleanup_context(s),dict(attempt=503,public=503,retry=2,zones=1))
            bad=deepcopy(s);bad['epoch']=504;self.assertIsNone(r.authentication_cleanup_context(bad))
            bad=deepcopy(s);bad['world']['player']['name']='another_character'
            with self.assertRaises(AssertionError):r.authentication_cleanup_context(bad)



if __name__=='__main__':unittest.main()
