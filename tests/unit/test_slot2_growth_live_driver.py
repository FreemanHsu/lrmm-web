"""T1019 offline only: real archived origins + explicitly synthetic transitions."""
import argparse
import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import Mock,patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t1019_fixture',ROOT/'tests/unit/test_pet_leaf_collection_live_driver.py')
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
d=f.d
from entry import map_entry
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from pet_view import PetView


def fixture():
    source=json.loads((ROOT/'var/t1019/original664.json').read_text())
    s=f.f.state();s['epoch']=501;s['world']['player']=map_entry(bytes.fromhex(source['original66']['data']),1000)['player']
    s['world']['player'].update(cell=[50,50],hp=59,max_hp=59)
    s['world'].update(synthesis_techniques=[0,2,0,0,0,0,0,0,0,0],synthesis_techniques_complete=True,
        skills=[dict(skill=1,level=2,allocated_sp=8)],skill_points=3,quests={'1':2,'2':2})
    life=PetLifecycle(501);events=[];wire=[]
    wire.append(dict(epoch=501,received_ms=1000,data=source['original66']['data']))
    for i,r in enumerate(source['original67'],1):
        life.apply(bytes.fromhex(r['data']),501,i)
        wire.append(dict(epoch=501,received_ms=1000+i,data=r['data']))
        events.append(dict(type='owner_pets',id=i,epoch=501,bridge_ms=1000+i,received_ms=1000+i,
            sequence=i,revision=i,opcode=0x67,pets=_rows(life.snapshot()['records'])))
    # Explicit synthetic46 because664 normal capture did not include this opcode.
    wire.append(dict(epoch=501,received_ms=1007,data='460300'))
    events.append(dict(type='skills_state',id=7,epoch=501,bridge_ms=1007,complete=True,
        skills=deepcopy(s['world']['skills']),skill_points=3))
    s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=6
    s.update(last_event_id=7,bridge_ms=1010)
    return s,life,events,wire


def apply(s,life,events,wire,body):
    seq=len(events)+1;t=1010+seq
    life.apply(body,s['epoch'],seq)
    s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
    e=dict(type='owner_pets',id=seq,epoch=s['epoch'],bridge_ms=t,received_ms=t,sequence=seq,
        revision=life.snapshot()['revision'],opcode=body[0],pets=deepcopy(s['world']['pets']))
    events.append(e);wire.append(dict(epoch=s['epoch'],received_ms=t,data=body.hex()))
    s.update(last_event_id=seq,bridge_ms=t+1);return e


def summoned():
    s,life,events,wire=fixture();before=deepcopy(s)
    apply(s,life,events,wire,b'\x8f\x01\x00')
    stats=s['world']['pets']['0:0']['stats']
    apply(s,life,events,wire,b'\xbc\x00'+struct.pack('<14H',*stats)+b'\x00')
    s['latest'].append(dict(s['latest'][0],slot=1,active_slot=0,generation=s['world']['pets']['0:0']['generation'],
        motion_revision=0,position_source='owner_stationary_report'))
    return before,s,life,events,wire


def budget(max_kills=1):
    b=d.GrowthBudget(max_kills)
    for path in (d.LOGIN,d.SELECT):b.claim(path,{}, {})
    body=dict(request_id='summon1');b.claim(d.SUMMON,body,body)
    return b


class GrowthTests(unittest.TestCase):
    def test_default_original_ast_is_unchanged(self):
        old=subprocess.check_output(['git','show','a19f02cc:tests/browser/test_pet_leaf_collection_live.py'],cwd=ROOT,text=True)
        now=(ROOT/'tests/browser/test_pet_leaf_collection_live.py').read_text()
        original=[n for n in ast.parse(old).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
        current={n.name:n for n in ast.parse(now).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        for node in original:self.assertEqual(ast.dump(node),ast.dump(current[node.name]),node.name)
        self.assertEqual(now[:now.index('# T1019 is an opt-in policy')],old[:old.index("if __name__=='__main__'")])

    def test_fresh_full_scope_and_exact_root_proof(self):
        s,_,_,_=fixture();d.growth_scope(s,pocket=True)
        r=dict(source_commit='a'*40,steps=[dict(step='final_assets',state=s)],actual_game_server=True,
            synthetic_events=False,ended_offline=True,normal_close_verified=True,errors=[])
        a=argparse.Namespace(growth_baseline_source_commit='a'*40,growth_baseline_step='final_assets',growth_baseline_report_sha256='b'*64)
        proof=dict(status='verified_slot2_growth_baseline',report_sha256='b'*64,source_commit='a'*40,
            baseline_step='final_assets',baseline_state_sha256=d.digest(s),full_other_assets_verified=True)
        self.assertEqual(d.growth_baseline(r,proof,a)['quests'],{'1':2,'2':2})
        for key,value in [('status','accepted_fresh_slot2_prerequisite_preimage'),('baseline_state_sha256','0'*64),
            ('report_sha256','c'*64),('source_commit','a'*7),('full_other_assets_verified',False)]:
            bad=dict(proof,**{key:value})
            with self.assertRaises(AssertionError):d.growth_baseline(r,bad,a)
        r['steps'].append(r['steps'][0])
        with self.assertRaises(AssertionError):d.growth_baseline(r,proof,a)

    def test_next_batch_grown_helper_needs_new_complete_baseline(self):
        s,_,_,_=fixture();grown=deepcopy(s)
        raw=bytearray.fromhex(grown['world']['pets']['1:1']['record_hex'])
        struct.pack_into('<HQQQ',raw,35,17,32000,30753,39848)
        grown['world']['pets']['1:1']=f.row(PetView.from_packet(b'\x67'+raw),19)
        d.growth_scope(grown,pocket=True)
        with self.assertRaises(AssertionError):d.original_cross(s['world']['pets'],grown['world']['pets'])
        a=argparse.Namespace(growth_baseline_source_commit='a'*40,growth_baseline_step='final_assets',growth_baseline_report_sha256='b'*64)
        report=dict(source_commit='a'*40,steps=[dict(step='final_assets',state=grown)],actual_game_server=True,
            synthetic_events=False,ended_offline=True,normal_close_verified=True,errors=[])
        proof=dict(status='verified_slot2_growth_baseline',report_sha256='b'*64,source_commit='a'*40,
            baseline_step='final_assets',baseline_state_sha256=d.digest(grown),full_other_assets_verified=True)
        self.assertEqual(d.growth_baseline(report,proof,a)['pets']['1:1']['level'],17)
        proof['baseline_state_sha256']=d.digest(s)
        with self.assertRaises(AssertionError):d.growth_baseline(report,proof,a)
        for level in (15,26):
            raw2=bytearray(raw);struct.pack_into('<H',raw2,35,level)
            grown['world']['pets']['1:1']=f.row(PetView.from_packet(b'\x67'+raw2),19)
            with self.assertRaises(AssertionError):d.growth_scope(grown,pocket=True)

    def test_fresh_rejects_wrong_pocket_dead_helper_and_incomplete_growth(self):
        s,_,_,_=fixture()
        for mutate in (lambda x:x['world']['pets']['1:1'].update(variant=1),
                       lambda x:x['world']['pets']['1:1'].update(hp=1),
                       lambda x:x['world']['player'].pop('experience'),
                       lambda x:x['world'].update(synthesis_techniques_complete=False)):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):d.growth_scope(bad,pocket=True)

    def test_summon_and_recall_use_first_empty1_with_full_ledger(self):
        before,s,life,events,wire=summoned();reference=d.growth_reference(before)
        self.assertEqual(d.growth_assets(reference,s,events)['pets'],s['world']['pets'])
        self.assertNotIn('1:1',s['world']['pets']);self.assertIn('1:0',s['world']['pets'])
        apply(s,life,events,wire,b'\x53\x00')
        apply(s,life,events,wire,b'\x8e\x00\x01'+bytes(12))
        raw=bytes.fromhex(before['world']['pets']['1:1']['record_hex'])
        apply(s,life,events,wire,b'\x67'+raw)
        s['latest']=s['latest'][:1]
        d.growth_assets(reference,s,events);proof=d.growth_raw_proof(s,events,wire)
        self.assertEqual([e['opcode'] for e in proof['ledger']][-3:],[0x53,0x8e,0x67])

    def test_full_asset_negative_changes(self):
        before,s,_,events,_=summoned();ref=d.growth_reference(before)
        mutations=(lambda x:x['world']['inventory']['pocket']['1'].update(count=12345),
            lambda x:x['world']['skills'][0].update(allocated_sp=99),lambda x:x['world']['quests'].update({'2':1}),
            lambda x:x['world']['synthesis_techniques'].__setitem__(0,3),
            lambda x:x['world']['initial_sections']['0x44'].update(payload_hex='00'),
            lambda x:x['world']['pets']['1:5'].update(variant=0),lambda x:x['world']['player'].update(appearance=5))
        for mutate in mutations:
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):d.growth_assets(ref,bad,events)

    def test_raw_full_lifecycle_reserved_B8_preserved_and_no_free_points(self):
        _,s,life,events,wire=summoned();pet=s['world']['pets']['0:0']
        stats=pet['stats'];stats[10]=stats[12]=140
        body=b'\xb8\x00'+struct.pack('<H',17)+b'\xab\xcd'+struct.pack('<QQ14H',30753,39848,*stats)
        apply(s,life,events,wire,body)
        proof=d.growth_raw_proof(s,events,wire)
        self.assertEqual(proof['ledger'][-1]['reserved_hex'],'abcd')
        self.assertNotIn('free_points',s['world']['pets']['0:0'])
        self.assertEqual(s['world']['pets']['0:0']['origin']['record_hex'],fixture()[0]['world']['pets']['1:1']['record_hex'])
        bad=deepcopy(events);bad[-1]['pets']['0:0']['budget']+=1
        with self.assertRaises(AssertionError):d.growth_raw_proof(s,bad,wire)

    def test_raw_owner_B8_B6_SP_and_BD_are_folded_from_original66(self):
        from player_growth import player_growth_notice
        _,state,_,events,wire=summoned();stats=deepcopy(state['world']['player']['stats'])
        stats[10]=stats[12]=62
        b8=b'\xb8\x03'+struct.pack('<HHQQ14H',16,54,23569,30753,*stats)
        b6=b'\xb6\x03'+struct.pack('<Q',28300)
        for body in (b8,b6):
            value=player_growth_notice(body);state['world']['player'].update(deepcopy(value))
            seq=len(events)+1;t=1010+seq
            events.append(dict(type='player_growth',id=seq,epoch=501,bridge_ms=t,received_ms=t,actor_kind=3,**value))
            wire.append(dict(epoch=501,received_ms=t,data=body.hex()))
        seq=len(events)+1;t=1010+seq
        state['world']['skill_points']=4
        events.append(dict(type='skills_state',id=seq,epoch=501,bridge_ms=t,complete=True,skills=state['world']['skills'],skill_points=4))
        wire.append(dict(epoch=501,received_ms=t,data='460400'))
        seq+=1;t+=1;state['world']['player']['stats'][10]=61;state['world']['player']['hp']=61
        events.append(dict(type='vitals',id=seq,epoch=501,bridge_ms=t,actor_kind=3,index=10,value=61))
        wire.append(dict(epoch=501,received_ms=t,data='bd030a3d00'))
        state.update(last_event_id=seq,bridge_ms=t+1)
        proof=d.growth_raw_proof(state,events,wire)
        self.assertEqual(proof['original46_values'],[3,4])
        wrong=deepcopy(wire);wrong[-1]['data']='bd030a3c00'
        with self.assertRaises(AssertionError):d.growth_raw_proof(state,events,wrong)

    def test_raw_missing_or_changed_SP_and_raw_growth_rejected(self):
        _,s,_,events,wire=summoned();d.growth_raw_proof(s,events,wire)
        with self.assertRaises(AssertionError):d.growth_raw_proof(s,events,[r for r in wire if r['data']!='460300'])
        bad=deepcopy(wire);next(r for r in bad if r['data']=='460300')['data']='460400'
        with self.assertRaises(AssertionError):d.growth_raw_proof(s,events,bad)
        bad=deepcopy(wire);bad[-1]['data']=bad[-1]['data'][:-2]+'01'
        with self.assertRaises(AssertionError):d.growth_raw_proof(s,events,bad)

    def test_B8_before_hit_existing_actual_settlement(self):
        report,state,ref,fight,_=f.actual_kill_inputs()
        # Existing original actual226 death->B8/B6->hit ordering stays accepted.
        batch=d.settlement_batch(state,report['events'],binding=fight['target'],floor=fight['before']['last_event_id'],
            initial_gold=fight['before']['world']['player']['gold'],initial_sp=fight['before']['world']['skill_points'])
        self.assertTrue(batch['complete'])
        self.assertLess(min(batch['reward_event_ids']),min(e['id'] for e in batch['finishing_hits']))

    def test_budget_never_retries_unresolved_attack_and_never_pickup(self):
        b=budget(3);b.claim(d.ATTACK,{}, {},token=(501,'4:8',1))
        with self.assertRaises(AssertionError):b.claim(d.ATTACK,{}, {},token=(501,'4:9',2))
        b.claim(d.LOGOUT,{}, {})
        for path in (d.PICKUP,'/api/inventory/use-hp','/api/pets/revive-scroll'):
            b=budget()
            with self.assertRaises(AssertionError):b.claim(path,{}, {})

    def test_budget_three_settled_targets_and_twentyfour_total_moves(self):
        b=budget(3)
        for n in range(3):
            b.claim(d.ATTACK,{}, {},token=(501,'4:'+str(n),n+1));b.settled+=1
        with self.assertRaises(AssertionError):b.claim(d.ATTACK,{}, {},token=(501,'4:9',9))
        b=budget(3)
        for _ in range(24):b.claim(d.MOVE,{}, {})
        with self.assertRaises(AssertionError):b.claim(d.MOVE,{}, {})
        b=budget();b.claim(d.RECALL,dict(request_id='recall1'),dict(request_id='recall1'));b.claim(d.RESYNC,{}, {})
        with self.assertRaises(AssertionError):b.claim(d.RESYNC,{}, {})

    def test_health_stop_not_hidden_by_later_level_heal(self):
        _,s,_,_,_=summoned();ref=d.growth_reference(s)
        events=[dict(type='vitals',id=30,epoch=s['epoch'],actor_kind=3,index=10,value=58),
            dict(type='player_growth',id=31,epoch=s['epoch'],actor_kind=3,hp=70)]
        s['last_event_id']=31;s['world']['player'].update(hp=70,max_hp=70)
        self.assertEqual(d.growth_health(ref,s,events),'owner_first_damage_stop')
        low=deepcopy(s['world']['pets']);low['0:0']['hp']=1
        events=[dict(type='owner_pets',id=30,epoch=s['epoch'],pets=low),dict(type='owner_pets',id=31,epoch=s['epoch'],pets=s['world']['pets'])]
        self.assertEqual(d.growth_health(ref,s,events),'pet_half_health_or_death_stop')

    def test_target_current_and_moving_target_both_have_native_paths(self):
        _,s,_,_,_=summoned();s['bridge_ms']=1100
        enemy=f.f.enemy(s);enemy['target']=[56,50];binding=d.q.target(s,enemy['key'],())
        proof=d.growth_combat_paths(s,enemy['cell'],binding)
        self.assertEqual(proof['cell']['owner']['goal'],[55,50]);self.assertEqual(proof['target']['pet']['goal'],[56,50])
        enemy['target']=[200,200]
        with self.assertRaises(AssertionError):d.growth_combat_paths(s,enemy['cell'],binding)

    def test_saved_HP_or_MP_difference_not_ignored_or_repaired(self):
        before,_,_,_=fixture();after=deepcopy(before)
        raw=bytearray.fromhex(after['world']['pets']['1:1']['record_hex']);struct.pack_into('<H',raw,84,25)
        row=f.row(PetView.from_packet(b'\x67'+raw),17);after['world']['pets']['1:1']=row
        with self.assertRaises(AssertionError):d.original_cross(before['world']['pets'],after['world']['pets'])
        differences=d.growth_differences(d.growth_reference(before),d.growth_reference(after))
        self.assertTrue(any(x['path'].endswith('/stats') for x in differences))
        self.assertEqual(before['world']['pets']['1:1']['stats'][11],50)

    def test_timeout_dispatches_one_attack_then_one_stop(self):
        _,s,_,_,_=summoned();enemy=f.f.enemy(s);binding=d.q.target(s,enemy['key'],())
        with tempfile.TemporaryDirectory() as out:
            raw=Path(out)/'capture';raw.touch()
            args=argparse.Namespace(before_epoch=500,source_commit='a'*40,loaded_gateway_commit='a'*40,
                gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256='c'*64,max_kills=1,
                growth_baseline_report_sha256='d'*64,growth_baseline_proof_sha256='e'*64,
                growth_baseline_source_commit='f'*40,growth_baseline_step='final_assets',growth_raw_capture=str(raw))
            with patch.object(d.q,'input_names',return_value=d.GROWTH_INPUTS):
                run=d.GrowthRun(args,{},d.growth_reference(s),Path(out))
            run.end=1000;run.page=Mock();run.page.evaluate.return_value=dict(mode='single',epoch=501,
                actors=[dict(slot=1,generation=s['world']['pets']['0:0']['generation'])])
            run.state=lambda:s;run.inspect=lambda value:value;run.panel=Mock();run.snapshot=Mock()
            run.click=Mock();run.stop=Mock()
            with patch.object(d,'growth_combat_paths',return_value={}),patch.object(d.time,'monotonic',side_effect=[100,121]):
                with self.assertRaisesRegex(d.q.Partial,'no_bounded_kill'):run.fight(binding)
            self.assertEqual(run.click.call_args.args[1],d.ATTACK);self.assertEqual(run.click.call_count,1)
            self.assertEqual(run.stop.call_count,1);self.assertEqual(run.budget.settled,0)
            run.page.keyboard.press.assert_called_once_with('2')

    def test_preflight_binds_current_fresh_offline_separately(self):
        s,_,_,_=fixture()
        with tempfile.TemporaryDirectory() as out:
            a=argparse.Namespace(source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest=d.digest({}),
                growth_baseline_source_commit='b'*40,growth_baseline_step='final_assets',before_epoch=900,
                gateway_pid=123,exclusive_root_lease=True)
            def save(name,value):
                path=Path(out)/(name+'.json');path.write_text(json.dumps(value));setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
            report=dict(source_commit='b'*40,steps=[dict(step='final_assets',state=s)],actual_game_server=True,
                synthetic_events=False,ended_offline=True,normal_close_verified=True,errors=[])
            save('growth_baseline_report',report)
            save('growth_baseline_proof',dict(status='verified_slot2_growth_baseline',report_sha256=a.growth_baseline_report_sha256,
                source_commit='b'*40,baseline_step='final_assets',baseline_state_sha256=d.digest(s),full_other_assets_verified=True))
            fresh=dict(mode='standalone',epoch=900,retry=0,phase='offline',ready=False,connected=False,world=None,
                pending=None,character_selection=None,transport=dict(zone_connections=0,handoffs=[],last_close=None))
            save('offline_state',fresh)
            save('root_lease',dict(owner='root',status='active',character='1707120702',slot=2,source_commit='a'*40,
                loaded_gateway_commit='a'*40,gateway_pid=123,before_offline_epoch=900,offline_state_sha256=a.offline_state_sha256,
                account_ref='configured test account (not emitted)',purpose='T1019 offline unit',expected_end='test'))
            raw=Path(out)/'capture';raw.touch();a.growth_raw_capture=str(raw)
            with patch.object(d,'growth_hashes',return_value={}),patch.object(d.q,'head',return_value='a'*40):
                self.assertEqual(d.growth_preflight(a)[1]['player']['level'],15)
                fresh['retry']=1;save('offline_state',fresh)
                with self.assertRaises(AssertionError):d.growth_preflight(a)

    def test_default_and_growth_help_are_offline(self):
        p=ROOT/'tests/browser/test_pet_leaf_collection_live.py'
        for flags in (['--help'],['--growth-only','--help']):
            result=subprocess.run(['python3','-B',str(p),*flags],capture_output=True,text=True,check=True)
            self.assertIn('--execute-pet-leaf-live',result.stdout)
        with self.assertRaises(AssertionError):d.growth_main(['--growth-only','--max-kills','1'])


if __name__=='__main__':unittest.main()
