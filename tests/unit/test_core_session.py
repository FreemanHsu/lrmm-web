"""Offline core integration: synthetic authority packets, not real acquisition."""
import _paths
import asyncio,copy,struct,unittest
import test_gameplay
from test_core_pickup import pet,world_pets
from bridge import now
from gameplay import ground_entry

class CoreSession(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_gameplay.GameplaySession.asyncSetUp(self)
  self.b.world.update(map='112',clock={'server_tick':1000,'received_ms':now()},pets_snapshot_complete=False)
  self.b.world['player'].update(hp=100,max_hp=100,cell=[10,10])
  # Exercise the real 67 dispatcher: public rows alone are no longer a valid
  # core baseline; the private entry lifecycle must own these observations.
  self.b.reset_owner_pet_entry()
  for record in world_pets().values():
   await self.b.on_packet(b'\x67'+bytes.fromhex(record['record_hex']),now())
  self.b.pet_snapshot.finish();self.b.world['pets_snapshot_complete']=True
  self.b.world['drops']['4']={'id':4,'kind':1,'resource':419,'variant':0,'cell':[11,10],'generation':1,'received_ms':1}
  self.expected={k:v for k,v in self.b.world['drops']['4'].items() if k!='received_ms'}
  self.obj=dict(epoch=1,request_id='core-one',expected=copy.deepcopy(self.expected))
  self.new=pet();self.wire=b'\x67'+bytes.fromhex(self.new['record_hex']);self.ack=b'\x87'+struct.pack('<HH',3<<13|22,4)
 async def asyncTearDown(self):await test_gameplay.GameplaySession.asyncTearDown(self)
 async def pickup(self,obj=None):return await self.b.api_post('/api/core/pickup',obj or self.obj)
 async def test_waiting_for_socket_cannot_capture_an_unrelated_pet_and_ack(self):
  send=self.b.client.send_guarded
  async def delayed(payload,guard):
   await self.b.on_packet(self.wire,1)
   await self.b.on_packet(self.ack,2)
   await send(payload,guard)
  self.b.client.send_guarded=delayed
  self.assertEqual((await self.pickup())['status'],'unconfirmed')
  self.assertEqual(self.sent,[]);self.assertTrue(self.aborted)
 async def test_waiting_for_socket_revalidates_authoritative_range(self):
  send=self.b.client.send_guarded
  async def delayed(payload,guard):
   self.b.latest[0]['cell']=[7,10]
   await send(payload,guard)
  self.b.client.send_guarded=delayed
  self.assertEqual((await self.pickup())['status'],'unconfirmed')
  self.assertEqual(self.sent,[]);self.assertTrue(self.aborted)
 async def test_pet_then_own_ack_confirms_once_without_synthetic_pocket_write(self):
  before=copy.deepcopy(self.b.world['pets']);r=await self.pickup();self.assertEqual(r['status'],'pending');self.assertEqual(self.b.world['pets'],before)
  await self.b.on_packet(self.wire,1);self.assertEqual(self.b.world['inventory_operation']['status'],'pending')
  await self.b.on_packet(self.ack,2);self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')
  self.assertEqual(self.b.world['pets']['1:3']['raw_hash'],self.new['raw_hash'])
  self.assertEqual((await self.pickup())['status'],'confirmed');self.assertEqual(self.sent,[b'\x81\x04\0'])
  self.assertFalse(self.b.world['pickup_pending']);self.assertIsNone(self.b.inventory_intent)
 async def test_ack_first_and_disappearance_alone_never_confirms(self):
  await self.pickup();await self.b.on_packet(self.ack,1)
  self.assertEqual(self.b.world['inventory_operation']['status'],'pending');self.assertNotIn('4',self.b.world['drops'])
  await self.b.on_packet(self.wire,2);self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')
 async def test_core_zero_variant_is_not_count(self):
  d=ground_entry(struct.pack('<BHIHBB',0x70,(1<<13)|4,419,0,11,10))
  self.assertEqual(d['variant'],0);self.assertEqual(d['resource'],419);self.assertNotIn('count',d);self.assertNotIn('item',d)
  await self.b.on_packet(struct.pack('<BHIHBB',0x70,(1<<13)|4,419,0,11,10),1)
  g=self.b.world['drops']['4']['generation'];await self.b.on_packet(struct.pack('<BHIHBB',0x70,(1<<13)|4,419,0,11,10),2)
  self.assertGreater(self.b.world['drops']['4']['generation'],g)
 async def test_missing_snapshot_stale_generation_distance_dead_and_moving_refuse_locally(self):
  self.b.world['pets_snapshot_complete']=False
  with self.assertRaises(ValueError):await self.pickup()
  self.b.world['pets_snapshot_complete']=True
  for patch in ({'epoch':0},{'request_id':True},{'expected':dict(self.expected,generation=2)},{'expected':dict(self.expected,id=True)}):
   with self.assertRaises(ValueError):await self.pickup(dict(self.obj,**patch))
  self.b.latest[0]['target']=[1,1];self.b.latest[0]['cell']=[1,1]
  with self.assertRaises(ValueError):await self.pickup()
  self.b.latest[0].update(cell=[7,10],target=[11,10],deadline=0)
  with self.assertRaises(ValueError):await self.pickup()
  self.b.latest[0].update(cell=[10,10],target=[10,10]);self.b.world['player']['hp']=0
  with self.assertRaises(ValueError):await self.pickup()
  self.assertEqual(self.sent,[])
 async def test_all_asset_and_movement_intents_share_one_pending_core(self):
  await self.pickup()
  for path,obj in [('/api/pickup',dict(drop_id=0)),('/api/move',dict(targets=[[10,10]]*4)),('/api/attack',dict(target='4:27')),('/api/stop',{}),('/api/inventory/move',dict(request_id='core-one',source_slot=18,target_slot=79,expected={}))]:
   with self.assertRaises(ValueError):await self.b.api_post(path,dict(epoch=1,**obj))
  self.assertEqual(len(self.sent),1)
 async def test_same_id_different_expectation_refuses_without_resend(self):
  await self.pickup()
  with self.assertRaises(ValueError):await self.pickup(dict(self.obj,expected=dict(self.expected,variant=1)))
  self.assertEqual(len(self.sent),1)
 async def test_hero_death_state_without_bd_refuses_core(self):
  await self.b.on_packet(struct.pack('<BHB2B',0x6e,(3<<13)|22,1,10,10)+bytes(5),1)
  self.assertEqual(self.b.world['player']['hp'],0)
  with self.assertRaises(ValueError):await self.pickup()
  self.assertEqual(self.sent,[])
 async def test_owner_reject_and_ordinary_unique_pickup_rejection(self):
  await self.pickup();await self.b.on_packet(b'\x86',1)
  self.assertEqual(self.b.world['inventory_operation']['status'],'rejected');self.assertFalse(self.aborted)
  await self.b.api_post('/api/pickup',test_gameplay.prepare_ordinary(self.b))
  self.b.world['drops']['2']=dict(self.b.world['drops']['0'],id=2)
  with self.assertRaises(ValueError):await self.b.api_post('/api/pickup',test_gameplay.ordinary_request(self.b,2,'ordinary-two'))
  await self.b.on_packet(b'\x86',2);self.assertFalse(self.b.world['pickup_pending'])
 async def test_partial_then_owner_reject_resyncs_as_conflict(self):
  await self.pickup();await self.b.on_packet(self.wire,1);await self.b.on_packet(b'\x86',2)
  self.assertEqual(self.b.world['inventory_operation']['status'],'conflict');self.assertTrue(self.aborted)
 async def test_reused_ground_id_and_unknown_pet_refresh_invalidate(self):
  await self.pickup();await self.b.on_packet(struct.pack('<BHIHBB',0x70,(1<<13)|4,419,0,11,10),1)
  self.assertEqual(self.b.world['inventory_operation']['status'],'conflict');self.assertTrue(self.aborted)
 async def test_pocket_delete_updates_complete_snapshot_without_unneeded_resync(self):
  before=copy.deepcopy(self.b.world['pets']);actors=copy.deepcopy(self.b.latest)
  await self.b.on_packet(b'\x91\x00',1)
  self.assertEqual(self.b.world['pets'],{k:v for k,v in before.items() if k!='1:0'})
  self.assertNotIn('1:0',self.b.owner_pets.snapshot()['records'])
  self.assertEqual(self.b.latest,actors)
  self.assertTrue(self.b.world['pets_snapshot_complete']);self.assertTrue(self.b.ready);self.assertFalse(self.aborted)
  self.assertEqual(self.sent,[])
 async def test_core_pending_pocket_delete_projects_state_then_resyncs_unconfirmed(self):
  await self.pickup();await self.b.on_packet(b'\x91\x00',1)
  self.assertNotIn('1:0',self.b.world['pets'])
  self.assertNotIn('1:0',self.b.owner_pets.snapshot()['records'])
  self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
  self.assertFalse(self.b.world['pets_snapshot_complete']);self.assertFalse(self.b.ready);self.assertTrue(self.aborted)
  await self.b.on_packet(self.wire,2);await self.b.on_packet(self.ack,3)
  self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
  self.assertNotIn('1:3',self.b.world['pets'])
  self.assertEqual(self.sent,[b'\x81\x04\0'])
 async def test_ordinary_foreign_pickup_quarantines_late_unidentified_rejection(self):
  await self.b.api_post('/api/pickup',test_gameplay.prepare_ordinary(self.b))
  await self.b.on_packet(b'\x87'+struct.pack('<HH',(3<<13)|23,0),1)
  self.assertTrue(self.aborted);self.assertFalse(self.b.ready)
  with self.assertRaises(ValueError):await self.pickup()
  old=self.b.inventory_intent;receipt=copy.deepcopy(self.b.world['inventory_operation'])
  await self.b.on_packet(b'\x86',2)
  self.assertIs(self.b.inventory_intent,old);self.assertEqual(receipt['status'],'conflict')
  self.assertEqual(self.b.world['inventory_operation'],receipt);self.assertFalse(self.b.ready)
 async def test_ordinary_disappearance_without_own_ack_requires_resync(self):
  await self.b.api_post('/api/pickup',test_gameplay.prepare_ordinary(self.b))
  await self.b.on_packet(b'\x71\0\0',1)
  self.assertTrue(self.aborted);self.assertFalse(self.b.ready)
  with self.assertRaises(ValueError):await self.pickup()
 async def test_partial_timeout_resyncs_and_never_resends(self):
  await self.pickup();await self.b.on_packet(self.wire,1);await asyncio.gather(*list(self.b.tasks))
  self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed');self.assertTrue(self.aborted);self.assertEqual(len(self.sent),1)
 async def test_old_send_completion_does_not_abort_or_mutate_new_world(self):
  original=self.b.client
  async def replaced(payload):
   self.sent.append(payload);self.b.epoch=2;self.b.client=copy.copy(original);self.b.inventory_intent=None;self.b.inventory_requests={};self.b.world=copy.deepcopy(self.b.world);self.b.world['inventory_operation']=None
   raise OSError('old socket')
  original.send=replaced
  with self.assertRaises(ValueError):await self.pickup()
  self.assertFalse(self.aborted);self.assertIsNone(self.b.world['inventory_operation']);self.assertEqual(self.b.inventory_requests,{})

if __name__=='__main__':unittest.main()
