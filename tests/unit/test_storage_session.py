"""Offline real codec/state/session + GameClient guard, synthetic zone only."""
import _paths
import asyncio
from copy import deepcopy
import struct
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import settings
from client import GameClient, ProtocolError
from storage_session import StorageSession


def catalog(item=42, count=7):
    return b'\xf8\x09\x00\x14\x00\x14\x01' + struct.pack('<BHHI', 2, item, count, 99)


def detail(slot=2, item=42, count=7, mode=8):
    return bytes((0xf8, 5, mode, slot)) + struct.pack('<HHBBIBB', item, count, 3, 4, 900, 5, 6)


class FakeConnection:
    def __init__(self):
        self.sent, self.aborts = [], 0
        self.lock = asyncio.Lock()
        self.before = self.after = None
        self.writer = SimpleNamespace(transport=SimpleNamespace(abort=self.abort))

    def abort(self):
        self.aborts += 1

    async def send(self, payload, wrapped, guard):
        async with self.lock:
            if self.before:
                await self.before()
            if not guard():
                raise ProtocolError('Synthetic stale send')
            self.sent.append(payload)
            if self.after:
                await self.after()


def client():
    value = GameClient.__new__(GameClient)
    value._closed = False
    value.zone = FakeConnection()
    return value


class Host(StorageSession):
    def __init__(self):
        self.epoch, self.entry_generation, self.skill_rx_seq = 4, 3, 10
        self.client = client()
        self.world = {'map': '057', 'entities': {
            '5:7': {'id': 7, 'kind': 5, 'resource': 123, 'cell': [30, 30]}},
            'inventory': {'untouched': True}}
        self.phase, self.ready = 'online', True
        self.request_lock = asyncio.Lock()
        self.motion_proof, self.motion_attack_tainted = True, False
        self.width = self.height = 64
        self.flags = bytearray(64 * 64)
        self.latest = {0: {'cell': [28, 30], 'target': [28, 30]}}
        self.busy = False
        self.events, self.timers, self.observations = [], [], []
        self.init_storage_session()
        self.reset_storage_entry()

    def _storage_policy(self, resource, mapid):
        return resource == 123 and mapid == '057'

    def check_storage_shared_idle(self):
        if self.busy:
            raise ValueError('Another action is pending')

    def observe_storage_operation(self, event):
        self.observations.append((event, self.storage_session_view()))
        return None

    def emit(self, kind, **data):
        self.events.append({'kind': kind, **data})

    def set_phase(self, phase, **data):
        self.phase, self.ready = phase, phase == 'online'
        if not self.ready:
            self.entry_generation += 1
            self.invalidate_storage_phase()

    def task(self, coroutine):
        self.timers.append(coroutine)

    def cleanup(self):
        for timer in self.timers:
            timer.close()

    def body(self, request_id='read', **extra):
        return dict(epoch=self.epoch, request_id=request_id, npc_key='5:7', expected_resource=123, **extra)

    async def read(self, request_id='read', action='open'):
        return await self.storage_action('/api/storage/' + action, self.body(request_id))

    async def close(self, session_id=None):
        return await self.storage_action('/api/storage/close',
            dict(epoch=self.epoch, session_id=session_id or self.storage_session_id))

    def detail_body(self, request_id='detail'):
        return dict(epoch=self.epoch, request_id=request_id,
            session_id=self.storage_session_id, generation=self.storage_generation,
            revision=self.storage_state.revision, slot=2, expected={'item': 42, 'count': 7})

    async def detail(self, obj=None):
        return await self.storage_action('/api/storage/detail', obj or self.detail_body())

    def receive(self, body):
        self.skill_rx_seq += 1
        self.observe_storage(body, 123)


class StorageSessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.runtime = TemporaryDirectory(prefix='t465-')
        self.addCleanup(self.runtime.cleanup)
        self.runtime_patch = patch.object(settings, 'RUNTIME', Path(self.runtime.name))
        self.runtime_patch.start()
        self.addCleanup(self.runtime_patch.stop)

    def host(self):
        host = Host()
        self.addCleanup(host.cleanup)
        return host

    async def opened(self):
        h = self.host()
        await h.read()
        h.receive(catalog())
        return h

    async def expire(self, h):
        async def immediate(seconds):
            self.assertEqual(seconds, 3)
        with patch('storage_session.asyncio.sleep', immediate):
            await h.timers.pop(0)

    async def test_open_detail_quote_and_refresh_use_exact_packets_and_actual_data(self):
        h = await self.opened()
        world = deepcopy(h.world)
        self.assertEqual(h.storage_state.item_details, {})
        self.assertEqual(h.storage_state.catalog['items']['2'], {'slot': 2, 'item': 42, 'count': 7})
        await h.detail()
        h.receive(detail())
        self.assertEqual(h.storage_state.detailed_item(2)['duration'], 900)
        sid, generation, state = h.storage_session_id, h.storage_generation, h.storage_state
        await h.read('quote', 'quote')
        h.receive(b'\xf8\x02\x01' + struct.pack('<I', 20000))
        self.assertEqual(h.storage_quote, {'request_id': 'quote', 'current_state': 1, 'price': 20000})
        self.assertIs(h.storage_state, state)
        self.assertEqual((h.storage_session_id, h.storage_generation), (sid, generation))
        self.assertEqual(h.client.zone.sent, [b'\xf7\x07\x08', b'\xf7\x07\x04\x03\x02\x07\x00', b'\xf7\x07\x01\x00'])
        self.assertEqual(h.world, world)
        await h.read('refresh')
        self.assertEqual(h.storage_generation, generation + 1)
        self.assertIsNone(h.storage_quote)
        self.assertFalse(h.storage_state.complete)
        h.receive(catalog())
        self.assertEqual(h.storage_state.item_details, {})

    async def test_standalone_quote_and_cancel_never_purchase(self):
        h = self.host()
        await h.read('quote', 'quote')
        h.receive(b'\xf8\x02\x00' + struct.pack('<I', 1000))
        self.assertFalse(h.storage_state.complete)
        await h.close()
        self.assertIsNone(h.storage_quote)
        self.assertTrue(h.storage_closed)
        self.assertEqual(h.client.zone.sent, [b'\xf7\x07\x01\x00'])

    async def test_close_pending_late_reply_stays_closed_and_lock_retained(self):
        for action in ('open', 'quote', 'detail'):
            h = await self.opened() if action == 'detail' else self.host()
            if action == 'detail':
                await h.detail()
            else:
                await h.read(action=action)
            await h.close()
            with self.assertRaises(ValueError):
                h.check_storage_idle()
            with self.assertRaises(ValueError):
                await h.read('new')
            h.receive(catalog() if action == 'open' else detail() if action == 'detail'
                      else b'\xf8\x02\x00\xe8\x03\x00\x00')
            h.check_storage_idle()
            self.assertTrue(h.storage_closed)
            self.assertFalse(h.storage_state.complete)
            self.assertIsNone(h.storage_quote)
            self.assertEqual(h.events[-1]['result']['status'], 'closed')
            while h.timers:
                await self.expire(h)
            self.assertEqual(h.client.zone.aborts, 0)

    async def test_forced_close_visible_to_hook_and_does_not_reopen(self):
        h = self.host()
        await h.read()
        h.receive(b'\xf8\x0c')
        self.assertTrue(h.observations[-1][1]['closed'])
        self.assertIsNone(h.storage_pending)
        self.assertEqual(h.storage_requests['read']['result']['status'], 'closed')
        h.receive(catalog())
        self.assertTrue(h.storage_uncertain)
        self.assertFalse(h.storage_state.complete)

    async def test_cache_exact_intent_and_never_evict_256_ids(self):
        h = self.host()
        for n in range(256):
            await h.read(str(n))
            h.receive(catalog())
        self.assertEqual(len(h.storage_requests), 256)
        with self.assertRaises(ValueError):
            await h.read('overflow')
        await h.close()
        h.world['entities'].clear()
        h.busy = True
        self.assertEqual((await h.read('0'))['status'], 'received')
        self.assertTrue(h.storage_closed)
        for action, obj in [('quote', h.body('0')), ('open', {**h.body('0'), 'expected_resource': 124})]:
            with self.assertRaises(ValueError):
                await h.storage_action('/api/storage/' + action, obj)
        self.assertEqual(len(h.client.zone.sent), 256)

    async def test_shapes_revision_summary_and_empty_slot_reject_without_send(self):
        h = await self.opened()
        bad = [None, {}, {**h.body(), 'epoch': True}, {**h.body(), 'npc_key': '5:64'},
               {**h.body(), 'npc_key': '5:07'}, {**h.body(), 'request_id': ''},
               {**h.body(), 'expected_resource': True}, {**h.body(), 'confirm': 1}]
        for obj in bad:
            with self.assertRaises(ValueError):
                await h.storage_action('/api/storage/open', obj)
        body = h.detail_body()
        for change in ({'revision': 0}, {'generation': True}, {'slot': 3}, {'slot': 60},
                       {'expected': {'item': 42, 'count': 6}}, {'expected': {'item': 42, 'count': True}},
                       {'session_id': 'old'}, {'extra': 1}):
            with self.assertRaises(ValueError):
                await h.detail({**body, **change})
        with self.assertRaises(ValueError):
            await h.close('old')
        with self.assertRaises(ValueError):
            await h.storage_action('/api/storage/purchase', h.body())
        self.assertEqual(len(h.client.zone.sent), 1)

    async def test_wrong_kind_slot_count_revision_and_unknown_packets_recover(self):
        for response in (catalog(), detail(slot=3), detail(count=8), b'\xf8\x05\x02',
                         b'\xf8\x02\x00\x00\x00\x00\x00', b'\xf8\xff'):
            h = await self.opened()
            await h.detail()
            if response == b'\xf8\xff':
                with self.assertRaises(ValueError):
                    h.receive(response)
            else:
                h.receive(response)
            self.assertTrue(h.storage_uncertain)
            self.assertEqual(h.client.zone.aborts, 1)
            self.assertEqual(h.storage_requests['detail']['result']['status'], 'unconfirmed')
        h = await self.opened()
        await h.detail()
        h.storage_state.revision += 1
        h.receive(detail())
        self.assertTrue(h.storage_uncertain)

    async def test_rx_barrier_excludes_old_packets_and_advances_at_actual_write(self):
        h = self.host()
        async def before():
            h.skill_rx_seq = 50
        h.client.zone.before = before
        await h.read()
        self.assertEqual(h.storage_pending['rx_barrier'], 50)
        h.observe_storage(catalog(), 1)
        h.observe_storage(b'\xf8\xff', 1)
        self.assertIsNotNone(h.storage_pending)
        self.assertEqual(h.observations, [])
        h.receive(catalog())
        self.assertTrue(h.storage_state.complete)

    async def test_guard_rechecks_npc_range_phase_policy_shared_lock_and_detail(self):
        mutations = [lambda h: h.world['entities'].clear(),
            lambda h: h.world['entities']['5:7'].update(resource=124),
            lambda h: h.world['entities']['5:7'].update(id=8),
            lambda h: h.world['entities']['5:7'].update(kind=True),
            lambda h: h.world.update(map='058'), lambda h: setattr(h, 'busy', True),
            lambda h: setattr(h, 'ready', False), lambda h: setattr(h, 'phase', 'offline'),
            lambda h: setattr(h, 'motion_proof', False),
            lambda h: setattr(h, 'motion_attack_tainted', True),
            lambda h: h.latest[0].update(target=[10, 10]),
            lambda h: h.flags.__setitem__(28 * 64 + 30, 1)]
        for mutate in mutations:
            h = self.host()
            async def before():
                mutate(h)
            h.client.zone.before = before
            self.assertEqual((await h.read())['status'], 'unconfirmed')
            self.assertEqual(h.client.zone.sent, [])
        h = await self.opened()
        async def change_revision():
            h.storage_state.revision += 1
        h.client.zone.before = change_revision
        self.assertEqual((await h.detail())['status'], 'unconfirmed')
        self.assertEqual(len(h.client.zone.sent), 1)

    async def test_npc_replacement_on_receive_and_removal(self):
        h = self.host()
        await h.read()
        h.world['entities']['5:7']['resource'] = 124
        h.receive(catalog())
        self.assertTrue(h.storage_uncertain)
        for pending in (False, True):
            h = self.host() if pending else await self.opened()
            if pending:
                await h.read()
            h.invalidate_storage_npc('5:8')
            self.assertFalse(h.storage_closed)
            h.invalidate_storage_npc('5:7')
            self.assertTrue(h.storage_closed)
            self.assertEqual(h.client.zone.aborts, int(pending))

    async def test_timeout_and_send_failure_no_resend_and_received_wins(self):
        for error in (OSError(), ProtocolError(), TimeoutError(), asyncio.CancelledError()):
            for receives in (False, True):
                h = self.host()
                async def after():
                    if receives:
                        h.receive(catalog())
                    raise error
                h.client.zone.after = after
                if isinstance(error, asyncio.CancelledError):
                    with self.assertRaises(asyncio.CancelledError):
                        await h.read()
                else:
                    result = await h.read()
                    self.assertEqual(result['status'], 'received' if receives else 'unconfirmed')
                self.assertEqual(h.client.zone.aborts, int(not receives))
                self.assertEqual(len(h.client.zone.sent), 1)
        h = self.host()
        await h.read()
        await self.expire(h)
        self.assertTrue(h.storage_uncertain)
        self.assertEqual((await h.read())['status'], 'unconfirmed')
        self.assertEqual(len(h.client.zone.sent), 1)

    async def test_actual_send_timeout_and_task_cancel(self):
        for cancel in (False, True):
            h = self.host()
            entered = asyncio.Event()
            async def suspend():
                entered.set()
                await asyncio.Event().wait()
            h.client.zone.after = suspend
            real_wait = asyncio.wait_for
            async def short(coro, timeout):
                self.assertEqual(timeout, 3)
                return await real_wait(coro, 0.002)
            if cancel:
                task = asyncio.create_task(h.read())
                await entered.wait()
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            else:
                with patch('storage_session.asyncio.wait_for', short):
                    self.assertEqual((await h.read())['status'], 'unconfirmed')
            self.assertFalse(h.request_lock.locked())
            self.assertEqual(h.client.zone.aborts, 1)

    async def test_old_context_timers_and_replies_cannot_mutate_new_owner(self):
        for dimension in ('epoch', 'client', 'world', 'zone', 'entry_generation', 'reset'):
            h = self.host()
            await h.read()
            old_zone = h.client.zone
            if dimension == 'epoch':
                h.epoch += 1
            elif dimension == 'client':
                h.client = client()
            elif dimension == 'world':
                h.world = deepcopy(h.world)
            elif dimension == 'zone':
                h.client.zone = FakeConnection()
            elif dimension == 'entry_generation':
                h.entry_generation += 1
            else:
                h.reset_storage_entry()
            before = h.storage_session_view()
            if dimension != 'reset':
                h.receive(catalog())
            await self.expire(h)
            self.assertEqual(h.storage_session_view(), before)
            self.assertEqual(old_zone.aborts, 0)
            self.assertEqual(h.client.zone.aborts, 0)
        h = await self.opened()
        await h.read('new')
        await self.expire(h)  # Old successful open timer.
        self.assertEqual(h.storage_pending['request_id'], 'new')
        self.assertEqual(h.client.zone.aborts, 0)

    async def test_phase_reset_clears_read_cache_and_new_window_blocks_old_close(self):
        h = await self.opened()
        await h.read('new')
        with self.assertRaises(ValueError):
            await h.close('read')
        h.set_phase('offline')
        self.assertEqual(h.storage_requests['new']['result']['status'], 'unconfirmed')
        h.receive(catalog())
        h.ready, h.phase = True, 'online'
        h.reset_storage_entry()
        self.assertEqual(h.storage_requests, {})
        self.assertIsNone(h.storage_state)
        await h.read()
        self.assertEqual(len(h.client.zone.sent), 3)

    async def test_asset_delta_updates_state_before_hook_and_mode7_is_preserved(self):
        h = await self.opened()
        h.receive(detail(mode=1, count=8))
        event, view = h.observations[-1]
        self.assertEqual(view['state']['catalog']['items']['2']['count'], 8)
        self.assertEqual(event['kind'], 'item_update')
        h.receive(b'\xf8\x05\x07\x02')
        event, view = h.observations[-1]
        self.assertEqual(event['mode'], 7)
        self.assertEqual(view['state']['catalog']['items'], {})
        self.assertFalse(h.storage_uncertain)
        h.receive(detail())  # Unsolicited detail cannot certify a read.
        self.assertTrue(h.storage_uncertain)

    async def test_views_inputs_and_result_are_deeply_isolated(self):
        h = self.host()
        result = await h.read()
        result['status'] = 'corrupt'
        h.events[-1]['state']['pending']['resource'] = 1
        self.assertEqual(h.storage_pending['resource'], 123)
        self.assertEqual((await h.read())['status'], 'pending')
        h.receive(catalog())
        obj = h.detail_body()
        await h.detail(obj)
        obj['expected']['count'] = 999
        h.receive(detail())
        view = h.storage_session_view()
        view['state']['item_details']['2']['item'] = 999
        self.assertEqual(h.storage_state.detailed_item(2)['item'], 42)

    async def test_queued_real_send_lock_rechecks_and_stale_completions_are_isolated(self):
        h = self.host()
        zone = h.client.zone
        await zone.lock.acquire()
        task = asyncio.create_task(h.read())
        while h.storage_pending is None:
            await asyncio.sleep(0)
        h.world['entities']['5:7']['cell'] = [60, 60]
        zone.lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(zone.sent, [])
        for dimension in ('epoch', 'client', 'world', 'zone', 'entry_generation', 'reset'):
            for fail in (False, True):
                h = self.host()
                zone = h.client.zone
                async def switch():
                    if dimension == 'epoch':
                        h.epoch += 1
                    elif dimension == 'client':
                        h.client = client()
                    elif dimension == 'world':
                        h.world = deepcopy(h.world)
                    elif dimension == 'zone':
                        h.client.zone = FakeConnection()
                    elif dimension == 'entry_generation':
                        h.entry_generation += 1
                    else:
                        h.reset_storage_entry()
                    if fail:
                        raise OSError('old sender')
                zone.after = switch
                with self.assertRaises(ValueError):
                    await h.read()
                self.assertEqual(zone.aborts, 0)
                self.assertEqual(h.client.zone.aborts, 0)
                self.assertFalse(h.storage_uncertain)

    async def test_default_hooks_fail_closed(self):
        h = self.host()
        h._storage_policy = StorageSession._storage_policy.__get__(h)
        with self.assertRaises(ValueError):
            await h.read()
        h._storage_policy = Host._storage_policy.__get__(h)
        h.check_storage_shared_idle = StorageSession.check_storage_shared_idle.__get__(h)
        with self.assertRaises(NotImplementedError):
            await h.read()
        self.assertEqual(h.client.zone.sent, [])


if __name__ == '__main__':
    unittest.main()
