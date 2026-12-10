"""Whole-gateway synthetic purchase observation and ownership; no network."""
import _paths
import asyncio,copy,json,struct,unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_shop_integration

class ShopPurchaseIntegration(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_shop_integration.ShopIntegrationTests.asyncSetUp(self)
  self.timers=[];self.b.task=self.timers.append
  self.b.world['map']='111';self.b.world['entities']['5:7']['resource']=66
  self.b.world['player']['gold']=1000
  self.b.world.update(skills_snapshot_complete=True,pets_snapshot_complete=True,initial_sections={})
  self.b.seen.add(0x68);self.b.gold_context=(self.b.epoch,self.b.client,self.b.world)
  self.b.shop_session.request('catalog',7,66)
  await self.b.on_packet(b'\x9c\x07\0\x64\1'+struct.pack('<BII',2,806,100),100)
  self.obj={'epoch':1,'request_id':'purchase','npc_key':'5:7','expected_resource':66,'revision':1,'slot':0,
            'expected':{'kind':2,'resource':806,'base_price':100,'tax_ratio':100,'quantity':1,'total':100}}
 async def asyncTearDown(self):
  for timer in self.timers:timer.close()
  await test_shop_integration.ShopIntegrationTests.asyncTearDown(self)
 async def buy(self,obj=None):return await self.b.api_post('/api/shop/buy-one',obj or self.obj)
 async def item(self,slot=0,item=806):
  await self.b.on_packet(bytes([0x85,slot,1])+struct.pack('<HHBBIBB',item,1,0,0,0,0,0),101)
 async def gold(self,value=900):await self.b.on_packet(struct.pack('<BI',0xbe,value),102)
 def operation(self):return self.b.world['shop_operation']
 async def test_two_real_dispatch_observations_complete_once_and_cache_after_close(self):
  result=await self.buy();self.assertEqual(result['status'],'pending');self.assertEqual(self.sent,[bytes.fromhex('9d076401000100')])
  await self.item();self.assertTrue(self.operation()['inventory_observed']);self.assertEqual(self.operation()['status'],'pending')
  await self.gold();self.assertEqual(self.operation()['status'],'confirmed');self.assertIsNone(self.b.shop_purchase_intent)
  await self.b.api_post('/api/shop/close',{'epoch':1,'request_id':'catalog'})
  self.assertEqual((await self.buy())['status'],'confirmed');self.assertEqual(len(self.sent),1)
  with self.assertRaises(ValueError):await self.buy(dict(self.obj,slot=1))
  for change in ({'slot':False},{'revision':True},{'expected_resource':66.0},{'expected':{**self.obj['expected'],'total':100.0}}):
   with self.assertRaises(ValueError):await self.buy(dict(self.obj,**change))
 async def test_reverse_evidence_order_and_same_balance_do_not_confirm_early(self):
  await self.buy();await self.gold(1000);self.assertEqual(self.operation()['status'],'pending')
  self.assertTrue(self.operation()['gold_received']);self.assertFalse(self.operation()['gold_observed'])
  await self.gold();self.assertEqual(self.operation()['status'],'pending')
  await self.item(0);self.assertEqual(self.operation()['status'],'confirmed');self.assertEqual(self.operation()['slot'],0)
 async def test_shared_locks_and_catalog_close_do_not_cancel_economic_request(self):
  target=self.b.world['entities']['4:27']
  attack=dict(target='4:27',expected_target={k:target[k] for k in ('resource','entry_generation')})
  await self.buy()
  calls=[('/api/shop/open',{'request_id':'read','npc_key':'5:7','expected_resource':66}),('/api/move',{'targets':[[10,10]]*4}),('/api/attack',attack),('/api/stop',{}),('/api/pickup',{'drop_id':0}),('/api/core/pickup',{}),('/api/inventory/move',{}),('/api/inventory/use-hp',{}),('/api/npc/open',{'npc_key':'5:7','expected_resource':66}),('/api/skill/self-heal',{'request_id':'heal','expected':{'skill':6,'level':5}}),('/api/resync',{})]
  for path,obj in calls:
   with self.subTest(path=path),self.assertRaisesRegex(ValueError,'购买'):await self.b.api_post(path,{'epoch':1,**obj})
  await self.b.api_post('/api/shop/close',{'epoch':1,'request_id':'catalog'})
  self.assertIsNotNone(self.b.shop_purchase_intent);self.assertEqual(len(self.sent),1)
  await self.item();await self.gold();self.assertEqual(self.operation()['status'],'confirmed')
 async def test_strict_schema_price_identity_and_snapshot_rejections_send_nothing(self):
  changes=[{'epoch':True},{'slot':True},{'revision':True},{'expected_resource':66.0},{'npc_key':'5:8'},{'revision':2},{'extra':1}]
  for change in changes:
   with self.subTest(change=change),self.assertRaises(ValueError):await self.buy(dict(self.obj,**change))
  for key,value in [('kind',1),('resource',807),('base_price',101),('tax_ratio',101),('quantity',2),('total',True)]:
   with self.subTest(key=key),self.assertRaises(ValueError):await self.buy(dict(self.obj,expected={**self.obj['expected'],key:value}))
  self.b.world['pets_snapshot_complete']=False
  with self.assertRaises(ValueError):await self.buy()
  self.b.world['pets_snapshot_complete']=True;self.b.world['player']['gold']=99
  with self.assertRaises(ValueError):await self.buy()
  self.assertEqual(self.sent,[])
 async def test_partial_phase_loss_retains_unconfirmed_without_new_entry_confirmation(self):
  await self.buy();await self.item();self.b.set_phase('reconnecting')
  self.assertEqual(self.operation()['status'],'unconfirmed');self.assertTrue(self.operation()['inventory_observed'])
  await self.gold();self.assertEqual(self.operation()['status'],'unconfirmed')
  self.b.epoch+=1;self.b.world=copy.deepcopy(self.b.world);self.b.reset_shop_entry();self.b.reset_shop_purchase_entry()
  self.assertEqual(self.operation()['status'],'unconfirmed');self.assertTrue(self.operation()['prior_session'])
  self.assertEqual(self.b.shop_purchase_requests,{});self.assertEqual(len(self.sent),1)
 async def test_unexpected_inventory_is_applied_but_conflict_forces_resync(self):
  await self.buy();await self.item(item=807)
  self.assertEqual(self.b.world['inventory']['pocket']['0']['item'],807)
  self.assertEqual(self.operation()['status'],'conflict');self.assertTrue(self.aborted);self.assertFalse(self.b.ready)
 async def test_matching_notice_pending_purchase_aborts_without_buy_replay(self):
  await self.buy();await self.b.on_packet(b'\x52\0\x07',103)
  self.assertEqual(self.operation()['status'],'unconfirmed');self.assertTrue(self.aborted);self.assertEqual(len(self.sent),1)
 async def test_full_snapshot_is_not_purchase_ack(self):
  await self.buy();await self.b.on_packet(b'\x68\0\0',104)
  self.assertEqual(self.operation()['status'],'unconfirmed');self.assertTrue(self.aborted)
 async def test_send_error_after_confirmed_reply_cannot_downgrade_or_abort(self):
  async def send(body):self.sent.append(body);await self.item();await self.gold();raise OSError('after reply')
  self.b.client.send=send
  self.assertEqual((await self.buy())['status'],'confirmed');self.assertFalse(self.aborted)
 async def test_send_error_without_reply_recovers_without_resend(self):
  async def send(body):self.sent.append(body);raise OSError('unknown')
  self.b.client.send=send
  self.assertEqual((await self.buy())['status'],'unconfirmed');self.assertTrue(self.aborted);self.assertEqual(len(self.sent),1)
 async def test_bounded_send_timeout_and_task_cancel_recover_owned_context(self):
  entered=asyncio.Event()
  async def send(body):self.sent.append(body);entered.set();await asyncio.Future()
  self.b.client.send=send
  with patch('shop_purchase_session.SEND_TIMEOUT',.001):self.assertEqual((await self.buy())['status'],'unconfirmed')
  self.assertTrue(self.aborted);self.assertEqual(len(self.sent),1)
 async def test_cancel_during_owned_send_marks_unknown_and_preserves_cancel(self):
  entered=asyncio.Event()
  async def send(body):self.sent.append(body);entered.set();await asyncio.Future()
  self.b.client.send=send;task=asyncio.create_task(self.buy());await entered.wait();task.cancel()
  with self.assertRaises(asyncio.CancelledError):await task
  self.assertTrue(self.aborted);self.assertEqual(self.operation()['status'],'unconfirmed')
 async def test_reply_timeout_and_old_timer_after_new_flow(self):
  await self.buy()
  with patch('shop_purchase_session.REPLY_TIMEOUT',0):await self.timers.pop(0)
  self.assertEqual(self.operation()['status'],'unconfirmed');self.assertTrue(self.aborted)
 async def test_old_send_return_or_failure_cannot_write_or_close_new_world(self):
  for fail in (False,True):
   with self.subTest(fail=fail):
    # Fresh independent entry context; the prior synthetic operation is historical.
    self.b.ready=True;self.b.epoch+=1;self.b.world=copy.deepcopy(self.b.world);self.b.reset_shop_entry();self.b.reset_shop_purchase_entry()
    self.b.gold_context=(self.b.epoch,self.b.client,self.b.world)
    self.b.shop_session.request('catalog',7,66);await self.b.on_packet(b'\x9c\x07\0\x64\1'+struct.pack('<BII',2,806,100),200)
    obj={**self.obj,'epoch':self.b.epoch};self.aborted=False
    async def send(body):
     self.sent.append(body);self.b.epoch+=1;self.b.world=copy.deepcopy(self.b.world)
     self.b.reset_shop_entry();self.b.reset_shop_purchase_entry()
     if fail:raise OSError('old send')
    self.b.client.send=send
    with self.assertRaises(ValueError):await self.buy(obj)
    self.assertFalse(self.aborted);self.assertTrue(self.operation()['prior_session'])
    self.assertEqual(self.operation()['status'],'unconfirmed')

 def replace_one_coordinate(self,name):
  if name=='epoch':self.b.epoch+=1
  elif name=='client':self.b.client=copy.copy(self.b.client)
  elif name=='world':self.b.world=copy.deepcopy(self.b.world)
  elif name=='zone':self.b.client.zone=copy.copy(self.b.client.zone)
  elif name=='flow':self.b.shop_session=copy.deepcopy(self.b.shop_session)
  else:raise AssertionError(name)

 async def test_each_context_coordinate_isolates_send_success_error_and_cancel(self):
  for coordinate in ('epoch','client','world','zone','flow'):
   for completion in ('success','error','cancel'):
    with self.subTest(coordinate=coordinate,completion=completion):
     h=ShopPurchaseIntegration();await h.asyncSetUp()
     try:
      entered=asyncio.Event();release=asyncio.Event()
      async def send(body):
       h.sent.append(body);entered.set();await release.wait()
       if completion=='error':raise OSError('old context')
      h.b.client.send=send;task=asyncio.create_task(h.buy());await entered.wait()
      h.replace_one_coordinate(coordinate);before=copy.deepcopy(h.b.world)
      if completion=='cancel':task.cancel()
      else:release.set()
      with self.assertRaises(asyncio.CancelledError if completion=='cancel' else ValueError):await task
      self.assertFalse(h.aborted);self.assertTrue(h.b.ready)
      self.assertEqual(h.b.world,before);self.assertEqual(len(h.sent),1)
      self.assertEqual(h.timers,[])
     finally:await h.asyncTearDown()

 async def test_each_context_coordinate_isolates_reply_timer_and_observers(self):
  for coordinate in ('epoch','client','world','zone','flow'):
   with self.subTest(coordinate=coordinate):
    h=ShopPurchaseIntegration();await h.asyncSetUp()
    try:
     await h.buy();h.replace_one_coordinate(coordinate)
     before=copy.deepcopy(h.b.world);operation=h.b.shop_purchase_intent.public()
     h.b.observe_shop_purchase_gold(900)
     h.b.observe_shop_purchase_inventory(slot=17)
     h.b.observe_shop_purchase_inventory(full=True)
     h.b.invalidate_shop_purchase_npc('5:7')
     with patch('shop_purchase_session.REPLY_TIMEOUT',0):await h.timers.pop(0)
     self.assertFalse(h.aborted);self.assertTrue(h.b.ready)
     self.assertEqual(h.b.world,before)
     self.assertEqual(h.b.shop_purchase_intent.public(),operation)
     self.assertEqual(len(h.sent),1)
    finally:await h.asyncTearDown()

if __name__=='__main__':unittest.main()
