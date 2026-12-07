import _paths
import hashlib
import json
import unittest
from skill_learning_profiles import profile, CONFIGURATION_SHA256


class SkillLearningProfileTests(unittest.TestCase):
    def test_trusted_profile_matches_observed_configuration_not_script_price(self):
        path=_paths.ROOT/'docs/evidence/t420-first-skill-configuration-01.json'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),CONFIGURATION_SHA256)
        report=json.loads(path.read_bytes())
        self.assertEqual(report['status'],'configuration_observed')
        self.assertTrue(report['read_only'])
        fields=('skill','prerequisite_group','learning_gold','learning_sp')
        self.assertEqual(profile(1),{key:report['configuration'][key] for key in fields})
        row=profile(1);row['learning_gold']=0
        self.assertEqual(profile(1)['learning_gold'],3000)
        for value in (True,1.0,'1',0,2,31,None):self.assertIsNone(profile(value))


if __name__=='__main__':unittest.main()
