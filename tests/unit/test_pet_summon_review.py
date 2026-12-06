"""T209 independent boundary review: real bridge/lifecycle/Connection, offline.

Reuse only T205 entry/transport fixture, not its assertions or production logic.
Synthetic control packets are not evidence of a real server summon.
"""
import _paths
import asyncio
import copy
import json
import struct
import unittest
from unittest.mock import patch

import test_pet_summon_session as fixture
from test_owner_pet_session import packet, conversion, stats


class PetSummonReviewTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.h = fixture.PetSummonSessionTests()
        await self.h.asyncSetUp()
        self.b = self.h.b

    async def asyncTearDown(self):
        await self.h.asyncTearDown()

    async def test_nested_origin_and_boolean_array_elements_reject_no_receipt(self):
        original = self.h.obj
        for path, value in [(('origin', 'storage'), True),
                            (('origin', 'slot'), 19.0),
                            (('origin', 'raw_hash'), '0' * 64),
                            (('stats', 0), True),
                            (('stats_current',), 1)]:
            obj = copy.deepcopy(original)
            parent = obj['expected_source']
            for key in path[:-1]:
                parent = parent[key]
            parent[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                await self.h.summon(obj)
        self.assertEqual(self.h.frames, [])
        self.assertEqual(self.b.pet_summon_requests, {})
        self.assertIsNone(self.b.world['pet_operation'])

    async def test_direct_method_gates_and_local_closes_preserve_reservation(self):
        await self.h.summon()
        obj = {'epoch': self.b.epoch}
        calls = [lambda: self.b.send_move([[10, 10]], epoch=self.b.epoch),
                 lambda: self.b.move_inventory(obj),
                 lambda: self.b.move_inventory(obj, 'use_hp'),
                 lambda: self.b.pickup_core(obj),
                 lambda: self.b.npc_action('/api/npc/open', obj),
                 lambda: self.b.npc_action('/api/npc/select', obj)]
        for call in calls:
            with self.assertRaisesRegex(ValueError, '召唤'):
                await call()
        operation = self.b.pet_summon_pending
        await self.b.npc_action('/api/npc/close', obj)
        await self.b.shop_action('/api/shop/close', {**obj, 'request_id': 'close'})
        self.assertIs(self.b.pet_summon_pending, operation)
        self.assertEqual(len(self.h.frames), 1)
        await self.h.confirmed()
        self.assertEqual(self.h.status(), 'confirmed')

    async def test_commit_flag_is_false_queued_true_at_actual_write(self):
        zone = self.b.client.zone
        original_write = zone.writer.write
        observed = []

        def write(frame):
            observed.append(self.b.pet_summon_pending['write_started'])
            original_write(frame)

        zone.writer.write = write
        await zone.lock.acquire()
        request = asyncio.create_task(self.h.summon())
        try:
            while self.b.pet_summon_pending is None:
                await asyncio.sleep(0)
            self.assertFalse(self.b.pet_summon_pending['write_started'])
            self.assertEqual(self.h.frames, [])
            zone.lock.release()
            self.assertEqual((await request)['status'], 'pending')
            self.assertEqual(observed, [True])
            self.assertEqual(len(self.h.frames), 1)
        finally:
            if zone.lock.locked():
                zone.lock.release()
            if not request.done():
                request.cancel()
                await asyncio.gather(request, return_exceptions=True)

    async def test_writer_oserror_seals_private_receipt_no_second_attempt(self):
        attempts = []

        def write(frame):
            attempts.append(frame)
            self.assertTrue(self.b.pet_summon_pending['write_started'])
            raise OSError('synthetic synchronous write failure')

        self.b.client.zone.writer.write = write
        result = await self.h.summon()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertIsNone(self.b.pet_summon_pending)
        self.assertTrue(self.h.aborted)
        with self.assertRaises(ValueError):
            await self.h.summon()
        self.assertEqual(len(attempts), 1)

    async def test_two_concurrent_same_id_return_terminal_only_one_write(self):
        entered, release = asyncio.Event(), asyncio.Event()

        async def drain():
            entered.set()
            await release.wait()
            await self.h.confirmed()

        self.h.drain_hook = drain
        first = asyncio.create_task(self.h.summon())
        await entered.wait()
        second = asyncio.create_task(self.h.summon(copy.deepcopy(self.h.obj)))
        release.set()
        results = await asyncio.gather(first, second)
        self.assertEqual([r['status'] for r in results], ['confirmed', 'confirmed'])
        self.assertEqual(len(self.h.frames), 1)
        results[0]['status'] = 'tampered'
        self.assertEqual((await self.h.summon())['status'], 'confirmed')

    async def test_old_terminal_timer_cannot_finish_next_operation_same_entry(self):
        await self.h.summon()
        first_timer = self.h.timers.pop(0)
        await self.h.confirmed()
        await self.b.on_packet(packet(slot=18), 104)
        obj = {**self.h.obj, 'request_id': 'second', 'pocket_slot': 18, 'active_slot': 0,
               'expected_source': copy.deepcopy(self.b.world['pets']['1:18'])}
        await self.h.summon(obj)
        second = self.b.pet_summon_pending
        before_events = len(self.b.events)
        with patch('pet_summon_session.REPLY_TIMEOUT', 0):
            await first_timer
        self.assertIs(self.b.pet_summon_pending, second)
        self.assertEqual(self.h.status(), 'pending')
        self.assertEqual(len(self.b.events), before_events)
        self.assertFalse(self.h.aborted)
        await self.b.on_packet(conversion(0x8f, active=0, pocket=18), 105)
        await self.b.on_packet(stats(active=0), 106)
        self.assertEqual(self.h.status(), 'confirmed')
        self.assertEqual(len(self.h.frames), 2)

    async def test_nononline_phase_seals_before_owner_invalidation_and_blocks_buffer(self):
        await self.h.summon()
        before = copy.deepcopy(self.b.world['pets'])
        start = len(self.b.events)
        self.b.set_phase('reconnecting')
        events = list(self.b.events)[start:]
        self.assertEqual(events[0]['type'], 'pet_operation')
        self.assertEqual(events[0]['operation']['status'], 'unconfirmed')
        self.assertEqual(events[0]['epoch'], events[0]['operation']['epoch'])
        self.assertIsNone(self.b.owner_pet_context)
        await self.h.converted()
        await self.b.on_packet(stats(), 102)
        self.assertEqual(self.b.world['pets'], before)
        self.assertEqual(self.h.status(), 'unconfirmed')
        self.assertEqual(len(self.h.frames), 1)

    async def test_owner6e_of_other_active_is_conservative_but_player_remote_are_not(self):
        await self.b.on_packet(packet(storage=0, slot=0), 101)
        await self.h.summon()
        owner = self.b.world['player']['entity_id']
        for identity in ((3 << 13) | owner, (0 << 13) | ((owner + 1) & 8191)):
            await self.b.on_packet(struct.pack('<BHB7B', 0x6e, identity, 0, *([0] * 7)), 102)
            self.assertEqual(self.h.status(), 'pending')
        await self.b.on_packet(struct.pack('<BHB7B', 0x6e, owner, 1, *([0] * 7)), 103)
        self.assertEqual(self.b.world['pets']['0:0']['hp'], 0)
        self.assertEqual(self.h.status(), 'unconfirmed')
        self.assertTrue(self.h.aborted)

    async def test_full68_after_partial_is_not_confirmation_and_malformed_is_atomic(self):
        await self.h.summon()
        await self.h.converted()
        before = copy.deepcopy(self.b.world)
        with self.assertRaises(ValueError):
            await self.b.on_packet(b'\x68', 102)
        self.assertEqual(self.b.world, before)
        await self.b.on_packet(b'\x68\0\0', 103)
        self.assertEqual(self.h.status(), 'unconfirmed')
        self.assertIn('0:2', self.b.world['pets'])
        self.assertFalse(self.b.world['pets']['0:2']['stats_current'])
        self.assertFalse(self.b.ready)
        self.assertEqual(len(self.h.frames), 1)

    async def test_real_new66_resets_cache_and_old_http_timer_cannot_publish(self):
        await self.h.summon()
        receipt = self.b.pet_summon_requests['summon']
        operation = self.b.pet_summon_pending
        old_epoch = self.b.epoch
        entry = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        for body_hex in entry['entry_packets']:
            await self.b.on_packet(bytes.fromhex(body_hex), 201)
        self.assertTrue(self.b.ready)
        self.assertGreater(self.b.epoch, old_epoch)
        self.assertIsNone(self.b.world['pet_operation'])
        self.assertEqual(self.b.pet_summon_requests, {})
        self.assertEqual(receipt['result']['status'], 'unconfirmed')
        events = len(self.b.events)
        self.b.finish_pet_summon(operation)
        self.b.recover_pet_summon(operation)
        with patch('pet_summon_session.REPLY_TIMEOUT', 0):
            await self.h.timers.pop(0)
        with self.assertRaises(ValueError):
            await self.h.summon()
        self.assertEqual(len(self.b.events), events)
        self.assertIsNone(self.b.world['pet_operation'])
        self.assertFalse(self.h.aborted)


if __name__ == '__main__':
    unittest.main()
