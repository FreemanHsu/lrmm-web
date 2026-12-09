"""Independent29 source/config and 11/14 slot contract; no game connection."""
import _paths
from dataclasses import replace
import hashlib,json,unittest
from owner_haste_profiles import original_profile,classify_configuration,effect_slot_available
from owner_haste_verified import CONFIGURATION_EVIDENCE,CONFIGURATION_SHA256
from owner_speed_profiles import original_profile as speed_profile

class HasteProfiles(unittest.TestCase):
 def test_original_and_current_two_rows_are_exact_and_independent(self):
  source=_paths.ROOT/'docs/evidence/t976-owner-haste-contract/source.json'
  self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),'15149bca7bedf749a1ee11ed6be20d6c543bc94fc6aac7d886d77913374ab4bc')
  raw=(_paths.ROOT/CONFIGURATION_EVIDENCE).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),CONFIGURATION_SHA256)
  self.assertEqual(json.loads(raw)['rows'],json.loads(source.read_text())['deployment_query']['expected'])
  for level,cost,sp,duration,cd in [(1,50,30,360000,15000),(2,70,65,480000,25000)]:
   p=original_profile(29,level);self.assertEqual((p.mp_cost,p.required_sp,p.duration_ms,p.cooldown_ms,p.effect,p.blocked_effect_slots),(cost,sp,duration,cd,14,(11,14)))
   cfg=p.configuration();self.assertEqual(classify_configuration(**cfg,data_count=1,property_count=1),p)
   for section,fields in cfg.items():
    for key,value in fields.items():
     bad=p.configuration();bad[section][key]=value+1 if type(value)is int else value+'x'
     self.assertIsNone(classify_configuration(**bad,data_count=1,property_count=1))
   for count in (0,2,True,1.0):self.assertIsNone(classify_configuration(**cfg,data_count=count,property_count=1))
 def test_strict_candidate_ids_levels_and_foreign_profiles(self):
  for skill in (28,True,29.0,'29',None):self.assertIsNone(original_profile(skill,1))
  for level in (0,3,True,1.0,'1',None):self.assertIsNone(original_profile(29,level))
  state=dict(epoch=1,kind=3,entity=7,complete=True,effects=[],known_absent=[])
  for p in (speed_profile(28,1),replace(original_profile(29,1),effect=13)):
   self.assertFalse(effect_slot_available(p,state))
 def test_exact_opposition_slots_complete_snapshot_and_unknown_occupants(self):
  p=original_profile(29,2);state=dict(epoch=1,kind=3,entity=7,complete=True,effects=[],known_absent=[])
  self.assertTrue(effect_slot_available(p,state))
  for slot in (11,14):
   for skill in (26,29,99):self.assertFalse(effect_slot_available(p,state|{'effects':[dict(skill=skill,effect=slot)]}))
  for slot in (12,13):self.assertTrue(effect_slot_available(p,state|{'effects':[dict(skill=28,effect=slot)]}))
  for bad in ({'complete':False},{'effects':[dict(skill=29,effect=14.0)]},{'known_absent':[11,11]},{'effects':[dict(skill=1,effect=1)],'known_absent':[1]}):self.assertFalse(effect_slot_available(p,state|bad))
