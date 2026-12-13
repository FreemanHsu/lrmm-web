import _paths
import hashlib
import json
from pathlib import Path
import unittest

import equipment_profiles as profiles


class EquipmentProfileTests(unittest.TestCase):
    def test_bounded_profiles_match_actual_configuration_bytes(self):
        path = Path(__file__).resolve().parents[2] / 'docs/evidence/t387-equipment-configuration-01.json'
        raw = path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), profiles.EVIDENCE_SHA256)
        report = json.loads(raw)
        self.assertEqual(report['status'], 'configuration_observed')
        self.assertTrue(report['console_logged_out'])
        self.assertEqual(report['configuration']['differences'], [])
        for row in report['configuration']['items']:
            actual = profiles.profile(row['idx'])
            self.assertEqual(actual.pop('configuration_profile'), profiles.PROFILE)
            self.assertEqual(actual, row)
        self.assertEqual(profiles.hero_mask(0), report['configuration']['hero']['equip_able'])

    def test_unknown_types_and_mutable_callers_cannot_grant_profiles(self):
        for item in (None, True, 5910.0, '5910', 5905.0, '5905', 5903, 5948, 8326, 9485):
            self.assertIsNone(profiles.profile(item))
        for hero in (None, False, 0.0, '0', -1, 4, 255):
            self.assertIsNone(profiles.hero_mask(hero))
        first = profiles.profile(9004)
        first['require_level'] = 0
        self.assertEqual(profiles.profile(9004)['require_level'], 140)


if __name__ == '__main__':
    unittest.main()
