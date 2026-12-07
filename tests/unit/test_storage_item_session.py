"""Real GameClient guarded send, production codecs/models, synthetic packets."""
import _paths
import asyncio
from copy import deepcopy
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import settings
from gameplay import inventory_delta
from storage_item_session import StorageItemSession
from test_storage_session import Host as ReadHost, client, FakeConnection


def record(slot=3, item=806, count=2, **changes):
    return dict(slot=slot, item=item, count=count, option=3, option_level=4,
                duration=0, synergy=5, synergy_level=6, **changes)


def packet(row, domain='store', mode=1, slot=None):
    slot = row['slot'] if row is not None else slot
    header = bytes((0xf8, 5, mode, slot)) if domain == 'store' else bytes((0x85, slot, mode))
    return header + (struct.pack('<HHBBIBB', *(row[k] for k in
        ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))
        if mode == 1 else b'')


class Host(StorageItemSession, ReadHost):
    def __init__(self):
        super().__init__()
        self.client.character = {'slot': 1, 'name': 'synthetic'}
        self.world['player'] = {'name': 'synthetic', 'type': 1, 'gold': 500}
        self.world['inventory'] = {'pocket': {'3': record()}, 'equipment': {}}
        self.seen = {0x68}
        self.allow_item = True

    def _storage_item_policy(self, item_id):
        return self.allow_item and item_id == 806

    def transfer_body(self, request_id='item', direction='deposit'):
        source = (self.world['inventory']['pocket'] if direction == 'deposit'
                  else self.storage_state.item_details)
        row = next(iter(source.values()))
        return dict(epoch=self.epoch, request_id=request_id,
            session_id=self.storage_session_id, generation=self.storage_generation,
            revision=self.storage_state.revision, direction=direction,
            source_slot=row['slot'], quantity=1, expected_source=deepcopy(row))

    def pocket(self, body):
        slot, row = inventory_delta(body)
        if row is None:
            self.world['inventory']['pocket'].pop(str(slot), None)
        else:
            self.world['inventory']['pocket'][str(slot)] = row
        self.skill_rx_seq += 1
        self.observe_storage_pocket(body)


class StorageItemSessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        runtime = TemporaryDirectory(prefix='t467-')
        self.addCleanup(runtime.cleanup)
        runtime_patch = patch.object(settings, 'RUNTIME', Path(runtime.name))
        runtime_patch.start()
        self.addCleanup(runtime_patch.stop)

    async def test_obsolete_read_timer_does_not_finish_new_economic_owner(self):
        h = await self.host()
        obj = h.transfer_body()
        await h.transfer_storage_item(obj)
        operation = h.storage_item_pending
        self.assertFalse(h._recover_storage(h._storage_context, {'request_id': 'old-read'}))
        self.assertIs(h.storage_item_pending, operation)
        self.assertEqual(operation['model'].public()['status'], 'pending')
        self.assertEqual(h.client.zone.aborts, 0)

    async def host(self, direction='deposit'):
        h = Host()
        self.addCleanup(h.cleanup)
        await h.read()
        rows = {} if direction == 'deposit' else {'3': record()}
        body = b'\xf8\x09\x00\x14\x00\x14' + bytes((len(rows),))
        for row in rows.values():
            body += struct.pack('<BHH', row['slot'], row['item'], row['count'])
        h.receive(body + struct.pack('<I', 99))
        if rows:
            obj = dict(epoch=h.epoch, request_id='detail', session_id=h.storage_session_id,
                generation=h.storage_generation, revision=h.storage_state.revision,
                slot=3, expected={'item': 806, 'count': 2})
            await h.storage_action('/api/storage/detail', obj)
            h.receive(bytes((0xf8, 5, 8, 3)) + packet(record())[4:])
            h.world['inventory']['pocket'] = {}
        return h

    def updates(self, h, direction, reverse=False):
        events = [(h.receive, packet(record(slot=7, count=1))),
                  (h.pocket, packet(record(count=1), 'pocket'))] if direction == 'deposit' else [
                  (h.pocket, packet(record(slot=7, count=1), 'pocket')),
                  (h.receive, packet(record(count=1)))]
        for callback, body in reversed(events) if reverse else events:
            callback(body)

    async def expire(self, h):
        async def immediate(seconds):
            self.assertEqual(seconds, 3)
        with patch('storage_item_session.asyncio.sleep', immediate):
            await h.timers.pop()

    async def test_both_directions_orders_exact_payload_and_no_inventory_prediction(self):
        for direction in ('deposit', 'withdraw'):
            for reverse in (False, True):
                h = await self.host(direction)
                before = deepcopy(h.world)
                obj = h.transfer_body(direction=direction)
                result = await h.transfer_storage_item(obj)
                self.assertEqual(result['status'], 'pending')
                self.assertEqual(h.world, before)
                self.assertEqual(h.client.zone.sent[-1], bytes((0xf7, 7, 4,
                    1 if direction == 'deposit' else 2, 3, 1, 0)))
                self.updates(h, direction, reverse)
                self.assertEqual(h.storage_operation_view()['status'], 'confirmed')
                self.assertEqual(h.storage_operation_view()['target_slot'], 7)
                h.check_storage_idle()
                self.assertEqual((await h.transfer_storage_item(obj))['status'], 'confirmed')
                self.assertEqual(len(h.storage_operations_view()), 1)

    async def test_close_retains_lock_and_complete_private_observer(self):
        for direction in ('deposit', 'withdraw'):
            h = await self.host(direction)
            await h.transfer_storage_item(h.transfer_body(direction=direction))
            await h.close()
            self.assertFalse(h.storage_state.complete)
            self.assertEqual(h.storage_state.item_details, {})
            with self.assertRaises(ValueError):
                h.check_storage_idle()
            with self.assertRaises(ValueError):
                await h.read('new')
            self.updates(h, direction)
            self.assertEqual(h.storage_operation_view()['status'], 'confirmed')
            self.assertTrue(h.storage_closed)
            self.assertFalse(h.storage_state.complete)
            self.assertEqual(h.client.zone.aborts, 0)

    async def test_strict_shapes_complete_records_policy_and_idempotency(self):
        h = await self.host()
        obj = h.transfer_body()
        for change in ({'epoch': True}, {'generation': True}, {'revision': 0},
                       {'source_slot': True}, {'quantity': 0}, {'quantity': True},
                       {'direction': 'other'}, {'session_id': 'old'}, {'extra': 1},
                       {'expected_source': {'slot': 3, 'item': 806, 'count': 2}},
                       {'expected_source': {**record(), 'count': True}}):
            with self.assertRaises(ValueError):
                await h.transfer_storage_item({**obj, **change})
        h.seen.clear()
        with self.assertRaises(ValueError):
            await h.transfer_storage_item(obj)
        h.seen.add(0x68)
        h.allow_item = False
        with self.assertRaises(ValueError):
            await h.transfer_storage_item(obj)
        h.allow_item = True
        await h.transfer_storage_item(obj)
        with self.assertRaises(ValueError):
            await h.transfer_storage_item({**obj, 'quantity': 2})
        self.assertEqual((await h.transfer_storage_item(obj))['status'], 'pending')
        self.assertEqual(len(h.client.zone.sent), 2)

    async def test_missing_details_same_id_duration_full_destination_fail_before_send(self):
        h = await self.host('withdraw')
        obj = h.transfer_body(direction='withdraw')
        h.storage_state.item_details = {}
        with self.assertRaises(ValueError):
            await h.transfer_storage_item(obj)
        for mutation in ('same', 'duration', 'full'):
            h = await self.host()
            if mutation == 'same':
                h.receive(packet(record(slot=0)))
            elif mutation == 'duration':
                h.world['inventory']['pocket']['3']['duration'] = 1
            else:
                for slot in range(20):
                    h.receive(packet(record(slot=slot, item=slot+1)))
            with self.assertRaises(ValueError):
                await h.transfer_storage_item(h.transfer_body())
            self.assertEqual(len(h.client.zone.sent), 1)

    async def test_guard_rechecks_complete_before_owner_npc_range_and_shared_lock(self):
        mutations = [lambda h: h.world['inventory']['pocket']['3'].update(option=9),
            lambda h: h.world['player'].update(gold=400),
            lambda h: h.world['inventory']['equipment'].update({'0': record(slot=0)}),
            lambda h: h.storage_state.item_details.update({'0': record(slot=0)}),
            lambda h: h.storage_state.catalog.update(item_capacity=30),
            lambda h: h.world['entities'].clear(), lambda h: setattr(h, 'busy', True),
            lambda h: setattr(h, 'ready', False), lambda h: setattr(h, 'allow_item', False),
            lambda h: h.latest[0].update(target=[1, 1]),
            lambda h: h.client.character.update(name='different')]
        for mutation in mutations:
            h = await self.host()
            async def before():
                mutation(h)
            h.client.zone.before = before
            result = await h.transfer_storage_item(h.transfer_body())
            self.assertEqual(result['status'], 'unconfirmed')
            self.assertEqual(len(h.client.zone.sent), 1)

    async def test_gold_equipment_continuity_before_confirmation_and_each_packet(self):
        for mutation in (lambda h: h.world['player'].update(gold=400),
                         lambda h: h.world['inventory']['equipment'].update({'0': record(slot=0)})):
            for observer in ('store', 'pocket', 'continuity'):
                h = await self.host()
                await h.transfer_storage_item(h.transfer_body())
                if observer == 'store':
                    h.pocket(packet(record(count=1), 'pocket'))
                elif observer == 'pocket':
                    h.receive(packet(record(slot=7, count=1)))
                mutation(h)
                if observer == 'store':
                    h.receive(packet(record(slot=7, count=1)))
                elif observer == 'pocket':
                    h.pocket(packet(record(count=1), 'pocket'))
                else:
                    self.assertFalse(h.check_storage_item_continuity())
                self.assertEqual(h.storage_operation_view()['status'], 'conflict')
                self.assertEqual(h.client.zone.aborts, 1)
        h = await self.host()
        await h.transfer_storage_item(h.transfer_body())
        h.world['player'].update(hp=99, mp=20, exp=1000)
        self.assertTrue(h.check_storage_item_continuity())
        self.updates(h, 'deposit')
        self.assertEqual(h.storage_operation_view()['status'], 'confirmed')

    async def test_actual_write_barrier_stale_packet_and_queued_guard(self):
        h = await self.host()
        async def before():
            h.skill_rx_seq = 50
        h.client.zone.before = before
        await h.transfer_storage_item(h.transfer_body())
        h.observe_storage_pocket(b'bad')
        h.observe_storage(b'\xf8\xff', 0)
        h.observe_storage(packet(record(slot=7, count=1)), 0)
        self.assertEqual(h.storage_operation_view()['status'], 'pending')
        self.assertEqual(h.storage_state.item_details, {})
        self.updates(h, 'deposit')
        self.assertEqual(h.storage_operation_view()['status'], 'confirmed')
        h = await self.host()
        await h.client.zone.lock.acquire()
        task = asyncio.create_task(h.transfer_storage_item(h.transfer_body()))
        while h.storage_item_pending is None:
            await asyncio.sleep(0)
        h.storage_state.revision += 1
        h.client.zone.lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(len(h.client.zone.sent), 1)

    async def test_refusals_partial_conflict_and_special_modes(self):
        for refusal in (2, 3, 4, 5, 10, 11):
            h = await self.host()
            await h.transfer_storage_item(h.transfer_body())
            h.receive(bytes((0xf8, 5, refusal)))
            self.assertEqual(h.storage_operation_view()['status'], 'rejected')
            self.assertEqual(h.storage_operation_view()['raw_result'], refusal)
        for response in (bytes((0xf8, 5, 2)), packet(None, slot=7, mode=7)):
            h = await self.host()
            await h.transfer_storage_item(h.transfer_body())
            h.pocket(packet(record(count=1), 'pocket'))
            h.receive(response)
            self.assertEqual(h.storage_operation_view()['status'], 'conflict')
            self.assertEqual(h.client.zone.aborts, 1)

    async def test_timeout_partial_or_silent_no_resend_and_no_recovery_backfill(self):
        for partial in (False, True):
            h = await self.host()
            obj = h.transfer_body()
            await h.transfer_storage_item(obj)
            if partial:
                h.receive(packet(record(slot=7, count=1)))
            await self.expire(h)
            self.assertEqual(h.storage_operation_view()['status'], 'unconfirmed')
            self.assertEqual((await h.transfer_storage_item(obj))['status'], 'unconfirmed')
            h.epoch += 1
            h.ready, h.phase = True, 'online'
            h.reset_storage_entry()
            self.assertEqual(h.storage_operation_view()['status'], 'unconfirmed')
            self.assertTrue(h.storage_operation_view()['prior_session'])
            self.updates(h, 'deposit')
            self.assertEqual(h.storage_operation_view()['status'], 'unconfirmed')
            self.assertEqual(len(h.client.zone.sent), 2)
            h.client.character['name'] = h.world['player']['name'] = 'other'
            h.reset_storage_entry()
            self.assertIsNone(h.storage_operation_view())
            self.assertEqual(h.storage_operations_view(), [])

    async def test_unknown_closed_and_unapplied_pocket_recover(self):
        for response in (b'\xf8\xff', b'\xf8\x0c', b'\xf8\x09\x00\x14\x00\x14\x00\x00\x00\x00\x00'):
            h = await self.host()
            await h.transfer_storage_item(h.transfer_body())
            try:
                h.receive(response)
            except ValueError:
                pass
            self.assertEqual(h.storage_operation_view()['status'], 'unconfirmed')
        for mode in (1, 2):
            h = await self.host()
            await h.transfer_storage_item(h.transfer_body())
            h.skill_rx_seq += 1
            h.observe_storage_pocket(packet(record(count=1), 'pocket', mode=mode))
            self.assertEqual(h.storage_operation_view()['status'], 'unconfirmed')

    async def test_send_failure_cancel_and_success_before_send_error(self):
        for error in (OSError(), asyncio.CancelledError()):
            for receives in (False, True):
                h = await self.host()
                async def after():
                    if receives:
                        self.updates(h, 'deposit')
                    raise error
                h.client.zone.after = after
                if isinstance(error, asyncio.CancelledError):
                    with self.assertRaises(asyncio.CancelledError):
                        await h.transfer_storage_item(h.transfer_body())
                else:
                    await h.transfer_storage_item(h.transfer_body())
                self.assertEqual(h.storage_operation_view()['status'], 'confirmed' if receives else 'unconfirmed')
                self.assertEqual(h.client.zone.aborts, int(not receives))
                self.assertFalse(h.request_lock.locked())

    async def test_actual_send_timeout_npc_invalidation_and_default_policy(self):
        h = await self.host()
        h._storage_item_policy = StorageItemSession._storage_item_policy.__get__(h)
        with self.assertRaises(ValueError):
            await h.transfer_storage_item(h.transfer_body())
        self.assertEqual(len(h.client.zone.sent), 1)
        h = await self.host()
        async def suspended():
            await asyncio.Event().wait()
        h.client.zone.after = suspended
        actual_wait = asyncio.wait_for
        async def short(coro, timeout):
            self.assertEqual(timeout, 3)
            return await actual_wait(coro, 0.002)
        with patch('storage_item_session.asyncio.wait_for', short):
            result = await h.transfer_storage_item(h.transfer_body())
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(h.client.zone.aborts, 1)
        h = await self.host()
        await h.transfer_storage_item(h.transfer_body())
        h.invalidate_storage_npc('5:8')
        self.assertIsNotNone(h.storage_item_pending)
        h.invalidate_storage_npc('5:7')
        self.assertEqual(h.storage_operation_view()['status'], 'unconfirmed')
        self.assertEqual(h.client.zone.aborts, 1)

    async def test_old_owner_callback_and_timer_never_touch_new_owner(self):
        for dimension in ('epoch', 'client', 'world', 'zone', 'entry', 'reset'):
            h = await self.host()
            await h.transfer_storage_item(h.transfer_body())
            old_zone = h.client.zone
            if dimension == 'epoch':
                h.epoch += 1
            elif dimension == 'client':
                h.client = client()
            elif dimension == 'world':
                h.world = deepcopy(h.world)
            elif dimension == 'zone':
                h.client.zone = FakeConnection()
            elif dimension == 'entry':
                h.entry_generation += 1
            else:
                h.reset_storage_entry()
            before = deepcopy(h.world)
            h.skill_rx_seq += 1
            h.observe_storage_pocket(b'bad')
            await self.expire(h)
            self.assertEqual(h.world, before)
            self.assertEqual(old_zone.aborts, 0)
            self.assertEqual(h.client.zone.aborts, 0)

    async def test_id_capacity_and_deep_copy_views(self):
        h = await self.host()
        for index in range(256):
            obj = h.transfer_body(str(index))
            await h.transfer_storage_item(obj)
            h.receive(b'\xf8\x05\x05')
        with self.assertRaises(ValueError):
            await h.transfer_storage_item(h.transfer_body('overflow'))
        self.assertEqual(len(h.storage_operations_view()), 256)
        obj = h.transfer_body('0')
        self.assertEqual((await h.transfer_storage_item(obj))['status'], 'rejected')
        view = h.storage_operation_view()
        view['expected_source']['count'] = 999
        self.assertEqual(h.storage_operation_view()['expected_source']['count'], 2)
        h.storage_operations_view()[0]['status'] = 'confirmed'
        self.assertEqual(h.storage_operations_view()[0]['status'], 'rejected')


if __name__ == '__main__':
    unittest.main()
