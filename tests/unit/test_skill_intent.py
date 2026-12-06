"""Offline self-heal evidence windows, using only synthetic observations."""
import _paths
import copy
import itertools
import struct
import unittest

from skill_cast import skill_alarm
from skill_intent import SelfHeal


def alarm(result=1, **changes):
    parsed = skill_alarm(struct.pack('<BHBHH', 0x99, 3 << 13 | 3 << 10 | 22,
                                     result, 6, 0))
    return {**parsed, **changes}


def intent(**changes):
    return SelfHeal(**{'request_id': 'heal-1', 'entity_id': 22, 'barrier': 10,
                       **changes})


def event(use, name, seq=11):
    if name == 'alarm':
        return use.observe_alarm(alarm(), seq)
    return use.observe_stats({10 if name == 'hp' else 11: 500}, seq)


class SelfHealTests(unittest.TestCase):
    def test_initial_public_allowlist(self):
        self.assertEqual(intent().public(), {
            'kind': 'self_heal', 'request_id': 'heal-1', 'skill': 6, 'level': 5,
            'target': 'self', 'status': 'pending', 'hp_observed': False,
            'mp_observed': False, 'success_observed': False})

    def test_success_all_six_orders_without_broadcast(self):
        for order in itertools.permutations(('hp', 'mp', 'alarm')):
            with self.subTest(order=order):
                use = intent()
                for index, name in enumerate(order):
                    self.assertEqual(event(use, name, 11 + index),
                                     'confirmed' if index == 2 else None)
                self.assertEqual(use.public()['status'], 'confirmed')
                self.assertEqual(use.public()['raw_result'], 1)

    def test_every_partial_subset_stays_pending_until_finished(self):
        for size in range(3):
            for order in itertools.permutations(('hp', 'mp', 'alarm'), size):
                use = intent()
                for name in order:
                    self.assertIsNone(event(use, name))
                self.assertEqual(use.public()['status'], 'pending')
                self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')

    def test_full_bc_and_alarm_in_either_order(self):
        for stats_first in (True, False):
            use = intent()
            calls = [lambda: use.observe_stats(dict(enumerate(range(14))), 11),
                     lambda: use.observe_alarm(alarm(), 12)]
            if not stats_first:
                calls.reverse()
            self.assertIsNone(calls[0]())
            self.assertEqual(calls[1](), 'confirmed')

    def test_same_values_and_no_exact_mp_decrement_required(self):
        for hp, mp in ((0, 0), (500, 500), (65535, 65535), (500, 65535)):
            use = intent()
            self.assertIsNone(use.observe_stats({10: hp, 11: mp}, 11))
            self.assertIsNone(use.observe_stats({10: hp, 11: mp}, 12))
            self.assertEqual(use.observe_alarm(alarm(), 13), 'confirmed')

    def test_unrelated_stats_and_duplicates_cannot_replace_missing_evidence(self):
        use = intent()
        self.assertIsNone(use.observe_stats({i: 500 for i in range(14) if i != 11}, 11))
        for _ in range(3):
            self.assertIsNone(use.observe_stats({10: 500, 13: 500}, 12))
            self.assertIsNone(use.observe_alarm(alarm(), 13))
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.observe_stats({11: 500}, 14), 'confirmed')

    def test_barrier_excludes_old_and_equal_sequences(self):
        use = intent()
        for seq in (0, 9, 10):
            self.assertIsNone(use.observe_stats({10: 500, 11: 400}, seq))
            for result in (1, 2, 4, 6, 0, 14):
                self.assertIsNone(use.observe_alarm(alarm(result), seq))
        self.assertEqual(use.public(), intent().public())
        self.assertIsNone(use.observe_alarm(alarm(), 11))
        self.assertEqual(use.observe_stats({10: 500, 11: 400}, 12), 'confirmed')

    def test_stale_malformed_payloads_are_ignored_before_validation(self):
        use = intent()
        self.assertIsNone(use.observe_alarm(None, 10))
        self.assertIsNone(use.observe_stats(None, 10))
        self.assertEqual(use.public(), intent().public())

    def test_wrong_caster_target_or_skill_never_affects_evidence(self):
        for changes in ({'caster_kind': 0}, {'caster_kind': 1}, {'caster_kind': 2},
                        {'target_kind': 0}, {'target_kind': 4}, {'target_id': 23},
                        {'skill': 17}, {'skill': 1}):
            use = intent()
            for result in (1, 2, 4, 6, 0, 3, 9, 14):
                self.assertIsNone(use.observe_alarm(alarm(result, **changes), 11))
            self.assertEqual(use.public(), intent().public())
            self.assertIsNone(use.observe_stats({10: 1, 11: 2}, 12))
            self.assertEqual(use.observe_alarm(alarm(), 13), 'confirmed')

    def test_proven_rejections_need_no_stats(self):
        for result in (2, 4, 6):
            use = intent()
            self.assertEqual(use.observe_alarm(alarm(result), 11), 'rejected')
            self.assertEqual(use.public()['raw_result'], result)

    def test_natural_stats_before_rejection_are_not_conflict(self):
        for result in (2, 4, 6):
            for stats in ({}, {10: 1}, {11: 2}, {10: 1, 11: 2}):
                use = intent()
                self.assertIsNone(use.observe_stats(stats, 11))
                self.assertEqual(use.observe_alarm(alarm(result), 12), 'rejected')

    def test_success_alarm_then_rejection_is_conflict_while_pending(self):
        for result in (2, 4, 6):
            for stats in ({}, {10: 1}, {11: 2}):
                use = intent()
                use.observe_stats(stats, 11)
                use.observe_alarm(alarm(), 12)
                self.assertEqual(use.observe_alarm(alarm(result), 13), 'conflict')
                self.assertTrue(use.public()['success_observed'])
                self.assertEqual(use.public()['raw_result'], result)

    def test_all_other_u8_results_are_unconfirmed(self):
        for result in set(range(256)) - {1, 2, 4, 6}:
            for stats_first in (False, True):
                use = intent()
                if stats_first:
                    use.observe_stats({10: 100, 11: 200}, 11)
                self.assertEqual(use.observe_alarm(alarm(result), 12), 'unconfirmed')
                self.assertEqual(use.public()['raw_result'], result)

    def test_unknown_after_partial_success_remains_unconfirmed(self):
        use = intent()
        use.observe_alarm(alarm(), 11)
        self.assertEqual(use.observe_alarm(alarm(14), 12), 'unconfirmed')
        self.assertTrue(use.public()['success_observed'])

    def test_all_terminal_results_latch_against_every_late_input(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            use = intent()
            if status == 'confirmed':
                use.observe_stats({10: 1, 11: 2}, 11)
                use.observe_alarm(alarm(), 12)
            elif status == 'rejected':
                use.observe_alarm(alarm(2), 11)
            else:
                use.finish(status)
            before = use.public()
            for call in (lambda: use.observe_stats({10: 3, 11: 4}, 13),
                         lambda: use.observe_stats(None, None),
                         lambda: use.observe_alarm(alarm(), 14),
                         lambda: use.observe_alarm(alarm(2), 15),
                         lambda: use.observe_alarm(alarm(14), 16),
                         lambda: use.observe_alarm(None, None),
                         lambda: use.finish('unconfirmed'),
                         lambda: use.finish('conflict'), lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), before)

    def test_finish_only_allows_uncertain_terminal_statuses(self):
        for status in ('confirmed', 'rejected', 'pending', '', None, [], True):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public()['status'], 'pending')
        for status in ('unconfirmed', 'conflict'):
            self.assertEqual(intent().finish(status), status)

    def test_invalid_stats_raise_atomically(self):
        invalid = (None, [], [(10, 1)], {'10': 1}, {True: 1}, {10.0: 1},
                   {-1: 1}, {14: 1}, {10: True}, {10: 1.0}, {10: '1'},
                   {10: -1}, {10: 65536}, {10: None}, {10: 1, 11: -1})
        use = intent()
        before = use.public()
        for values in invalid:
            with self.subTest(values=values), self.assertRaises(ValueError):
                use.observe_stats(values, 11)
            self.assertEqual(use.public(), before)

    def test_invalid_alarms_raise_atomically(self):
        invalid = [None, [], {}]
        for key, bad_values in {
                'caster_kind': (-1, 4, True, 3.0, '3'),
                'target_kind': (-1, 5, True, 3.0, '3'),
                'target_id': (-1, 1024, True, 22.0, '22'),
                'skill': (0, 32, True, 6.0, '6'),
                'raw_result': (-1, 256, True, 1.0, '1')}.items():
            invalid.append({k: v for k, v in alarm().items() if k != key})
            invalid.extend(alarm(**{key: value}) for value in bad_values)
        use = intent()
        before = use.public()
        for parsed in invalid:
            with self.subTest(parsed=parsed), self.assertRaises(ValueError):
                use.observe_alarm(parsed, 11)
            self.assertEqual(use.public(), before)

    def test_invalid_sequence_cannot_change_pending_state(self):
        for seq in (-1, True, 11.0, '11', None):
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_alarm(alarm(), seq)
            with self.assertRaises(ValueError):
                use.observe_stats({10: 1, 11: 2}, seq)
            self.assertEqual(use.public(), intent().public())

    def test_constructor_bounds(self):
        for entity_id in (-1, 1024, True, 22.0, '22', None):
            with self.assertRaises(ValueError):
                intent(entity_id=entity_id)
        for barrier in (-1, True, 10.0, '10', None):
            with self.assertRaises(ValueError):
                intent(barrier=barrier)
        for entity_id in (0, 1023):
            use = intent(entity_id=entity_id, barrier=0)
            use.observe_stats({10: 0, 11: 65535}, 1)
            self.assertEqual(use.observe_alarm(alarm(target_id=entity_id), 2), 'confirmed')

    def test_inputs_and_public_outputs_are_isolated(self):
        request_id = ['heal-1']
        use = intent(request_id=request_id)
        stats = {10: 500}
        parsed = {**alarm(), 'opaque': {'private': [1]}, 'value': 65535}
        before = copy.deepcopy((request_id, stats, parsed))
        use.observe_stats(stats, 11)
        use.observe_alarm(parsed, 12)
        self.assertEqual((request_id, stats, parsed), before)
        stats[11] = 400
        parsed['raw_result'] = 2
        parsed['opaque']['private'].append(2)
        request_id.append('changed')
        public = use.public()
        self.assertEqual(public['request_id'], ['heal-1'])
        self.assertFalse(public['mp_observed'])
        self.assertEqual(public['raw_result'], 1)
        self.assertEqual(set(public), set(intent().public()) | {'raw_result'})
        public['request_id'].clear()
        public['status'] = 'confirmed'
        public['mp_observed'] = True
        self.assertEqual(use.public()['request_id'], ['heal-1'])
        self.assertEqual(use.public()['status'], 'pending')
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.observe_stats({11: 400}, 13), 'confirmed')


if __name__ == '__main__':
    unittest.main()
