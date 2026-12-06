"""T166 independent review: real framing, synthetic identities, no I/O services."""
import _paths
import asyncio
import struct
import unittest
from unittest.mock import patch

import client as transport
from protocol import frame
from standalone import StandaloneBridge
from test_character_selection_session import FakeBridge, row


BODY = b'\x03\x01' + struct.pack('<B5H', 0, 4, 4, 4, 4, 5) + b'XY'
NOTICE = b'\x09\x15\0\0\0'


class MemoryReader(asyncio.StreamReader):
    def __init__(self):
        super().__init__()
        self.body_started = asyncio.Event()
        self.active = 0
        self.maximum = 0

    async def readexactly(self, size):
        if size != 3:
            self.body_started.set()
        self.active += 1
        self.maximum = max(self.maximum, self.active)
        try:
            return await super().readexactly(size)
        finally:
            self.active -= 1


class MemoryWriter:
    def __init__(self):
        self.writes = []
        self.gate = asyncio.Event()
        self.gate.set()
        self.closed = False

    def write(self, data):
        self.writes.append(data)

    async def drain(self):
        await self.gate.wait()

    def close(self):
        self.closed = True

    async def wait_closed(self):
        pass


class SelectionTemplatesReviewTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tasks = []
        self.clients = []

    async def asyncTearDown(self):
        for client in self.clients:
            await client.close()
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)

    def spawn(self, coroutine):
        task = asyncio.create_task(coroutine)
        self.tasks.append(task)
        return task

    async def until(self, predicate):
        for _ in range(100):
            if predicate():
                return
            await asyncio.sleep(0)
        self.fail('In-memory operation did not settle within 100 event-loop turns')

    async def lobby(self, bridge=False):
        reader, writer = MemoryReader(), MemoryWriter()
        manager = transport.Connection(reader, writer, 29, 'manager', lambda *a: None)
        client = transport.GameClient(lambda *a: None, lambda *a: None, lambda *a: None)
        client.connections.append(manager)
        client.characters = [row()]
        choice = asyncio.get_running_loop().create_future()
        session = FakeBridge() if bridge else None
        if session is not None:
            session.client = client
            client.character_selector = lambda rows: session.choose_character(client, rows)
        else:
            async def select(rows):
                return await choice
            client.character_selector = select
        self.clients.append(client)
        run = self.spawn(client._select_on_manager(manager))
        await self.until(lambda: reader.active > 0 and (session is None or session.character_selection is not None))
        return client, manager, reader, writer, choice, run, session

    def feed(self, manager, reader, body):
        reader.feed_data(frame(body, 7, manager.mix))

    async def request(self, client, writer):
        waiter = self.spawn(client.selection_templates())
        await self.until(lambda: len(writer.writes) == 1)
        return waiter

    async def test_http_waiter_cancellation_does_not_poison_completed_templates(self):
        client, manager, reader, writer, choice, run, session = await self.lobby(bridge=True)
        guard = {key: session.character_selection[key] for key in ('epoch', 'selection_id')}
        waiter = self.spawn(StandaloneBridge.api_post(session, '/api/characters/templates', guard))
        await self.until(lambda: len(writer.writes) == 1)
        waiter.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiter
        self.feed(manager, reader, BODY)
        await self.until(lambda: client._selection_templates.result is not None)
        # The HTTP consumer disappearing must not strand an otherwise valid lobby.
        await self.until(lambda: session._creation_templates['status'] == 'ready')
        result = await StandaloneBridge.api_post(session, '/api/characters/templates', guard)
        self.assertEqual(result['templates'][0]['points'], 5)
        self.assertEqual(len(writer.writes), 1)

    async def test_close_interrupts_template_send_blocked_in_drain(self):
        client, manager, reader, writer, choice, run, session = await self.lobby()
        writer.gate.clear()
        waiter = await self.request(client, writer)
        await client.close()
        await self.until(run.done)
        with self.assertRaises(transport.ProtocolError):
            await run
        with self.assertRaises(asyncio.CancelledError):
            await waiter
        self.assertIsNone(client._selection_templates)
        self.assertTrue(choice.cancelled())
        self.assertEqual(reader.active, 0)

    async def test_partial_notice_survives_template_request_and_choice(self):
        client, manager, reader, writer, choice, run, session = await self.lobby()
        encoded = frame(NOTICE, 7, manager.mix)
        reader.feed_data(encoded[:3])
        await self.until(reader.body_started.is_set)
        waiter = await self.request(client, writer)
        choice.set_result({'slot': 0, 'name': 'Synthetic'})
        reader.feed_data(encoded[3:])
        self.feed(manager, reader, BODY)
        self.assertEqual((await asyncio.wait_for(waiter, 1))[0]['str'], 4)
        chosen, pending, notices = await asyncio.wait_for(run, 1)
        if pending is not None:
            self.tasks.append(pending)
        self.assertEqual(chosen['slot'], 0)
        self.assertEqual(notices, 1)
        self.assertEqual(reader.maximum, 1)
        self.assertEqual(len(writer.writes), 1)

    async def test_partial_template_waits_for_body_before_choice_handoff(self):
        client, manager, reader, writer, choice, run, session = await self.lobby()
        waiter = await self.request(client, writer)
        encoded = frame(BODY, 8, manager.mix)
        reader.feed_data(encoded[:3])
        await self.until(reader.body_started.is_set)
        choice.set_result({'slot': 0, 'name': 'Synthetic'})
        for _ in range(10):
            await asyncio.sleep(0)
        self.assertFalse(run.done())
        self.assertFalse(waiter.done())
        reader.feed_data(encoded[3:])
        await asyncio.wait_for(waiter, 1)
        chosen, pending, notices = await asyncio.wait_for(run, 1)
        if pending is not None:
            self.tasks.append(pending)
        self.assertEqual(chosen['name'], 'Synthetic')
        self.assertEqual(reader.maximum, 1)

    async def test_queued_send_rechecks_close_and_choice_before_write(self):
        for action in ('close', 'choose'):
            with self.subTest(action=action):
                client, manager, reader, writer, choice, run, session = await self.lobby()
                await manager.lock.acquire()
                waiter = self.spawn(client.selection_templates())
                await self.until(lambda: client._selection_templates.sent)
                if action == 'close':
                    await client.close()
                else:
                    choice.set_result({'slot': 0, 'name': 'Synthetic'})
                    await asyncio.sleep(0)
                manager.lock.release()
                with self.assertRaises(transport.ProtocolError):
                    await asyncio.wait_for(run, 1)
                with self.assertRaises(asyncio.CancelledError):
                    await waiter
                self.assertEqual(writer.writes, [])
                self.assertEqual(reader.active, 0)

    async def test_response_timeout_is_bounded_and_cleans_reader(self):
        with patch.object(transport, 'SELECTION_TEMPLATE_TIMEOUT_SECONDS', .01):
            client, manager, reader, writer, choice, run, session = await self.lobby()
            waiter = await self.request(client, writer)
            with self.assertRaises((transport.ProtocolError, TimeoutError)):
                await asyncio.wait_for(run, 1)
            with self.assertRaises(asyncio.CancelledError):
                await waiter
        self.assertIsNone(client._selection_templates)
        self.assertEqual(reader.active, 0)
        self.assertTrue(choice.cancelled())
        self.assertEqual(len(writer.writes), 1)

    async def test_send_timeout_is_bounded_and_cleans_reader(self):
        with patch.object(transport, 'SELECTION_TEMPLATE_TIMEOUT_SECONDS', .01):
            client, manager, reader, writer, choice, run, session = await self.lobby()
            writer.gate.clear()
            waiter = await self.request(client, writer)
            with self.assertRaises((transport.ProtocolError, TimeoutError)):
                await asyncio.wait_for(run, 1)
            with self.assertRaises(asyncio.CancelledError):
                await waiter
        self.assertIsNone(client._selection_templates)
        self.assertEqual(reader.active, 0)
        self.assertTrue(choice.cancelled())

    async def test_unknown_malformed_and_duplicate_response_fail_closed(self):
        for body in (b'\x05\0', b'\x09\x15\x02\0\0', BODY[:-1], BODY + BODY):
            with self.subTest(body=body[:1], length=len(body)):
                client, manager, reader, writer, choice, run, session = await self.lobby()
                waiter = await self.request(client, writer)
                self.feed(manager, reader, body)
                with self.assertRaises((transport.ProtocolError, ValueError)):
                    await asyncio.wait_for(run, 1)
                with self.assertRaises(asyncio.CancelledError):
                    await waiter
                self.assertEqual(reader.active, 0)
                self.assertIsNone(client._selection_templates)
                self.assertTrue(choice.cancelled())

    async def test_duplicate_response_after_cache_is_not_silently_consumed(self):
        client, manager, reader, writer, choice, run, session = await self.lobby()
        waiter = await self.request(client, writer)
        self.feed(manager, reader, BODY)
        await asyncio.wait_for(waiter, 1)
        self.feed(manager, reader, BODY)
        with self.assertRaises((transport.ProtocolError, ValueError)):
            await asyncio.wait_for(run, 1)
        self.assertTrue(choice.cancelled())
        self.assertEqual(reader.active, 0)

    async def test_notice_limit_is_shared_before_and_after_template_response(self):
        client, manager, reader, writer, choice, run, session = await self.lobby()
        for _ in range(32):
            self.feed(manager, reader, NOTICE)
        waiter = await self.request(client, writer)
        self.feed(manager, reader, BODY)
        await asyncio.wait_for(waiter, 1)
        for _ in range(33):
            self.feed(manager, reader, NOTICE)
        with self.assertRaises(transport.ProtocolError):
            await asyncio.wait_for(run, 1)
        self.assertTrue(choice.cancelled())
        self.assertEqual(len(writer.writes), 1)

    async def test_cancelled_waiters_share_one_request_and_cache_is_defensive(self):
        client, manager, reader, writer, choice, run, session = await self.lobby()
        waiters = [self.spawn(client.selection_templates()) for _ in range(5)]
        await self.until(lambda: len(writer.writes) == 1)
        waiters[0].cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiters[0]
        self.feed(manager, reader, BODY)
        results = await asyncio.wait_for(asyncio.gather(*waiters[1:]), 1)
        results[0][0]['str'] = 999
        self.assertEqual(results[1][0]['str'], 4)
        cached = await client.selection_templates()
        cached.clear()
        self.assertEqual(len(await client.selection_templates()), 1)
        self.assertEqual(len(writer.writes), 1)
        self.assertEqual(reader.maximum, 1)
        await client.close()
        with self.assertRaises(transport.ProtocolError):
            await run
        with self.assertRaises(transport.ProtocolError):
            await client.selection_templates()

    async def test_old_http_result_cannot_publish_into_replacement_lobby(self):
        session = FakeBridge()
        old_result = asyncio.get_running_loop().create_future()
        class FakeClient:
            async def selection_templates(self):
                return await asyncio.shield(old_result)
        session.client = FakeClient()
        old_choice = self.spawn(session.choose_character(session.client, [row()]))
        await self.until(lambda: session.character_selection is not None)
        old_guard = {key: session.character_selection[key] for key in ('epoch', 'selection_id')}
        waiter = self.spawn(StandaloneBridge.api_post(session, '/api/characters/templates', old_guard))
        await self.until(lambda: session._creation_templates is not None)
        session.invalidate_character_selection()
        session.epoch += 1
        session.client = object()
        self.spawn(session.choose_character(session.client, [row(name='Replacement')]))
        await self.until(lambda: session.character_selection is not None)
        replacement = session.character_selection
        old_result.set_result([{'type': 0, 'str': 4}])
        try:
            await waiter
        except (ValueError, asyncio.CancelledError):
            pass
        else:
            self.fail('Old HTTP waiter returned a success in a replacement lobby')
        self.assertIs(session.character_selection, replacement)
        self.assertIsNone(session._creation_templates)
        with self.assertRaises(ValueError):
            await StandaloneBridge.api_post(session, '/api/characters/templates', old_guard)
        with self.assertRaises(asyncio.CancelledError):
            await old_choice

    async def test_completed_load_invalidated_before_http_resume_cannot_return_success(self):
        session = FakeBridge()
        result = asyncio.get_running_loop().create_future()
        class FakeClient:
            async def selection_templates(self):
                return await result
        session.client = FakeClient()
        self.spawn(session.choose_character(session.client, [row()]))
        await self.until(lambda: session.character_selection is not None)
        guard = {key: session.character_selection[key] for key in ('epoch', 'selection_id')}
        waiter = self.spawn(StandaloneBridge.api_post(session, '/api/characters/templates', guard))
        await self.until(lambda: session._creation_template_task is not None)
        load = session._creation_template_task
        # Completion callbacks precede the shielded HTTP coroutine resuming.
        # This models a scoped logout/new login in precisely that scheduling gap.
        def replace(done):
            session.invalidate_character_selection()
            session.epoch += 1
            session.client = object()
            self.spawn(session.choose_character(session.client, [row(name='Replacement')]))
        load.add_done_callback(replace)
        result.set_result([{'type': 0, 'str': 4}])
        with self.assertRaises((ValueError, asyncio.CancelledError)):
            await waiter
        await self.until(lambda: session.character_selection is not None)
        self.assertEqual(session.character_selection['characters'][0]['name'], 'Replacement')
        self.assertIsNone(session._creation_templates)

    async def test_cached_templates_then_partial_notice_transfers_through_real06_loop(self):
        class ReachedZone(Exception):
            pass
        reader, writer = MemoryReader(), MemoryWriter()
        manager = transport.Connection(reader, writer, 29, 'manager', lambda *a: None)
        client = transport.GameClient(lambda *a: None, lambda *a: None, lambda *a: None)
        client.characters = [row()]
        client.connections.append(manager)
        self.clients.append(client)
        choice = asyncio.get_running_loop().create_future()
        async def select(rows):
            return await choice
        async def authenticate():
            return manager, b'FAKE', b'fake-user'
        async def open_zone(*args):
            raise ReachedZone()
        client.character_selector = select
        client._authenticate_manager = authenticate
        client._open = open_zone
        run = self.spawn(client._connect())
        await self.until(lambda: client._selection_templates is not None)
        waiter = await self.request(client, writer)
        self.feed(manager, reader, BODY)
        await waiter
        reader.body_started.clear()
        encoded = frame(NOTICE, 9, manager.mix)
        reader.feed_data(encoded[:3])
        await self.until(reader.body_started.is_set)
        choice.set_result({'slot': 0, 'name': 'Synthetic'})
        await self.until(lambda: len(writer.writes) == 2)
        reader.feed_data(encoded[3:])
        self.feed(manager, reader, b'\x06\0' + bytes(4) + struct.pack('<HB', 20167, 29) + b'TEST')
        with self.assertRaises(ReachedZone):
            await asyncio.wait_for(run, 1)
        self.assertEqual(reader.maximum, 1)
        self.assertEqual(reader.active, 0)
        self.assertIsNone(client._selection_templates)

    async def test_cancelling_owner_during_send_reaps_all_owned_tasks(self):
        before = asyncio.all_tasks()
        client, manager, reader, writer, choice, run, session = await self.lobby(bridge=True)
        guard = {key: session.character_selection[key] for key in ('epoch', 'selection_id')}
        writer.gate.clear()
        waiter = self.spawn(StandaloneBridge.api_post(session, '/api/characters/templates', guard))
        await self.until(lambda: len(writer.writes) == 1)
        load = session._creation_template_task
        run.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await run
        with self.assertRaises(asyncio.CancelledError):
            await waiter
        await self.until(lambda: load.done())
        self.assertIsNone(session._creation_template_task)
        self.assertIsNone(session.character_selection)
        self.assertIsNone(client._selection_templates)
        self.assertEqual(reader.active, 0)
        self.assertEqual(asyncio.all_tasks() - before, set())

    async def test_multiple_http_waiters_and_simultaneous_select_remain_serialized(self):
        client, manager, reader, writer, choice, run, session = await self.lobby(bridge=True)
        guard = {key: session.character_selection[key] for key in ('epoch', 'selection_id')}
        selection = dict(guard, slot=0, name='Synthetic')
        waiters = [self.spawn(StandaloneBridge.api_post(session, '/api/characters/templates', guard)) for _ in range(3)]
        await self.until(lambda: len(writer.writes) == 1)
        with self.assertRaises(ValueError):
            await session.select_character(selection)
        waiters[0].cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiters[0]
        self.feed(manager, reader, BODY)
        first, second = await asyncio.wait_for(asyncio.gather(*waiters[1:]), 1)
        first['templates'][0]['str'] = 999
        self.assertEqual(second['templates'][0]['str'], 4)
        await session.select_character(selection)
        with self.assertRaises(ValueError):
            await session.select_character(selection)
        with self.assertRaises(ValueError):
            await StandaloneBridge.api_post(session, '/api/characters/templates', guard)
        chosen, pending, notices = await asyncio.wait_for(run, 1)
        if pending is not None:
            self.tasks.append(pending)
        self.assertEqual(chosen['name'], 'Synthetic')
        self.assertEqual(len(writer.writes), 1)


if __name__ == '__main__':
    unittest.main()
