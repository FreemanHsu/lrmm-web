"""Fixed two-level capability; current configuration is not a live cast."""
import _paths
import hashlib
import pathlib
import unittest

from area_heal_profiles import (profile, validated_profile,
                                CONFIGURATION_EVIDENCE, CONFIGURATION_SHA256)


class AreaHealProfileTests(unittest.TestCase):
    def test_two_exact_levels_and_independent_copies(self):
        for level, cost, cooldown in ((1, 70, 6000), (2, 100, 5000)):
            expected = dict(skill=12, level=level, target='own_area_center',
                            mp_cost=cost, max_distance=8, target_range=4,
                            cooldown_ms=cooldown, duration_ms=0)
            self.assertEqual(profile(level), expected)
            self.assertEqual(validated_profile(expected), expected)
            validated_profile(expected)['mp_cost'] = 0
            profile(level)['mp_cost'] = 0
            self.assertEqual(profile(level), expected)

    def test_strict_full_fields_and_types(self):
        for level in (None, True, False, 0, 3, 1.0, '2', [], {}):
            self.assertIsNone(profile(level))
        for level in (1, 2):
            good = profile(level)
            bad = [None, [], {}, good | {'extra': 1}, good | {'level': 3}]
            for key, value in good.items():
                bad.extend(({k: v for k, v in good.items() if k != key},
                            good | {key: None}, good | {key: True},
                            good | {key: float(value) if type(value) is int else 'other'}))
            for value in bad:
                with self.assertRaises(ValueError):
                    validated_profile(value)

    def test_current_evidence_pin(self):
        root = pathlib.Path(__file__).resolve().parents[2]
        self.assertEqual(hashlib.sha256((root / CONFIGURATION_EVIDENCE).read_bytes()).hexdigest(),
                         CONFIGURATION_SHA256)


if __name__ == '__main__':
    unittest.main()
