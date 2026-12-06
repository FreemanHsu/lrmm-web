"""Shared inventory send cancellation and late result ownership; no network."""
import _paths
import asyncio,copy,unittest
from unittest.mock import patch
import test_inventory_session

class EconomicSendOwnership(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_inventory_session.InventorySessionTests.asyncSetUp(self)
  self.timers=[];self.b.task=self.timers.append
 async def asyncTearDown(self):
  for timer in self.timers:timer.close()
  await test_inventory_session.InventorySessionTests.asyncTearDown(self)
 async def move(self):return await self.b.api_post('/api/inventory/move',self.obj)
 def change(self,coordinate):
  if coordinate=='epoch':self.b.epoch+=1
  elif coordinate=='client':self.b.client=copy.copy(self.b.client)
  elif coordinate=='world':self.b.world=copy.deepcopy(self.b.world)
  else:self.b.client.zone=copy.copy(self.b.client.zone)
 async def test_cancel_owned_send_marks_unknown_and_aborts_once_without_timer(self):
  entered=asyncio.Event()
  async def send(body):self.sent.append(body);entered.set();await asyncio.Future()
  self.b.client.send=send;t=asyncio.create_task(self.move());await entered.wait();t.cancel()
  with self.assertRaises(asyncio.CancelledError):await t
  self.assertTrue(self.aborted);self.assertFalse(self.b.ready)
  self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
  self.assertEqual(len(self.sent),1);self.assertEqual(self.timers,[])
 async def test_old_send_completion_and_timer_each_coordinate_are_isolated(self):
  for coordinate in ('epoch','client','world','zone'):
   for completion in ('success','error','cancel','timer'):
    with self.subTest(coordinate=coordinate,completion=completion):
     h=EconomicSendOwnership();await h.asyncSetUp()
     try:
      if completion=='timer':
       await h.move();h.change(coordinate);before=copy.deepcopy(h.b.world)
       async def immediate(_):pass
       with patch('standalone.asyncio.sleep',immediate):await h.timers.pop(0)
      else:
       entered=asyncio.Event();release=asyncio.Event()
       async def send(body):
        h.sent.append(body);entered.set();await release.wait()
        if completion=='error':raise OSError('old send')
       h.b.client.send=send;t=asyncio.create_task(h.move());await entered.wait()
       h.change(coordinate);before=copy.deepcopy(h.b.world)
       if completion=='cancel':t.cancel()
       else:release.set()
       with self.assertRaises(asyncio.CancelledError if completion=='cancel' else ValueError):await t
      self.assertFalse(h.aborted);self.assertTrue(h.b.ready)
      self.assertEqual(h.b.world,before);self.assertEqual(len(h.sent),1)
     finally:await h.asyncTearDown()
 async def test_late_slot_and_hp_observers_do_not_upgrade_terminal_unknown(self):
  await self.move();self.b.finish_inventory('unconfirmed')
  self.b.world['inventory']['pocket']={'79':{**self.item,'slot':79}}
  self.b.observe_inventory(slot=1);self.b.observe_inventory(slot=79)
  self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
  from consumables import HpItemUse
  item={**self.item,'item':3704}
  self.b.inventory_intent=HpItemUse('hp',1,item)
  self.b.inventory_requests['hp']={**self.b.inventory_intent.public(),'status':'unconfirmed'}
  self.b.world['inventory_operation']=copy.deepcopy(self.b.inventory_requests['hp'])
  self.b.world['inventory']['pocket']={'1':{**item,'count':2}}
  self.b.observe_inventory(slot=1);self.b.observe_item_hp(100)
  self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
 async def test_phase_loss_latches_move_and_hp_without_waiting_for_timeout(self):
  await self.move();self.b.set_phase('reconnecting')
  self.b.world['inventory']['pocket']={'79':{**self.item,'slot':79}}
  self.b.observe_inventory(slot=1);self.b.observe_inventory(slot=79)
  self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
  from consumables import HpItemUse
  item={**self.item,'item':3704};self.b.ready=True;self.b.phase='online'
  self.b.inventory_intent=HpItemUse('hp-phase',1,item)
  self.b.inventory_requests['hp-phase']={**self.b.inventory_intent.public(),'status':'pending'}
  self.b.world['inventory_operation']=copy.deepcopy(self.b.inventory_requests['hp-phase'])
  self.b.set_phase('reconnecting');self.b.world['inventory']['pocket']={'1':{**item,'count':2}}
  self.b.observe_inventory(slot=1);self.b.observe_item_hp(100)
  self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
 async def test_confirmed_before_send_cancellation_is_not_downgraded(self):
  async def send(body):
   self.sent.append(body);self.b.finish_inventory('confirmed');raise asyncio.CancelledError()
  self.b.client.send=send
  with self.assertRaises(asyncio.CancelledError):await self.move()
  self.assertFalse(self.aborted);self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')

if __name__=='__main__':unittest.main()
