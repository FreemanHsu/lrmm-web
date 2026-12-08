"""Fixed4/lv6 receipt evidence, distinct from partial monster observations."""
import _paths
import copy
import itertools
import unittest

from monster_stun_intent import MonsterStun
from test_monster_stun_codec import alarm


TARGET = {'key': '4:22', 'resource': 269, 'entry_generation': 3}


def intent(**changes):
    return MonsterStun(**({'request_id': 'stun-1', 'target': TARGET,
                          'before_mp': 100, 'barrier': 10} | changes))


def observe(use, channel, seq):
    if channel == 'mp':
        return use.observe_owner_stats({11: 10}, seq)
    if channel == 'death':
        return use.observe_target_state(3, 1, seq)
    return use.observe_alarm(alarm(), seq)


class MonsterStunIntentTests(unittest.TestCase):
    def test_confirmation_both_orders_no_45_hp_or_damage(self):
        for order in itertools.permutations(('mp', 'alarm')):
            use = intent()
            self.assertIsNone(observe(use, order[0], 11))
            self.assertEqual(observe(use, order[1], 12), 'confirmed')
            self.assertEqual(use.public(), {'kind': 'monster_stun', 'request_id': 'stun-1',
                'skill': 4, 'level': 6, 'target': TARGET, 'expected': {'mp': 100, 'cost': 90},
                'status': 'confirmed', 'mp_observed': True, 'success_observed': True,
                'death_observed': False, 'raw_result': 1})

    def test_same_generation_death_optional_and_not_cancellation(self):
        for order in itertools.permutations(('death', 'mp', 'alarm')):
            use = intent()
            for seq, channel in enumerate(order, 11):
                observe(use, channel, seq)
            self.assertEqual(use.public()['status'], 'confirmed')
            # Terminal receipts latch, so death after confirmation is not backfilled.
            self.assertEqual(use.public()['death_observed'], order[-1] != 'death')
        for generation, status in ((2, 1), (4, 1), (3, 0), (3, 255)):
            use = intent()
            use.observe_target_state(generation, status, 11)
            self.assertFalse(use.public()['death_observed'])

    def test_partial_and_replacement_never_backfill_ack(self):
        for channels in ((), ('alarm',), ('mp',), ('death',), ('alarm', 'death')):
            use = intent()
            for seq, channel in enumerate(channels, 11):
                observe(use, channel, seq)
            self.assertEqual(use.public()['status'], 'pending')
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
            saved = use.public()
            for channel in ('mp', 'alarm', 'death'):
                self.assertEqual(observe(use, channel, 99), 'unconfirmed')
            self.assertEqual(use.public(), saved)
        new = intent(target=TARGET | {'entry_generation': 4}, barrier=99)
        observe(new, 'alarm', 98)
        self.assertFalse(new.public()['success_observed'])

    def test_natural_growth_adjacent_debit_and_latched_evidence(self):
        use = intent()
        for seq, values in enumerate(({11: 104}, {10: 0}, {}, {11: 14}, {11: 20}), 11):
            use.observe_owner_stats(values, seq)
        self.assertEqual(use.observe_alarm(alarm(), 16), 'confirmed')
        self.assertEqual(use.public()['expected'], {'mp': 100, 'cost': 90})
        for values in ((104, 10), (50, 10), (99, 10), (100,), (0,), (11,), (9,)):
            use = intent()
            use.observe_alarm(alarm(), 11)
            for seq, value in enumerate(values, 12):
                self.assertIsNone(use.observe_owner_stats({11: value}, seq))
            self.assertFalse(use.public()['mp_observed'])
        for mp in (90, 65535):
            use = intent(before_mp=mp)
            use.observe_owner_stats(dict.fromkeys(range(14), 65535) | {11: mp - 90}, 11)
            self.assertEqual(use.observe_alarm(alarm(), 12), 'confirmed')

    def test_rejections_and_all_other_results_keep_existing_policy(self):
        for result, first in itertools.product(range(256), (None, 'mp', 'alarm')):
            use = intent()
            if first:
                observe(use, first, 11)
            actual = use.observe_alarm(alarm(result), 12)
            expected = ('confirmed' if first == 'mp' else None) if result == 1 else (
                ('conflict' if first else 'rejected') if 2 <= result <= 8 else 'unconfirmed')
            self.assertEqual(actual, expected, (result, first))
            self.assertNotIn('damage', use.public())
            self.assertNotIn('value', use.public())
            if result != 1 and first != 'alarm':
                self.assertFalse(use.public()['success_observed'])

    def test_duplicate_success_and_opaque_fields_never_become_damage(self):
        use = intent()
        for seq in range(11, 15):
            use.observe_alarm(alarm(value=seq) | {'damage': object(), 'value': object()}, seq)
        self.assertTrue(use.public()['success_observed'])
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(use.observe_owner_stats({11: 10}, 15), 'confirmed')
        self.assertNotIn('damage', use.public())

    def test_all_channels_share_watermark_and_ignore_old_malformed(self):
        for first, second in itertools.permutations(('mp', 'alarm', 'death'), 2):
            use = intent()
            observe(use, first, 12)
            saved = use.public()
            for seq in (0, 10, 11, 12):
                observe(use, second, seq)
                use.observe_owner_stats(None, seq)
                use.observe_alarm(None, seq)
                use.observe_target_state(None, None, seq)
            self.assertEqual(use.public(), saved)
        for unrelated in (lambda u: u.observe_owner_stats({}, 12),
                          lambda u: u.observe_alarm(alarm() | {'skill': 8}, 12),
                          lambda u: u.observe_target_state(4, 1, 12)):
            use = intent()
            unrelated(use)
            observe(use, 'alarm', 12)
            observe(use, 'mp', 11)
            self.assertEqual(use.public(), intent().public())

    def test_unrelated_alarm_never_confirms_or_rejects(self):
        for change in ({'caster_kind': 0}, {'caster_kind': 2}, {'target_kind': 3},
                       {'target_id': 23}, {'skill': 8}, {'skill': 11}):
            use = intent()
            for seq, result in enumerate(range(256), 11):
                self.assertIsNone(use.observe_alarm(alarm(result) | change, seq))
            self.assertEqual(use.public(), intent().public())

    def test_invalid_fresh_inputs_atomic_including_watermark_and_mp(self):
        calls = [lambda u: u.observe_owner_stats({11: 104, 10: None}, 11),
                 lambda u: u.observe_owner_stats({11: True}, 11),
                 lambda u: u.observe_owner_stats({14: 0}, 11),
                 lambda u: u.observe_owner_stats({11: -1}, 11),
                 lambda u: u.observe_owner_stats({11: 65536}, 11),
                 lambda u: u.observe_target_state(2 ** 53, 1, 11),
                 lambda u: u.observe_target_state(3, True, 11)]
        for key, bad in {'caster_kind': (4, True), 'target_kind': (5, -1),
                         'target_id': (1024, None), 'skill': (0, 32),
                         'raw_result': (-1, 256)}.items():
            for value in bad:
                calls.append(lambda u, k=key, v=value: u.observe_alarm(alarm() | {k: v}, 11))
        for call in calls:
            use = intent()
            with self.assertRaises(ValueError):
                call(use)
            self.assertEqual(use.public(), intent().public())
            observe(use, 'mp', 11)
            self.assertEqual(observe(use, 'alarm', 12), 'confirmed')
        for sequence in (-1, True, 11.0, None):
            for channel in ('mp', 'alarm', 'death'):
                with self.assertRaises(ValueError):
                    observe(intent(), channel, sequence)

    def test_constructor_bounds_finish_and_public_isolation(self):
        for key, bad in {'request_id': ('', 'x' * 81, '中文', 'a b', None),
                         'before_mp': (89, 65536, True, 100.0),
                         'barrier': (-1, True, 1.0)}.items():
            for value in bad:
                with self.assertRaises(ValueError):
                    intent(**{key: value})
        for key, bad in {'key': ('4:01', '4:1024', '3:22', '4:１', '4:1\n'),
                         'resource': (0, 65536, True),
                         'entry_generation': (0, True, 2 ** 53)}.items():
            for value in bad:
                with self.assertRaises(ValueError):
                    intent(target=TARGET | {key: value})
        target = copy.deepcopy(TARGET)
        use = intent(target=target)
        target['key'] = '4:23'
        public = use.public()
        public['target']['entry_generation'] = 99
        public['expected']['mp'] = 0
        self.assertEqual(use.public(), intent().public())
        for bad in ('confirmed', 'rejected', None):
            with self.assertRaises(ValueError):
                use.finish(bad)
        for status in ('unconfirmed', 'conflict'):
            use = intent()
            use.finish(status)
            self.assertEqual(use.observe_alarm(None, None), status)
            self.assertEqual(use.observe_owner_stats(None, None), status)
            self.assertEqual(use.observe_target_state(None, None, None), status)
            self.assertEqual(use.finish(None), status)


if __name__ == '__main__':
    unittest.main()
