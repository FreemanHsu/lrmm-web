"""Synthetic offline 73/74 vectors, not real-server acceptance evidence."""
import _paths
import copy
import dataclasses
import unittest

from owner_move_plan import build_owner_move_plan
from protocol import movement
from selected_move_plan import SelectedMovePlan, build_selected_move_plan
from test_owner_move_plan import fixture, packet


class SelectedMovePlanTests(unittest.TestCase):
    def assert_invalid(self, records, motions, actor):
        before = copy.deepcopy((records, motions, actor))
        with self.assertRaises(ValueError):
            build_selected_move_plan(records, motions, actor)
        self.assertEqual((records, motions, actor), before)

    def test_exact_owner_and_all_pet_wire_vectors_in_every_occupancy(self):
        vectors = {0: '73 0a 14', 1: '74 00 1f 29',
                   2: '74 01 34 3e', 3: '74 02 49 53'}
        for active in ((), (0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2)):
            _, records, motions, actors = fixture(active)
            before = copy.deepcopy((records, motions, actors))
            for actor in actors:
                with self.subTest(active=active, slot=actor['slot']):
                    plan = build_selected_move_plan(records, motions, actor)
                    self.assertIsInstance(plan, SelectedMovePlan)
                    self.assertEqual(plan.payload, bytes.fromhex(vectors[actor['slot']]))
                    self.assertEqual(len(plan.payload), 3 if actor['slot'] == 0 else 4)
                    self.assertEqual(plan.public(), {'actors': [actor]})
                    self.assertTrue(plan.matches(records, motions))
            self.assertEqual((records, motions, actors), before)

    def test_empty_and_variant_one_slots_cannot_be_selected(self):
        for active, variants in (((), {}), ((0, 1, 2), {0: 1, 1: 1, 2: 1})):
            _, records, motions, actors = fixture(active, variants)
            for slot in (1, 2, 3):
                generation = motions.get(slot, {}).get('generation', 1)
                self.assert_invalid(records, motions, {
                    'slot': slot, 'generation': generation, 'target': [10, 20]})
            self.assertEqual(build_selected_move_plan(records, motions, actors[0]).payload,
                             bytes.fromhex('73 0a 14'))

    def test_variant_one_does_not_renumber_sparse_pet(self):
        _, records, motions, actors = fixture((0, 2), {0: 1})
        plan = build_selected_move_plan(records, motions, actors[1])
        self.assertEqual(plan.payload, bytes.fromhex('74 02 49 53'))
        del motions[1]
        self.assertTrue(plan.matches(records, motions))

    def test_unknown_variant_fails_even_on_unselected_pet(self):
        for variant in (2, 255, -1, True, False, 0.0, '0', None):
            _, records, motions, actors = fixture((0, 2))
            plans = [build_selected_move_plan(records, motions, actor) for actor in actors]
            records['0:0']['projection']['view']['variant'] = variant
            for actor, plan in zip(actors, plans):
                self.assert_invalid(records, motions, actor)
                self.assertFalse(plan.matches(records, motions))

    def test_hp_mp_and_effects_do_not_infer_variant_or_arrival(self):
        _, records, motions, actors = fixture((2,))
        plan = build_selected_move_plan(records, motions, actors[1])
        records['0:2']['projection']['view'].update(hp=0, mp=0, effects=[4])
        motions[3].update(hp=0, mp=0, cell=[73, 83], target=[73, 83], deadline=0)
        self.assertTrue(plan.matches(records, motions))
        self.assertEqual(build_selected_move_plan(records, motions, actors[1]), plan)

    def test_u8_edges_and_large_generation_are_not_truncated(self):
        _, records, motions, actors = fixture((2,))
        generation = 2 ** 100
        records['0:2']['generation'] = generation
        motions[3]['generation'] = generation
        actors[1].update(generation=generation, target=[255, 0])
        actors[0]['target'] = [0, 255]
        self.assertEqual(build_selected_move_plan(records, motions, actors[0]).payload,
                         bytes.fromhex('73 00 ff'))
        plan = build_selected_move_plan(records, motions, actors[1])
        self.assertEqual(plan.payload, bytes.fromhex('74 02 ff 00'))
        self.assertEqual(plan.public()['actors'][0]['generation'], generation)

    def test_exact_single_actor_fields_reject_multi_actor_and_duplicates(self):
        _, records, motions, actors = fixture((2,))
        actor = actors[1]
        cases = [None, {}, [], [actor], [actor, actor], actors, tuple(actor.items()),
                 {'actors': [actor]}, {**actor, 'extra': 1}]
        for field in actor:
            cases.append({key: value for key, value in actor.items() if key != field})
        for case in cases:
            with self.subTest(case=case):
                self.assert_invalid(records, motions, case)

    def test_strict_actor_scalars_and_target_shape(self):
        class IntSubclass(int):
            pass

        class ListSubclass(list):
            pass

        invalid = [True, False, 1.0, '1', None, [], {}, IntSubclass(1)]
        for field, values in (
                ('slot', invalid + [-1, 4]),
                ('generation', invalid + [-1, 0, 999]),
                ('target', [None, '12', (1, 2), [], [1], [1, 2, 3], ListSubclass([1, 2])])):
            for value in values:
                _, records, motions, actors = fixture((2,))
                actors[1][field] = value
                self.assert_invalid(records, motions, actors[1])
        for value in invalid + [-1, 256]:
            for index in (0, 1):
                _, records, motions, actors = fixture((2,))
                actors[1]['target'][index] = value
                self.assert_invalid(records, motions, actors[1])

    def test_selected_and_unselected_replacement_invalidate_all_plans(self):
        for replaced_slot in (0, 2):
            lifecycle, records, motions, actors = fixture((0, 2))
            plans = [build_selected_move_plan(records, motions, actor) for actor in actors]
            lifecycle.apply(packet(0, replaced_slot), 9, 3)
            records = lifecycle.snapshot()['records']
            for plan in plans:
                self.assertFalse(plan.matches(records, motions))
            motions[replaced_slot + 1]['generation'] = records[f'0:{replaced_slot}']['generation']
            for plan in plans:
                self.assertFalse(plan.matches(records, motions))

    def test_same_slot_removal_and_reuse_do_not_restore_plan(self):
        lifecycle, records, motions, actors = fixture((2,))
        plan = build_selected_move_plan(records, motions, actors[1])
        lifecycle.apply(b'\x53\x02', 9, 2)
        records = lifecycle.snapshot()['records']
        del motions[3]
        self.assertFalse(plan.matches(records, motions))
        lifecycle.apply(packet(0, 2), 9, 3)
        records = lifecycle.snapshot()['records']
        motions[3] = {'generation': records['0:2']['generation']}
        self.assertFalse(plan.matches(records, motions))
        self.assert_invalid(records, motions, actors[1])

    def test_owner_generation_is_guarded_for_pet_selection(self):
        _, records, motions, actors = fixture((2,))
        plan = build_selected_move_plan(records, motions, actors[1])
        motions[0]['generation'] += 1
        self.assertFalse(plan.matches(records, motions))

    def test_roster_add_remove_and_variant_changes_invalidate(self):
        for change in ('add', 'remove', 'variant'):
            lifecycle, records, motions, actors = fixture((2,))
            plans = [build_selected_move_plan(records, motions, actor) for actor in actors]
            if change == 'add':
                lifecycle.apply(packet(0, 0), 9, 2)
                records = lifecycle.snapshot()['records']
                motions[1] = {'generation': records['0:0']['generation']}
            elif change == 'remove':
                del records['0:2']
                del motions[3]
            else:
                records['0:2']['projection']['view']['variant'] = 1
            for plan in plans:
                self.assertFalse(plan.matches(records, motions))

    def test_excluded_variant_one_replacement_preserves_effective_roster(self):
        _, records, motions, actors = fixture((0, 2), {0: 1})
        plan = build_selected_move_plan(records, motions, actors[1])
        records['0:0']['generation'] = 700
        self.assertFalse(plan.matches(records, motions))
        motions[1]['generation'] = 700
        self.assertTrue(plan.matches(records, motions))
        records['0:0']['projection']['view']['variant'] = 0
        self.assertFalse(plan.matches(records, motions))

    def test_entire_roster_validation_is_required_for_owner_selection(self):
        _, records, motions, actors = fixture((2,))
        actor = actors[0]
        plan = build_selected_move_plan(records, motions, actor)
        for record in (None, [], {}, {'generation': 1},
                       {'generation': 1, 'projection': None},
                       {'generation': 1, 'projection': {'view': []}}):
            bad = {**records, '0:2': record}
            self.assert_invalid(bad, motions, actor)
            self.assertFalse(plan.matches(bad, motions))
        for field, values in (
                ('storage', [True, 0.0, '0', None, -1, 1]),
                ('slot', [True, 2.0, '2', None, -1, 0, 3])):
            for value in values:
                bad = copy.deepcopy(records)
                bad['0:2']['projection']['view'][field] = value
                self.assert_invalid(bad, motions, actor)
                self.assertFalse(plan.matches(bad, motions))
        for generation in (True, False, 1.0, '1', None, 0, -1):
            bad = copy.deepcopy(records)
            bad['0:2']['generation'] = generation
            self.assert_invalid(bad, motions, actor)
            self.assertFalse(plan.matches(bad, motions))

    def test_bad_containers_keys_and_motion_identity_fail_closed(self):
        _, records, motions, actors = fixture((2,))
        actor = actors[1]
        plan = build_selected_move_plan(records, motions, actor)
        for value in (None, [], (), 'records'):
            self.assert_invalid(value, motions, actor)
            self.assert_invalid(records, value, actor)
            self.assertFalse(plan.matches(value, motions))
            self.assertFalse(plan.matches(records, value))
        for key in (0, True, None, '0:3', '0:02', '1:20', '2:0', 'retired'):
            bad = {**records, key: {}}
            self.assert_invalid(bad, motions, actor)
            self.assertFalse(plan.matches(bad, motions))
        cases = [{}, {0: motions[0]}, {3: motions[3]},
                 {**motions, 1: {'generation': 1}},
                 {**motions, 3: {'generation': 99}},
                 {**motions, 3: None}, {**motions, 3: {}}]
        for generation in (True, False, 0.0, '0', None, -1):
            for slot in (0, 3):
                cases.append({**motions, slot: {'generation': generation}})
        for key in (True, False, 0.0, '0', -1, 4, None):
            cases.append({key: {'generation': 0}, 3: motions[3]})
        for case in cases:
            self.assert_invalid(records, case, actor)
            self.assertFalse(plan.matches(records, case))

    def test_public_is_independent_and_plan_keeps_no_private_input(self):
        _, records, motions, actors = fixture((2,))
        records['0:2']['private_tail'] = 'synthetic-private-tail'
        motions[0]['private_tail'] = 'synthetic-owner-tail'
        actor = actors[1]
        plan = build_selected_move_plan(records, motions, actor)
        expected = copy.deepcopy(plan.public())
        public = plan.public()
        public['actors'][0]['target'][0] = 255
        public['actors'][0]['generation'] = 999
        public['actors'].clear()
        actor['target'][1] = 254
        actor.clear()
        records.clear()
        motions.clear()
        self.assertEqual(plan.public(), expected)
        self.assertEqual(plan.payload, bytes.fromhex('74 02 49 53'))
        self.assertNotIn('private', repr(dataclasses.asdict(plan)))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            plan.payload = b'\x73'
        with self.assertRaises(TypeError):
            plan._actor[2][0] = 20
        with self.assertRaises(TypeError):
            plan._roster[0][0] = 20

    def test_pocket_and_position_changes_do_not_claim_arrival(self):
        _, records, motions, actors = fixture((2,))
        plan = build_selected_move_plan(records, motions, actors[1])
        records['1:19'] = None
        motions[0]['cell'] = [99, 100]
        motions[3]['cell'] = list(actors[1]['target'])
        self.assertTrue(plan.matches(records, motions))

    def test_existing_72_body_is_unchanged(self):
        _, records, motions, actors = fixture((0, 2))
        owner_plan = build_owner_move_plan(records, motions, actors)
        for actor in actors:
            build_selected_move_plan(records, motions, actor)
        expected = bytes.fromhex('72 0a 14 1f 29 49 53')
        self.assertEqual(owner_plan.payload, expected)
        self.assertEqual(build_owner_move_plan(records, motions, actors).payload, expected)
        self.assertEqual(movement([actor['target'] for actor in actors]), expected)


if __name__ == '__main__':
    unittest.main()
