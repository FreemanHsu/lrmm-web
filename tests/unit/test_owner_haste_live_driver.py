"""T981 synthetic offline guards; archived fixtures never authorize execution."""
import _paths
import ast
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(_paths.ROOT / 'tests/browser'))
import test_self_effect_family_live as d
from test_owner_speed_live_driver import fixture as speed_fixture


def fixture():
    s = speed_fixture()
    s['self_effect_capabilities']['profiles'] = [deepcopy(d.HASTE_PROFILE)]
    return s


def bc(s, budget):
    p = s['world']['player']
    return struct.pack('<BB14HHB', 0xbc, 3, *p['stats'], p['free_points'], budget)


def cast(s, budget=9):
    # Deliberately not the documented B5->7 example: raw BC is the only budget.
    after = deepcopy(s); after['bridge_ms'] += 1000
    p = after['world']['player']; mp = p['stats'][11]; p['stats'][11] -= 70
    p['budget'] = budget; next(m for m in after['latest'] if m['slot'] == 0)['budget'] = budget
    p['effects'] = [dict(kind=29,slot=14)]
    after['world']['skill_effects']['effects'] = [dict(skill=29,effect=14)]
    after['world']['skill_operation'] = dict(status='confirmed',epoch=s['epoch'],request_id='haste-test',
        kind='self_effect',target='self',skill=29,level=2,expected=dict(mp=mp,cost=70,effect=14),
        raw_result=1,mp_observed=True,success_observed=True,effect_observed=True)
    rows = [struct.pack('<BBBH',0xbd,3,11,mp-70),
            struct.pack('<BHBHH',0x99,(3<<13)|(3<<10)|p['entity_id'],1,29,0),
            struct.pack('<BBHBBBB',0x45,3,p['entity_id'],0,1,29,14), bc(after,budget)]
    return after, rows


class OwnerHasteLiveTests(unittest.TestCase):
    def setUp(self): self.s = fixture()

    def receipt(self, state, rows):
        return d.speed_receipt(state,'haste-test',self.s['world']['player']['stats'][11],rows,self.s['epoch'],haste=True)

    def assets(self, state, rows, *, previous=None, spent=True):
        return d.speed_assets(self.s, previous or self.s, state, proof=self.receipt(state,rows),
                              spent=spent, rows=rows, haste=True)

    def test_exact_prepared_candidate_and_complete_preimage(self):
        d.speed_scope(self.s,vacant=True,haste=True)
        self.assertTrue(d.speed_assets(self.s,self.s,self.s,haste=True)['safe'])
        for edit in (
            lambda s: next(r for r in s['world']['skills'] if r['skill']==29).update(level=1),
            lambda s: next(r for r in s['world']['skills'] if r['skill']==29).update(allocated_sp=64),
            lambda s: s['world']['skills'].append(dict(skill=29,level=2,allocated_sp=65)),
            lambda s: s['world'].update(skills_snapshot_complete=False),
            lambda s: s['world'].update(pets_snapshot_complete=False),
            lambda s: s['world']['skill_effects'].update(epoch=s['epoch']-1),
            lambda s: s['world']['skill_effects'].update(complete=False),
            lambda s: s['self_effect_capabilities']['profiles'][0].update(mp_cost=69),
            lambda s: s['world']['player']['stats'].__setitem__(11,69),
        ):
            bad=deepcopy(self.s);edit(bad)
            with self.assertRaises(AssertionError): d.speed_scope(bad,vacant=True,haste=True)
        for bad in (1,28,29,None):
            with self.assertRaises(AssertionError): d.prepared_profile(bad)

    def test_all_skills_in11_or14_block_but12_13_do_not(self):
        for skill in range(256):
            for effect in (11,14):
                bad=deepcopy(self.s);bad['world']['skill_effects']['effects']=[dict(skill=skill,effect=effect)]
                bad['world']['player']['effects']=[dict(kind=skill,slot=effect)]
                with self.assertRaises(AssertionError):d.speed_scope(bad,vacant=True,haste=True)
        for effect in (12,13):
            s=deepcopy(self.s);s['world']['skill_effects']['effects']=[dict(skill=28,effect=effect)]
            s['world']['player']['effects']=[dict(kind=28,slot=effect)]
            d.speed_scope(s,vacant=True,haste=True)
        for effects in ([dict(skill=29.0,effect=14)], [dict(skill=29,effect=14)]*2):
            bad,_=cast(self.s);bad['world']['skill_effects']['effects']=effects
            with self.assertRaises(AssertionError):d.speed_scope(bad,haste=True)

    def test_raw_bc_is_authority_for_every_legal_budget(self):
        for budget in range(1,32):
            state,rows=cast(self.s,budget)
            result=self.assets(state,rows)
            self.assertTrue(result['safe']);self.assertEqual(result['owner_budget']['after'],budget)
            self.assertEqual(result['owner_budget']['bc03'][0]['raw'],rows[-1].hex())
        state,rows=cast(self.s)
        frozen=deepcopy(state);self.assets(state,rows);self.assertEqual(state,frozen)

    def test_no_bc_no_budget_change_and45_does_not_assign_speed(self):
        state,rows=cast(self.s)
        with self.assertRaises(AssertionError):self.assets(state,rows[:-1])
        state,rows=cast(self.s,5)
        self.assertTrue(self.assets(state,rows[:-1])['safe'])
        changed=deepcopy(self.s);changed['world']['player']['budget']=9;changed['latest'][0]['budget']=9
        with self.assertRaises(AssertionError):d.speed_assets(self.s,self.s,changed,haste=True)
        state,rows=cast(self.s)
        for edit in (lambda s:s['world']['player'].update(budget=7),lambda s:s['latest'][0].update(budget=7)):
            bad=deepcopy(state);edit(bad)
            with self.assertRaises(AssertionError):self.assets(bad,rows)

    def test_bad_bc_length_budget_stats_and_free_points_fail(self):
        state,rows=cast(self.s)
        for raw in (rows[-1][:-2],rows[-1][:-1],rows[-1]+b'\0',rows[-1][:-1]+b'\0',rows[-1][:-1]+b'\x20'):
            with self.assertRaises(AssertionError):self.assets(state,rows[:-1]+[raw])
        for index in (0,4,12,13):
            bad=deepcopy(state);bad['world']['player']['stats'][index]+=1
            with self.assertRaises(AssertionError):self.assets(bad,rows[:-1]+[bc(bad,9)])
        bad=deepcopy(state);bad['world']['player']['free_points']+=1
        with self.assertRaises(AssertionError):self.assets(bad,rows[:-1]+[bc(bad,9)])
        # A later good packet cannot hide an earlier protected stat change.
        with self.assertRaises(AssertionError):self.assets(state,rows[:-1]+[bc(bad,9),rows[-1]])
        # An unrelated actor BC does not authorize owner budget.
        other=bytearray(rows[-1]);other[1]=0
        with self.assertRaises(AssertionError):self.assets(state,rows[:-1]+[bytes(other)])

    def test_latest_stats_replay_bd_after_bc_and_natural_mp_gain(self):
        state,rows=cast(self.s)
        state['world']['player']['stats'][11]+=1
        with self.assertRaises(AssertionError):self.assets(state,rows)
        rows.append(struct.pack('<BBBH',0xbd,3,11,state['world']['player']['stats'][11]))
        self.assertTrue(self.assets(state,rows)['safe'])
        # BC can carry the one exact MP debit even when no BD was sent.
        state,rows=cast(self.s)
        self.assertTrue(self.assets(state,rows[1:])['safe'])
        with self.assertRaises(AssertionError):self.receipt(state,rows+[struct.pack('<BBBH',0xbd,3,11,state['world']['player']['stats'][11]-70)])

    def test_three_proofs_owner_epoch_and_unique_cast(self):
        state,rows=cast(self.s)
        for badrows in (rows[:1]+rows[2:],rows[:2]+rows[3:],rows+[rows[1]],rows+[rows[2]]):
            with self.assertRaises(AssertionError):self.receipt(state,badrows)
        for key,value in (('skill',28),('level',1),('request_id','old'),('epoch',self.s['epoch']-1),
                          ('target','monster'),('mp_observed',False),('success_observed',False),('effect_observed',False)):
            bad=deepcopy(state);bad['world']['skill_operation'][key]=value
            with self.assertRaises(AssertionError):self.receipt(bad,rows)
        with TemporaryDirectory() as directory:
            raw=Path(directory)/'rows.ndjson'
            raw.write_text(''.join(json.dumps(dict(epoch=self.s['epoch']-1,data=p.hex()))+'\n' for p in rows))
            with self.assertRaises(AssertionError):self.receipt(state,d.packets(raw,0,self.s['epoch']))

    def test_end45_retains_last_bc_and_only_next_bc_restores(self):
        active,rows=cast(self.s);ended=deepcopy(active);ended['bridge_ms']+=1000
        ended['world']['player']['effects']=[];ended['world']['skill_effects'].update(effects=[],known_absent=[14])
        end=bytearray(rows[2]);end[4]=1;rows.append(bytes(end))
        self.assertTrue(self.assets(ended,rows,previous=active,spent=False)['safe'])
        ended['world']['player']['budget']=4;ended['latest'][0]['budget']=4
        with self.assertRaises(AssertionError):self.assets(ended,rows,previous=active,spent=False)
        rows.append(bc(ended,4))
        self.assertTrue(self.assets(ended,rows,previous=active,spent=False)['safe'])

    def test_all_other_assets_positions_pets_and_stages_remain_protected(self):
        state,rows=cast(self.s)
        for edit in (
            lambda s:s['world']['player'].update(gold=0),
            lambda s:s['world'].update(skill_points=0),
            lambda s:s['world']['skills'][0].update(allocated_sp=0),
            lambda s:s['world']['inventory']['pocket']['1'].update(count=1),
            lambda s:s['world']['pets']['0:1'].update(experience='1'),
            lambda s:s['world']['pets']['0:1'].update(unknown_asset=1),
            lambda s:s['world']['initial_sections']['0x44'].update(payload_hex=''),
        ):
            bad=deepcopy(state);edit(bad);self.assertFalse(self.assets(bad,rows)['safe'])
        for edit in (
            lambda s:s['world']['player'].update(cell=[0,0]),
            lambda s:s['latest'][1].update(budget=1),
            lambda s:s['world']['pets']['0:1'].update(budget=1),
            lambda s:s['world']['pets']['0:1'].update(generation=999),
            lambda s:s.update(epoch=s['epoch']+1),
        ):
            bad=deepcopy(state);edit(bad)
            with self.assertRaises(AssertionError):self.assets(bad,rows)
        gained=deepcopy(state);gained['bridge_ms']+=1000;gained['world']['pets']['0:1']['stats'][11]+=1
        self.assertTrue(self.assets(gained,rows,previous=state,spent=False)['safe'])
        state['bridge_ms']=gained['bridge_ms']+1000
        with self.assertRaises(AssertionError):self.assets(state,rows,previous=gained,spent=False)

    def test_later_bd_does_not_mutate_stored_original_bc_stats(self):
        state,rows=cast(self.s);oldmp=state['world']['player']['stats'][11]
        state['world']['player']['stats'][11]+=1
        rows.append(struct.pack('<BBBH',0xbd,3,11,oldmp+1))
        proof=d.haste_authority(self.s,state,rows)
        self.assertEqual(proof['bc03'][0]['stats'][11],oldmp)
        self.assertEqual(d.haste_bc(bytes.fromhex(proof['bc03'][0]['raw']))['stats'],proof['bc03'][0]['stats'])

    def test28_still_forbids_budget_changes(self):
        s=speed_fixture();bad=deepcopy(s);bad['world']['player']['budget']=7;bad['latest'][0]['budget']=7
        with self.assertRaises(AssertionError):d.speed_assets(s,s,bad)

    def test_explicit_mode_and_finite_http_budget(self):
        args=['--prepared-haste','--execute','--output','var/t981/actual01','--gateway-pid','123']
        self.assertTrue(d.speed_arguments(args).prepared_haste)
        self.assertTrue(d.speed_arguments(['--prepared-haste','--self-check']).self_check)
        for bad in (args[1:],args[:-2],args[:-1]+['0'],args[:3]+['var/t964/actual01']+args[4:],
                    ['--prepared-haste','--self-check','--execute']):
            with self.assertRaises(AssertionError):d.speed_arguments(bad)
        with self.assertRaises(SystemExit):d.speed_arguments(args+['--owner-speed-prepared'])
        req=[dict(path=p) for p in d.SPEED_POSTS];d.speed_http_budget(req,final=True)
        for bad in (req+[req[2]],req[:3],req[:2]+[dict(path='/api/move')]):
            with self.assertRaises(AssertionError):d.speed_http_budget(bad,final=True)

    def test_one_shared_normal_flow_and_failure_evidence_before_guard(self):
        source=Path(d.__file__).read_text();tree=ast.parse(source)
        flow=ast.get_source_segment(source,next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_speed'))
        self.assertEqual(flow.count("x.click('#self-evasion-cast'"),1)
        self.assertIn("p.keyboard.press('F1')",flow);self.assertIn("p.reload(",flow)
        self.assertIn("speed_http_budget(x.report['requests'], final=True)",flow)
        self.assertLess(flow.index("x.report['cast_receipt']"),flow.index("check(s, 'after_cast'"))
        for forbidden in ('/api/resync','/api/move','/api/item','/api/skill/allocate','480000','0.25','0.5'):
            self.assertNotIn(forbidden,flow)


if __name__=='__main__':unittest.main()
