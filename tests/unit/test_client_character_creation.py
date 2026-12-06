"""T180 offline reader/transport review; synthetic identity and validator seam.

Exercises the real Connection framing over memory streams. No account, policy
asset, sockets, HTTP server, SQL, or original resource is accessed.
"""
import _paths
import asyncio
import copy
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import client as transport
from character_creation_draft import CharacterCreationDraft
from character_creation_intent import CharacterCreationIntent
from entry import characters
from protocol import crypt, frame
from test_selection_templates_review import MemoryReader, MemoryWriter, NOTICE


def character_list(*identities):
    body = bytes([2, len(identities)])
    for slot, name, kind in identities:
        body += bytes([slot]) + name.encode('ascii') + b'\0'
        body += struct.pack('<BH3HBIB', kind, 1, 4, 5, 6, 0, 0, 0)
    return body


BODY = b'\x03\x04' + b''.join(struct.pack('<B5H', kind, 4, 4, 4, 4, 5) + b'XY'
                                 for kind in range(4))
OLD_LIST = character_list((0, 'Synthetic', 3))
FRESH_LIST = character_list((0, 'Synthetic', 3), (1, 'Probe1707', 0))


class ClientCharacterCreationTests(unittest.IsolatedAsyncioTestCase):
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
        for _ in range(150):
            if predicate():
                return
            await asyncio.sleep(0)
        self.fail('In-memory reader did not settle within 150 loop turns')

    def feed(self, lobby, body):
        lobby.reader.feed_data(frame(body, 7, lobby.manager.mix))

    def writes(self, lobby):
        bodies = [crypt(data[3:], data[2], lobby.manager.mix)
                  for data in lobby.writer.writes]
        for body in bodies:
            self.assertTrue(body.startswith(lobby.manager.envelope))
        return [body[len(lobby.manager.envelope):] for body in bodies]

    async def lobby(self):
        reader, writer = MemoryReader(), MemoryWriter()
        manager = transport.Connection(reader, writer, 29, 'manager', lambda *a: None)
        manager.envelope = b'FAKE\0'
        client = transport.GameClient(lambda *a: None, lambda *a: None, lambda *a: None)
        client.connections.append(manager)
        client.characters = characters(OLD_LIST)
        lobby = SimpleNamespace(client=client, manager=manager, reader=reader,
                                writer=writer, choices=[], shown=[], events=[], current=True)
        async def selector(rows):
            lobby.shown.append(copy.deepcopy(rows))
            future = asyncio.get_running_loop().create_future()
            lobby.choices.append(future)
            return await future
        client.character_selector = selector
        self.clients.append(client)
        lobby.run = self.spawn(client._select_on_manager(manager))
        await self.until(lambda: lobby.choices and reader.active)
        waiter = self.spawn(client.selection_templates())
        await self.until(lambda: len(writer.writes) == 1)
        self.feed(lobby, BODY)
        await asyncio.wait_for(waiter, 1)
        return lobby

    def intent(self, lobby):
        draft = CharacterCreationDraft(8, 9, 1, lobby.client.characters,
                                       lobby.client._selection_templates.result)
        draft.allocate('str', 5)
        # Deliberately explicit seam: this is not production policy validation.
        with patch('character_creation_intent.validate_creation_name',
                   side_effect=lambda name, policy: name.encode('ascii')):
            return CharacterCreationIntent('t180-request', draft, 'Probe1707', object())

    def queue(self, lobby, callback=None):
        intent = self.intent(lobby)
        command = lobby.client.queue_selection_creation(
            intent, on_change=callback or lobby.events.append,
            guard=lambda: lobby.current)
        lobby.intent, lobby.command = intent, command
        return self.spawn(command.wait(intent, 8, 9))

    async def sending(self, lobby, callback=None):
        waiter = self.queue(lobby, callback)
        await self.until(lambda: len(lobby.writer.writes) == 2)
        self.assertEqual(self.writes(lobby), [b'\x03', lobby.intent.payload])
        return waiter

    def assert_clean(self, lobby):
        self.assertEqual(lobby.reader.active, 0)
        self.assertEqual(lobby.reader.maximum, 1)
        self.assertIsNone(lobby.client._selection_templates)
        self.assertIsNone(lobby.client._selection_create_wake)
        self.assertTrue(all(future.done() for future in lobby.choices))
        self.assertFalse(lobby.command.pending)
        self.assertFalse(lobby.command.active)

    async def failed(self, lobby, errors=(transport.ProtocolError, ValueError)):
        with self.assertRaises(errors):
            await asyncio.wait_for(lobby.run, 1)
        self.assert_clean(lobby)

    async def test_success_sends_one_05_then_02_and_replaces_selector_after_complete_frame(self):
        lobby = await self.lobby()
        waiter = await self.sending(lobby)
        self.feed(lobby, b'\x05\0')
        await self.until(lambda: len(lobby.writer.writes) == 3)
        self.assertEqual(self.writes(lobby)[-1], b'\x02')
        self.assertFalse(waiter.done())
        self.assertEqual(lobby.client.characters, characters(OLD_LIST))
        self.assertEqual(len(lobby.choices), 1)
        encoded = frame(FRESH_LIST, 8, lobby.manager.mix)
        lobby.reader.feed_data(encoded[:-1])
        for _ in range(10):
            await asyncio.sleep(0)
        self.assertFalse(waiter.done())
        self.assertEqual(len(lobby.choices), 1)
        lobby.reader.feed_data(encoded[-1:])
        result = await asyncio.wait_for(waiter, 1)
        await self.until(lambda: len(lobby.choices) == 2)
        self.assertTrue(lobby.choices[0].cancelled())
        self.assertEqual(lobby.shown[1], characters(FRESH_LIST))
        self.assertEqual(result['status'], 'created_unverified')
        self.assertTrue(result['listed'])
        self.assertNotIn('saved', result)
        with self.assertRaises(transport.ProtocolError):
            lobby.client.queue_selection_creation(lobby.intent, on_change=None, guard=lambda: True)
        lobby.choices[1].set_result({'slot': 1, 'name': 'Probe1707'})
        chosen, pending, notices = await asyncio.wait_for(lobby.run, 1)
        if pending is not None:
            self.tasks.append(pending)
            pending.cancel()
            await asyncio.gather(pending, return_exceptions=True)
        self.assertEqual((chosen['slot'], chosen['name'], notices), (1, 'Probe1707', 0))
        self.assertEqual([body[0] for body in self.writes(lobby)], [3, 5, 2])
        self.assert_clean(lobby)

    async def test_known_refusals_never_send_02_or_allow_second_intent(self):
        for code, status in ((1, 'name_taken'), (2, 'slot_occupied')):
            with self.subTest(code=code):
                lobby = await self.lobby()
                waiter = await self.sending(lobby)
                self.feed(lobby, bytes([5, code]))
                result = await asyncio.wait_for(waiter, 1)
                self.assertEqual(result['status'], status)
                self.assertFalse(result['listed'])
                for intent in (lobby.intent, self.intent(lobby)):
                    with self.assertRaises(transport.ProtocolError):
                        lobby.client.queue_selection_creation(intent, on_change=None, guard=lambda: True)
                self.assertEqual(len(lobby.choices), 1)
                self.assertEqual([body[0] for body in self.writes(lobby)], [3, 5])
                await lobby.client.close()
                await self.failed(lobby)

    async def test_cancelled_http_style_waiter_does_not_cancel_reader_or_retry(self):
        lobby = await self.lobby()
        waiter = await self.sending(lobby)
        waiter.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiter
        self.assertTrue(lobby.command.pending)
        second = self.spawn(lobby.command.wait(lobby.intent, 8, 9))
        self.feed(lobby, b'\x05\0')
        await self.until(lambda: len(lobby.writer.writes) == 3)
        self.feed(lobby, FRESH_LIST)
        self.assertTrue((await asyncio.wait_for(second, 1))['listed'])
        self.assertEqual([body[0] for body in self.writes(lobby)], [3, 5, 2])
        self.assertEqual(lobby.reader.maximum, 1)

    async def test_stale_guard_while_waiting_write_lock_prevents_begin_and_05(self):
        lobby = await self.lobby()
        await lobby.manager.lock.acquire()
        waiter = self.queue(lobby)
        await self.until(lambda: bool(lobby.manager.lock._waiters))
        lobby.current = False
        lobby.manager.lock.release()
        await self.failed(lobby)
        self.assertEqual((await waiter)['status'], 'cancelled')
        self.assertEqual(lobby.intent.public()['status'], 'prepared')
        self.assertEqual(self.writes(lobby), [b'\x03'])

    async def test_stale_guard_while_02_waits_write_lock_prevents_list_request(self):
        lobby = await self.lobby()
        waiter = await self.sending(lobby)
        await lobby.manager.lock.acquire()
        self.feed(lobby, b'\x05\0')
        await self.until(lambda: bool(lobby.manager.lock._waiters))
        lobby.current = False
        lobby.manager.lock.release()
        await self.failed(lobby)
        result = await waiter
        self.assertEqual(result['status'], 'created_unverified')
        self.assertFalse(result['listed'])
        self.assertEqual([body[0] for body in self.writes(lobby)], [3, 5])

    async def test_close_interrupts_blocked_05_drain_and_settles_unconfirmed(self):
        lobby = await self.lobby()
        lobby.writer.gate.clear()
        waiter = await self.sending(lobby)
        await lobby.client.close()
        await self.failed(lobby)
        self.assertEqual((await waiter)['status'], 'unconfirmed')
        self.assertTrue(lobby.writer.closed)
        self.assertEqual([body[0] for body in self.writes(lobby)], [3, 5])

    async def test_owner_cancel_cleans_pending_read_and_latches_no_retry(self):
        lobby = await self.lobby()
        waiter = await self.sending(lobby)
        lobby.run.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await lobby.run
        self.assertEqual((await waiter)['status'], 'unconfirmed')
        self.assert_clean(lobby)

    async def test_send_and_response_timeouts_cleanup_without_retry(self):
        for stage in ('send', 'result', 'list'):
            with self.subTest(stage=stage), patch.object(transport, 'SELECTION_CREATION_TIMEOUT_SECONDS', .02):
                lobby = await self.lobby()
                if stage == 'send':
                    lobby.writer.gate.clear()
                waiter = await self.sending(lobby)
                if stage == 'list':
                    self.feed(lobby, b'\x05\0')
                    await self.until(lambda: len(lobby.writer.writes) == 3)
                await self.failed(lobby, (transport.ProtocolError, TimeoutError))
                if stage == 'send':
                    self.assertEqual((await waiter)['status'], 'unconfirmed')
                else:
                    with self.assertRaises(TimeoutError):
                        await waiter
                self.assertEqual(lobby.command.public()['status'],
                                 'created_unverified' if stage == 'list' else 'unconfirmed')
                self.assertEqual([body[0] for body in self.writes(lobby)],
                                 [3, 5, 2] if stage == 'list' else [3, 5])

    async def test_unknown_malformed_05_and_out_of_order_02_04_fail_closed(self):
        for body in (b'\x05\x03', b'\x05', b'\x05\0\0', FRESH_LIST, b'\x04\0'):
            with self.subTest(body=body):
                lobby = await self.lobby()
                waiter = await self.sending(lobby)
                self.feed(lobby, body)
                await self.failed(lobby)
                await asyncio.gather(waiter, return_exceptions=True)
                self.assertEqual(lobby.command.public()['status'], 'unconfirmed')
                self.assertEqual([item[0] for item in self.writes(lobby)], [3, 5])

    async def test_fresh_02_must_match_intent_and_validate_entire_packet(self):
        bad_lists = (OLD_LIST, b'\x02\0', FRESH_LIST + b'x', FRESH_LIST[:-1],
                     character_list((1, 'Probe1707', 0), (3, 'BadTail', 0)),
                     character_list((1, 'Probe1707', 0), (1, 'Duplicate', 0)),
                     character_list((1, 'WrongName', 0)),
                     character_list((1, 'Probe1707', 1)))
        for body in bad_lists:
            with self.subTest(body=body):
                lobby = await self.lobby()
                waiter = await self.sending(lobby)
                self.feed(lobby, b'\x05\0')
                await self.until(lambda: len(lobby.writer.writes) == 3)
                self.feed(lobby, body)
                await self.failed(lobby)
                await asyncio.gather(waiter, return_exceptions=True)
                self.assertEqual(lobby.client.characters, characters(OLD_LIST))
                self.assertEqual(len(lobby.choices), 1)
                self.assertEqual(lobby.command.public()['status'], 'created_unverified')
                self.assertFalse(lobby.command.public()['listed'])

    async def test_partial_notice_survives_queue_result_and_reader_handoff(self):
        lobby = await self.lobby()
        lobby.reader.body_started.clear()
        encoded = frame(NOTICE, 9, lobby.manager.mix)
        lobby.reader.feed_data(encoded[:3])
        await self.until(lobby.reader.body_started.is_set)
        waiter = await self.sending(lobby)
        lobby.reader.feed_data(encoded[3:])
        self.feed(lobby, b'\x05\x01')
        await waiter
        lobby.reader.body_started.clear()
        lobby.reader.feed_data(encoded[:3])
        await self.until(lobby.reader.body_started.is_set)
        lobby.choices[0].set_result({'slot': 0, 'name': 'Synthetic'})
        chosen, pending, notices = await asyncio.wait_for(lobby.run, 1)
        self.assertEqual((chosen['slot'], notices), (0, 1))
        self.assertIsNotNone(pending)
        self.tasks.append(pending)
        self.assertFalse(pending.done())
        lobby.reader.feed_data(encoded[3:])
        self.assertEqual((await asyncio.wait_for(pending, 1))[0], NOTICE)
        self.assertEqual(lobby.reader.maximum, 1)
        self.assert_clean(lobby)

    async def test_notice_budget_is_shared_across_creation_stages(self):
        lobby = await self.lobby()
        for _ in range(32):
            self.feed(lobby, NOTICE)
        waiter = await self.sending(lobby)
        self.feed(lobby, b'\x05\0')
        await self.until(lambda: len(lobby.writer.writes) == 3)
        for _ in range(33):
            self.feed(lobby, NOTICE)
        await self.failed(lobby)
        self.assertEqual((await waiter)['status'], 'created_unverified')
        self.assertFalse(lobby.command.public()['listed'])

    async def test_choice_finishes_while_05_waits_write_lock_prevents_send(self):
        lobby = await self.lobby()
        await lobby.manager.lock.acquire()
        waiter = self.queue(lobby)
        await self.until(lambda: bool(lobby.manager.lock._waiters))
        lobby.choices[0].set_result({'slot': 0, 'name': 'Synthetic'})
        await self.until(lambda: lobby.choices[0].done())
        # Let the selector task observe its now-completed future before unlock.
        await asyncio.sleep(0)
        lobby.manager.lock.release()
        await self.failed(lobby)
        self.assertEqual((await waiter)['status'], 'cancelled')
        self.assertEqual(self.writes(lobby), [b'\x03'])

    async def test_close_interrupts_blocked_02_drain_without_listing(self):
        lobby = await self.lobby()
        waiter = await self.sending(lobby)
        # The 05 drain must finish before blocking the following 02 drain.
        await self.until(lambda: not lobby.manager.lock.locked())
        lobby.writer.gate.clear()
        self.feed(lobby, b'\x05\0')
        await self.until(lambda: len(lobby.writer.writes) == 3)
        await lobby.client.close()
        await self.failed(lobby)
        result = await waiter
        self.assertEqual(result['status'], 'created_unverified')
        self.assertFalse(result['listed'])
        self.assertEqual([body[0] for body in self.writes(lobby)], [3, 5, 2])

    async def test_partial_05_survives_waiter_cancellation(self):
        lobby = await self.lobby()
        waiter = await self.sending(lobby)
        lobby.reader.body_started.clear()
        encoded = frame(b'\x05\0', 9, lobby.manager.mix)
        lobby.reader.feed_data(encoded[:3])
        await self.until(lobby.reader.body_started.is_set)
        waiter.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiter
        self.assertEqual(lobby.reader.active, 1)
        lobby.reader.feed_data(encoded[3:])
        await self.until(lambda: len(lobby.writer.writes) == 3)
        self.feed(lobby, FRESH_LIST)
        result = await asyncio.wait_for(lobby.command.wait(lobby.intent, 8, 9), 1)
        self.assertTrue(result['listed'])
        self.assertEqual(lobby.reader.maximum, 1)

    async def test_completed_list_callback_is_marked_refreshing_before_old_choice_finishes(self):
        lobby = await self.lobby()
        refreshing = []
        def callback(state):
            if state['phase'] == 'completed' and state['listed']:
                refreshing.append(lobby.client._selection_refreshing)
                # Force the stale selector runnable during accept_list publication.
                lobby.choices[0].set_result({'slot': 0, 'name': 'Synthetic'})
        waiter = await self.sending(lobby, callback)
        self.feed(lobby, b'\x05\0')
        await self.until(lambda: len(lobby.writer.writes) == 3)
        self.feed(lobby, FRESH_LIST)
        await waiter
        await self.until(lambda: len(lobby.choices) == 2)
        self.assertEqual(refreshing, [True])
        self.assertFalse(lobby.run.done())
        self.assertFalse(lobby.client._selection_refreshing)
        self.assertEqual(lobby.shown[1], characters(FRESH_LIST))

    async def test_duplicate_05_after_rejection_cannot_reopen_or_request_list(self):
        lobby = await self.lobby()
        waiter = await self.sending(lobby)
        self.feed(lobby, b'\x05\x01')
        self.assertEqual((await waiter)['status'], 'name_taken')
        self.feed(lobby, b'\x05\0')
        await self.failed(lobby)
        self.assertEqual(lobby.command.public()['status'], 'name_taken')
        self.assertEqual([body[0] for body in self.writes(lobby)], [3, 5])

    async def test_close_callback_error_still_cleans_all_owned_tasks(self):
        for error_type in (RuntimeError, asyncio.CancelledError):
            with self.subTest(error=error_type):
                lobby = await self.lobby()
                def callback(state):
                    if state['phase'] == 'closed':
                        raise error_type('synthetic close callback failure')
                waiter = await self.sending(lobby, callback)
                await lobby.client.close()
                await self.failed(lobby, (error_type,))
                with self.assertRaises(error_type):
                    await waiter
                self.assertEqual([body[0] for body in self.writes(lobby)], [3, 5])


if __name__ == '__main__':
    unittest.main()
