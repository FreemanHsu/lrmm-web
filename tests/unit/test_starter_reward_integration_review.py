"""T245: actual API, dispatcher and Connection with memory-only transport."""
import _paths
import asyncio
import copy
import json
import struct
import unittest
from unittest.mock import patch

from client import Connection, GameClient
from npc import npc_request
from protocol import crypt
from shop_purchase_session import EXPECTED
import test_starter_reward_dispatch as dispatch
import test_starter_reward_journal_review as fixtures
import test_starter_reward_snapshot as vectors


class MemoryWriter:
    def __init__(self, connection):
        self.connection = connection
        self.transport = self
        self.frames = []
        self.payloads = []
        self.aborts = 0
        self.before_write = None
        self.failure = None
        self.written = asyncio.Event()
        self.drain_gate = asyncio.Event()
        self.drain_gate.set()

    def write(self, frame):
        # Real Connection framing/encryption has run; zone prefix is four bytes.
        body = crypt(frame[3:], frame[2], self.connection.mix)
        payload = body[4:]
        if self.before_write is not None:
            self.before_write(payload)
        self.frames.append(frame)
        self.payloads.append(payload)
        self.written.set()

    async def drain(self):
        await self.drain_gate.wait()
        if self.failure is not None:
            raise self.failure

    def abort(self):
        self.aborts += 1


class StarterRewardIntegrationReview(unittest.IsolatedAsyncioTestCase):
    character_scoped = True
    asyncTearDown = fixtures.DispatcherJournalReview.asyncTearDown
    receive = fixtures.DispatcherJournalReview.receive
    open_reward = dispatch.StarterRewardDispatchTests.open_reward

    async def asyncSetUp(self):
        # The shared fixture resolves temp paths and patches BOTH runtime modules
        # before constructing the real StandaloneBridge, including creation store.
        await fixtures.DispatcherJournalReview.asyncSetUp(self)
        character = copy.deepcopy(self.b.client.character)
        client = GameClient(self.b.on_packet, self.b.set_phase, self.b.trace)
        client.character = character
        connection = Connection(None, None, 0, 'zone', self.b.trace)
        self.writer = MemoryWriter(connection)
        connection.writer = self.writer
        client.zone = connection
        self.b.client = client
        self.connection = connection

    async def prepared_request(self, intent):
        queue = asyncio.Queue()
        self.b.listeners.add(queue)
        try:
            request = asyncio.create_task(self.b.api_post('/api/npc/starter-reward', intent))
            while True:
                event = await asyncio.wait_for(queue.get(), 1)
                if event['type'] == 'starter_reward' and event['state']['operations']:
                    self.assertEqual(event['state']['operations'][0]['delivery']['state'], 'prepared')
                    return request
        finally:
            self.b.listeners.discard(queue)

    async def test_real_framed_write_sees_durable_mark_and_closed_menu_before_drain(self):
        intent = await self.open_reward()
        self.writer.written.clear()
        self.writer.drain_gate.clear()
        at_write = []

        def inspect(payload):
            self.assertEqual(payload, npc_request(0, 2))
            disk = json.loads(self.journal_path.read_bytes())
            operation = disk['operations'][0]
            self.assertEqual(operation['delivery']['state'], 'may_have_sent')
            self.assertEqual(disk['tombstone'], intent['request_id'])
            self.assertEqual(operation['source']['write_sequence'], self.b.skill_rx_seq)
            self.assertIsNone(self.b.dialog)
            self.assertIsNone(self.b.dialog_session.dialog)
            closed = [e for e in self.b.events if e['type'] == 'npc_session'][-1]
            self.assertIsNone(closed['state']['dialog'])
            at_write.append(disk['revision'])

        self.writer.before_write = inspect
        request = asyncio.create_task(self.b.api_post('/api/npc/starter-reward', intent))
        await asyncio.wait_for(self.writer.written.wait(), 1)
        self.assertFalse(request.done())
        before = self.journal_path.read_bytes()
        duplicate = await self.b.api_post('/api/npc/starter-reward', intent)
        self.assertEqual(duplicate['delivery']['state'], 'may_have_sent')
        self.assertEqual(before, self.journal_path.read_bytes())
        self.writer.drain_gate.set()
        receipt = await request
        self.assertEqual(receipt['journal_revision'], at_write[0])
        self.assertEqual(self.writer.payloads, [b'\x69', npc_request(0, 1), npc_request(0, 2)])

    async def test_http_cancel_while_real_connection_lock_queued_preserves_unique_owner(self):
        intent = await self.open_reward()
        await self.connection.lock.acquire()
        try:
            request = await self.prepared_request(intent)
            owner = self.b._starter_reward_operation['task']
            request.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await request
            self.assertFalse(owner.cancelled())
            previous = self.journal_path.read_bytes()
            receipt = await self.b.api_post('/api/npc/starter-reward', intent)
            self.assertEqual(receipt['delivery']['state'], 'prepared')
            self.assertEqual(previous, self.journal_path.read_bytes())
        finally:
            self.connection.lock.release()
        receipt = await owner
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(self.writer.payloads.count(npc_request(0, 2)), 1)

    async def test_real_api_logout_before_guard_keeps_chain_and_write_count_unchanged(self):
        intent = await self.open_reward()
        await self.connection.lock.acquire()
        before_frames, before_chain = list(self.writer.frames), self.connection.chain
        try:
            request = await self.prepared_request(intent)
            await self.b.api_post('/api/logout', {})
            self.assertEqual(self.b.phase, 'offline')
            self.assertIsNone(self.b.world)
        finally:
            self.connection.lock.release()
        receipt = await request
        self.assertEqual(receipt['delivery']['state'], 'not_sent')
        self.assertEqual(self.writer.frames, before_frames)
        self.assertEqual(self.connection.chain, before_chain)
        self.assertEqual(self.writer.aborts, 0)
        self.assertEqual(await self.b.api_post('/api/npc/starter-reward', intent), receipt)

    async def test_real_drain_failure_preserves_mark_and_recovers_current_owner(self):
        intent = await self.open_reward()
        self.writer.failure = OSError('synthetic drain failure')
        receipt = await self.b.api_post('/api/npc/starter-reward', intent)
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(receipt['source']['reason'], 'send_failed')
        self.assertEqual(self.b.phase, 'reconnecting')
        self.assertEqual(self.writer.aborts, 1)
        self.assertIsNone(self.b._starter_snapshot_context)
        # Same client buffered source tail cannot append after phase invalidation.
        before = self.journal_path.read_bytes()
        await self.receive([b'\x42\xa1\0\x02', b'\x57\x01\0'])
        self.assertEqual(self.journal_path.read_bytes(), before)
        self.assertEqual(self.writer.payloads.count(npc_request(0, 2)), 1)
        self.assertEqual(await self.b.api_post('/api/npc/starter-reward', intent), receipt)

    async def test_complete_destination_is_durable_before_actual_69_drain(self):
        intent = await self.open_reward()
        await self.b.api_post('/api/npc/starter-reward', intent)
        await self.receive([b'\xb0'])
        target = vectors.destination()
        await self.receive([fixtures.entry(57, 1)] + [vectors.pet_packet(i, r, i)
            for i, r in enumerate((208, 208, 208, 341, 327, 278))] + [
            fixtures.inventory_packet(target['world']['inventory']['pocket'].values()),
            b'\x4a\0', b'\x46\0\0', b'\x43\0\0', b'\x44\x0a' + bytes(20)])
        self.writer.written.clear()
        self.writer.drain_gate.clear()
        request = asyncio.create_task(self.b.on_packet(b'\xce', 100))
        await asyncio.wait_for(self.writer.written.wait(), 1)
        self.assertFalse(self.b.ready)
        self.assertFalse(request.done())
        receipt = self.b.starter_reward_journal.get(intent['request_id'])
        self.assertEqual(receipt['postcondition']['destination_entry']['state'], 'visible_targets_match')
        disk = json.loads(self.journal_path.read_bytes())
        self.assertEqual(disk['operations'][0]['postcondition']['destination_entry']['state'], 'visible_targets_match')
        event = [e for e in self.b.events if e['type'] == 'starter_reward'][-1]
        self.assertEqual(event['epoch'], self.b.epoch)
        self.assertEqual(event['state']['operations'][0], receipt)
        self.writer.drain_gate.set()
        await request
        self.assertTrue(self.b.ready)
        self.assertEqual(self.writer.payloads.count(npc_request(0, 2)), 1)

    async def test_source_store_failure_keeps_reducers_handoff_and_logout_available(self):
        intent = await self.open_reward()
        await self.b.api_post('/api/npc/starter-reward', intent)
        with patch.object(self.b.starter_reward_journal._store, 'write', side_effect=OSError('synthetic')) as write:
            await self.receive([b'\x42\xa1\0\x02', b'\x57\x01\0'])
            self.assertEqual(self.b.world['quests'], {'161': 2})
            self.assertEqual(self.b.world['player']['nickname'], 1)
            await self.receive([b'\xb0'])
            self.assertEqual(self.b.phase, 'transitioning')
            self.assertIsNone(self.b.world)
            await self.b.api_post('/api/logout', {})
            self.assertEqual(write.call_count, 1)
        self.assertEqual(self.b.phase, 'offline')
        receipt = await self.b.api_post('/api/npc/starter-reward', intent)
        self.assertTrue(receipt['storage_fault'])
        self.assertTrue(receipt['blocks_actions'])
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(receipt['source']['observation_count'], 0)
        self.assertEqual(self.writer.payloads.count(npc_request(0, 2)), 1)

    async def test_actual_mutating_routes_reach_reward_gate_before_other_business_checks(self):
        intent = await self.open_reward()
        # Same synthetic 6A as FireballSessionTests; obtain current identity
        # from the real dispatcher before reserving the reward operation.
        await self.b.on_packet(struct.pack('<BHHBBB H5xHHB', 0x6a,
            (4 << 13) | (27 << 3), (89 << 5) | 5, 0,
            *self.b.latest[0]['cell'], 5, 100, 100, 0), 101)
        target = self.b.world['entities']['4:27']
        attack = dict(target='4:27', expected_target={k: target[k]
                      for k in ('resource', 'entry_generation')})
        await self.b.api_post('/api/npc/starter-reward', intent)
        common = dict(epoch=self.b.epoch, request_id='blocked')
        npc = dict(common, npc_key='5:0', expected_resource=383)
        potion = dict(slot=0, item=3704, count=2, option=0, option_level=0,
                      duration=0, synergy=0, synergy_level=0)
        routes = [
            ('/api/move', dict(common, actors=[0])),
            ('/api/attack', dict(common, **attack)),
            *[(path, common) for path in ('/api/stop', '/api/pickup',
                '/api/core/pickup', '/api/inventory/move', '/api/inventory/use-hp')],
            ('/api/npc/open', npc),
            ('/api/npc/select', dict(npc, choice=2, revision=intent['revision'])),
            ('/api/shop/open', npc),
            ('/api/pets/revive/open', npc),
            ('/api/pets/summon', dict(common, pocket_slot=0, active_slot=0,
                                     expected_source={}, expected_target=None)),
            ('/api/skill/self-heal', dict(common, expected=dict(skill=6, level=5))),
            ('/api/inventory/transfer', dict(common, source_slot=0, target_slot=1,
                count=1, expected_source=potion, expected_target=None)),
            ('/api/shop/buy-one', dict(common, npc_key='5:0', expected_resource=66,
                revision=1, slot=0, expected=copy.deepcopy(EXPECTED))),
        ]
        before = self.journal_path.read_bytes()
        frames = list(self.writer.frames)
        for path, body in routes:
            with self.subTest(path=path):
                # Exact gate message proves rejection was not an unrelated
                # missing pet/item/shop policy check in this empty source map.
                with self.assertRaisesRegex(ValueError, '^首次奖励结果待同步'):
                    await self.b.api_post(path, body)
        self.assertEqual(self.journal_path.read_bytes(), before)
        self.assertEqual(self.writer.frames, frames)


if __name__ == '__main__':
    unittest.main()
