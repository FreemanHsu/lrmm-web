"""Root full Standalone integration; synthetic entry plus historical deltas."""
import _paths
import copy
import struct
import unittest
from unittest.mock import patch

import test_gameplay


class OrdinaryDispatch(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        for name in ('open_connection', 'start_server'):
            guard = patch('asyncio.' + name, side_effect=AssertionError('offline only'))
            guard.start(); self.addCleanup(guard.stop)
        self.h = test_gameplay.GameplaySession()
        await self.h.asyncSetUp()
        self.b = self.h.b
        self.obj = test_gameplay.prepare_ordinary(self.b)
        self.timers = []
        self.b.task = self.timers.append
        self.ack = b'\x87' + struct.pack('<HH', (3 << 13) | 22, 0)

    async def asyncTearDown(self):
        for timer in self.timers:
            timer.close()
        await self.h.asyncTearDown()

    async def pickup(self):
        return await self.b.api_post('/api/pickup', self.obj)

    async def complete(self):
        await self.pickup()
        await self.b.on_packet(self.ack, 100)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        await self.b.on_packet(test_gameplay.packet(0x85), 101)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'confirmed')

    async def test_broadcast_first_shared_lock_and_cached_receipt(self):
        await self.pickup()
        for path, obj in [('/api/move', {'targets': [[10, 10]] * 4}),
                          ('/api/attack', {'target': '4:27'}), ('/api/stop', {}),
                          ('/api/resync', {})]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                await self.b.api_post(path, dict(obj, epoch=1))
        await self.b.on_packet(self.ack, 100)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        self.assertEqual(self.b.world['inventory']['pocket'], {})
        await self.b.on_packet(test_gameplay.packet(0x85), 101)
        self.assertEqual((await self.pickup())['status'], 'confirmed')
        self.assertEqual(self.h.sent, [b'\x81\0\0'])

    async def test_partial_disconnect_new_snapshot_never_fills_old_ack(self):
        await self.pickup()
        await self.b.on_packet(test_gameplay.packet(0x85), 100)
        self.b.set_phase('reconnecting')
        receipt = copy.deepcopy(self.b.world['inventory_operation'])
        self.assertEqual(receipt['status'], 'unconfirmed')
        self.assertIsNone(self.b._ordinary_pickup_watch)
        # Invoke the same entry history restoration used after a real66;
        # this fixture intentionally does not claim a real server reconnect.
        self.b.epoch += 1
        self.b.world = copy.deepcopy(self.b.world)
        self.b.world['inventory_operation'] = None
        self.b.restore_inventory_history()
        self.assertEqual(self.b.world['inventory_previous'],
                         dict(original_epoch=1, prior_session=True, operation=receipt))
        self.assertEqual(self.b.world['inventory']['pocket']['5']['item'], 6162)
        self.assertIsNone(self.b.world['inventory_operation'])

    async def test_rejected_before_other_hero_wins_then_late_personal_ack(self):
        await self.pickup()
        await self.b.on_packet(b'\x86', 100)
        receipt = copy.deepcopy(self.b.world['inventory_operation'])
        self.assertEqual(receipt['status'], 'rejected')
        other = b'\x87' + struct.pack('<HH', (3 << 13) | 21, 0)
        await self.b.on_packet(other, 101)
        self.assertEqual(self.b.world['inventory_operation'], receipt)
        self.assertFalse(self.h.aborted)
        self.assertNotIn('0', self.b.world['drops'])
        self.assertEqual(self.b.world['inventory']['pocket'], {})
        self.assertEqual((await self.pickup())['status'], 'rejected')
        self.assertEqual(len(self.h.sent), 1)
        await self.b.on_packet(self.ack, 102)
        self.assertTrue(self.h.aborted)
        self.assertTrue(self.b.world['inventory_operation']['recovery_required'])

    async def test_terminal_late_contradiction_preserves_status_and_history(self):
        await self.complete()
        await self.b.on_packet(b'\x86', 102)
        receipt = copy.deepcopy(self.b.world['inventory_operation'])
        self.assertEqual(receipt['status'], 'confirmed')
        self.assertTrue(receipt['recovery_required'])
        self.assertTrue(self.h.aborted)
        self.b.epoch += 1
        self.b.restore_inventory_history()
        self.assertEqual(self.b.world['inventory_previous']['operation'], receipt)

    async def test_target_reuse_conflicts_on_first_new_generation(self):
        await self.pickup()
        await self.b.on_packet(struct.pack('<BHIHBB', 0x70, 0, 6162, 1, 10, 10), 100)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'conflict')
        self.assertTrue(self.h.aborted)

    async def test_other_asset_conflict_keeps_authoritative_gold(self):
        await self.pickup()
        self.b.gold_context = (self.b.epoch, self.b.client, self.b.world)
        await self.b.on_packet(b'\xbe' + (4099).to_bytes(4, 'little'), 100)
        self.assertEqual(self.b.world['player']['gold'], 4099)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'conflict')
        self.assertTrue(self.h.aborted)

    async def test_new_economic_intent_retires_terminal_watch(self):
        await self.complete()
        self.b.shop_purchase_requests['new-purchase'] = {'status': 'confirmed'}
        before = copy.deepcopy(self.b.world['inventory_operation'])
        # A completed newer purchase can legitimately update the same slot.
        wire = bytearray(test_gameplay.packet(0x85))
        wire[5:7] = (2).to_bytes(2, 'little')
        await self.b.on_packet(bytes(wire), 102)
        self.assertEqual(self.b.world['inventory']['pocket']['5']['count'], 2)
        self.assertEqual(self.b.world['inventory_operation'], before)
        self.assertIsNone(self.b._ordinary_pickup_watch)
        self.assertFalse(self.h.aborted)
