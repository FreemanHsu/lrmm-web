"""Offline real dispatcher/send guards with synthetic pet records; no sockets."""
import _paths
import copy,unittest
import test_standalone
from test_owner_pet_session import packet,conversion
from client import ProtocolError

class OwnerMoveSessionTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_standalone.SessionTests.asyncSetUp(self)
  self.b.world['player'].update(hp=100,status=0)
  self.b.world.update(clock={'server_tick':100},pets={},entities={'4:27':dict(kind=4,id=27,status=0,hp=100,resource=1,entry_generation=1)})
  self.b.latest={0:self.b.latest[0]};self.b.latest[0]['position_valid']=True
  self.b.reset_owner_pet_entry()
  for slot in (0,2):await self.b.on_packet(packet(storage=0,slot=slot,budget=5),10)
  self.b.pet_snapshot.finish();self.b.loaded=True
 async def asyncTearDown(self):await test_standalone.SessionTests.asyncTearDown(self)
 def actors(self):
  return [dict(slot=slot,generation=motion['generation'],target=[14+slot,14]) for slot,motion in sorted(self.b.latest.items())]
 async def move(self,actors=None):return await self.b.api_post('/api/move',dict(epoch=1,actors=self.actors() if actors is None else actors))
 async def test_sparse_compact_bytes_and_actual_pending_slots(self):
  await self.move()
  self.assertEqual(self.sent,[bytes((0x72,14,14,15,14,17,14))])
  self.assertEqual(self.b.pending['slots'],[0,1,3])
 async def test_stop_uses_same_sparse_plan_without_hole_coordinates(self):
  await self.b.api_post('/api/stop',dict(epoch=1))
  self.assertEqual(self.sent,[bytes((0x72,10,10,10,10,10,10))])
 async def test_variant_one_is_not_a_wire_participant(self):
  body=bytearray(packet(storage=0,slot=2,budget=5));body[31]=1
  await self.b.on_packet(bytes(body),20)
  rows=[row for row in self.actors() if row['slot']!=3]
  await self.move(rows)
  self.assertEqual(self.sent,[bytes((0x72,14,14,15,14))]);self.assertEqual(self.b.pending['slots'],[0,1])
 async def test_removed_reused_generation_refuses_explicit_and_legacy_intent(self):
  old=self.actors()
  await self.b.on_packet(b'\x53\x02',20)
  await self.b.on_packet(conversion(0x8e,active=2,pocket=7),21)
  await self.b.on_packet(conversion(0x8f,active=2,pocket=7),22)
  self.assertNotEqual(old[-1]['generation'],self.b.latest[3]['generation'])
  for obj in (dict(epoch=1,actors=old),dict(epoch=1,targets=[[14,14]]*3)):
   with self.assertRaises(ValueError):await self.b.api_post('/api/move',obj)
  self.assertEqual(self.sent,[])
  await self.move();self.assertEqual(len(self.sent),1)
 async def test_write_lock_checks_generation_before_any_wire_write(self):
  async def guarded(payload,guard):
   await self.b.on_packet(b'\x53\x02',20)
   if not guard():raise ProtocolError('Stale synthetic roster')
   self.sent.append(payload)
  self.b.client.send_guarded=guarded
  with self.assertRaises(ValueError):await self.move()
  self.assertEqual(self.sent,[]);self.assertTrue(self.aborted)
 async def test_attack_version_is_checked_again_under_write_lock(self):
  gen=self.b.world['pets']['0:2']['generation']
  async def guarded(payload,guard):
   await self.b.on_packet(b'\x53\x02',20)
   if not guard():raise ProtocolError('Stale synthetic pet')
   self.sent.append(payload)
  self.b.client.send_guarded=guarded
  with self.assertRaises(ValueError):await self.b.api_post('/api/attack',dict(epoch=1,target='4:27',actor=2,generation=gen,expected_target=dict(resource=1,entry_generation=1)))
  self.assertEqual(self.sent,[]);self.assertIsNone(self.b.world['combat']['target'])
 async def test_stale_or_malformed_actor_intents_do_not_change_pending_or_send(self):
  rows=self.actors()
  bad=[rows[:-1],rows+[rows[-1]],copy.deepcopy(rows),copy.deepcopy(rows)]
  bad[2][-1]['generation']+=1;bad[3][-1]['target']=[True,14]
  for actors in bad:
   with self.assertRaises(ValueError):await self.move(actors)
   self.assertIsNone(self.b.pending)
  self.assertEqual(self.sent,[])

if __name__=='__main__':unittest.main()
