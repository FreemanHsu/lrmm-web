"""T1252 real Standalone/model, fake transport only. No external IO."""
import asyncio,copy,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'gateway')]
import test_blessed_synergy_session as new
from client import ProtocolError

class Review(unittest.IsolatedAsyncioTestCase):
 asyncSetUp=new.BlessedSynergySessionTests.asyncSetUp
 asyncTearDown=new.BlessedSynergySessionTests.asyncTearDown
 fresh=new.BlessedSynergySessionTests.fresh
 update=new.BlessedSynergySessionTests.update
 result=new.BlessedSynergySessionTests.result
 receipt=new.BlessedSynergySessionTests.receipt
 use=new.BlessedSynergySessionTests.use

 async def test_two_valid_profiles_queue_share_one_reservation(self):
  material=dict(self.material,slot=20,item=1018);target=dict(self.target,slot=21,item=9004)
  self.b.world['inventory']['pocket'].update({'20':material,'21':target})
  second=dict(self.obj,request_id='queued-old-profile',material_slot=20,expected_material=copy.deepcopy(material),target_slot=21,expected_target=copy.deepcopy(target))
  await self.b.request_lock.acquire()
  first=asyncio.create_task(self.use());await asyncio.sleep(0)
  later=asyncio.create_task(self.use(second));await asyncio.sleep(0)
  self.b.request_lock.release()
  self.assertEqual((await first)['profile_id'],'blessed-synergy-upgrade-1027-v1')
  with self.assertRaises(ValueError):await later
  self.assertEqual(len(self.sent),1)

 async def test_queued_result_is_not_ack_then_actual_writer_rejects_changed_target(self):
  entered,release=asyncio.Event(),asyncio.Event()
  async def send(payload,guard):
   entered.set();await release.wait()
   if not guard():raise ProtocolError('guard rejected')
   self.sent.append(payload)
  self.b.client.send_guarded=send
  task=asyncio.create_task(self.use());await asyncio.wait_for(entered.wait(),1)
  operation=self.b.inventory_intent
  await self.receipt('result')
  self.assertIsNone(operation.public()['observed']['result'])
  await self.receipt('target')
  self.assertFalse(operation.public()['observed']['target'])
  release.set();result=await task
  self.assertEqual(result['status'],'unconfirmed');self.assertFalse(self.sent)

 async def test_fixed_conflict_preserves_history_across_kind_and_malformed_tail(self):
  await self.use();await self.receipt('result',2)
  result=copy.deepcopy(self.result());history=copy.deepcopy(self.b._inventory_previous)
  self.assertEqual(result['status'],'conflict');self.assertIsNone(result['expected_after']['target'])
  for packet in (bytes.fromhex('c4010013'),b'\xc4',bytes.fromhex('c4000213')):
   await self.b.on_packet(packet,110)
  self.assertEqual(self.result(),result);self.assertEqual(self.b._inventory_previous,history)
  self.assertEqual(history[1]['operation']['profile_id'],'blessed-synergy-upgrade-1027-v1')
  self.assertEqual(len(self.sent),1)

if __name__=='__main__':unittest.main(verbosity=2)
