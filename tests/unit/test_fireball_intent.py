"""Synthetic offline fixed8/lv5 observations; no server or world mutation."""
import _paths
import copy
import itertools
import unittest

from fireball_intent import Fireball
from skill_cast import fireball_damage_alarm
from test_fireball_codec import packet


def intent(**changes):
    args = {'request_id': 'fireball-1',
            'target': {'key': '4:22', 'resource': 269, 'entry_generation': 3},
            'before_mp': 100, 'barrier': 10}
    return Fireball(**(args | changes))


def alarm(result=1, **changes):
    base = dict(caster_kind=3, target_kind=4, target_id=22, skill=8, raw_result=result)
    if result == 1:
        base['damage'] = 1234
    return base | changes


def event(use, name, seq):
    if name == 'mp':
        return use.observe_owner_stats({11: 35}, seq)
    if name == 'death':
        return use.observe_target_state(3, 1, seq)
    return use.observe_alarm(alarm(), seq)


class FireballEvidenceTests(unittest.TestCase):
    def test_nonlethal_confirmation_both_orders_without_target_hp(self):
        for order in itertools.permutations(('mp', 'alarm')):
            use = intent()
            self.assertIsNone(event(use, order[0], 11))
            self.assertEqual(event(use, order[1], 12), 'confirmed')
            self.assertFalse(use.public()['death_observed'])
            self.assertEqual(use.public()['damage'], 1234)

    def test_death_before_or_between_ack_evidence_does_not_cancel(self):
        for order in (('death', 'mp', 'alarm'), ('death', 'alarm', 'mp'),
                      ('alarm', 'death', 'mp'), ('mp', 'death', 'alarm')):
            use = intent()
            for seq, name in enumerate(order, 11):
                self.assertEqual(event(use, name, seq), 'confirmed' if seq == 13 else None)
            self.assertTrue(use.public()['death_observed'])

    def test_each_partial_subset_remains_pending(self):
        for names in ((), ('death',), ('mp',), ('alarm',), ('death', 'mp'),
                      ('death', 'alarm')):
            use = intent()
            for seq, name in enumerate(names, 11):
                self.assertIsNone(event(use, name, seq))
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')

    def test_adjacent_mp_debit_after_natural_recovery(self):
        use = intent()
        use.observe_owner_stats({11: 104}, 11)
        use.observe_owner_stats({10: 0, 0: 65535, 13: 4}, 12)
        use.observe_owner_stats({}, 13)
        use.observe_owner_stats({11: 39}, 14)
        self.assertTrue(use.public()['mp_observed'])
        use.observe_owner_stats({11: 40}, 15)
        self.assertEqual(use.observe_alarm(alarm(), 16), 'confirmed')
        self.assertEqual(use.public()['expected'], {'mp': 100, 'cost': 65})

    def test_absolute_old_preimage_and_aggregated_debits_do_not_confirm(self):
        for sequence in ((104, 35), (70, 35), (99, 35), (101, 35), (0,), (100,),
                         (65535,), (36,), (34,)):
            use = intent()
            use.observe_alarm(alarm(), 11)
            for seq, value in enumerate(sequence, 12):
                self.assertIsNone(use.observe_owner_stats({11: value}, seq))
            self.assertFalse(use.public()['mp_observed'])

    def test_mp_bounds_and_full_bc(self):
        for mp in (65, 65535):
            use = intent(before_mp=mp)
            use.observe_owner_stats(dict.fromkeys(range(14), 65535) | {11: mp - 65}, 11)
            self.assertEqual(use.observe_alarm(alarm(damage=0), 12), 'confirmed')
            self.assertEqual(use.public()['damage'], 0)

    def test_wrong_generation_and_other_status_never_mark_death(self):
        for generation, status in ((2, 1), (4, 1), (3, 0), (3, 2), (3, 255)):
            use = intent()
            self.assertIsNone(use.observe_target_state(generation, status, 11))
            self.assertFalse(use.public()['death_observed'])
            event(use, 'mp', 12)
            self.assertEqual(event(use, 'alarm', 13), 'confirmed')

    def test_target_removal_is_session_finish_without_late_confirmation(self):
        use = intent()
        event(use, 'alarm', 11)
        self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
        self.assertEqual(event(use, 'mp', 12), 'unconfirmed')
        self.assertFalse(use.public()['mp_observed'])

    def test_unrelated_alarm_does_not_supply_evidence_or_rejection(self):
        for change in ({'caster_kind': 0}, {'caster_kind': 2}, {'target_kind': 3},
                       {'target_kind': 0}, {'target_id': 23}, {'skill': 1}, {'skill': 31}):
            use = intent()
            for seq, result in enumerate(range(256), 11):
                self.assertIsNone(use.observe_alarm(alarm(result, **change), seq))
            self.assertEqual(use.public(), intent().public())

    def test_all_proven_early_rejections_and_success_conflicts(self):
        for result, success_first in itertools.product(range(2, 9), (False, True)):
            use = intent()
            event(use, 'death', 11)
            if success_first:
                event(use, 'alarm', 12)
            else:
                use.observe_owner_stats({11: 104, 10: 0}, 12)
            self.assertEqual(use.observe_alarm(alarm(result), 13),
                             'conflict' if success_first else 'rejected')
            self.assertEqual(use.public()['raw_result'], result)
            self.assertEqual('damage' in use.public(), success_first)

    def test_adjacent_mp_debit_then_early_rejection_is_conflict(self):
        for result in range(2, 9):
            use = intent()
            use.observe_owner_stats({11: 104}, 11)
            use.observe_owner_stats({11: 39}, 12)
            self.assertEqual(use.observe_alarm(alarm(result), 13), 'conflict')
            self.assertTrue(use.public()['mp_observed'])
            self.assertFalse(use.public()['success_observed'])
            self.assertNotIn('damage', use.public())

    def test_miss_latches_only_without_conflicting_damage_death_or_mp(self):
        for first in ('mp', 'alarm', 'death', 'small_debit', 'recovery'):
            use = intent()
            if first in ('small_debit', 'recovery'):
                use.observe_owner_stats({11: 99 if first == 'small_debit' else 101}, 11)
            else:
                event(use, first, 11)
            status = 'rejected' if first == 'recovery' else 'conflict'
            self.assertEqual(use.observe_alarm(alarm(0, damage=object()), 12), status)
            self.assertEqual(event(use, 'alarm', 13), status)
            self.assertEqual('damage' in use.public(), first == 'alarm')

    def test_every_other_result_unconfirmed_and_failure_tail_never_read(self):
        for result, success_first in itertools.product(range(9, 256),
                                                      (False, True)):
            use = intent()
            if success_first:
                event(use, 'alarm', 11)
            self.assertEqual(use.observe_alarm(alarm(result, damage=object()), 12), 'unconfirmed')
            self.assertEqual(use.public()['raw_result'], result)
            self.assertEqual('damage' in use.public(), success_first)
            if success_first:
                self.assertEqual(use.public()['damage'], 1234)

    def test_duplicate_success_same_damage_waits_and_different_damage_conflicts(self):
        use = intent()
        for seq in range(11, 20):
            self.assertIsNone(event(use, 'alarm', seq))
        self.assertEqual(use.public()['damage'], 1234)
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.observe_alarm(alarm(damage=1235), 20), 'conflict')
        self.assertEqual(use.public()['damage'], 1234)
        self.assertEqual(event(use, 'mp', 21), 'conflict')

    def test_codec_to_intent_damage_is_retained(self):
        use = intent()
        event(use, 'mp', 11)
        self.assertEqual(use.observe_alarm(fireball_damage_alarm(packet(value=65535), 5), 12),
                         'confirmed')
        self.assertEqual(use.public()['damage'], 65535)

    def test_barrier_old_and_duplicate_sequences_all_channels(self):
        for first, second in itertools.permutations(('mp', 'alarm', 'death'), 2):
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
            event(use, 'mp', 11)
            event(use, 'alarm', 12)
            self.assertEqual(use.public(), intent().public())
            event(use, 'alarm', 13)
            self.assertEqual(event(use, 'mp', 14), 'confirmed')

    def test_stale_mp_does_not_change_adjacent_baseline(self):
        use = intent()
        use.observe_owner_stats({11: 104}, 12)
        use.observe_owner_stats({11: 100}, 11)
        use.observe_owner_stats({11: 39}, 13)
        self.assertEqual(event(use, 'alarm', 14), 'confirmed')

    def test_invalid_fresh_stats_atomic_including_mp_baseline(self):
        invalid = (None, [], {'11': 35}, {True: 1}, {-1: 1}, {14: 1},
                   {11: True}, {11: 35.0}, {11: -1}, {11: 65536},
                   {11: 104, 10: None})
        for values in invalid:
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_owner_stats(values, 11)
            self.assertEqual(use.public(), intent().public())
            use.observe_owner_stats({11: 35}, 11)
            self.assertEqual(event(use, 'alarm', 12), 'confirmed')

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
            for name in ('mp', 'alarm', 'death'):
                with self.assertRaises(ValueError):
                    event(use, name, seq)
        for seq in (0, 10):
            self.assertIsNone(use.observe_owner_stats(None, seq))
            self.assertIsNone(use.observe_alarm(None, seq))
            self.assertIsNone(use.observe_target_state(None, None, seq))
        self.assertEqual(use.public(), intent().public())

    def test_terminal_latch_for_all_methods_even_malformed(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            use = intent()
            if status == 'confirmed':
                event(use, 'mp', 11)
                event(use, 'alarm', 12)
            elif status == 'rejected':
                use.observe_alarm(alarm(7), 11)
            else:
                use.finish(status)
            saved = use.public()
            for call in (lambda: use.observe_owner_stats(None, None),
                         lambda: use.observe_alarm(None, None),
                         lambda: use.observe_target_state(None, None, None),
                         lambda: use.observe_alarm(alarm(damage=1), 99),
                         lambda: use.observe_alarm(alarm(2), 100),
                         lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), saved)

    def test_constructor_and_finish_bounds(self):
        for key, invalid in {
                'request_id': ('', 'x' * 81, 'a b', '中文', {}, b'id', None),
                'before_mp': (64, 65536, True, 100.0, '100', None),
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
        for status in ('confirmed', 'rejected', 'pending', None, [], True):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public()['status'], 'pending')

    def test_public_allowlist_and_input_output_isolation(self):
        target = intent().public()['target']
        use = intent(target=target)
        initial = use.public()
        self.assertEqual(set(initial), {'kind', 'request_id', 'skill', 'level', 'target',
            'expected', 'status', 'mp_observed', 'success_observed', 'death_observed'})
        parsed = alarm() | {'identity': b'ABCDE', 'opaque': [1], 'value': 9}
        values = {11: 104}
        before = copy.deepcopy((parsed, values))
        use.observe_alarm(parsed, 11)
        use.observe_owner_stats(values, 12)
        self.assertEqual((parsed, values), before)
        target['key'] = '4:23'
        parsed['damage'] = 1
        values[11] = 0
        public = use.public()
        self.assertEqual(set(public), set(initial) | {'raw_result', 'damage'})
        public['target']['entry_generation'] = 99
        public['expected']['mp'] = 0
        public['damage'] = 0
        self.assertEqual(use.public()['target'], initial['target'])
        self.assertEqual(use.public()['damage'], 1234)
        self.assertEqual(use.public()['expected'], {'mp': 100, 'cost': 65})
        self.assertEqual(use.observe_owner_stats({11: 39}, 13), 'confirmed')


if __name__ == '__main__':
    unittest.main()
