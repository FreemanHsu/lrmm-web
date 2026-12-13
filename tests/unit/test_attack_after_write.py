"""Synthetic 6E on the real dispatcher inside actual Connection.drain; no network."""
import _paths
import asyncio,struct,unittest
import test_attack_target_generation as fixture
from client import GameClient
from bridge import AttackTargetRejected
from gameplay import attack_request

class AttackAfterWriteTests(unittest.IsolatedAsyncioTestCase):
 asyncTearDown=fixture.AttackTargetGeneration.asyncTearDown
 obj=fixture.AttackTargetGeneration.obj
 payloads=fixture.AttackTargetGeneration.payloads
 async def asyncSetUp(self):
  await fixture.AttackTargetGeneration.asyncSetUp(self)
  self.b.world['entities']['4:27'].update(key='4:27',cell=[10,10],target=[10,10],motion_revision=0)
 async def death(self):
  await self.b.on_packet(struct.pack('<BHB2B5x',0x6e,(4<<13)|27,1,10,10),20)
 async def confirmed_write_dead_target(self,actor):
  # Existing reservation may be cleared by the real death reducer during drain.
  self.b.world['combat']['target']='4:27'
  self.hook=self.death
  self.assertEqual(await self.b.api_post('/api/attack',self.obj(actor)),{'sent':True})
  self.assertEqual(self.payloads(),[attack_request(27,actor)])
  self.assertFalse(self.aborted);self.assertTrue(self.b.ready)
  self.assertEqual(self.b.phase,'online')
  self.assertEqual(self.b.world['entities']['4:27']['hp'],0)
  self.assertIsNone(self.b.world['combat']['target'])
  self.assertFalse(any(e['type']=='attack_requested' for e in self.b.events))
  self.assertTrue(any(e['type']=='entity_state'and e['status']==1 for e in self.b.events))
 async def test_normal_owner_death_after_write(self):await self.confirmed_write_dead_target(3)
 async def test_normal_pet_death_after_write(self):await self.confirmed_write_dead_target(0)
 async def test_party_kill_before_next_member_has_bound_prewrite_proof(self):
  self.assertEqual(await self.b.api_post('/api/attack',self.obj(3)),{'sent':True})
  self.hook=self.death
  self.assertEqual(await self.b.api_post('/api/attack',self.obj(0)),{'sent':True})
  obj=self.obj(2)
  with self.assertRaises(AttackTargetRejected) as caught:await self.b.api_post('/api/attack',obj)
  self.assertEqual(caught.exception.reply,dict(reason='attack_target_changed',sent=False,
   epoch=self.b.epoch,actor=2,generation=obj['generation'],target='4:27',resource=1,
   entry_generation=2,error=str(caught.exception)))
  self.assertEqual(self.payloads(),[attack_request(27,3),attack_request(27,0)])
  self.assertTrue(self.b.ready);self.assertFalse(self.aborted)
 async def test_real_6e_before_write_still_zero_frames(self):
  entered=asyncio.Event();client=self.b.client
  async def guarded(payload,guard):
   entered.set();await GameClient.send_guarded(client,payload,guard)
  client.send_guarded=guarded;await self.zone.lock.acquire()
  task=asyncio.create_task(self.b.api_post('/api/attack',self.obj()))
  try:await asyncio.wait_for(entered.wait(),1);await self.death()
  finally:self.zone.lock.release()
  with self.assertRaises(ValueError):await task
  self.assertEqual(self.frames,[])
 async def test_removed_after_write_is_still_uncertain(self):
  async def remove():await self.b.on_packet(struct.pack('<BH',0x6d,(4<<13)|(27<<3)),20)
  self.hook=remove
  with self.assertRaises(ValueError) as caught:await self.b.api_post('/api/attack',self.obj())
  self.assertNotIsInstance(caught.exception,AttackTargetRejected)
  self.assertEqual(self.payloads(),[attack_request(27,3)])
  self.assertTrue(self.aborted);self.assertEqual(self.b.phase,'reconnecting')
  self.assertFalse(any(e['type']=='attack_requested'for e in self.b.events))
 async def test_living_hp_change_after_write_stays_normal(self):
  async def change():self.b.world['entities']['4:27'].update(hp=91)
  self.hook=change
  self.assertEqual(await self.b.api_post('/api/attack',self.obj()),{'sent':True})
  self.assertEqual(self.payloads(),[attack_request(27,3)])
  self.assertEqual(self.b.world['combat']['target'],'4:27');self.assertFalse(self.aborted)
  self.assertEqual(sum(e['type']=='attack_requested'for e in self.b.events),1)
 async def test_default_after_guard_preserves_old_behavior(self):
  live=[True]
  async def change():live[0]=False
  self.hook=change
  with self.assertRaises(ValueError):await self.b.send_motion_action(b'\x73\x0a\x0a',lambda:live[0])
  self.assertEqual(self.payloads(),[b'\x73\x0a\x0a'])
  self.assertTrue(self.aborted);self.assertEqual(self.b.phase,'reconnecting')
