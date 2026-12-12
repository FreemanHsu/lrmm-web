"""Synthetic packets and an isolated mixin harness; no game/network/cache I/O."""
import _paths
import asyncio
from copy import deepcopy
from types import SimpleNamespace
import struct
import unittest
from unittest.mock import patch

from dialogs import DialogSession
from shop_catalog_session import ShopCatalogSession
from shop_session import ShopSession


def catalog(npc=7, items=()):
    return bytes((0x9c, npc, 0, 137, len(items))) + b''.join(
        struct.pack('<BII', *row) for row in items)


class FakeClient:
    def __init__(self):
        self.sent = []
        self.aborts = 0
        self.hook = None
        self.zone = SimpleNamespace(writer=SimpleNamespace(
            transport=SimpleNamespace(abort=self.abort)))

    def abort(self):
        self.aborts += 1

    async def send_guarded(self, body, guard):
        if not guard():raise ValueError('Stale synthetic shop send')
        await self.send(body)

    async def send(self, body):
        self.sent.append(body)
        if self.hook:
            await self.hook()


class Harness(ShopSession):
    def __init__(self):
        self.epoch = 4
        self.client = FakeClient()
        self.world = {'map': '057', 'entities': {
            '5:7': {'id': 7, 'kind': 5, 'resource': 90, 'cell': [30, 30]}},
            'player': {'hp': 10, 'max_hp': 20, 'status': 0},
            'combat': {'target': None}, 'pickup_pending': {},
            'npc_block_centers': [[30, 30]], 'inventory': {'unchanged': True}}
        self.ready = True
        self.phase = 'online'
        self.pending = self.inventory_intent = self.skill_intent = None
        self.dialog_session = DialogSession()
        self.request_lock = asyncio.Lock()
        self.motion_proof = True
        self.motion_attack_tainted = False
        self.width = self.height = 64
        self.flags = bytearray(64 * 64)
        self.latest = {0: {'cell': [28, 30], 'target': [28, 30]}}
        self.events = []
        self.timers = []
        self.init_shop_session()
        self.reset_shop_entry()

    def emit(self, kind, **data):
        # Do not copy here: the implementation must isolate its own outputs.
        self.events.append({'type': kind, **data})

    def check_skill_idle(self):
        if self.skill_intent is not None:
            raise ValueError('skill pending')

    def set_phase(self, phase, **data):
        self.phase = phase
        if phase != 'online':
            self.ready = False
            self.invalidate_shop_phase()

    def task(self, coroutine):
        self.timers.append(coroutine)

    def cleanup(self):
        for timer in self.timers:
            timer.close()

    def request(self, request_id='read', **extra):
        return {'epoch': self.epoch, 'request_id': request_id,
                'npc_key': '5:7', 'expected_resource': 90, **extra}

    async def open(self, request_id='read', **extra):
        return await self.shop_action('/api/shop/open', self.request(request_id, **extra))

    async def close(self, request_id='read'):
        return await self.shop_action('/api/shop/close', {
            'epoch': self.epoch, 'request_id': request_id})


class ShopTransportTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        harness = Harness()
        self.addCleanup(harness.cleanup)
        return harness

    async def expire(self, h):
        async def immediate(seconds):
            self.assertEqual(seconds, 3)
        with patch('shop_session.asyncio.sleep', immediate):
            await h.timers.pop(0)

    async def test_supply_catalog_is_bound_to_live_resource_and_map(self):
        for resource, zone in ((58, '059'), (60, '063')):
            h = self.make()
            h.world['entities']['5:7']['resource'] = resource
            with self.assertRaises(ValueError):
                await h.open(expected_resource=resource)
            h.world['map'] = zone
            with self.assertRaises(ValueError):
                await h.open()
            self.assertFalse(h.client.sent)
            await h.open(expected_resource=resource)
            self.assertEqual(len(h.client.sent), 1)
            self.assertIsNone(h.shop_session.view()['catalog'])
            h.observe_shop_catalog(catalog(items=[(2, 806, 112)]), 100)
            result = h.shop_session.view()['catalog']
            self.assertEqual((result['npc'], result['resource']), (7, resource))
            self.assertEqual(result['items'][0]['base_price'], 112)

    async def test_empty_and_multi_catalog_are_complete_raw_snapshots(self):
        for rows in ((), ((255, 0xffffffff, 0xf0000000), (2, 93, 0))):
            h = self.make()
            before = deepcopy(h.world)
            async def observe():
                self.assertEqual(h.shop_session.pending['request_id'], 'read')
                self.assertEqual(h.events[-1]['result']['status'], 'pending')
                self.assertTrue(h.request_lock.locked())
                h.observe_shop_catalog(catalog(items=rows), 100)
            h.client.hook = observe
            result = await h.open()
            self.assertEqual(result['status'], 'received')
            self.assertEqual(h.client.sent, [b'\x9b\x07\x00'])
            self.assertEqual(h.world, before)
            view = h.shop_session.view()['catalog']
            self.assertEqual(view['tax_ratio'], 137)
            self.assertEqual(view['items'], [dict(slot=i, kind=k, resource=r, base_price=p)
                                           for i, (k, r, p) in enumerate(rows)])
            self.assertEqual(h.timers, [])

    async def test_close_pending_retains_lock_and_late_reply_stays_hidden(self):
        h = self.make()
        await h.open()
        await h.close()
        with self.assertRaises(ValueError):
            h.check_shop_idle()
        with self.assertRaises(ValueError):
            await h.open('other')
        h.observe_shop_catalog(catalog(), 1)
        h.check_shop_idle()
        self.assertIsNone(h.shop_session.catalog)
        self.assertEqual(h.shop_session.requests['read']['status'], 'closed')
        await self.expire(h)
        self.assertEqual(h.client.aborts, 0)
        self.assertEqual(h.client.sent, [b'\x9b\x07\x00'])

    async def test_cache_is_before_visibility_range_and_other_locks_and_never_revives(self):
        h = self.make()
        await h.open()
        h.observe_shop_catalog(catalog(), 1)
        await h.close()
        h.world['entities'].clear()
        h.motion_proof = False
        h.skill_intent = object()
        self.assertEqual((await h.open())['status'], 'received')
        self.assertIsNone(h.shop_session.catalog)
        self.assertEqual(len(h.client.sent), 1)
        for change in ({'npc_key': '5:8'}, {'expected_resource': 91}):
            with self.assertRaises(ValueError):
                await h.open(**change)

    async def test_old_close_cannot_hide_new_catalog(self):
        h = self.make()
        await h.open()
        h.observe_shop_catalog(catalog(), 1)
        await h.open('new')
        h.observe_shop_catalog(catalog(items=((2, 1, 2),)), 2)
        before = h.shop_session.view()
        with self.assertRaises(ValueError):
            await h.close()
        self.assertEqual(h.shop_session.view(), before)

    async def test_old_request_timer_cannot_expire_new_pending_in_same_context(self):
        h = self.make()
        await h.open()
        h.observe_shop_catalog(catalog(), 1)
        await h.open('new')
        before = h.shop_session.view()
        await self.expire(h)
        self.assertEqual(h.shop_session.view(), before)
        self.assertEqual(h.client.aborts, 0)
        await self.expire(h)
        self.assertEqual(h.shop_session.requests['new']['status'], 'unconfirmed')
        self.assertEqual(h.client.aborts, 1)

    async def test_strict_http_shapes_ids_epochs_and_targets(self):
        h = self.make()
        invalid = [None, [], {}, h.request(epoch=True), h.request(epoch=3),
                   h.request(request_id='汉字'), h.request(request_id=''),
                   h.request(request_id='a' * 81), h.request(request_id=True),
                   h.request(expected_resource=True), h.request(expected_resource=0),
                   h.request(expected_resource=65536), h.request(npc_key='5:64'),
                   h.request(npc_key='5:-1'), h.request(npc_key='5:07'),
                   h.request(npc_key=7), h.request(npc_key='3:7'),
                   h.request(mode=0), h.request(quantity=1)]
        for obj in invalid:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                await h.shop_action('/api/shop/open', obj)
        for obj in (h.request(), {'epoch': 4, 'request_id': True},
                    {'epoch': True, 'request_id': 'read'}):
            with self.assertRaises(ValueError):
                await h.shop_action('/api/shop/close', obj)
        with self.assertRaises(ValueError):
            await h.shop_action('/api/shop/buy', h.request())
        self.assertEqual(h.client.sent, [])
        self.assertEqual(h.shop_session.requests, {})

    async def test_all_shared_locks_and_entry_health_policy_identity_guards(self):
        changes = [lambda h: setattr(h, 'ready', False),
                   lambda h: setattr(h, 'pending', {}),
                   lambda h: setattr(h, 'inventory_intent', object()),
                   lambda h: setattr(h, 'skill_intent', object()),
                   lambda h: h.world['combat'].update(target='4:1'),
                   lambda h: h.world['pickup_pending'].update(a={}),
                   lambda h: setattr(h.dialog_session, 'pending', {}),
                   lambda h: setattr(h.dialog_session, 'uncertain', True),
                   lambda h: h.world.update(map='058'),
                   lambda h: h.world['entities'].clear(),
                   lambda h: h.world['entities']['5:7'].update(kind=True),
                   lambda h: h.world['entities']['5:7'].update(id=8),
                   lambda h: h.world['entities']['5:7'].update(resource=91)]
        for field, value in [('hp', 0), ('hp', True), ('hp', None), ('hp', 21),
                             ('max_hp', None), ('status', 1)]:
            changes.append(lambda h, f=field, v=value: h.world['player'].update({f: v}))
        for mutate in changes:
            h = self.make()
            mutate(h)
            with self.assertRaises(ValueError):
                await h.open()
            self.assertEqual(h.client.sent, [])
        h = self.make()
        h.world['entities']['5:7']['resource'] = 91
        with self.assertRaises(ValueError):
            await h.open(expected_resource=91)

    async def test_authoritative_range_and_attack_taint_use_flags_and_both_endpoints(self):
        for mutate in (lambda h: setattr(h, 'motion_proof', False),
                       lambda h: setattr(h, 'motion_attack_tainted', True),
                       lambda h: h.latest.clear(),
                       lambda h: h.latest[0].update(cell=[13, 30]),
                       lambda h: h.latest[0].update(target=[13, 30]),
                       lambda h: h.latest[0].update(cell=[True, 30]),
                       lambda h: h.flags.__setitem__(28 * 64 + 30, 1),
                       lambda h: h.world['entities']['5:7'].update(cell=[64, 30])):
            h = self.make()
            mutate(h)
            with self.assertRaises(ValueError):
                await h.open()
            self.assertEqual(h.client.sent, [])
        h = self.make()
        h.latest[0] = {'cell': [14, 30], 'target': [14, 30]}
        await h.open()  # Inclusive radius16, with real current map bounds.

    async def test_pending_identity_bad_packets_and_unsolicited_diagnostics(self):
        h = self.make()
        h.observe_shop_catalog(catalog(), 0)
        self.assertIsNone(h.shop_session.catalog)
        await h.open()
        for body in (catalog()[:-1], catalog() + b'\0', b'\x9c\x07\x01\x64\x00',
                     b'\x9c\x40\x00\x64\x00', catalog(items=((2, 1, 3),))[:-1]):
            before = h.shop_session.view()
            with self.assertRaises(ValueError):
                h.observe_shop_catalog(body, 1)
            self.assertEqual(h.shop_session.view(), before)
        h.observe_shop_catalog(catalog(npc=8), 1)
        h.world['entities']['5:7']['resource'] = 91
        h.observe_shop_catalog(catalog(), 2)
        self.assertIsNotNone(h.shop_session.pending)
        self.assertIsNone(h.shop_session.catalog)

    async def test_timeout_latches_until_new_entry_and_never_retries(self):
        h = self.make()
        await h.open()
        await self.expire(h)
        self.assertEqual(h.shop_session.requests['read']['status'], 'unconfirmed')
        self.assertTrue(h.shop_session.uncertain)
        self.assertEqual(h.client.aborts, 1)
        h.observe_shop_catalog(catalog(), 2)
        self.assertIsNone(h.shop_session.catalog)
        h.ready = True
        with self.assertRaises(ValueError):
            await h.open('new')
        h.epoch += 1
        h.reset_shop_entry()
        await h.open('new')
        self.assertEqual(len(h.client.sent), 2)

    async def test_phase_invalidation_alone_never_aborts_or_accepts_buffered_reply(self):
        h = self.make()
        await h.open()
        h.set_phase('offline')
        h.observe_shop_catalog(catalog(), 2)
        self.assertEqual(h.client.aborts, 0)
        self.assertEqual(h.shop_session.requests['read']['status'], 'unconfirmed')
        self.assertTrue(h.shop_session.uncertain)
        await self.expire(h)
        self.assertEqual(h.client.aborts, 0)

    async def test_npc_removal_and_notices_invalidate_without_touching_blockers(self):
        for pending in (False, True):
            for invalidator in (lambda h: h.invalidate_shop_npc('5:7'),
                                lambda h: h.observe_shop_notice(b'\x52\x00\x07', 4),
                                lambda h: h.observe_shop_notice(b'\x52\x01\x07\xff', 4)):
                h = self.make()
                await h.open()
                if not pending:
                    h.observe_shop_catalog(catalog(), 3)
                before = deepcopy(h.world)
                invalidator(h)
                self.assertIsNone(h.shop_session.catalog)
                self.assertEqual(h.client.aborts, int(pending))
                self.assertEqual(h.world, before)
                self.assertEqual(h.shop_session.uncertain, pending)

    async def test_notice_strict_modes_unknown_metadata_and_no_empty_state_creation(self):
        h = self.make()
        before = h.shop_session.view()
        for body in (b'', b'\x52', b'\x51\x00', b'\x52\x00',
                     b'\x52\x00\x07\x00', b'\x52\x01\x07',
                     b'\x52\x01\x07\x00\x00', b'\x52\x00\x40'):
            with self.assertRaises(ValueError):
                h.observe_shop_notice(body, 1)
            self.assertEqual(h.shop_session.view(), before)
        h.observe_shop_notice(b'\x52\x02secret', 1)
        self.assertNotIn('secret', repr(h.events))
        h.observe_shop_notice(b'\x52\x00\x07', 2)
        self.assertEqual(h.shop_session.view(), before)
        await h.open()
        before = h.shop_session.view()
        h.observe_shop_notice(b'\x52\x01\x08\x00', 3)
        self.assertEqual(h.shop_session.view(), before)

    async def test_results_views_and_emitted_payloads_are_isolated(self):
        h = self.make()
        result = await h.open()
        result['status'] = 'corrupt'
        h.events[-1]['state']['pending']['resource'] = 1
        h.events[-1]['result']['status'] = 'corrupt'
        self.assertEqual(h.shop_session.pending['resource'], 90)
        self.assertEqual((await h.open())['status'], 'pending')
        h.observe_shop_catalog(catalog(items=((2, 42, 9),)), 1)
        h.events[-1]['state']['catalog']['items'][0]['resource'] = 999
        self.assertEqual(h.shop_session.catalog['items'][0]['resource'], 42)

    async def test_send_exceptions_and_cancellation_recover_exactly_once(self):
        for error in (OSError('synthetic'), TimeoutError(), asyncio.CancelledError()):
            h = self.make()
            async def fail():
                raise error
            h.client.hook = fail
            if isinstance(error, asyncio.CancelledError):
                with self.assertRaises(asyncio.CancelledError):
                    await h.open()
            else:
                self.assertEqual((await h.open())['status'], 'unconfirmed')
            self.assertEqual(h.client.aborts, 1)
            self.assertEqual(len(h.client.sent), 1)
            self.assertEqual(h.shop_session.requests['read']['status'], 'unconfirmed')

    async def test_result_before_send_failure_or_cancellation_is_never_downgraded(self):
        for error in (OSError(), TimeoutError(), asyncio.CancelledError()):
            h = self.make()
            async def receive_then_fail():
                h.observe_shop_catalog(catalog(), 1)
                raise error
            h.client.hook = receive_then_fail
            if isinstance(error, asyncio.CancelledError):
                with self.assertRaises(asyncio.CancelledError):
                    await h.open()
            else:
                self.assertEqual((await h.open())['status'], 'received')
            self.assertIsNotNone(h.shop_session.catalog)
            self.assertEqual(h.client.aborts, 0)

    async def test_old_context_send_return_failure_cancel_and_timer_do_not_touch_new_owner(self):
        for dimension in ('epoch', 'client', 'world', 'flow', 'zone'):
            for outcome in ('return', 'error', 'timeout', 'cancel', 'timer'):
                h = self.make()
                old_client = h.client
                def replace():
                    if dimension == 'epoch':
                        h.epoch += 1
                    elif dimension == 'client':
                        h.client = FakeClient()
                    elif dimension == 'world':
                        h.world = deepcopy(h.world)
                    elif dimension == 'zone':
                        h.client.zone = FakeClient().zone
                    # All changes install a fresh flow, except the isolated
                    # flow case which keeps the other owner coordinates equal.
                    h.reset_shop_entry()
                    h.shop_session.request('new', 7, 90)
                async def switch():
                    replace()
                    if outcome == 'error':
                        raise OSError()
                    if outcome == 'timeout':
                        raise TimeoutError()
                    if outcome == 'cancel':
                        raise asyncio.CancelledError()
                if outcome == 'timer':
                    await h.open()
                    replace()
                    before = h.shop_session.view()
                    await self.expire(h)
                else:
                    old_client.hook = switch
                    with self.assertRaises(asyncio.CancelledError if outcome == 'cancel' else ValueError):
                        await h.open()
                    before = h.shop_session.view()
                self.assertEqual(h.shop_session.pending['request_id'], 'new')
                self.assertFalse(h.shop_session.uncertain)
                self.assertEqual(h.shop_session.view(), before)
                self.assertEqual(old_client.aborts, 0)
                self.assertEqual(h.client.aborts, 0)

    async def test_wait_for_is_three_seconds_and_shared_lock_serializes_request_setup(self):
        h = self.make()
        entered, release = asyncio.Event(), asyncio.Event()
        async def suspended():
            entered.set()
            await release.wait()
        h.client.hook = suspended
        real_wait_for = asyncio.wait_for
        with patch('shop_session.asyncio.wait_for', wraps=real_wait_for) as bounded:
            first = asyncio.create_task(h.open())
            await entered.wait()
            second = asyncio.create_task(h.open('other'))
            await asyncio.sleep(0)
            self.assertFalse(second.done())
            self.assertEqual(len(h.client.sent), 1)
            release.set()
            await first
            with self.assertRaises(ValueError):
                await second
            self.assertEqual(bounded.call_args.args[1], 3)

    async def test_each_context_coordinate_independently_blocks_reply_and_timeout(self):
        for dimension in ('epoch', 'client', 'world', 'flow', 'zone'):
            h = self.make()
            await h.open()
            owner = h.client
            if dimension == 'epoch':
                h.epoch += 1
            elif dimension == 'client':
                h.client = FakeClient()
            elif dimension == 'world':
                h.world = deepcopy(h.world)
            elif dimension == 'flow':
                h.shop_session = ShopCatalogSession()
                h.shop_session.request('new', 7, 90)
            else:
                h.client.zone = FakeClient().zone
            before = h.shop_session.view()
            h.observe_shop_catalog(catalog(), 9)
            await self.expire(h)
            self.assertEqual(h.shop_session.view(), before)
            self.assertEqual(owner.aborts, 0)
            self.assertEqual(h.client.aborts, 0)

    async def test_each_context_coordinate_independently_blocks_send_completion(self):
        for dimension in ('epoch', 'client', 'world', 'flow', 'zone'):
            for fail in (False, True):
                h = self.make()
                owner = h.client
                async def replace_one():
                    if dimension == 'epoch':
                        h.epoch += 1
                    elif dimension == 'client':
                        h.client = FakeClient()
                    elif dimension == 'world':
                        h.world = deepcopy(h.world)
                    elif dimension == 'flow':
                        h.shop_session = ShopCatalogSession()
                        h.shop_session.request('new', 7, 90)
                    else:
                        h.client.zone = FakeClient().zone
                    if fail:
                        raise OSError()
                owner.hook = replace_one
                with self.assertRaises(ValueError):
                    await h.open()
                self.assertIsNotNone(h.shop_session.pending)
                self.assertFalse(h.shop_session.uncertain)
                self.assertEqual(owner.aborts, 0)
                self.assertEqual(h.client.aborts, 0)

    async def test_actual_task_cancellation_and_bounded_send_timeout(self):
        for cancel in (False, True):
            h = self.make()
            entered = asyncio.Event()
            async def suspend():
                entered.set()
                await asyncio.Event().wait()
            h.client.hook = suspend
            real_wait_for = asyncio.wait_for
            async def short_bound(coro, timeout):
                self.assertEqual(timeout, 3)
                return await real_wait_for(coro, 0.001)
            if cancel:
                task = asyncio.create_task(h.open())
                await entered.wait()
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            else:
                with patch('shop_session.asyncio.wait_for', short_bound):
                    self.assertEqual((await h.open())['status'], 'unconfirmed')
            self.assertEqual(h.shop_session.requests['read']['status'], 'unconfirmed')
            self.assertEqual(h.client.aborts, 1)
            self.assertFalse(h.request_lock.locked())
            self.assertEqual(len(h.client.sent), 1)


if __name__ == '__main__':
    unittest.main()
