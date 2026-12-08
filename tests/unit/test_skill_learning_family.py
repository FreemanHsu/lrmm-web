"""T700 offline branch, strict configuration and existing receipt compatibility."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import struct
import sys
import unittest
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'gateway'),
              str(Path(__file__).resolve().parents[2]/'tools')]
from skill_learning_family import original_profile, classify_configuration, matching_paths, profile_for_path
from skill_learning import SkillLearningIntent
from research_skill_learning_family import verify


class LearningFamilyTests(unittest.TestCase):
    def test_all_paths_have_exact_branch_and_complete_resolution(self):
        for skill,path in ((1,(1,53,72,82,121)),(2,(1,53,74,83,121)),
                           (3,(1,53,72,84,121)),(7,(1,53,72,88,121))):
            p=original_profile(skill)
            self.assertEqual(p.path,path)
            self.assertEqual(profile_for_path(path),p)
            for size in range(5):
                self.assertIn(p,matching_paths(path[:size]))
                self.assertIsNone(profile_for_path(path[:size]))
            self.assertEqual(matching_paths(path+(201,)),())
        self.assertEqual(tuple(p.skill for p in matching_paths((1,53,72))),(1,3,7))
        self.assertEqual(tuple(p.skill for p in matching_paths((1,53,74))),(2,))

    def test_wrong_category_backtracking_and_jumping_are_not_paths(self):
        for path in ((1,53,72,83,121),(1,53,74,88,121),(1,53,73,88,121),
                     (1,53,72,84,53),(1,53,72,82,84),(1,53,72,82,201),
                     (53,72,82,121),(201,), (1,53,72,88,73),
                     [1,53,72,82,121],None,'1',True, (True,53,72,82,121),
                     (1,53,72,82.0,121)):
            self.assertEqual(matching_paths(path),())
            self.assertIsNone(profile_for_path(path))

    def test_config_drift_and_types_fail_closed(self):
        for skill in (1,2,3,7):
            p=original_profile(skill); row=p.configuration()
            self.assertEqual(classify_configuration(row,row_count=1),p)
            for key in row:
                for value in (None,True,False,float(row[key]),str(row[key]),-1,row[key]+1):
                    self.assertIsNone(classify_configuration(dict(row,**{key:value}),row_count=1))
                partial=dict(row);del partial[key]
                self.assertIsNone(classify_configuration(partial,row_count=1))
            self.assertIsNone(classify_configuration(dict(row,extra=0),row_count=1))
            for count in (0,2,True,1.0,'1',None):
                self.assertIsNone(classify_configuration(row,row_count=count))
        for invalid in (None,[],False,{'skillIndex':4}):
            self.assertIsNone(classify_configuration(invalid,row_count=1))

    def test_no_other_skill_or_mutable_configuration(self):
        for skill in (True,False,1.0,'1',None,0,4,5,6,8,31,32):
            self.assertIsNone(original_profile(skill))
        p=original_profile(2)
        with self.assertRaises(FrozenInstanceError):
            p.learning_gold=0
        p.configuration()['learningGold']=0
        p.session_parameters()['learning_gold']=0
        self.assertEqual(original_profile(2).learning_gold,5000)

    def test_existing_receipts_require_correct_target_and_both_balances(self):
        for skill in (1,2,3,7):
            p=original_profile(skill)
            expected=dict(gold=10000,skill_points=6,skills=[])
            intent=SkillLearningIntent('family',skill,expected,p.session_parameters(),sequence=10)
            self.assertIsNone(intent.observe(b'\x46\x06\x00',sequence=11))
            self.assertIsNone(intent.observe(b'\xbe'+struct.pack('<I',10000-p.learning_gold),sequence=12))
            self.assertEqual(intent.observe(bytes((0x49,skill,0,0,0,0,0,0,0)),sequence=13),'confirmed')
            intent=SkillLearningIntent('wrong',skill,expected,p.session_parameters(),sequence=10)
            other=2 if skill==1 else 1
            self.assertEqual(intent.observe(bytes((0x49,other,0,0,0,0,0,0,0)),sequence=11),'conflict')
            for bad_expected in (dict(expected,gold=p.learning_gold-1),
                                 dict(expected,skills=[dict(skill=skill,level=0,allocated_sp=0)])):
                with self.assertRaises(ValueError):
                    SkillLearningIntent('blocked',skill,bad_expected,p.session_parameters(),sequence=10)

    def test_archived_original_bindings_and_columns(self):
        self.assertEqual(verify()['candidates'],4)


if __name__ == '__main__':
    unittest.main()
