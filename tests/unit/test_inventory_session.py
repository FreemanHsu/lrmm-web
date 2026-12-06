"""Economic intent integration; synthetic responses are not live acceptance."""
import _paths
import asyncio
import copy
import struct
import unittest
import test_gameplay


class InventorySessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_gameplay.GameplaySession.asyncSetUp(self)
        self.item = dict(slot=1, item=107, count=3, option=0, option_level=0,
                         duration=0, synergy=0, synergy_level=0)
        self.b.world['inventory']['pocket'] = {'1': copy.deepcopy(self.item)}
        self.obj = dict(epoch=1, source_slot=1, target_slot=79,
                        expected=copy.deepcopy(self.item), request_id='offline-move-1')

    async def asyncTearDown(self):
        await test_gameplay.GameplaySession.asyncTearDown(self)

    def update(self, slot, item=None):
        if item is None:
            return bytes([0x85, slot, 0])
        return bytes([0x85, slot, 1]) + struct.pack('<HHBBIBB', *[
            item[k] for k in ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')])

    async def test_only_authority_changes_slots_and_duplicate_never_resends(self):
        before = copy.deepcopy(self.b.world['inventory'])
        await self.b.api_post('/api/inventory/move', self.obj)
        self.assertEqual(self.b.world['inventory'], before)
        self.assertEqual(self.sent, [bytes.fromhex('8300014f0300')])
        await self.b.api_post('/api/inventory/move', self.obj)
        self.assertEqual(len(self.sent), 1)
        await self.b.on_packet(self.update(1), 100)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        await self.b.on_packet(self.update(79, self.item), 101)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'confirmed')
        replay = await self.b.api_post('/api/inventory/move', self.obj)
        self.assertEqual(replay['status'], 'confirmed')
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.b.world['inventory']['pocket']['79']['count'], 3)

    async def test_reject_stale_selection_occupied_destination_and_parallel_request(self):
        for changes in ({'epoch': 0}, {'expected': {**self.item, 'count': 4}},
                        {'source_slot': True}, {'target_slot': 1}):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/inventory/move', {**self.obj, **changes})
        self.b.world['inventory']['pocket']['79'] = dict(self.item, slot=79)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/inventory/move', self.obj)
        del self.b.world['inventory']['pocket']['79']
        self.assertEqual(self.sent, [])
        await self.b.api_post('/api/inventory/move', self.obj)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/inventory/move', {**self.obj, 'request_id': 'second'})
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/pickup', {'epoch': 1, 'drop_id': 0})
        self.assertEqual(len(self.sent), 1)

    async def test_epoch_is_rechecked_after_waiting_for_request_lock(self):
        operations = [('/api/inventory/move', self.obj), ('/api/move', {'epoch': 1, 'targets': [[11, 11]]*4}),
                      ('/api/pickup', {'epoch': 1, 'drop_id': 0}), ('/api/attack', {'epoch': 1, 'target': '4:27'}),
                      ('/api/stop', {'epoch': 1})]
        for path, obj in operations:
            self.b.epoch = 1
            await self.b.request_lock.acquire()
            task = asyncio.create_task(self.b.api_post(path, obj))
            await asyncio.sleep(0)
            self.b.epoch = 2
            self.b.request_lock.release()
            with self.assertRaises(ValueError):
                await task
        self.assertEqual(self.sent, [])

    async def test_incomplete_confirmation_resyncs_without_retry(self):
        await self.b.api_post('/api/inventory/move', self.obj)
        await self.b.on_packet(self.update(1), 100)
        await asyncio.gather(*list(self.b.tasks))
        self.assertTrue(self.aborted)
        self.assertFalse(self.b.ready)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'unconfirmed')
        self.assertEqual(len(self.sent), 1)

    async def test_disconnect_while_sending_is_uncertain_and_not_retried(self):
        async def broken_send(payload):
            self.sent.append(payload)
            raise OSError('transport closed')
        self.b.client.send = broken_send
        result = await self.b.api_post('/api/inventory/move', self.obj)
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent), 1)


if __name__ == '__main__':
    unittest.main()
