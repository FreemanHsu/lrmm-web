"""Offline integration: real Connection lock, Standalone reducers and pure intent.

Synthetic equipment packets over historical entry fixtures; no live operations.
The temporary base replacement is exactly the root integration seam.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

from equipment_session import EquipmentSession
from equipment_profiles import profile, hero_mask
from shop_sale_session import ShopSaleSession
from standalone import StandaloneBridge
import test_standalone
import test_pet_summon_session as fixture
from test_owner_pet_session import packet, stats as pet_stats, delta as pet_delta
from test_equipment_intent import row, delta, equip, unequip, full


class EquipmentBridge(StandaloneBridge):
    def _equipment_profile(self, item):
        return profile(item)

    def _equipment_hero_mask(self, hero_type):
        return hero_mask(hero_type)

    async def on_packet(self, body, t):
        before = None
        if self.world and self.equipment_pending is not None:
            before = (self.world, self.owner_pet_context,
                      deepcopy(self.world['inventory']), self.world['player'].get('gold'))
        await super().on_packet(body, t)
        if (before is not None and before[0] is self.world
                and before[1] is self.owner_pet_context):
            self.observe_equipment(body, inventory_before=before[2],
                inventory_after=self.world['inventory'], gold_before=before[3],
                gold_after=self.world['player'].get('gold'))
        if self.world:
            self.check_equipment_continuity()


class EquipmentSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        bases = tuple(EquipmentSession if base is ShopSaleSession else base
                      for base in StandaloneBridge.__bases__)
        original_bases = StandaloneBridge.__bases__
        StandaloneBridge.__bases__ = bases
        self.addCleanup(setattr, StandaloneBridge, '__bases__', original_bases)
        with patch.object(test_standalone, 'StandaloneBridge', EquipmentBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.b.world['player'].update(level=200, type=0)
        await self.b.on_packet(full({'pocket': {'5': row()}, 'equipment': {}}), 101)
        await self.b.on_packet(packet(storage=0, slot=2), 102)
        self.frames.clear()
        self.aborted = False
        self.obj = dict(epoch=self.b.epoch, request_id='equipment', pocket_slot=5,
                        equipment_slot=6, expected_item=deepcopy(row()))
        self.sent = []
        original = self.b.client.send_guarded

        async def send(payload, guard):
            def recorded():
                ok = guard()
                if ok:
                    self.sent.append(payload)
                return ok
            return await original(payload, recorded)
        self.b.client.send_guarded = send

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    def result(self):
        return self.b.equipment_operation_view()

    async def submit(self, **changes):
        return await self.b.equip_item(self.obj | changes)

    async def receive(self, body):
        await self.b.on_packet(body, 110 + self.b.skill_rx_seq)

    def player_bc(self, changed=False):
        p = self.b.world['player']
        values = list(p['stats'])
        if changed:
            values[0] += 1
            values[10] = values[12] = 200
            values[11] = values[13] = 100
        return struct.pack('<BB14HHB', 0xbc, 3, *values,
                           p.get('free_points', 0), p['budget'])

    async def complete_equip(self, bc=True):
        await self.receive(delta(5))
        if bc:
            await self.receive(self.player_bc(changed=True))
        await self.receive(equip(actor=self.b.world['player']['entity_id']))

    async def expire(self):
        with patch('equipment_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()

    async def prepare_unequip(self):
        await self.receive(full({'pocket': {'0': row(0, 8115)},
                                 'equipment': {'6': row(6)}}))
        return dict(epoch=self.b.epoch, request_id='unequip', equipment_slot=6,
                    expected_item=deepcopy(row(6)))

    async def test_real_write_dual_assets_bc_and_latched_receipt(self):
        before = deepcopy(self.b.world['inventory'])
        self.assertEqual((await self.submit())['status'], 'pending')
        self.assertEqual(self.sent, [b'\x88\x05\x06'])
        self.assertEqual(self.b.world['inventory'], before)
        await self.complete_equip()
        result = self.result()
        self.assertEqual((result['status'], result['assets_status']), ('confirmed', 'assets_confirmed'))
        self.assertTrue(all(result[k] for k in ('inventory_observed', 'equipment_observed', 'assets_confirmed', 'stats_observed')))
        self.assertEqual(result['item'], row())
        self.assertEqual((await self.submit())['status'], 'confirmed')
        await self.receive(pet_stats())  # effects may arrive after the asset receipt
        self.assertEqual(self.result(), result)
        self.assertEqual(self.b.world['pets']['0:2']['synergy'], 255)
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(self.aborted)
        result['item']['option'] = 0
        history = self.b.equipment_operations_view()
        history[0]['status'] = 'pending'
        self.assertEqual(self.result()['item']['option'], 8)
        self.assertEqual(self.b.equipment_operations_view()[0]['status'], 'confirmed')

    async def test_unequip_server_first_empty_level_mask_irrelevant_and_pet_stats(self):
        obj = await self.prepare_unequip()
        self.b.world['player'].update(level=1, type=255)
        result = await self.b.unequip_item(obj)
        self.assertEqual(result['pocket_slot'], 1)
        self.assertEqual(self.sent, [b'\x89\x06'])
        await self.receive(delta(1, row(1)))
        await self.receive(self.player_bc())  # same values still a real receipt
        await self.receive(pet_stats())
        await self.receive(pet_delta(index=11, value=45))
        await self.receive(unequip(actor=self.b.world['player']['entity_id']))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['inventory']['pocket']['1'], row(1))
        self.assertNotIn('6', self.b.world['inventory']['equipment'])
        self.assertEqual(self.b.world['pets']['0:2']['stats'][11], 45)
        self.assertFalse(self.aborted)

    async def test_assets_without_bc_are_unconfirmed_and_late_bc_cannot_patch_pure(self):
        await self.submit()
        await self.complete_equip(bc=False)
        result = self.result()
        self.assertEqual((result['status'], result['assets_status']), ('unconfirmed', 'assets_confirmed'))
        self.assertFalse(result['stats_observed'])
        self.assertTrue(self.aborted)
        await self.receive(self.player_bc())
        self.assertEqual(self.result(), result)

    async def test_same_value_bc_and_player_bd_are_permitted(self):
        await self.submit()
        await self.receive(delta(5))
        await self.receive(self.player_bc())
        await self.receive(struct.pack('<BBBH', 0xbd, 3, 11, 33))
        await self.receive(equip(actor=self.b.world['player']['entity_id']))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['player']['stats'][11], 33)

    async def test_remote_equipment_never_mutates_owner_or_supplies_evidence(self):
        self.b.world['entities']['3:123'] = dict(kind=3, id=123)
        before = deepcopy(self.b.world['inventory'])
        await self.submit()
        await self.receive(equip(actor=123))
        self.assertEqual(self.b.world['inventory'], before)
        self.assertFalse(self.result()['equipment_observed'])
        await self.complete_equip()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_capabilities_default_none_and_type_is_only_display_permission(self):
        caps = self.b.equipment_capabilities_view()['items']
        self.assertEqual(caps['9004'], dict(item=9004, required_level=140,
            allowed_slots=[6], ordinary=True, can_equip_type=True))
        self.b.world['player']['type'] = 255
        self.assertFalse(self.b.equipment_capabilities_view()['items']['5910']['can_equip_type'])
        with self.assertRaises(ValueError):
            await self.submit()
        self.assertIsNone(EquipmentSession._equipment_profile(self.b, 9004))
        self.assertIsNone(EquipmentSession._equipment_hero_mask(self.b, 0))
        with patch.object(self.b, '_equipment_profile', return_value=None):
            self.assertEqual(self.b.equipment_capabilities_view(), {'items': {}})
        self.assertEqual(self.frames, [])

    async def test_bad_profiles_masks_and_special_slot_rejected_before_write(self):
        base = profile(9004)
        changes = [dict(type=2), dict(maxCnt=1), dict(duration=1), dict(duration_type=1),
                   dict(require_type=1), dict(require_value=1), dict(equip_type=32),
                   dict(equip_type=True), dict(restrict_type=34), dict(ech_type6=1),
                   dict(equip_part0=0), dict(equip_part0=11), dict(block_part0=14),
                   dict(equip_part1=6), dict(configuration_profile=''), dict(idx=5910)]
        for value in [None, {}, *[base | change for change in changes]]:
            with self.subTest(value=value), patch.object(self.b, '_equipment_profile', return_value=value):
                with self.assertRaises(ValueError):
                    await self.submit()
        for value in (None, True, 0, -1, 1 << 32):
            with self.subTest(mask=value), patch.object(self.b, '_equipment_hero_mask', return_value=value):
                with self.assertRaises(ValueError):
                    await self.submit()
        self.assertEqual(self.frames, [])

    async def test_schema_record_all_fields_level_occupied_and_first_candidate(self):
        for change in ({'epoch': True}, {'epoch': 2**53}, {'request_id': ''}, {'extra': 1},
                       {'pocket_slot': False}, {'equipment_slot': 0}, {'equipment_slot': 11},
                       {'expected_item': {}}, {'equipment_slot': 6.0}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.submit(**change)
        for key in row():
            item = row()
            item[key] = float(item[key])
            with self.subTest(key=key), self.assertRaises(ValueError):
                await self.submit(expected_item=item)
        self.b.world['player']['level'] = 1
        with self.assertRaisesRegex(ValueError, '等级'):
            await self.submit()
        self.b.world['player']['level'] = 200
        self.b.world['inventory']['equipment']['6'] = row(6)
        with self.assertRaisesRegex(ValueError, '占用'):
            await self.submit()
        self.b.world['inventory']['equipment'].clear()
        with patch.object(self.b, '_equipment_profile', return_value=profile(9004) | {'equip_part0': 7, 'equip_part1': 6, 'block_part0': 0}):
            with self.assertRaises(ValueError):
                await self.submit()
        self.assertEqual(self.frames, [])

    async def test_nonordinary_records_and_full_pocket_unequip_refuse(self):
        for item in (row(count=2), row(duration=1), row(item=8115)):
            self.b.world['inventory']['pocket']['5'] = item
            with self.assertRaises(ValueError):
                await self.submit(expected_item=deepcopy(item))
        obj = await self.prepare_unequip()
        self.b.world['inventory']['pocket'] = {str(i): row(i, 8115) for i in range(80)}
        with self.assertRaisesRegex(ValueError, 'empty pocket'):
            await self.b.unequip_item(obj)
        with self.assertRaises(ValueError):
            await self.b.unequip_item(obj | {'pocket_slot': 5})
        self.assertEqual(self.frames, [])

    async def test_repeat_changed_request_and_concurrent_requests_do_not_resend(self):
        a, b = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(a, b)
        with self.assertRaises(ValueError):
            await self.submit(request_id='different')
        with self.assertRaises(ValueError):
            await self.submit(pocket_slot=4)
        self.assertEqual(len(self.frames), 1)

    async def test_shared_pending_gates_both_directions(self):
        checks = [(self.b, 'shop_purchase_intent', object()),
                  (self.b, 'shop_sale_pending', object()),
                  (self.b, 'skill_intent', object()),
                  (self.b, 'pet_summon_pending', {'receipt': {'result': {'kind': 'pet_summon'}}}),
                  (self.b, 'pet_revive_scroll_pending', object()),
                  (self.b, 'pending', object()), (self.b, 'inventory_intent', object()),
                  (self.b.dialog_session, 'pending', object()),
                  (self.b.shop_session, 'pending', object())]
        for target, key, value in checks:
            with self.subTest(key=key), patch.object(target, key, value):
                with self.assertRaises(ValueError):
                    await self.submit()
        for container, key, value in [(self.b.world['combat'], 'target', '4:1'),
                                      (self.b.world, 'pickup_pending', {'1': {}}),
                                      (self.b.shop_sale_session, 'pending', {})]:
            with patch.dict(container, {key: value}):
                with self.assertRaises(ValueError):
                    await self.submit()
        self.assertEqual(self.frames, [])
        await self.submit()
        for check in (self.b.check_shop_idle, self.b.check_shop_purchase_idle):
            with self.assertRaises(ValueError):
                check()

    async def test_write_lock_rechecks_complete_preimage_and_sends_nothing_if_changed(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(20):
            if self.b.equipment_pending is not None:
                break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.equipment_pending)
        self.b.world['inventory']['pocket']['5']['synergy_level'] += 1
        lock.release()
        result = await task
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_actual_write_floor_ignores_prewriting_bc(self):
        # Seed free_points first so a same-value BC leaves the full role unchanged.
        await self.receive(self.player_bc())
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(20):
            if self.b.equipment_pending is not None:
                break
            await asyncio.sleep(0)
        await self.receive(self.player_bc())
        floor = self.b.skill_rx_seq
        lock.release()
        await task
        self.assertEqual(self.b.equipment_pending['sequence'], floor)
        await self.complete_equip(bc=False)
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_partial_timeout_preserves_assets_and_never_retries(self):
        await self.submit()
        await self.receive(delta(5))
        await self.receive(self.player_bc())
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertNotIn('5', self.b.world['inventory']['pocket'])
        self.assertEqual(len(self.frames), 1)
        self.assertTrue(self.aborted)
        with self.assertRaises(ValueError):
            await self.submit(request_id='retry')

    async def test_full_snapshot_cannot_supply_ack(self):
        await self.submit()
        await self.receive(full(self.b.world['inventory']))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_wrong_order_own_equipment_conflicts(self):
        await self.submit()
        await self.receive(equip(actor=self.b.world['player']['entity_id']))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertIn('6', self.b.world['inventory']['equipment'])
        self.assertTrue(self.aborted)

    async def test_unequip_expiry_reason_cannot_confirm(self):
        obj = await self.prepare_unequip()
        await self.b.unequip_item(obj)
        await self.receive(delta(1, row(1)))
        await self.receive(self.player_bc())
        await self.receive(unequip(actor=self.b.world['player']['entity_id'], reason=2))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_unexpected_gold_and_unobserved_stats_conflict(self):
        await self.submit()
        await self.receive(b'\xbe' + struct.pack('<I', self.b.world['player']['gold'] + 1))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_unobserved_pets_and_identity_conflict(self):
        await self.submit()
        await self.receive(packet(storage=0, slot=2, marker=1))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_player_identity_change_not_allowed_by_bc(self):
        await self.submit()
        self.b.world['player']['level'] += 1
        await self.receive(self.player_bc())
        self.assertEqual(self.result()['status'], 'conflict')

    async def test_continuity_detects_mutation_without_observer(self):
        await self.submit()
        self.b.world['player']['stats'][0] += 1
        self.b.check_equipment_continuity()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_new_entry_history_read_only_old_timeout_cannot_abort_or_publish(self):
        await self.submit()
        operation = self.b.equipment_pending
        self.b.invalidate_shop_purchase()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.b.entry_generation += 1
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.b.equipment_operations_view(), [])
        self.aborted = False
        count = len(self.b.events)
        await self.expire()
        self.b._recover_equipment(operation)
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.b.events), count)
        self.b.world['player']['name'] = 'another-character'
        self.b.reset_shop_purchase_entry()
        self.assertIsNone(self.result())

    async def test_owner_replaced_during_drain_cannot_touch_new_owner(self):
        async def replace():
            self.b.invalidate_shop_purchase()
            self.b.entry_generation += 1
            self.b.reset_shop_purchase_entry()
            self.b.reset_owner_pet_entry()
            self.after_replacement = len(self.b.events)
        self.drain_hook = replace
        result = await self.submit()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.b.events), self.after_replacement)
        self.assertIsNone(self.b.equipment_pending)

    async def test_confirmed_during_drain_wins_over_late_transport_error(self):
        async def complete_then_fail():
            await self.complete_equip()
            raise OSError('synthetic late drain error')
        self.drain_hook = complete_then_fail
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_send_failure_after_partial_receipt_keeps_actual_assets(self):
        async def partial_then_fail():
            await self.receive(delta(5))
            raise OSError('synthetic late drain error')
        self.drain_hook = partial_then_fail
        self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertNotIn('5', self.b.world['inventory']['pocket'])
        self.assertEqual(len(self.frames), 1)
        self.assertTrue(self.aborted)

    async def test_old_owner_guard_never_writes_or_aborts_replacement_zone(self):
        old_zone = self.b.client.zone
        await old_zone.lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(20):
            if self.b.equipment_pending is not None:
                break
            await asyncio.sleep(0)
        self.b.invalidate_shop_purchase()
        self.b.entry_generation += 1
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        count = len(self.b.events)
        old_zone.lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.b.events), count)

    async def test_shared_api_entrypoints_are_blocked_by_equipment_pending(self):
        await self.submit()
        calls = [('/api/move', {'targets': [[10, 10]]}), ('/api/attack', {}),
                 ('/api/stop', {}), ('/api/pickup', {}), ('/api/core/pickup', {}),
                 ('/api/inventory/move', {}), ('/api/inventory/use-hp', {}),
                 ('/api/npc/open', {}), ('/api/npc/select', {}), ('/api/resync', {}),
                 ('/api/skill/self-heal', {'request_id': 'heal', 'expected': {'skill': 6, 'level': 5}}),
                 ('/api/shop/open', {'request_id': 'shop', 'npc_key': '5:7', 'expected_resource': 66})]
        for path, obj in calls:
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, '装备'):
                await self.b.api_post(path, {'epoch': self.b.epoch, **obj})
        self.assertEqual(len(self.frames), 1)

    async def test_unready_dead_and_reward_fault_local_rejection(self):
        for field in ('ready', 'loaded'):
            with patch.object(self.b, field, False), self.assertRaises(ValueError):
                await self.submit()
        for state, change in [(self.b.world['player'], {'hp': 0}),
                              (self.b.world, {'pets_snapshot_complete': False}),
                              (self.b.world, {'skills_snapshot_complete': False})]:
            with patch.dict(state, change), self.assertRaises(ValueError):
                await self.submit()
        with patch.object(self.b, '_starter_reward_fault', 'synthetic'), self.assertRaises(ValueError):
            await self.submit()
        self.assertEqual(self.frames, [])

    async def test_cap_256_receipts_is_bounded(self):
        self.b.equipment_requests = {str(i): {'intent': {}, 'result': {'epoch': self.b.epoch}}
                                     for i in range(256)}
        with self.assertRaisesRegex(ValueError, '上限'):
            await self.submit()
        self.assertEqual(self.frames, [])


if __name__ == '__main__':
    unittest.main()
