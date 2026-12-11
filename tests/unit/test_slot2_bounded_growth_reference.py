"""Actual970 completion replay; prospective new-entry/mutation cases are synthetic."""
from copy import deepcopy
import unittest
from test_slot2_completed_growth_reference import config,future
import slot2_completed_growth_reference as m
CASE=('t1764-nearby-no-target','t1764',970,971,'root_actual970_bounded_approach_no_target_normal_recall_verified',84139,91969,196,60)
class BoundedGrowthReferenceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.reference=m.CompletedGrowthReference(config(CASE),flow='bounded_growth')
 def test_actual_no_attack_navigation_and_synthetic_save(self):
  ref=self.reference.load_reference();self.assertEqual(ref['owner']['cell'],[187,130]);self.assertEqual(ref['state']['world']['player']['cell'],[177,140]);self.assertIsNotNone(ref['last75'])
  s,rows,clocks=future(ref);frozen=deepcopy((s,rows));proof=self.reference.compare_fresh(s,rows,**clocks)
  self.assertTrue(proof['full_assets_verified']);self.assertTrue(proof['owner_position_exception_used']);self.assertFalse(proof['persistence_verified']);self.assertEqual((s,rows),frozen)
 def test_legacy_flows_do_not_adopt_navigation_or_zero_attack(self):
  for flow in ('growth','recall_only'):
   with self.subTest(flow=flow),self.assertRaises(AssertionError):m.CompletedGrowthReference(config(CASE),flow=flow).load_reference()
 def test_cached_old_cell_cannot_replace_last_accepted75(self):
  ref=self.reference.load_reference();s,rows,clocks=future(ref)
  row=next(q for q in rows if q['data'].startswith('66'));raw=bytearray.fromhex(row['data']);raw[23:25]=bytes((177,140));row['data']=raw.hex()
  s['world']['player']['cell']=[177,140];s['latest'][0]['cell']=[177,140];s['latest'][0]['target']=[177,140]
  with self.assertRaises(AssertionError):self.reference.compare_fresh(s,rows,**clocks)
 def test_original_move_intent_endpoint_and_prewrite_are_required(self):
  f=self.reference.files;r=self.reference.fixed(f['report']);replay=self.reference.fixed(f['replay']);a=self.reference.fixed(f['audit']);ref=self.reference.load_reference()
  for kind in ('missing_prewrite','changed_dispatch','unproved_target','late_navigation','missing_raw75'):
   q,proof,audit,rows=deepcopy((r,replay,a,ref['rows']))
   if kind=='missing_prewrite':q['move_prewrite_checks'].pop()
   elif kind=='changed_dispatch':q['dispatch_moves'][-1]['body']['actors'][0]['target']=[188,130]
   elif kind=='unproved_target':audit['expected_saved_cell']=[188,130]
   elif kind=='late_navigation':q['navigation_boundary']['bridge_ms']=q['growth_cycles'][0]['summon']['before']['bridge_ms']+1
   else:rows=[v for v in rows if v!=audit['last75']]
   with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):
    self.reference._navigation(q,proof,audit,rows,ref['state'],2)
if __name__=='__main__':unittest.main()
