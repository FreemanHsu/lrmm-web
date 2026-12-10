"""T086 full gateway shop wiring with synthetic packets; no sockets or assets."""
import _paths
import asyncio,copy,json,struct,unittest
import test_gameplay
from test_shop_session import catalog

class ShopIntegrationTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_gameplay.GameplaySession.asyncSetUp(self)
  self.b.client.characters=[]
  self.b.world['map']='057';self.b.world['player'].update(hp=100,max_hp=100,status=0)
  self.b.world['entities']['5:7']={'key':'5:7','kind':5,'id':7,'resource':90,'cell':[11,11]}
  self.b.reset_shop_entry()
  self.obj={'epoch':1,'request_id':'catalog','npc_key':'5:7','expected_resource':90}
 async def asyncTearDown(self):await test_gameplay.GameplaySession.asyncTearDown(self)
 async def open(self):return await self.b.api_post('/api/shop/open',self.obj)
 async def test_real_dispatch_open_reply_snapshot_and_close_no_purchase(self):
  inventory=copy.deepcopy(self.b.world['inventory'])
  await self.open();self.assertEqual(self.sent,[b'\x9b\x07\0'])
  await self.b.on_packet(catalog(items=((2,3704,5000),(255,0xffffffff,0xffffffff))),100)
  flow=self.b.state()['shop_session'];self.assertEqual(flow['catalog']['items'][0]['base_price'],5000)
  self.assertEqual((await self.open())['status'],'received');self.assertEqual(len(self.sent),1)
  await self.b.api_post('/api/shop/close',{'epoch':1,'request_id':'catalog'})
  self.assertIsNone(self.b.state()['shop_session']['catalog']);self.assertEqual(self.sent,[b'\x9b\x07\0'])
  self.assertEqual(self.b.world['inventory'],inventory)
 async def test_pending_blocks_all_shared_intents_and_close_retains_lock(self):
  target=self.b.world['entities']['4:27']
  attack=dict(target='4:27',expected_target={k:target[k] for k in ('resource','entry_generation')})
  await self.open()
  requests=[('/api/move',{'targets':[[10,10]]*4}),('/api/attack',attack),('/api/stop',{}),('/api/pickup',{'drop_id':0}),('/api/core/pickup',{}),('/api/inventory/move',{}),('/api/inventory/use-hp',{}),('/api/npc/open',{'npc_key':'5:7','expected_resource':90,'request_id':'npc'}),('/api/skill/self-heal',{'expected':{'skill':6,'level':5},'request_id':'heal'}),('/api/resync',{})]
  for path,obj in requests:
   with self.subTest(path=path),self.assertRaisesRegex(ValueError,'商店'):await self.b.api_post(path,{'epoch':1,**obj})
  await self.b.api_post('/api/shop/close',{'epoch':1,'request_id':'catalog'})
  self.assertTrue(self.b.shop_session.pending['closed'])
  with self.assertRaisesRegex(ValueError,'商店'):await self.b.api_post('/api/stop',{'epoch':1})
  await self.b.on_packet(catalog(),101)
  self.assertIsNone(self.b.shop_session.catalog);self.assertIsNone(self.b.shop_session.pending)
  self.assertEqual(self.b.shop_session.requests['catalog']['status'],'closed')
  self.b.check_shop_idle();self.assertEqual(len(self.sent),1)
 async def test_notice_and_npc_removal_invalidate_only_current_catalog(self):
  await self.open();await self.b.on_packet(catalog(),100)
  await self.b.on_packet(b'\x52\0\x08',101);self.assertIsNotNone(self.b.shop_session.catalog)
  await self.b.on_packet(b'\x52\1\x07\xff',102);self.assertIsNone(self.b.shop_session.catalog)
  self.obj['request_id']='next';await self.open();await self.b.on_packet(catalog(),103)
  await self.b.on_packet(b'\x6d'+struct.pack('<H',(5<<13)|(7<<3)),104)
  self.assertIsNone(self.b.shop_session.catalog);self.assertNotIn('5:7',self.b.world['entities'])
  self.assertEqual(len(self.sent),2)
 async def test_pending_npc_reuse_aborts_owned_zone_and_does_not_reopen(self):
  await self.open()
  entity=b'\x6a'+struct.pack('<HH',5<<13|7<<3,91<<5)+bytes([0,11,11])+bytes(8)
  await self.b.on_packet(entity,100)
  self.assertTrue(self.aborted);self.assertFalse(self.b.ready)
  self.assertTrue(self.b.shop_session.uncertain)
  await self.b.on_packet(catalog(),101);self.assertIsNone(self.b.shop_session.catalog)
  self.assertEqual(len(self.sent),1)
 async def test_reviewed_bumai_profile_uses_same_transport_without_catalog_assumptions(self):
  self.b.world['map']='111';self.b.world['entities']['5:7']['resource']=66;self.obj['expected_resource']=66
  await self.open();await self.b.on_packet(catalog(items=((2,806,100),(2,806,100))),100)
  self.assertEqual(self.sent,[b'\x9b\x07\0'])
  self.assertEqual(len(self.b.shop_session.catalog['items']),2,'catalog order and duplicates remain server data')
  self.assertEqual(self.b.state()['shop_capabilities']['66']['purchase_profiles']['806'],{'profile_id':'ordinary-806-v1','item':806,'max_count':1,'generation':'ordinary-zero-v1'})
 async def test_phase_latches_until_new66_and_old_reply_never_copies_forward(self):
  await self.open();old=self.b.shop_session
  self.b.set_phase('reconnecting');await self.b.on_packet(catalog(),100)
  self.assertTrue(old.uncertain);self.assertEqual(old.requests['catalog']['status'],'unconfirmed')
  rows=json.loads((_paths.ROOT/'tests/fixtures/entry-packets.json').read_text())
  packet=next(bytes.fromhex(r['data']) for r in rows if r['data'].startswith('66'))
  await self.b.on_packet(packet,101)
  self.assertIsNot(self.b.shop_session,old);self.assertFalse(self.b.shop_session.uncertain)
  await self.b.on_packet(catalog(),102);self.assertIsNone(self.b.shop_session.catalog)
  self.assertEqual(len(self.sent),1)

if __name__=='__main__':unittest.main()
