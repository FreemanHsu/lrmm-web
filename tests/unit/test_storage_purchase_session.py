"""Offline economic session, real codec/state/purchase and GameClient guard."""
import _paths
import asyncio
from copy import deepcopy
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import settings
from client import ProtocolError
from storage_session import StorageSession
from storage_purchase_session import StoragePurchaseSession
from test_storage_session import Host as ReadHost, catalog, detail, client, FakeConnection


class Host(StoragePurchaseSession, StorageSession):
    _storage_policy = ReadHost._storage_policy
    check_storage_shared_idle = ReadHost.check_storage_shared_idle
    emit = ReadHost.emit
    set_phase = ReadHost.set_phase
    task = ReadHost.task
    cleanup = ReadHost.cleanup
    body = ReadHost.body
    read = ReadHost.read
    close = ReadHost.close
    receive = ReadHost.receive

    def __init__(self):
        ReadHost.__init__(self)
        self.world.update(player=dict(name='hero', type=1, hp=100, max_hp=100, mp=20,
                                      gold=30000, status=0),
                          inventory=dict(pocket={'1': {'item': 42, 'count': 7}}, equipment={}),
                          pets_snapshot_complete=True, skills_snapshot_complete=True)
        self.client.character = dict(slot=0, name='hero', type=1)
        self.seen = {0x66, 0x68}

    def purchase_body(self, request_id='purchase'):
        return dict(epoch=self.epoch, request_id=request_id, session_id=self.storage_session_id,
                    generation=self.storage_generation, revision=self.storage_state.revision,
                    expected_quote=deepcopy(self.storage_quote), expected_gold=self.world['player']['gold'])

    def gold(self, value):
        self.skill_rx_seq += 1
        self.world['player']['gold'] = value
        self.observe_storage_purchase_gold(value)

    def operation(self):
        return self.storage_purchase_operation_view()


class StoragePurchaseSessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        runtime = TemporaryDirectory(prefix='t470-')
        self.addCleanup(runtime.cleanup)
        runtime_patch = patch.object(settings, 'RUNTIME', Path(runtime.name))
        runtime_patch.start()
        self.addCleanup(runtime_patch.stop)

    async def host(self):
        h = Host()
        self.addCleanup(h.cleanup)
        await h.read()
        h.receive(catalog())
        await h.read('quote', 'quote')
        h.receive(b'\xf8\x02\x01' + struct.pack('<I', 20000))
        return h

    async def expire(self, h):
        async def immediate(seconds):
            self.assertEqual(seconds, 3)
        with patch('storage_purchase_session.asyncio.sleep', immediate):
            while h.timers:
                await h.timers.pop(0)

    def success(self, h):
        h.receive(b'\xf8\x03\x01\x14\x14')

    async def test_success_in_either_order_and_explicit_refresh_only(self):
        for first in ('reply', 'gold'):
            h = await self.host()
            inventory, old_catalog = deepcopy(h.world['inventory']), deepcopy(h.storage_state.catalog)
            result = await h.purchase_storage(h.purchase_body())
            self.assertEqual(result['status'], 'pending')
            self.assertEqual(h.client.zone.sent[-1], b'\xf7\x07\x01\x01')
            if first == 'reply':
                self.success(h)
                self.assertEqual(h.operation()['status'], 'pending')
                h.gold(10000)
            else:
                h.gold(10000)
                self.assertEqual(h.operation()['status'], 'pending')
                self.success(h)
            self.assertEqual(h.operation()['status'], 'confirmed')
            self.assertTrue(h.operation()['capacity_refresh_required'])
            self.assertIsNone(h.storage_purchase_pending)
            self.assertFalse(h.storage_state.complete)
            self.assertIsNone(h.storage_quote)
            self.assertEqual(h.storage_state.catalog, old_catalog)
            self.assertEqual(h.world['inventory'], inventory)
            self.assertEqual(len(h.client.zone.sent), 3)
            await self.expire(h)
            self.assertEqual(h.client.zone.aborts, 0)
            await h.read('refresh')
            self.assertEqual(h.client.zone.sent[-1], b'\xf7\x07\x08')
            h.receive(catalog().replace(b'\x14', b'\x1e'))
            self.assertTrue(h.storage_state.complete)
            self.assertEqual(h.storage_state.catalog['item_capacity'], 30)

    async def test_all_five_known_quote_capacity_pairs(self):
        for state, price, cap in ((0,1000,0),(1,20000,20),(2,100000,30),
                                  (3,500000,40),(4,2500000,50)):
            h = await self.host()
            await h.read('level')
            h.receive(bytes((248,9,int(state == 0),cap,0,cap,0)) + struct.pack('<I',0))
            await h.read('levelquote', 'quote')
            h.receive(bytes((248,2,state)) + struct.pack('<I',price))
            h.world['player']['gold'] = price
            await h.purchase_storage(h.purchase_body())
            h.receive(bytes((248,3,1,cap,cap)))
            h.gold(0)
            self.assertEqual(h.operation()['status'], 'confirmed')

    async def test_local_close_retains_pending_frozen_catalog_and_receipt(self):
        h = await self.host()
        await h.purchase_storage(h.purchase_body())
        await h.close()
        self.assertIsNotNone(h.storage_purchase_pending)
        with self.assertRaises(ValueError):
            await h.read('blocked')
        self.success(h)
        h.gold(10000)
        self.assertEqual(h.operation()['status'], 'confirmed')
        self.assertTrue(h.storage_closed)
        self.assertIsNone(h.storage_quote)
        self.assertEqual(len(h.client.zone.sent), 3)

    async def test_exact_cache_closed_and_different_intent_rejected(self):
        h = await self.host()
        obj = h.purchase_body()
        await h.purchase_storage(obj)
        await h.close()
        self.success(h)
        h.gold(10000)
        h.busy = True
        self.assertEqual((await h.purchase_storage(obj))['status'], 'confirmed')
        for change in ({'expected_gold': 30001}, {'revision': obj['revision'] + 1},
                       {'expected_quote': {**obj['expected_quote'], 'request_id': 'other'}}):
            with self.assertRaises(ValueError):
                await h.purchase_storage({**obj, **change})
        self.assertEqual(len(h.client.zone.sent), 3)
        view = h.operation()
        view['quote']['price'] = 1
        rows = h.storage_purchase_operations_view()
        rows[0]['status'] = 'bad'
        self.assertEqual(h.operation()['quote']['price'], 20000)
        self.assertEqual(h.storage_purchase_operations_view()[0]['status'], 'confirmed')

    async def test_256_current_ids_never_evict(self):
        h = await self.host()
        for n in range(256):
            obj = h.purchase_body(str(n))
            await h.purchase_storage(obj)
            h.receive(b'\xf8\x03\x02')
        with self.assertRaises(ValueError):
            await h.purchase_storage(h.purchase_body('overflow'))
        self.assertEqual(len(h.storage_purchase_operations_view()), 256)
        self.assertEqual((await h.purchase_storage(h.purchase_body('0')))['status'], 'rejected')

    async def test_shapes_stale_inputs_unknown_prices_and_incomplete_snapshots(self):
        h = await self.host()
        obj = h.purchase_body()
        bad = [None, {}, {**obj, 'extra': True}, {**obj, 'epoch': True},
               {**obj, 'generation': True}, {**obj, 'revision': True},
               {**obj, 'expected_gold': True}, {**obj, 'session_id': 'old'},
               {**obj, 'request_id': ''}, {**obj, 'revision': 99},
               {**obj, 'expected_quote': {'current_state': 1, 'price': 20000}},
               {**obj, 'expected_quote': {**obj['expected_quote'], 'price': True}},
               {**obj, 'expected_quote': {**obj['expected_quote'], 'request_id': 'old'}}]
        for value in bad:
            with self.assertRaises(ValueError):
                await h.purchase_storage(value)
        for mutate in (lambda: h.seen.discard(0x68),
                       lambda: h.world.update(skills_snapshot_complete=False),
                       lambda: h.world['player'].update(hp=0)):
            mutate()
            with self.assertRaises(ValueError):
                await h.purchase_storage(obj)
            h.seen.add(0x68)
            h.world.update(skills_snapshot_complete=True)
            h.world['player']['hp'] = 100
        h.storage_quote['price'] = 20001
        with self.assertRaises(ValueError):
            await h.purchase_storage(h.purchase_body())
        h.storage_quote['price'] = 20000
        h.storage_state.catalog['item_capacity'] = 30
        with self.assertRaises(ValueError):
            await h.purchase_storage(h.purchase_body())
        self.assertEqual(len(h.client.zone.sent), 2)

    async def test_actual_guard_rechecks_every_before_image_and_target(self):
        mutations = [lambda h: h.world['entities'].clear(),
            lambda h: h.world['entities']['5:7'].update(resource=999),
            lambda h: h.world['entities']['5:7'].update(cell=[60,60]),
            lambda h: setattr(h, 'busy', True), lambda h: setattr(h, 'ready', False),
            lambda h: setattr(h, 'motion_proof', False),
            lambda h: setattr(h, 'motion_attack_tainted', True),
            lambda h: h.world.update(map='058'),
            lambda h: h.world['player'].update(gold=30001),
            lambda h: h.world['inventory']['pocket']['1'].update(count=8),
            lambda h: h.storage_state.catalog.update(stored_gold=100),
            lambda h: h.storage_quote.update(price=19999),
            lambda h: setattr(h.storage_state, 'revision', 99),
            lambda h: setattr(h.storage_state, 'epoch', 99),
            lambda h: setattr(h.storage_state, 'npc_key', '5:8'),
            lambda h: h.seen.discard(0x68)]
        for mutate in mutations:
            h = await self.host()
            async def before():
                mutate(h)
            h.client.zone.before = before
            self.assertEqual((await h.purchase_storage(h.purchase_body()))['status'], 'unconfirmed')
            self.assertEqual(len(h.client.zone.sent), 2)
            self.assertEqual(h.client.zone.aborts, 1)

    async def test_real_write_lock_and_receive_barrier(self):
        h = await self.host()
        zone = h.client.zone
        await zone.lock.acquire()
        task = asyncio.create_task(h.purchase_storage(h.purchase_body()))
        while h.storage_purchase_pending is None:
            await asyncio.sleep(0)
        h.skill_rx_seq = 50
        zone.lock.release()
        await task
        self.assertEqual(h.storage_purchase_pending['barrier'], 50)
        h.observe_storage(b'\xf8\x03\x01\x14\x14', 1)
        h.observe_storage(b'\xf8\xff', 1)
        h.observe_storage_purchase_gold(30000)
        self.assertFalse(h.operation()['reply_observed'])
        self.success(h)
        h.gold(10000)
        self.assertEqual(h.operation()['status'], 'confirmed')

    async def test_queued_close_send_timeout_and_real_task_cancellation(self):
        h = await self.host()
        zone = h.client.zone
        await zone.lock.acquire()
        buying = asyncio.create_task(h.purchase_storage(h.purchase_body()))
        while h.storage_purchase_pending is None:
            await asyncio.sleep(0)
        # HTTP requests serialize on request_lock; phase/window invalidation
        # can still occur while the connection write is queued.
        h._storage_hide()
        zone.lock.release()
        self.assertEqual((await buying)['status'], 'unconfirmed')
        self.assertEqual(len(zone.sent), 2)
        for cancel in (False, True):
            h = await self.host()
            entered = asyncio.Event()
            async def suspend():
                entered.set()
                await asyncio.Event().wait()
            h.client.zone.after = suspend
            if cancel:
                buying = asyncio.create_task(h.purchase_storage(h.purchase_body()))
                await entered.wait()
                buying.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await buying
            else:
                real_wait = asyncio.wait_for
                async def short(coro, timeout):
                    self.assertEqual(timeout, 3)
                    return await real_wait(coro, 0.002)
                with patch('storage_purchase_session.asyncio.wait_for', short):
                    self.assertEqual((await h.purchase_storage(h.purchase_body()))['status'], 'unconfirmed')
            self.assertEqual(h.client.zone.aborts, 1)
            self.assertFalse(h.request_lock.locked())

    async def test_late_send_error_never_recovers_replaced_zone(self):
        for dimension in ('zone', 'entry_generation', 'reset'):
            h = await self.host()
            zone = h.client.zone
            async def switch():
                if dimension == 'zone':
                    h.client.zone = FakeConnection()
                elif dimension == 'entry_generation':
                    h.entry_generation += 1
                else:
                    h.reset_storage_entry()
                raise OSError('old connection')
            zone.after = switch
            with self.assertRaises(ValueError):
                await h.purchase_storage(h.purchase_body())
            self.assertEqual(zone.aborts, 0)
            self.assertEqual(h.client.zone.aborts, 0)

    async def test_wrong_reply_assets_and_forced_close_recover_partial_as_conflict(self):
        cases = [lambda h: h.receive(b'\xf8\x03\x01\x1e\x1e'),
                 lambda h: h.receive(b'\xf8\x0c'),
                 lambda h: h.receive(detail(mode=1, count=8)),
                 lambda h: h.receive(b'\xf8\x02\x01' + struct.pack('<I',20000)),
                 lambda h: h.gold(9999)]
        for first in (False, True):
            for change in cases:
                h = await self.host()
                await h.purchase_storage(h.purchase_body())
                if first:
                    self.success(h)
                change(h)
                self.assertIn(h.operation()['status'], ('unconfirmed', 'conflict'))
                if first:
                    self.assertEqual(h.operation()['status'], 'conflict')
                self.assertEqual(h.client.zone.aborts, 1)
                self.assertTrue(h.storage_uncertain)

    async def test_rejection_only_without_partial_success(self):
        for first in ('none', 'reply', 'gold'):
            for mode in (2, 3):
                h = await self.host()
                await h.purchase_storage(h.purchase_body())
                if first == 'reply':
                    self.success(h)
                if first == 'gold':
                    h.gold(10000)
                h.receive(bytes((248,3,mode)))
                self.assertEqual(h.operation()['status'], 'rejected' if first == 'none' else 'conflict')
                self.assertEqual(h.client.zone.aborts, int(first != 'none'))

    async def test_inventory_continuity_and_gold_applied_before_hook(self):
        for partial in (False, True):
            h = await self.host()
            await h.purchase_storage(h.purchase_body())
            if partial:
                self.success(h)
            h.world['player'].update(hp=90, mp=10)
            h.check_storage_purchase_continuity()
            self.assertIsNotNone(h.storage_purchase_pending)
            h.world['inventory']['equipment']['3'] = {'item': 1, 'count': 1}
            h.check_storage_purchase_continuity()
            self.assertEqual(h.operation()['status'], 'conflict' if partial else 'unconfirmed')
        h = await self.host()
        await h.purchase_storage(h.purchase_body())
        h.skill_rx_seq += 1
        h.observe_storage_purchase_gold(10000)
        self.assertEqual(h.operation()['status'], 'unconfirmed')
        self.assertEqual(h.world['player']['gold'], 30000)

    async def test_timeout_partial_and_no_blind_resend(self):
        for partial in (False, True):
            h = await self.host()
            obj = h.purchase_body()
            await h.purchase_storage(obj)
            if partial:
                h.gold(10000)
            await self.expire(h)
            self.assertEqual(h.operation()['status'], 'conflict' if partial else 'unconfirmed')
            self.assertEqual((await h.purchase_storage(obj))['status'], h.operation()['status'])
            self.assertEqual(len(h.client.zone.sent), 3)
            self.assertEqual(h.client.zone.aborts, 1)

    async def test_send_failure_cancellation_and_correct_reply_wins(self):
        for error in (OSError(), ProtocolError(), TimeoutError(), asyncio.CancelledError()):
            for complete in (False, True):
                h = await self.host()
                async def after():
                    if complete:
                        self.success(h)
                        h.gold(10000)
                    raise error
                h.client.zone.after = after
                if isinstance(error, asyncio.CancelledError):
                    with self.assertRaises(asyncio.CancelledError):
                        await h.purchase_storage(h.purchase_body())
                else:
                    await h.purchase_storage(h.purchase_body())
                self.assertEqual(h.operation()['status'], 'confirmed' if complete else 'unconfirmed')
                self.assertEqual(h.client.zone.aborts, int(not complete))
                self.assertFalse(h.request_lock.locked())

    async def test_stale_timers_and_packets_isolate_every_owner_dimension(self):
        for dimension in ('epoch','client','world','zone','entry_generation','reset'):
            h = await self.host()
            await h.purchase_storage(h.purchase_body())
            zone = h.client.zone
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
            before = deepcopy(h.world)
            if dimension != 'reset':
                self.success(h)
                h.observe_storage_purchase_gold(10000)
            await self.expire(h)
            self.assertEqual(h.world, before)
            self.assertEqual(zone.aborts, 0)
            self.assertEqual(h.client.zone.aborts, 0)

    async def test_same_character_history_and_cross_character_clear(self):
        h = await self.host()
        await h.purchase_storage(h.purchase_body())
        self.success(h)
        h.set_phase('offline')
        self.assertEqual(h.operation()['status'], 'conflict')
        h.ready, h.phase = True, 'online'
        h.reset_storage_entry()
        self.assertTrue(h.operation()['prior_session'])
        self.assertEqual(h.storage_purchase_operations_view(), [])
        h.world['player']['name'] = 'other'
        self.assertIsNone(h.operation())
        h.reset_storage_entry()
        self.assertIsNone(h.operation())

    async def test_unknown_selected_identity_never_purchases_or_inherits(self):
        for selected in ({}, {'slot': True, 'name': 'hero'}, {'slot': -1, 'name': 'hero'},
                         {'slot': 256, 'name': 'hero'}, {'slot': 0, 'name': 'other'}):
            h = await self.host()
            original = deepcopy(h.client.character)
            h.client.character = selected
            with self.assertRaises(ValueError):
                await h.purchase_storage(h.purchase_body())
            h.client.character = original
            await h.purchase_storage(h.purchase_body())
            h.receive(b'\xf8\x03\x02')
            h.client.character = selected
            self.assertIsNone(h.operation())
            self.assertEqual(h.storage_purchase_operations_view(), [])
            h.reset_storage_entry()
            h.client.character = original
            self.assertIsNone(h.operation())

    async def test_npc_lifecycle_and_malformed_packet_recovery(self):
        for partial in (False, True):
            h = await self.host()
            await h.purchase_storage(h.purchase_body())
            if partial:
                self.success(h)
            h.invalidate_storage_npc('5:8')
            self.assertIsNotNone(h.storage_purchase_pending)
            h.invalidate_storage_npc('5:7')
            self.assertEqual(h.operation()['status'], 'conflict' if partial else 'unconfirmed')
            self.assertEqual(h.client.zone.aborts, 1)
        h = await self.host()
        await h.purchase_storage(h.purchase_body())
        self.success(h)
        with self.assertRaises(ValueError):
            h.receive(b'\xf8\xff')
        self.assertEqual(h.operation()['status'], 'conflict')


if __name__ == '__main__':
    unittest.main()
