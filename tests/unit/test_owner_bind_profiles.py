"""T951 original archive/profile checks; no current deployment permission."""
import _paths
import hashlib
import json
from pathlib import Path
import struct
import unittest

from owner_bind_profiles import (CURRENT_CONFIGURATION_VERIFIED, ORIGINAL_EVIDENCE,
                                 profile, validated_profile)
from owner_weaken_profiles import profile as weaken_profile

ROOT = Path(__file__).resolve().parents[2]
ROWS = ((1, 40, 5, 5500, 6000), (2, 50, 15, 6000, 6500),
        (3, 60, 25, 6500, 7000), (4, 70, 40, 7000, 7500),
        (5, 80, 55, 7500, 8000))


class OwnerBindProfileTests(unittest.TestCase):
    def test_profiles_match_independent_t949_raw_rows(self):
        source = json.loads((ROOT / ORIGINAL_EVIDENCE).read_bytes())
        self.assertFalse(CURRENT_CONFIGURATION_VERIFIED)
        self.assertFalse(source['current_configuration_verified'])
        self.assertFalse(source['live_verified'])
        self.assertEqual(len(source['rows']), 5)
        self.assertEqual(source['property']['data']['effectIndex'], 7)
        self.assertEqual(source['property']['data']['effectingStat'], 10)
        for record, (level, mp, sp, duration, cooldown) in zip(source['rows'], ROWS):
            raw = bytes.fromhex(record['hex'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), record['sha256'])
            self.assertEqual(record['offset'], 832 + 16 * (level - 1))
            self.assertEqual(struct.unpack('<6BHII', raw),
                             (255, 10, level, mp, 8, 0, sp, duration, cooldown))
            expected = dict(skill=10, level=level, target='monster', mp_cost=mp,
                            max_distance=8, duration_ms=duration, cooldown_ms=cooldown)
            self.assertEqual(profile(level), expected)
            self.assertEqual(validated_profile(expected), expected)

    def test_no_default_level_or_cross_skill_or_coerced_profile(self):
        with self.assertRaises(TypeError):
            profile()
        for level in (None, False, True, 0, 6, -1, 1.0, '1', [], {}):
            self.assertIsNone(profile(level))
        expected = profile(1)
        invalid = [None, {}, weaken_profile(1), expected | {'verified': True},
                   expected | {'target': 'player'}, expected | {'skill': 11}]
        for key, value in expected.items():
            invalid.append({k: v for k, v in expected.items() if k != key})
            if type(value) is int:
                invalid.extend((expected | {key: True}, expected | {key: float(value)},
                                expected | {key: str(value)}, expected | {key: value + 1}))
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validated_profile(value)

    def test_candidates_and_validation_results_are_independent(self):
        candidate = profile(2)
        validated = validated_profile(candidate)
        validated['mp_cost'] = 0
        candidate['skill'] = 9
        self.assertEqual(profile(2)['mp_cost'], 50)
        self.assertEqual(profile(2)['skill'], 10)


if __name__ == '__main__':
    unittest.main()
