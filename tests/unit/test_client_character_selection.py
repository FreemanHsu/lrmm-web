"""Scripted player selection on real transport framing, no network/accounts."""
import _paths
import asyncio
import struct
import unittest
from unittest.mock import patch
import client as transport
from test_client_selfheal import ScriptedConnection

class ClientSelectionTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.tasks=[];self.clients=[];self.channels=[]
  self.account=patch.object(transport,'account',return_value=(1.0,b'fake-user',b'fake-password','Default'))
  self.account.start();self.addCleanup(self.account.stop)
 async def asyncTearDown(self):
  for task in self.tasks:task.cancel()
  await asyncio.gather(*self.tasks,return_exceptions=True)
  for client in self.clients:await client.close()
 def scenario(self,selector):
  entered=asyncio.Event()
  async def packet(*args):entered.set()
  c=transport.GameClient(packet,lambda phase:None,lambda *event:None)
  c.character_selector=selector;self.clients.append(c)
  servers=b'\x16\x01\x01'+b'Fake'.ljust(17,b'\0')+struct.pack('<HB',0,1)+b'127.0.0.1'.ljust(16,b'\0')+struct.pack('<H',21286)
  chars=b'\x02\x02'+b'\x00Default\0'+bytes(15)+b'\x02Chosen\0'+bytes(15)
  login=ScriptedConnection('login',[b'\x0b',servers,b'\x1cFAKEKEY!'],c.trace)
  manager=ScriptedConnection('manager',[b'\0\1',chars],c.trace)
  zone=ScriptedConnection('zone',[b'\x65',b'\x66'],c.trace)
  original=manager.send
  async def send(body,*args,**kwargs):
   await original(body,*args,**kwargs)
   if body[:1]==b'\x06':manager.incoming.put_nowait(b'\x06\0'+bytes(4)+struct.pack('<HB',20167,29)+b'TEST')
  manager.send=send
  channels=iter([login,manager,zone])
  async def open(port,index,role,trace):
   channel=next(channels);self.assertEqual(channel.role,role);self.channels.append(channel);return channel
  return c,manager,zone,entered,patch.object(transport.Connection,'open',side_effect=open)
 async def start_waiting(self):
  shown=asyncio.Event();choice=asyncio.Future()
  async def selector(rows):self.rows=rows;shown.set();return await choice
  c,m,z,entered,opening=self.scenario(selector);opening.start();self.addCleanup(opening.stop)
  task=asyncio.create_task(c.connect());self.tasks.append(task)
  await asyncio.wait_for(shown.wait(),1)
  return c,m,z,entered,choice,task
 async def test_waits_without_zone_then_enters_exact_selected_slot(self):
  c,m,z,entered,choice,task=await self.start_waiting()
  self.assertEqual([p[0] for p,_ in m.attempts],[0,2]);self.assertIsNone(c.zone)
  m.incoming.put_nowait(b'\x09\x15\0\0\0')
  self.rows[0]['name']='Modified local copy'
  self.assertEqual(c.characters[0]['name'],'Default')
  choice.set_result({'slot':2,'name':'Chosen'})
  await asyncio.wait_for(entered.wait(),1)
  self.assertEqual([p for p,_ in m.attempts if p[0]==6],[b'\x06\x02'+b'Chosen'.ljust(13,b'\0')])
  self.assertEqual(c.character['slot'],2);self.assertEqual(c.character_name,'Chosen')
  self.assertTrue(z.auth_sent.is_set());self.assertEqual([p[0] for p,_ in m.attempts],[0,2,6])
 async def test_cancel_before_choice_cannot_enter(self):
  c,m,z,entered,choice,task=await self.start_waiting();task.cancel()
  with self.assertRaises(asyncio.CancelledError):await task
  self.assertTrue(choice.cancelled());self.assertIsNone(c.zone)
  self.assertEqual([p[0] for p,_ in m.attempts],[0,2])
 async def test_manager_disconnect_cancels_old_choice(self):
  c,m,z,entered,choice,task=await self.start_waiting()
  m.incoming.put_nowait(EOFError('Synthetic disconnect'))
  with self.assertRaises(EOFError):await asyncio.wait_for(task,1)
  self.assertTrue(choice.cancelled());self.assertIsNone(c.zone)
 async def test_explicit_close_wakes_selection_immediately(self):
  c,m,z,entered,choice,task=await self.start_waiting();await c.close()
  with self.assertRaises(transport.ProtocolError):await asyncio.wait_for(task,1)
  self.assertTrue(choice.cancelled());self.assertEqual([p[0] for p,_ in m.attempts],[0,2])
 async def test_invalid_selection_never_falls_back_to_configured_character(self):
  for selected in ({'slot':0,'name':'Chosen'},{'slot':2,'name':'Default'}, {'slot':True,'name':'Default'}, {'slot':2,'name':'Chosen','extra':1}):
   async def selector(rows):return selected
   c,m,z,entered,opening=self.scenario(selector)
   with opening,self.assertRaises(transport.ProtocolError):await c.connect()
   self.assertIsNone(c.zone);self.assertEqual([p[0] for p,_ in m.attempts],[0,2])
 async def test_unknown_or_malformed_notice_fails_closed(self):
  for body in (b'\x05\0',b'\x09\0\0\x01\0'):
   c,m,z,entered,choice,task=await self.start_waiting();m.incoming.put_nowait(body)
   with self.assertRaises((ValueError,transport.ProtocolError)):await asyncio.wait_for(task,1)
   self.assertTrue(choice.cancelled());self.assertIsNone(c.zone)

if __name__=='__main__':unittest.main()
