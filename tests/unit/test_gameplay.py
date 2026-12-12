import _paths
"""Captured live-server fixtures and rejection/isolation regressions; no networking."""
import unittest,json,struct,asyncio
from pathlib import Path
from gameplay import inventory_entry,inventory_delta,ground_entry,attack_event,attack_request
from entry import entity_entry
import test_standalone
FIX=json.loads((_paths.ROOT/'tests/fixtures/gameplay-fixture.json').read_text())
def packet(op):return next(bytes.fromhex(r['data'])for r in FIX if int(r['data'][:2],16)==op)
def prepare_ordinary(b):
 # Complete synthetic entry ownership for strict ordinary pickup integration.
 # Captured deltas remain original packets; this is not a new live acquisition.
 b.world['player'].update(name=b.client.character['name'],type=0,gold=4100,hp=100,max_hp=100,cell=[10,10])
 b.world.setdefault('map','112');b.world.update(skills=[],skill_points=0,quests={},skills_snapshot_complete=True,pets_snapshot_complete=True)
 b.seen.update((0x66,0x68));b.motion_proof=True;b.motion_attack_tainted=False
 if not b._owner_pet_current():b.reset_owner_pet_entry()
 b.world['drops']['0'].update(count=1,cell=[10,10],generation=1)
 b.world['drop_generation']=max(1,b.world.get('drop_generation',0))
 return ordinary_request(b)
def ordinary_request(b,identity=0,request_id='ordinary-one'):
 d=b.world['drops'][str(identity)]
 return dict(epoch=b.epoch,request_id=request_id,expected={k:d[k] for k in ('id','kind','item','count','cell','generation')})
class GameplayParsers(unittest.TestCase):
 def test_live_inventory_and_stack_updates(self):
  inv=inventory_entry(packet(0x68));self.assertEqual(inv['pocket']['1']['count'],96);self.assertEqual(len(inv['equipment']),11)
  updates=[inventory_delta(bytes.fromhex(r['data']))for r in FIX if r['data'].startswith('8506')]
  self.assertEqual([i['count']for _,i in updates],[1,2]);self.assertTrue(all(i['item']==107 for _,i in updates))
  for n in range(len(packet(0x68))):
   with self.assertRaises(ValueError):inventory_entry(packet(0x68)[:n])
  for wire in [bytes([0x85,80,0]),bytes([0x85,1,3]),packet(0x85)+b'\0']:
   with self.assertRaises(ValueError):inventory_delta(wire)
 def test_actual_drop_damage_moving_spawn(self):
  d=ground_entry(packet(0x70));self.assertEqual((d['kind'],d['item'],d['count']),(0,6162,1))
  hit=attack_event(packet(0x7b),22);self.assertEqual((hit['source'],hit['target'],hit['damage']),('3:22','4:27',690))
  self.assertEqual(attack_event(packet(0x7c),22)['source'],'4:27')
  e=entity_entry(packet(0x6c));self.assertTrue(e['max_hp']>0)
  for n in range(26):
   with self.assertRaises(ValueError):entity_entry(packet(0x6c)[:n])
 def test_attacks_cannot_address_players_or_invalid_actor(self):
  self.assertEqual(attack_request(27),bytes.fromhex('7a1b700000000000'))
  for args in [(-1,3),(1024,3),(27,4),(27,True)]:
   with self.assertRaises(ValueError):attack_request(*args)
class GameplaySession(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_standalone.SessionTests.asyncSetUp(self);self.b.loaded=True
  self.b.world.update(player={'budget':5,'entity_id':22,'hp':100,'status':0},pets={'0:0':{}},entities={'4:27':{'id':27,'kind':4,'status':0,'hp':100,'key':'4:27','resource':1,'entry_generation':1}},inventory={'pocket':{},'equipment':{}},drops={'0':{'id':0,'kind':0,'item':6162}},pickup_pending={})
 async def asyncTearDown(self):await test_standalone.SessionTests.asyncTearDown(self)
 async def test_pickup_only_changes_inventory_on_server_update(self):
  obj=prepare_ordinary(self.b)
  await self.b.api_post('/api/pickup',obj);self.assertEqual(self.sent,[b'\x81\0\0']);self.assertEqual(self.b.world['inventory']['pocket'],{})
  with self.assertRaises(ValueError):await self.b.api_post('/api/pickup',{'epoch':1,'drop_id':0})
  await self.b.on_packet(packet(0x85),100);self.assertEqual(self.b.world['inventory']['pocket']['5']['item'],6162)
  self.assertEqual(self.b.world['inventory_operation']['status'],'pending')
  await self.b.on_packet(b'\x87'+struct.pack('<HH',3<<13|22,0),101)
  self.assertFalse(self.b.world['drops']);self.assertFalse(self.b.world['pickup_pending'])
  self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')
  self.assertEqual((await self.b.api_post('/api/pickup',obj))['status'],'confirmed');self.assertEqual(len(self.sent),1)
  with self.assertRaises(ValueError):await self.b.api_post('/api/pickup',{'epoch':1,'drop_id':0})
 async def test_old_epoch_attacks_pickups_rejected_and_move_cancels(self):
  for path,obj in [('/api/attack',{'target':'4:27'}),('/api/pickup',{'drop_id':0}),('/api/stop',{})]:
   with self.assertRaises(ValueError):await self.b.api_post(path,{'epoch':0,**obj})
  await self.b.api_post('/api/attack',{'epoch':1,'target':'4:27','expected_target':{'resource':1,'entry_generation':1}});self.assertEqual(self.b.world['combat']['target'],'4:27')
  await self.b.send_move([[10,10]]*4);self.assertIsNone(self.b.world['combat']['target'])
  self.b.world['entities']['4:27']['status']=1
  with self.assertRaises(ValueError):await self.b.api_post('/api/attack',{'epoch':1,'target':'4:27','expected_target':{'resource':1,'entry_generation':1}})
  self.b.world['drops']['0']['kind']=1
  with self.assertRaises(ValueError):await self.b.api_post('/api/pickup',{'epoch':1,'drop_id':0})
