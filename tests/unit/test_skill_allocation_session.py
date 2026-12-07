"""Offline 48 session with real Connection lock; no network or live assets.

Until root wires the production dispatcher, only 47 projection and observer
routing are supplied by this test adapter. Existing packets use production.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

from standalone import StandaloneBridge
from skill_allocation import allocation_result
from skill_allocation_session import SkillAllocationSession
import test_standalone
import test_pet_summon_session as fixture
from test_owner_pet_session import packet, stats as pet_stats, delta as pet_delta

PRODUCTION_WIRED = issubclass(StandaloneBridge, SkillAllocationSession)
BaseBridge = (StandaloneBridge if PRODUCTION_WIRED else
              type('AllocationSessionBridge', (SkillAllocationSession, StandaloneBridge), {}))


class AllocationBridge(BaseBridge):
    def _skill_allocation_profile(self, skill):
        if type(skill) is int and skill in (1, 2):
            return dict(skill=skill, max_level=3, thresholds=[3, 8, 16])
        return None

    async def on_packet(self, body, timestamp):
        if PRODUCTION_WIRED:
            return await super().on_packet(body, timestamp)
        if body[0] == 0x47:
            if self.phase != 'online':
                return
            self.skill_rx_seq += 1
            try:
                result = allocation_result(body)
            except ValueError:
                pass
            else:
                changes = {row['skill']: row for row in result['success']}
                self.world['skills'] = [deepcopy(changes.get(row['skill'], row))
                                        for row in self.world['skills']]
        else:
            await super().on_packet(body, timestamp)
        if self.world:
            self.observe_skill_allocation(body, self.skill_rx_seq)
            self.check_skill_allocation_continuity()


def success(skill=1, level=2, allocated=8):
    return b'\x47\x00\x01' + struct.pack('<BBH', skill, level, allocated) + b'\xde\xad\xbe\xef\x00'


def balance(points):
    return b'\x46' + struct.pack('<H', points)


class SkillAllocationSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', AllocationBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        await self.b.on_packet(packet(storage=0, slot=2), 101)
        rows = b''.join(struct.pack('<BBH4x', *row) for row in ((1, 1, 3), (2, 0, 0)))
        await self.receive(b'\x4a\x02' + rows)
        await self.receive(balance(30))
        self.frames.clear()
        self.aborted = False
        self.obj = dict(epoch=self.b.epoch, request_id='allocation', skill=1, points=5,
                        expected=dict(level=1, allocated_sp=3, skill_points=30))
        self.sent = []
        original = self.b.client.send_guarded

        async def send(payload, guard):
            def recorded():
                allowed = guard()
                if allowed:
                    self.sent.append(payload)
                return allowed
            return await original(payload, recorded)
        self.b.client.send_guarded = send

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self, body):
        await self.b.on_packet(body, 110 + self.b.skill_rx_seq)

    async def submit(self, **changes):
        return await self.b.allocate_skill_points(self.obj | changes)

    def result(self):
        return self.b.skill_allocation_operation_view()

    async def expire(self):
        with patch('skill_allocation_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()

    async def queued(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(30):
            if self.b.skill_allocation_pending is not None:
                break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.skill_allocation_pending)
        return lock, task

    async def test_server_46_then_47_confirms_single_write_no_4a_or_prediction(self):
        before = deepcopy(self.b.world)
        self.assertEqual((await self.submit())['status'], 'pending')
        self.assertEqual(self.b.world, before)
        self.assertEqual(self.sent, [bytes.fromhex('480100010500')])
        await self.receive(balance(25))
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(success())
        result = self.result()
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(self.b.world['skills'][1], before['skills'][1])
        self.assertEqual((await self.submit()), result)
        self.assertEqual(self.b.skill_allocation_operations_view(), [result])
        self.b.check_shop_idle()
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)
        result['observed']['result']['success'][0]['level'] = 9
        self.assertEqual(self.result()['observed']['result']['success'][0]['level'], 2)
        self.assertNotIn('deadbeef', str(self.result()))

    async def test_47_first_original_balance_then_consumption_confirms(self):
        await self.submit()
        await self.receive(success())
        await self.receive(balance(30))
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(balance(25))
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_unchanged_level_and_maximum_clipping_are_actual_receipts(self):
        await self.submit(points=1)
        await self.receive(balance(29))
        await self.receive(success(level=1, allocated=4))
        self.assertEqual(self.result()['status'], 'confirmed')
        await self.submit(request_id='cap', points=20,
                          expected=dict(level=1, allocated_sp=4, skill_points=29))
        await self.receive(balance(17))
        await self.receive(success(level=3, allocated=16))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['observed']['skill_points'], 17)
        self.assertEqual(len(self.frames), 2)

    async def test_known_refusals_release_gate_without_consumption(self):
        for i, body in enumerate((b'\x47\x01', b'\x47\x00\x00\x01\x01\x02')):
            await self.submit(request_id=f'refusal{i}')
            await self.receive(body)
            self.assertEqual(self.result()['status'], 'rejected')
            self.assertEqual(self.b.world['skill_points'], 30)
            self.b.check_shop_idle()
        self.assertFalse(self.aborted)

    async def test_refusal_after_consumption_conflicts(self):
        await self.submit()
        await self.receive(balance(25))
        await self.receive(b'\x47\x01')
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['skill_points'], 25)

    async def test_unknown_reason_conflicts_without_discarding_reason(self):
        await self.submit()
        await self.receive(b'\x47\x00\x00\x01\x01\xff')
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.result()['observed']['result']['failure'][0]['reason'], 255)
        self.assertTrue(self.aborted)

    async def test_schema_and_expected_errors_write_nothing(self):
        for change in ({'epoch': True}, {'epoch': 2**53}, {'request_id': ''}, {'flag': 0},
                       {'count': 1}, {'profile': {}}, {'skill': True}, {'skill': []},
                       {'skill': 3}, {'points': True}, {'points': 0}, {'points': 31},
                       {'expected': {}}, {'expected': self.obj['expected'] | {'level': 0}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.submit(**change)
        for field in self.obj:
            with self.subTest(field=field), self.assertRaises(ValueError):
                await self.b.allocate_skill_points({k: v for k, v in self.obj.items() if k != field})
        self.assertEqual(self.frames, [])

    async def test_same_id_parallel_cache_and_different_semantics(self):
        first, second = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(first, second)
        for change in ({'points': 4}, {'skill': 2}, {'request_id': 'other'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.submit(**change)
        self.assertEqual(len(self.frames), 1)

    async def test_256_receipts_are_not_evicted(self):
        first = None
        for index in range(256):
            request = self.obj | {'request_id': f'bounded{index}'}
            await self.b.allocate_skill_points(request)
            await self.receive(b'\x47\x01')
            first = first or request
        self.assertEqual(len(self.b.skill_allocation_requests), 256)
        self.assertEqual((await self.b.allocate_skill_points(first))['status'], 'rejected')
        with self.assertRaisesRegex(ValueError, '上限'):
            await self.submit(request_id='overflow')
        self.assertEqual(len(self.frames), 256)

    async def test_shared_gates_and_complete_snapshot(self):
        for owner, field in ((self.b, 'growth_pending'), (self.b, 'equipment_pending'),
                             (self.b, 'shop_sale_pending'), (self.b, 'shop_purchase_intent'),
                             (self.b, 'skill_intent'), (self.b, 'pending'),
                             (self.b, 'inventory_intent'), (self.b, 'pet_revive_scroll_pending'),
                             (self.b.dialog_session, 'pending'), (self.b.shop_session, 'pending')):
            with self.subTest(field=field), patch.object(owner, field, object()), self.assertRaises(ValueError):
                await self.submit()
        with patch.dict(self.b.world, {'skills_snapshot_complete': False}), self.assertRaises(ValueError):
            await self.submit()
        self.assertEqual(self.frames, [])
        await self.submit()
        with self.assertRaises(ValueError):
            self.b.check_shop_idle()
        with self.assertRaises(ValueError):
            await self.b.allocate_player_stat(dict(epoch=self.b.epoch, request_id='growth',
                attribute='power', expected={k: deepcopy(self.b.world['player'].get(k))
                                            for k in ('level', 'free_points', 'stats')}))

    async def test_no_original_alive_mp_hero_level_distance_gate(self):
        self.b.world['player'].update(hp=0, status=1, level=0, mp=0)
        self.b.motion_proof = False
        self.b.latest[0]['cell'] = [200, 200]
        self.assertEqual((await self.submit())['status'], 'pending')
        self.assertEqual(len(self.frames), 1)

    async def test_actual_lock_rechecks_unselected_skill_preimage_zero_bytes(self):
        lock, task = await self.queued()
        self.b.world['skills'][1]['allocated_sp'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_actual_write_floor_ignores_queued_receipt(self):
        lock, task = await self.queued()
        await self.receive(balance(30))
        floor = self.b.skill_rx_seq
        lock.release()
        await task
        self.assertEqual(self.b.skill_allocation_pending['sequence'], floor)
        self.b.observe_skill_allocation(success(), floor)
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(balance(25))
        await self.receive(success())
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_legitimate_role_pet_bc_bd_can_evolve(self):
        await self.submit()
        player = self.b.world['player']
        await self.receive(struct.pack('<BB14HHB', 0xbc, 3, *player['stats'], 2, player['budget']))
        await self.receive(struct.pack('<BBBH', 0xbd, 3, 11, 45))
        await self.receive(pet_stats())
        await self.receive(pet_delta(index=11, value=45))
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(balance(25))
        await self.receive(success())
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_frozen_inventory_change_cannot_be_confirmed_by_47(self):
        await self.submit()
        await self.receive(balance(25))
        self.b.world['inventory']['pocket']['0'] = {'unexpected': 1}
        await self.receive(success())
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_continuity_catches_gp_identity_skill_and_balance_changes(self):
        await self.submit()
        self.b.world['player']['gold'] += 1
        self.b.check_skill_allocation_continuity()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_independent_growth_and_full_snapshot_cannot_supply_ack(self):
        await self.submit()
        self.b.observe_skill_allocation(b'\xb8\x03', self.b.skill_rx_seq + 1)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_full4a_even_unchanged_is_a_new_snapshot_not_confirmation(self):
        await self.submit()
        rows = b''.join(struct.pack('<BBH4x', row['skill'], row['level'], row['allocated_sp'])
                        for row in self.b.world['skills'])
        await self.receive(bytes((0x4a, len(self.b.world['skills']))) + rows)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_missing_receipt_timeout_and_late_packets_never_resend(self):
        await self.submit()
        await self.receive(success())
        await self.expire()
        result = self.result()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        await self.receive(balance(25))
        self.assertEqual(self.result(), result)
        self.assertEqual(len(self.frames), 1)

    async def test_terminal_success_before_drain_error_wins(self):
        async def confirm_fail():
            await self.receive(balance(25))
            await self.receive(success())
            raise OSError('late synthetic drain error')
        self.drain_hook = confirm_fail
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_refusal_before_drain_timeout_wins(self):
        async def refuse_block():
            await self.receive(b'\x47\x01')
            await asyncio.Event().wait()
        self.drain_hook = refuse_block
        with patch('skill_allocation_session.SEND_TIMEOUT', .01):
            self.assertEqual((await self.submit())['status'], 'rejected')
        self.assertFalse(self.aborted)

    async def test_send_timeout_unknown_one_write(self):
        async def block():
            await asyncio.Event().wait()
        self.drain_hook = block
        with patch('skill_allocation_session.SEND_TIMEOUT', .01):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_cancelled_send_unknown_and_owned_zone_only(self):
        entered = asyncio.Event()
        async def block():
            entered.set()
            await asyncio.Event().wait()
        self.drain_hook = block
        task = asyncio.create_task(self.submit())
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_old_epoch_revoke_keeps_latest_unknown_history_and_timer_is_inert(self):
        await self.submit()
        operation = self.b.skill_allocation_pending
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.invalidate_shop_purchase()
        self.b.entry_generation += 1
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.b.skill_allocation_operations_view(), [])
        count = len(self.b.events)
        self.aborted = False
        await self.expire()
        self.b._recover_skill_allocation(operation)
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.b.events), count)
        self.b.world['player']['name'] = 'different-character'
        self.b.reset_shop_purchase_entry()
        self.assertIsNone(self.result())

    async def test_replaced_owner_waiting_on_lock_has_no_write_or_abort(self):
        lock, task = await self.queued()
        self.b.invalidate_shop_purchase()
        self.b.entry_generation += 1
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        count = len(self.b.events)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.b.events), count)

    async def test_malformed_47_is_unknown_without_partial_world_change(self):
        await self.submit()
        before = deepcopy(self.b.world['skills'])
        await self.receive(success()[:-1])
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.b.world['skills'], before)
        self.assertTrue(self.aborted)

    async def test_missing_skill_in_47_is_conflict(self):
        await self.submit()
        await self.receive(b'\x47\x00\x00\x00')
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_different_skill_47_keeps_authoritative_change_but_conflicts(self):
        await self.submit()
        await self.receive(success(skill=2, level=1, allocated=3))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.b.world['skills'][1]['allocated_sp'], 3)
        self.assertTrue(self.aborted)

    async def test_only_46_never_confirms(self):
        await self.submit()
        await self.receive(balance(25))
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.b.world['skill_points'], 25)
        self.assertTrue(self.aborted)

    async def test_learning49_never_confirms_existing_allocation(self):
        await self.submit()
        self.b.observe_skill_allocation(b'\x49', self.b.skill_rx_seq + 1)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_xp_b6_even_same_value_is_an_independent_growth_path(self):
        await self.submit()
        self.b.observe_skill_allocation(b'\xb6\x03', self.b.skill_rx_seq + 1)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_silent_unselected_skill_change_is_conflict(self):
        await self.submit()
        self.b.world['skills'][1]['allocated_sp'] += 1
        self.b.check_skill_allocation_continuity()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_guard_rechecks_gp_and_profile_under_connection_lock(self):
        lock, task = await self.queued()
        self.b.world['player']['gold'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_zero_bytes_if_profile_changes_before_actual_write(self):
        lock, task = await self.queued()
        with patch.object(self.b, '_skill_allocation_profile', return_value=None):
            lock.release()
            self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_old_timer_cannot_change_next_request_in_same_entry(self):
        await self.submit()
        old_timer = self.timers.pop()
        await self.receive(b'\x47\x01')
        await self.submit(request_id='next')
        result = self.result()
        with patch('skill_allocation_session.REPLY_TIMEOUT', 0):
            await old_timer
        self.assertEqual(self.result(), result)
        self.assertEqual(result['request_id'], 'next')
        self.assertFalse(self.aborted)

    async def test_replaced_zone_during_drain_is_not_aborted_or_mutated(self):
        async def replace():
            self.b.invalidate_shop_purchase()
            self.b.client.zone = object()
            self.b.world = deepcopy(self.b.world)
            self.b.entry_generation += 1
            self.b.reset_shop_purchase_entry()
            self.b.reset_owner_pet_entry()
            self.after_replacement = deepcopy(self.b.world), len(self.b.events)
        self.drain_hook = replace
        self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertFalse(self.aborted)
        self.assertEqual((self.b.world, len(self.b.events)), self.after_replacement)
