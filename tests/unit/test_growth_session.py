"""Offline growth session + real Connection lock; no live assets or traffic.

Root integration now uses the production GrowthSession MRO and packet hooks.
No observer or dispatcher is replaced by the test.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

from standalone import StandaloneBridge
import test_standalone
import test_pet_summon_session as fixture
from test_owner_pet_session import packet, stats as pet_stats, delta as pet_delta


class GrowthBridge(StandaloneBridge):
    pass


class GrowthSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', GrowthBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        await self.b.on_packet(packet(storage=0, slot=2), 101)
        self.b.world['player']['level'] = 3
        await self.receive(self.bc(points=3))
        self.frames.clear()
        self.aborted = False
        self.obj = dict(epoch=self.b.epoch, request_id='growth', attribute='power',
                        expected={k: deepcopy(self.b.world['player'][k])
                                  for k in ('level', 'free_points', 'stats')})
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

    async def submit(self, **changes):
        return await self.b.allocate_player_stat(self.obj | changes)

    def result(self):
        return self.b.growth_operation_view()

    async def receive(self, body):
        await self.b.on_packet(body, 110 + self.b.skill_rx_seq)

    def bc(self, points=None, changed=False):
        player = self.b.world['player']
        values = list(player['stats'])
        if changed:
            # Actual derived stats need not be one selected field +1.
            values[1] += 7
            values[4] += 3
            values[10] = values[12] = 200
            values[11] = values[13] = 100
        return struct.pack('<BB14HHB', 0xbc, 3, *values,
                           player.get('free_points', 0) if points is None else points,
                           player['budget'])

    async def test_finished_attack_without_position_proof_can_allocate_nonspatial_stats(self):
        self.b.motion_proof = False
        self.b.motion_attack_tainted = True
        self.b.latest[0].update(position_valid=False, position_requires_resync=True)
        self.assertEqual((await self.submit())['status'], 'pending')
        await self.receive(self.bc(points=2, changed=True))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.sent, [b'\xbb\x03\x01'])
        self.assertFalse(self.b.motion_proof)
        self.assertTrue(self.b.motion_attack_tainted)

    async def test_nonspatial_growth_still_blocks_active_combat_and_pending_movement(self):
        self.b.world['combat']['target'] = '4:16'
        with self.assertRaises(ValueError): await self.submit()
        self.b.world['combat']['target'] = None
        self.b.pending = {'target': [1, 2]}
        with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.sent, [])

    async def expire(self):
        with patch('growth_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()

    async def queued(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(30):
            if self.b.growth_pending is not None:
                break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.growth_pending)
        return lock, task

    async def test_exact_one_write_and_server_consumption_receipt(self):
        before = deepcopy(self.b.world)
        self.assertEqual((await self.submit())['status'], 'pending')
        self.assertEqual(self.sent, [b'\xbb\x03\x01'])
        self.assertEqual(self.b.world, before)
        await self.receive(self.bc(points=2, changed=True))
        result = self.result()
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(result['observed']['free_points'], 2)
        self.assertEqual(result['observed']['stats'], self.b.world['player']['stats'])
        self.assertEqual((await self.submit()), result)
        self.assertIsNone(self.b.growth_pending)
        self.b.check_shop_idle()
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.growth_operations_view(), [result])
        result['observed']['stats'][0] = 65535
        self.assertNotEqual(self.result()['observed']['stats'][0], 65535)
        self.assertEqual([e['type'] for e in self.b.events][-1], 'growth_operation')

    async def test_unchanged_points_and_bd_remain_pending_pet_stats_are_legal(self):
        await self.submit()
        await self.receive(self.bc(points=3))
        await self.receive(struct.pack('<BBBH', 0xbd, 3, 11, 45))
        await self.receive(pet_stats())
        await self.receive(pet_delta(index=11, value=45))
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.aborted)
        await self.receive(self.bc(points=2, changed=True))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['pets']['0:2']['stats'][11], 45)

    async def test_schema_expected_and_enumeration_invalid_write_nothing(self):
        changes = [{'epoch': True}, {'epoch': 2**53}, {'request_id': ''}, {'count': 1},
                   {'attribute': 1}, {'attribute': True}, {'attribute': 'POWER'},
                   {'attribute': 'hp'}, {'expected': {}}, {'expected': self.obj['expected'] | {'free_points': 0}}]
        for key in ('level', 'free_points'):
            changes += [{'expected': self.obj['expected'] | {key: value}}
                        for value in (True, 0, -1, 65536, 1.0)]
        for stats in ([1]*13, [1]*15, [True]*14, [1.0]*14, [65536]*14):
            changes.append({'expected': self.obj['expected'] | {'stats': stats}})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.submit(**change)
        for field in self.obj:
            with self.subTest(missing=field), self.assertRaises(ValueError):
                await self.b.allocate_player_stat({k: v for k, v in self.obj.items() if k != field})
        self.assertEqual(self.frames, [])

    async def test_all_four_enums_have_fixed_body(self):
        for i, attribute in enumerate(('power', 'quick', 'accuracy', 'luck'), 1):
            expected = {k: deepcopy(self.b.world['player'][k]) for k in ('level', 'free_points', 'stats')}
            if expected['free_points'] == 0:
                await self.receive(self.bc(points=1))
                expected['free_points'] = 1
            await self.submit(request_id=f'growth{i}', attribute=attribute, expected=expected)
            self.assertEqual(self.sent[-1], bytes((0xbb, 3, i)))
            await self.receive(self.bc(points=expected['free_points'] - 1))
            self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len(self.frames), 4)

    async def test_same_id_concurrent_replay_changed_payload_and_other_id(self):
        first, second = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(first, second)
        for change in ({'attribute': 'luck'}, {'request_id': 'another'},
                       {'expected': self.obj['expected'] | {'level': 4}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.submit(**change)
        self.assertEqual(len(self.frames), 1)

    async def test_cache_bound_preserves_old_receipts_without_eviction(self):
        await self.receive(self.bc(points=256))
        for i in range(256):
            expected = {k: deepcopy(self.b.world['player'][k]) for k in ('level', 'free_points', 'stats')}
            request = self.obj | dict(request_id=f'growth{i}', expected=expected)
            await self.b.allocate_player_stat(request)
            await self.receive(self.bc(points=255-i))
            if i == 0:
                first = request
        self.assertEqual(len(self.b.growth_requests), 256)
        self.assertEqual((await self.b.allocate_player_stat(first))['status'], 'confirmed')
        await self.receive(self.bc(points=1))
        with self.assertRaisesRegex(ValueError, '上限'):
            await self.submit(request_id='overflow', expected=self.obj['expected'] | {'free_points': 1})
        self.assertEqual(len(self.frames), 256)

    async def test_shared_pending_gates_both_directions(self):
        checks = [(self.b, 'equipment_pending', object()), (self.b, '_equipment_uncertain', True),
                  (self.b, 'shop_purchase_intent', object()), (self.b, 'shop_sale_pending', object()),
                  (self.b, 'skill_intent', object()), (self.b, 'pet_revive_scroll_pending', object()),
                  (self.b, 'pending', object()), (self.b, 'inventory_intent', object()),
                  (self.b.dialog_session, 'pending', object()), (self.b.shop_session, 'pending', object())]
        for owner, field, value in checks:
            with self.subTest(field=field), patch.object(owner, field, value), self.assertRaises(ValueError):
                await self.submit()
        for container, key, value in [(self.b.world['combat'], 'target', '4:1'),
                                      (self.b.world, 'pickup_pending', {'1': {}}),
                                      (self.b.world['player'], 'hp', 0),
                                      (self.b.world, 'skills_snapshot_complete', False)]:
            with self.subTest(key=key), patch.dict(container, {key: value}), self.assertRaises(ValueError):
                await self.submit()
        self.assertEqual(self.frames, [])
        await self.submit()
        for check in (self.b.check_shop_idle, self.b.check_shop_purchase_idle):
            with self.assertRaisesRegex(ValueError, '加点'):
                check()
        with self.assertRaises(ValueError):
            await self.b.equip_item(dict(epoch=self.b.epoch, request_id='equipment', pocket_slot=0,
                                         equipment_slot=1, expected_item={}))

    async def test_lock_rechecks_full_preimage_before_any_bytes(self):
        lock, task = await self.queued()
        self.b.world['player']['stats'][4] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_actual_lock_floor_excludes_earlier_bc(self):
        lock, task = await self.queued()
        await self.receive(self.bc(points=3))
        floor = self.b.skill_rx_seq
        lock.release()
        await task
        operation = self.b.growth_pending
        self.assertEqual(operation['sequence'], floor)
        self.b.observe_growth(self.bc(points=2), floor)
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(self.bc(points=2))
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_point_jump_conflicts_preserving_actual_values(self):
        await self.submit()
        await self.receive(self.bc(points=1))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.b.world['player']['free_points'], 1)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_level_change_cannot_be_reinterpreted_as_confirmation(self):
        await self.submit()
        self.b.world['player']['level'] += 1
        await self.receive(self.bc(points=2))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_full_gp_change_conflicts(self):
        await self.submit()
        await self.receive(b'\xbe' + struct.pack('<I', self.b.world['player']['gold'] + 1))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_pet_origin_change_conflicts_but_is_never_reverted(self):
        await self.submit()
        await self.receive(packet(storage=0, slot=2, marker=1))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_continuity_detects_full_inventory_unobserved_change(self):
        await self.submit()
        self.b.world['inventory']['pocket']['0'] = {'unexpected': 1}
        self.b.check_growth_continuity()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_result_timeout_unknown_no_retry_and_late_bc_not_success(self):
        await self.submit()
        await self.expire()
        result = self.result()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        with self.assertRaises(ValueError):
            await self.submit(request_id='retry')
        await self.receive(self.bc(points=2))
        self.assertEqual(self.result(), result)
        self.assertEqual(len(self.frames), 1)

    async def test_send_deadline_has_no_second_write(self):
        async def blocked():
            await asyncio.Event().wait()
        self.drain_hook = blocked
        with patch('growth_session.SEND_TIMEOUT', .01):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_confirmed_bc_before_late_drain_error_wins(self):
        async def confirm_then_fail():
            await self.receive(self.bc(points=2, changed=True))
            raise OSError('synthetic late drain failure')
        self.drain_hook = confirm_then_fail
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_cancelled_send_is_unknown_and_aborts_only_owned_zone(self):
        entered = asyncio.Event()
        async def blocked():
            entered.set()
            await asyncio.Event().wait()
        self.drain_hook = blocked
        task = asyncio.create_task(self.submit())
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_reentry_history_readonly_and_stale_timer_cannot_publish(self):
        await self.submit()
        operation = self.b.growth_pending
        self.b.invalidate_shop_purchase()
        self.b.entry_generation += 1
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.b.growth_operations_view(), [])
        count = len(self.b.events)
        self.aborted = False
        await self.expire()
        self.b._recover_growth(operation)
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.b.events), count)
        self.b.world['player']['name'] = 'another-character'
        self.b.reset_shop_purchase_entry()
        self.assertIsNone(self.result())

    async def test_replaced_owner_guard_never_writes_or_aborts_new_context(self):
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

    async def test_owner_replacement_during_drain_preserves_new_world(self):
        async def replace():
            self.b.invalidate_shop_purchase()
            self.b.world = deepcopy(self.b.world)
            self.b.entry_generation += 1
            self.b.reset_shop_purchase_entry()
            self.b.reset_owner_pet_entry()
            self.after_replacement = deepcopy(self.b.world), len(self.b.events)
        self.drain_hook = replace
        self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertFalse(self.aborted)
        self.assertEqual((self.b.world, len(self.b.events)), self.after_replacement)
        self.assertIsNone(self.b.growth_pending)

    async def test_identity_change_conflicts_even_with_consumption_bc(self):
        await self.submit()
        self.b.world['player']['entity_id'] += 1
        await self.receive(self.bc(points=2))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_unexpected_appearance_is_not_accepted_as_growth(self):
        await self.submit()
        self.b.world['player']['appearance'] += 1
        self.b.check_growth_continuity()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_actual_write_guard_rechecks_equipment_uncertainty(self):
        lock, task = await self.queued()
        self.b._equipment_uncertain = True
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_confirmed_during_drain_survives_send_timeout(self):
        async def confirmed_then_blocked():
            await self.receive(self.bc(points=2))
            await asyncio.Event().wait()
        self.drain_hook = confirmed_then_blocked
        with patch('growth_session.SEND_TIMEOUT', .01):
            self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_actual_write_guard_refuses_changed_gold(self):
        lock, task = await self.queued()
        self.b.world['player']['gold'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)
