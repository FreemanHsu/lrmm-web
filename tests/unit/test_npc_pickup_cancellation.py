"""NPC/pickup cancellation and late transport results, with no sockets/accounts."""
import _paths
import asyncio
import copy
import struct
import unittest
from unittest.mock import patch

from client import Connection, GameClient
import test_npc_session
import test_gameplay


class MemoryWriter:
    def __init__(self):
        self.transport = self
        self.writes = self.aborts = 0
        self.entered = asyncio.Event()
        self.release = asyncio.Event()
        self.failure = False

    def write(self, _frame):
        self.writes += 1  # Deliberately do not retain framed contents.

    async def drain(self):
        self.entered.set()
        await self.release.wait()
        if self.failure:
            raise OSError('synthetic late drain failure')

    def abort(self):
        self.aborts += 1


class ObservedLock(asyncio.Lock):
    def __init__(self):
        super().__init__()
        self.entered = asyncio.Event()

    async def acquire(self):
        self.entered.set()
        return await super().acquire()


class NpcPickupCancellation(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Any accidental network use fails rather than reaching the live gateway.
        for name in ('open_connection', 'start_server'):
            guard = patch('asyncio.' + name, side_effect=AssertionError('offline only'))
            guard.start()
            self.addCleanup(guard.stop)

    async def fixture(self, family):
        h = test_npc_session.NpcSessionTests()
        await h.asyncSetUp()
        self.addAsyncCleanup(h.asyncTearDown)
        h.timers = []
        h.b.task = h.timers.append
        self.addCleanup(lambda: [timer.close() for timer in h.timers])
        writer = MemoryWriter()
        zone = Connection(None, writer, 0, 'zone', lambda *args: None)
        zone.lock = ObservedLock()
        zone.chain = b'\x01\x02\x03\x04'
        selected = copy.deepcopy(h.b.client.character)
        h.b.client = GameClient(None, None, lambda *args: None)
        h.b.client.character = selected
        h.b.client.zone = zone
        obj = test_gameplay.prepare_ordinary(h.b) if family == 'pickup' else None
        action = h.open if family == 'npc' else lambda: h.b.api_post('/api/pickup', obj)
        return h, zone, writer, action

    async def begin(self, zone, writer, action, queued=False):
        if queued:
            await zone.lock.acquire()
            zone.lock.entered.clear()
        task = asyncio.create_task(action())
        self.addAsyncCleanup(self.stop_task, task)
        event = zone.lock.entered if queued else writer.entered
        await asyncio.wait_for(event.wait(), 1)
        self.assertFalse(task.done())
        self.assertEqual(writer.writes, 0 if queued else 1)
        return task

    async def stop_task(self, task):
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    async def settle(self, task, completion):
        if completion == 'cancel':
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await asyncio.wait_for(task, 1)
        else:
            try:
                await asyncio.wait_for(task, 1)
            except ValueError:
                pass  # HTTP rejection does not authorize mutating a terminal result.

    def replace(self, h, coordinate):
        if coordinate == 'epoch':
            h.b.epoch += 1
        elif coordinate == 'world':
            h.b.world = copy.deepcopy(h.b.world)
        elif coordinate == 'client':
            h.b.client = copy.copy(h.b.client)
        elif coordinate == 'zone':
            h.b.client.zone = Connection(None, MemoryWriter(), 0, 'zone', lambda *args: None)
        else:
            raise AssertionError(coordinate)

    async def reply(self, h, outcome):
        if outcome == 'npc':
            packet = h.packet()
        elif outcome == 'own87':
            # A broadcast alone is no longer a complete economic result.
            await h.b.on_packet(test_gameplay.packet(0x85), 99)
            self.assertEqual(h.b.world['inventory_operation']['status'], 'pending')
            packet = b'\x87' + struct.pack('<HH', (3 << 13) | 22, 0)
        else:
            packet = b'\x86'
        await h.b.on_packet(packet, 100)

    async def test_owned_cancel_before_write_and_during_drain_recovers_without_retry(self):
        for family in ('npc', 'pickup'):
            for queued in (True, False):
                with self.subTest(family=family, queued=queued):
                    h, zone, writer, action = await self.fixture(family)
                    task = await self.begin(zone, writer, action, queued)
                    await self.settle(task, 'cancel')
                    if queued:
                        zone.lock.release()
                        self.assertEqual(zone.chain, b'\x01\x02\x03\x04')
                    self.assertEqual(writer.writes, 0 if queued else 1)
                    self.assertEqual(h.timers, [])
                    self.assertEqual((writer.aborts, h.b.ready), (1, False),
                                     'Uncertain send must trigger owned recovery, not stay ready/pending')
                    if family == 'npc':
                        self.assertIsNone(h.b.dialog_session.pending)
                        self.assertEqual(h.b.dialog_session.requests['dialog-one']['status'], 'unconfirmed')

    async def test_terminal_reply_wins_over_late_send_return_error_or_cancel(self):
        for outcome in ('npc', 'own87', 'reject86'):
            for completion in ('success', 'error', 'cancel'):
                with self.subTest(outcome=outcome, completion=completion):
                    h, zone, writer, action = await self.fixture('npc' if outcome == 'npc' else 'pickup')
                    task = await self.begin(zone, writer, action)
                    await self.reply(h, outcome)
                    before = copy.deepcopy(h.b.world)
                    writer.failure = completion == 'error'
                    if completion != 'cancel':
                        writer.release.set()
                    await self.settle(task, completion)
                    async def immediate(_):
                        pass
                    with patch('standalone.asyncio.sleep', immediate):
                        while h.timers:
                            await asyncio.wait_for(h.timers.pop(), 1)
                    self.assertEqual(writer.aborts, 0, 'Terminal reply must not trigger resync')
                    self.assertTrue(h.b.ready)
                    self.assertEqual(h.b.world, before)
                    if outcome == 'npc':
                        self.assertEqual(h.b.dialog_session.requests['dialog-one']['status'], 'received')
                    else:
                        self.assertFalse(h.b.world['pickup_pending'])
                    self.assertEqual(writer.writes, 1)

    async def test_old_drain_return_error_and_cancel_cannot_touch_replacement(self):
        for family in ('npc', 'pickup'):
            for coordinate in ('epoch', 'client', 'world', 'zone'):
                for completion in ('success', 'error', 'cancel'):
                    with self.subTest(family=family, coordinate=coordinate, completion=completion):
                        h, zone, writer, action = await self.fixture(family)
                        task = await self.begin(zone, writer, action)
                        self.replace(h, coordinate)
                        before = copy.deepcopy(h.b.world)
                        dialog = h.b.dialog_session.view()
                        writer.failure = completion == 'error'
                        if completion != 'cancel':
                            writer.release.set()
                        await self.settle(task, completion)
                        self.assertEqual(h.b.world, before)
                        self.assertEqual(h.b.dialog_session.view(), dialog)
                        self.assertTrue(h.b.ready)
                        self.assertEqual(writer.aborts, 0)
                        self.assertEqual(h.b.client.zone.writer.aborts, 0)
                        self.assertEqual(h.timers, [])

    async def test_queued_send_after_replacement_never_writes_or_aborts(self):
        for family in ('npc', 'pickup'):
            for coordinate in ('epoch', 'client', 'world', 'zone'):
                with self.subTest(family=family, coordinate=coordinate):
                    h, zone, writer, action = await self.fixture(family)
                    task = await self.begin(zone, writer, action, queued=True)
                    self.replace(h, coordinate)
                    before = copy.deepcopy(h.b.world)
                    zone.lock.release()
                    await self.settle(task, 'error')
                    self.assertEqual(writer.writes, 0)
                    self.assertEqual(zone.chain, b'\x01\x02\x03\x04')
                    self.assertEqual(h.b.world, before)
                    self.assertTrue(h.b.ready)
                    self.assertEqual(writer.aborts, 0)
                    self.assertEqual(h.b.client.zone.writer.aborts, 0)

    async def test_old_confirmation_timer_cannot_touch_replacement(self):
        for family in ('npc', 'pickup'):
            for coordinate in ('epoch', 'client', 'world', 'zone'):
                with self.subTest(family=family, coordinate=coordinate):
                    h, zone, writer, action = await self.fixture(family)
                    writer.release.set()
                    await asyncio.wait_for(action(), 1)
                    self.assertEqual(len(h.timers), 1)
                    self.replace(h, coordinate)
                    before = copy.deepcopy(h.b.world)
                    dialog = h.b.dialog_session.view()
                    async def immediate(_):
                        pass
                    with patch('standalone.asyncio.sleep', immediate):
                        await asyncio.wait_for(h.timers.pop(), 1)
                    self.assertEqual(h.b.world, before)
                    self.assertEqual(h.b.dialog_session.view(), dialog)
                    self.assertTrue(h.b.ready)
                    self.assertEqual(writer.aborts, 0)
                    self.assertEqual(h.b.client.zone.writer.aborts, 0)


if __name__ == '__main__':
    unittest.main()
