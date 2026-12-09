"""Offline skill5 evidence: nominal damage is never inferred owner recovery."""
import _paths
import copy
import itertools
import unittest

from owner_snatcher_codec import owner_snatcher_damage_alarm
from owner_snatcher_intent import OwnerSnatcher
from owner_snatcher_profiles import profile


def intent(**changes):
    args = dict(request_id='snatcher-1',
                target=dict(key='4:22', resource=269, entry_generation=3),
                before_mp=100, barrier=10, profile=profile(7),
                before_hp=40, max_hp=100)
    return OwnerSnatcher(**(args | changes))


def alarm(result=1, **changes):
    base = dict(caster_kind=3, target_kind=4, target_id=22, skill=5, raw_result=result)
    if result == 1:
        base['damage'] = 1234
    return base | changes


def event(use, name, seq):
    if name == 'mp':
        return use.observe_owner_stats({11: 20}, seq)
    if name == 'hp':
        return use.observe_owner_stats({10: 55}, seq, hp_packet=True)
    if name == 'death':
        return use.observe_target_state(3, 1, seq)
    return use.observe_alarm(alarm(), seq)


class OwnerSnatcherEvidenceTests(unittest.TestCase):
    def test_three_evidence_in_all_six_orders(self):
        for order in itertools.permutations(('mp', 'hp', 'alarm')):
            with self.subTest(order=order):
                use = intent()
                for seq, name in enumerate(order, 11):
                    self.assertEqual(event(use, name, seq), 'confirmed' if seq == 13 else None)
                self.assertEqual(use.public()['hp_after'], 55)
                self.assertEqual(use.public()['damage'], 1234)
                self.assertFalse(use.public()['death_observed'])

    def test_all_incomplete_subsets_stay_pending_then_unconfirmed(self):
        for count in range(3):
            for names in itertools.permutations(('mp', 'hp', 'alarm'), count):
                use = intent()
                for seq, name in enumerate(names, 11):
                    self.assertIsNone(event(use, name, seq))
                self.assertEqual(use.public()['status'], 'pending')
                self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
                for seq, name in enumerate(('mp', 'hp', 'alarm'), 20):
                    self.assertEqual(event(use, name, seq), 'unconfirmed')

    def test_all_levels_costs_and_zero_damage_codec_to_intent(self):
        for level, cost in enumerate(range(20, 81, 10), 1):
            for damage in (0, 1, 65535):
                use = intent(profile=profile(level), before_mp=cost)
                packet = (b'\x99' + ((3 << 13) | (4 << 10) | 22).to_bytes(2, 'little')
                          + b'\x01\x05\x00' + damage.to_bytes(2, 'little'))
                parsed = owner_snatcher_damage_alarm(packet, profile(level))
                self.assertIsNone(use.observe_alarm(parsed, 11))
                self.assertIsNone(use.observe_owner_stats({11: 0}, 12))
                self.assertEqual(event(use, 'hp', 13), 'confirmed')
                self.assertEqual(use.public()['damage'], damage)
                self.assertEqual(use.public()['level'], level)
                self.assertEqual(use.public()['expected']['cost'], cost)

    def test_hp_at_cap_same_value_decrease_zero_or_changed_max_is_only_absolute_fact(self):
        for before, maximum, after in ((100, 100, 100), (95, 100, 100),
                                       (40, 100, 30), (40, 100, 0),
                                       (40, 100, 65535), (0, 1, 1)):
            use = intent(before_hp=before, max_hp=maximum)
            use.observe_owner_stats({10: after}, 11, hp_packet=True)
            event(use, 'mp', 12)
            self.assertEqual(event(use, 'alarm', 13), 'confirmed')
            public = use.public()
            self.assertEqual(public['hp_after'], after)
            self.assertEqual(public['expected']['hp'], before)
            self.assertEqual(public['expected']['max_hp'], maximum)
            self.assertEqual(public['damage'], 1234)
            self.assertFalse({'heal', 'healed', 'hp_delta', 'target_hp', 'refund'} & set(public))

    def test_bc_hp_and_unmarked_singleton_cannot_supply_hp_evidence(self):
        use = intent()
        event(use, 'alarm', 11)
        use.observe_owner_stats(dict.fromkeys(range(14), 100) | {11: 20}, 12)
        use.observe_owner_stats({10: 55}, 13)
        self.assertTrue(use.public()['mp_observed'])
        self.assertFalse(use.public()['hp_observed'])
        self.assertNotIn('hp_after', use.public())
        self.assertEqual(event(use, 'hp', 14), 'confirmed')

    def test_first_hp_preserved_and_later_stats_still_process_mp(self):
        use = intent()
        use.observe_owner_stats({10: 50}, 11, hp_packet=True)
        # The session's generic observer may see the same HP RX after the
        # dedicated path; its duplicate cannot consume a later MP RX.
        use.observe_owner_stats({10: 50}, 11)
        use.observe_owner_stats({10: 60}, 12, hp_packet=True)
        use.observe_owner_stats({10: 60}, 12)
        use.observe_owner_stats({10: 1, 11: 20}, 13)
        self.assertEqual(use.public()['hp_after'], 50)
        self.assertTrue(use.public()['mp_observed'])
        self.assertEqual(event(use, 'alarm', 14), 'confirmed')

    def test_adjacent_mp_debit_after_natural_recovery(self):
        use = intent()
        use.observe_owner_stats({11: 104}, 11)
        use.observe_owner_stats({10: 0, 0: 65535, 13: 4}, 12)
        event(use, 'hp', 13)
        use.observe_owner_stats({}, 14)
        use.observe_owner_stats({11: 24}, 15)
        use.observe_owner_stats({11: 25}, 16)
        self.assertEqual(event(use, 'alarm', 17), 'confirmed')
        self.assertEqual(use.public()['expected'], dict(mp=100, cost=80, hp=40, max_hp=100))

    def test_absolute_preimage_or_aggregated_debits_never_confirm_cost(self):
        for values in ((104, 20), (70, 20), (99, 20), (101, 20), (0,), (100,),
                       (65535,), (21,), (19,)):
            use = intent()
            event(use, 'hp', 11)
            event(use, 'alarm', 12)
            for seq, value in enumerate(values, 13):
                self.assertIsNone(use.observe_owner_stats({11: value}, seq))
            self.assertFalse(use.public()['mp_observed'])

    def test_same_generation_death_before_or_between_evidence_is_optional(self):
        for order in itertools.permutations(('death', 'mp', 'hp', 'alarm')):
            use = intent()
            seen = set()
            for seq, name in enumerate(order, 11):
                seen.add(name)
                expected = 'confirmed' if {'mp', 'hp', 'alarm'} <= seen else None
                self.assertEqual(event(use, name, seq), expected)
            # Death after confirmation is ignored by the terminal latch.
            self.assertEqual(use.public()['death_observed'], order[-1] != 'death')
            self.assertEqual(use.public()['hp_after'], 55)
        for generation, status in ((2, 1), (4, 1), (3, 0), (3, 2), (3, 255)):
            use = intent()
            use.observe_target_state(generation, status, 11)
            self.assertFalse(use.public()['death_observed'])
            self.assertFalse(use.public()['hp_observed'])
            self.assertNotIn('hp_after', use.public())

    def test_target_removal_finishes_without_late_evidence_or_local_hp_write(self):
        use = intent()
        event(use, 'death', 11)
        event(use, 'alarm', 12)
        self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
        saved = use.public()
        self.assertEqual(event(use, 'hp', 13), 'unconfirmed')
        self.assertEqual(event(use, 'mp', 14), 'unconfirmed')
        self.assertEqual(use.public(), saved)
        self.assertNotIn('hp_after', saved)

    def test_unrelated_alarm_never_decodes_damage_or_supplies_evidence(self):
        for change in ({'caster_kind': 0}, {'caster_kind': 2}, {'target_kind': 3},
                       {'target_kind': 0}, {'target_id': 23}, {'skill': 8}, {'skill': 31}):
            use = intent()
            for seq, result in enumerate(range(256), 11):
                self.assertIsNone(use.observe_alarm(alarm(result, damage=object(), **change), seq))
            self.assertEqual(use.public(), intent().public())

    def test_rejections_conflict_only_with_cost_or_success_not_natural_hp(self):
        for result, names in itertools.product(range(2, 9),
                ((), ('hp',), ('death', 'hp'), ('mp',), ('alarm',),
                 ('hp', 'mp'), ('hp', 'alarm'), ('mp', 'alarm'))):
            use = intent()
            for seq, name in enumerate(names, 11):
                event(use, name, seq)
            self.assertEqual(use.observe_alarm(alarm(result, damage=object()), 20),
                             'conflict' if {'mp', 'alarm'} & set(names) else 'rejected')
            self.assertEqual(use.public()['raw_result'], result)
            self.assertEqual('damage' in use.public(), 'alarm' in names)

    def test_other_results_keep_raw_and_do_not_decode_failure_tail_or_refund(self):
        for result, names in itertools.product(set(range(256)) - set(range(1, 9)),
                                               ((), ('hp',), ('mp',), ('alarm',))):
            use = intent()
            for seq, name in enumerate(names, 11):
                event(use, name, seq)
            self.assertEqual(use.observe_alarm(alarm(result, damage=object()), 20), 'unconfirmed')
            self.assertEqual(use.public()['raw_result'], result)
            self.assertEqual('damage' in use.public(), 'alarm' in names)
            self.assertEqual(use.public()['mp_observed'], 'mp' in names)
            self.assertEqual(use.public()['expected']['mp'], 100)

    def test_duplicate_success_retains_first_damage_and_pending_difference_conflicts(self):
        for names in ((), ('hp',), ('mp',)):
            use = intent()
            for seq, name in enumerate(names, 11):
                event(use, name, seq)
            for seq in range(12, 20):
                self.assertIsNone(event(use, 'alarm', seq))
            self.assertEqual(use.observe_alarm(alarm(damage=1235), 20), 'conflict')
            self.assertEqual(use.public()['damage'], 1234)
            self.assertEqual(event(use, 'mp', 21), 'conflict')

    def test_barrier_old_and_duplicate_sequences_all_channels(self):
        for first, second in itertools.permutations(('mp', 'hp', 'alarm', 'death'), 2):
            use = intent()
            for seq in (0, 9, 10):
                self.assertIsNone(event(use, first, seq))
            self.assertEqual(use.public(), intent().public())
            event(use, first, 12)
            saved = use.public()
            self.assertIsNone(event(use, second, 11))
            self.assertIsNone(event(use, second, 12))
            self.assertEqual(use.public(), saved)

    def test_unrelated_valid_event_advances_shared_watermark(self):
        for observe in (lambda u: u.observe_alarm(alarm(target_id=23), 12),
                        lambda u: u.observe_owner_stats({}, 12),
                        lambda u: u.observe_target_state(4, 1, 12)):
            use = intent()
            observe(use)
            for name in ('mp', 'hp', 'alarm'):
                event(use, name, 12)
            self.assertEqual(use.public(), intent().public())
            event(use, 'mp', 13)
            event(use, 'hp', 14)
            self.assertEqual(event(use, 'alarm', 15), 'confirmed')

    def test_stale_mp_does_not_change_adjacent_baseline(self):
        use = intent()
        use.observe_owner_stats({11: 104}, 12)
        use.observe_owner_stats({11: 100}, 11)
        use.observe_owner_stats({11: 24}, 13)
        event(use, 'hp', 14)
        self.assertEqual(event(use, 'alarm', 15), 'confirmed')

    def test_invalid_fresh_stats_atomic_including_baseline_and_hp_marker(self):
        invalid = (None, [], {'11': 20}, {True: 1}, {-1: 1}, {14: 1},
                   {11: True}, {11: 20.0}, {11: -1}, {11: 65536}, {11: 104, 10: None})
        cases = [(values, False) for values in invalid]
        cases += [(values, True) for values in
                  ({}, {11: 20}, {10: 55, 11: 20}, {'10': 55}, {10: True},
                   {10: -1}, {10: 65536}, {10: 55.0}, {10: None})]
        cases += [({10: 55}, marker) for marker in (None, 0, 1, 'yes', [], {})]
        for values, marker in cases:
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_owner_stats(values, 11, hp_packet=marker)
            self.assertEqual(use.public(), intent().public())
            event(use, 'mp', 11)
            event(use, 'hp', 12)
            self.assertEqual(event(use, 'alarm', 13), 'confirmed')

    def test_invalid_fresh_alarms_atomic(self):
        invalid = [None, [], {}]
        for key, bad in {'caster_kind': (-1, 4, True, 3.0),
                         'target_kind': (-1, 5, True), 'target_id': (-1, 1024, True),
                         'skill': (0, 32, True), 'raw_result': (-1, 256, True),
                         'damage': (-1, 65536, True, 1.0, None, '1')}.items():
            invalid += [alarm(**{key: value}) for value in bad]
            invalid.append({k: v for k, v in alarm().items() if k != key})
        for parsed in invalid:
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_alarm(parsed, 11)
            self.assertEqual(use.public(), intent().public())
            self.assertIsNone(event(use, 'alarm', 11))
            self.assertTrue(use.public()['success_observed'])

    def test_invalid_fresh_target_states_atomic(self):
        for generation, status in ((0, 1), (-1, 1), (True, 1), (3.0, 1),
                                   (2 ** 53, 1), (3, -1), (3, 256), (3, True), (3, 1.0)):
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_target_state(generation, status, 11)
            self.assertEqual(use.public(), intent().public())
            event(use, 'death', 11)
            self.assertTrue(use.public()['death_observed'])

    def test_invalid_sequences_atomic_and_stale_malformed_ignored(self):
        use = intent()
        for seq in (-1, True, 11.0, '11', None):
            for name in ('mp', 'hp', 'alarm', 'death'):
                with self.assertRaises(ValueError):
                    event(use, name, seq)
        for seq in (0, 10):
            self.assertIsNone(use.observe_owner_stats(None, seq, hp_packet='bad'))
            self.assertIsNone(use.observe_alarm(None, seq))
            self.assertIsNone(use.observe_target_state(None, None, seq))
        self.assertEqual(use.public(), intent().public())

    def test_terminal_latch_all_methods_even_malformed(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            use = intent()
            if status == 'confirmed':
                for seq, name in enumerate(('mp', 'hp', 'alarm'), 11):
                    event(use, name, seq)
            elif status == 'rejected':
                use.observe_alarm(alarm(7), 11)
            else:
                use.finish(status)
            saved = use.public()
            for call in (lambda: use.observe_owner_stats(None, None, hp_packet=None),
                         lambda: use.observe_alarm(None, None),
                         lambda: use.observe_target_state(None, None, None),
                         lambda: use.observe_alarm(alarm(damage=1), 99),
                         lambda: use.observe_alarm(alarm(2), 100),
                         lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), saved)

    def test_constructor_profile_required_and_strict_bounds(self):
        with self.assertRaises(TypeError):
            OwnerSnatcher('x', {}, 100, 10, before_hp=40, max_hp=100)
        for key, invalid in {
                'request_id': ('', 'x' * 81, 'a b', '中文', {}, b'id', None),
                'before_mp': (79, 65536, True, 100.0, '100', None),
                'before_hp': (-1, 101, True, 40.0, '40', None),
                'max_hp': (0, -1, 39, 65536, True, 100.0, '100', None),
                'profile': (None, {}, profile(7) | {'mp_cost': 79}, profile(7) | {'skill': 8}),
                'barrier': (-1, True, 10.0, '10', None)}.items():
            for value in invalid:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    intent(**{key: value})
        valid = intent().public()['target']
        bad_targets = [None, [], {}, valid | {'extra': 1}]
        for key, invalid in {'key': ('4:01', '4:+1', '4:-1', '4:1024', '3:22',
                                     '4:１', '4:1\n', '', None, 22),
                             'resource': (0, 65536, True, 1.0, None),
                             'entry_generation': (0, -1, True, 3.0, None, 2 ** 53)}.items():
            bad_targets += [valid | {key: value} for value in invalid]
            bad_targets.append({k: v for k, v in valid.items() if k != key})
        for target in bad_targets:
            with self.subTest(target=target), self.assertRaises(ValueError):
                intent(target=target)
        for key, resource, generation in (('4:0', 1, 1), ('4:1023', 65535, 2 ** 53 - 1)):
            target = dict(key=key, resource=resource, entry_generation=generation)
            self.assertEqual(intent(target=target).public()['target'], target)
        self.assertEqual(intent(before_mp=65535, before_hp=65535, max_hp=65535)
                         .public()['expected']['hp'], 65535)
        for status in ('confirmed', 'rejected', 'pending', None, [], True):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public()['status'], 'pending')

    def test_public_allowlist_and_input_output_isolation(self):
        target = intent().public()['target']
        chosen_profile = profile(7)
        use = intent(target=target, profile=chosen_profile)
        initial = use.public()
        self.assertEqual(set(initial), {'kind', 'request_id', 'skill', 'level', 'target',
            'expected', 'status', 'mp_observed', 'success_observed', 'death_observed', 'hp_observed'})
        self.assertEqual((initial['kind'], initial['skill']), ('owner_snatcher', 5))
        parsed = alarm() | {'identity': b'ABCDE', 'opaque': [1], 'value': 9}
        values = {10: 55}
        before = copy.deepcopy((parsed, values))
        use.observe_alarm(parsed, 11)
        use.observe_owner_stats(values, 12, hp_packet=True)
        self.assertEqual((parsed, values), before)
        target['key'] = '4:23'
        chosen_profile['mp_cost'] = 1
        parsed['damage'] = 1
        values[10] = 0
        public = use.public()
        self.assertEqual(set(public), set(initial) | {'raw_result', 'damage', 'hp_after'})
        public['target']['entry_generation'] = 99
        public['expected']['hp'] = 0
        public['damage'] = 0
        public['hp_after'] = 0
        self.assertEqual(use.public()['target'], initial['target'])
        self.assertEqual(use.public()['damage'], 1234)
        self.assertEqual(use.public()['hp_after'], 55)
        self.assertEqual(use.public()['expected'], dict(mp=100, cost=80, hp=40, max_hp=100))
        self.assertEqual(event(use, 'mp', 13), 'confirmed')


if __name__ == '__main__':
    unittest.main()
