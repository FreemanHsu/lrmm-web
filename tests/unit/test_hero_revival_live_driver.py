"""Offline root driver guard checks, using an archived real owned snapshot."""
import _paths
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
from test_hero_revival_live import protected,dead,walk_or_observed_death
from unittest.mock import patch
from types import SimpleNamespace

class RevivalDriverTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  data=json.loads((_paths.ROOT/'docs/evidence/t759-learning-actual01/report.json').read_text())
  cls.state=next(r['state'] for r in data['steps'] if r['step']=='recovered')
 def test_health_and_position_separate_from_owned_assets(self):
  w=deepcopy(self.state['world']);before=protected(w)
  w['player'].update(hp=0,status=1,cell=[1,2],experience='999')
  w['player']['stats'][10:12]=[0,0];w['map']='003'
  self.assertEqual(before,protected(w))
 def test_inventory_currency_skill_and_pet_changes_are_not_hidden(self):
  mutations=[lambda w:w['player'].update(gold=1),lambda w:w['inventory']['pocket'].clear(),
             lambda w:w['pets'].clear(),lambda w:w['skills'].clear(),lambda w:w.update(skill_points=999),
             lambda w:w['player'].update(level=16)]
  baseline=protected(self.state['world'])
  for change in mutations:
   w=deepcopy(self.state['world']);change(w);self.assertNotEqual(baseline,protected(w))
 def test_only_identified_navigation_death_can_be_recovered(self):
  s=deepcopy(self.state);s['world']['player'].update(hp=0,status=1);s['hero_revival']={'eligible':True}
  x=SimpleNamespace(state=lambda:s,report={'errors':[],'requests':[{'http_status':200}]})
  with patch('test_hero_revival_live.walk',side_effect=AssertionError('Movement session unavailable')):
   self.assertIs(walk_or_observed_death(x,[1,2]),s)
   x.report['requests'][0]['http_status']=500
   with self.assertRaises(AssertionError):walk_or_observed_death(x,[1,2])
  for error in (AssertionError('HTTP operation rejected/unknown; stop without retry'),TimeoutError()):
   with patch('test_hero_revival_live.walk',side_effect=error):
    with self.assertRaises(type(error)):walk_or_observed_death(x,[1,2])
 def test_hp_zero_alone_is_not_actual_death_evidence(self):
  s=deepcopy(self.state);s['world']['player']['hp']=0;s['hero_revival']={'eligible':True}
  self.assertFalse(dead(s));s['world']['player']['status']=1;self.assertTrue(dead(s))
  s['hero_revival']['eligible']=False;self.assertFalse(dead(s))
  s['hero_revival']['eligible']=True;s['ready']=False;self.assertFalse(dead(s))

if __name__=='__main__':unittest.main()
