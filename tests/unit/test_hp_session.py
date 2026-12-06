"""Synthetic protocol integration; real potion consumption is a separate opt-in test."""
import _paths
import asyncio
import copy
import struct
import unittest
import test_gameplay
import test_inventory_session

class HpSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_gameplay.GameplaySession.asyncSetUp(self)
        self.item = dict(slot=18, item=3704, count=3, option=0, option_level=0,
                         duration=0, synergy=0, synergy_level=0)
        self.b.world['inventory']['pocket'] = {'18': copy.deepcopy(self.item)}
        self.b.world['player'].update(hp=65535, max_hp=65535)
        self.obj = dict(epoch=1, source_slot=18, expected=copy.deepcopy(self.item), request_id='hp-offline-1')
    async def asyncTearDown(self):
        await test_gameplay.GameplaySession.asyncTearDown(self)
    update = test_inventory_session.InventorySessionTests.update
    async def use(self, obj=None):
        return await self.b.api_post('/api/inventory/use-hp', obj or self.obj)
    async def hp(self, value=65535):
        await self.b.on_packet(b'\xbd\x03\x0a'+struct.pack('<H',value), 100)
    async def reduced(self):
        await self.b.on_packet(self.update(18,dict(self.item,count=2)),101)
    async def test_full_hp_use_requires_both_authoritative_events_and_never_replays(self):
        initial=copy.deepcopy(self.b.world['inventory'])
        await self.use()
        self.assertEqual(self.sent,[b'\x84\x12\x03'])
        self.assertEqual(self.b.world['inventory'],initial)
        await self.hp()
        self.assertEqual(self.b.world['inventory_operation']['status'],'pending')
        await self.reduced()
        result=await self.use()
        self.assertEqual(result['status'],'confirmed')
        self.assertEqual(result['kind'],'use_hp')
        self.assertEqual(len(self.sent),1)
    async def test_reverse_events_and_unrelated_pet_hp(self):
        await self.use();await self.reduced()
        await self.b.on_packet(b'\xbd\x00\x0a\xff\xff',102)
        self.assertEqual(self.b.world['inventory_operation']['status'],'pending')
        await self.hp(50000)
        self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')
    async def test_use_move_pickup_share_mutex_and_ids(self):
        await self.use()
        move=dict(self.obj,target_slot=79)
        for request in (move,dict(move,request_id='another')):
            with self.assertRaises(ValueError):await self.b.api_post('/api/inventory/move',request)
        with self.assertRaises(ValueError):await self.b.api_post('/api/pickup',dict(epoch=1,drop_id=0))
        await self.hp();await self.reduced()
        with self.assertRaises(ValueError):await self.b.api_post('/api/inventory/move',move)
        self.assertEqual(len(self.sent),1)
    async def test_invalid_inputs_and_lock_epoch_do_not_send(self):
        for changes in ({'epoch':0},{'source_slot':True},{'target_slot':79},
                        {'expected':dict(self.item,count=4)}, {'expected':dict(self.item,item=107)}):
            with self.assertRaises(ValueError):await self.use(dict(self.obj,**changes))
        await self.b.request_lock.acquire()
        task=asyncio.create_task(self.use());await asyncio.sleep(0)
        self.b.epoch=2;self.b.request_lock.release()
        with self.assertRaises(ValueError):await task
        self.assertFalse(self.sent)
    async def test_unconfirmed_consumption_reauthenticates_without_retry(self):
        await self.use();await self.reduced()
        await asyncio.gather(*list(self.b.tasks))
        self.assertTrue(self.aborted);self.assertFalse(self.b.ready)
        self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
        self.assertEqual(len(self.sent),1)
    async def test_missing_or_dead_hp_rejects_without_send_but_full_hp_is_valid(self):
        for hp,maximum in ((0,65535),(None,65535),(5,None),(5,0),(11,10),(True,10)):
            self.b.world['player'].update(hp=hp,max_hp=maximum)
            with self.assertRaises(ValueError):await self.use()
        self.assertFalse(self.sent)
    async def test_old_send_failure_cannot_abort_replacement_session(self):
        original=self.b.client
        async def replaced_send(payload):
            self.sent.append(payload)
            self.b.epoch+=1;self.b.inventory_requests={};self.b.inventory_intent=None
            self.b.client=copy.copy(original)
            raise OSError('old transport failure after replacement')
        original.send=replaced_send
        with self.assertRaises(ValueError):await self.use()
        self.assertFalse(self.aborted)
        self.assertTrue(self.b.ready)
        self.assertEqual(self.b.inventory_requests,{})
    async def test_old_successful_send_cannot_schedule_recovery_for_new_epoch(self):
        original=self.b.client
        async def replaced_send(payload):
            self.sent.append(payload)
            self.b.epoch+=1;self.b.inventory_requests={};self.b.inventory_intent=None
            self.b.client=copy.copy(original)
        original.send=replaced_send
        with self.assertRaises(ValueError):await self.use()
        self.assertFalse(self.aborted)
        self.assertFalse(self.b.tasks)
    async def test_blocked_transport_times_out_without_replay(self):
        async def blocked(payload):
            self.sent.append(payload);await asyncio.Event().wait()
        self.b.client.send=blocked
        result=await asyncio.wait_for(self.use(),4)
        self.assertEqual(result['status'],'unconfirmed')
        self.assertTrue(self.aborted);self.assertEqual(len(self.sent),1)
    async def test_move_then_use_with_same_id_is_rejected(self):
        await self.b.api_post('/api/inventory/move',dict(self.obj,target_slot=79))
        with self.assertRaises(ValueError):await self.use()
        self.assertEqual(self.sent,[bytes.fromhex('8300124f0300')])

if __name__=='__main__':unittest.main()
