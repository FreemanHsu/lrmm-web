"""Pure synthetic regressions for two independently reproduced T1742 defects."""
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
import sys,unittest
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
import check as f
a=f.a

def fresh():
 s,r=f.fixture()
 with patch.object(a,'ROOT_REVIEWED',True):g=a.SkillEightAllocationAssets(s,r,enabled=True)
 g.cancelled(s,r);return g,s,r

class Regression(unittest.TestCase):
 def test_normal_arm_precedes_UUID_and_dispatch_keeps_original_intent(self):
  g,s,r=fresh();body=g.intent(s);saved=deepcopy(body);arm=g.prewrite(s,body,r)
  self.assertNotIn('request_id',body);self.assertEqual(body,saved);self.assertIsNone(g.dispatch)
  sent=body|dict(request_id='17480000-0000-4000-8000-000000000002')
  g.prewrite(s,sent,r,dispatch=True)
  self.assertEqual(g.armed['body'],saved);self.assertEqual(g.dispatch['body'],sent)
  self.assertEqual(arm['preview'],dict(level=1,allocated_sp=5,spent=5,remaining=0))
 def test_preallocated_arm_UUID_or_noncanonical_dispatch_rejected(self):
  g,s,r=fresh()
  with self.assertRaises(AssertionError):g.prewrite(s,g.intent(s)|{'request_id':'17480000-0000-4000-8000-000000000002'},r)
  for value in('synthetic-allocate8','17480000000040008000000000000002',None):
   g,s,r=fresh();body=g.intent(s);g.prewrite(s,body,r)
   with self.assertRaises((AssertionError,ValueError)):g.prewrite(s,body|dict(request_id=value),r,dispatch=True)
   self.assertTrue(g.poisoned)
 def test_confirmed_SSE_cannot_precede_actual_receipt_packets(self):
  g,s,r,b=f.guard();s=deepcopy(s);r=deepcopy(r);es=[];s['packet_counts']['zone:send:72']=1
  model=f.SkillAllocationIntent(b['request_id'],8,5,b['expected'],f.profile(8),sequence=0)
  for wire in(bytes.fromhex('47000108010500aabbccdd00'),bytes.fromhex('460000')):f.project(s,r,model,wire,es)
  before=g.dispatch['before'];states=[deepcopy(e)for e in es if e['type']=='skills_state'];op=deepcopy(es[-1])
  op['id']=before['last_event_id']+1;op['bridge_ms']=before['bridge_ms']
  for i,e in enumerate(states,2):e['id']=before['last_event_id']+i
  req=[dict(path=a.PATH,body=deepcopy(b),http_status=200)]
  with self.assertRaisesRegex(AssertionError,'operation event'):g.result(s,r,requests=req,skill_events=[op,*states])
  self.assertTrue(g.poisoned)

if __name__=='__main__':unittest.main(verbosity=2)
