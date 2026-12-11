"""Recall recovery scopes use observed assets; these checks do not prove a new entry."""
from copy import deepcopy
from pathlib import Path
import gzip
import hashlib
import json
import unittest
from test_fireball_growth_actual_replay import read_case
from fireball_growth_once import fresh_scope
from fireball_growth_assets import GrowthAssets
from fireball_growth_motion_ledger import MotionLedger

ROOT = Path(__file__).resolve().parents[2]
OPTS = dict(prepared_active=True, map_id='023', recall_only=True)


class LivingRecallScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = ROOT / 'docs/evidence/t1730-map023-pet21-interruption'
        data = (folder / 'report.json.gz').read_bytes()
        pins = json.loads((folder / 'PINS.json').read_text())
        assert hashlib.sha256(data).hexdigest() == pins['report.json.gz']
        report = json.loads(gzip.decompress(data))
        cls.observed = next(x['state'] for x in report['steps']
                            if x['step'] == 'root_failed_current_candidate_unvalidated')

    def test_observed_living21_is_recall_scope_but_not_battle_scope(self):
        state = self.observed
        self.assertEqual(state['world']['pets']['0:0']['stats'][10:14], [75, 17, 196, 60])
        self.assertIs(fresh_scope(state, **OPTS), state)
        for options in (dict(prepared_active=True, map_id='023'),
                        dict(map_id='023', wounded023_growth=True)):
            with self.subTest(options=options), self.assertRaises(AssertionError):
                fresh_scope(state, **options)
        # This validates only the scope predicate. Original948 is not a new entry.

    def test_actual961_owner21_sp4_has_recall_scope_only(self):
        folder = ROOT / 'docs/evidence/t1754-level21-missing-ba'
        data = (folder / 'report.json.gz').read_bytes()
        pins = json.loads((folder / 'PINS.json').read_text())
        self.assertEqual(hashlib.sha256(data).hexdigest(), pins['report.json.gz'])
        report = json.loads(gzip.decompress(data))
        actual = next(x['state'] for x in report['steps']
                      if x['step'] == 'root_failed_current_candidate_unvalidated')
        self.assertEqual((actual['world']['player']['level'], actual['world']['skill_points']), (21,4))
        self.assertIs(fresh_scope(actual, **OPTS), actual)
        # A scope predicate is not a fresh saved-state or missing-BA proof.
        for level, points in ((21,3), (20,4), (22,5), (True,4)):
            bad = deepcopy(actual); bad['world']['player']['level'] = level
            bad['world']['skill_points'] = points
            with self.subTest(level=level, points=points), self.assertRaises(AssertionError):
                fresh_scope(bad, **OPTS)
        with self.assertRaises(AssertionError):
            fresh_scope(actual, prepared_active=True, map_id='023')

    def test_actual986_pet22_has_only_recall_scope(self):
        folder = ROOT / 'docs/evidence/t1772-pet22-capture-boundary'
        data = (folder / 'report.json.gz').read_bytes()
        pins = json.loads((folder / 'PINS.json').read_text())
        self.assertEqual(hashlib.sha256(data).hexdigest(), pins['report.json.gz'])
        report = json.loads(gzip.decompress(data))
        actual = next(x['state'] for x in report['steps']
                      if x['step'] == 'root_failed_current_candidate_unvalidated')
        self.assertEqual(actual['world']['pets']['0:0']['stats'][10:14], [79,17,211,62])
        self.assertEqual(actual['world']['pets']['0:0']['level'], 22)
        self.assertIs(fresh_scope(actual, **OPTS), actual)
        from fireball_growth_assets import _recall_source as asset_source
        from fireball_growth_once import _recall_source as flow_source
        from fireball_growth_motion_ledger import _recall_source as motion_source
        self.assertTrue(asset_source(actual['world']['pets']['0:0']))
        self.assertTrue(flow_source(actual['world']['pets']['0:0']))
        self.assertTrue(motion_source(actual['world']['pets']['0:0']))
        for helper in (asset_source, flow_source, motion_source):
            for patch in ({'level': 23}, {'level': True}, {'hp': 0}, {'variant': 1}, {'slot': 1}):
                bad = deepcopy(actual['world']['pets']['0:0']); bad.update(patch)
                self.assertFalse(helper(bad))
        for options in (dict(prepared_active=True, map_id='023'),
                        dict(map_id='023', wounded023_growth=True)):
            with self.subTest(options=options), self.assertRaises(AssertionError):
                fresh_scope(actual, **options)
        # Scope alone never proves fresh entry, persistence or the missing BA.

    def test_dead_variant_or_invalid_source_cannot_enter_recall_scope(self):
        for patch in ({'hp': 0}, {'variant': 1}, {'level': 23}, {'level': True},
                      {'stats_current': False}, {'slot': 1}):
            state = deepcopy(self.observed)
            state['world']['pets']['0:0'].update(patch)
            with self.subTest(patch=patch), self.assertRaises(AssertionError):
                fresh_scope(state, **OPTS)

    def test_original942_equal_bc_recall_remains_complete(self):
        report, rows, events = read_case('t1711-normal-map023-recall')
        state = lambda label: deepcopy(next(x['state'] for x in report['steps']
                                           if x['step'] == label))
        initial = state('growth_cycle_0_fresh_candidate_unvalidated')
        motion = MotionLedger(initial, rows, events, **OPTS)
        def anchor(actual, raw):
            self.assertEqual(actual, initial)
            self.assertEqual(raw, rows)
            return dict(archived_entry_anchor=True, entry_verified_separately=True)
        assets = GrowthAssets(initial, rows, events, entry_check=anchor,
                              motion_check=motion.check, **OPTS)
        assets.check('fresh', initial, initial, None, rows, events)
        op = report['growth_cycles'][0]['recall']
        before, body = op['before'], op['body']
        arm = {k: v for k, v in body.items() if k != 'request_id'}
        assets.check('before_recall', before, before, arm, rows, events)
        for check in report['business_prewrite_checks']:
            self.assertEqual(check['kind'], 'recall')
            assets.prewrite('recall', check['before'], check['body'], rows, events)
        dispatch = report['dispatch_business'][0]
        request = next(q for q in report['requests'] if q['path'] == '/api/pets/recall')
        self.assertEqual(dispatch['body'], request['body'])
        self.assertEqual(body, request['body'])
        motion.register('recall', dispatch['before'], body, op['reply'],
                        http_status=request['http_status'])
        after = state('growth_cycle_0_recall_candidate_unvalidated')
        assets.check('recall', before, after, body, rows, events)
        final = state('root_failed_current_candidate_unvalidated')
        proof = assets.check('complete', initial, final, None, rows, events)
        self.assertTrue(proof['full_assets_verified'] and proof['motion']['full_motion_verified'])
        self.assertEqual(set(final['world']['pets']), {f'1:{i}' for i in range(6)})
        self.assertEqual(final['world']['pets']['1:1']['stats'][10:14], [182, 58, 182, 58])
        with self.assertRaises(AssertionError):
            MotionLedger.from_checkpoint(motion, final, rows, events)


if __name__ == '__main__':
    unittest.main()
