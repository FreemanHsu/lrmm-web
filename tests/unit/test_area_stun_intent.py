"""Synthetic area-stun observations; no session or live-game claims."""
import _paths
import copy
import itertools
import unittest

from area_stun_intent import AreaStun
from area_stun_profiles import profile
from area_skill import area_stun_result
from test_area_skill import packet


TARGET = {'key': '4:22', 'resource': 419, 'entry_generation': 3}
ROWS = [{'kind': 4, 'id': 23, 'raw_result': 1}, {'kind': 3, 'id': 8191, 'raw_result': 14}]


def intent(**changes):
    return AreaStun(**({'request_id': 'area-1', 'target': TARGET, 'before_mp': 200,
                       'barrier': 10, 'source_id': 4095} | changes))


def area(**changes):
    return {'source_kind': 3, 'source_id': 4095, 'target_kind': 4, 'target_id': 22,
            'raw_result': 1, 'skill': 11, 'level': 1, 'results': copy.deepcopy(ROWS)} | changes


def alarm(result=2, **changes):
    return {'caster_kind': 3, 'target_kind': 4, 'target_id': 22,
            'skill': 11, 'raw_result': result} | changes


def observe(use, channel, seq):
    if channel == 'mp':
        return use.observe_owner_stats({11: 90}, seq)
    if channel == 'area':
        return use.observe_area(area(), seq)
    return use.observe_alarm(alarm(skill=4), seq)


class AreaStunTests(unittest.TestCase):
    def test_dual_evidence_both_orders_empty_and_mixed_not_group_success(self):
        for rows, order in itertools.product(([], ROWS, [ROWS[1]]),
                                            itertools.permutations(('mp', 'area'))):
            use = intent()
            for seq, channel in enumerate(order, 11):
                result = (use.observe_area(area(results=rows), seq) if channel == 'area'
                          else observe(use, channel, seq))
                self.assertEqual(result, None if seq == 11 else 'confirmed')
            self.assertEqual(use.public(), {'kind': 'area_stun', 'request_id': 'area-1',
                'skill': 11, 'level': 1, 'target': TARGET, 'expected': {'mp': 200, 'cost': 110},
                'status': 'confirmed', 'mp_observed': True, 'area_observed': True,
                'results': rows, 'raw_result': 1})

    def test_wire_decoded_13_bit_source_and_nonmonster_target_rows(self):
        use = intent(source_id=8191, target=TARGET | {'key': '4:1023'})
        parsed = area_stun_result(packet(((0, 8191, 1, 65535), (4, 1024, 14, 1234)),
                                         source_id=8191, target_id=1023))
        use.observe_area(parsed, 11)
        self.assertEqual(use.observe_owner_stats({11: 90}, 12), 'confirmed')
        self.assertEqual(use.public()['results'], [{'kind': 0, 'id': 8191, 'raw_result': 1},
                                                 {'kind': 4, 'id': 1024, 'raw_result': 14}])

    def test_natural_growth_adjacent_debit_and_evidence_latching(self):
        use = intent()
        for seq, values in enumerate(({11: 204}, {10: 0}, {}, {11: 94}, {11: 100}), 11):
            use.observe_owner_stats(values, seq)
        self.assertEqual(observe(use, 'area', 16), 'confirmed')
        self.assertEqual(use.public()['expected'], {'mp': 200, 'cost': 110})
        for values in ((204, 90), (199, 90), (100, 90), (200,), (0,), (89,), (91,)):
            use = intent()
            observe(use, 'area', 11)
            for seq, value in enumerate(values, 12):
                self.assertIsNone(use.observe_owner_stats({11: value}, seq))
            self.assertFalse(use.public()['mp_observed'])
        for before in (110, 65535):
            use = intent(before_mp=before)
            use.observe_owner_stats({11: before-110}, 11)
            self.assertEqual(observe(use, 'area', 12), 'confirmed')

    def test_all_99_results_never_supply_area_confirmation(self):
        for raw, first in itertools.product(range(256), (None, 'mp', 'area')):
            use = intent()
            if first:
                observe(use, first, 11)
            expected = ('conflict' if first else 'rejected') if 2 <= raw <= 8 else 'unconfirmed'
            self.assertEqual(use.observe_alarm(alarm(raw), 12), expected, (raw, first))
            self.assertEqual(use.public()['area_observed'], first == 'area')
            frozen = use.public()
            observe(use, 'area', 13)
            observe(use, 'mp', 14)
            self.assertEqual(use.public(), frozen)

    def test_unknown_header_and_rows_remain_unconfirmed_diagnostics(self):
        for raw in range(256):
            if raw != 1:
                use = intent()
                observe(use, 'mp', 11)
                self.assertEqual(use.observe_area(area(raw_result=raw), 12), 'unconfirmed')
                self.assertEqual(use.public()['raw_result'], raw)
                self.assertEqual(use.public()['results'], ROWS)
                self.assertFalse(use.public()['area_observed'])
            if raw not in (1, 14):
                rows = ROWS + [{'kind': 2, 'id': 1024, 'raw_result': raw}]
                use = intent()
                self.assertEqual(use.observe_area(area(results=rows), 11), 'unconfirmed')
                self.assertEqual(use.public()['results'], rows)
                self.assertFalse(use.public()['area_observed'])
                self.assertEqual(observe(use, 'mp', 12), 'unconfirmed')

    def test_duplicate_identity_defensive_not_protocol_invalid(self):
        for second in (1, 14):
            rows = [ROWS[0], ROWS[0] | {'raw_result': second}]
            use = intent()
            self.assertEqual(use.observe_area(area(results=rows), 11), 'unconfirmed')
            self.assertEqual(use.public()['results'], rows)
        # Same numeric ID with different kinds is not the same identity.
        use = intent()
        use.observe_area(area(results=[ROWS[0], ROWS[0] | {'kind': 3}]), 11)
        self.assertEqual(observe(use, 'mp', 12), 'confirmed')

    def test_repeated_packet_idempotent_but_changed_list_is_ambiguous(self):
        use = intent()
        for seq in range(11, 15):
            self.assertIsNone(observe(use, 'area', seq))
        self.assertEqual(observe(use, 'mp', 15), 'confirmed')
        use = intent()
        observe(use, 'area', 11)
        self.assertEqual(use.observe_area(area(results=[]), 12), 'unconfirmed')
        self.assertEqual(observe(use, 'mp', 13), 'unconfirmed')

    def test_other_source_center_skill_or_level_never_matches(self):
        changes = ({'source_kind': 0}, {'source_kind': 4}, {'source_id': 1023},
                   {'target_kind': 3}, {'target_id': 65535}, {'skill': 4}, {'level': 2})
        for change, raw in itertools.product(changes, (0, 1, 2, 14, 255)):
            use = intent()
            self.assertIsNone(use.observe_area(area(raw_result=raw, **change), 11))
            self.assertEqual(use.public(), intent().public())
        for change in ({'caster_kind': 0}, {'target_kind': 3}, {'target_id': 23}, {'skill': 4}):
            use = intent()
            for seq, raw in enumerate(range(256), 11):
                self.assertIsNone(use.observe_alarm(alarm(raw, **change), seq))
            self.assertEqual(use.public(), intent().public())

    def test_all_channels_share_watermark_old_malformed_ignored(self):
        for first, second in itertools.permutations(('mp', 'area', 'alarm'), 2):
            use = intent()
            observe(use, first, 12)
            saved = use.public()
            for seq in (0, 10, 11, 12):
                observe(use, second, seq)
                use.observe_owner_stats(None, seq)
                use.observe_area(None, seq)
                use.observe_alarm(None, seq)
            self.assertEqual(use.public(), saved)
        for unrelated in (lambda u: u.observe_owner_stats({}, 12),
                          lambda u: u.observe_area(area(source_id=1), 12),
                          lambda u: u.observe_alarm(alarm(skill=4), 12)):
            use = intent()
            unrelated(use)
            observe(use, 'area', 12)
            observe(use, 'mp', 11)
            self.assertEqual(use.public(), intent().public())

    def test_bad_fresh_input_atomic_including_watermark_and_mp_baseline(self):
        calls = [lambda u: u.observe_owner_stats({11: 204, 10: None}, 11),
                 lambda u: u.observe_owner_stats({11: True}, 11),
                 lambda u: u.observe_owner_stats({14: 0}, 11),
                 lambda u: u.observe_owner_stats({11: 65536}, 11),
                 lambda u: u.observe_area(area(results=None), 11),
                 lambda u: u.observe_area(area(results=()), 11),
                 lambda u: u.observe_area(area(results=[ROWS[0], None]), 11)]
        for key, bad in {'source_kind': (5, True), 'source_id': (-1, 8192),
                         'target_kind': (-1, 5), 'target_id': (65536, None),
                         'raw_result': (True, 256), 'skill': (0, 32),
                         'level': (-1, 256)}.items():
            for value in bad:
                calls.append(lambda u, k=key, v=value: u.observe_area(area(**{k: v}), 11))
        for key, bad in {'kind': (5, True), 'id': (-1, 8192), 'raw_result': (-1, 256)}.items():
            for value in bad:
                calls.append(lambda u, k=key, v=value:
                    u.observe_area(area(results=[ROWS[0], ROWS[1] | {k: v}]), 11))
        for key, bad in {'caster_kind': (4, True), 'target_kind': (5, -1),
                         'target_id': (1024, None), 'skill': (0, 32),
                         'raw_result': (-1, 256)}.items():
            for value in bad:
                calls.append(lambda u, k=key, v=value: u.observe_alarm(alarm(**{k: v}), 11))
        for call in calls:
            use = intent()
            with self.assertRaises(ValueError):
                call(use)
            self.assertEqual(use.public(), intent().public())
            observe(use, 'mp', 11)
            self.assertEqual(observe(use, 'area', 12), 'confirmed')
        for seq, channel in itertools.product((-1, True, 11.0, None), ('mp', 'area', 'alarm')):
            with self.assertRaises(ValueError):
                observe(intent(), channel, seq)

    def test_no_input_mutation_no_opaque_output_and_public_deepcopy(self):
        target, config = copy.deepcopy(TARGET), profile()
        use = intent(target=target, profile=config)
        target['key'] = '4:23'
        config['mp_cost'] = 0
        parsed = area()
        parsed['value'] = 65535
        parsed['results'][0]['value'] = 1234
        parsed['results'][0]['target'] = {'key': '4:999'}
        saved = copy.deepcopy(parsed)
        use.observe_area(parsed, 11)
        self.assertEqual(parsed, saved)
        parsed['results'][0]['id'] = 0
        public = use.public()
        self.assertEqual(public['results'], ROWS)
        public['results'][0]['id'] = 1
        public['target']['entry_generation'] = 99
        public['expected']['mp'] = 0
        self.assertEqual(use.public()['results'], ROWS)
        self.assertEqual(use.public()['target'], TARGET)
        self.assertEqual(use.public()['expected'], {'mp': 200, 'cost': 110})

    def test_missing_evidence_finish_and_terminal_receipts_never_backfilled(self):
        for channels in ((), ('mp',), ('area',)):
            use = intent()
            for seq, channel in enumerate(channels, 11):
                observe(use, channel, seq)
            self.assertEqual(use.public()['status'], 'pending')
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
            saved = use.public()
            for channel in ('mp', 'area', 'alarm'):
                self.assertEqual(observe(use, channel, 99), 'unconfirmed')
            self.assertEqual(use.public(), saved)
        for status in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            use = intent()
            if status == 'confirmed':
                observe(use, 'area', 11)
                observe(use, 'mp', 12)
            elif status == 'rejected':
                use.observe_alarm(alarm(), 11)
            else:
                use.finish(status)
            saved = use.public()
            self.assertEqual(use.observe_area(None, None), status)
            self.assertEqual(use.observe_alarm(None, None), status)
            self.assertEqual(use.observe_owner_stats(None, None), status)
            self.assertEqual(use.finish(None), status)
            self.assertEqual(use.public(), saved)

    def test_constructor_finish_bounds_and_fixed_trusted_profile(self):
        for key, bad in {'request_id': ('', 'x'*81, '中文', 'a b', None),
                         'before_mp': (109, 65536, True, 200.0),
                         'barrier': (-1, True, 10.0), 'source_id': (-1, 8192, True)}.items():
            for value in bad:
                with self.assertRaises(ValueError):
                    intent(**{key: value})
        for key, bad in {'key': ('4:01', '4:1024', '3:22', '4:１', '4:1\n'),
                         'resource': (0, 65536, True),
                         'entry_generation': (0, True, 2**53)}.items():
            for value in bad:
                with self.assertRaises(ValueError):
                    intent(target=TARGET | {key: value})
        for config in ({}, profile() | {'mp_cost': 90}, profile() | {'level': True},
                       profile() | {'extra': 1}):
            with self.assertRaises(ValueError):
                intent(profile=config)
        for status in ('confirmed', 'rejected', None):
            with self.assertRaises(ValueError):
                intent().finish(status)


if __name__ == '__main__':
    unittest.main()
