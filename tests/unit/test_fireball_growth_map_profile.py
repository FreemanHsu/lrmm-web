"""Explicit synthetic023 map/scope probes; no actual023 reward or entry claim."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import sys,unittest,ast
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'tests/unit'),str(ROOT/'gateway')]
import fireball_growth_once as flow
import fireball_growth_motion as motion
from fireball_growth_motion_ledger import MotionLedger
from test_fireball_growth_actual_replay import replay
from entry import map_entry

class GrowthMapProfileTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.case=replay('t1647-first-slot2-growth',False)
 def synthetic023(self):
  s=deepcopy(self.case.initial);s['world']['map']='023';rows=deepcopy(self.case.rows)
  for row in rows:
   if row['data'].startswith('66'):
    b=bytearray.fromhex(row['data']);b[21:23]=(23).to_bytes(2,'little');row['data']=b.hex()
    self.assertEqual(map_entry(bytes(b),row['received_ms'])['map'],'023')
  return s,rows
 def test_default_actual_scope_and_candidate_unchanged(self):
  self.assertEqual(flow.fresh_scope(self.case.initial),self.case.initial)
  self.assertEqual(flow.candidate_for(),flow.CANDIDATE)
  new=MotionLedger.from_checkpoint(self.case.motion,self.case.final,self.case.rows,self.case.events)
  self.assertEqual(new.map_id,'003')
  changed=deepcopy(self.case.final);changed['world']['map']='023'
  with self.assertRaises(AssertionError):MotionLedger.from_checkpoint(self.case.motion,changed,self.case.rows,self.case.events)
 def test_explicit023_motion_and_bound_context(self):
  s,rows=self.synthetic023()
  with self.assertRaises(AssertionError):MotionLedger(s,rows,self.case.events)
  ledger=MotionLedger(s,rows,self.case.events,map_id='023')
  proof=ledger.check('fresh',s,s,None,rows,self.case.events)
  self.assertTrue(proof['full_motion_verified']);self.assertFalse(proof['full_assets_verified'])
  changed=deepcopy(s);changed['world']['map']='003'
  with self.assertRaises(AssertionError):ledger.check('fresh',s,changed,None,rows,self.case.events)
  for bad in ('057',23,True,None):
   with self.subTest(bad=bad):
    with self.assertRaises(AssertionError):motion.motion_proof(s,s,rows,self.case.events,phase='idle',map_id=bad)
 def test_023_level_sp_fullhealth_scope(self):
  s,_=self.synthetic023();s['world']['player']['level']=21;s['world']['skill_points']=4;s['world']['pets']['1:1']['level']=21
  self.assertIs(flow.fresh_scope(s,map_id='023'),s)
  for mutation in ('sp','level','hp','mp','active'):
   q=deepcopy(s)
   if mutation=='sp':q['world']['skill_points']=3
   elif mutation=='level':q['world']['pets']['1:1']['level']=19
   elif mutation=='hp':q['world']['pets']['1:1']['hp']-=1
   elif mutation=='mp':q['world']['pets']['1:1']['stats'][11]-=1
   else:
    with self.assertRaises(AssertionError):flow.fresh_scope(q,map_id='023',prepared_active=True)
    continue
   with self.subTest(mutation=mutation):
    with self.assertRaises(AssertionError):flow.fresh_scope(q,map_id='023')
 def test_map_and_initial_context_cannot_drift(self):
  s,_=self.synthetic023()
  with self.assertRaises(AssertionError):flow.fresh_scope(s)
  with self.assertRaises(AssertionError):flow.context(s,self.case.initial,map_id='023')
  for bad in ('057',23,True,None):
   with self.subTest(bad=bad):
    with self.assertRaises(AssertionError):flow.candidate_for(bad)
 def test_023_empty_proof_callback_stops_before_action(self):
  s,_=self.synthetic023();calls=[]
  x=SimpleNamespace(report={'requests':[]},page=object(),state=lambda:s,save=lambda:None)
  hooks=SimpleNamespace(check=lambda *a:(calls.append(a[0])or{}),rows=lambda s:[],events=lambda s:[],settle=lambda *a:None,clock=lambda:0,wait_idle=lambda:None)
  with patch.object(flow,'ROOT_REVIEWED',True),patch.object(flow.OwnedSession,'snapshot',lambda *a:a[-1]):
   with self.assertRaisesRegex(AssertionError,'actual full entry'):
    flow.run_growth_once(x,hooks=hooks,enabled=True,map_id='023')
  self.assertEqual(calls,['fresh']);self.assertEqual(x.report['requests'],[])
  self.assertEqual(x.report['growth_once']['status'],'failed_no_retry')
 def test_every_motion_call_forwards_bound_map(self):
  import inspect,fireball_growth_motion_ledger as ledger
  tree=ast.parse(inspect.getsource(ledger))
  calls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='motion_proof']
  self.assertEqual(len(calls),5)
  self.assertTrue(all(any(k.arg=='map_id'for k in n.keywords)for n in calls))

if __name__=='__main__':unittest.main()
