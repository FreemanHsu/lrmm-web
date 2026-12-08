import _paths
import hashlib
import json
import unittest
from dataclasses import replace
from unittest.mock import patch
import skill_learning_profiles as provider
from skill_learning_family import original_profile
from skill_learning_profiles import profile, paths, CONFIGURATION_SHA256, TARGET_CONFIGURATION_SHA256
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

    def test_target_deployment_rows_are_separately_pinned(self):
        path=_paths.ROOT/'docs/evidence/t757-learning-config-01.json'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),TARGET_CONFIGURATION_SHA256)
        report=json.loads(path.read_bytes())
        self.assertTrue(report['read_only'] and report['complete'] and report['console_logged_out'])
        self.assertEqual(report['rows'],[[4,0,30000,0],[8,0,6000,0]])
        self.assertEqual(set(paths()),{1,2,3,4,7,8})
        for skill in (4,8):
            candidate=classify_configuration(report['profiles'][str(skill)],row_count=1)
            self.assertIsNotNone(candidate)
            self.assertEqual(profile(skill),candidate.session_parameters())
            self.assertEqual(paths()[skill],candidate.path)

    def test_missing_configuration_or_candidate_drift_closes_profile_and_path(self):
        for skill in (4,8):
            rows=dict(provider._CONFIGURATIONS);del rows[skill]
            with patch.object(provider,'_CONFIGURATIONS',rows):
                self.assertIsNone(profile(skill))
                self.assertNotIn(skill,paths())
            for field in ('learning_gold','learning_sp','prerequisite_group'):
                candidate=original_profile(skill)
                changed=replace(candidate,**{field:getattr(candidate,field)+1})
                with patch('skill_learning_family.original_profile',
                           side_effect=lambda value: changed if value==skill else original_profile(value)):
                    self.assertIsNone(profile(skill))
                    self.assertNotIn(skill,paths())

    def test_future_candidate_does_not_implicitly_enable_provider(self):
        extra=replace(original_profile(8),skill=9,path=(1,53,73,90,121))
        with patch('skill_learning_family.original_profile',return_value=extra):
            self.assertIsNotNone(classify_configuration(extra.configuration(),row_count=1))
            self.assertIsNone(profile(9))
            self.assertNotIn(9,paths())

    def test_unknown_types_and_mutations_do_not_grant_permission(self):
        row=profile(2);row['learning_gold']=0
        self.assertEqual(profile(2)['learning_gold'],5000)
        directory=paths();directory[2]=(201,)
        self.assertEqual(paths()[2],(1,53,74,83,121))
        for value in (True,1.0,'1',0,5,6,9,31,None):self.assertIsNone(profile(value))


if __name__=='__main__':unittest.main()
