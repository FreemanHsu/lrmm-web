"""Bounded skill13 driver evidence contracts; no browser, game or credentials."""
import _paths
from copy import deepcopy
from pathlib import Path
import struct,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
import test_area_stun_live as driver


def packets(*bodies):return [dict(epoch=7,data=b.hex()) for b in bodies]
def area(rows,owner=22):return struct.pack('<BHBHBHBH',0x95,(3<<13)|owner,4,27,1,13,2,len(rows))+b''.join(struct.pack('<BHHB',code,(kind<<13)|entity,value,code) for kind,entity,code,value in rows)
def alarm(code):return struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|27,code,13,0)
def mp(value):return b'\xbd\x03\x0b'+struct.pack('<H',value)

class Damage13DriverTests(unittest.TestCase):
 def setUp(self):self.target=dict(key='4:27',resource=89,entry_generation=2)
 def proof(self,*bodies):return driver.damage13_proofs(packets(*bodies),7,22,self.target,200)
 def receipt(self,status='failed',rows=()):
  r=dict(status=status,raw_result=0 if status=='failed' else 1,mp_observed=status=='confirmed',area_observed=status=='confirmed',results=[dict(kind=k,id=i,raw_result=c,value=v) for k,i,c,v in rows])
  if status=='failed':r['failure_reason']='random_failure'
  return r
 def test_actual_failure_requires_matching_alarm_no_cost_no_area(self):
  r=self.receipt();driver.verify_damage13_receipt(r,self.proof(alarm(0)))
  for raw in ((),(alarm(2),),(alarm(0),mp(100)),(alarm(0),area([])),(alarm(0),alarm(0))):
   with self.assertRaises(AssertionError):driver.verify_damage13_receipt(r,self.proof(*raw))
 def test_success_requires_exact_distinct_ordered_values_and_cost(self):
  rows=[(4,27,1,130),(4,28,14,0),(4,29,1,45)]
  r=self.receipt('confirmed',rows)
  for raw in ((mp(100),area(rows)),(area(rows),mp(100)),(mp(205),mp(105),area(rows))):driver.verify_damage13_receipt(r,self.proof(*raw))
  for raw in ((area(rows),),(mp(100),),(mp(100),area(list(reversed(rows)))),(mp(100),area(rows),alarm(0))):
   with self.assertRaises(AssertionError):driver.verify_damage13_receipt(r,self.proof(*raw))
 def test_full_owner_bc33_cost_is_evidence_but_truncated31_is_not(self):
  b=bytearray(33);b[:2]=b'\xbc\x03';struct.pack_into('<H',b,24,100)
  r=self.receipt('confirmed',[])
  driver.verify_damage13_receipt(r,self.proof(bytes(b),area([])))
  with self.assertRaises(AssertionError):driver.verify_damage13_receipt(r,self.proof(bytes(b[:31]),area([])))
 def test_old_epoch_foreign_source_and_skill_do_not_ack(self):
  r=self.receipt('confirmed',[]);raw=packets(mp(100),area([],owner=23));raw.append(dict(epoch=6,data=area([]).hex()))
  p=driver.damage13_proofs(raw,7,22,self.target,200)
  self.assertFalse(p['area_results'])
  with self.assertRaises(AssertionError):driver.verify_damage13_receipt(r,p)
 def test_full_asset_diff_is_not_normalized_by_receipt_extraction(self):
  r=self.receipt();before=deepcopy(r);p=self.proof(alarm(0));original=deepcopy(p);driver.verify_damage13_receipt(r,p);self.assertEqual(r,before);self.assertEqual(p,original)
 def test_habitat_hint_only_walks_then_freshens_real_visible_entities(self):
  from types import SimpleNamespace
  from unittest.mock import Mock,patch
  initial=dict(epoch=7,ready=True,phase='online',world=dict(map='114',entities={},pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True))
  seen=deepcopy(initial);seen['world']['entities']={'4:27':dict(kind=4,status=0,hp=100)}
  fresh=deepcopy(seen);fresh['epoch']=8
  x=SimpleNamespace(page=Mock(),report={},save=Mock(),snapshot=Mock(),write=Mock(),wait=Mock(return_value=fresh))
  x.page.evaluate.return_value=dict(cell=[70,200],length=33,region=dict(label=2,xmin=70,xmax=93,ymin=175,ymax=201))
  with patch.object(driver,'walk',return_value=seen) as move,patch.object(driver,'complete',return_value=True):
   self.assertIs(driver.approach_damage_habitat(x,initial),fresh)
   self.assertEqual(move.call_args.args[1],[70,200]);self.assertEqual(move.call_args.kwargs['limit'],18)
   self.assertFalse(move.call_args.kwargs['stop_when'](initial));self.assertTrue(move.call_args.kwargs['stop_when'](seen))
   self.assertEqual(x.write.call_args.args[:2],('/api/resync',{'epoch':7}))
   self.assertFalse(x.wait.call_args.args[0](seen));self.assertTrue(x.wait.call_args.args[0](fresh))
   self.assertEqual(initial['world']['entities'],{});self.assertEqual(x.page.evaluate.call_args.args[1],[1,2])
 def test_no_interior_habitat_route_stops_without_move_or_resync(self):
  from types import SimpleNamespace
  from unittest.mock import Mock,patch
  x=SimpleNamespace(page=Mock(),write=Mock());x.page.evaluate.return_value=None
  with patch.object(driver,'walk') as move:
   with self.assertRaisesRegex(AssertionError,'No bounded interior route'):driver.approach_damage_habitat(x,dict(world=dict(map='114')))
   move.assert_not_called();x.write.assert_not_called()
 def test_uncertain_refusal_not_success(self):
  for status in ('pending','rejected','unconfirmed','conflict'):
   with self.assertRaises(AssertionError):driver.verify_damage13_receipt(self.receipt(status),self.proof(alarm(0)))

if __name__=='__main__':unittest.main()
