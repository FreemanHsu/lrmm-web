"""Root production warehouse dispatch, shared locks and lifecycle; no network."""
import _paths
import copy, struct, unittest
import test_gameplay

# Empty owned warehouse, both capacities20, stored gold0.
LIST=bytes.fromhex('f809001400140000000000')

class StorageIntegrationTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_gameplay.GameplaySession.asyncSetUp(self)
  self.b.client.characters=[]
  self.b.world['map']='057'
  self.b.world['entities']['5:7']={'key':'5:7','kind':5,'id':7,'resource':84,'cell':[11,11]}
  self.b.reset_storage_entry()
  self.obj={'epoch':1,'request_id':'store-open','npc_key':'5:7','expected_resource':84}
 async def asyncTearDown(self):await test_gameplay.GameplaySession.asyncTearDown(self)
 async def open(self):return await self.b.api_post('/api/storage/open',self.obj)
 async def test_real_dispatch_snapshot_close_and_cached_id(self):
  before=copy.deepcopy(self.b.world['inventory'])
  await self.open();self.assertEqual(self.sent,[bytes.fromhex('f70708')])
  await self.b.on_packet(LIST,100)
  view=self.b.state()['storage_session'];self.assertTrue(view['state']['complete'])
  self.assertEqual(view['state']['catalog']['item_capacity'],20)
  self.assertEqual((await self.open())['status'],'received');self.assertEqual(len(self.sent),1)
  await self.b.api_post('/api/storage/close',{'epoch':1,'session_id':'store-open'})
  self.assertTrue(self.b.storage_closed);self.assertEqual(len(self.sent),1)
  self.assertEqual(self.b.world['inventory'],before)
 async def test_pending_shared_gate_and_local_close_keep_lock(self):
  await self.open()
  for action in (self.b.check_shop_idle,self.b._pet_summon_other_idle,self.b._pet_revive_other_idle):
   with self.assertRaises(ValueError):action()
  await self.b.api_post('/api/storage/close',{'epoch':1,'session_id':'store-open'})
  with self.assertRaises(ValueError):self.b.check_shop_idle()
  await self.b.on_packet(LIST,100)
  self.b.check_shop_idle();self.assertTrue(self.b.storage_closed)
  self.assertFalse(self.b.storage_state.complete)
 async def test_movement_and_unknown_resource_do_not_send(self):
  self.b.pending={'moving':True}
  with self.assertRaises(ValueError):await self.open()
  self.b.pending=None;self.b.world['entities']['5:7']['resource']=90;self.obj['expected_resource']=90
  with self.assertRaises(ValueError):await self.open()
  self.assertEqual(self.sent,[])
 async def test_npc_removal_recovers_owned_pending_and_late_list_ignored(self):
  await self.open()
  await self.b.on_packet(b'\x6d'+struct.pack('<H',(5<<13)|(7<<3)),100)
  self.assertTrue(self.aborted);self.assertFalse(self.b.ready)
  await self.b.on_packet(LIST,101)
  self.assertTrue(self.b.storage_uncertain);self.assertFalse(self.b.storage_state.complete)
 async def test_phase_invalidates_and_no_late_reply_revival(self):
  await self.open();self.b.set_phase('reconnecting')
  await self.b.on_packet(LIST,100)
  self.assertTrue(self.b.storage_closed);self.assertTrue(self.b.storage_uncertain)
  self.assertEqual(self.b.storage_requests['store-open']['result']['status'],'unconfirmed')
 async def test_second_map_policy_keeps_runtime_index(self):
  self.b.world['map']='111';self.b.world['entities']['5:7']['resource']=89;self.obj['expected_resource']=89
  await self.open();self.assertEqual(self.sent,[bytes.fromhex('f70708')])
  await self.b.on_packet(LIST,100);self.assertEqual(self.b.storage_resource,89)

 async def prepare_transfer(self):
  self.b.world['player'].update(name='arlen1707',type=0,gold=9000)
  self.b.world['pets_snapshot_complete']=True;self.b.seen.add(0x68);self.b.reset_owner_pet_entry()
  row=dict(slot=3,item=5904,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
  self.b.world['inventory']['pocket']={'3':row}
  await self.open();await self.b.on_packet(LIST,100)
  f=self.b.storage_session_view()
  return dict(epoch=1,request_id='deposit',session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],direction='deposit',source_slot=3,quantity=1,expected_source=copy.deepcopy(row))
 async def test_060_warehouse(self):
  await self.check_deposit('060',86)
 async def test_067_warehouse(self):
  await self.check_deposit('067',88)
 async def test_actual_pocket_and_store_order_confirms_then_cached_id_never_resends(self):
  await self.check_deposit('057',84)
 async def check_deposit(self,map_id,resource):
  self.b.world['entities']['5:7']['resource']=self.obj['expected_resource']=resource
  if map_id!='057':
   with self.assertRaises(ValueError):await self.open()
   self.assertEqual(self.sent,[])
  self.b.world['map']=map_id
  obj=await self.prepare_transfer();await self.b.api_post('/api/storage/item',obj)
  self.assertEqual(self.sent[-1],bytes.fromhex('f7070401030100'))
  await self.b.on_packet(bytes.fromhex('f8050100')+struct.pack('<HHBBIBB',5904,1,0,0,0,0,0),101)
  self.assertEqual(self.b.storage_operation_view()['status'],'pending')
  await self.b.on_packet(bytes.fromhex('850300'),102)
  self.assertEqual(self.b.storage_operation_view()['status'],'confirmed')
  self.assertEqual(self.b.storage_state.detailed_item(0)['item'],5904)
  self.assertEqual(self.b.world['inventory']['pocket'],{})
  self.assertEqual((await self.b.api_post('/api/storage/item',obj))['status'],'confirmed');self.assertEqual(len(self.sent),2)
 async def test_8115_partial_deposit_and_merge_withdraw_through_production_dispatch(self):
  obj=await self.prepare_transfer()
  row=dict(obj['expected_source'],item=8115,count=10)
  self.b.world['inventory']['pocket']['3']=row
  obj.update(expected_source=copy.deepcopy(row),quantity=2)
  cap=self.b.storage_capabilities_view()['84']
  self.assertEqual(cap['stack_limits'],{'8115':999})
  self.assertEqual(cap['item_ids'],[5904,5917,8115])
  for bad in (dict(row,duration=1),dict(row,count=1000),dict(row,item=8116)):
   self.b.world['inventory']['pocket']['3']=bad
   with self.assertRaises(ValueError):await self.b.api_post('/api/storage/item',dict(obj,expected_source=copy.deepcopy(bad)))
  self.b.world['inventory']['pocket']['3']=row
  await self.b.api_post('/api/storage/item',obj)
  self.assertEqual(self.sent[-1],bytes.fromhex('f7070401030200'))
  def stored(count):return bytes.fromhex('f8050100')+struct.pack('<HHBBIBB',8115,count,0,0,0,0,0)
  def pocket(count):return bytes.fromhex('850301')+struct.pack('<HHBBIBB',8115,count,0,0,0,0,0)
  await self.b.on_packet(stored(2),101)
  self.assertEqual(self.b.storage_operation_view()['status'],'pending')
  await self.b.on_packet(pocket(8),102)
  self.assertEqual(self.b.storage_operation_view()['status'],'confirmed')
  f=self.b.storage_session_view()
  obj.update(request_id='withdraw-stack',direction='withdraw',source_slot=0,quantity=1,
    expected_source=self.b.storage_state.detailed_item(0),revision=f['state']['revision'])
  await self.b.api_post('/api/storage/item',obj)
  await self.b.on_packet(pocket(9),103)
  self.assertEqual(self.b.storage_operation_view()['status'],'pending')
  await self.b.on_packet(stored(1),104)
  op=self.b.storage_operation_view()
  self.assertEqual((op['status'],op['target_slot']),('confirmed',3))
  self.assertEqual(self.b.world['inventory']['pocket']['3']['count'],9)
  self.assertEqual(self.b.storage_state.detailed_item(0)['count'],1)
  sent=len(self.sent)
  self.assertEqual((await self.b.api_post('/api/storage/item',obj))['status'],'confirmed')
  self.assertEqual(len(self.sent),sent)

 async def test_economic_close_retains_private_evidence(self):
  obj=await self.prepare_transfer();await self.b.api_post('/api/storage/item',obj)
  await self.b.api_post('/api/storage/close',{'epoch':1,'session_id':obj['session_id']})
  await self.b.on_packet(bytes.fromhex('f8050100')+struct.pack('<HHBBIBB',5904,1,0,0,0,0,0),101)
  await self.b.on_packet(bytes.fromhex('850300'),102)
  self.assertEqual(self.b.storage_operation_view()['status'],'confirmed');self.assertTrue(self.b.storage_closed)
 async def test_replacement_full_inventory_is_not_a_transfer_ack(self):
  obj=await self.prepare_transfer();await self.b.api_post('/api/storage/item',obj)
  self.b.world['initial_sections']={}
  await self.b.on_packet(bytes.fromhex('680000'),101)
  self.assertEqual(self.b.storage_operation_view()['status'],'unconfirmed');self.assertTrue(self.aborted)
 async def test_unrelated_gold_change_breaks_pending_before_success(self):
  obj=await self.prepare_transfer();await self.b.api_post('/api/storage/item',obj)
  self.b.gold_context=(self.b.epoch,self.b.client,self.b.world)
  await self.b.on_packet(b'\xbe'+struct.pack('<I',8999),101)
  self.assertEqual(self.b.storage_operation_view()['status'],'conflict');self.assertTrue(self.aborted)

 async def test_purchase_uses_old_capacity_plus_gold_and_requires_explicit_catalog_refresh(self):
  self.b.world['player'].update(name='arlen1707',type=0,gold=9000,hp=100,max_hp=100,status=0)
  self.b.world.update(pets_snapshot_complete=True,skills_snapshot_complete=True)
  self.b.seen.add(0x68);self.b.gold_context=(self.b.epoch,self.b.client,self.b.world)
  await self.open();await self.b.on_packet(bytes.fromhex('f809010000000000000000'),100)
  await self.b.api_post('/api/storage/quote',{**self.obj,'request_id':'quote'})
  await self.b.on_packet(bytes.fromhex('f80200e8030000'),101)
  f=self.b.storage_session_view();body=dict(epoch=1,request_id='purchase',session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],expected_quote=f['quote'],expected_gold=9000)
  await self.b.api_post('/api/storage/purchase',body)
  self.assertEqual(self.sent[-1],bytes.fromhex('f7070101'))
  operation=self.b.storage_purchase_pending
  self.assertFalse(self.b._recover_storage(self.b._storage_context,{'request_id':'old-read'}));self.assertIs(self.b.storage_purchase_pending,operation)
  with self.assertRaises(ValueError):self.b.check_storage_idle()
  await self.b.on_packet(bytes.fromhex('f803010000'),102)
  self.assertEqual(self.b.storage_purchase_operation_view()['status'],'pending')
  await self.b.on_packet(b'\xbe'+struct.pack('<I',8000),103)
  receipt=self.b.storage_purchase_operation_view()
  self.assertEqual(receipt['status'],'confirmed');self.assertTrue(receipt['capacity_refresh_required'])
  self.assertFalse(self.b.storage_state.complete);self.assertEqual(self.b.storage_state.catalog['item_capacity'],0)
  self.assertEqual(len(self.sent),3,'no automatic refresh or repeat purchase')
  await self.b.api_post('/api/storage/open',{**self.obj,'request_id':'after-purchase'})
  await self.b.on_packet(LIST,104)
  self.assertTrue(self.b.storage_state.complete);self.assertEqual(self.b.storage_state.catalog['item_capacity'],20)

if __name__=='__main__':unittest.main()
