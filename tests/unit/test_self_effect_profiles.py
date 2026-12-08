import _paths
import hashlib
import json
from pathlib import Path
import unittest
from self_effect_profiles import profile, CONFIGURATION_EVIDENCE, CONFIGURATION_SHA256
from skill_family_profiles import classify_configuration

class TrustedProfilesTests(unittest.TestCase):
    def test_every_granted_profile_has_exact_current_configuration(self):
        raw=(Path(__file__).resolve().parents[2]/CONFIGURATION_EVIDENCE).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),CONFIGURATION_SHA256)
        evidence=json.loads(raw);self.assertTrue(evidence['matches']);self.assertTrue(evidence['console_logged_out'])
        self.assertEqual(len(evidence['comparisons']),24)
        for row in evidence['comparisons']:
            trusted=classify_configuration(row['skill_data'],row['skill_property'],data_count=row['data_count'],property_count=row['property_count'])
            self.assertIsNotNone(trusted);self.assertEqual(profile(row['skill'],row['level']),trusted.session_parameters())
    def test_copies_and_no_unknown_or_python_bool_alias(self):
        for args in ((True,1),(1,True),(1,0),(1,8),(2,8),(3,6),(7,6),(6,5),(14,1)):
            self.assertIsNone(profile(*args))
        p=profile(2,4);p['mp_cost']=1;self.assertEqual(profile(2,4)['mp_cost'],26)

if __name__=='__main__':unittest.main()
