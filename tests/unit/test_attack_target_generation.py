"""Real dispatcher + Connection write lock, synthetic authority only; no network."""
import _paths
import asyncio,copy,unittest
from client import GameClient
import test_subset_move_session as fixture
from gameplay import attack_request

class AttackTargetGeneration(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await fixture.SubsetMoveSessionTests.asyncSetUp(self)
  self.b.world['entities']['4:27'].update(resource=1,entry_generation=2)
 asyncTearDown=fixture.SubsetMoveSessionTests.asyncTearDown
 payloads=fixture.SubsetMoveSessionTests.payloads
 def obj(self,actor=3):
  obj=dict(epoch=self.b.epoch,target='4:27',actor=actor,expected_target=dict(resource=1,entry_generation=2))
  if actor<3:obj['generation']=self.b.world['pets'][f'0:{actor}']['generation']
  return obj
 def mutate(self,kind):
  old=self.b.world['entities']['4:27']
  if kind=='removed':del self.b.world['entities']['4:27']
  elif kind=='generation':self.b.world['entities']['4:27']=dict(old,entry_generation=3)
  elif kind=='resource':old['resource']=2
  elif kind=='dead':old.update(hp=0,status=1)
  elif kind=='id':old['id']=28
  else:raise AssertionError(kind)
 async def rejected_socket(self,actor,kind):
  entered=asyncio.Event();client=self.b.client
  async def guarded(payload,guard):
   entered.set();await GameClient.send_guarded(client,payload,guard)
  client.send_guarded=guarded
  await self.zone.lock.acquire()
  task=asyncio.create_task(self.b.api_post('/api/attack',self.obj(actor)))
  try:
   await asyncio.wait_for(entered.wait(),1)
   self.assertFalse(task.done());self.mutate(kind)
  finally:self.zone.lock.release()
  with self.assertRaises(ValueError):await task
  self.assertEqual(self.frames,[])
  self.assertFalse(any(e['type']=='attack_requested' for e in self.b.events))
 async def rejected_request(self,actor):
  await self.b.request_lock.acquire();sequence=self.b.owner_motion_commands.sequence
  task=asyncio.create_task(self.b.api_post('/api/attack',self.obj(actor)))
  try:
   await asyncio.sleep(0)
   self.assertGreater(self.b.owner_motion_commands.sequence,sequence)
   self.assertFalse(task.done());self.mutate('generation')
  finally:self.b.request_lock.release()
  with self.assertRaises(ValueError):await task
  self.assertEqual(self.frames,[]);self.assertTrue(self.b.ready);self.assertFalse(self.aborted)
 async def test_expected_target_exact_types_bounds_and_no_fallback(self):
  base=self.obj();bad=[None,{},dict(resource=1),dict(resource=1,entry_generation=2,extra=0)]
  for key,values in [('resource',[True,0,65536,1.0,'1']),('entry_generation',[True,0,9007199254740992,2.0,'2'])]:
   for value in values:bad.append(dict(base['expected_target'],**{key:value}))
  for value in bad:
   with self.subTest(value=value),self.assertRaises(ValueError):await self.b.api_post('/api/attack',dict(base,expected_target=value))
  missing=dict(base);del missing['expected_target']
  with self.assertRaises(ValueError):await self.b.api_post('/api/attack',missing)
  for key in ('4:027','4:28','3:27'):
   with self.subTest(key=key),self.assertRaises(ValueError):await self.b.api_post('/api/attack',dict(base,target=key))
  self.assertEqual(self.frames,[])
 async def test_normal_owner_then_pet_original_bytes_and_stop(self):
  for actor in (3,0):
   self.assertEqual(await self.b.api_post('/api/attack',self.obj(actor)),{'sent':True})
  self.assertEqual(self.payloads(),[attack_request(27,3),attack_request(27,0)])
  self.assertEqual([e['actor']for e in self.b.events if e['type']=='attack_requested'],[3,0])
  await self.b.api_post('/api/stop',dict(epoch=self.b.epoch))
  self.assertEqual(self.payloads()[-1],bytes.fromhex('72 0a0a 0a0a 0a0a'))
 async def test_pet_generation_still_checked_under_socket_lock(self):
  entered=asyncio.Event();client=self.b.client
  async def guarded(payload,guard):
   entered.set();await GameClient.send_guarded(client,payload,guard)
  client.send_guarded=guarded;await self.zone.lock.acquire()
  task=asyncio.create_task(self.b.api_post('/api/attack',self.obj(0)))
  try:
   await asyncio.wait_for(entered.wait(),1)
   await self.b.on_packet(b'\x53\x00',20)
  finally:self.zone.lock.release()
  with self.assertRaises(ValueError):await task
  self.assertEqual(self.frames,[])
 async def test_same_identity_natural_target_update_during_socket_wait_allowed(self):
  entered=asyncio.Event();client=self.b.client
  async def guarded(payload,guard):
   entered.set();await GameClient.send_guarded(client,payload,guard)
  client.send_guarded=guarded;await self.zone.lock.acquire()
  task=asyncio.create_task(self.b.api_post('/api/attack',self.obj()))
  try:
   await asyncio.wait_for(entered.wait(),1)
   self.b.world['entities']['4:27'].update(hp=90,cell=[11,12],target=[12,12])
  finally:self.zone.lock.release()
  self.assertEqual(await task,{'sent':True});self.assertEqual(self.payloads(),[attack_request(27,3)])
 async def test_late_change_after_write_is_not_retried_or_reported_sent(self):
  async def hook():self.mutate('generation')
  self.hook=hook
  with self.assertRaises(ValueError):await self.b.api_post('/api/attack',self.obj())
  self.assertEqual(self.payloads(),[attack_request(27,3)]);self.assertTrue(self.aborted)
  self.assertFalse(any(e['type']=='attack_requested' for e in self.b.events))

for actor in (3,0):
 async def request_test(self,actor=actor):await self.rejected_request(actor)
 setattr(AttackTargetGeneration,f'test_request_queue_actor{actor}_replacement',request_test)
 for change in ('generation','removed','dead','resource','id'):
  async def socket_test(self,actor=actor,change=change):await self.rejected_socket(actor,change)
  setattr(AttackTargetGeneration,f'test_socket_queue_actor{actor}_{change}',socket_test)
if __name__=='__main__':unittest.main()
