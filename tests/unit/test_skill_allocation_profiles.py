import _paths
import hashlib
import json
import unittest
from skill_allocation_profiles import profile, CONFIGURATION_SHA256


class SkillAllocationProfileTests(unittest.TestCase):
    def test_profiles_exactly_match_observed_configuration_and_do_not_alias(self):
        path=_paths.ROOT/'docs/evidence/t412-skill-allocation-configuration-01.json'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),CONFIGURATION_SHA256)
        expected=json.loads(path.read_text())['configuration']['supported_profiles']
        self.assertEqual({str(i):profile(i) for i in range(1,32)},expected)
        row=profile(6);row['thresholds'][0]=65535
        self.assertEqual(profile(6),expected['6'])
        for value in (True,0,32,'6',6.0,None):self.assertIsNone(profile(value))


if __name__=='__main__':unittest.main()
