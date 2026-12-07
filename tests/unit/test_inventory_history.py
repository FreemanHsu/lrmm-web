"""Offline gateway integration of read-only recovery history; no server claims."""
import _paths
import copy,json,unittest
from unittest.mock import AsyncMock
import test_inventory_transfer_session as transfer_tests

class HistoryTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await transfer_tests.TransferSession.asyncSetUp(self)
  self.b.world['player']['name']='arlen1707'
  self.b.world['map']='111'
  self.b.client.character={'name':'arlen1707','slot':0,'type':0,'pets':[]}
  self.b.client.characters=[]
  self.entry=next(bytes.fromhex(p['data']) for p in json.loads((_paths.ROOT/'tests/fixtures/entry-packets.json').read_text()) if p['data'].startswith('66'))
 async def asyncTearDown(self):await transfer_tests.TransferSession.asyncTearDown(self)
 transfer=transfer_tests.TransferSession.transfer
 update=transfer_tests.TransferSession.update
 async def reenter(self):
  self.b.epoch+=1;self.b.world=None;self.b.inventory_intent=None;self.b.inventory_requests={}
  await self.b.on_packet(self.entry,200)
 def previous(self):return self.b.world.get('inventory_previous')
 async def test_source_only_recovery_history_never_ack_or_request_cache(self):
  await self.transfer();await self.update(1,{**self.item,'count':985})
  operation=self.b.inventory_intent
  self.b.set_phase('reconnecting')
  await self.reenter()
  prev=self.previous()
  self.assertEqual((prev['original_epoch'],prev['prior_session'],prev['operation']['status']),(1,True,'unconfirmed'))
  self.assertEqual(operation._observed,{1})
  self.assertEqual(self.b.inventory_requests,{})
  self.assertIsNone(self.b.world['inventory_operation'])
  await self.update(79,{**self.item,'slot':79,'count':1})
  self.assertEqual(self.previous(),prev)
  self.assertEqual(operation._state,'unconfirmed')
  self.assertEqual(len(self.sent),1)
 async def test_conflict_remains_conflict_and_snapshot_copy_cannot_mutate_archive(self):
  await self.transfer();await self.update(2,{**self.item,'slot':2,'count':1})
  await self.reenter();self.assertEqual(self.previous()['operation']['status'],'conflict')
  self.previous()['operation']['status']='confirmed'
  self.b.restore_inventory_history()
  self.assertEqual(self.previous()['operation']['status'],'conflict')
 async def test_confirmed_or_rejected_does_not_create_unresolved_history(self):
  await self.transfer();await self.update(1,{**self.item,'count':985});await self.update(79,{**self.item,'slot':79,'count':1})
  self.b.set_phase('reconnecting');await self.reenter()
  self.assertIsNone(self.previous())
 async def test_transition_archives_before_epoch_changes_and_state_reset(self):
  await self.transfer();self.b.begin_transition(150)
  self.assertIsNone(self.b.world);self.assertEqual(self.b.epoch,2)
  await self.b.on_packet(self.entry,200)
  self.assertEqual(self.previous()['original_epoch'],1)
  self.assertEqual(self.previous()['operation']['status'],'unconfirmed')
 async def test_wrong_or_unknown_character_never_displays_receipt(self):
  await self.transfer();self.b.set_phase('reconnecting')
  self.b.client.character['slot']=1
  await self.reenter();self.assertIsNone(self.previous())
  self.b.client.character['slot']=0;self.b.restore_inventory_history()
  self.assertIsNone(self.previous())
 async def test_explicit_logout_and_new_login_clear_in_memory_history(self):
  await self.transfer();self.b.set_phase('reconnecting');await self.reenter()
  self.assertIsNotNone(self.previous())
  await self.b.logout();self.assertIsNone(self.b._inventory_previous)
  self.b._inventory_previous=('sentinel',{})
  self.b.run_session=AsyncMock()
  await self.b.login();await self.b.runner
  self.assertIsNone(self.b._inventory_previous)
 async def test_history_does_not_block_new_explicit_transfer(self):
  await self.transfer();self.b.set_phase('reconnecting');await self.reenter()
  previous=copy.deepcopy(self.previous())
  self.b.world['inventory']['pocket']={'1':copy.deepcopy(self.item)}
  self.b.world.update(pets_snapshot_complete=True,skills_snapshot_complete=True)
  self.b.seen.add(0x68);self.b.phase='online';self.b.ready=True
  result=await self.transfer({**self.obj,'epoch':self.b.epoch,'request_id':'new-intent'})
  self.assertEqual(result['status'],'pending');self.assertEqual(len(self.sent),2)
  self.assertEqual(self.previous(),previous)

if __name__=='__main__':unittest.main()
