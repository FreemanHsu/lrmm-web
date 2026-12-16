"""Offline NPC transport integration; no server-side branch success is simulated."""
import _paths
import asyncio,copy,struct,unittest
import test_gameplay
from bridge import now
from dialogs import DialogSession

class NpcSessionTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_gameplay.GameplaySession.asyncSetUp(self)
  self.b.world['clock']={'server_tick':1000,'received_ms':now()}
  self.b.world['entities']['5:3']={'key':'5:3','kind':5,'id':3,'resource':281,'cell':[11,11]}
  self.b.world['map']='111'
  self.obj=dict(epoch=1,request_id='dialog-one',npc_key='5:3',expected_resource=281)
 async def asyncTearDown(self):await test_gameplay.GameplaySession.asyncTearDown(self)
 def packet(self,npc=3):return bytes([0xa7,npc,0,2,0,0])+b'hello\0'+struct.pack('<H',256)+b'next\0'
 async def open(self,obj=None):return await self.b.api_post('/api/npc/open',obj or self.obj)
 async def test_arena_returns_have_no_generic_open_or_select(self):
  for rid,zone,cell in [(274,'070',[136,88]),(275,'071',[110,88]),(276,'071',[161,153])]:
   self.b.world['map']=zone
   self.b.world['entities']['5:3'].update(resource=rid,cell=cell,entry_generation=8)
   obj=dict(self.obj,expected_resource=rid,npc_generation=8)
   with self.assertRaisesRegex(ValueError,'尚未完成行为核验'):
    await self.open(obj)
   for choice in (2,3,4):
    with self.assertRaisesRegex(ValueError,'尚未完成行为核验'):
     await self.b.api_post('/api/npc/select',dict(obj,choice=choice,revision=1))
   self.assertFalse(self.sent or self.b.dialog_session.pending or self.b.dialog_session.requests)
 async def test_actual_option_ids_preserved_but_unreviewed_action_cannot_send(self):
  await self.open();self.assertEqual(self.sent,[bytes.fromhex('a603000100')])
  await self.b.on_packet(self.packet(),1)
  self.assertEqual(self.b.dialog['options'],[dict(id=256,text='next',text_encoding_valid=True)])
  self.assertEqual((await self.open())['status'],'received')
  with self.assertRaises(ValueError):await self.b.api_post('/api/npc/select',dict(self.obj,request_id='select',choice=256,revision=self.b.dialog['revision']))
  self.assertEqual(len(self.sent),1)
 async def test_close_during_pending_does_not_send_or_reopen_on_late_reply(self):
  await self.open();await self.b.api_post('/api/npc/close',{'epoch':1,'request_id':'dialog-one'})
  self.assertIsNotNone(self.b.dialog_session.pending)
  await self.b.on_packet(self.packet(),1)
  self.assertIsNone(self.b.dialog)
  self.assertEqual(self.b.dialog_session.requests['dialog-one']['status'],'closed')
  self.assertEqual(len(self.sent),1)
 async def test_wrong_npc_resource_and_unsolicited_packets_do_not_activate(self):
  await self.b.on_packet(self.packet(),1);self.assertIsNone(self.b.dialog)
  await self.open();await self.b.on_packet(self.packet(4),2);self.assertIsNone(self.b.dialog)
  self.b.world['entities']['5:3']['resource']=295
  await self.b.on_packet(self.packet(),3);self.assertIsNone(self.b.dialog)
 async def test_stale_close_cannot_hide_new_dialog(self):
  await self.open();await self.b.on_packet(self.packet(),1)
  await self.open(dict(self.obj,request_id='new-dialog'));await self.b.on_packet(self.packet(),2)
  with self.assertRaises(ValueError):await self.b.api_post('/api/npc/close',{'epoch':1,'request_id':'dialog-one'})
  self.assertEqual(self.b.dialog['request_id'],'new-dialog')
 async def test_local_visibility_distance_types_movement_and_economic_guards(self):
  for changes in ({'epoch':0},{'npc_key':[]},{'expected_resource':281.0},{'expected_resource':295},{'npc_key':'5:99'}):
   with self.assertRaises(ValueError):await self.open(dict(self.obj,**changes))
  npc=self.b.world['entities']['5:3'];npc['cell']=[99,99]
  with self.assertRaises(ValueError):await self.open()
  npc['cell']=[11,11];self.b.world['pickup_pending']['0']=1
  with self.assertRaises(ValueError):await self.open()
  self.b.world['pickup_pending'].clear();self.b.latest[0].update(cell=[30,30],target=[11,11],deadline=0)
  with self.assertRaises(ValueError):await self.open()
  self.assertFalse(self.sent)
 async def test_pending_dialog_blocks_other_intents(self):
  await self.open()
  for path,obj in [('/api/pickup',dict(epoch=1,drop_id=0)),('/api/attack',dict(epoch=1,target='4:27')),('/api/move',dict(epoch=1,targets=[[11,11]]*4))]:
   with self.assertRaises(ValueError):await self.b.api_post(path,obj)
  self.assertEqual(len(self.sent),1)
 async def test_timeout_reconnects_once_without_resending(self):
  await self.open();await asyncio.gather(*list(self.b.tasks))
  self.assertTrue(self.aborted);self.assertFalse(self.b.ready)
  self.assertTrue(self.b.dialog_session.uncertain);self.assertEqual(len(self.sent),1)
 async def test_send_failure_after_epoch_change_never_aborts_new_session(self):
  original=self.b.client
  async def replaced(payload):
   self.sent.append(payload);self.b.epoch=2;self.b.client=copy.copy(original);self.b.dialog_session=DialogSession()
   raise OSError('old transport')
  original.send=replaced
  with self.assertRaises(ValueError):await self.open()
  self.assertFalse(self.aborted);self.assertTrue(self.b.ready)
 async def test_removed_npc_invalidates_menu(self):
  await self.open();await self.b.on_packet(self.packet(),1)
  await self.b.on_packet(b'\x6d'+struct.pack('<H',(5<<13)|(3<<3)),2)
  self.assertIsNone(self.b.dialog)
 async def test_resource_replacement_invalidates_menu_even_if_original_resource_returns(self):
  await self.open();await self.b.on_packet(self.packet(),1)
  revision=self.b.dialog['revision']
  for resource in (295,281):
   body=struct.pack('<BHHB2BH',0x6a,(5<<13)|(3<<3),resource<<5,0,11,11,1)+bytes(6)
   await self.b.on_packet(body,2)
  self.assertIsNone(self.b.dialog)
  with self.assertRaises(ValueError):self.b.dialog_session.request('stale',3,281,256,revision)
  self.assertEqual(len(self.sent),1)
 async def test_resource_replacement_while_pending_quarantines_late_reply(self):
  await self.open()
  for resource in (295,281):
   body=struct.pack('<BHHB2BH',0x6a,(5<<13)|(3<<3),resource<<5,0,11,11,1)+bytes(6)
   await self.b.on_packet(body,2)
  await self.b.on_packet(self.packet(),3)
  self.assertTrue(self.aborted);self.assertTrue(self.b.dialog_session.uncertain)
  self.assertIsNone(self.b.dialog);self.assertEqual(len(self.sent),1)
 async def test_system_message_is_not_npc_ack(self):
  await self.open();await self.b.on_packet(bytes.fromhex('f30900012a00'),1)
  self.assertIsNotNone(self.b.dialog_session.pending);self.assertIsNone(self.b.dialog)
  event=next(e for e in self.b.events if e['type']=='system_message')
  self.assertEqual((event['message_id'],event['args']),(9,[42]))

if __name__=='__main__':unittest.main()
