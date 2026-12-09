"""Offline route profile and actual historical no-active-pet preimage checks."""
import _paths
import sys,json,unittest
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_map113_live as d
class Map006LiveModeTests(unittest.TestCase):
 def state(self):
  r=json.loads((_paths.ROOT/'docs/evidence/t912-pet21-prerequisite-failure/report.json').read_text())
  return deepcopy(next(z['state']for z in r['steps']if z['step']=='fresh_entry'))
 def test_real_owned003_state_and_strict_owner_party(self):
  s=self.state();d.current(s,d.GATES006,'1707120702')
  for mutate in (lambda v:v['world']['player'].update(name='arlen1707'),lambda v:v['world'].update(map='023'),lambda v:v['latest'][0].update(position_valid=False),lambda v:v['world']['combat'].update(target='4:1')):
   bad=deepcopy(s);mutate(bad)
   with self.assertRaises(AssertionError):d.current(bad,d.GATES006,'1707120702')
 def test_fixed_profile_has_no_other_exit_or_character_selection(self):
  m=d.MODES['006'];self.assertEqual(m['character'],(2,'1707120702'));self.assertEqual(m['starts'],('003',))
  self.assertEqual(m['approach'],(('003',48),));self.assertEqual(set(m['gates']),{'003','006'})
  self.assertEqual(m['gates']['003'],(102,(69,78,27,30),'006',(50,62,215,219)))
  self.assertEqual(m['gates']['006'],(103,(48,63,220,226),'003',(70,77,33,36)))
  self.assertEqual(d.POSTS,{'/api/login','/api/characters/select','/api/move','/api/resync','/api/logout'})
 def test_legacy_owner_route_and_assets_remain_strict(self):
  self.assertEqual(d.MODES['113']['route'],'112->111->113->111');self.assertEqual(d.MODES['114']['route'],'111->113->114->113')
  s=self.state();a=d.assets(s['world']);bad=deepcopy(a);bad['player']['gold']-=1
  self.assertNotEqual(d.protected(a),d.protected(bad))
  with self.assertRaises(AssertionError):d.current(s,d.GATES006)
if __name__=='__main__':unittest.main()
