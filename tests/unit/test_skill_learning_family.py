"""T700 offline branch, strict configuration and existing receipt compatibility."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import hashlib
import json
import struct
import sys
import unittest
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'gateway'),
              str(Path(__file__).resolve().parents[2]/'tools')]
from skill_learning_family import original_profile, classify_configuration, matching_paths, profile_for_path
from skill_learning import SkillLearningIntent
from research_skill_learning_family import verify
from research_npc_dialog import Lua51Reader


class LearningFamilyTests(unittest.TestCase):
    def test_all_paths_have_exact_branch_and_complete_resolution(self):
        for skill,path in ((1,(1,53,72,82,121)),(2,(1,53,74,83,121)),
                           (3,(1,53,72,84,121)),(4,(1,53,74,85,121)),
                           (7,(1,53,72,88,121)),(8,(1,53,73,89,121))):
            p=original_profile(skill)
            self.assertEqual(p.path,path)
            self.assertEqual(profile_for_path(path),p)
            for size in range(5):
                self.assertIn(p,matching_paths(path[:size]))
                self.assertIsNone(profile_for_path(path[:size]))
            self.assertEqual(matching_paths(path+(201,)),())
        self.assertEqual(tuple(p.skill for p in matching_paths((1,53,72))),(1,3,7))
        self.assertEqual(tuple(p.skill for p in matching_paths((1,53,74))),(2,4))
        self.assertEqual(tuple(p.skill for p in matching_paths((1,53,73))),(8,))

    def test_wrong_category_backtracking_and_jumping_are_not_paths(self):
        for path in ((1,53,72,83,121),(1,53,74,88,121),(1,53,73,88,121),
                     (1,53,73,85,121),(1,53,74,89,121),
                     (1,53,74,85,73),(1,53,73,89,74),(1,53,72,84,53),(1,53,72,82,84),(1,53,72,82,201),
                     (53,72,82,121),(201,), (1,53,72,88,73),
                     [1,53,72,82,121],None,'1',True, (True,53,72,82,121),
                     (1,53,72,82.0,121)):
            self.assertEqual(matching_paths(path),())
            self.assertIsNone(profile_for_path(path))

    def test_config_drift_and_types_fail_closed(self):
        for skill in (1,2,3,4,7,8):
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
        for skill in (True,False,1.0,'1',None,0,5,6,9,31,32):
            self.assertIsNone(original_profile(skill))
        p=original_profile(2)
        with self.assertRaises(FrozenInstanceError):
            p.learning_gold=0
        p.configuration()['learningGold']=0
        p.session_parameters()['learning_gold']=0
        self.assertEqual(original_profile(2).learning_gold,5000)

    def test_existing_receipts_require_correct_target_and_both_balances(self):
        for skill in (1,2,3,4,7,8):
            p=original_profile(skill)
            expected=dict(gold=50000,skill_points=6,skills=[])
            intent=SkillLearningIntent('family',skill,expected,p.session_parameters(),sequence=10)
            self.assertIsNone(intent.observe(b'\x46\x06\x00',sequence=11))
            self.assertIsNone(intent.observe(b'\xbe'+struct.pack('<I',50000-p.learning_gold),sequence=12))
            self.assertEqual(intent.observe(bytes((0x49,skill,0,0,0,0,0,0,0)),sequence=13),'confirmed')
            intent=SkillLearningIntent('wrong',skill,expected,p.session_parameters(),sequence=10)
            other=2 if skill==1 else 1
            self.assertEqual(intent.observe(bytes((0x49,other,0,0,0,0,0,0,0)),sequence=11),'conflict')
            for bad_expected in (dict(expected,gold=p.learning_gold-1),
                                 dict(expected,skills=[dict(skill=skill,level=0,allocated_sp=0)])):
                with self.assertRaises(ValueError):
                    SkillLearningIntent('blocked',skill,bad_expected,p.session_parameters(),sequence=10)

    def test_target_candidates_bind_to_archived_original_lua_not_display_text(self):
        root=Path(__file__).resolve().parents[2]
        archive=json.loads((root/'docs/evidence/t700-skill-learning-family.json').read_text())
        raw=(root/'docs/evidence/t756-learning-source/quest33.luac').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),archive['script']['sha256'])
        reader=Lua51Reader(raw);top=reader.prototype();fun=top['children'][0]
        self.assertEqual(reader.pos,len(raw))
        self.assertEqual(top['code'],archive['script']['top_code'])
        self.assertEqual(top['constants'],archive['script']['top_constants'])
        constants=fun['constants'];words=fun['code']
        self.assertEqual(hashlib.sha256(struct.pack('<375I',*words)).hexdigest(),
                         archive['script']['code_sha256'])
        for skill,start,category_pc,selector_pc in ((4,20,202,207),(8,44,184,189)):
            profile=original_profile(skill)
            for pc,key,value in ((start+1,'name',profile.name),(start+2,'id',skill),
                                 (start+3,'price',profile.learning_gold)):
                word=words[pc-1]
                self.assertEqual((word&63,(word>>6)&255),(9,3))
                self.assertEqual((constants[(word>>23)-256],constants[((word>>14)&511)-256]),
                                 (key,value))
            word=words[category_pc-1]
            self.assertEqual(word&63,23)
            self.assertEqual(constants[((word>>14)&511)-256],profile.path[2])
            word=words[selector_pc-1]
            self.assertEqual(word&63,1)
            self.assertEqual(constants[word>>14],profile.path[3])

    def test_archived_original_bindings_and_columns(self):
        self.assertEqual(verify()['candidates'],4)


if __name__ == '__main__':
    unittest.main()
