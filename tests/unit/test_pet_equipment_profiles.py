"""Current fixed configuration evidence, not permission to equip a stale item."""
import _paths
import hashlib
import json
from pathlib import Path
import unittest

from pet_equipment_profiles import EVIDENCE_SHA256, PROFILE, profile


class PetEquipmentProfileTests(unittest.TestCase):
    def test_current_readonly_evidence_and_all_fields(self):
        path = Path(__file__).resolve().parents[2] / 'docs/evidence/t1128-pet-equipment-configuration/actual/report.json'
        raw = path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EVIDENCE_SHA256)
        r = json.loads(raw)
        self.assertEqual(r['status'], 'configuration_observed')
        self.assertTrue(r['console_logged_out'] and r['offline_unchanged'] and r['source_hashes_stable'])
        self.assertEqual(profile(3709), dict(r['current'], configuration_profile=PROFILE))
        self.assertEqual(len(r['current']), 49)

    def test_only_exact_supported_item_and_independent_output(self):
        for item in (True, False, 3709.0, '3709', None, 0, 3708, 3710):
            self.assertIsNone(profile(item))
        p = profile(3709)
        p['type'] = 1
        self.assertEqual(profile(3709)['type'], 7)
        self.assertEqual(profile(3709)['duration_type'], 1)


if __name__ == '__main__': unittest.main()
