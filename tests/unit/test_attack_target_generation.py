"""Real dispatcher + Connection write lock, synthetic authority only; no network."""
import _paths
import asyncio,copy,struct,unittest
from client import GameClient
import test_subset_move_session as fixture
from gameplay import attack_request
from test_owner_pet_session import delta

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
 async def mutate(self,kind):
  old=self.b.world['entities']['4:27']
  if kind=='removed':del self.b.world['entities']['4:27']
  elif kind=='generation':self.b.world['entities']['4:27']=dict(old,entry_generation=3)
  elif kind=='resource':old['resource']=2
  elif kind=='dead':old.update(hp=0,status=1)
  elif kind=='id':old['id']=28
  elif kind=='owner_dead':await self.b.on_packet(struct.pack('<BHB2B5x',0x6e,(3<<13)|17,1,10,10),20)
  elif kind=='pet_zero':await self.b.on_packet(delta(active=0,index=10,value=0),20)
  elif kind in ('pet_dead','pet_variant'):
   await self.b.on_packet(struct.pack('<BHB2B5x',0x6e,17,1 if kind=='pet_dead' else 2,10,10),20)
  elif kind=='other_target':self.b.world['combat']['target']='4:28'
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
   self.assertFalse(task.done());await self.mutate(kind)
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
   self.assertFalse(task.done());await self.mutate('generation')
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
 async def test_pet_then_owner_same_target_and_owner_position_stays_tainted_after_stop(self):
  self.assertEqual(await self.b.api_post('/api/attack',self.obj(0)),{'sent':True})
  self.assertTrue(self.b.motion_proof);self.assertFalse(self.b.motion_attack_tainted)
  self.assertEqual(await self.b.api_post('/api/attack',self.obj(3)),{'sent':True})
  self.assertEqual(self.payloads(),[attack_request(27,0),attack_request(27,3)])
  self.assertEqual([e['actor']for e in self.b.events if e['type']=='attack_requested'],[0,3])
  await self.b.api_post('/api/stop',dict(epoch=self.b.epoch))
  self.assertFalse(self.b.motion_proof);self.assertTrue(self.b.motion_attack_tainted)
 async def test_preexisting_dead_or_unknown_actor_is_rejected_before_send(self):
  for member,actor,changes in [
   (self.b.world['player'],3,[{'hp':0},{'hp':None},{'hp':True},{'status':1}]),
   (self.b.world['player'],0,[{'hp':0},{'status':1}]),
   (self.b.world['pets']['0:0'],0,[{'hp':0},{'hp':True},{'status':1},{'variant':1},{'variant':False}])]:
   original=copy.deepcopy(member)
   for change in changes:
    with self.subTest(actor=actor,change=change):
     member.update(change)
     with self.assertRaises(ValueError):await self.b.api_post('/api/attack',self.obj(actor))
     member.clear();member.update(original)
     self.assertEqual(self.frames,[]);self.assertTrue(self.b.ready);self.assertFalse(self.aborted)
     self.assertFalse(self.b.motion_attack_tainted)
 async def test_switch_requires_explicit_stop_until_active_target_removed(self):
  self.b.world['entities']['4:28']=dict(self.b.world['entities']['4:27'],id=28,entry_generation=3)
  other=dict(self.obj(),target='4:28',expected_target=dict(resource=1,entry_generation=3))
  await self.b.api_post('/api/attack',self.obj(0))
  with self.assertRaises(ValueError):await self.b.api_post('/api/attack',other)
  self.assertEqual(self.payloads(),[attack_request(27,0)])
  self.assertEqual(self.b.world['combat']['target'],'4:27')
  self.assertFalse(self.b.motion_attack_tainted)
  await self.b.api_post('/api/stop',dict(epoch=self.b.epoch))
  await self.b.api_post('/api/attack',other)
  await self.b.on_packet(struct.pack('<BH',0x6d,(4<<13)|(28<<3)),20)
  await self.b.api_post('/api/attack',self.obj(0))
  self.assertEqual(self.payloads(),[attack_request(27,0),bytes.fromhex('72 0a0a 0a0a 0a0a'),attack_request(28,3),attack_request(27,0)])
 async def test_same_key_new_generation_is_not_a_join(self):
  await self.b.api_post('/api/attack',self.obj(0))
  await self.mutate('generation')
  fresh=dict(self.obj(),expected_target=dict(resource=1,entry_generation=3))
  with self.assertRaises(ValueError):await self.b.api_post('/api/attack',fresh)
  self.assertEqual(self.payloads(),[attack_request(27,0)])
  await self.b.api_post('/api/stop',dict(epoch=self.b.epoch))
  self.assertEqual(await self.b.api_post('/api/attack',fresh),{'sent':True})
 async def test_pet_death_after_write_keeps_sent_without_new_reservation(self):
  async def hook():await self.mutate('pet_dead')
  self.hook=hook
  self.assertEqual(await self.b.api_post('/api/attack',self.obj(0)),{'sent':True})
  self.assertEqual(self.payloads(),[attack_request(27,0)])
  self.assertFalse(self.aborted);self.assertTrue(self.b.ready)
  self.assertIsNone(self.b.world['combat']['target'])
  self.assertFalse(any(e['type']=='attack_requested'for e in self.b.events))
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
  async def hook():await self.mutate('generation')
  self.hook=hook
  with self.assertRaises(ValueError):await self.b.api_post('/api/attack',self.obj())
  self.assertEqual(self.payloads(),[attack_request(27,3)]);self.assertTrue(self.aborted)
  self.assertFalse(any(e['type']=='attack_requested' for e in self.b.events))

for actor in (3,0):
 async def request_test(self,actor=actor):await self.rejected_request(actor)
 setattr(AttackTargetGeneration,f'test_request_queue_actor{actor}_replacement',request_test)
 for change in ('generation','removed','dead','resource','id','owner_dead','other_target')+(('pet_zero','pet_dead','pet_variant') if actor==0 else ()):
  async def socket_test(self,actor=actor,change=change):await self.rejected_socket(actor,change)
  setattr(AttackTargetGeneration,f'test_socket_queue_actor{actor}_{change}',socket_test)
if __name__=='__main__':unittest.main()
