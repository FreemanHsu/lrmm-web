"""T079 scripted complete login/manager/zone handshakes with fabricated data."""
import _paths
import asyncio
import struct
import unittest
from unittest.mock import patch
import client as transport
from test_client_selfheal import ScriptedConnection

class ClientManagerLoginTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.clients=[];self.tasks=[];self.connections=[];self.diagnostics=[]
  self.account=patch.object(transport,'account',return_value=(1.0,b'fake-user',b'fake-password','Synthetic'))
  self.account.start();self.addCleanup(self.account.stop)
 async def asyncTearDown(self):
  for task in self.tasks:task.cancel()
  await asyncio.gather(*self.tasks,return_exceptions=True)
  for c in self.clients:await c.close()
 def scenario(self,result):
  got=asyncio.Event()
  async def packet(body,when):got.set()
  c=transport.GameClient(packet,lambda phase:None,lambda *event:None);c.on_login_status=self.diagnostics.append;self.clients.append(c)
  servers=(b'\x16\x01\x01'+b'Fake'.ljust(17,b'\0')+struct.pack('<HB',0,1)+b'127.0.0.1'.ljust(16,b'\0')+struct.pack('<H',21286))
  chars=b'\x02\x01\x00Synthetic\0'+bytes(15)
  entry=b'\x06\0'+bytes(4)+struct.pack('<HB',20167,29)+b'TEST'
  login=ScriptedConnection('login',[b'\x0b',servers,b'\x1c'+b'FAKEKEY!'],c.trace)
  manager=ScriptedConnection('manager',[result,chars,entry],c.trace)
  zone=ScriptedConnection('zone',[b'\x65',b'\x66'],c.trace)
  sequence=iter([login,manager,zone])
  async def open(port,index,role,trace):
   item=next(sequence);self.assertEqual(item.role,role);self.connections.append(item);return item
  return c,manager,zone,got,open
 async def test_one_and_two_each_continue_once_to_character_list_and_zone(self):
  for code in (1,2):
   with self.subTest(code=code):
    c,m,z,got,open=self.scenario(bytes([0,code]))
    with patch.object(transport.Connection,'open',side_effect=open):
     task=asyncio.create_task(c.connect());self.tasks.append(task)
     await asyncio.wait_for(got.wait(),1)
     self.assertEqual(c.manager_login_result,code)
     self.assertEqual([p for p,w in m.attempts if p[:1]==b'\x02'],[b'\x02'])
     self.assertEqual(len([p for p,w in m.attempts if p[:1]==b'\x06']),1)
     self.assertTrue(z.auth_sent.is_set())
     self.assertEqual(self.diagnostics[-1],{'stage':'manager_auth','shape':'valid','result':code})
     task.cancel();await asyncio.gather(task,return_exceptions=True);await c.close()
 async def test_rejected_known_and_unknown_do_not_request_characters_or_enter_zone(self):
  for code in (0,3,4,*range(101,112),5,100,112,255):
   with self.subTest(code=code):
    c,m,z,got,open=self.scenario(bytes([0,code]))
    with patch.object(transport.Connection,'open',side_effect=open):
     with self.assertRaises(transport.LoginRejected):await c.connect()
    self.assertEqual(len(m.attempts),1,'Only initial manager auth was sent')
    self.assertFalse(z.auth_sent.is_set());self.assertFalse(got.is_set())
    expected=code if code in {0,3,4,*range(101,112)} else 'unknown'
    self.assertEqual(self.diagnostics[-1],{'stage':'manager_auth','shape':'valid','result':expected})
    self.assertIsNone(c._self_heal_identity)
 async def test_malformed_result_never_exposes_second_byte_or_continues(self):
  for body in (b'\0',b'\0\2\xff',b'\0fake-password'):
   c,m,z,got,open=self.scenario(body)
   with patch.object(transport.Connection,'open',side_effect=open):
    with self.assertRaises(transport.LoginRejected):await c.connect()
   self.assertIsNone(c.manager_login_result)
   self.assertEqual(self.diagnostics[-1],{'stage':'manager_auth','shape':'invalid','result':None})
   self.assertEqual(len(m.attempts),1);self.assertFalse(got.is_set())
 async def test_new_connect_clears_prior_public_result_before_version_failure(self):
  c,_,_,_,_=self.scenario(b'\0\2');c.manager_login_result=2
  login=ScriptedConnection('login',[b'\xff'],c.trace)
  with patch.object(transport.Connection,'open',return_value=login):
   with self.assertRaises(transport.LoginRejected):await c.connect()
  self.assertIsNone(c.manager_login_result);self.assertEqual(self.diagnostics,[])

if __name__=='__main__':unittest.main()
