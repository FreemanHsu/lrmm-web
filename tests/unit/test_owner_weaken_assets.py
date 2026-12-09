"""Archived actual539 baseline; every transaction/timer mutation is SYNTHETIC.

Only local immutable evidence is read; no browser, game, SQL, or credentials.
"""
import _paths
from copy import deepcopy
import hashlib
import json
import sys
import unittest

sys.path.insert(0, str(_paths.ROOT / 'tests/browser'))
import owner_weaken_assets as d

SOURCE = _paths.ROOT / 'docs/evidence/t928-pet19-actual02/report.json'
SOURCE_SHA256 = '7f77971416534bbb0c4882766236316033b2a9259315b3b18848c5cb95660497'


def initial():
    data = SOURCE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == SOURCE_SHA256
    return deepcopy(next(v['state'] for v in json.loads(data)['steps'] if v['step'] == 'relogged'))


def synthetic(before, *, returned=False, learned=False, allocated=False, cast=False, skill=9):
    s = deepcopy(before); s['bridge_ms'] += 1000
    if returned:
        s['world']['inventory']['pocket']['1']['count'] -= 1
        s['epoch'] += 1; s['world']['map'] = s['map'] = '057'
        s['world']['map_collision'].update(map='057', epoch=s['epoch'])
    if learned:
        s['world']['player']['gold'] -= 70000
        s['world']['skills'].append(dict(skill=skill, level=0, allocated_sp=0))
    if allocated:
        s['world']['skill_points'] -= 5
        next(v for v in s['world']['skills'] if v['skill'] == skill).update(level=1, allocated_sp=5)
    if cast: s['world']['player']['stats'][11] -= 10
    return s


def timer(s, amount=1, *, raw=True, new_entry=True):
    s = deepcopy(s); s['bridge_ms'] += 1000
    if new_entry:
        s['epoch'] += 1; s['world']['map_collision']['epoch'] = s['epoch']
    pet = s['world']['pets']['0:0']; pet['equipment_durations'] = [v - amount for v in pet['equipment_durations']]
    if raw:
        blob = bytearray(d.origin_bytes(pet))
        for n, value in enumerate(pet['equipment_durations']): blob[104+6*n:108+6*n] = value.to_bytes(4, 'little')
        pet['record_hex'] = pet['origin']['record_hex'] = blob.hex()
        pet['raw_hash'] = pet['origin']['raw_hash'] = hashlib.sha256(blob).hexdigest()
    return s


class OwnerWeakenAssetsTests(unittest.TestCase):
    def test_bind_stage_delta_preserves_existing_weaken_and_every_other_asset(self):
        a=initial();a['world']['skills'].append(dict(skill=9,level=1,allocated_sp=5))
        previous=a;flags={};frozen=deepcopy(a)
        for stage in ('returned','learned','allocated','cast'):
            current=synthetic(previous,skill=10,**{stage:True});flags[stage]=True
            report=d.check(a,previous,current,skill=10,**flags)
            self.assertTrue(report['safe'],report['protected_differences'])
            self.assertEqual(next(v for v in current['world']['skills'] if v['skill']==9),
                             dict(skill=9,level=1,allocated_sp=5))
            previous=current
        self.assertEqual(a,frozen)
        for edit in (lambda q:q['world'].__setitem__('skills',[v for v in q['world']['skills'] if v['skill']!=9]),
                     lambda q:next(v for v in q['world']['skills'] if v['skill']==9).update(allocated_sp=6),
                     lambda q:q['world']['player'].__setitem__('gold',q['world']['player']['gold']-70000),
                     lambda q:q['world'].__setitem__('skill_points',q['world']['skill_points']-5),
                     lambda q:q['world']['inventory']['pocket']['1'].__setitem__('count',q['world']['inventory']['pocket']['1']['count']-1),
                     lambda q:q['world']['pets']['0:0'].__setitem__('unknown_asset',1)):
            bad=deepcopy(previous);edit(bad)
            self.assertFalse(d.check(a,previous,bad,skill=10,**flags)['safe'])
        with self.assertRaises(AssertionError):d.check(a,a,a)  # 9 already learned; never replay it.

    def test_bind_fresh_unlearned_and_prepared_baselines_cannot_be_interchanged(self):
        a=initial();a['world']['skills'].append(dict(skill=9,level=1,allocated_sp=5))
        self.assertTrue(d.check(a,a,a,skill=10)['safe'])
        with self.assertRaises(AssertionError):d.check(a,a,a,skill=10,prepared=True)
        learned=synthetic(a,learned=True,skill=10)
        with self.assertRaises(AssertionError):d.check(learned,learned,learned,skill=10,prepared=True)
        allocated=synthetic(learned,allocated=True,skill=10)
        self.assertTrue(d.check(allocated,allocated,allocated,skill=10,prepared=True)['safe'])
        with self.assertRaises(AssertionError):d.check(allocated,allocated,allocated,skill=10)
        for stage in ('returned','learned','allocated'):
            with self.assertRaises(AssertionError):d.check(allocated,allocated,allocated,skill=10,prepared=True,**{stage:True})
        # Segment two starts from fresh current balances; it does not spend again.
        cast=synthetic(allocated,cast=True,skill=10)
        self.assertTrue(d.check(allocated,allocated,cast,skill=10,prepared=True,cast=True)['safe'])
        self.assertFalse(d.check(allocated,allocated,synthetic(allocated,allocated=True,skill=10),
                                skill=10,prepared=True)['safe'])

    def test_selected_skill_type_and_complete_six_group2_prerequisites(self):
        a=initial()
        for skill in (True,False,None,'10',10.0,4,11):
            with self.subTest(skill=skill),self.assertRaisesRegex(AssertionError,'Only owner skill9/10'):
                d.check(a,a,a,skill=skill)
        for skill in (9,10):
            for prerequisite,level in ((1,7),(2,7),(3,5),(5,7),(7,5),(27,3)):
                fresh=deepcopy(a);fresh['world']['skills']=[dict(skill=prerequisite,level=level,allocated_sp=100)]
                self.assertTrue(d.check(fresh,fresh,fresh,skill=skill)['safe'])
                fresh['world']['skills'][0]['level']-=1
                with self.assertRaises(AssertionError):d.check(fresh,fresh,fresh,skill=skill)

    def test_bind_keeps_xp_vital_and_timer_review_strict(self):
        a=initial();a['world']['skills'] += [dict(skill=9,level=1,allocated_sp=5),dict(skill=10,level=1,allocated_sp=5)]
        for key in ('owner','0:0','0:1'):
            b=deepcopy(a);actor=b['world']['player'] if key=='owner' else b['world']['pets'][key]
            actor['experience']=str(int(actor['experience'])+300)
            report=d.check(a,a,b,skill=10,prepared=True,cast=True)
            self.assertFalse(report['safe']);self.assertTrue(report['experience'])
        b=deepcopy(a);b['epoch']+=1;b['world']['map_collision']['epoch']=b['epoch']
        b['world']['pets']['0:1']['stats'][11]-=1
        report=d.check(a,a,b,skill=10,prepared=True)
        self.assertIn('0:1:cross_entry_vitals_requires_root_review',report['requires_root_review'])
        self.assertTrue(d.check(a,a,timer(a),skill=10,prepared=True)['safe'])
        with self.assertRaises(AssertionError):d.check(a,a,timer(a,raw=False),skill=10,prepared=True)
        with self.assertRaises(AssertionError):d.check(a,a,timer(a,amount=20),skill=10,prepared=True)

    def test_actual539_baseline_and_synthetic_stages_are_exact_detached_and_not_ack(self):
        a = initial(); original = deepcopy(a); prev = a; flags = {}
        self.assertTrue(d.check(a, a, a)['safe'])
        for stage in ('returned', 'learned', 'allocated', 'cast'):
            now = synthetic(prev, **{stage: True}); flags[stage] = True
            frozen = deepcopy((a, prev, now)); report = d.check(a, prev, now, **flags)
            self.assertTrue(report['safe'], report['protected_differences'])
            self.assertEqual((a, prev, now), frozen)
            if stage == 'cast':
                self.assertEqual(report['vitals'][0]['category'], 'owner_cast_mp_requires_root_review')
                self.assertTrue(report['requires_root_review'])
            report['differences'].clear()
            self.assertEqual((a, prev, now), frozen)
            prev = now
        self.assertEqual(a, original)
        recovered = deepcopy(prev); recovered['epoch'] += 1; recovered['bridge_ms'] += 1000
        recovered['world']['map_collision']['epoch'] = recovered['epoch']
        self.assertTrue(d.check(a, prev, recovered, **flags)['safe'])

    def test_fake_stage_missing_prerequisite_and_duplicate_consumption_are_rejected(self):
        a = initial()
        for flags in ({'returned': True}, {'learned': True}, {'learned': True, 'allocated': True}):
            self.assertFalse(d.check(a, a, a, **flags)['safe'])
        for flags in ({'allocated': True}, {'cast': True}, {'returned': 1}):
            with self.assertRaises(AssertionError): d.check(a, a, a, **flags)
        once = synthetic(a, returned=True); twice = synthetic(once, returned=True)
        self.assertFalse(d.check(a, once, twice, returned=True)['safe'])
        learned = synthetic(a, learned=True)
        twice = deepcopy(learned); twice['world']['player']['gold'] -= 70000
        self.assertFalse(d.check(a, learned, twice, learned=True)['safe'])
        with self.assertRaises(AssertionError): d.check(a, learned, a)
        for edit in (lambda q: q['world']['skills'].append(dict(skill=9, level=0, allocated_sp=0)),
                     lambda q: q['world'].__setitem__('skills', []),
                     lambda q: q['world']['inventory']['pocket']['1'].update(option=1),
                     lambda q: q['world']['player'].update(gold=69999)):
            bad = deepcopy(a); edit(bad)
            with self.assertRaises(AssertionError): d.check(bad, bad, bad)

    def test_completed_transition_history_is_not_an_active_handoff(self):
        a=initial(); b=synthetic(a,returned=True)
        b['transition']=dict(epoch=b['epoch'],to_map='057',completed_ms=b['bridge_ms'])
        self.assertTrue(d.check(a,a,b,returned=True)['safe'])
        for field,value in (('epoch',a['epoch']),('to_map','114'),('completed_ms',None),('completed_ms',b['bridge_ms']+1)):
            bad=deepcopy(b);bad['transition'][field]=value
            with self.subTest(field=field), self.assertRaises(AssertionError):d.check(a,a,bad,returned=True)

    def test_prepared_cast_requires_existing_level_one_and_forbids_new_learning(self):
        a=initial();a['world']['skills'].append(dict(skill=9,level=1,allocated_sp=5))
        b=deepcopy(a);b['world']['player']['stats'][11]-=40
        self.assertTrue(d.check(a,a,b,cast=True,prepared=True)['safe'])
        with self.assertRaises(AssertionError):d.check(a,a,b,prepared=True,learned=True)
        with self.assertRaises(AssertionError):d.check(initial(),initial(),initial(),prepared=True)

    def test_source_last_scroll_disappears_only_with_reviewed_return(self):
        a = initial(); a['world']['inventory']['pocket']['1']['count'] = 1
        b = deepcopy(a); del b['world']['inventory']['pocket']['1']
        self.assertTrue(d.check(a, a, b, returned=True)['safe'])
        self.assertFalse(d.check(a, a, b)['safe'])

    def test_unknown_fields_new_slots_growth_and_raw_identity_stay_protected(self):
        a = initial()
        edits = (
            lambda q: q['world']['inventory']['pocket'].__setitem__('77', dict(q['world']['inventory']['pocket']['1'], slot=77)),
            lambda q: q['world']['player'].__setitem__('unknown_asset', 1),
            lambda q: q['world']['pets']['0:0'].__setitem__('unknown_asset', 1),
            lambda q: q['world']['pets']['0:0']['stats'].__setitem__(1, 999),
            lambda q: q['world']['skills'][0].__setitem__('unknown_asset', 1),
        )
        for edit in edits:
            b = deepcopy(a); edit(b)
            with self.subTest(edit=edit): self.assertFalse(d.check(a, a, b)['safe'])
        for key in ('0:0', '1:5'):
            b = deepcopy(a); p = b['world']['pets'][key]; raw = bytearray(d.origin_bytes(p)); raw[4] ^= 1
            p['record_hex'] = p['origin']['record_hex'] = raw.hex()
            p['raw_hash'] = p['origin']['raw_hash'] = hashlib.sha256(raw).hexdigest()
            self.assertFalse(d.check(a, a, b)['safe'])
        b = deepcopy(a); p = b['world']['pets']['0:0']; raw = bytearray(d.origin_bytes(p)); raw[62] ^= 1
        p['record_hex'] = p['origin']['record_hex'] = raw.hex()
        p['raw_hash'] = p['origin']['raw_hash'] = hashlib.sha256(raw).hexdigest()
        self.assertFalse(d.check(a, a, b)['safe'])
        b = deepcopy(a); b['world']['pets']['0:0']['generation'] += 1
        with self.assertRaises(AssertionError): d.check(a, a, b)

    def test_complete_map_roster_and_origin_are_mandatory(self):
        a = initial()
        for edit in (lambda q: q['world'].__setitem__('skills_snapshot_complete', False),
                     lambda q: q['world'].__setitem__('map', '999'),
                     lambda q: q['world']['map_collision'].update(epoch=1),
                     lambda q: q['world']['pets'].pop('1:5'),
                     lambda q: q['world']['pets']['0:0'].pop('origin')):
            b = deepcopy(a); edit(b)
            with self.assertRaises((AssertionError, KeyError)): d.check(a, a, b)

    def test_pet_clocks_bounded_nonincreasing_and_fresh67_required(self):
        a = initial(); b = timer(a); report = d.check(a, a, b)
        self.assertTrue(report['safe']); self.assertEqual(len(report['pet_equipment_timers']), 3)
        self.assertIn('cross_entry_pet_equipment_seconds', report['requires_root_review'])
        same = deepcopy(b); same['bridge_ms'] += 1000
        self.assertTrue(d.check(a, b, same)['safe'])
        for bad in (timer(a, raw=False), timer(a, new_entry=False), timer(a, amount=20), timer(b, amount=-1)):
            with self.subTest(epoch=bad['epoch']), self.assertRaises(AssertionError):
                d.check(a, b if bad['epoch'] > b['epoch'] else a, bad)
        restored = deepcopy(a); restored['epoch'] = b['epoch'] + 1; restored['bridge_ms'] = b['bridge_ms'] + 1000
        restored['world']['map_collision']['epoch'] = restored['epoch']
        with self.assertRaises(AssertionError): d.check(a, b, restored)
        short = timer(a); short['world']['pets']['0:0']['equipment_durations'].pop()
        with self.assertRaises(AssertionError): d.check(a, a, short)
        with self.assertRaises(AssertionError): d.check(a, a, b, observation_limit_seconds=601)
        late = deepcopy(b); late['bridge_ms'] = a['bridge_ms'] + 600001
        with self.assertRaises(AssertionError): d.check(a, a, late)

    def test_inventory_clock_restore_cannot_bypass_previous(self):
        a = initial(); group, slot = next((g, k) for g, rows in a['world']['inventory'].items()
            for k, row in rows.items() if (g, row['item']) in d.EXISTING_TIMERS and row['duration'] > 1)
        b = deepcopy(a); b['bridge_ms'] += 1000; b['world']['inventory'][group][slot]['duration'] -= 1
        self.assertTrue(d.check(a, a, b)['safe'])
        restored = deepcopy(a); restored['bridge_ms'] = b['bridge_ms'] + 1000
        with self.assertRaises(AssertionError): d.check(a, b, restored)

    def test_vitals_observed_without_rewrite_and_experience_remains_unsafe(self):
        a = initial(); b = deepcopy(a); pet = b['world']['pets']['0:0']
        pet['stats'][10] -= 1; pet['hp'] -= 1; pet['stats'][11] += 1
        frozen = deepcopy(b); report = d.check(a, a, b)
        self.assertTrue(report['safe']); self.assertEqual(b, frozen)
        self.assertEqual([v['category'] for v in report['vitals']],
                         ['unexpected_decrease_requires_root_review', 'increase_observed'])
        b['epoch'] += 1; b['world']['map_collision']['epoch'] = b['epoch']
        self.assertTrue(all(v['category'] == 'cross_entry_vitals_requires_root_review' for v in d.check(a, a, b)['vitals']))
        pet['experience'] = str(int(pet['experience']) + 1)
        report = d.check(a, a, b)
        self.assertFalse(report['safe']); self.assertTrue(report['experience'])


if __name__ == '__main__': unittest.main()
