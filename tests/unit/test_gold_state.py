"""T072 offline gold projection; historical 66 plus synthetic BE/lifecycles."""
import _paths
import asyncio
import copy
import json
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import bridge
import standalone
from entry import map_entry


def balance(value):
    return struct.pack('<BI', 0xbe, value)


class GoldStateTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name).resolve()
        for module, name in ((bridge, 'RUNTIME'), (standalone, 'RUNTIME')):
            context = patch.object(module, name, root)
            context.start()
            self.addCleanup(context.stop)
        self.b = standalone.StandaloneBridge()
        self.b.epoch = 7
        self.sent = []
        async def send(body):
            self.sent.append(body)
        self.b.client = SimpleNamespace(characters=[], character={'pets': []}, send=send, zone=object())
        rows = json.loads((_paths.ROOT / 'tests/fixtures/entry-packets.json').read_text())
        self.entry = next(bytes.fromhex(row['data']) for row in rows if row['data'].startswith('66'))

    def gold_events(self):
        return [event for event in self.b.events if event['type'] == 'gold']

    async def enter(self, value=None, received=100):
        packet = bytearray(self.entry)
        if value is not None:
            struct.pack_into('<I', packet, 27, value)
        await self.b.on_packet(bytes(packet), received)

    async def test_historical_66_unsigned_balance_preserves_neighbor_offsets(self):
        parsed = map_entry(self.entry, 100)
        player = parsed['player']
        self.assertEqual(player['gold'], 4172224935)
        self.assertEqual((parsed['map'], player['name'], player['cell'], player['level']),
                         ('057', 'arlen1707', [73, 78], 200))
        self.assertEqual((player['color'], player['appearance'], player['budget']), (8569, 17, 5))
        for value in (0, 0x80000000, 0xffffffff):
            packet = bytearray(self.entry)
            struct.pack_into('<I', packet, 27, value)
            changed = map_entry(bytes(packet), 100)
            self.assertEqual(changed['player'].pop('gold'), value)
            expected = copy.deepcopy(parsed)
            expected['player'].pop('gold')
            self.assertEqual(changed, expected)
        await self.enter()
        event = self.gold_events()[-1]
        self.assertEqual((event['gold'], event['received_ms'], event['epoch']), (4172224935, 100, 7))

    async def test_be_absolute_high_zero_and_same_value_before_ready(self):
        await self.enter()
        self.assertFalse(self.b.ready)
        for received, value in enumerate((0xffffffff, 0x80000000, 0, 0, 125), 101):
            await self.b.on_packet(balance(value), received)
            self.assertEqual(self.b.state()['world']['player']['gold'], value)
            event = self.gold_events()[-1]
            self.assertEqual((event['gold'], event['received_ms'], event['epoch']), (value, received, 7))
        self.assertEqual(len(self.gold_events()), 6)
        self.assertFalse(self.b.ready)
        self.assertEqual(self.sent, [])

    async def test_online_balance_is_not_a_transaction_ack(self):
        await self.enter(200)
        self.b.ready = self.b.loaded = True
        self.b.set_phase('online')
        operation = object()
        self.b.inventory_intent = operation
        self.b.inventory_requests = {'pending': {'status': 'pending'}}
        self.b.world['inventory_operation'] = {'status': 'pending'}
        self.b.observe_inventory = Mock(side_effect=AssertionError('BE cannot confirm inventory'))
        self.b.observe_skill_stats = Mock(side_effect=AssertionError('BE cannot confirm skill'))
        before = copy.deepcopy(self.b.world)
        for value in (200, 100, 250):
            await self.b.on_packet(balance(value), 101)
            expected = copy.deepcopy(before)
            expected['player']['gold'] = value
            self.assertEqual(self.b.world, expected)
            self.assertIs(self.b.inventory_intent, operation)
            self.assertEqual(self.b.inventory_requests, {'pending': {'status': 'pending'}})
        self.assertEqual(self.sent, [])
        self.assertFalse(any(event['type'].endswith('_operation') for event in self.b.events))

    async def test_malformed_be_rejects_without_partial_state_or_events(self):
        await self.enter(200)
        valid = balance(900)
        for packet in (valid[:length] for length in range(1, 5)):
            with self.subTest(packet=packet):
                await self.assert_malformed_unchanged(packet)
        await self.assert_malformed_unchanged(valid + b'\0')
        await self.b.on_packet(balance(0), 102)
        self.assertEqual(self.b.world['player']['gold'], 0)

    async def assert_malformed_unchanged(self, packet):
        before = copy.deepcopy((self.b.world, self.b.events, self.b.seen, self.b.skill_rx_seq))
        context = self.b.gold_context
        with self.assertRaises(ValueError):
            await self.b.on_packet(packet, 101)
        self.assertEqual((self.b.world, self.b.events, self.b.seen, self.b.skill_rx_seq), before)
        self.assertIs(self.b.gold_context, context)
        self.assertEqual(self.sent, [])

    async def test_every_non_online_phase_latches_until_new_66(self):
        for phase in ('offline', 'connecting', 'characters', 'entering', 'transitioning', 'reconnecting', 'failed', 'unknown'):
            with self.subTest(phase=phase):
                await self.enter(200)
                self.b.set_phase('online')
                self.b.set_phase(phase)
                before = copy.deepcopy(self.b.world)
                count = len(self.gold_events())
                await self.b.on_packet(balance(900), 101)
                self.assertEqual(self.b.world, before)
                self.assertIsNone(self.b.gold_context)
                self.b.set_phase('online')
                await self.b.on_packet(balance(800), 102)
                self.assertEqual(self.b.world, before)
                self.assertEqual(len(self.gold_events()), count)
                await self.enter(0, 103)
                await self.b.on_packet(balance(17), 104)
                self.assertEqual(self.b.world['player']['gold'], 17)
        self.assertEqual(self.sent, [])

    async def test_no_world_or_disconnected_balance_does_not_create_player(self):
        await self.b.on_packet(balance(123), 90)
        self.assertIsNone(self.b.world)
        self.assertEqual(self.gold_events(), [])
        await self.enter(200)
        await self.b.logout()
        await self.b.on_packet(balance(300), 101)
        self.assertIsNone(self.b.world)
        self.assertIsNone(self.b.gold_context)
        self.assertEqual(len(self.gold_events()), 1)

    async def test_map_transition_clears_old_balance_and_new_entry_replaces_it(self):
        await self.enter(200)
        old_epoch = self.b.epoch
        await self.b.on_packet(b'\xb0', 101)
        await self.b.on_packet(balance(999), 102)
        self.assertIsNone(self.b.world)
        self.assertEqual(len(self.gold_events()), 1)
        await self.enter(0, 103)
        self.assertEqual(self.b.world['player']['gold'], 0)
        self.assertEqual(self.b.epoch, old_epoch + 1)
        await self.b.on_packet(balance(400), 104)
        self.assertEqual(self.gold_events()[-1]['epoch'], old_epoch + 1)
        self.assertEqual(self.b.world['player']['gold'], 400)

    async def test_changed_epoch_client_or_world_requires_fresh_context(self):
        for change in ('epoch', 'client', 'world'):
            with self.subTest(change=change):
                await self.enter(200)
                if change == 'epoch':
                    self.b.epoch += 1
                elif change == 'client':
                    self.b.client = SimpleNamespace(characters=[], character={'pets': []}, zone=object())
                else:
                    self.b.world = copy.deepcopy(self.b.world)
                count = len(self.gold_events())
                await self.b.on_packet(balance(999), 101)
                self.assertEqual(self.b.world['player']['gold'], 200)
                self.assertEqual(len(self.gold_events()), count)

    async def test_old_client_callback_cannot_change_new_session(self):
        connected = asyncio.Event()
        clients = []
        class OfflineClient:
            def __init__(self, packet, phase, trace):
                self.packet = packet
                self.characters = []
                self.zone = object()
                clients.append(self)
            async def connect(self):
                connected.set()
                await asyncio.Future()
            async def close(self):
                pass
        self.b.desired = True
        with patch.object(standalone, 'GameClient', OfflineClient):
            task = asyncio.create_task(self.b.run_session())
            try:
                await asyncio.wait_for(connected.wait(), 1)
                self.b.client = SimpleNamespace(characters=[], zone=object())
                await self.enter(300)
                before = copy.deepcopy((self.b.world, self.b.events, self.b.seen))
                await clients[0].packet(balance(999), 102)
                await clients[0].packet(self.entry, 103)
                self.assertEqual((self.b.world, self.b.events, self.b.seen), before)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(self.sent, [])

    async def test_prior_retry_callback_remains_bound_to_its_own_client(self):
        reconnected = asyncio.Event()
        clients = []
        class OfflineClient:
            def __init__(self, packet, phase, trace):
                self.packet = packet
                self.characters = []
                self.zone = object()
                clients.append(self)
            async def connect(self):
                if len(clients) == 1:
                    raise EOFError('Synthetic disconnect')
                reconnected.set()
                await asyncio.Future()
            async def close(self):
                pass
        self.b.desired = True
        with patch.object(standalone, 'GameClient', OfflineClient), patch.object(standalone.asyncio, 'sleep', AsyncMock()):
            task = asyncio.create_task(self.b.run_session())
            try:
                await asyncio.wait_for(reconnected.wait(), 1)
                await clients[1].packet(self.entry, 100)
                await clients[1].packet(balance(300), 101)
                before = copy.deepcopy((self.b.world, self.b.events, self.b.seen))
                await clients[0].packet(balance(999), 102)
                await clients[0].packet(self.entry, 103)
                clients[0].on_login_status({'stage':'manager_auth','shape':'valid','result':2})
                self.assertEqual((self.b.world, self.b.events, self.b.seen), before)
                clients[1].on_login_status({'stage':'manager_auth','shape':'valid','result':1})
                self.assertEqual(self.b.events[-1]['type'],'login_status')
                self.assertEqual(self.b.events[-1]['result'],1)
                await clients[1].packet(balance(301), 104)
                self.assertEqual(self.b.world['player']['gold'], 301)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(self.sent, [])


if __name__ == '__main__':
    unittest.main()
