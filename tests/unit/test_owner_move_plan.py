"""Synthetic, offline 72 vectors; not real-server acceptance evidence."""
import _paths
import copy
import dataclasses
import struct
import unittest

from owner_move_plan import OwnerMovePlan, build_owner_move_plan
from pet_lifecycle import PetLifecycle
from protocol import movement


TARGETS = ([10, 20], [31, 41], [52, 62], [73, 83])


def packet(storage, slot, variant=0):
    record = bytearray(120)
    record[:2] = bytes((storage, slot))
    struct.pack_into('<H', record, 2, 419)
    record[30] = variant
    record[61] = 5
    record[101] = 3
    return b'\x67' + record


def fixture(active=(), variants=None):
    lifecycle = PetLifecycle(9)
    for sequence, slot in enumerate(active, 1):
        lifecycle.apply(packet(0, slot, (variants or {}).get(slot, 0)), 9, sequence)
    records = lifecycle.snapshot()['records']
    motions = {0: {'generation': 0, 'cell': [1, 2]}}
    actors = [{'slot': 0, 'generation': 0, 'target': list(TARGETS[0])}]
    for slot in active:
        generation = records[f'0:{slot}']['generation']
        motions[slot + 1] = {'generation': generation, 'cell': [3, 4]}
        if (variants or {}).get(slot, 0) == 0:
            actors.append({'slot': slot + 1, 'generation': generation,
                           'target': list(TARGETS[slot + 1])})
    return lifecycle, records, motions, actors


class OwnerMovePlanTests(unittest.TestCase):
    def assert_invalid(self, records, motions, actors):
        before = copy.deepcopy((records, motions, actors))
        with self.assertRaises(ValueError):
            build_owner_move_plan(records, motions, actors)
        self.assertEqual((records, motions, actors), before)

    def test_all_eight_occupancy_sets_have_independent_wire_vectors(self):
        # Literal byte expectations, not a second copy of roster serialization.
        vectors = {
            (): '72 0a 14',
            (0,): '72 0a 14 1f 29',
            (1,): '72 0a 14 34 3e',
            (2,): '72 0a 14 49 53',
            (0, 1): '72 0a 14 1f 29 34 3e',
            (0, 2): '72 0a 14 1f 29 49 53',
            (1, 2): '72 0a 14 34 3e 49 53',
            (0, 1, 2): '72 0a 14 1f 29 34 3e 49 53',
        }
        for active, expected in vectors.items():
            with self.subTest(active=active):
                _, records, motions, actors = fixture(active)
                before = copy.deepcopy((records, motions, actors))
                plan = build_owner_move_plan(records, motions, actors[::-1])
                self.assertIsInstance(plan, OwnerMovePlan)
                self.assertEqual(plan.payload, bytes.fromhex(expected))
                self.assertEqual(plan.payload, movement([actor['target'] for actor in actors]))
                self.assertEqual(plan.public(), {'actors': actors})
                self.assertTrue(plan.matches(records, motions))
                self.assertEqual((records, motions, actors), before)

    def test_state_one_skips_exact_slot_without_reassigning_later_target(self):
        for disabled, expected in (
                (0, '72 0a 14 34 3e 49 53'),
                (1, '72 0a 14 1f 29 49 53'),
                (2, '72 0a 14 1f 29 34 3e')):
            with self.subTest(disabled=disabled):
                _, records, motions, actors = fixture((0, 1, 2), {disabled: 1})
                plan = build_owner_move_plan(records, motions, actors)
                self.assertEqual(plan.payload, bytes.fromhex(expected))
                self.assertEqual(plan.payload, movement([a['target'] for a in actors]))
                del motions[disabled + 1]
                self.assertTrue(plan.matches(records, motions))
                self.assertEqual(build_owner_move_plan(records, motions, actors), plan)
        _, records, motions, actors = fixture((0, 1, 2), {0: 1, 1: 1, 2: 1})
        self.assertEqual(build_owner_move_plan(records, motions, actors).payload,
                         b'\x72\x0a\x14')

    def test_hp_and_effects_do_not_remove_consuming_pets(self):
        _, records, motions, actors = fixture((0, 2))
        records['0:0']['projection']['view'].update(hp=0, effect=4, effects=[4])
        motions[3].update(hp=0, effect=4, effects=[4])
        self.assertEqual(build_owner_move_plan(records, motions, actors).payload,
                         bytes.fromhex('72 0a 14 1f 29 49 53'))

    def test_unknown_variant_never_defaults_to_skipping(self):
        for variant in (2, 255, -1, True, False, 0.0, '0', None):
            _, records, motions, actors = fixture((2,))
            plan = build_owner_move_plan(records, motions, actors)
            records['0:2']['projection']['view']['variant'] = variant
            self.assert_invalid(records, motions, actors)
            self.assertFalse(plan.matches(records, motions))

    def test_state_changes_invalidate_participation(self):
        _, records, motions, actors = fixture((0, 2), {0: 1})
        plan = build_owner_move_plan(records, motions, actors)
        records['0:0']['projection']['view']['variant'] = 0
        self.assertFalse(plan.matches(records, motions))
        records['0:0']['projection']['view']['variant'] = 1
        records['0:2']['projection']['view']['variant'] = 1
        self.assertFalse(plan.matches(records, motions))

    def test_skipped_pet_cannot_be_in_explicit_targets(self):
        _, records, motions, actors = fixture((2,), {2: 1})
        actors.append({'slot': 3, 'generation': motions[3]['generation'],
                       'target': [73, 83]})
        self.assert_invalid(records, motions, actors)

    def test_large_local_generations_never_enter_wire_bytes(self):
        _, records, motions, actors = fixture((2,))
        generation = 2 ** 100
        records['0:2']['generation'] = generation
        motions[3]['generation'] = generation
        actors[1]['generation'] = generation
        plan = build_owner_move_plan(records, motions, actors)
        self.assertEqual(plan.payload, bytes.fromhex('72 0a 14 49 53'))
        self.assertEqual(plan.public()['actors'][1]['generation'], generation)

    def test_full_67_replacement_and_53_removal_invalidate_old_plan(self):
        lifecycle, records, motions, actors = fixture((2,))
        plan = build_owner_move_plan(records, motions, actors)
        lifecycle.apply(packet(0, 2), 9, 2)  # Identical bytes, new local identity.
        replaced = lifecycle.snapshot()['records']
        self.assertFalse(plan.matches(replaced, motions))
        motions[3]['generation'] = replaced['0:2']['generation']
        self.assertFalse(plan.matches(replaced, motions))
        lifecycle.apply(b'\x53\x02', 9, 3)
        removed = lifecycle.snapshot()['records']
        self.assertFalse(plan.matches(removed, motions))
        del motions[3]
        self.assertFalse(plan.matches(removed, motions))

    def test_same_slot_summon_after_recall_does_not_restore_old_plan(self):
        lifecycle, records, motions, actors = fixture((2,))
        plan = build_owner_move_plan(records, motions, actors)
        lifecycle.apply(b'\x53\x02', 9, 2)
        lifecycle.apply(struct.pack('<BBB3I', 0x8e, 2, 19, 0, 0, 0), 9, 3)
        lifecycle.apply(struct.pack('<BBB3I', 0x8f, 19, 2, 0, 0, 0), 9, 4)
        records = lifecycle.snapshot()['records']
        motions[3]['generation'] = records['0:2']['generation']
        self.assertFalse(plan.matches(records, motions))

    def test_stats_and_pocket_changes_do_not_invalidate(self):
        lifecycle, records, motions, actors = fixture((2,))
        plan = build_owner_move_plan(records, motions, actors)
        lifecycle.apply(struct.pack('<BBBH', 0xbd, 2, 10, 0), 9, 2)
        lifecycle.apply(packet(1, 19, 255), 9, 3)
        self.assertTrue(plan.matches(lifecycle.snapshot()['records'], motions))
        lifecycle.apply(packet(1, 19, 1), 9, 4)
        self.assertTrue(plan.matches(lifecycle.snapshot()['records'], motions))
        lifecycle.apply(b'\x91\x13', 9, 5)
        self.assertTrue(plan.matches(lifecycle.snapshot()['records'], motions))
        records['1:0'] = None  # Pocket values are deliberately outside the plan.
        self.assertTrue(plan.matches(records, motions))
        motions[0]['cell'] = [99, 100]
        self.assertTrue(plan.matches(records, motions))

    def test_skipped_pet_replacement_with_consistent_motion_is_irrelevant(self):
        _, records, motions, actors = fixture((0, 2), {0: 1})
        plan = build_owner_move_plan(records, motions, actors)
        records['0:0']['generation'] = 700
        self.assertFalse(plan.matches(records, motions))
        motions[1]['generation'] = 700
        self.assertTrue(plan.matches(records, motions))

    def test_player_generation_is_also_guarded(self):
        _, records, motions, actors = fixture()
        plan = build_owner_move_plan(records, motions, actors)
        motions[0]['generation'] += 1
        self.assertFalse(plan.matches(records, motions))
        self.assert_invalid(records, motions, actors)

    def test_public_copy_and_inputs_cannot_mutate_plan(self):
        _, records, motions, actors = fixture((2,))
        plan = build_owner_move_plan(records, motions, actors)
        expected = copy.deepcopy(plan.public())
        public = plan.public()
        public['actors'][1]['target'][0] = 255
        public['actors'][0]['generation'] = 999
        public['actors'].clear()
        actors[1]['target'][1] = 254
        actors.clear()
        records.clear()
        motions.clear()
        self.assertEqual(plan.public(), expected)
        self.assertEqual(plan.payload, bytes.fromhex('72 0a 14 49 53'))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            plan.payload = b'\x72'
        with self.assertRaises(TypeError):
            plan._actors[0][2][0] = 20

    def test_coordinates_accept_u8_edges(self):
        _, records, motions, actors = fixture((2,))
        actors[0]['target'] = [0, 255]
        actors[1]['target'] = [255, 0]
        self.assertEqual(build_owner_move_plan(records, motions, actors).payload,
                         bytes.fromhex('72 00 ff ff 00'))

    def test_actor_list_requires_exact_members_and_fields(self):
        _, records, motions, actors = fixture((2,))
        cases = [None, {}, tuple(actors), [], actors[1:], actors[:1],
                 actors + [actors[0]], actors + [{'slot': 1, 'generation': 1,
                                                'target': [1, 2]}]]
        for field in ('slot', 'generation', 'target'):
            changed = copy.deepcopy(actors)
            del changed[1][field]
            cases.append(changed)
        changed = copy.deepcopy(actors)
        changed[1]['extra'] = 1
        cases.extend([changed, actors[:1] + [None]])
        for case in cases:
            with self.subTest(case=case):
                self.assert_invalid(records, motions, case)

    def test_actor_scalar_types_and_target_shape_are_strict(self):
        class IntSubclass(int):
            pass
        invalid = [True, False, 1.0, '1', None, [], {}, IntSubclass(1)]
        for field, values in (
                ('slot', invalid + [-1, 4]),
                ('generation', invalid + [-1, 0, 999]),
                ('target', [None, '12', (1, 2), [], [1], [1, 2, 3]])):
            for value in values:
                _, records, motions, actors = fixture((2,))
                actors[1][field] = value
                self.assert_invalid(records, motions, actors)
        for value in invalid + [-1, 256]:
            for index in (0, 1):
                _, records, motions, actors = fixture((2,))
                actors[1]['target'][index] = value
                self.assert_invalid(records, motions, actors)

    def test_active_record_fields_and_address_are_validated(self):
        for field, values in (
                ('storage', [True, 0.0, '0', None, -1, 1]),
                ('slot', [True, 2.0, '2', None, -1, 0, 3])):
            for value in values:
                _, records, motions, actors = fixture((2,))
                plan = build_owner_move_plan(records, motions, actors)
                records['0:2']['projection']['view'][field] = value
                self.assert_invalid(records, motions, actors)
                self.assertFalse(plan.matches(records, motions))
        for generation in (True, False, 1.0, '1', None, 0, -1):
            _, records, motions, actors = fixture((2,))
            records['0:2']['generation'] = generation
            self.assert_invalid(records, motions, actors)
        for record in (None, [], {}, {'generation': 1},
                       {'generation': 1, 'projection': None},
                       {'generation': 1, 'projection': {'view': []}}):
            _, records, motions, actors = fixture((2,))
            plan = build_owner_move_plan(records, motions, actors)
            records['0:2'] = record
            self.assert_invalid(records, motions, actors)
            self.assertFalse(plan.matches(records, motions))

    def test_bad_record_keys_and_container_types_fail_closed(self):
        _, records, motions, actors = fixture()
        plan = build_owner_move_plan(records, motions, actors)
        for key in (0, True, None, '0:3', '0:02', '1:20', '2:0', 'retired'):
            bad = {key: {}}
            self.assert_invalid(bad, motions, actors)
            self.assertFalse(plan.matches(bad, motions))
        for value in (None, [], (), 'records'):
            self.assert_invalid(value, motions, actors)
            self.assert_invalid(records, value, actors)
            self.assertFalse(plan.matches(value, motions))
            self.assertFalse(plan.matches(records, value))

    def test_missing_dangling_and_mismatched_motions_fail_closed(self):
        _, records, motions, actors = fixture((2,))
        plan = build_owner_move_plan(records, motions, actors)
        cases = [{}, {0: motions[0]}, {3: motions[3]},
                 {**motions, 1: {'generation': 1}},
                 {**motions, 3: {'generation': 99}},
                 {**motions, 3: None}, {**motions, 3: {}}]
        for case in cases:
            self.assert_invalid(records, case, actors)
            self.assertFalse(plan.matches(records, case))
        for generation in (True, False, 0.0, '0', None, -1):
            for slot in (0, 3):
                bad = copy.deepcopy(motions)
                bad[slot]['generation'] = generation
                self.assert_invalid(records, bad, actors)
                self.assertFalse(plan.matches(records, bad))
        for key in (True, False, 0.0, '0', -1, 4, None):
            bad = {key: {'generation': 0}, 3: motions[3]}
            self.assert_invalid(records, bad, actors)
            self.assertFalse(plan.matches(records, bad))


if __name__ == '__main__':
    unittest.main()
