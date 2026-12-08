import _paths
import hashlib
import json
import unittest
from skill_learning_profiles import profile, paths, CONFIGURATION_SHA256
from skill_learning_family import classify_configuration


class SkillLearningProfileTests(unittest.TestCase):
    def test_family_matches_current_unique_rows_and_original_paths(self):
        path=_paths.ROOT/'docs/evidence/t703-learning-config-01.json'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),CONFIGURATION_SHA256)
        report=json.loads(path.read_bytes())
        self.assertTrue(report['read_only'] and report['complete'] and report['console_logged_out'])
        self.assertEqual(sorted(r[0] for r in report['rows']),[1,2,3,7])
        for skill in (1,2,3,7):
            candidate=classify_configuration(report['profiles'][str(skill)],row_count=1)
            self.assertIsNotNone(candidate)
            self.assertEqual(profile(skill),candidate.session_parameters())
            self.assertEqual(paths()[skill],candidate.path)
        legacy=json.loads((_paths.ROOT/'docs/evidence/t420-first-skill-configuration-01.json').read_bytes())
        self.assertEqual(profile(1),{key:legacy['configuration'][key] for key in profile(1)})

    def test_unknown_types_and_mutations_do_not_grant_permission(self):
        row=profile(2);row['learning_gold']=0
        self.assertEqual(profile(2)['learning_gold'],5000)
        directory=paths();directory[2]=(201,)
        self.assertEqual(paths()[2],(1,53,74,83,121))
        for value in (True,1.0,'1',0,4,31,None):self.assertIsNone(profile(value))


if __name__=='__main__':unittest.main()
