"""T964 offline synthetic mutations only; archived states never authorize live I/O."""
import _paths
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(_paths.ROOT / 'tests/browser'))
import test_self_effect_family_live as d


def fixture():
    path = _paths.ROOT / 'docs/evidence/t928-pet19-actual02/report.json'
    blob = path.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == '7f77971416534bbb0c4882766236316033b2a9259315b3b18848c5cb95660497'
    s = deepcopy(next(r['state'] for r in json.loads(blob)['steps'] if r['step'] == 'relogged'))
    w = s['world']; w['map'] = s['map'] = '003'; w['map_collision']['map'] = '003'; s['transition'] = None
    w['skills'] += [dict(skill=9,level=1,allocated_sp=5),dict(skill=10,level=1,allocated_sp=5)]
    w['player']['effects'] = []
    w['skill_effects'] = dict(epoch=s['epoch'],kind=3,entity=w['player']['entity_id'],complete=True,effects=[],known_absent=[])
    s['self_effect_capabilities'] = dict(profiles=[deepcopy(d.SPEED_PROFILE)])
    return s


def raw_proofs(s, *, actor=None):
    actor = s['world']['player']['entity_id'] if actor is None else actor
    mp = s['world']['player']['stats'][11]
    return [struct.pack('<BBBH',0xbd,3,11,mp-70),
            struct.pack('<BHBHH',0x99,(3<<13)|(3<<10)|actor,1,28,0),
            struct.pack('<BBHBBBB',0x45,3,actor,0,1,28,13)]


def cast(s):
    after = deepcopy(s); after['bridge_ms'] += 1000
    w = after['world']; mp = w['player']['stats'][11]; w['player']['stats'][11] -= 70
    w['player']['effects'] = [dict(kind=28,slot=13)]
    w['skill_effects']['effects'] = [dict(skill=28,effect=13)]
    w['skill_operation'] = dict(status='confirmed',epoch=s['epoch'],request_id='test-id',kind='self_effect',
        target='self',skill=28,level=3,expected=dict(mp=mp,cost=70,effect=13),raw_result=1,
        mp_observed=True,success_observed=True,effect_observed=True)
    return after


class OwnerSpeedLiveTests(unittest.TestCase):
    def setUp(self): self.s = fixture()

    def test_current_exact_level_and_full_preimage(self):
        d.speed_scope(self.s,vacant=True)
        self.assertTrue(d.speed_assets(self.s,self.s,self.s)['safe'])
        for edit in (
            lambda s: next(r for r in s['world']['skills'] if r['skill']==28).update(level=2),
            lambda s: next(r for r in s['world']['skills'] if r['skill']==28).update(allocated_sp=62),
            lambda s: s['world']['skills'].append(dict(skill=28,level=3,allocated_sp=63)),
            lambda s: s['world'].update(skills_snapshot_complete=False),
            lambda s: s['world'].update(pets_snapshot_complete=False),
            lambda s: s['world'].update(quests_snapshot_complete=False),
            lambda s: s['world'].update(synthesis_techniques_complete=False),
            lambda s: s['world']['skill_effects'].update(complete=False),
            lambda s: s['world']['pets']['0:2'].update(stats_current=False),
            lambda s: s['world']['player']['stats'].__setitem__(11,69),
            lambda s: s['latest'][0].update(target=[0,0]),
            lambda s: s['self_effect_capabilities']['profiles'][0].update(mp_cost=69),
        ):
            bad=deepcopy(self.s);edit(bad)
            with self.assertRaises(AssertionError): d.speed_scope(bad,vacant=True)

    def test_any_skill_in_either_slot_rejected(self):
        for skill in range(256):
            for effect in (12,13):
                bad=deepcopy(self.s)
                bad['world']['skill_effects']['effects']=[dict(skill=skill,effect=effect)]
                bad['world']['player']['effects']=[dict(kind=skill,slot=effect)]
                with self.assertRaises(AssertionError): d.speed_scope(bad,vacant=True)

    def test_invalid_effect_rows_are_rejected_before_filtering(self):
        for row in (dict(skill=28.0,effect=13),dict(skill=28,effect=13.0),dict(skill=28,effect=13,extra=0)):
            bad=cast(self.s);bad['world']['skill_effects']['effects']=[row]
            with self.assertRaises(AssertionError):d.speed_scope(bad)
        bad=cast(self.s);bad['world']['skill_effects']['effects']*=2
        with self.assertRaises(AssertionError):d.speed_scope(bad)

    def test_three_proofs_match_epoch_target_and_unique_cast(self):
        a=self.s;b=cast(a);rows=raw_proofs(a);mp=a['world']['player']['stats'][11]
        proof=d.speed_receipt(b,'test-id',mp,rows,a['epoch'])
        self.assertTrue(d.speed_assets(a,a,b,proof=proof,spent=True,rows=rows)['safe'])
        for badrows in (rows[1:],rows[:1]+rows[2:],rows[:2],raw_proofs(a,actor=1023),rows+[struct.pack('<BBBH',0xbd,3,11,mp-140)],rows+[rows[1]],rows+[rows[2]]):
            with self.assertRaises(AssertionError):d.speed_receipt(b,'test-id',mp,badrows,a['epoch'])
        for edit in (lambda s:s['world']['skill_operation'].update(target='monster'),
                     lambda s:s['world']['skill_operation'].update(request_id='old'),
                     lambda s:s['world']['skill_operation'].update(level=2),
                     lambda s:s['world']['skill_operation'].update(mp_observed=False),
                     lambda s:s['world']['skill_operation'].update(success_observed=False),
                     lambda s:s['world']['skill_operation'].update(effect_observed=False),
                     lambda s:s['world']['skill_operation'].update(epoch=s['epoch']-1)):
            bad=deepcopy(b);edit(bad)
            with self.assertRaises(AssertionError):d.speed_receipt(bad,'test-id',mp,rows,a['epoch'])
        with TemporaryDirectory() as directory:
            raw=Path(directory)/'packets.ndjson'
            raw.write_text(''.join(json.dumps(dict(epoch=a['epoch']-1,data=p.hex()))+'\n' for p in rows))
            with self.assertRaises(AssertionError):d.speed_receipt(b,'test-id',mp,d.packets(raw,0,a['epoch']),a['epoch'])

    def test_no_cross_epoch_or_same_epoch_vital_fallback(self):
        a=self.s;gained=deepcopy(a);gained['bridge_ms']+=1000
        gained['world']['pets']['0:1']['stats'][11]+=1
        self.assertTrue(d.speed_assets(a,a,gained)['safe'])
        returned=deepcopy(a);returned['bridge_ms']=gained['bridge_ms']+1000
        with self.assertRaises(AssertionError):d.speed_assets(a,gained,returned)
        for s in (returned,cast(a)):
            s['epoch']+=1;s['world']['map_collision']['epoch']=s['epoch'];s['world']['skill_effects']['epoch']=s['epoch']
            with self.assertRaises(AssertionError):d.speed_assets(a,a,s)
        with self.assertRaises(AssertionError):d.speed_assets(a,a,cast(a))

    def test_every_protected_asset_and_experience_kept(self):
        for edit in (
            lambda s:s['world']['player'].update(gold=0),
            lambda s:s['world'].update(skill_points=0),
            lambda s:s['world']['skills'][0].update(allocated_sp=0),
            lambda s:s['world']['inventory']['pocket']['1'].update(count=1),
            lambda s:s['world']['player'].update(experience='1'),
            lambda s:s['world']['pets']['0:1'].update(experience='1'),
            lambda s:s['world']['pets']['0:1'].update(unknown_asset=1),
            lambda s:s['world']['pets']['0:1']['equipment_durations'].__setitem__(0,1),
            lambda s:s['world']['initial_sections']['0x44'].update(payload_hex=''),
        ):
            bad=deepcopy(self.s);edit(bad)
            self.assertFalse(d.speed_assets(self.s,self.s,bad)['safe'])
        frozen=deepcopy(self.s);d.speed_assets(self.s,self.s,self.s);self.assertEqual(self.s,frozen)

    def test_elapsed_is_from_fresh_preimage_and_not_screenshot(self):
        a=self.s;b=deepcopy(a);b['bridge_ms']+=10000
        group,slot=next((g,k) for g,items in b['world']['inventory'].items() for k,v in items.items()
                        if (g,v['item']) in d.EXISTING_TIMERS and v['duration']>10)
        b['world']['inventory'][group][slot]['duration']-=8
        result=d.speed_assets(a,a,b);self.assertTrue(result['safe']);self.assertEqual(result['elapsed_seconds'],10)
        b['bridge_ms']=a['bridge_ms']
        with self.assertRaises(AssertionError):d.speed_assets(a,a,b)

    def test_raw_effect_start_or_end_required_and_no_eight_minute_wait(self):
        a=self.s;b=cast(a);rows=raw_proofs(a);proof=d.speed_receipt(b,'test-id',a['world']['player']['stats'][11],rows,a['epoch'])
        with self.assertRaises(AssertionError):d.speed_assets(a,a,b,proof=proof,spent=True,rows=[])
        ended=deepcopy(b);ended['bridge_ms']+=1000;ended['world']['player']['effects']=[]
        ended['world']['skill_effects'].update(effects=[],known_absent=[13])
        with self.assertRaises(AssertionError):d.speed_assets(a,b,ended,proof=proof,rows=rows)
        end=bytearray(rows[2]);end[4]=1
        self.assertTrue(d.speed_assets(a,b,ended,proof=proof,rows=rows+[bytes(end)])['safe'])

    def test_exact_http_send_budget_and_no_extra_target(self):
        req=[dict(path=p) for p in d.SPEED_POSTS]
        for n in range(5): d.speed_http_budget(req[:n])
        d.speed_http_budget(req,final=True)
        for bad in (req+[req[2]],req[:3]+[req[2]],req[:2]+[dict(path='/api/move')],req[:3]):
            with self.assertRaises(AssertionError):d.speed_http_budget(bad,final=True)
        s=deepcopy(self.s);before=deepcopy(s['packet_counts']);s['packet_counts']['zone:send:152']=1
        d.send_budget(before,s,cast=1)
        for op in ('152','117','72','132'):
            bad=deepcopy(s);key='zone:send:'+op;bad['packet_counts'][key]=bad['packet_counts'].get(key,0)+1
            with self.assertRaises(AssertionError):d.send_budget(before,bad,cast=1)

    def test_explicit_offline_or_root_execute_output_pid(self):
        self.assertTrue(d.speed_arguments(['--owner-speed-prepared','--self-check']).self_check)
        args=['--owner-speed-prepared','--execute','--output','var/t964/actual01','--gateway-pid','123']
        self.assertEqual(d.speed_arguments(args).gateway_pid,123)
        for bad in (args[1:],args[:-2],args[:-1]+['0'],args[:3]+['var/other']+args[4:],
                    ['--owner-speed-prepared','--self-check','--execute']):
            with self.assertRaises(AssertionError):d.speed_arguments(bad)

    def test_old_modes_ast_unchanged_and_bounded_flow(self):
        old=ast.parse(subprocess.check_output(['git','show','1142355d188f114bcdf7566a4fd5b9e6de0b07aa:tests/browser/test_self_effect_family_live.py'],cwd=d.ROOT,text=True))
        new=ast.parse(Path(d.__file__).read_text()); funcs={n.name:n for n in new.body if isinstance(n,ast.FunctionDef)}
        for node in old.body:
            if isinstance(node,ast.FunctionDef):self.assertEqual(ast.dump(node),ast.dump(funcs[node.name]),node.name)
        flow=ast.get_source_segment(Path(d.__file__).read_text(),funcs['run_speed'])
        self.assertEqual(flow.count("x.click('#self-evasion-cast'"),1)
        self.assertNotIn('/api/resync',flow);self.assertNotIn('480000',flow)
        self.assertLess(flow.index("x.report['cast_receipt']"),flow.index("check(s, 'after_cast'"))


if __name__=='__main__':unittest.main()
