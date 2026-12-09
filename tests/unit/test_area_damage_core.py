"""Synthetic skill13 configuration/codec/evidence tests; no real server claims."""
import _paths
import copy
import hashlib
import itertools
from pathlib import Path
import struct
import unittest

from area_damage_profiles import profile, validated_profile, CONFIGURATION_EVIDENCE, CONFIGURATION_SHA256
from area_damage_codec import area_damage_request, area_damage_result, area_damage_capture
from area_damage_intent import AreaDamage


TARGET = {'key': '4:22', 'resource': 419, 'entry_generation': 3}
ROWS = [{'kind': 4, 'id': 22, 'raw_result': 1, 'value': 65535},
        {'kind': 4, 'id': 23, 'raw_result': 1, 'value': 0},
        {'kind': 4, 'id': 24, 'raw_result': 14, 'value': 0},
        {'kind': 3, 'id': 8191, 'raw_result': 14, 'value': None}]


def packet(rows=((4, 22, 1, 65535),), *, source_kind=3, source_id=4095,
           target_kind=4, target_id=22, result=1, skill=13, level=1):
    return (struct.pack('<BHBHBHBH', 0x95, source_kind << 13 | source_id,
                        target_kind, target_id, result, skill, level, len(rows))
            + b''.join(struct.pack('<BHHB', raw, kind << 13 | entity, value, raw)
                       for kind, entity, raw, value in rows))


def intent(level=1, **changes):
    return AreaDamage(**({'request_id': 'area-1', 'target': TARGET, 'before_mp': 200,
                          'barrier': 10, 'source_id': 4095, 'profile': profile(level)} | changes))


def area(**changes):
    return {'source_kind': 3, 'source_id': 4095, 'target_kind': 4, 'target_id': 22,
            'raw_result': 1, 'skill': 13, 'level': 1, 'results': copy.deepcopy(ROWS)} | changes


def alarm(raw=0, **changes):
    return {'caster_kind': 3, 'target_kind': 4, 'target_id': 22,
            'skill': 13, 'raw_result': raw} | changes


class ProfilesAndCodecTests(unittest.TestCase):
    def test_pinned_profiles_and_detached_provider(self):
        self.assertEqual(hashlib.sha256((Path(_paths.ROOT)/CONFIGURATION_EVIDENCE).read_bytes()).hexdigest(),
                         CONFIGURATION_SHA256)
        for level, cost, cd in ((1, 70, 6000), (2, 100, 4500)):
            expected = dict(skill=13, level=level, target='monster', mp_cost=cost,
                            max_distance=8, target_range=4, cooldown_ms=cd, duration_ms=0)
            self.assertEqual(profile(level), expected)
            self.assertEqual(validated_profile(expected), expected)
            expected['mp_cost'] = 0
            self.assertEqual(profile(level)['mp_cost'], cost)
        for bad in (True, False, 0, 3, None, '1', 1.0):
            self.assertIsNone(profile(bad))
        for bad in (None, {}, profile(1)|{'level': True}, profile(2)|{'cooldown_ms': 5000},
                    profile(1)|{'mp_cost': 70.0}, profile(1)|{'extra': 0}):
            with self.assertRaises(ValueError):
                validated_profile(bad)

    def test_request_fixed_and_strict_identity(self):
        self.assertEqual(area_damage_request(22).hex(), '98030d0416000000000000')
        for entity in (0, 1, 1023):
            self.assertEqual(area_damage_request(entity), b'\x98\x03\x0d\x04'
                             + entity.to_bytes(2, 'little') + bytes(5))
        for bad in (True, False, -1, 1024, 8191, 1.0, '1', None):
            with self.assertRaises(ValueError):
                area_damage_request(bad)

    def test_full_identity_literal_vector_and_two_levels(self):
        body = bytes.fromhex('95ff7f04ffff010d0002020001ff9f3412010e012078560e')
        self.assertEqual(area_damage_result(body), dict(source_kind=3, source_id=8191,
            target_kind=4, target_id=65535, raw_result=1, skill=13, level=2,
            results=[dict(kind=4, id=8191, raw_result=1, value=4660),
                     dict(kind=1, id=1, raw_result=14, value=None)]))
        for kind, level in itertools.product(range(5), (1, 2)):
            parsed = area_damage_result(packet(((kind, 8191, 1, 123),), source_kind=kind,
                                               target_kind=kind, target_id=65535, level=level))
            self.assertEqual(parsed['source_kind'], kind)
            self.assertEqual(parsed['target_id'], 65535)
            self.assertEqual(parsed['results'][0]['id'], 8191)
            self.assertEqual(parsed['results'][0]['value'], 123 if kind == 4 else None)

    def test_public_value_and_capture_policy_all_codes(self):
        for total, kind, raw, value in itertools.product((1, 0, 255), range(5), range(256), (0, 1234)):
            body = packet(((kind, 8191, raw, value),), result=total)
            exposed = total == 1 and kind == 4 and (raw == 1 or (raw == 14 and value == 0))
            self.assertEqual(area_damage_result(body)['results'][0]['value'], value if exposed else None)
            capture = area_damage_capture(body)
            safe = body if exposed else body[:15] + bytes(2) + body[17:]
            self.assertEqual(capture, {'data': safe.hex(), 'redactions': [] if exposed else [
                {'offset': 15, 'length': 2, 'reason': 'unsupported_area_damage_value'}]})

    def test_exact_lengths_kinds_skill_levels_and_repeated_result(self):
        body = packet(((4, 22, 1, 1234), (0, 8191, 14, 0)))
        invalid = [body[:n] for n in range(len(body))] + [body+b'\0', body*2]
        invalid += [None, True, 18, '', body.hex(), list(body), memoryview(body), {}]
        invalid += [bytes([op])+body[1:] for op in (0, 0x94, 0x98, 0x99)]
        invalid += [packet(source_kind=k) for k in (5, 6, 7)]
        invalid += [packet(target_kind=k) for k in (5, 255)]
        invalid += [packet(((k, 0, 1, 0),)) for k in (5, 6, 7)]
        invalid += [packet(skill=s) for s in (0, 11, 12, 65535)]
        invalid += [packet(level=l) for l in (0, 3, 255)]
        invalid += [body[:-1]+b'\1', body[:10]+b'\1\0'+body[12:]]
        for bad in invalid:
            with self.assertRaises(ValueError):
                area_damage_result(bad)
            self.assertIsNone(area_damage_capture(bad))

    def test_empty_maximum_count_duplicate_order_and_input_isolation(self):
        for count in (0, 101, 65535):
            parsed = area_damage_result(packet(((4, 22, 1, 7),)*count))
            self.assertEqual(len(parsed['results']), count)
        body = bytearray(packet(((4, 22, 1, 7), (4, 22, 1, 8))))
        before = bytes(body)
        self.assertEqual([row['value'] for row in area_damage_result(body)['results']], [7, 8])
        area_damage_capture(body)
        self.assertEqual(bytes(body), before)


class IntentTests(unittest.TestCase):
    def test_both_levels_both_orders_empty_mixed_and_distinct_damage(self):
        for level, rows, order in itertools.product((1, 2), ([], ROWS, [ROWS[3]]),
                                                  itertools.permutations(('mp', 'area'))):
            use = intent(level)
            for seq, channel in enumerate(order, 11):
                result = (use.observe_area(area(level=level, results=rows), seq) if channel == 'area'
                          else use.observe_owner_stats({11: 200-profile(level)['mp_cost']}, seq))
                self.assertEqual(result, None if seq == 11 else 'confirmed')
            self.assertEqual(use.public(), dict(kind='area_damage', request_id='area-1', skill=13,
                level=level, target=TARGET, expected={'mp': 200, 'cost': profile(level)['mp_cost']},
                status='confirmed', mp_observed=True, area_observed=True, results=rows, raw_result=1))

    def test_decoded_wire_to_intent_supported_and_block_anomaly(self):
        for level in (1, 2):
            use = intent(level)
            body = packet(((4, 22, 1, 65535), (4, 23, 1, 0),
                           (4, 24, 14, 0), (3, 8191, 14, 321)), level=level)
            use.observe_area(area_damage_result(body), 11)
            self.assertEqual(use.public()['results'], ROWS)
            self.assertEqual(use.observe_owner_stats({11: 200-profile(level)['mp_cost']}, 12), 'confirmed')
            use = intent(level)
            anomalous = area_damage_result(packet(((4, 22, 14, 123),), level=level))
            self.assertIsNone(anomalous['results'][0]['value'])
            self.assertEqual(use.observe_area(anomalous, 11), 'unconfirmed')
            self.assertFalse(use.public()['area_observed'])

    def test_adjacent_mp_growth_and_no_snapshot_total_delta(self):
        for level in (1, 2):
            cost = profile(level)['mp_cost']
            use = intent(level)
            for seq, values in enumerate(({11: 204}, {10: 0}, {}, {11: 204-cost}, {11: 205-cost}), 11):
                use.observe_owner_stats(values, seq)
            self.assertEqual(use.observe_area(area(level=level), 16), 'confirmed')
            for values in ((204, 200-cost), (199, 200-cost), (200,), (200-cost-1,), (200-cost+1,)):
                use = intent(level)
                use.observe_area(area(level=level), 11)
                for seq, value in enumerate(values, 12):
                    self.assertIsNone(use.observe_owner_stats({11: value}, seq))
                self.assertFalse(use.public()['mp_observed'])

    def test_random_failure_no_same_mp_packet_and_opaque_alarm_tail(self):
        for stats in (None, {11: 201}, {10: 1}, {11: 200}):
            use = intent()
            if stats is not None:
                use.observe_owner_stats(stats, 11)
            self.assertEqual(use.observe_alarm(alarm(damage=object(), value=65535), 12), 'failed')
            public = use.public()
            self.assertEqual(public['failure_reason'], 'random_failure')
            self.assertEqual(public['raw_result'], 0)
            self.assertFalse(public['mp_observed'])
            self.assertFalse(public['area_observed'])
            self.assertEqual(public['results'], [])
            self.assertNotIn('damage', public)
            self.assertEqual(use.finish('unconfirmed'), 'failed')
            use.observe_area(area(), 13)
            use.observe_owner_stats({11: 130}, 14)
            self.assertEqual(use.public(), public)

    def test_alarm_full_result_domain_and_evidence_conflicts(self):
        for raw, first in itertools.product(range(256), (None, 'mp', 'area')):
            use = intent()
            if first == 'mp':
                use.observe_owner_stats({11: 130}, 11)
            if first == 'area':
                use.observe_area(area(), 11)
            expected = ('conflict' if first else ('failed' if raw == 0 else 'rejected')) if raw == 0 or 2 <= raw <= 8 else 'unconfirmed'
            self.assertEqual(use.observe_alarm(alarm(raw), 12), expected, (raw, first))
            self.assertEqual(use.public().get('failure_reason'), 'random_failure' if expected == 'failed' else None)
            self.assertEqual(use.public()['results'], ROWS if first == 'area' else [])

    def test_first_95_frozen_duplicate_unchanged_then_changed_conflict(self):
        for change in (dict(results=[]), dict(results=list(reversed(ROWS))),
                       dict(results=[ROWS[0]|{'value': 7}, *ROWS[1:]]), dict(raw_result=0),
                       dict(results=ROWS+[ROWS[0]])):
            use = intent()
            use.observe_area(area(), 11)
            first = use.public()
            self.assertIsNone(use.observe_area(area(), 12))
            self.assertEqual(use.public(), first)
            self.assertEqual(use.observe_area(area(**change), 13), 'conflict')
            self.assertEqual(use.public(), first | {'status': 'conflict'})
            use.observe_owner_stats({11: 130}, 14)
            self.assertEqual(use.public(), first | {'status': 'conflict'})

    def test_unknown_duplicate_and_invalid_block_value_do_not_confirm(self):
        cases = [area(raw_result=raw) for raw in range(256) if raw != 1]
        cases += [area(results=[ROWS[0]|{'raw_result': raw}]) for raw in range(256) if raw not in (1, 14)]
        cases += [area(results=[ROWS[0], ROWS[0]]), area(results=[ROWS[2]|{'value': None}]),
                  area(results=[ROWS[2]|{'value': 5}])]
        for parsed in cases:
            use = intent()
            use.observe_owner_stats({11: 130}, 11)
            self.assertEqual(use.observe_area(parsed, 12), 'unconfirmed')
            self.assertFalse(use.public()['area_observed'])
        use = intent()
        use.observe_area(area(results=[ROWS[0], ROWS[0]|{'kind': 0}]), 11)
        self.assertEqual(use.observe_owner_stats({11: 130}, 12), 'confirmed')
        self.assertIsNone(use.public()['results'][1]['value'])

    def test_unrelated_identity_level_and_shared_rx_watermark(self):
        changes = ({'source_kind': 0}, {'source_id': 1023}, {'target_kind': 3},
                   {'target_id': 65535}, {'skill': 12}, {'level': 2})
        for change in changes:
            use = intent()
            self.assertIsNone(use.observe_area(area(**change), 12))
            use.observe_area(area(), 12)
            use.observe_owner_stats({11: 130}, 11)
            self.assertEqual(use.public(), intent().public())
        for unrelated in (lambda u: u.observe_owner_stats({}, 12),
                          lambda u: u.observe_area(area(source_id=0), 12),
                          lambda u: u.observe_alarm(alarm(skill=11), 12)):
            use = intent()
            unrelated(use)
            for seq in (0, 10, 11, 12):
                use.observe_area(None, seq)
                use.observe_alarm(None, seq)
                use.observe_owner_stats(None, seq)
            self.assertEqual(use.public(), intent().public())

    def test_invalid_fresh_input_atomic_including_sequence_and_mp_baseline(self):
        calls = [lambda u: u.observe_owner_stats({11: 204, 10: None}, 11),
                 lambda u: u.observe_owner_stats({11: True}, 11),
                 lambda u: u.observe_owner_stats({14: 0}, 11),
                 lambda u: u.observe_area(area(results=None), 11),
                 lambda u: u.observe_area(area(results=[ROWS[0], None]), 11),
                 lambda u: u.observe_area(area(results=[ROWS[0]|{'value': None}]), 11)]
        for key, vals in {'source_kind': (5, True), 'source_id': (-1, 8192),
                          'target_kind': (-1, 5), 'target_id': (65536, None),
                          'raw_result': (True, 256), 'skill': (0, 32), 'level': (-1, 256)}.items():
            for value in vals:
                calls.append(lambda u, k=key, v=value: u.observe_area(area(**{k: v}), 11))
        for key, vals in {'kind': (5, True), 'id': (-1, 8192), 'raw_result': (-1, 256),
                          'value': (True, -1, 65536, 2.0, '2')}.items():
            for value in vals:
                calls.append(lambda u, k=key, v=value: u.observe_area(area(results=[ROWS[0], ROWS[1]|{k: v}]), 11))
        for key, vals in {'caster_kind': (4, True), 'target_kind': (5, -1),
                          'target_id': (1024, None), 'skill': (0, 32), 'raw_result': (-1, 256)}.items():
            for value in vals:
                calls.append(lambda u, k=key, v=value: u.observe_alarm(alarm(**{k: v}), 11))
        for call in calls:
            use = intent()
            with self.assertRaises(ValueError):
                call(use)
            self.assertEqual(use.public(), intent().public())
            use.observe_owner_stats({11: 130}, 11)
            self.assertEqual(use.observe_area(area(), 12), 'confirmed')
        for seq in (-1, True, 11.0, None):
            for call in (lambda u: u.observe_owner_stats({}, seq), lambda u: u.observe_area(area(), seq),
                         lambda u: u.observe_alarm(alarm(), seq)):
                with self.assertRaises(ValueError):
                    call(intent())

    def test_input_public_isolation_and_no_entity_projection(self):
        target, config = copy.deepcopy(TARGET), profile(1)
        use = intent(target=target, profile=config)
        target['key'] = '4:23'
        config['mp_cost'] = 0
        parsed = area()
        parsed['results'][0]['target'] = {'key': '4:999'}
        original = copy.deepcopy(parsed)
        use.observe_area(parsed, 11)
        self.assertEqual(parsed, original)
        parsed['results'][0]['value'] = 0
        public = use.public()
        public['results'][0]['value'] = 1
        public['target']['entry_generation'] = 99
        self.assertEqual(use.public()['results'], ROWS)
        self.assertEqual(use.public()['target'], TARGET)
        self.assertEqual(use.public()['expected'], {'mp': 200, 'cost': 70})

    def test_missing_evidence_recovery_and_terminal_receipts_never_backfilled(self):
        for first in (None, 'mp', 'area'):
            use = intent()
            if first == 'mp': use.observe_owner_stats({11: 130}, 11)
            if first == 'area': use.observe_area(area(), 11)
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
            before = use.public()
            use.observe_area(area(), 12)
            use.observe_owner_stats({11: 130}, 13)
            self.assertEqual(use.public(), before)
        for status in ('confirmed', 'failed', 'rejected', 'conflict', 'unconfirmed'):
            use = intent()
            if status == 'confirmed':
                use.observe_area(area(), 11)
                use.observe_owner_stats({11: 130}, 12)
            elif status in ('failed', 'rejected'):
                use.observe_alarm(alarm(0 if status == 'failed' else 2), 11)
            else: use.finish(status)
            before = use.public()
            self.assertEqual(use.observe_area(None, None), status)
            self.assertEqual(use.observe_alarm(None, None), status)
            self.assertEqual(use.observe_owner_stats(None, None), status)
            self.assertEqual(use.finish(None), status)
            self.assertEqual(use.public(), before)

    def test_constructor_and_finish_strict_bounds(self):
        for key, vals in {'request_id': ('', 'x'*81, '中文', 'a b', None),
                          'before_mp': (69, 65536, True, 200.0), 'barrier': (-1, True, 10.0),
                          'source_id': (-1, 8192, True), 'profile': (None, {}, profile(2)|{'mp_cost': 70})}.items():
            for value in vals:
                with self.assertRaises(ValueError): intent(**{key: value})
        for key, vals in {'key': ('4:01', '4:1024', '3:22', '4:１', '4:1\n'),
                          'resource': (0, 65536, True), 'entry_generation': (0, True, 2**53)}.items():
            for value in vals:
                with self.assertRaises(ValueError): intent(target=TARGET|{key: value})
        for status in ('confirmed', 'rejected', 'failed', None):
            with self.assertRaises(ValueError): intent().finish(status)
        for level in (1, 2):
            for before in (profile(level)['mp_cost'], 65535):
                use = intent(level, before_mp=before)
                use.observe_owner_stats({11: before-profile(level)['mp_cost']}, 11)
                self.assertEqual(use.observe_area(area(level=level), 12), 'confirmed')


if __name__ == '__main__':
    unittest.main()
