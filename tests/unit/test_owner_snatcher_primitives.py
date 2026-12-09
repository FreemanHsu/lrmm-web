"""T992 finite synthetic checks; no network, credentials or live game evidence."""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import check_owner_snatcher_configuration as checker
from owner_snatcher_profiles import (CURRENT_CONFIGURATION_VERIFIED,
                                     ORIGINAL_EVIDENCE, profile, validated_profile)
from owner_bind_profiles import profile as bind_profile
from owner_snatcher_codec import owner_snatcher_request, owner_snatcher_damage_alarm
from skill_cast import skill_alarm

ROOT = Path(__file__).resolve().parents[2]
ROWS = ((1, 20, 3, 5500), (2, 30, 8, 5500), (3, 40, 16, 5000),
        (4, 50, 26, 5000), (5, 60, 39, 4500), (6, 70, 55, 4500),
        (7, 80, 75, 4000))


def packet(caster=3, target=4, entity=22, result=1, skill=5, value=1234):
    return struct.pack('<BHBHH', 0x99, caster << 13 | target << 10 | entity,
                       result, skill, value)


class OwnerSnatcherProfileTests(unittest.TestCase):
    def test_seven_candidates_match_independent_original_bytes(self):
        raw = (ROOT / ORIGINAL_EVIDENCE).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), checker.SOURCE_SHA)
        source = json.loads(raw)
        self.assertFalse(CURRENT_CONFIGURATION_VERIFIED)
        self.assertFalse(source['current_configuration_verified'])
        self.assertFalse(source['live_verified'])
        self.assertEqual(source['property']['property']['effectIndex'], 0)
        self.assertEqual(len(source['data']), 7)
        for record, (level, mp, sp, cooldown) in zip(source['data'], ROWS):
            row = bytes.fromhex(record['hex'])
            self.assertEqual(hashlib.sha256(row).hexdigest(), record['sha256'])
            self.assertEqual(record['offset'], 400 + (level - 1) * 16)
            self.assertEqual(struct.unpack('<6BHII', row),
                             (255, 5, level, mp, 8, 0, sp, 0, cooldown))
            expected = dict(skill=5, level=level, target='monster', mp_cost=mp,
                            max_distance=8, duration_ms=0, cooldown_ms=cooldown)
            self.assertEqual(profile(level), expected)
            self.assertEqual(validated_profile(expected), expected)

    def test_explicit_level_and_exact_shape_types_only(self):
        class Integer(int):
            pass

        class Dictionary(dict):
            pass

        with self.assertRaises(TypeError):
            profile()
        for level in (None, True, False, -1, 0, 8, 1.0, '1', [], {}, Integer(1)):
            self.assertIsNone(profile(level))
        expected = profile(1)
        invalid = [None, {}, bind_profile(1), Dictionary(expected),
                   expected | {'verified': True}, expected | {'target': 'player'}]
        for key, value in expected.items():
            invalid.append({k: v for k, v in expected.items() if k != key})
            if type(value) is int:
                invalid.extend(expected | {key: v} for v in
                               (True, float(value), str(value), value + 1, Integer(value)))
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validated_profile(value)
        candidate = profile(2)
        validated = validated_profile(candidate)
        candidate['skill'] = 10
        validated['mp_cost'] = 0
        self.assertEqual(profile(2)['skill'], 5)
        self.assertEqual(profile(2)['mp_cost'], 30)


class OwnerSnatcherCodecTests(unittest.TestCase):
    def test_fixed_request_all_ids_and_strict_id_type(self):
        for entity in range(1024):
            self.assertEqual(owner_snatcher_request(entity),
                             bytes.fromhex('98030504') + entity.to_bytes(2, 'little')
                             + b'\0' * 5)
        class Integer(int):
            pass
        for entity in (-1, 1024, 65535, True, False, 0.0, '22', None, [], Integer(22)):
            with self.subTest(entity=entity), self.assertRaises(ValueError):
                owner_snatcher_request(entity)

    def test_success_nominal_damage_boundaries_and_generic_remains_opaque(self):
        for level in range(1, 8):
            for entity in (0, 22, 1023):
                for damage in (0, 1, 255, 256, 1234, 65535):
                    raw = packet(entity=entity, value=damage)
                    expected = dict(caster_kind=3, target_kind=4, target_id=entity,
                                    raw_result=1, skill=5)
                    self.assertEqual(skill_alarm(raw), expected)
                    self.assertEqual(owner_snatcher_damage_alarm(raw, profile(level)),
                                     expected | {'damage': damage})

    def test_all_failure_codes_and_unrelated_valid_alarms_keep_tail_opaque(self):
        for result in set(range(256)) - {1}:
            for tail in (0, 1, 0x1234, 65535):
                raw = packet(result=result, value=tail)
                self.assertEqual(owner_snatcher_damage_alarm(raw, profile(7)),
                                 skill_alarm(raw))
        for caster in range(4):
            for target in range(5):
                for skill in range(1, 32):
                    if (caster, target, skill) == (3, 4, 5):
                        continue
                    raw = packet(caster=caster, target=target, skill=skill)
                    self.assertEqual(owner_snatcher_damage_alarm(raw, profile(7)),
                                     skill_alarm(raw))

    def test_context_required_even_for_failure_or_unrelated_alarm(self):
        with self.assertRaises(TypeError):
            owner_snatcher_damage_alarm(packet())
        for context in (None, 7, {}, bind_profile(1), profile(1) | {'level': True},
                        profile(7) | {'mp_cost': 20}, profile(1) | {'verified': True}):
            for raw in (packet(), packet(result=0), packet(skill=8)):
                with self.assertRaises(ValueError):
                    owner_snatcher_damage_alarm(raw, context)

    def test_malformed_99_rejected_and_mutable_input_not_retained(self):
        raw = packet()
        malformed = [raw[:n] for n in range(8)] + [raw + b'\0', raw * 2]
        malformed += [bytes((op,)) + raw[1:] for op in range(256) if op != 0x99]
        malformed += [packet(caster=k) for k in range(4, 8)]
        malformed += [packet(target=k) for k in range(5, 8)]
        malformed += [packet(skill=k) for k in (0, 32, 255, 65535)]
        malformed += [None, True, 8, 8.0, raw.hex(), list(raw), memoryview(raw), {}]
        for value in malformed:
            with self.subTest(value=value), self.assertRaises(ValueError):
                owner_snatcher_damage_alarm(value, profile(1))
        mutable = bytearray(raw)
        parsed = owner_snatcher_damage_alarm(mutable, profile(1))
        self.assertEqual(mutable, raw)
        mutable[:] = b'\xff' * 8
        self.assertEqual(parsed['damage'], 1234)


class OwnerSnatcherConfigurationTests(unittest.TestCase):
    def test_fixed_contract_pin_and_overflow_query(self):
        contract = checker.contract()
        self.assertFalse(contract['executed'])
        self.assertTrue(contract['sql'].endswith('ORDER BY d.level LIMIT 8;'))
        self.assertTrue(checker.matches(contract['expected']))
        with patch.object(checker, 'SOURCE_SHA', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'skill5 contract changed'):
                checker.contract()

    def test_every_configuration_cell_rejects_drift_and_type_coercion(self):
        expected = checker.contract()['expected']
        # Exercise every level and all Data/Property/count/mask/learning columns.
        for row in range(7):
            for col in range(25):
                for value in (expected[row][col] + 1, None, -1, True,
                              float(expected[row][col]), str(expected[row][col])):
                    changed = copy.deepcopy(expected)
                    changed[row][col] = value
                    with self.subTest(row=row, col=col, value=value):
                        self.assertFalse(checker.matches(changed))

    def test_missing_duplicate_extra_reordered_and_wrong_row_shapes(self):
        expected = checker.contract()['expected']
        invalid = [None, {}, tuple(expected), expected[::-1],
                   expected + [expected[-1]], [expected[0]] * 7]
        for i in range(7):
            invalid.append(expected[:i] + expected[i + 1:])
            for row in (tuple(expected[i]), expected[i][:-1], expected[i] + [0]):
                changed = copy.deepcopy(expected)
                changed[i] = row
                invalid.append(changed)
        for rows in invalid:
            self.assertFalse(checker.matches(rows))

    def test_checker_uses_only_fixed_query_and_requires_logout_mocked(self):
        # No credential read, gateway check, subprocess or network is executed.
        output_root = ROOT / 'var/t992'
        output_root.mkdir(parents=True, exist_ok=True)
        for logged_out in (True, False):
            with tempfile.TemporaryDirectory(dir=output_root) as temporary:
                output = Path(temporary) / 'report.json'
                query = checker.contract()['sql']
                credentials = object()
                reply = dict(tabular_rows=checker.contract()['expected'],
                             console_logged_out=logged_out)
                with (patch('sys.argv', ['checker', '--setup-doc', 'unused',
                                        '--output', str(output), '--expected-epoch', '42']),
                      patch.object(checker, 'load_credentials', return_value=credentials),
                      patch.object(checker, 'offline') as offline,
                      patch.object(checker.subprocess, 'check_output', return_value='mock-sha\n'),
                      patch.object(checker, 'run_fixed_query', return_value=reply) as run,
                      patch('builtins.print')):
                    self.assertEqual(checker.main(), 0 if logged_out else 1)
                run.assert_called_once_with(credentials, query, allowed_queries=(query,))
                self.assertEqual(offline.call_count, 2)
                report = json.loads(output.read_text())
                self.assertIs(report['complete'], logged_out)
                self.assertTrue(report['source_hashes_stable'])
                self.assertFalse(report['actual_game_server'])


if __name__ == '__main__':
    unittest.main()
