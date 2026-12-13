"""Offline mock writer, real GameClient/Connection guard, no account or socket."""
import _paths
import asyncio
from copy import deepcopy
import unittest
from unittest.mock import patch

from chat import MAX_MESSAGES, MAX_REQUESTS
from chat_session import ChatSession
from client import Connection, GameClient, ProtocolError


class Writer:
    def __init__(self):
        self.frames = []
        self.drain_hook = None

    def write(self, frame):
        self.frames.append(frame)

    async def drain(self):
        if self.drain_hook:
            await self.drain_hook()


class Client(GameClient):
    def __init__(self):
        # Do not instantiate settings, account lookup or a network connection.
        self._closed = False
        self.writer = Writer()
        self.zone = Connection(None, self.writer, 0, 'zone', lambda *a: None)
        self.attempts = []
        self.entered = asyncio.Event()

    async def send_guarded(self, payload, guard):
        self.attempts.append(payload)
        self.entered.set()
        await super().send_guarded(payload, guard)


class Owner(ChatSession):
    def __init__(self):
        self.epoch = 7
        self.entry_generation = 3
        self.client = Client()
        self.world = {'player': {'name': 'Owner'}}
        self.ready = False
        self.phase = 'entering'
        self.request_lock = asyncio.Lock()
        self.events = []
        self.init_chat_session()

    def emit(self, kind, **data):
        self.events.append({'type': kind, 'epoch': self.epoch, **data})

    def online(self):
        self.reset_chat_entry()
        self.phase = 'online'
        self.ready = True

    def replace(self):
        self.invalidate_chat_context()
        self.epoch += 1
        self.entry_generation += 1
        self.world = {'player': {'name': 'NewOwner'}}
        self.client = Client()
        self.online()


class ChatSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.b = Owner()
        self.b.online()
        self.obj = dict(epoch=7, request_id='chat-1', recipient='Player2', text='hello')

    async def submit(self, **changes):
        return await self.b.whisper_chat(self.obj | changes)

    async def queued(self):
        client = self.b.client
        await client.zone.lock.acquire()
        task = asyncio.create_task(self.submit())
        await client.entered.wait()
        return client.zone.lock, task

    def test_init_closed_reset_new_entry_and_snapshot_detached(self):
        fresh = Owner()
        self.assertFalse(fresh.chat_snapshot()['active'])
        self.assertFalse(fresh.observe_chat(b'\x7eSender\0hello\0'))
        fresh.online()
        self.assertTrue(fresh.chat_snapshot()['active'])
        self.assertEqual(fresh.chat_snapshot()['messages'], [])
        view = fresh.chat_snapshot()
        view['messages'].append({'text': 'corruption'})
        self.assertEqual(fresh.chat_snapshot()['messages'], [])
        self.assertEqual(fresh.events[-1]['chat'], fresh.chat_snapshot())

    async def test_send_exact_payload_once_never_acknowledged(self):
        result = await self.submit()
        self.assertEqual(self.b.client.attempts, [b'\x7ePlayer2\0hello\0'])
        self.assertEqual(len(self.b.client.writer.frames), 1)
        self.assertEqual(result['message']['status'], 'sent_unconfirmed')
        self.assertEqual(result['chat'], self.b.chat_snapshot())
        self.assertEqual([e['chat']['messages'][-1]['status'] for e in self.b.events[1:]],
                         ['sending', 'sent_unconfirmed'])
        result['message']['text'] = 'mutated'
        result['chat']['messages'].clear()
        self.assertEqual(self.b.chat_snapshot()['messages'][-1]['text'], 'hello')

    async def test_duplicate_and_concurrent_id_send_once(self):
        first, second = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(first, second)
        self.assertEqual(await self.submit(), first)
        self.assertEqual(len(self.b.client.writer.frames), 1)

    async def test_chinese_duplicate_and_separate_owner_journals(self):
        peer, observer = Owner(), Owner()
        peer.online()
        observer.online()
        untouched = deepcopy((observer.chat_snapshot(), observer.events))
        line = '你好，朋友！'
        first, second = await asyncio.gather(self.submit(text=line), self.submit(text=line))
        self.assertEqual(first, second)
        self.assertEqual(first['message']['status'], 'sent_unconfirmed')
        self.assertEqual(self.b.client.attempts, [b'\x7ePlayer2\0'+line.encode('gbk')+b'\0'])
        self.assertEqual(len(self.b.client.writer.frames), 1)
        with self.assertRaises(ValueError):
            await self.submit(text='其他内容')
        self.assertEqual(peer.chat_snapshot()['messages'], [])
        self.assertTrue(peer.observe_chat(b'\x7eOwner\0'+line.encode('gbk')+b'\0'))
        self.assertEqual(peer.chat_snapshot()['messages'][0]['text'], line)
        self.assertEqual(first['message']['status'], 'sent_unconfirmed')
        self.assertEqual((observer.chat_snapshot(), observer.events), untouched)

    async def test_same_id_different_content_rejected(self):
        await self.submit()
        for changes in ({'text': 'different'}, {'recipient': 'Other'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                await self.submit(**changes)
        self.assertEqual(len(self.b.client.writer.frames), 1)

    async def test_entry_guard_prevents_stale_post_and_replay_after_new_66(self):
        generation = self.b.chat_snapshot()['entry_generation']
        tagged = dict(entry_generation=generation, text='你好')
        self.assertEqual(await self.submit(**tagged), await self.submit(**tagged))
        self.b.entry_generation += 1
        self.assertEqual(self.b.chat_snapshot()['messages'], [])
        self.b.reset_chat_entry()
        for value in (generation, None, False, -1, 2**53, str(generation+1), generation+1.0):
            with self.subTest(value=value), self.assertRaises(ValueError):
                await self.submit(entry_generation=value, text='你好')
        self.assertEqual(self.b.chat_snapshot()['request_count'], 0)
        self.assertEqual(len(self.b.client.writer.frames), 1)
        result = await self.submit(entry_generation=generation+1, text='再见')
        self.assertEqual(result['chat']['entry_generation'], generation+1)
        self.assertEqual(len(self.b.client.writer.frames), 2)

    async def test_schema_types_limits_extra_fields_and_encoding(self):
        bad = [None, [], {}, self.obj | {'extra': 1}]
        bad += [self.obj | {field: value} for field, values in (
            ('epoch', [True, -1, 2**53, 6, '7', 7.0]),
            ('request_id', [None, True, '', 'x y', 'x'*129, '编号']),
            ('recipient', [None, '', 'x'*13, 'a b', '甲', 'A\0B', 'A\n']),
            ('text', [None, True, '', ' '*4, 'x'*128, '\x7f', '正'*64, 'hi\0x', '🙂']))
            for value in values]
        for obj in bad:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                await self.b.whisper_chat(obj)
        self.assertEqual(self.b.client.attempts, [])
        self.assertEqual(self.b.chat_snapshot()['request_count'], 0)

    async def test_no_recipient_allowlist_or_economic_busy_gate(self):
        # Arbitrary valid recipient is product support, not agent permission to
        # send to non-owned real players. Every transport here is an offline fake.
        self.b.inventory_intent = self.b.pending = object()
        self.b.world.update(combat={'target': 'busy'}, pickup_pending={'busy': True})
        self.b.check_shop_idle = lambda: self.fail('Chat must not use economic gate')
        result = await self.submit(recipient='AnyPlayer')
        self.assertEqual(result['message']['status'], 'sent_unconfirmed')

    async def test_not_ready_or_nononline_rejected_before_reservation(self):
        for ready, phase in ((False, 'online'), (True, 'entering'), (1, 'online')):
            self.b.ready, self.b.phase = ready, phase
            with self.assertRaises(ValueError):
                await self.submit()
        self.assertEqual(self.b.chat_snapshot()['request_count'], 0)

    async def test_full_snapshot_receive_and_target_failure_not_send_result(self):
        await self.submit()
        await self.submit(request_id='chat-2')
        self.assertTrue(self.b.observe_chat(b'\x7ePlayer2\0hello back\0'))
        self.assertTrue(self.b.observe_chat(b'\x7fPlayer2\0'))
        rows = self.b.chat_snapshot()['messages']
        self.assertEqual([r['status'] for r in rows],
                         ['sent_unconfirmed', 'sent_unconfirmed', 'received', 'rejected'])
        self.assertIsNone(rows[-1]['request_id'])
        self.assertEqual(rows[-1]['reason'], 'server_whisper_failed')
        self.assertEqual(self.b.events[-1]['chat']['messages'], rows)
        self.assertEqual(len((await self.submit())['chat']['messages']), 4)

    async def test_f3_never_acknowledges_or_projects_chat(self):
        await self.submit()
        before = deepcopy((self.b.chat_snapshot(), self.b.events))
        self.assertFalse(self.b.observe_chat(b'\xf3\x06'))
        self.assertEqual((self.b.chat_snapshot(), self.b.events), before)

    async def test_invalid_decode_diagnostic_metadata_only_no_reconnect(self):
        await self.submit()
        before = self.b.chat_snapshot()
        for body in (b'\x7eSecret\0\xff\0', b'\x7fSecret', b'\x7eA\0secret\0tail'):
            self.assertFalse(self.b.observe_chat(body))
            self.assertEqual(self.b.events[-1], dict(type='chat_diagnostic', epoch=7,
                reason='invalid_chat_packet', opcode=body[0], bytes=len(body)))
            self.assertEqual(self.b.chat_snapshot(), before)
        self.assertTrue(self.b.ready)
        self.assertEqual(self.b.phase, 'online')

    async def test_actual_write_guard_rechecks_every_context_coordinate(self):
        changes = {'epoch': lambda b: setattr(b, 'epoch', b.epoch+1),
                   'client': lambda b: setattr(b, 'client', Client()),
                   'world': lambda b: setattr(b, 'world', deepcopy(b.world)),
                   'zone': lambda b: setattr(b.client, 'zone', object()),
                   'generation': lambda b: setattr(b, 'entry_generation', b.entry_generation+1),
                   'ready': lambda b: setattr(b, 'ready', False),
                   'phase': lambda b: setattr(b, 'phase', 'reconnecting')}
        for name, change in changes.items():
            with self.subTest(coordinate=name):
                self.b = Owner()
                self.b.online()
                client = self.b.client
                lock, task = await self.queued()
                change(self.b)
                before = deepcopy(self.b.world)
                lock.release()
                self.assertEqual((await task)['message']['status'], 'unconfirmed')
                self.assertEqual(client.writer.frames, [])
                self.assertEqual(self.b.world, before)

    async def test_queued_request_lock_cannot_attach_to_replacement_same_epoch(self):
        await self.b.request_lock.acquire()
        task = asyncio.create_task(self.submit())
        await asyncio.sleep(0)
        self.b.entry_generation += 1
        self.b.reset_chat_entry()
        before = deepcopy(self.b.events)
        self.b.request_lock.release()
        with self.assertRaises(ValueError):
            await task
        self.assertEqual(self.b.client.writer.frames, [])
        self.assertEqual(self.b.events, before)

    async def test_reset_during_queued_write_does_not_touch_new_journal(self):
        old = self.b.client
        lock, task = await self.queued()
        self.b.replace()
        self.b.observe_chat(b'\x7eNewSender\0new text\0')
        before = deepcopy((self.b.chat_snapshot(), self.b.events))
        lock.release()
        result = await task
        self.assertEqual(result['message']['status'], 'unconfirmed')
        self.assertTrue(result['message']['prior_session'])
        self.assertFalse(result['chat']['active'])
        self.assertEqual(result['chat']['messages'], [])
        self.assertNotIn('new text', repr(result))
        self.assertNotIn('hello', repr(result))
        self.assertEqual((self.b.chat_snapshot(), self.b.events), before)
        self.assertEqual(old.writer.frames, [])

    async def test_old_send_completion_or_failure_cannot_publish_new_context(self):
        for failure in (False, True):
            with self.subTest(failure=failure):
                self.b = Owner()
                self.b.online()
                old = self.b.client
                captured = []
                async def replace():
                    self.b.replace()
                    captured.append(deepcopy((self.b.chat_snapshot(), self.b.events)))
                    if failure:
                        raise OSError('private transport details')
                old.writer.drain_hook = replace
                result = await self.submit()
                self.assertEqual(result['message']['status'], 'unconfirmed')
                self.assertTrue(result['message']['prior_session'])
                self.assertEqual((self.b.chat_snapshot(), self.b.events), captured[0])
                self.assertEqual(len(old.writer.frames), 1)

    async def test_old_receive_context_rejected_after_reset(self):
        context = self.b.chat_context
        self.b.reset_chat_entry()
        before = deepcopy((self.b.chat_snapshot(), self.b.events))
        self.assertFalse(self.b.observe_chat(b'\x7eSender\0old\0', context))
        self.assertFalse(self.b.observe_chat(b'\x7fSender\0', context))
        self.assertEqual((self.b.chat_snapshot(), self.b.events), before)

    async def test_nononline_invalidation_latches_until_new66(self):
        await self.submit()
        self.b.invalidate_chat_context()
        self.b.invalidate_chat_context()
        self.b.ready = True
        self.b.phase = 'online'
        before = deepcopy((self.b.chat_snapshot(), self.b.events))
        self.assertFalse(self.b.observe_chat(b'\x7eSender\0old\0'))
        with self.assertRaises(ValueError):
            await self.submit()
        self.assertEqual((self.b.chat_snapshot(), self.b.events), before)
        self.assertFalse(before[0]['active'])
        self.assertEqual(before[0]['messages'], [])
        self.assertTrue(self.b.chat_state.request('chat-1')['prior_session'])
        self.assertNotIn('hello', repr(self.b.events[-1]))
        self.b.epoch += 1
        self.assertEqual(self.b.chat_snapshot()['epoch'], self.b.epoch)
        self.assertEqual(self.b.chat_snapshot()['messages'], [])
        self.b.reset_chat_entry()
        self.assertEqual(self.b.chat_snapshot()['request_count'], 0)
        self.assertEqual(len(self.b.client.writer.frames), 1)  # no replay

    async def test_invalidate_after_coordinate_replaced_never_emits_stale_epoch(self):
        await self.submit()
        self.b.epoch += 1
        before = deepcopy(self.b.events)
        self.b.invalidate_chat_context()
        self.assertEqual(self.b.events, before)
        self.assertFalse(self.b.chat_snapshot()['active'])

    async def test_send_errors_are_unknown_without_retry_or_recovery(self):
        for error in (OSError('secret'), ProtocolError('secret'), TimeoutError('secret')):
            self.b = Owner()
            self.b.online()
            async def fail():
                raise error
            self.b.client.writer.drain_hook = fail
            result = await self.submit()
            self.assertEqual(result['message']['status'], 'unconfirmed')
            self.assertEqual(await self.submit(), result)
            self.assertEqual(len(self.b.client.writer.frames), 1)
            self.assertTrue(self.b.ready)
            self.assertEqual(self.b.phase, 'online')
            self.assertNotIn('secret', repr(self.b.events))

    async def test_timeout_is_bounded_and_id_stays_reserved(self):
        async def block():
            await asyncio.Event().wait()
        self.b.client.writer.drain_hook = block
        with patch('chat_session.SEND_TIMEOUT', .01):
            result = await self.submit()
        self.assertEqual(result['message']['status'], 'unconfirmed')
        self.assertEqual(await self.submit(), result)
        self.assertEqual(len(self.b.client.writer.frames), 1)
        self.assertEqual(self.b.phase, 'online')

    async def test_cancel_marks_unknown_reraises_and_does_not_resend(self):
        draining = asyncio.Event()
        async def block():
            draining.set()
            await asyncio.Event().wait()
        self.b.client.writer.drain_hook = block
        task = asyncio.create_task(self.submit())
        await draining.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual((await self.submit())['message']['status'], 'unconfirmed')
        self.assertEqual(len(self.b.client.writer.frames), 1)

    async def test_unknown_programming_error_preserves_reservation_and_propagates(self):
        async def fail():
            raise RuntimeError('synthetic defect')
        self.b.client.writer.drain_hook = fail
        with self.assertRaises(RuntimeError):
            await self.submit()
        self.assertEqual((await self.submit())['message']['status'], 'unconfirmed')
        self.assertEqual(len(self.b.client.writer.frames), 1)

    async def test_request_limit_and_evicted_id_still_never_resends(self):
        for i in range(MAX_REQUESTS):
            await self.submit(request_id=f'id-{i}')
        snapshot = self.b.chat_snapshot()
        self.assertEqual(snapshot['request_count'], MAX_REQUESTS)
        self.assertEqual(len(snapshot['messages']), MAX_MESSAGES)
        with self.assertRaises(ValueError):
            await self.submit(request_id='overflow')
        result = await self.submit(request_id='id-0')
        self.assertEqual(result['message']['request_id'], 'id-0')
        self.assertEqual(len(self.b.client.writer.frames), MAX_REQUESTS)
        self.assertTrue(self.b.observe_chat(b'\x7eSender\0still receive\0'))
        self.assertEqual(len(self.b.events[-1]['chat']['messages']), MAX_MESSAGES)

    async def test_receive_during_drain_remains_independent(self):
        async def reply():
            self.b.observe_chat(b'\x7fPlayer2\0')
            self.b.observe_chat(b'\x7ePlayer2\0a separate message\0')
        self.b.client.writer.drain_hook = reply
        result = await self.submit()
        self.assertEqual(result['message']['status'], 'sent_unconfirmed')
        self.assertEqual([row['status'] for row in result['chat']['messages']],
                         ['sent_unconfirmed', 'rejected', 'received'])

    def test_reset_rejects_missing_context(self):
        for field, value in (('epoch', True), ('entry_generation', -1), ('entry_generation', 2**53),
                             ('client', None), ('world', None)):
            with self.subTest(field=field), patch.object(self.b, field, value):
                with self.assertRaises(ValueError):
                    self.b.reset_chat_entry()


if __name__ == '__main__':
    unittest.main()
