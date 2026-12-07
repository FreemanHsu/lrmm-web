"""Offline adapter/write-guard races, authoritative reduction, no networking."""
import _paths
import asyncio
from copy import deepcopy
from types import SimpleNamespace
import struct
import unittest
from unittest.mock import patch

from client import ProtocolError
from gameplay import inventory_delta
from ordinary_pickup_session import OrdinaryPickupSession
from test_ordinary_pickup import row, drop


def delta(record):
    return b'\x85' + bytes([record['slot'], 1]) + struct.pack('<HHBBIBB', *(
        record[k] for k in ('item', 'count', 'option', 'option_level', 'duration',
                            'synergy', 'synergy_level')))


class FakeClient:
    def __init__(self):
        self.zone = object()
        self.character = {'slot': 2, 'name': 'offline'}
        self.sent = []
        self.before_guard = None
        self.after_guard = None

    async def send_guarded(self, payload, guard):
        if self.before_guard:
            await self.before_guard()
        if not guard():
            raise ProtocolError('write guard refused')
        self.sent.append(payload)
        if self.after_guard:
            await self.after_guard()


class Host(OrdinaryPickupSession):
    def __init__(self):
        self.init_ordinary_pickup()
        self.epoch, self.entry_generation, self.skill_rx_seq = 1, 3, 100
        self.client = FakeClient()
        self.owner_pet_context = object()
        self.owner_current = True
        self.ready = True
        self.request_lock = asyncio.Lock()
        self.inventory_intent = None
        self.inventory_requests = {}
        self.seen = {0x66, 0x68}
        self.pending = None
        self.dialog_session = SimpleNamespace(pending=None, uncertain=False)
        self.motion_proof, self.motion_attack_tainted = True, False
        self.latest = {0: dict(cell=[12, 13], target=[12, 13])}
        self.width = self.height = 32
        self.flags = bytes(32 * 32)
        self.skill_busy = self.shop_busy = False
        self.events, self.timers = [], []
        self.recoveries = 0
        self.world = dict(player=dict(entity_id=22, name='offline', hp=22, status=0, gold=4100),
            inventory=dict(pocket={}, equipment={}), drops={'7': drop()}, pickup_pending={},
            pets_snapshot_complete=True, skills_snapshot_complete=True,
            skills=[], skill_points=1, quests={'1': 1}, inventory_operation=None,
            combat={'target': None})

    def inventory_history_owner(self):
        return (self.world['player']['name'], self.client.character['slot'])

    def _owner_pet_current(self):
        return self.owner_current

    def _storage_item_assets(self):
        return dict(gold=self.world['player']['gold'], equipment=self.world['inventory']['equipment'], pets={})

    def check_skill_idle(self):
        if self.skill_busy:
            raise ValueError('skill busy')

    def check_shop_idle(self):
        if self.shop_busy:
            raise ValueError('shop busy')

    def start_inventory_history(self, operation):
        self.history_started = operation

    def remember_inventory_history(self, operation, result):
        self.history_result = deepcopy(result)

    def finish_inventory(self, status):
        operation = self.inventory_intent
        if status in ('unconfirmed', 'conflict'):
            operation.finish(status)
        result = operation.public()
        self.inventory_requests[operation.request_id] = deepcopy(result)
        self.world['inventory_operation'] = deepcopy(result)
        self.world['pickup_pending'].pop(str(operation.drop['id']), None)
        if status in ('confirmed', 'rejected'):
            self.inventory_intent = None
        self.emit('inventory_operation', operation=result)

    def emit(self, kind, **fields):
        self.events.append((kind, deepcopy(fields)))

    def reconcile_inventory(self):
        self.recoveries += 1
        self.ready = False

    def task(self, coroutine):
        self.timers.append(coroutine)

    def apply(self, body):
        self.skill_rx_seq += 1
        if body[0] == 0x85:
            slot, item = inventory_delta(body)
            if item:
                self.world['inventory']['pocket'][str(slot)] = item
            else:
                self.world['inventory']['pocket'].pop(str(slot), None)
        elif body[0] == 0x87:
            self.world['drops'].pop(str(int.from_bytes(body[3:], 'little')), None)
            self.world['pickup_pending'].pop(str(int.from_bytes(body[3:], 'little')), None)
        self.observe_ordinary_pickup(body)
        self.check_ordinary_pickup_continuity()


class OrdinaryPickupSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.h = Host()
        for name in ('open_connection', 'start_server'):
            blocker = patch('asyncio.' + name, side_effect=AssertionError('offline only'))
            blocker.start(); self.addCleanup(blocker.stop)

    async def asyncTearDown(self):
        for timer in self.h.timers:
            timer.close()

    def obj(self, **fields):
        return dict(dict(epoch=1, request_id='ordinary-one', expected=drop()), **fields)

    def ack(self, actor=22, kind=3, identity=7):
        return b'\x87' + struct.pack('<HH', kind << 13 | actor, identity)

    async def complete(self):
        await self.h.pickup_item(self.obj())
        self.h.apply(delta(row()))
        self.h.apply(self.ack())

    async def test_dual_proof_both_orders_updates_actual_world(self):
        for reverse in (False, True):
            if reverse:
                for timer in self.h.timers: timer.close()
                self.h = Host()
            result = await self.h.pickup_item(self.obj())
            self.assertEqual(result['status'], 'pending')
            packets = [delta(row(option=8)), self.ack()]
            if reverse: packets.reverse()
            self.h.apply(packets[0])
            self.assertIsNotNone(self.h.inventory_intent)
            self.h.apply(packets[1])
            self.assertEqual(self.h.world['inventory_operation']['status'], 'confirmed')
            self.assertEqual(self.h.world['inventory']['pocket']['4']['option'], 8)
            self.assertEqual(self.h.client.sent, [b'\x81\x07\x00'])
            self.assertFalse(self.h.world['pickup_pending'])
            self.assertEqual(self.h.recoveries, 0)

    async def test_same_uuid_returns_receipt_without_gate_or_send(self):
        await self.complete()
        self.h.ready = False; self.h.skill_busy = True
        result = await self.h.pickup_item(self.obj())
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(len(self.h.client.sent), 1)
        with self.assertRaises(ValueError):
            await self.h.pickup_item(self.obj(expected=drop(generation=10)))

    async def test_exact_request_and_strict_epoch(self):
        for obj in ({'epoch': 1, 'drop_id': 7}, self.obj(epoch=True),
                    self.obj(extra=1), self.obj(expected=drop(kind=False))):
            with self.assertRaises(ValueError):
                await self.h.pickup_item(obj)
        self.assertEqual(self.h.client.sent, [])

    async def test_admission_gates(self):
        mutations = [lambda h: setattr(h, 'skill_busy', True),
                     lambda h: setattr(h, 'shop_busy', True),
                     lambda h: setattr(h, 'pending', {}),
                     lambda h: h.world['combat'].update(target='4:1'),
                     lambda h: h.world['player'].update(hp=0),
                     lambda h: h.world['drops']['7'].update(generation=10),
                     lambda h: setattr(h, 'motion_attack_tainted', True),
                     lambda h: h.latest[0].update(target=[17, 13]),
                     lambda h: h.world.update(pets_snapshot_complete=False),
                     lambda h: setattr(h, 'owner_current', False),
                     lambda h: h.world['pickup_pending'].update({'8': 1}),
                     lambda h: setattr(h.dialog_session, 'uncertain', True)]
        for mutation in mutations:
            h = Host(); mutation(h)
            with self.assertRaises(ValueError):
                await h.pickup_item(self.obj())
            self.assertEqual(h.client.sent, [])

    async def test_write_guard_rechecks_generation_inventory_equipment_and_gates(self):
        mutations = [lambda h: h.world['drops']['7'].update(generation=10),
                     lambda h: h.world['inventory']['pocket'].update({'4': row()}),
                     lambda h: h.world['inventory']['equipment'].update({'1': row(1)}),
                     lambda h: h.world['player'].update(gold=4101),
                     lambda h: setattr(h, 'skill_busy', True),
                     lambda h: setattr(h, 'shop_busy', True),
                     lambda h: h.latest[0].update(target=[20, 20])]
        for mutation in mutations:
            h = Host()
            async def change(): mutation(h)
            h.client.before_guard = change
            result = await h.pickup_item(self.obj())
            self.assertEqual(result['status'], 'unconfirmed')
            self.assertEqual(h.client.sent, [])
            self.assertEqual(h.recoveries, 1)

    async def test_epoch_changes_while_waiting_request_lock(self):
        await self.h.request_lock.acquire()
        task = asyncio.create_task(self.h.pickup_item(self.obj()))
        await asyncio.sleep(0)
        self.h.epoch = 2
        self.h.request_lock.release()
        with self.assertRaises(ValueError): await task
        self.assertEqual(self.h.client.sent, [])

    async def test_before_write_packet_is_not_ack(self):
        async def incoming():
            self.h.apply(delta(row()))
            self.h.apply(self.ack())
        self.h.client.before_guard = incoming
        result = await self.h.pickup_item(self.obj())
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(self.h.client.sent, [])
        self.assertEqual(self.h.world['inventory']['pocket']['4'], row())

    async def test_shared_assets_conflict_before_dual_confirmation(self):
        await self.h.pickup_item(self.obj())
        self.h.apply(delta(row()))
        self.h.world['player']['gold'] += 1
        self.h.apply(self.ack())
        self.assertEqual(self.h.world['inventory_operation']['status'], 'conflict')
        self.assertEqual(self.h.recoveries, 1)

    async def test_unobserved_pocket_mutation_cannot_confirm_on_87(self):
        await self.h.pickup_item(self.obj())
        self.h.apply(delta(row()))
        self.h.world['inventory']['pocket']['5'] = row(5, item=107)
        self.h.apply(self.ack())
        self.assertEqual(self.h.world['inventory_operation']['status'], 'conflict')
        self.assertEqual(self.h.recoveries, 1)

    async def test_rejection_and_partial_rejection(self):
        for partial in (False, True):
            if partial:
                for timer in self.h.timers: timer.close()
                self.h = Host()
            await self.h.pickup_item(self.obj())
            if partial: self.h.apply(self.ack())
            self.h.apply(b'\x86')
            self.assertEqual(self.h.world['inventory_operation']['status'], 'conflict' if partial else 'rejected')
            self.assertEqual(self.h.recoveries, int(partial))

    async def test_target_reuse_other_actor_and_visibility_removal(self):
        for cause in ('reuse', 'other', '71', '77'):
            for timer in self.h.timers: timer.close()
            self.h = Host()
            await self.h.pickup_item(self.obj())
            if cause == 'reuse':
                self.h.world['drops']['7']['generation'] += 1
                self.h.apply(b'\x70')
            elif cause == 'other':
                self.h.apply(self.ack(actor=23))
            else:
                self.h.world['drops'].pop('7')
                self.h.apply(bytes([int(cause, 16), 7, 0]))
            self.assertEqual(self.h.world['inventory_operation']['status'],
                             'conflict' if cause in ('reuse', 'other') else 'unconfirmed')
            self.assertEqual(self.h.recoveries, 1)

    async def test_timeout_preserves_partial_and_does_not_resend(self):
        await self.h.pickup_item(self.obj())
        self.h.apply(delta(row()))
        timer = self.h.timers.pop()
        async def immediately(_): pass
        with patch('ordinary_pickup_session.asyncio.sleep', immediately): await timer
        self.assertEqual(self.h.world['inventory_operation']['status'], 'unconfirmed')
        self.h.apply(self.ack())
        self.assertEqual(self.h.world['inventory_operation']['status'], 'unconfirmed')
        self.assertEqual(len(self.h.client.sent), 1)

    async def test_same_entry_full_snapshot_never_ack(self):
        await self.h.pickup_item(self.obj())
        self.h.apply(self.ack())
        self.h.world['inventory']['pocket'] = {'4': row()}
        self.h.apply(b'\x68')
        self.assertEqual(self.h.world['inventory_operation']['status'], 'unconfirmed')

    async def test_new_entry_cannot_complete_old_or_be_closed_by_old_timer(self):
        await self.h.pickup_item(self.obj())
        old = self.h._ordinary_pickup_watch['pure']
        self.h.finish_inventory('unconfirmed')
        self.h.epoch += 1; self.h.world = deepcopy(self.h.world)
        self.h.inventory_intent = None; self.h.inventory_requests = {}
        self.h.world['inventory_operation'] = None
        self.h.apply(delta(row())); self.h.apply(self.ack())
        timer = self.h.timers.pop()
        async def immediately(_): pass
        with patch('ordinary_pickup_session.asyncio.sleep', immediately): await timer
        self.assertEqual(old.status, 'unconfirmed')
        self.assertIsNone(self.h.world['inventory_operation'])
        self.assertEqual(self.h.recoveries, 0)

    async def test_late_failure_after_both_proofs_does_not_erase_success(self):
        async def reply_and_fail():
            self.h.apply(delta(row())); self.h.apply(self.ack())
            raise OSError('drain late failure')
        self.h.client.after_guard = reply_and_fail
        result = await self.h.pickup_item(self.obj())
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(self.h.recoveries, 0)

    async def test_cancel_before_and_after_write_seals_and_recovers(self):
        for queued in (False, True):
            self.h = Host()
            entered = asyncio.Event()
            async def pause():
                entered.set(); await asyncio.Event().wait()
            if queued: self.h.client.before_guard = pause
            else: self.h.client.after_guard = pause
            task = asyncio.create_task(self.h.pickup_item(self.obj()))
            await entered.wait(); task.cancel()
            with self.assertRaises(asyncio.CancelledError): await task
            self.assertEqual(len(self.h.client.sent), 0 if queued else 1)
            self.assertEqual(self.h.world['inventory_operation']['status'], 'unconfirmed')
            self.assertEqual(self.h.recoveries, 1)

    async def test_terminal_late_contradiction_recovers_without_rewriting_status(self):
        await self.complete()
        self.h.apply(b'\x86')
        receipt = self.h.world['inventory_operation']
        self.assertEqual(receipt['status'], 'confirmed')
        self.assertTrue(receipt['recovery_required'])
        self.assertTrue(self.h.history_result['recovery_required'])
        self.assertEqual(self.h.recoveries, 1)

    async def test_new_independent_asset_receipt_retires_terminal_even_if_pending_cleared(self):
        await self.complete()
        self.h.shop_purchase_requests = {'later-purchase': {'status': 'confirmed'}}
        self.h.world['player']['gold'] -= 10
        self.h.apply(delta(row(5, item=3704)))
        self.assertIsNone(self.h._ordinary_pickup_watch)
        self.assertEqual(self.h.recoveries, 0)
        self.assertEqual(self.h.world['inventory_operation']['status'], 'confirmed')

    async def test_new_inventory_action_retires_watch_explicitly(self):
        await self.complete()
        self.h.retire_ordinary_pickup_watch()
        self.h.apply(delta(row(4, count=2)))
        self.assertEqual(self.h.recoveries, 0)

    async def test_context_replacement_while_sending_only_seals_old_receipt(self):
        old_requests = self.h.inventory_requests
        async def replace():
            self.h.epoch += 1
            self.h.world = deepcopy(self.h.world)
            self.h.inventory_requests = {}
            self.h.inventory_intent = None
            self.h.world['inventory_operation'] = None
        self.h.client.before_guard = replace
        result = await self.h.pickup_item(self.obj())
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(old_requests['ordinary-one']['status'], 'unconfirmed')
        self.assertEqual(self.h.inventory_requests, {})
        self.assertEqual(self.h.recoveries, 0)


if __name__ == '__main__':
    unittest.main()
