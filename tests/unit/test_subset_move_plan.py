"""Offline subset intent vectors; no acknowledgement or live-server claims."""
import _paths
import copy
import dataclasses
import itertools
import unittest

from owner_move_plan import build_owner_move_plan
from selected_move_plan import build_selected_move_plan
from subset_move_plan import SubsetMovePlan, build_subset_move_plan
from test_owner_move_plan import fixture


class SubsetMovePlanTests(unittest.TestCase):
    def test_every_ordered_subset_and_sparse_occupancy(self):
        vectors = (bytes.fromhex('73 0a 14'), bytes.fromhex('74 00 1f 29'),
                   bytes.fromhex('74 01 34 3e'), bytes.fromhex('74 02 49 53'))
        for mask in range(1, 8):
            _, records, motions, actors = fixture(tuple(i for i in range(3) if mask & (1 << i)))
            for count in range(2, len(actors) + 1):
                for chosen in itertools.combinations(actors, count):
                    selected = list(chosen)
                    with self.subTest(mask=mask, slots=[a['slot'] for a in chosen]):
                        before = copy.deepcopy((records, motions, selected))
                        plan = build_subset_move_plan(records, motions, selected)
                        self.assertIsInstance(plan, SubsetMovePlan)
                        self.assertEqual(plan.payloads, tuple(vectors[a['slot']] for a in chosen))
                        self.assertEqual(plan.public(), {'actors': selected})
                        self.assertTrue(plan.matches(records, motions))
                        self.assertEqual((records, motions, selected), before)

    def assert_invalid(self, records, motions, actors):
        before = copy.deepcopy((records, motions, actors))
        with self.assertRaises(ValueError):
            build_subset_move_plan(records, motions, actors)
        self.assertEqual((records, motions, actors), before)

    def test_shape_count_order_and_duplicates(self):
        _, records, motions, actors = fixture((0, 1, 2))
        for selected in (None, {}, (), tuple(actors), [], actors[:1], actors + actors[:1],
                         actors[::-1], [actors[0], actors[0]], [actors[1], actors[0]],
                         [actors[0], None], [actors[0], {}]):
            self.assert_invalid(records, motions, selected)

    def test_strict_selected_fields_types_bounds_and_generations(self):
        _, records, motions, actors = fixture((0, 1, 2))
        class Integer(int):
            pass
        bad = []
        for field in ('slot', 'generation', 'target'):
            row = dict(actors[1]); del row[field]; bad.append(row)
        bad.append({**actors[1], 'extra': 0})
        for slot in (True, False, 1.0, '1', -1, 4, Integer(1), None):
            bad.append({**actors[1], 'slot': slot})
        for generation in (True, False, 1.0, '1', -1, 0, 999, Integer(1), None):
            bad.append({**actors[1], 'generation': generation})
        for target in ((1, 2), [], [1], [1, 2, 3], [True, 2], [1, False],
                       [1.0, 2], [Integer(1), 2], [-1, 2], [1, 256], None):
            bad.append({**actors[1], 'target': target})
        for row in bad:
            self.assert_invalid(records, motions, [actors[0], row])

    def test_dead_empty_unknown_and_malformed_unselected_slots(self):
        _, records, motions, actors = fixture((0, 2))
        self.assert_invalid(records, motions, [actors[0], {'slot': 2, 'generation': 2, 'target': [1, 2]}])
        for variant in (1, 2, True, '0', None):
            changed = copy.deepcopy(records)
            changed['0:2']['projection']['view']['variant'] = variant
            self.assert_invalid(changed, motions, actors)
        # An unselected unknown variant still invalidates the entire roster.
        records['0:2']['projection']['view']['variant'] = 2
        self.assert_invalid(records, motions, actors[:2])
        records['0:2']['projection']['view']['variant'] = 1
        self.assertTrue(build_subset_move_plan(records, motions, actors[:2]).matches(records, motions))

    def test_matches_checks_unselected_roster_and_selected_generations(self):
        _, records, motions, actors = fixture((0, 1, 2))
        plan = build_subset_move_plan(records, motions, actors[:2])
        for slot in (0, 1, 2, 3):
            changed_records, changed_motions = copy.deepcopy((records, motions))
            changed_motions[slot]['generation'] += 10
            if slot:
                changed_records[f'0:{slot - 1}']['generation'] += 10
            self.assertFalse(plan.matches(changed_records, changed_motions))
        for slot in (1, 2, 3):
            changed_records, changed_motions = copy.deepcopy((records, motions))
            del changed_records[f'0:{slot - 1}']; del changed_motions[slot]
            self.assertFalse(plan.matches(changed_records, changed_motions))
        for r, m in ((None, motions), (records, None), (records, {}), ({'bad': {}}, motions)):
            self.assertFalse(plan.matches(r, m))
        records['1:19'] = None
        motions[0]['cell'] = [200, 200]
        self.assertTrue(plan.matches(records, motions), 'position is not arrival proof')

    def test_inputs_and_public_are_independent_and_plan_frozen(self):
        _, records, motions, actors = fixture((0, 2))
        records['0:0']['private_tail'] = 'private-synthetic'
        plan = build_subset_move_plan(records, motions, actors)
        expected, payloads = copy.deepcopy(plan.public()), plan.payloads
        public = plan.public()
        public['actors'][0]['target'][0] = 99
        public['actors'][1].clear(); public['actors'].clear()
        actors[0]['target'][0] = 99; actors.clear(); records.clear(); motions.clear()
        self.assertEqual(plan.public(), expected)
        self.assertEqual(plan.payloads, payloads)
        self.assertNotIn('private', repr(dataclasses.asdict(plan)))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            plan.payloads = ()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            plan._plans[0].payload = b''
        with self.assertRaises(TypeError):
            plan.payloads[0] = b''
        with self.assertRaises(TypeError):
            plan._plans[0]._actor[2][0] = 2

    def test_full_roster_subset_does_not_change_all_or_single_protocol(self):
        _, records, motions, actors = fixture((0, 1, 2))
        before = build_owner_move_plan(records, motions, actors)
        subset = build_subset_move_plan(records, motions, actors)
        self.assertEqual(before.payload, bytes.fromhex('72 0a 14 1f 29 34 3e 49 53'))
        self.assertEqual(build_owner_move_plan(records, motions, actors), before)
        self.assertEqual(subset.payloads, tuple(build_selected_move_plan(records, motions, a).payload for a in actors))
        self.assertTrue(all(p[0] in (0x73, 0x74) for p in subset.payloads))


if __name__ == '__main__':
    unittest.main()
