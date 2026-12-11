"""T699 finite stage boundaries, using historical evidence and local fakes only."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/browser'))
spec = importlib.util.spec_from_file_location('self_effect_live_driver', ROOT / 'tests/browser/test_self_effect_family_live.py')
driver = importlib.util.module_from_spec(spec); spec.loader.exec_module(driver)
from live_owned_session import OwnedSession, source_hashes


class StageTests(unittest.TestCase):
    def setUp(self): self.reference = driver.baseline()

    def test_fresh_source_and_complete_non_target_assets_are_required(self):
        driver.assert_assets(self.reference, deepcopy(self.reference))
        for mutate in (
            lambda s: s['world']['inventory']['pocket']['12'].update(count=2),
            lambda s: s['world']['pets']['1:0']['stats'].__setitem__(11, 4),
            lambda s: s['world']['player'].update(gold=2815211),
            lambda s: s['world']['initial_sections']['0x44'].update(payload_hex=''),
            lambda s: s['world'].update(skills_snapshot_complete=False),
        ):
            state = deepcopy(self.reference); mutate(state)
            with self.assertRaises(AssertionError): driver.assert_assets(self.reference, state)

    def test_only_reviewed_sp_upgrade_and_optional_source_delete_are_allowed(self):
        state = deepcopy(self.reference)
        state['world'].update(skills=[dict(skill=1, level=2, allocated_sp=8)], skill_points=6)
        state['world']['player']['stats'][11] = 3
        driver.assert_assets(self.reference, state, upgraded=True)
        with self.assertRaises(AssertionError): driver.assert_assets(self.reference, state)
        del state['world']['inventory']['pocket']['12']
        driver.assert_assets(self.reference, state, upgraded=True, consumed=True)
        state['world']['skill_points'] = 5
        with self.assertRaises(AssertionError): driver.assert_assets(self.reference, state, upgraded=True, consumed=True)

    def test_unexpected_epoch_stops_even_with_complete_recovered_assets(self):
        state = deepcopy(self.reference); driver.current(state, state['epoch'])
        with self.assertRaises(AssertionError): driver.current(state, state['epoch']-1)
        state['ready'] = False
        with self.assertRaises(AssertionError): driver.current(state, state['epoch'])

    def test_exact_stage_counts_and_new_epoch_zero_business_budget(self):
        before = self.reference['packet_counts']; state = deepcopy(self.reference)
        for opcode in (72,152,132): state['packet_counts']['zone:send:'+str(opcode)] = 1
        driver.send_budget(before, state, allocated=1, cast=1, used=1)
        with self.assertRaises(AssertionError): driver.send_budget(before, state, allocated=1, cast=1)
        with self.assertRaises(AssertionError): driver.send_budget(before, state, recovered=True)
        driver.send_budget(before, self.reference, recovered=True)
        state = deepcopy(self.reference); state['packet_counts']['zone:send:117'] = 1
        with self.assertRaises(AssertionError): driver.send_budget(before, state)

    def test_empty_heartbeat_can_advance_without_allowing_business_writes(self):
        before = deepcopy(self.reference['packet_counts'])
        before['zone:send:None'] = 2
        state = deepcopy(self.reference); state['packet_counts']['zone:send:None'] = 3
        driver.send_budget(before, state)
        state['packet_counts']['zone:send:117'] = 1
        with self.assertRaises(AssertionError): driver.send_budget(before, state)
        del state['packet_counts']['zone:send:117']
        state['packet_counts']['zone:send:None'] = 1
        with self.assertRaises(AssertionError): driver.send_budget(before, state)
        driver.send_budget(before, state, recovered=True)

    def test_only_current_epoch_owner_real45_ends_effect(self):
        end = struct.pack('<BBHBBBB',0x45,3,22,1,1,1,1)
        start = struct.pack('<BBHBBBB',0x45,3,22,0,1,1,1)
        self.assertTrue(driver.effect_packet([end],22,1))
        self.assertFalse(driver.effect_packet([start],22,1))
        self.assertFalse(driver.effect_packet([end],23,1))
        with TemporaryDirectory() as directory:
            raw = Path(directory)/'packets.ndjson'
            raw.write_text('{"epoch":8,"data":"'+end.hex()+'"}\n')
            self.assertFalse(driver.effect_packet(driver.packets(raw,0,9),22,1))

    def test_extra_source_changes_block_dispatch_but_keep_owned_logout(self):
        class Page:
            def route(self,*_): pass
            def on(self,*_): pass
        class Request:
            method='POST'; url='http://127.0.0.1:18800/api/skill/self-effect'
            post_data_json={'epoch':1,'expected':{'skill':1,'level':2,'mp':15}}
        class Route:
            request=Request(); sent=False; aborted=False
            def continue_(self): self.sent=True
            def abort(self): self.aborted=True
        with TemporaryDirectory() as directory:
            x=OwnedSession(Page(),Path(directory),{},extra_sources=driver.EXTRA_SOURCES)
            self.assertIn('tests/browser/test_self_effect_family_live.py',x.source)
            self.assertIn('tests/unit/test_self_effect_family_live_driver.py',x.source)
            x.armed=('/api/skill/self-effect',deepcopy(Request.post_data_json),False)
            changed=dict(x.source);changed['tests/browser/test_self_effect_family_live.py']='drift'
            with patch('live_owned_session.source_hashes',return_value=changed) as hashes:
                route=Route();x.guard(route);self.assertTrue(route.aborted);self.assertFalse(route.sent)
                hashes.assert_called_once_with(x.extra_sources)
                x.armed=('/api/logout',{},False);route=Route();route.request=Request()
                route.request.url='http://127.0.0.1:18800/api/logout';route.request.post_data_json={}
                x.guard(route);self.assertTrue(route.sent)
            self.assertEqual(source_hashes(driver.EXTRA_SOURCES),x.source)


class ExistingFamilyTests(unittest.TestCase):
    def setUp(self):
        # Synthetic current asset fixture; never an execution preimage.
        self.s = deepcopy(driver.baseline()); s = self.s; w = s['world']; p = w['player']
        p.update(name='arlen1707', type=0, cell=[224,59]); p['stats'][11] = p['stats'][13] = 200
        w['map'] = '113'; s['connected'] = True
        w['skills'] = [dict(skill=i, level=5, allocated_sp=i*10) for i in range(1,19)]
        w['inventory'] = {group: {str(i): dict(slot=i, item=201, count=1, option=0,
            option_level=0, duration=0, synergy=0, synergy_level=0) for i in range(n)}
            for group,n in (('pocket',19), ('equipment',11))}
        w['inventory']['pocket']['0'].update(item=940, duration=10000)
        w['inventory']['equipment']['1'].update(item=9315, duration=10000)
        seed = deepcopy(next(iter(w['pets'].values())))
        w['pets'] = {}
        for i in range(8):
            pet = deepcopy(seed); storage, slot = (0,i) if i<3 else (1,i-3)
            pet.update(storage=storage, slot=slot, stats_current=True)
            pet['stats'][10:14] = [50,20,100,100]; pet.update(hp=50,max_hp=100)
            w['pets'][f'{storage}:{slot}'] = pet
        w['synthesis_techniques_complete'] = True; w['synthesis_techniques'] = [0]*10
        w['skill_effects'] = dict(epoch=s['epoch'], kind=3, entity=p['entity_id'], complete=True, effects=[], known_absent=[])
        p['effects'] = []
        s['self_effect_capabilities'] = dict(profiles=deepcopy(driver.EXISTING_PROFILES))
        s['latest'] = [dict(slot=i,cell=[224,59],target=[224,59],position_valid=True) for i in range(4)]

    def check(self, state, previous=None, **kwargs):
        return driver.existing_assets(self.s, state, previous or self.s, **kwargs)

    def test_fresh_capability_full_assets_and_no_history_mp(self):
        self.check(deepcopy(self.s))
        for mutate in (
            lambda s: s['self_effect_capabilities']['profiles'][1].update(mp_cost=49),
            lambda s: s['world']['skills'][2].update(level=4),
            lambda s: s['world'].update(pets_snapshot_complete=False),
            lambda s: s['world']['player'].update(gold=0),
            lambda s: s['world']['player']['stats'].__setitem__(4,500),
            lambda s: s['world']['pets']['1:0']['stats'].__setitem__(11,21),
            lambda s: s['latest'][1].update(target=[223,59]),
        ):
            state=deepcopy(self.s);mutate(state)
            with self.assertRaises(AssertionError):self.check(state)

    def test_bounded_known_timers_not_blanket_duration_ignore(self):
        state=deepcopy(self.s);state['world']['inventory']['pocket']['0']['duration']-=8
        self.check(state,elapsed=10)
        with self.assertRaises(AssertionError):self.check(state,elapsed=0)
        for group,slot,value in (('pocket','1',1),('pocket','0',10001),('equipment','1',0)):
            state=deepcopy(self.s);state['world']['inventory'][group][slot]['duration']=value
            with self.assertRaises(AssertionError):self.check(state,elapsed=20)

    def test_same_epoch_vitals_cannot_lose_gains_and_cross_epoch_is_explicit(self):
        gained=deepcopy(self.s);gained['world']['pets']['0:0']['stats'][11]+=10
        self.check(gained)
        with self.assertRaises(AssertionError):self.check(deepcopy(self.s),gained)
        restored=deepcopy(self.s);restored['epoch']+=1;restored['world']['skill_effects']['epoch']+=1
        result=self.check(restored,gained)
        self.assertTrue(result['crossed_epoch']);self.assertIn(dict(actor='0:0',index=11,before=30,after=20),result['vitals'])
        restored['world']['pets']['0:0']['stats'][11]-=1
        with self.assertRaises(AssertionError):self.check(restored,gained)

    def test_owner_only_one_reviewed_mp_cost_and_no_other_stats_exception(self):
        state=deepcopy(self.s);state['world']['player']['stats'][11]-=50
        self.check(state,casts=1,spent_since=1)
        with self.assertRaises(AssertionError):self.check(state)
        state['world']['player']['stats'][11]-=1
        with self.assertRaises(AssertionError):self.check(state,casts=1,spent_since=1)

    def test_party_compares_each_fresh_cell_without_new_formation_rule(self):
        self.s['latest'][1].update(cell=[223,59],target=[223,59])
        self.check(deepcopy(self.s))
        state=deepcopy(self.s);state['latest'][1].update(cell=[224,59],target=[224,59])
        with self.assertRaises(AssertionError):self.check(state)

    def test_full66_recovery_requires_current_owner_and_empty_effects(self):
        record=bytearray(106);record[:10]=b'arlen1707\0';record[14:16]=(113).to_bytes(2,'little')
        owner=self.s['world']['player']['entity_id']
        prefix=struct.pack('<BIH',0x66,123,owner)+record+struct.pack('<HHBB',17,0,0,0)
        raw=prefix+b'\0'
        driver.existing_entry_proof([raw],self.s)
        for rows in ([],[raw,raw],[prefix+b'\x01\x07\x05']):
            with self.assertRaises(AssertionError):driver.existing_entry_proof(rows,self.s)
        state=deepcopy(self.s);state['world']['player']['entity_id']+=1
        with self.assertRaises(AssertionError):driver.existing_entry_proof([raw],state)

    def test_actual_proofs_bind_owner_skill_and_adjacent_bd_cost(self):
        for profile in driver.EXISTING_PROFILES:
            owner=22;skill=profile['skill'];effect=profile['effect']
            bd=lambda value:struct.pack('<BBBH',0xbd,3,11,value)
            alarm=struct.pack('<BHBHH',0x99,(3<<13)|(3<<10)|owner,1,skill,0)
            start=struct.pack('<BBHBBBB',0x45,3,owner,0,1,skill,effect)
            end=struct.pack('<BBHBBBB',0x45,3,owner,1,1,skill,effect)
            rows=[bd(205),bd(155),alarm,start,bd(160),end]
            proof=driver.existing_proofs(rows,owner,profile,200)
            self.assertEqual(len(proof['consumed_bd']),1)
            self.assertTrue(driver.existing_effect(rows,owner,profile,1))
            for bad in (rows[2:], [bd(151),alarm,start],rows+[bd(110)]):
                with self.assertRaises(AssertionError):driver.existing_proofs(bad,owner,profile,200)
            for bad_owner,bad_profile in ((23,profile),(owner,driver.EXISTING_PROFILES[1 if skill==3 else 0])):
                with self.assertRaises(AssertionError):driver.existing_proofs(rows,bad_owner,bad_profile,200)
            self.assertFalse(driver.existing_effect([start],owner,profile,1))

    def test_http_budget_exact_nine_and_no_replay_or_unrelated_action(self):
        requests=[dict(path=p) for p in driver.EXISTING_POSTS]
        for n in range(10):driver.existing_http_budget(requests[:n])
        driver.existing_http_budget(requests,final=True)
        for bad in (requests[:-1],requests+[dict(path='/api/logout')],requests[:2]+[dict(path='/api/move')]):
            with self.assertRaises(AssertionError):driver.existing_http_budget(bad,final=True)

    def test_argument_boundary_is_offline_or_explicit_fresh_root_scenario(self):
        self.assertTrue(driver.existing_arguments(['--self-check']).self_check)
        base=['--existing-self-family','--execute','--output','var/t841-self-effect-actual01','--gateway-pid','123']
        self.assertEqual(driver.existing_arguments(base).gateway_pid,123)
        for bad in (['--self-check','--execute'],base[1:],base[:-2],base[:-1]+['0'],
                    base[:3]+['var/other']+base[4:],['--existing-self-family']):
            with self.assertRaises(AssertionError):driver.existing_arguments(bad)

    def test_original_functions_ast_preserved(self):
        import ast
        import subprocess
        old=ast.parse(subprocess.check_output(['git','show','73e87ed33962b86ad859ced6a8bd992182de8db2:tests/browser/test_self_effect_family_live.py'],cwd=ROOT,text=True))
        new=ast.parse((ROOT/'tests/browser/test_self_effect_family_live.py').read_text())
        functions={n.name:ast.dump(n,include_attributes=False) for n in new.body if isinstance(n,ast.FunctionDef)}
        for node in old.body:
            if isinstance(node,ast.FunctionDef):self.assertEqual(ast.dump(node,include_attributes=False),functions[node.name],node.name)


if __name__ == '__main__': unittest.main()
