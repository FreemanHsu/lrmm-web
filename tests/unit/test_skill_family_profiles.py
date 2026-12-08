"""Offline bounded-family gates, drift rejection and original-byte contract."""
import dataclasses
import importlib.util
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'gateway'))
from skill_family_profiles import original_profile, classify_configuration, effect_slot_available


class SkillFamilyTests(unittest.TestCase):
    def classify(self, profile, **changes):
        cfg=profile.configuration()
        cfg.update(changes)
        return classify_configuration(**cfg,data_count=1,property_count=1)

    def test_complete_original_family_and_fresh_values(self):
        for skill,max_level,effect in ((1,7,1),(2,7,2),(3,5,3),(7,5,5)):
            for level in range(1,max_level+1):
                with self.subTest(skill=skill,level=level):
                    p=original_profile(skill,level)
                    self.assertEqual(self.classify(p),p)
                    self.assertEqual(p.effect,effect)
                    self.assertEqual(p.session_parameters()['target'],'self')
                    cfg=p.configuration();cfg['skill_data']['consumedMp']=999
                    self.assertNotEqual(p.configuration(),cfg)
                    with self.assertRaises(dataclasses.FrozenInstanceError):p.level=0

    def test_nonuniform_costs_times_and_effect_ids(self):
        self.assertEqual(original_profile(2,4).mp_cost,26)
        self.assertEqual(original_profile(2,7).mp_cost,60)
        self.assertEqual(original_profile(1,2).cooldown_ms,4500)
        self.assertEqual(original_profile(7,1).effect,5)
        self.assertGreater(original_profile(7,1).duration_ms,original_profile(7,1).cooldown_ms)

    def test_outside_family_levels_and_python_type_aliases(self):
        for skill in range(32):
            if skill not in (1,2,3,7):self.assertIsNone(original_profile(skill,1))
        for skill,level in ((1,0),(1,8),(2,8),(3,6),(7,6),(True,1),(1,True),(1.0,1),(1,1.0),('1',1),(None,1),([],1)):
            self.assertIsNone(original_profile(skill,level))

    def test_every_configuration_field_drift_is_rejected(self):
        for skill in (1,2,3,7):
            p=original_profile(skill,1)
            for section,fields in p.configuration().items():
                for key,value in fields.items():
                    for replacement in ((value+1,True,float(value),str(value),None) if type(value)is int else ('t1111111',None)):
                        cfg=p.configuration();cfg[section][key]=replacement
                        with self.subTest(skill=skill,key=key,value=replacement):
                            self.assertIsNone(classify_configuration(**cfg,data_count=1,property_count=1))
                    cfg=p.configuration();del cfg[section][key]
                    self.assertIsNone(classify_configuration(**cfg,data_count=1,property_count=1))
            for section in p.configuration():
                cfg=p.configuration();cfg[section]['surprise']=0
                self.assertIsNone(classify_configuration(**cfg,data_count=1,property_count=1))

    def test_missing_duplicate_and_malformed_configuration(self):
        cfg=original_profile(1,1).configuration()
        for key in ('data_count','property_count'):
            for bad in (0,2,-1,True,1.0,'1',None):
                counts=dict(data_count=1,property_count=1);counts[key]=bad
                self.assertIsNone(classify_configuration(**cfg,**counts))
        for bad in (None,[],1,'row'):
            self.assertIsNone(classify_configuration(bad,cfg['skill_property'],data_count=1,property_count=1))
            self.assertIsNone(classify_configuration(cfg['skill_data'],bad,data_count=1,property_count=1))

    def test_effect_gate_requires_complete_and_vacant_slot(self):
        p=original_profile(7,1)
        self.assertTrue(effect_slot_available(p,dict(complete=True,effects=[])))
        self.assertTrue(effect_slot_available(p,dict(complete=True,effects=[dict(skill=1,effect=1)])))
        for skill in (7,18,255):
            self.assertFalse(effect_slot_available(p,dict(complete=True,effects=[dict(skill=skill,effect=5)])))
        for bad in (None,{},dict(complete=False,effects=[]),dict(complete=1,effects=[]),dict(complete=True,effects=None),dict(complete=True,effects=[dict(skill=True,effect=2)]),dict(complete=True,effects=[dict(skill=1,effect=2)]*2)):
            self.assertFalse(effect_slot_available(p,bad))
        for p in (None,dataclasses.replace(p,effect=1),dataclasses.replace(p,level=True)):
            self.assertFalse(effect_slot_available(p,dict(complete=True,effects=[])))

    def test_archived_original_bytes_agree_with_all_profiles(self):
        spec=importlib.util.spec_from_file_location('t692_research',ROOT/'tools/research_skill_family.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        result=module.verify()
        self.assertEqual(result['profiles'],24)
        self.assertFalse(result['live_verified'])
        self.assertFalse(result['original_sources_verified'])


if __name__=='__main__':unittest.main()
