"""Root selection wiring through the real bridge API; synthetic clients only."""
import _paths
import asyncio
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import standalone,bridge

ROWS=[dict(slot=i,name=name,type=0,level=1,stats=[1,2,3],status=0,status_time=0,pets=[]) for i,name in ((0,'Default'),(2,'Chosen'))]

class CharacterSelectionIntegrationTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  for module in (standalone,bridge):
   isolated=patch.object(module,'RUNTIME',Path(self.tmp.name).resolve());isolated.start();self.addCleanup(isolated.stop)
  self.bridge=standalone.StandaloneBridge();self.bridge.log=Path(self.tmp.name)/'events'
  self.instances=[];self.rows=deepcopy(ROWS)
  outer=self
  class FakeClient:
   def __init__(self,packet,phase,trace):
    self.phase=phase;self.trace=trace;self.zone=None;self.character_selector=None
    self.character=None;self.characters=deepcopy(outer.rows);self.entered=asyncio.Event()
    self.connections=[SimpleNamespace(role='login'),SimpleNamespace(role='manager')]
    self._close_wait_incomplete=False;self.manager_login_result=1
    self.stall=asyncio.get_running_loop().create_future();self.closed=False
    outer.instances.append(self)
   async def connect(self):
    self.phase('characters')
    choice=await self.character_selector(self.characters) if self.character_selector else dict(slot=0,name='Default')
    self.character=choice;self.phase('entering');self.entered.set()
    await self.stall
   async def close(self):self.closed=True
  self.patch=patch.object(standalone,'GameClient',FakeClient);self.patch.start();self.addCleanup(self.patch.stop)
 async def asyncTearDown(self):
  await self.bridge.logout()
  for task in self.bridge.tasks:task.cancel()
  await asyncio.gather(*self.bridge.tasks,return_exceptions=True)
 async def wait_for(self,predicate):
  async def wait():
   while not predicate():await asyncio.sleep(.001)
  await asyncio.wait_for(wait(),2)
 async def lobby(self):
  await self.bridge.api_post('/api/login',{'select_character':True})
  await self.wait_for(lambda:self.bridge.character_selection is not None)
  return deepcopy(self.bridge.character_selection)
 def body(self,lobby,slot=2,name='Chosen'):
  return dict(epoch=lobby['epoch'],selection_id=lobby['selection_id'],slot=slot,name=name)
 async def test_manual_submit_current_identity_then_logout_cleanup(self):
  lobby=await self.lobby();c=self.instances[-1]
  self.assertIsNone(c.character);self.assertEqual(self.bridge.phase,'selecting')
  state=self.bridge.state();state['character_selection']['characters'][0]['name']='mutated'
  self.assertEqual(self.bridge.character_selection['characters'][0]['name'],'Default')
  result=await self.bridge.api_post('/api/characters/select',self.body(lobby))
  self.assertTrue(result['selected'])
  with self.assertRaises(ValueError):await self.bridge.api_post('/api/characters/select',self.body(lobby))
  await asyncio.wait_for(c.entered.wait(),1)
  self.assertEqual(c.character,dict(slot=2,name='Chosen'));self.assertIsNone(self.bridge.character_selection)
  await self.bridge.api_post('/api/logout',{})
  self.assertTrue(c.closed);self.assertIsNone(self.bridge._selected_character)
  self.assertEqual(self.bridge.phase,'offline');self.assertIsNone(self.bridge.client)
  self.assertEqual(self.bridge.state()['transport']['last_close'],dict(epoch=lobby['epoch'],complete=True,roles=['login','manager']))
 async def test_cancel_uses_current_lobby_and_stale_cancel_cannot_close_next(self):
  first=await self.lobby();old=self.instances[-1]
  guard={k:first[k] for k in ('epoch','selection_id')}
  await self.bridge.api_post('/api/characters/cancel',guard)
  self.assertTrue(old.closed);self.assertIsNone(old.character)
  second=await self.lobby();current=self.instances[-1]
  for stale in (guard,dict(epoch=second['epoch'],selection_id=first['selection_id'])):
   with self.assertRaises(ValueError):await self.bridge.api_post('/api/characters/cancel',stale)
  self.assertFalse(current.closed);self.assertEqual(self.bridge.phase,'selecting')
  self.assertEqual(self.bridge.character_selection,second)
 async def test_cancel_bad_shape_bool_and_unknown_slot_do_not_affect_lobby(self):
  lobby=await self.lobby()
  for bad in (None,[],{},dict(epoch=True,selection_id=lobby['selection_id']),dict(epoch=lobby['epoch'],selection_id=True),dict(epoch=lobby['epoch'],selection_id=lobby['selection_id'],extra=1)):
   with self.assertRaises(ValueError):await self.bridge.api_post('/api/characters/cancel',bad)
  for bad in (self.body(lobby,0,'Chosen'),self.body(lobby,1,'Absent'),dict(self.body(lobby),epoch=lobby['epoch']-1)):
   with self.assertRaises(ValueError):await self.bridge.api_post('/api/characters/select',bad)
  self.assertEqual(self.bridge.character_selection,lobby)
 async def test_auto_recovery_keeps_selected_slot_and_name(self):
  lobby=await self.lobby();first=self.instances[-1]
  await self.bridge.api_post('/api/characters/select',self.body(lobby))
  await first.entered.wait();first.stall.set_exception(EOFError('Synthetic loss'))
  await self.wait_for(lambda:len(self.instances)==2 and self.instances[-1].entered.is_set())
  self.assertEqual(self.instances[-1].character,dict(slot=2,name='Chosen'))
  self.assertTrue(first.closed);self.assertEqual(self.bridge.retry,1)
  self.assertIsNone(self.bridge.character_selection)
 async def test_previous_attempt_selector_cannot_publish_new_lobby(self):
  await self.lobby();old=self.instances[-1];callback=old.character_selector
  await self.bridge.logout();new=await self.lobby()
  with self.assertRaises(standalone.ProtocolError):await callback(deepcopy(ROWS))
  self.assertEqual(self.bridge.character_selection,new)
 async def test_legacy_login_and_strict_new_login_body(self):
  for body in ([],None,{'select_character':False},{'select_character':1},{'name':'Chosen'},{'select_character':True,'extra':1}):
   with self.assertRaises(ValueError):await self.bridge.api_post('/api/login',body)
  self.assertEqual(self.instances,[])
  await self.bridge.api_post('/api/login',{})
  await self.wait_for(lambda:self.instances and self.instances[-1].entered.is_set())
  self.assertIsNone(self.instances[-1].character_selector)
  self.assertEqual(self.instances[-1].character,dict(slot=0,name='Default'))
  with self.assertRaises(ValueError):await self.bridge.api_post('/api/login',{'select_character':True})

if __name__=='__main__':unittest.main()
