"""Whole-gateway approved ordinary-stack transfer integration, synthetic only."""
import _paths
import asyncio,copy,unittest
import test_inventory_session

class TransferSession(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_inventory_session.InventorySessionTests.asyncSetUp(self)
  self.timers=[];self.b.task=self.timers.append
  self.item.update(item=3704,count=986)
  self.b.world['inventory']['pocket']={'1':copy.deepcopy(self.item)}
  self.b.world['player'].update(hp=100,max_hp=100,status=0)
  self.b.world.update(pets_snapshot_complete=True,skills_snapshot_complete=True,initial_sections={})
  self.b.seen.add(0x68)
  self.obj=dict(epoch=1,request_id='quantity',source_slot=1,target_slot=79,count=1,
                expected_source=copy.deepcopy(self.item),expected_target=None)
 async def asyncTearDown(self):
  for t in self.timers:t.close()
  await test_inventory_session.InventorySessionTests.asyncTearDown(self)
 async def transfer(self,obj=None):return await self.b.api_post('/api/inventory/transfer',obj or self.obj)
 async def update(self,slot,item=None):
  await self.b.on_packet(test_inventory_session.InventorySessionTests.update(self,slot,item),101)
 def operation(self):return self.b.world['inventory_operation']
 async def test_material_split_and_merge_use_existing_authoritative_transport(self):
  self.item.update(item=319,count=3)
  self.b.world['inventory']['pocket']={'1':copy.deepcopy(self.item)}
  self.obj['expected_source']=copy.deepcopy(self.item)
  result=await self.transfer()
  self.assertEqual((result['mode'],result['status']),('split','pending'))
  source={**self.item,'count':2};target={**self.item,'slot':79,'count':1}
  await self.update(1,source);self.assertEqual(self.operation()['status'],'pending')
  await self.update(79,target);self.assertEqual(self.operation()['status'],'confirmed')
  result=await self.transfer({**self.obj,'request_id':'merge-material','source_slot':79,'target_slot':1,
                              'expected_source':target,'expected_target':source})
  self.assertEqual((result['mode'],result['status']),('merge','pending'))
  await self.update(79);self.assertEqual(self.operation()['status'],'pending')
  await self.update(1,self.item);self.assertEqual(self.operation()['status'],'confirmed')
  self.assertEqual(self.b.world['inventory']['pocket'],{'1':self.item})
  self.assertEqual(self.sent,[bytes.fromhex('8300014f0100'),bytes.fromhex('83004f010100')])
 async def test_family_cross_id_and_nonordinary_intents_never_send(self):
  source={**self.item,'item':319,'count':3};target={**source,'slot':79,'item':311,'count':2}
  self.b.world['inventory']['pocket']={'1':source,'79':target}
  obj={**self.obj,'expected_source':source,'expected_target':target}
  with self.assertRaises(ValueError):await self.transfer(obj)
  for changes in ({'item':806},{'count':1000},{'duration':1},{'option':False},{'synergy_level':0.0}):
   invalid={**source,**changes}
   self.b.world['inventory']['pocket']={'1':invalid}
   with self.subTest(changes=changes),self.assertRaises(ValueError):
    await self.transfer({**self.obj,'expected_source':invalid})
  self.assertEqual(self.sent,[])
 async def test_split_two_deltas_then_exact_cache_no_resend(self):
  before=copy.deepcopy(self.b.world['inventory']);r=await self.transfer()
  self.assertEqual(r['status'],'pending');self.assertEqual(r['mode'],'split')
  self.assertEqual(self.b.world['inventory'],before);self.assertEqual(self.sent,[bytes.fromhex('8300014f0100')])
  await self.update(79,{**self.item,'count':1});self.assertEqual(self.operation()['status'],'pending')
  await self.update(1,{**self.item,'count':985});self.assertEqual(self.operation()['status'],'confirmed')
  self.assertEqual((await self.transfer())['status'],'confirmed');self.assertEqual(len(self.sent),1)
  for change in ({'epoch':True},{'source_slot':True},{'count':1.0},{'count':2},{'expected_source':{**self.item,'count':986.0}}):
   with self.subTest(change=change),self.assertRaises(ValueError):await self.transfer({**self.obj,**change})
 async def test_merge_exhausts_source_and_preserves_total(self):
  target={**self.item,'slot':79,'count':1};self.b.world['inventory']['pocket']['79']=target
  self.obj.update(count=986,expected_target=copy.deepcopy(target))
  self.assertEqual((await self.transfer())['mode'],'merge')
  await self.update(1);self.assertEqual(self.operation()['status'],'pending')
  await self.update(79,{**target,'count':987});self.assertEqual(self.operation()['status'],'confirmed')
  self.assertEqual(self.b.world['inventory']['pocket']['79']['count'],987)
 async def test_typed_shapes_capacity_and_target_identity_never_send(self):
  for change in ({'extra':0},{'count':0},{'count':True},{'count':986},{'target_slot':1},{'expected_target':{}},{'expected_source':{**self.item,'duration':1}}):
   with self.subTest(change=change),self.assertRaises(ValueError):await self.transfer({**self.obj,**change})
  target={**self.item,'slot':79,'count':999};self.b.world['inventory']['pocket']['79']=target
  with self.assertRaises(ValueError):await self.transfer({**self.obj,'expected_target':target})
  with self.assertRaises(ValueError):await self.transfer()
  self.assertEqual(self.sent,[])
 async def test_unknown_full_snapshot_never_supplies_two85_evidence(self):
  await self.transfer()
  self.b.world['inventory']['pocket']={'1':{**self.item,'count':985},'79':{**self.item,'slot':79,'count':1}}
  self.b.observe_inventory(full=True)
  self.assertEqual(self.operation()['status'],'unconfirmed');self.assertTrue(self.aborted)
  self.b.observe_inventory(slot=1);self.b.observe_inventory(slot=79)
  self.assertEqual(self.operation()['status'],'unconfirmed');self.assertEqual(len(self.sent),1)
 async def test_unchanged_dual_refresh_rejected_and_other_asset_change_conflicts(self):
  await self.transfer();await self.update(1,self.item);await self.update(79)
  self.assertEqual(self.operation()['status'],'rejected');self.assertFalse(self.aborted)
  await self.transfer({**self.obj,'request_id':'second'})
  await self.update(2,{**self.item,'count':1})
  self.assertEqual(self.operation()['status'],'conflict');self.assertTrue(self.aborted)
 async def test_pending_blocks_other_action_families(self):
  await self.transfer()
  calls=[('/api/move',{'targets':[[10,10]]*4}),('/api/attack',{'target':'4:27'}),('/api/stop',{}),('/api/pickup',{'drop_id':0}),('/api/core/pickup',{}),('/api/inventory/move',{}),('/api/inventory/use-hp',{}),('/api/npc/open',{'npc_key':'5:1','expected_resource':66,'request_id':'npc'}),('/api/skill/self-heal',{'request_id':'heal','expected':{'skill':6,'level':5}}),('/api/shop/open',{'request_id':'shop','npc_key':'5:1','expected_resource':66}),('/api/resync',{})]
  for path,obj in calls:
   with self.subTest(path=path),self.assertRaises(ValueError):await self.b.api_post(path,{'epoch':1,**obj})
  self.assertEqual(len(self.sent),1)
 async def test_new_request_rechecks_epoch_after_lock_and_rejects_other_id_family(self):
  await self.b.request_lock.acquire();task=asyncio.create_task(self.transfer());await asyncio.sleep(0)
  self.b.epoch=2;self.b.request_lock.release()
  with self.assertRaises(ValueError):await task
  self.assertEqual(self.sent,[])
  self.b.epoch=1;self.b.inventory_requests['quantity']={'kind':'use_hp','status':'confirmed'}
  with self.assertRaises(ValueError):await self.transfer()
 async def test_nononline_phase_latches_before_buffered_two85(self):
  await self.transfer();self.b.set_phase('reconnecting')
  self.assertEqual(self.operation()['status'],'unconfirmed')
  await self.update(1,{**self.item,'count':985});await self.update(79,{**self.item,'count':1})
  self.assertEqual(self.b.world['inventory']['pocket']['79']['count'],1)
  self.assertEqual(self.operation()['status'],'unconfirmed')
  self.assertEqual(len(self.sent),1)
 async def test_cancel_unknown_is_latched_for_transfer(self):
  entered=asyncio.Event()
  async def send(payload):self.sent.append(payload);entered.set();await asyncio.Future()
  self.b.client.send=send;task=asyncio.create_task(self.transfer());await entered.wait();task.cancel()
  with self.assertRaises(asyncio.CancelledError):await task
  self.assertEqual(self.operation()['status'],'unconfirmed');self.assertTrue(self.aborted)
  self.assertEqual(self.b.inventory_intent.finish('conflict'),'unconfirmed');self.assertEqual(len(self.sent),1)

class SwapSession(unittest.IsolatedAsyncioTestCase):
 asyncSetUp=TransferSession.asyncSetUp
 asyncTearDown=TransferSession.asyncTearDown
 transfer=TransferSession.transfer
 update=TransferSession.update
 operation=TransferSession.operation
 async def swap_setup(self):
  a={**self.item,'item':5904,'slot':3,'count':1};b={**a,'item':5905,'slot':4}
  self.b.world['inventory']['pocket']={'3':copy.deepcopy(a),'4':copy.deepcopy(b)}
  self.obj.update(source_slot=3,target_slot=4,count=1,expected_source=a,expected_target=b)
  return a,b
 async def test_swap_two_deltas_duplicate_and_exact_83(self):
  a,b=await self.swap_setup();before=copy.deepcopy(self.b.world['inventory'])
  result=await self.transfer();self.assertEqual(result['mode'],'swap');self.assertEqual(self.b.world['inventory'],before)
  self.assertEqual(self.sent,[bytes.fromhex('830003040100')]);await self.update(4,{**a,'slot':4})
  self.assertEqual(self.operation()['status'],'pending');await self.update(3,{**b,'slot':3})
  self.assertEqual(self.operation()['status'],'confirmed');await self.transfer();self.assertEqual(len(self.sent),1)
 async def test_swap_revalidates_preimage_at_actual_write(self):
  a,b=await self.swap_setup()
  from client import ProtocolError
  async def delayed_send(payload,guard):
   self.b.world['inventory']['pocket']['4']={**b,'item':5906}
   if not guard():raise ProtocolError('preimage changed')
   self.sent.append(payload)
  self.b.client.send_guarded=delayed_send
  result=await self.transfer();self.assertEqual(result['status'],'unconfirmed');self.assertEqual(self.sent,[]);self.assertTrue(self.aborted)
 async def test_two_matching_85_while_queued_cannot_confirm_unsent_swap(self):
  a,b=await self.swap_setup()
  from client import ProtocolError
  async def queued_send(payload,guard):
   await self.update(3,{**b,'slot':3});await self.update(4,{**a,'slot':4})
   self.assertEqual(self.operation()['status'],'pending')
   if not guard():raise ProtocolError('preimage changed before write')
   self.sent.append(payload)
  self.b.client.send_guarded=queued_send
  result=await self.transfer();self.assertEqual(result['status'],'unconfirmed');self.assertEqual(self.sent,[])
  self.assertEqual(self.b.world['inventory']['pocket']['3']['item'],5905)
 async def test_swap_confirmation_during_drain_remains_valid(self):
  a,b=await self.swap_setup()
  async def drain_send(payload,guard):
   self.assertTrue(guard());self.sent.append(payload)
   await self.update(3,{**b,'slot':3});await self.update(4,{**a,'slot':4})
  self.b.client.send_guarded=drain_send
  result=await self.transfer();self.assertEqual(result['status'],'confirmed');self.assertEqual(len(self.sent),1);self.assertFalse(self.aborted)
 async def test_swap_partial_disconnect_preserves_history_not_confirmation(self):
  a,b=await self.swap_setup();await self.transfer();await self.update(3,{**b,'slot':3})
  self.b.set_phase('reconnecting');self.assertEqual(self.operation()['status'],'unconfirmed')
  await self.update(4,{**a,'slot':4});self.assertEqual(self.operation()['status'],'unconfirmed');self.assertEqual(len(self.sent),1)
 async def test_swap_rejects_same_item_count_and_stale_target_without_send(self):
  a,b=await self.swap_setup()
  for changes in ({'count':2},{'expected_target':{**b,'item':5904}},{'expected_target':{**b,'duration':1}},{'expected_source':{**a,'count':True}}):
   with self.subTest(changes=changes),self.assertRaises(ValueError):await self.transfer({**self.obj,**changes})
  self.b.world['inventory']['pocket']['4']={**b,'item':5906}
  with self.assertRaises(ValueError):await self.transfer()
  self.assertEqual(self.sent,[])

if __name__=='__main__':unittest.main()
