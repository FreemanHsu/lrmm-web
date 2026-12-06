"""T148 scripted login/Manager only; fabricated identity and no real sockets."""
import _paths
import asyncio,struct,unittest
from unittest.mock import patch
import client as transport
from test_client_selfheal import ScriptedConnection

class ClientCreationTemplatesTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.c=transport.GameClient(lambda *args:None,lambda phase:None,lambda *args:None)
  self.connections=[]
  self.account=patch.object(transport,'account',return_value=(1.0,b'fake-user',b'fake-password','Synthetic'))
  self.account.start();self.addCleanup(self.account.stop)
  self.template=b'\x03\x01'+struct.pack('<B5H',0,5,6,7,8,9)+b'??'
 async def asyncTearDown(self):await self.c.close()
 def scenario(self,response=None,result=b'\0\1'):
  servers=b'\x16\x01\x01'+b'Fake'.ljust(17,b'\0')+struct.pack('<HB',0,1)+b'127.0.0.1'.ljust(16,b'\0')+struct.pack('<H',21286)
  self.login=ScriptedConnection('login',[b'\x0b',servers,b'\x1cFAKEKEY!'],self.c.trace)
  self.manager=ScriptedConnection('manager',[result,b'\x02\x01\x00Synthetic\0'+bytes(15)],self.c.trace)
  if response is not False:self.manager.incoming.put_nowait(self.template if response is None else response)
  async def open(port,index,role,trace):
   self.assertNotEqual(role,'zone','Readonly discovery must never enter the Zone')
   connection=self.login if role=='login' else self.manager
   self.connections.append(connection);return connection
  return patch.object(transport.Connection,'open',side_effect=open)
 def assert_closed(self):
  self.assertFalse(self.c._connecting);self.assertTrue(self.c._closed)
  self.assertTrue(all(c.writer.closed for c in self.connections))
  self.assertIsNone(self.c.zone);self.assertIsNone(self.c._self_heal_identity)
 def assert_readonly(self):
  self.assertEqual([p[0] for p,_ in self.manager.attempts],[0,2,3])
 async def test_success_current_templates_only_without_selection_or_zone(self):
  for result in (b'\0\1',b'\0\2'):
   with self.scenario(result=result):value=await self.c.creation_templates()
   self.assertEqual(value['templates'],[dict(type=0,str=5,dex=6,aim=7,luck=8,points=9)])
   self.assertEqual(value['characters'][0]['name'],'Synthetic')
   self.assertEqual(value['manager_login_result'],result[1]);self.assert_closed();self.assert_readonly()
   value['characters'].clear();self.assertEqual(len(self.c.characters),1)
   self.assertNotIn('??',repr(value));self.assertNotIn('FAKEKEY',repr(value));self.assertNotIn('fake-password',repr(value))
 async def test_malformed_or_unexpected_template_closes_without_retry(self):
  for body in (b'\x03\x01',b'\x03\x00x',b'\x05\0'):
   with self.scenario(body),self.assertRaises((ValueError,transport.ProtocolError)):
    await self.c.creation_templates()
   self.assert_readonly();self.assert_closed()
 async def test_authentication_rejection_never_sends_template_query(self):
  with self.scenario(result=b'\0\3'),self.assertRaises(transport.LoginRejected):await self.c.creation_templates()
  self.assertEqual([p[0] for p,_ in self.manager.attempts],[0]);self.assert_closed()
 async def test_queued_guild_mark_notification_is_not_the_template_response(self):
  with self.scenario(b'\x09\x03\0\0\0'):
   self.manager.incoming.put_nowait(b'\x09\x03\0\x01\0\x34\x12\x05')
   self.manager.incoming.put_nowait(self.template)
   value=await self.c.creation_templates()
  self.assertEqual(value['manager_notices'],[
   dict(kind='guild_mark_list',gms_num=3,more=False,entry_count=0),
   dict(kind='guild_mark_list',gms_num=3,more=False,entry_count=1)])
  self.assertEqual(value['templates'][0]['type'],0);self.assert_closed();self.assert_readonly()
 async def test_bad_or_excessive_notifications_fail_without_resending(self):
  for body in (b'\x09',b'\x09\0\x02\0\0',b'\x09\0\0\x01\0',b'\x09\0\0\0\0extra'):
   with self.scenario(body),self.assertRaises(ValueError):await self.c.creation_templates()
   self.assert_closed();self.assert_readonly()
  with self.scenario(b'\x09\0\0\0\0'):
   for _ in range(64):self.manager.incoming.put_nowait(b'\x09\0\0\0\0')
   with self.assertRaises(transport.ProtocolError):await self.c.creation_templates()
  self.assert_closed();self.assert_readonly()
 async def test_character_list_without_explicit_authentication_is_rejected(self):
  with self.scenario(result=b'\x02\x00'),self.assertRaises(transport.LoginRejected):
   await self.c.creation_templates()
  self.assertEqual([p[0] for p,_ in self.manager.attempts],[0]);self.assert_closed()
 async def test_success_with_stalled_cleanup_is_not_reported_as_complete(self):
  with self.scenario():
   recv=self.manager.recv
   async def recv_and_stall(timeout=15):
    result=await recv(timeout)
    if result[0][:1]==b'\x03':self.login.writer.close_gate=asyncio.Event()
    return result
   self.manager.recv=recv_and_stall
   with patch.object(transport,'CLOSE_TIMEOUT_SECONDS',0.01),self.assertRaisesRegex(transport.ProtocolError,'cleanup incomplete'):
    await self.c.creation_templates()
  self.assertTrue(self.c._close_wait_incomplete);self.assert_closed()
  self.login.writer.close_gate=None
 async def test_cancellation_waiting_for_templates_closes_every_owned_channel(self):
  with self.scenario(False):
   task=asyncio.create_task(self.c.creation_templates())
   for _ in range(100):
    if any(p==b'\x03' for p,_ in self.manager.attempts):break
    await asyncio.sleep(0)
   self.assertTrue(any(p==b'\x03' for p,_ in self.manager.attempts))
   task.cancel()
   with self.assertRaises(asyncio.CancelledError):await task
  self.assert_readonly();self.assert_closed()
 async def test_active_client_cannot_be_reused_or_closed_by_discovery(self):
  for field,value in (('_connecting',True),('zone',object())):
   setattr(self.c,field,value)
   with patch.object(transport,'account',side_effect=AssertionError('Must not authenticate')),self.assertRaises(transport.ProtocolError):
    await self.c.creation_templates()
   self.assertIs(getattr(self.c,field),value);self.assertFalse(self.c._closed)
   setattr(self.c,field,False if field=='_connecting' else None)
 async def test_close_while_opening_does_not_register_or_authenticate_new_channel(self):
  connection=ScriptedConnection('login',[],self.c.trace)
  async def open(*args):
   self.c._closed=True
   return connection
  with patch.object(transport.Connection,'open',side_effect=open),self.assertRaises(transport.ProtocolError):
   await self.c.creation_templates()
  self.assertTrue(connection.writer.closed);self.assertEqual(connection.attempts,[])
  self.assertEqual(self.c.connections,[]);self.assertFalse(self.c._connecting)
 async def test_closed_after_authentication_cannot_dispatch03(self):
  with self.scenario():
   original=self.manager.recv
   async def recv(timeout=15):
    result=await original(timeout)
    if result[0][:1]==b'\x02':self.c._closed=True
    return result
   self.manager.recv=recv
   with self.assertRaises(transport.ProtocolError):await self.c.creation_templates()
  self.assertEqual([p[0] for p,_ in self.manager.attempts],[0,2]);self.assert_closed()

if __name__=='__main__':unittest.main()
