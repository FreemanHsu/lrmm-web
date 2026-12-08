"""Real transport lock/guard paths with memory writers; no network or accounts."""
import _paths
import asyncio
import copy
import types
import unittest

from client import Connection, GameClient, ProtocolError
import standalone
import test_inventory_transfer_session
import test_shop_purchase_session


class MemoryWriter:
    def __init__(self):
        self.writes = 0
        self.aborts = 0
        self.transport = self

    def write(self, _frame):
        self.writes += 1  # Do not retain or print framed payload/identity.

    async def drain(self):
        pass

    def abort(self):
        self.aborts += 1


class QueuedGatewaySends(unittest.IsolatedAsyncioTestCase):
    async def fixture(self, family):
        cls = (test_shop_purchase_session.ShopPurchaseIntegration
               if family == 'purchase' else test_inventory_transfer_session.TransferSession)
        h = cls()
        await h.asyncSetUp()
        self.addAsyncCleanup(h.asyncTearDown)
        writer = MemoryWriter()
        zone = Connection(None, writer, 0, 'zone', lambda *args: None)
        zone.chain = b'\x01\x02\x03\x04'
        client = h.b.client
        client.zone = zone
        client._closed = False
        client.send_guarded = types.MethodType(GameClient.send_guarded, client)
        client.send_self_heal_guarded = types.MethodType(GameClient.send_self_heal_guarded, client)
        client._send_self_skill_guarded = types.MethodType(GameClient._send_self_skill_guarded, client)
        client._self_heal_zone = zone
        client._self_heal_identity = bytes(5)  # Synthetic identity only.
        if family == 'purchase':
            c = h.b._shop_context
            h.b._shop_context = (c[0], client, c[2], c[3], zone)
            action = h.buy
        elif family == 'heal':
            stats = [0] * 14
            stats[10:14] = [100, 100, 100, 100]
            h.b.world['player']['stats'] = stats
            h.b.world['skills'] = [{'skill': 6, 'level': 5}]
            async def action():
                return await h.b.api_post('/api/skill/self-heal', {
                    'epoch': 1, 'request_id': 'queued-heal',
                    'expected': {'skill': 6, 'level': 5}})
        else:
            action = h.transfer
        return h, zone, writer, action

    async def queue(self, zone, action):
        await zone.lock.acquire()
        task = asyncio.create_task(action())
        await asyncio.sleep(0)
        self.assertFalse(task.done(), 'Request must actually be waiting inside Connection.send')
        self.assertTrue(zone.lock._waiters, 'Connection lock must have a queued sender')
        return task

    def replace(self, h, coordinate):
        if coordinate == 'transition':
            h.b.world['map'] = '111'
            h.b.begin_transition(101)
        elif coordinate == 'phase':
            h.b.set_phase('reconnecting')
        elif coordinate == 'epoch':
            h.b.epoch += 1
        elif coordinate == 'world':
            h.b.world = copy.deepcopy(h.b.world)
        elif coordinate == 'client':
            h.b.client = copy.copy(h.b.client)
            h.b.client.zone = Connection(None, MemoryWriter(), 0, 'zone', lambda *args: None)
        elif coordinate == 'zone':
            h.b.client.zone = Connection(None, MemoryWriter(), 0, 'zone', lambda *args: None)
        else:
            raise AssertionError(coordinate)

    async def test_queued_economic_context_loss_never_writes_or_changes_chain(self):
        for family in ('transfer', 'purchase', 'heal'):
            for coordinate in ('transition', 'phase', 'epoch', 'world', 'client', 'zone'):
                with self.subTest(family=family, coordinate=coordinate):
                    h, zone, writer, action = await self.fixture(family)
                    task = await self.queue(zone, action)
                    self.replace(h, coordinate)
                    before = copy.deepcopy(h.b.world)
                    replacement = h.b.client.zone
                    zone.lock.release()
                    try:
                        await task
                    except (ValueError, ProtocolError):
                        pass
                    self.assertEqual(writer.writes, 0)
                    self.assertEqual(zone.chain, b'\x01\x02\x03\x04')
                    if replacement is not zone:
                        self.assertEqual(replacement.writer.writes, 0)
                        self.assertEqual(replacement.writer.aborts, 0)
                    self.assertEqual(h.b.world, before)

    async def test_current_queued_economic_request_writes_exactly_once(self):
        for family in ('transfer', 'purchase', 'heal'):
            with self.subTest(family=family):
                h, zone, writer, action = await self.fixture(family)
                task = await self.queue(zone, action)
                self.assertEqual(writer.writes, 0)
                zone.lock.release()
                result = await task
                self.assertEqual(result['status'], 'pending')
                self.assertEqual(writer.writes, 1)
                self.assertEqual(writer.aborts, 0)

    async def test_fault_and_skill_invalidation_latch_before_late_transfer_deltas(self):
        for trigger in ('fault', 'skill47'):
            with self.subTest(trigger=trigger):
                h, zone, writer, action = await self.fixture('transfer')
                await action()
                if trigger == 'fault':
                    await h.b.api_post('/api/fault', {'outage_ms': 0})
                else:
                    await h.b.on_packet(b'\x47', 100)
                await h.update(1, {**h.item, 'count': 985})
                await h.update(79, {**h.item, 'count': 1})
                self.assertEqual(h.operation()['status'], 'unconfirmed')
                self.assertEqual(writer.writes, 1)

    async def test_entry_queued_before_phase_invalidation_cannot_restore_ready(self):
        h, zone, writer, _ = await self.fixture('transfer')
        h.b.loaded = False
        h.b.ready = False
        h.b.world.update(map='111', npc_block_centers=[])
        h.b.client.character = {'pets': []}
        # The fixture installs a synthetic entry directly. Bind its owner
        # lifecycle to the real Connection before testing the socket lock.
        h.b.reset_owner_pet_entry()
        h.b.pet_snapshot.finish()
        h.b.seen.update(standalone.REQUIRED)
        h.b.reset_pet_synthesis_entry()
        task = await self.queue(zone, lambda: h.b.on_packet(b'\x44\x0a' + bytes(20), 100))
        h.b.set_phase('reconnecting')
        zone.lock.release()
        try:
            await task
        except ProtocolError:
            pass
        self.assertEqual(writer.writes, 0)
        self.assertEqual(zone.chain, b'\x01\x02\x03\x04')
        self.assertFalse(h.b.ready)
        self.assertFalse(h.b.loaded)

    async def test_entry_written_before_phase_loss_does_not_restore_ready_after_drain(self):
        h, zone, writer, _ = await self.fixture('transfer')
        h.b.loaded = False
        h.b.ready = False
        h.b.world.update(map='111', npc_block_centers=[])
        h.b.client.character = {'pets': []}
        h.b.reset_owner_pet_entry()
        h.b.pet_snapshot.finish()
        h.b.seen.update(standalone.REQUIRED)
        h.b.reset_pet_synthesis_entry()
        entered, release = asyncio.Event(), asyncio.Event()
        async def drain():
            entered.set()
            await release.wait()
        writer.drain = drain
        task = asyncio.create_task(h.b.on_packet(b'\x44\x0a' + bytes(20), 100))
        await asyncio.wait_for(entered.wait(), 2)
        h.b.set_phase('reconnecting')
        release.set()
        try:
            await task
        except ProtocolError:
            pass
        self.assertEqual(writer.writes, 1)  # Already written before invalidation.
        self.assertFalse(h.b.ready)
        self.assertFalse(h.b.loaded)


if __name__ == '__main__':
    unittest.main()
