"""Offline ownership/race tests; no HTTP, sockets, config or original resources."""
import _paths
import asyncio
from copy import deepcopy
import unittest
from unittest.mock import patch

from character_creation_session import CharacterCreationSession
from character_selection_session import CharacterSelectionSession
from character_name_policy import _validate_ascii_name
from manager_creation_command import ManagerCreationCommand


def rows():
    return [dict(slot=0, name='Existing0', type=1, level=12,
                 stats=[11, 22, 33], status=0, status_time=0, pets=[])]


def templates():
    return [dict(type=i, str=11+i, dex=21+i, aim=31+i, luck=41+i,
                 points=10+i) for i in range(4)]


class Client:
    def __init__(self):
        self.command = None
        self.intent = None
        self.guard = None

    def queue_selection_creation(self, intent, *, on_change, guard):
        if self.command is not None or not guard():
            raise ValueError('Manager unavailable')
        state = intent.public()
        self.intent = intent
        self.guard = guard
        self.command = ManagerCreationCommand(state['epoch'], state['selection_id'],
                                              on_change=on_change)
        self.command.queue(intent, state['epoch'], state['selection_id'])
        return self.command

    def send(self):
        if not self.guard():
            raise ValueError('write guard')
        state = self.intent.public()
        self.command.mark_sending(self.intent, state['epoch'], state['selection_id'])

    def result(self, code):
        state = self.intent.public()
        return self.command.accept_result(bytes([5, code]), self.intent,
                                          state['epoch'], state['selection_id'])

    def listed(self):
        state = self.intent.public()
        return self.command.accept_list(rows() + [dict(rows()[0], slot=1,
            type=0, name='AbC123')], self.intent, state['epoch'], state['selection_id'])


class Bridge(CharacterCreationSession, CharacterSelectionSession):
    def __init__(self):
        self.client = Client()
        self.epoch = 7
        self.phase = 'characters'
        self.desired = True
        self.request_lock = asyncio.Lock()
        self.events = []
        self.init_character_selection()
        self.init_character_creation('/synthetic/fixed-policy.json')

    def emit(self, kind, **data):
        self.events.append(dict(type=kind, **data))

    def set_phase(self, phase):
        self.phase = phase

    def invalidate_character_selection(self):
        self.invalidate_character_creation()
        super().invalidate_character_selection()


class CreationSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.b = Bridge()
        self.clients = [self.b.client]
        self.tasks = []
        # Explicit synthetic seam: production policy remains independently tested.
        self.policy = object()
        self.load = patch('character_creation_session.load_policy', return_value=self.policy).start()
        patch('character_creation_intent.validate_creation_name',
              side_effect=lambda name, policy: _validate_ascii_name(name, (b'Blocked',))).start()
        self.addCleanup(patch.stopall)
        await self.lobby()

    async def asyncTearDown(self):
        for client in self.clients:
            if client.command is not None:
                client.command.close()
        for task in self.tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)

    async def lobby(self, new_client=False):
        self.b.invalidate_character_selection()
        if new_client:
            self.b.client = Client()
            self.clients.append(self.b.client)
            self.b.epoch += 1
        task = asyncio.create_task(self.b.choose_character(self.b.client, rows()))
        self.tasks.append(task)
        await asyncio.sleep(0)
        self.b._creation_templates = dict(status='ready', templates=templates())
        self.b._publish_character_selection(self.b._character_selection_context, 'waiting')

    def body(self, **changes):
        return dict(epoch=self.b.epoch, selection_id=self.b.character_selection['selection_id'],
                    slot=1, type=0, head=8569, attributes=dict(str=12, dex=23, aim=34, luck=45),
                    name='AbC123', request_id='unique-id', **changes)

    async def queued(self, body=None):
        task = asyncio.create_task(self.b.create_character(self.body() if body is None else body))
        self.tasks.append(task)
        await asyncio.sleep(0)
        return task

    async def test_queue_publish_send_reject_and_snapshot_isolation(self):
        task = await self.queued()
        b = self.b
        self.load.assert_called_once_with('/synthetic/fixed-policy.json')
        self.assertEqual(b.creation_operation['phase'], 'queued')
        self.assertTrue(b.creation_blocks_selection(b._character_selection_context))
        self.assertEqual(len(b.client.command.payload), 27)
        event = deepcopy(b.events[-1])
        b.client.send()
        self.assertEqual(event['selection']['creation_operation']['phase'], 'queued')
        b.client.result(1)
        result = await task
        self.assertEqual(result['status'], 'name_taken')
        self.assertFalse(b.creation_blocks_selection(b._character_selection_context))
        result['status'] = 'changed'
        self.assertEqual(b.creation_operation['status'], 'name_taken')
        with self.assertRaises(ValueError):
            await b.create_character(dict(self.body(), request_id='another'))

    async def test_http_cancel_keeps_command_and_later_event(self):
        task = await self.queued()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(self.b.client.command.pending)
        self.b.client.send()
        self.b.client.result(2)
        await asyncio.sleep(0)
        self.assertEqual(self.b.creation_operation['status'], 'slot_occupied')
        self.assertFalse(self.b.client.command.pending)

    async def test_duplicate_id_survives_new_login_even_known_rejection(self):
        task = await self.queued()
        self.b.client.send()
        self.b.client.result(1)
        await task
        await self.lobby(new_client=True)
        with self.assertRaises(ValueError):
            await self.b.create_character(self.body())
        self.assertIsNone(self.b.client.command)

    async def test_old_identity_and_false_booleans_never_queue(self):
        for key in ('epoch', 'selection_id', 'slot', 'type', 'head'):
            for value in (False, True, -1):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    await self.b.create_character(dict(self.body(), **{key: value}))
        for obj in (None, {}, [], dict(self.body(), epoch=999),
                    dict(self.body(), selection_id=999), dict(self.body(), extra=1),
                    dict(self.body(), attributes=dict(str=False, dex=23, aim=34, luck=45))):
            with self.assertRaises(ValueError):
                await self.b.create_character(obj)
        self.assertIsNone(self.b.client.command)
        self.assertEqual(self.b._creation_request_ids, set())

    async def test_policy_and_blocked_name_reject_before_queue(self):
        self.load.side_effect = ValueError('bad fingerprint')
        with self.assertRaises(ValueError):
            await self.b.create_character(self.body())
        self.load.side_effect = None
        with self.assertRaises(ValueError):
            await self.b.create_character(dict(self.body(), name='Blocked'))
        self.assertIsNone(self.b.client.command)
        self.assertIsNone(self.b.creation_operation)

    async def test_template_must_be_current_ready_and_guard_rechecks_snapshot(self):
        for state in (None, dict(status='loading'), dict(status='unavailable')):
            self.b._creation_templates = state
            with self.assertRaises(ValueError):
                await self.b.create_character(self.body())
        self.b._creation_templates = dict(status='ready', templates=templates())
        await self.queued()
        self.b._creation_templates['templates'][0]['str'] += 1
        self.assertFalse(self.b.client.guard())
        with self.assertRaises(ValueError):
            self.b.client.send()
        self.assertFalse(self.b.client.command.sent)

    async def test_old_callback_does_not_change_new_context(self):
        old_http = await self.queued()
        old_client = self.b.client
        old_client.send()
        await self.lobby(new_client=True)
        before = deepcopy((self.b.character_selection, self.b.events, self.b.creation_previous))
        old_client.result(1)
        with self.assertRaises(ValueError):
            await old_http
        self.assertEqual((self.b.character_selection, self.b.events, self.b.creation_previous), before)
        self.assertIsNone(self.b.creation_operation)
        self.assertFalse(old_client.guard())

    async def test_await_completion_then_replacement_rejects_old_http(self):
        task = await self.queued()
        client = self.b.client
        client.send()
        async with self.b.request_lock:
            client.result(0)
            client.listed()
            await self.lobby()
        with self.assertRaises(ValueError):
            await task
        self.assertIsNone(self.b.creation_previous)
        self.assertIsNone(self.b.creation_operation)
        self.assertEqual(self.b.character_selection['selection_id'], 2)
        self.assertFalse(self.b.creation_blocks_selection(self.b._character_selection_context))

    async def test_prepared_cancel_does_not_lock_unknown_but_consumes_id(self):
        task = await self.queued()
        client = self.b.client
        await self.lobby(new_client=True)
        client.command.close()
        with self.assertRaises(ValueError):
            await task
        self.assertIsNone(self.b.creation_previous)
        with self.assertRaises(ValueError):
            await self.b.create_character(self.body())
        task2 = await self.queued(dict(self.body(), request_id='new-id'))
        self.b.client.command.close()
        self.assertEqual((await task2)['status'], 'cancelled')

    async def test_pending_unknown_survives_logout_login_and_allows_existing_choice(self):
        await self.queued()
        self.b.client.send()
        self.b.desired = False
        self.b.epoch += 1
        self.b.invalidate_character_selection()
        self.assertEqual(self.b.creation_previous['status'], 'unconfirmed')
        self.b.desired = True
        await self.lobby(new_client=True)
        with self.assertRaises(ValueError):
            await self.b.create_character(dict(self.body(), request_id='new-id'))
        self.assertFalse(self.b.creation_blocks_selection(self.b._character_selection_context))
        result = await self.b.select_character(dict(epoch=self.b.epoch,
            selection_id=self.b.character_selection['selection_id'], slot=0, name='Existing0'))
        self.assertTrue(result['selected'])

    async def test_created_without_new_list_remains_unknown_after_close(self):
        task = await self.queued()
        self.b.client.send()
        self.b.client.result(0)
        self.assertTrue(self.b.creation_blocks_selection(self.b._character_selection_context))
        self.b.client.command.close()
        self.assertEqual((await task)['status'], 'created_unverified')
        previous = deepcopy(self.b.creation_previous)
        self.assertFalse(previous['listed'])
        await self.lobby(new_client=True)
        self.assertEqual(self.b.creation_previous, previous)
        with self.assertRaises(ValueError):
            await self.b.create_character(dict(self.body(), request_id='new-id'))

    async def test_unknown_timeout_latches_and_does_not_cancel_selection_future(self):
        task = await self.queued()
        self.b.client.send()
        self.b.client.command.timeout()
        with self.assertRaises(TimeoutError):
            await task
        self.assertEqual(self.b.creation_previous['status'], 'unconfirmed')
        self.assertFalse(self.b._character_selection_future.done())
        self.assertTrue(self.b.creation_blocks_selection(self.b._character_selection_context))

    async def test_shared_lock_revalidates_changed_owner(self):
        body = self.body()
        async with self.b.request_lock:
            task = await self.queued(body)
            self.b.client = Client()
            self.clients.append(self.b.client)
        with self.assertRaises(ValueError):
            await task
        self.assertIsNone(self.b.client.command)

    async def test_known_rejection_not_downgraded_on_invalidation(self):
        task = await self.queued()
        self.b.client.send()
        self.b.client.result(2)
        await task
        self.b.invalidate_character_selection()
        self.assertIsNone(self.b.creation_previous)
        self.assertEqual(self.b.client.command.public()['status'], 'slot_occupied')


if __name__ == '__main__':
    unittest.main()
