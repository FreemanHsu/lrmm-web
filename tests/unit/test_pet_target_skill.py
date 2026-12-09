"""Synthetic T900 offline vectors, not real accounts or cast evidence."""
import _paths
import copy
import itertools
import struct
import unittest

from pet_target_skill import PetTargetCast, pet_target_request, profile
from skill_cast import skill_alarm


SAFE = 2 ** 53 - 1


def caster(**changes):
    return dict(slot=0, generation=3, resource=269, level=16) | changes


def target(**changes):
    return dict(kind=4, id=37, generation=5, resource=100) | changes


def intent(**changes):
    return PetTargetCast(**(dict(request_id='pet20-1', caster=caster(),
        target=target(), before_mp=30, barrier=10) | changes))


def alarm(result=1, **changes):
    return dict(caster_kind=0, target_kind=4, target_id=37,
                skill=20, raw_result=result) | changes


class PetTargetContractTests(unittest.TestCase):
    def test_bounded_profile_and_isolation(self):
        for slot, resource in itertools.product(range(3), (269, 208)):
            actor = caster(slot=slot, resource=resource, generation=SAFE)
            expected = dict(profile_id='own-pet20-level2-v1', skill=20, level=2,
                resource=resource, pet_generation=SAFE, pet_level=16,
                mp_cost=10, max_distance=8, cooldown_ms=5000, target='monster')
            self.assertEqual(profile(actor), expected)
            result = profile(actor)
            result['mp_cost'] = 0
            self.assertEqual(profile(actor), expected)
            actor['generation'] = 1
            self.assertEqual(result['pet_generation'], SAFE)

    def test_caster_strict_shape_values_and_bool(self):
        invalid = [None, [], {}, caster(extra=1)]
        for key, bad in {'slot': (-1, 3, True, 0.0),
                         'generation': (0, SAFE + 1, True, 3.0),
                         'resource': (0, 341, True, 269.0),
                         'level': (15, 17, True, 16.0)}.items():
            invalid += [caster(**{key: value}) for value in bad]
            invalid += [{k: v for k, v in caster().items() if k != key}]
        for actor in invalid:
            with self.subTest(actor=actor):
                self.assertIsNone(profile(actor))
                with self.assertRaises(ValueError):
                    intent(caster=actor)

    def test_fixed_11_byte_vectors_all_slots_and_id_boundaries(self):
        for slot, entity in itertools.product(range(3), (0, 37, 255, 256, 1023)):
            self.assertEqual(pet_target_request(slot, entity),
                bytes((0x98, slot, 0x14, 4)) + entity.to_bytes(2, 'little') + b'\0' * 5)
            self.assertEqual(len(pet_target_request(slot, entity)), 11)
        self.assertEqual(pet_target_request(0, 37).hex(), '9800140425000000000000')
        for slot in (-1, 3, True, False, 0.0, '0', None):
            with self.assertRaises(ValueError):
                pet_target_request(slot, 37)
        for entity in (-1, 1024, True, False, 37.0, '37', None):
            with self.assertRaises(ValueError):
                pet_target_request(0, entity)

    def test_constructor_target_numeric_and_request_bounds(self):
        invalid_targets = [None, [], {}, target(extra=1)]
        for key, bad in {'kind': (0, 3, 5, True, 4.0),
                         'id': (-1, 1024, True, 37.0),
                         'generation': (0, SAFE + 1, True, 5.0),
                         'resource': (0, 65536, True, 100.0)}.items():
            invalid_targets += [target(**{key: value}) for value in bad]
            invalid_targets += [{k: v for k, v in target().items() if k != key}]
        for obj in invalid_targets:
            with self.assertRaises(ValueError):
                intent(target=obj)
        for key, bad in {
                'before_mp': (9, 65536, True, 30.0, None),
                'barrier': (-1, SAFE + 1, True, 10.0, None),
                'request_id': ('', 'a' * 81, '含身份', 'a b', {}, b'abc')}.items():
            for value in bad:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    intent(**{key: value})
        for mp, entity, resource in itertools.product((10, 65535), (0, 1023), (1, 65535)):
            use = intent(before_mp=mp, barrier=SAFE,
                         target=target(id=entity, resource=resource, generation=SAFE))
            self.assertEqual(use.public()['expected']['mp'], mp)

    def test_exact_public_allowlist_and_deep_clones(self):
        actor, obj = caster(), target()
        use = intent(caster=actor, target=obj)
        expected = dict(kind='pet_target', request_id='pet20-1', skill=20, level=2,
                        caster=caster(), target=target(), expected=dict(mp=30, cost=10),
                        status='pending', mp_observed=False, result_observed=False,
                        raw_result=None)
        actor['slot'] = 1
        obj['id'] = 38
        self.assertEqual(use.public(), expected)
        exposed = use.public()
        exposed['caster']['generation'] = 99
        exposed['target']['generation'] = 99
        exposed['expected']['mp'] = 0
        exposed['status'] = 'confirmed'
        self.assertEqual(use.public(), expected)


class PetTargetEvidenceTests(unittest.TestCase):
    def test_result_and_mp_both_orders_all_slots_with_parser(self):
        for slot, result, order in itertools.product(range(3), (1, 14), (('mp', 'alarm'), ('alarm', 'mp'))):
            use = intent(caster=caster(slot=slot))
            packet = struct.pack('<BHBHH', 0x99, slot << 13 | 4 << 10 | 37,
                                 result, 20, 65535)
            parsed = skill_alarm(packet)
            expected = 'confirmed' if result == 1 else 'resisted'
            for i, name in enumerate(order):
                got = (use.observe_stats(slot, {11: 20}, 11 + i) if name == 'mp'
                       else use.observe_alarm(parsed, 11 + i))
                self.assertEqual(got, expected if i else None)
            public = use.public()
            self.assertTrue(public['mp_observed'])
            self.assertTrue(public['result_observed'])
            self.assertEqual(public['raw_result'], result)
            self.assertNotIn('damage', public)
            self.assertNotIn('value', public)

    def test_no_single_evidence_channel_confirms(self):
        for channel in ('mp', 'alarm', 'resist', 'none'):
            use = intent()
            if channel == 'mp':
                use.observe_stats(0, {11: 20}, 11)
            elif channel != 'none':
                use.observe_alarm(alarm(14 if channel == 'resist' else 1), 11)
            self.assertEqual(use.public()['status'], 'pending')
            self.assertEqual(use.finish(), 'unconfirmed')

    def test_adjacent_mp_natural_recovery_and_other_stats(self):
        use = intent()
        use.observe_stats(0, {11: 31}, 11)
        use.observe_stats(0, {10: 1}, 12)
        use.observe_stats(0, {}, 13)
        use.observe_stats(0, {11: 21}, 14)
        use.observe_stats(0, {11: 22}, 15)
        self.assertTrue(use.public()['mp_observed'])
        self.assertEqual(use.observe_alarm(alarm(), 16), 'confirmed')
        use = intent()
        use.observe_stats(0, {11: 31}, 11)
        use.observe_stats(0, {11: 20}, 12)  # -11 is not the required adjacent debit.
        use.observe_alarm(alarm(), 13)
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.finish(), 'unconfirmed')
        for mp in (10, 65535):
            use = intent(before_mp=mp)
            use.observe_stats(0, dict.fromkeys(range(14), 65535) | {11: mp - 10}, 11)
            self.assertEqual(use.observe_alarm(alarm(), 12), 'confirmed')

    def test_owner_and_other_pets_never_supply_or_change_mp_baseline(self):
        use = intent()
        for seq, slot in enumerate((1, 2, 3), 11):
            use.observe_stats(slot, {11: 20}, seq)
        use.observe_alarm(alarm(), 14)
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.observe_stats(0, {11: 20}, 15), 'confirmed')

    def test_valid_unrelated_alarms_advance_watermark_without_attribution(self):
        for changes in ({'caster_kind': 1}, {'caster_kind': 3}, {'skill': 19},
                        {'target_kind': 3}, {'target_id': 38}):
            use = intent()
            for seq, result in enumerate((0, 1, 2, 14, 255), 11):
                self.assertIsNone(use.observe_alarm(alarm(result, **changes), seq))
            self.assertEqual(use.public(), intent().public())
            self.assertIsNone(use.observe_stats(0, {11: 20}, 15))
            self.assertFalse(use.public()['mp_observed'])
            use.observe_stats(0, {11: 20}, 16)
            self.assertEqual(use.observe_alarm(alarm(), 17), 'confirmed')

    def test_failure_rejection_and_all_unknown_results(self):
        for result, mp_first in itertools.product(range(256), (False, True)):
            if result in (1, 14):
                continue
            use = intent()
            if mp_first:
                use.observe_stats(0, {11: 20}, 11)
            expected = ('unconfirmed' if mp_first else 'failed' if result == 0
                        else 'rejected' if result in (2, 4, 6, 9) else 'unconfirmed')
            self.assertEqual(use.observe_alarm(alarm(result), 12), expected)
            self.assertEqual(use.public()['raw_result'], result)
            self.assertTrue(use.public()['result_observed'])

    def test_duplicates_and_conflicting_results_keep_first_raw(self):
        for first in (1, 14):
            use = intent()
            use.observe_alarm(alarm(first), 11)
            use.observe_alarm(alarm(first), 12)
            self.assertEqual(use.public()['status'], 'pending')
            self.assertEqual(use.public()['raw_result'], first)
            self.assertEqual(use.observe_stats(0, {11: 20}, 13),
                             'confirmed' if first == 1 else 'resisted')
            for second in range(256):
                if second == first:
                    continue
                use = intent()
                use.observe_alarm(alarm(first), 11)
                self.assertEqual(use.observe_alarm(alarm(second), 12), 'unconfirmed')
                self.assertEqual(use.public()['raw_result'], first)

    def test_one_watermark_stale_and_duplicate_cannot_backfill(self):
        use = intent()
        for seq in (0, 9, 10):
            use.observe_stats(None, None, seq)
            use.observe_alarm(None, seq)
        use.observe_stats(3, {11: 20}, 12)
        use.observe_stats(0, {11: 20}, 12)
        use.observe_alarm(alarm(), 11)
        self.assertEqual(use.public(), intent().public())
        use.observe_alarm(alarm(), 13)
        use.observe_stats(0, {11: 20}, 13)
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.observe_stats(0, {11: 20}, 14), 'confirmed')

    def test_fresh_malformed_stats_atomic_including_valid_mp_prefix(self):
        invalid = [None, [], {'11': 20}, {True: 0}, {-1: 0}, {14: 0},
                   {11: True}, {11: -1}, {11: 65536}, {11: 20.0},
                   {11: 20, 10: None}]
        calls = [(0, values) for values in invalid]
        calls += [(slot, {11: 20}) for slot in (-1, 4, True, None, 0.0)]
        for slot, values in calls:
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_stats(slot, values, 11)
            self.assertEqual(use.public(), intent().public())
            use.observe_stats(0, {11: 20}, 11)
            self.assertEqual(use.observe_alarm(alarm(), 12), 'confirmed')

    def test_fresh_malformed_alarms_are_atomic_strict_five_fields(self):
        invalid = [None, [], {}, alarm(value=0), alarm(damage=1)]
        for key, bad in {'caster_kind': (-1, 4, True, 0.0),
                         'target_kind': (-1, 5, True, 4.0),
                         'target_id': (-1, 1024, True, 37.0),
                         'skill': (0, 32, True, 20.0),
                         'raw_result': (-1, 256, True, 1.0)}.items():
            invalid += [alarm(**{key: value}) for value in bad]
            invalid += [{k: v for k, v in alarm().items() if k != key}]
        for parsed in invalid:
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_alarm(parsed, 11)
            self.assertEqual(use.public(), intent().public())
            use.observe_alarm(alarm(), 11)
            self.assertEqual(use.observe_stats(0, {11: 20}, 12), 'confirmed')

    def test_sequence_types_and_safe_bounds(self):
        for seq in (-1, True, 11.0, '11', None, SAFE + 1):
            use = intent()
            for call in (lambda: use.observe_stats(0, {11: 20}, seq),
                         lambda: use.observe_alarm(alarm(), seq)):
                with self.assertRaises(ValueError):
                    call()
                self.assertEqual(use.public(), intent().public())
        use = intent(barrier=SAFE - 2)
        use.observe_stats(0, {11: 20}, SAFE - 1)
        self.assertEqual(use.observe_alarm(alarm(), SAFE), 'confirmed')

    def test_all_terminal_states_freeze_even_on_malformed_late_input(self):
        for state in ('confirmed', 'resisted', 'failed', 'rejected', 'unconfirmed'):
            use = intent()
            if state in ('confirmed', 'resisted'):
                use.observe_stats(0, {11: 20}, 11)
                use.observe_alarm(alarm(1 if state == 'confirmed' else 14), 12)
            elif state in ('failed', 'rejected'):
                use.observe_alarm(alarm(0 if state == 'failed' else 2), 11)
            else:
                use.finish()
            before = use.public()
            for call in (lambda: use.observe_stats(None, None, None),
                         lambda: use.observe_alarm(None, None),
                         lambda: use.observe_stats(0, {11: 20}, 99),
                         lambda: use.observe_alarm(alarm(), 100), use.finish):
                self.assertEqual(call(), state)
                self.assertEqual(use.public(), before)

    def test_observations_are_not_retained_mutable_references(self):
        use = intent()
        parsed, stats = alarm(), {11: 20}
        before = copy.deepcopy((parsed, stats))
        use.observe_alarm(parsed, 11)
        parsed['raw_result'] = 2
        self.assertEqual(use.public()['raw_result'], 1)
        parsed['raw_result'] = 1
        use.observe_stats(0, stats, 12)
        self.assertEqual((parsed, stats), before)
        stats[11] = 30
        self.assertEqual(use.public()['status'], 'confirmed')


if __name__ == '__main__':
    unittest.main()
