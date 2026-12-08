"""Synthetic offline T711 vectors; never real identities or account state."""
import _paths
import copy
import itertools
import struct
import unittest

from pet_heal_intent import PetHeal, pet_heal_request
from skill_cast import skill_alarm


def intent(**changes):
    args = dict(request_id='pet-heal-1', owner_entity=22, slot=0, generation=3,
                resource=269, before_mp=100, before_hp=5, max_hp=116, barrier=10)
    return PetHeal(**(args | changes))


def alarm(result=1, **changes):
    return dict(caster_kind=3, target_kind=0, target_id=22,
                skill=6, raw_result=result) | changes


def event(use, name, seq, slot=0, hp=116):
    if name == 'mp':
        return use.observe_owner_stats({11: 30}, seq)
    if name == 'hp':
        return use.observe_pet_stats(slot, 3, {10: hp}, seq)
    return use.observe_alarm(alarm(target_kind=slot), seq)


class PetHealCodecTests(unittest.TestCase):
    def test_exact_vectors_all_slots_owner_boundaries(self):
        for slot in range(3):
            for owner in (0, 1, 255, 256, 1023):
                identity = bytes.fromhex('7856341202')  # fabricated
                packet = pet_heal_request(owner, slot, identity)
                self.assertEqual(packet, bytes((0x98, 3, 6, slot))
                                 + owner.to_bytes(2, 'little') + identity)
                self.assertIs(type(packet), bytes)
                self.assertEqual(len(packet), 11)
                parsed = skill_alarm(struct.pack('<BHBHH', 0x99,
                    3 << 13 | slot << 10 | owner, 1, 6, 0))
                use = intent(owner_entity=owner, slot=slot)
                use.observe_owner_stats({11: 30}, 11)
                use.observe_pet_stats(slot, 3, {10: 116}, 12)
                self.assertEqual(use.observe_alarm(parsed, 13), 'confirmed')

    def test_strict_entity_and_slot(self):
        class IntSubclass(int):
            pass
        for owner in (-1, 1024, 65535, True, 22.0, '22', None, IntSubclass(22)):
            with self.subTest(owner=owner), self.assertRaises(ValueError):
                pet_heal_request(owner, 0, b'\0' * 5)
        for slot in (-1, 3, 255, True, 0.0, '0', None, IntSubclass(0)):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                pet_heal_request(22, slot, b'\0' * 5)

    def test_private_identity_exact_bytes_and_redacted_errors(self):
        class BytesSubclass(bytes):
            pass
        for identity in (None, True, 5, 'ABCDE', list(b'ABCDE'),
                         bytearray(b'ABCDE'), memoryview(b'ABCDE'),
                         BytesSubclass(b'ABCDE'), b'', b'ABCD', b'ABCDEF'):
            with self.assertRaisesRegex(ValueError,
                                        '^Invalid pet-heal identity type or length$'):
                pet_heal_request(22, 0, identity)
        for identity in (b'\0' * 5, b'\xff' * 5):
            self.assertEqual(pet_heal_request(22, 2, identity)[6:], identity)


class PetHealEvidenceTests(unittest.TestCase):
    def test_all_message_orders_slots_and_full_hp(self):
        for slot, before_hp, order in itertools.product(
                range(3), (5, 116), itertools.permutations(('hp', 'mp', 'alarm'))):
            with self.subTest(slot=slot, before_hp=before_hp, order=order):
                use = intent(slot=slot, before_hp=before_hp)
                for i, name in enumerate(order):
                    self.assertEqual(event(use, name, 11 + i, slot),
                                     'confirmed' if i == 2 else None)

    def test_every_partial_subset_stays_pending(self):
        for size in range(3):
            for order in itertools.permutations(('hp', 'mp', 'alarm'), size):
                use = intent()
                for i, name in enumerate(order):
                    self.assertIsNone(event(use, name, 11 + i))
                self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')

    def test_bc_full_stats_and_hp_zero_are_bounded_observations(self):
        for hp in (0, 5, 116):
            use = intent()
            owner = dict.fromkeys(range(14), 65535) | {11: 30}
            pet = dict.fromkeys(range(14), 65535) | {10: hp}
            use.observe_owner_stats(owner, 11)
            use.observe_pet_stats(0, 3, pet, 12)
            self.assertEqual(use.observe_alarm(alarm(), 13), 'confirmed')
        # Death invalidation belongs to session; the pure stat range includes 0.

    def test_owner_hp_and_pet_mp_do_not_substitute_for_target_evidence(self):
        use = intent()
        use.observe_owner_stats({10: 116}, 11)
        use.observe_pet_stats(0, 3, {11: 30}, 12)
        use.observe_alarm(alarm(), 13)
        self.assertFalse(use.public()['hp_observed'])
        self.assertFalse(use.public()['mp_observed'])
        use.observe_owner_stats({11: 30}, 14)
        self.assertEqual(use.observe_pet_stats(0, 3, {10: 116}, 15), 'confirmed')

    def test_wrong_slot_generation_owner_skill_and_caster(self):
        for slot, generation in ((1, 3), (2, 3), (0, 2), (0, 4)):
            use = intent()
            use.observe_pet_stats(slot, generation, {10: 116}, 11)
            use.observe_owner_stats({11: 30}, 12)
            use.observe_alarm(alarm(), 13)
            self.assertFalse(use.public()['hp_observed'])
            self.assertEqual(use.public()['status'], 'pending')
        for changes in ({'caster_kind': 0}, {'caster_kind': 1}, {'caster_kind': 2},
                        {'target_kind': 1}, {'target_kind': 2}, {'target_kind': 3},
                        {'target_kind': 4}, {'target_id': 23}, {'skill': 1},
                        {'skill': 31}):
            use = intent()
            for seq, result in enumerate((1, 2, 4, 6, 0, 14), 11):
                self.assertIsNone(use.observe_alarm(alarm(result, **changes), seq))
            self.assertEqual(use.public(), intent().public())

    def test_barrier_duplicate_and_reordered_sequences_cannot_fill_channels(self):
        use = intent()
        for seq in (0, 9, 10):
            for name in ('hp', 'mp', 'alarm'):
                self.assertIsNone(event(use, name, seq))
        self.assertEqual(use.public(), intent().public())
        event(use, 'hp', 12)
        event(use, 'mp', 12)
        event(use, 'alarm', 11)
        self.assertFalse(use.public()['mp_observed'])
        self.assertFalse(use.public()['success_observed'])
        event(use, 'mp', 13)
        event(use, 'alarm', 13)
        self.assertEqual(event(use, 'alarm', 14), 'confirmed')

    def test_repeated_same_channel_cannot_replace_missing_evidence(self):
        use = intent()
        for seq in range(11, 30):
            event(use, 'hp' if seq % 2 else 'alarm', seq)
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.public()['status'], 'pending')

    def test_mp_natural_or_nonexact_updates_never_confirm(self):
        for mp in (0, 29, 31, 99, 100, 101, 65535):
            use = intent()
            event(use, 'hp', 11)
            event(use, 'alarm', 12)
            self.assertIsNone(use.observe_owner_stats({11: mp}, 13))
            self.assertFalse(use.public()['mp_observed'])
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
        for before_mp in (70, 65535):
            use = intent(before_mp=before_mp)
            use.observe_owner_stats({11: before_mp - 70}, 11)
            event(use, 'hp', 12)
            self.assertEqual(event(use, 'alarm', 13), 'confirmed')

    def test_mp_exact_observation_is_retained_after_natural_recovery(self):
        use = intent()
        use.observe_owner_stats({11: 101}, 11)
        self.assertFalse(use.public()['mp_observed'])
        use.observe_owner_stats({11: 30}, 12)
        use.observe_owner_stats({11: 31}, 13)
        event(use, 'hp', 14)
        self.assertEqual(event(use, 'alarm', 15), 'confirmed')

    def test_safe_rejections_and_success_conflicts(self):
        for result, success_first in itertools.product((2, 4, 6), (False, True)):
            use = intent()
            event(use, 'hp', 11)  # Natural stats alone do not prove causality.
            if success_first:
                event(use, 'alarm', 12)
            self.assertEqual(use.observe_alarm(alarm(result), 13),
                             'conflict' if success_first else 'rejected')
            self.assertEqual(use.public()['raw_result'], result)
        use = intent()
        event(use, 'hp', 11)
        event(use, 'mp', 12)
        self.assertEqual(use.observe_alarm(alarm(2), 13), 'rejected')

    def test_all_unknown_u8_results_are_unconfirmed_even_after_success(self):
        for result, success_first in itertools.product(
                set(range(256)) - {1, 2, 4, 6}, (False, True)):
            use = intent()
            if success_first:
                event(use, 'alarm', 11)
            self.assertEqual(use.observe_alarm(alarm(result), 12), 'unconfirmed')
            self.assertEqual(use.public()['raw_result'], result)

    def test_terminal_latch_including_late_malformed_inputs(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            use = intent()
            if status == 'confirmed':
                for seq, name in enumerate(('hp', 'mp', 'alarm'), 11):
                    event(use, name, seq)
            elif status == 'rejected':
                use.observe_alarm(alarm(2), 11)
            else:
                use.finish(status)
            before = use.public()
            for call in (lambda: use.observe_owner_stats(None, None),
                         lambda: use.observe_pet_stats(None, None, None, None),
                         lambda: use.observe_alarm(None, None),
                         lambda: use.observe_alarm(alarm(2), 99),
                         lambda: use.observe_alarm(alarm(), 100),
                         lambda: use.finish(None), lambda: use.finish('conflict')):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), before)

    def test_fresh_malformed_inputs_raise_atomically_and_stale_are_ignored(self):
        invalid_stats = (None, [], {'10': 1}, {True: 1}, {-1: 1}, {14: 1},
                         {10: True}, {10: 1.0}, {10: -1}, {10: 65536},
                         {10: 116, 11: None})
        for values in invalid_stats:
            for call in (lambda u: u.observe_owner_stats(values, 11),
                         lambda u: u.observe_pet_stats(0, 3, values, 11)):
                use = intent()
                with self.assertRaises(ValueError):
                    call(use)
                self.assertEqual(use.public(), intent().public())
                self.assertIsNone(event(use, 'hp', 11))
                self.assertTrue(use.public()['hp_observed'])
        for slot, generation, values in ((3, 3, {}), (True, 3, {}),
                                        (0, 0, {}), (0, True, {}),
                                        (0, 3, {10: 117})):
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_pet_stats(slot, generation, values, 11)
            self.assertEqual(use.public(), intent().public())
        use = intent()
        use.observe_owner_stats(None, 10)
        use.observe_pet_stats(None, None, None, 10)
        use.observe_alarm(None, 10)
        self.assertEqual(use.public(), intent().public())

    def test_invalid_alarms_and_sequences(self):
        invalid = [None, [], {}]
        for key, bad in {'caster_kind': (-1, 4, True),
                         'target_kind': (-1, 5, True), 'target_id': (-1, 1024, True),
                         'skill': (0, 32, True), 'raw_result': (-1, 256, True)}.items():
            invalid += [alarm(**{key: value}) for value in bad]
            invalid.append({k: v for k, v in alarm().items() if k != key})
        for parsed in invalid:
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_alarm(parsed, 11)
            self.assertEqual(use.public(), intent().public())
            self.assertIsNone(use.observe_alarm(alarm(), 11))
            self.assertTrue(use.public()['success_observed'])
        for seq in (-1, True, 11.0, '11', None):
            use = intent()
            for name in ('hp', 'mp', 'alarm'):
                with self.assertRaises(ValueError):
                    event(use, name, seq)
            self.assertEqual(use.public(), intent().public())

    def test_constructor_and_finish_validation(self):
        for key, bad in {
                'owner_entity': (-1, 1024, True, 22.0), 'slot': (-1, 3, True),
                'generation': (0, -1, True, 1.0), 'resource': (0, 65536, True),
                'before_mp': (69, 65536, True), 'before_hp': (-1, 117, True),
                'max_hp': (0, 65536, True), 'barrier': (-1, True, 0.0),
                'request_id': ('', 'a' * 81, '含身份', 'a b', {}, b'ABCDE')}.items():
            for value in bad:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    intent(**{key: value})
        for resource in (1, 65535):
            self.assertEqual(intent(resource=resource, generation=1).public()
                             ['target']['resource'], resource)
        for status in ('confirmed', 'rejected', 'pending', None, [], True):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public()['status'], 'pending')

    def test_public_allowlist_isolated_and_no_identity_owner_or_alarm_tail(self):
        use = intent()
        values = {10: 116}
        parsed = alarm() | {'identity': b'ABCDE', 'value': 65535, 'opaque': [1]}
        original = copy.deepcopy((values, parsed))
        use.observe_pet_stats(0, 3, values, 11)
        use.observe_alarm(parsed, 12)
        self.assertEqual((values, parsed), original)
        public = use.public()
        self.assertEqual(set(public), {'kind', 'request_id', 'skill', 'level',
            'target', 'expected', 'status', 'mp_observed', 'hp_observed',
            'success_observed', 'raw_result'})
        self.assertEqual(public['target'], {'slot': 0, 'generation': 3, 'resource': 269})
        self.assertEqual(public['expected'], {'mp': 100, 'hp': 5, 'max_hp': 116, 'cost': 70})
        public['target']['generation'] = 100
        public['expected']['mp'] = 0
        public['status'] = 'confirmed'
        parsed['raw_result'] = 2
        self.assertEqual(use.public()['target']['generation'], 3)
        self.assertEqual(use.public()['expected']['mp'], 100)
        self.assertEqual(use.public()['raw_result'], 1)
        self.assertEqual(use.public()['status'], 'pending')


if __name__ == '__main__':
    unittest.main()
