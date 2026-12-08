"""T745 synthetic production dispatcher + real Connection lock; no network."""
import _paths
import asyncio
from copy import deepcopy
import itertools
import json
import struct
import unittest
from unittest.mock import patch

import test_pet_summon_session as fixture
from test_owner_pet_session import packet, delta, stats
import test_inventory_session as inventory_fixture
from pet_stat_session import capabilities
from protocol import crypt


class PetStatSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.aborted = False
        self.b.world['player'].update(hp=100, max_hp=100, status=0)
        self.b.world['player']['stats'][10:14] = [100, 50, 100, 100]
        for slot in range(3):
            await self.receive(packet(storage=0, slot=slot))
        self.item = dict(slot=18, item=3704, count=3, option=0, option_level=0,
                         duration=0, synergy=0, synergy_level=0)
        self.b.world['inventory']['pocket']['18'] = deepcopy(self.item)
        self.obj = self.intent()
        self.frames.clear()

    asyncTearDown = fixture.PetSummonSessionTests.asyncTearDown
    update = inventory_fixture.InventorySessionTests.update

    async def receive(self, body):
        await self.b.on_packet(body, 200 + self.b.skill_rx_seq)

    def intent(self, slot=2, request_id='pet-stat'):
        pet = self.b.world['pets'][f'0:{slot}']
        return dict(epoch=self.b.epoch, request_id=request_id, source_slot=18,
                    expected=deepcopy(self.item),
                    target=dict(slot=slot, generation=pet['generation'], resource=pet['resource']),
                    expected_pet=dict(status=pet.get('status', pet['variant']), hp=pet['stats'][10], mp=pet['stats'][11],
                                      max_hp=pet['stats'][12], max_mp=pet['stats'][13]))

    async def submit(self, **changes):
        return await self.b.api_post('/api/inventory/use-pet-stat', self.obj | changes)

    def result(self):
        return deepcopy(self.b.world['inventory_operation'])

    async def stat(self, index=10, value=112, slot=2):
        await self.receive(delta(active=slot, index=index, value=value))

    async def reduce(self, count=2):
        await self.receive(self.update(18, dict(self.item, count=count)))

    async def queued(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(30):
            if self.b.inventory_intent is not None:
                break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.inventory_intent)
        return lock, task

    async def restart(self):
        await self.asyncTearDown()
        await self.asyncSetUp()

    async def test_ten_capabilities_and_all_slots_hp_mp_both_orders(self):
        self.assertEqual(self.b.world['pet_consumable_capabilities'], capabilities())
        self.assertEqual(len(capabilities()['profiles']), 66)
        self.assertEqual(len([p for p in capabilities()['profiles'] if p['client_delay_ms']==0]), 10)
        for item, slot, order in itertools.product((3704, 3705), range(3), (False, True)):
            await self.restart()
            self.item['item'] = item
            self.b.world['inventory']['pocket']['18'] = deepcopy(self.item)
            self.obj = self.intent(slot)
            before = deepcopy(self.b.world['inventory']), deepcopy(self.b.world['pets'])
            self.assertEqual((await self.submit())['status'], 'pending')
            self.assertEqual((self.b.world['inventory'], self.b.world['pets']), before)
            index, value = (10, 112) if item == 3704 else (11, 113)
            if order:
                await self.reduce()
                self.assertEqual(self.result()['status'], 'pending')
                await self.stat(index, value, slot)
            else:
                await self.stat(index, value, slot)
                self.assertEqual(self.result()['status'], 'pending')
                await self.reduce()
            self.assertEqual(self.result()['status'], 'confirmed')
            self.assertEqual(await self.submit(), self.result())
            self.assertEqual(len(self.frames), 1)
            raw = self.frames[0]
            self.assertEqual(crypt(raw[3:], raw[2], self.b.client.zone.mix)[-3:], bytes((0x84, 18, slot)))
            self.assertFalse(self.aborted)

    async def test_full_hp_and_status_zero_hp_zero_allowed(self):
        for hp in (0, 112):
            await self.restart()
            await self.stat(value=hp)
            self.obj = self.intent()
            await self.submit()
            await self.stat(value=112)
            await self.reduce()
            self.assertEqual(self.result()['status'], 'confirmed')

    async def test_unrelated_pet_and_owner_regeneration_are_not_ack_or_conflict(self):
        await self.submit()
        await self.stat(slot=0, value=111)
        await self.stat(slot=1, index=11, value=112)
        await self.stat(slot=3, index=10, value=99)
        await self.stat(slot=3, index=11, value=55)
        await self.reduce()
        self.assertEqual(self.result()['status'], 'pending')
        await self.stat()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_wrong_stat_and_same_value_source_cannot_ack(self):
        await self.submit()
        await self.stat(index=11, value=111)
        await self.receive(self.update(18, self.item))
        self.assertEqual(self.result()['observed'], dict(source=False, stat=False, value=None))
        await self.stat()
        self.assertEqual(self.result()['status'], 'pending')
        await self.reduce()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_strict_fields_target_source_and_expected_pet_no_send(self):
        bad = [dict(epoch=True), dict(epoch=self.b.epoch + 1), dict(source_slot=True),
               dict(expected=dict(self.item, count=True)), dict(extra=1),
               dict(target=dict(self.obj['target'], slot=3)),
               dict(target=dict(self.obj['target'], generation=True)),
               dict(target=dict(self.obj['target'], generation=999)),
               dict(expected_pet=dict(self.obj['expected_pet'], status=1)),
               dict(expected_pet=dict(self.obj['expected_pet'], hp=0)),
               dict(expected_pet=dict(self.obj['expected_pet'], max_mp=True))]
        for changes in bad:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                await self.submit(**changes)
        self.assertEqual(self.frames, [])

    async def test_request_id_variant_and_shared_move_stat_ids(self):
        await self.submit()
        for changes in (dict(target=dict(self.obj['target'], slot=0)),
                        dict(expected_pet=dict(self.obj['expected_pet'], hp=0)),
                        dict(expected=dict(self.item, count=2))):
            with self.assertRaises(ValueError):
                await self.submit(**changes)
        owner = {k: self.obj[k] for k in ('epoch', 'request_id', 'source_slot', 'expected')}
        for path, obj in (('/api/inventory/use-stat', owner),
                          ('/api/inventory/move', owner | dict(target_slot=79)),
                          ('/api/inventory/use-stat', owner | dict(request_id='other'))):
            with self.assertRaises(ValueError):
                await self.b.api_post(path, obj)
        self.assertEqual(len(self.frames), 1)

    async def test_full_67_bc_68_and_death_before_ack_never_confirm(self):
        for opcode in (0x67, 0xbc, 0x68, 0x6e, 0x53):
            await self.restart()
            await self.submit()
            await self.reduce()
            if opcode == 0x67:
                await self.receive(packet(storage=0, slot=2, marker=1))
            elif opcode == 0xbc:
                await self.receive(stats(active=2))
            elif opcode == 0x68:
                self.b.observe_inventory(full=True)
            elif opcode == 0x6e:
                await self.receive(struct.pack('<BHB7x', 0x6e,
                    (2 << 13) | self.b.world['player']['entity_id'], 1))
            else:
                await self.receive(bytes((0x53, 2)))
            self.assertEqual(self.result()['status'], 'unconfirmed', opcode)
            await self.stat()
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertTrue(self.aborted)
            self.assertEqual(len(self.frames), 1)

    async def test_queued_lock_source_target_and_shared_busy_rechecked(self):
        for change in ('source', 'target', 'owner', 'skill', 'shop', 'movement'):
            await self.restart()
            lock, task = await self.queued()
            if change == 'source':
                await self.reduce()
            elif change == 'target':
                await self.stat(value=111)
            elif change == 'owner':
                self.b.world['player']['gold'] -= 1
            elif change == 'skill':
                self.b.skill_intent = object()
            elif change == 'shop':
                self.b.shop_session.uncertain = True
            else:
                self.b.pending = {'test': True}
            self.assertEqual(self.result()['status'], 'pending')
            # Let the existing real lock run the production guard. Clean fake
            # reservations after rejection, before common recovery hooks.
            if change == 'skill':
                self.b.invalidate_skill = lambda: setattr(self.b, 'skill_intent', None)
            lock.release()
            result = await task
            self.assertEqual(result['status'], 'unconfirmed', change)
            self.assertEqual(self.frames, [])
            self.assertTrue(self.aborted)

    async def test_queued_natural_and_same_value_bd_do_not_ack_new_write(self):
        lock, task = await self.queued()
        await self.stat(value=110)
        await self.stat(slot=0, value=111)
        lock.release()
        result = await task
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(result['observed']['stat'])
        await self.reduce()
        self.assertEqual(self.result()['status'], 'pending')
        await self.stat()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_old_rx_and_duplicate_callback_cannot_add_evidence(self):
        await self.submit()
        operation = self.b.inventory_intent
        self.b.skill_rx_seq = operation._gateway_rx_floor
        self.b.observe_pet_stat_inventory(18)
        self.assertFalse(self.result()['observed']['source'])
        before = self.b.owner_pets
        await self.stat()
        after = self.b.owner_pets
        result = self.result()
        self.b.observe_pet_stat_owner(delta(), before, after)
        self.assertEqual(self.result(), result)
        # The second callback cannot promote this one packet into source85.
        self.assertEqual(result['status'], 'pending')
        await self.reduce()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_unrelated_inventory_and_gold_changes_conflict_before_second_ack(self):
        for change in ('inventory', 'gold', 'equipment'):
            await self.restart()
            await self.submit()
            await self.stat()
            if change == 'inventory':
                await self.receive(self.update(19, dict(self.item, slot=19)))
            elif change == 'gold':
                await self.receive(b'\xbe' + struct.pack('<I', self.b.world['player']['gold'] - 1))
            else:
                self.b.world['inventory']['equipment']['0'] = dict(self.item, slot=0)
                self.b.check_pet_stat_continuity()
            self.assertEqual(self.result()['status'], 'conflict')
            self.assertTrue(self.aborted)
            self.assertEqual(len(self.frames), 1)

    async def test_phase_invalidation_and_recovery_history_never_replays_or_promotes(self):
        await self.submit()
        await self.reduce()
        self.b.set_phase('reconnecting')
        old = self.result()
        self.assertEqual(old['status'], 'unconfirmed')
        self.b.epoch += 1
        self.b.inventory_intent = None
        self.b.inventory_requests = {}
        self.b.restore_inventory_history()
        self.assertEqual(self.b.world['inventory_previous']['operation'], old)
        self.assertTrue(self.b.world['inventory_previous']['prior_session'])
        with self.assertRaises(ValueError):
            await self.submit(epoch=self.b.epoch)
        await self.stat()
        self.assertEqual(self.b.world['inventory_previous']['operation'], old)
        self.assertEqual(len(self.frames), 1)

    async def test_context_revoked_before_bd_is_unconfirmed(self):
        await self.submit()
        await self.reduce()
        self.b.owner_pet_context = None
        await self.stat()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_replaced_zone_does_not_abort_or_confirm_new_owner(self):
        await self.submit()
        await self.reduce()
        old_zone = self.b.client.zone
        self.b.client.zone = object()
        self.b.check_pet_stat_continuity()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.aborted)
        self.b.client.zone = old_zone
        self.b.set_phase('reconnecting')
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_initial_owner_without_status_and_pet_state_alias(self):
        self.b.world['player'].pop('status')
        await self.receive(struct.pack('<BHB7x', 0x6e,
            (2 << 13) | self.b.world['player']['entity_id'], 0))
        self.obj = self.intent()
        await self.submit()
        await self.stat()
        await self.reduce()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_unknown_or_conflicting_state_alias_rejects(self):
        for state in (1, 2, 255):
            await self.restart()
            await self.receive(struct.pack('<BHB7x', 0x6e,
                (2 << 13) | self.b.world['player']['entity_id'], state))
            self.obj = self.intent()
            with self.assertRaises(ValueError):
                await self.submit()
            self.assertEqual(self.frames, [])
        await self.restart()
        for status in (True, 0.0, 1):
            self.b.world['pets']['0:2']['status'] = status
            with self.assertRaises(ValueError):
                await self.submit()
        self.assertEqual(self.frames, [])

    async def test_request_lock_rechecks_epoch_and_shared_reservation(self):
        for change in ('epoch', 'inventory'):
            await self.restart()
            await self.b.request_lock.acquire()
            task = asyncio.create_task(self.submit())
            await asyncio.sleep(0)
            if change == 'epoch':
                self.b.epoch += 1
            else:
                self.b.inventory_intent = object()
            self.b.request_lock.release()
            with self.assertRaises(ValueError):
                await task
            self.assertEqual(self.frames, [])
            self.b.inventory_intent = None

    async def test_timeout_partial_evidence_recovers_without_resend(self):
        for evidence in ('source', 'stat', 'none'):
            await self.restart()
            await self.submit()
            if evidence == 'source':
                await self.reduce()
            elif evidence == 'stat':
                await self.stat()
            async def immediately(_):
                pass
            with patch('standalone.asyncio.sleep', immediately):
                await self.timers.pop()
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertTrue(self.aborted)
            self.assertEqual(len(self.frames), 1)
            self.assertEqual(await self.submit(), self.result())

    async def test_send_failure_and_cancellation_no_replay(self):
        for cancel in (False, True):
            await self.restart()
            async def broken():
                if cancel:
                    raise asyncio.CancelledError()
                raise OSError('synthetic drain failure')
            self.drain_hook = broken
            if cancel:
                with self.assertRaises(asyncio.CancelledError):
                    await self.submit()
            else:
                self.assertEqual((await self.submit())['status'], 'unconfirmed')
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertTrue(self.aborted)
            self.assertEqual(len(self.frames), 1)

    async def test_success_during_drain_wins_late_send_error(self):
        async def confirm_then_fail():
            await self.stat()
            await self.reduce()
            raise OSError('synthetic late drain error')
        self.drain_hook = confirm_then_fail
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_full_owner_bc_does_not_fill_pet_ack(self):
        await self.submit()
        await self.reduce()
        player = self.b.world['player']
        await self.receive(b'\xbc\x03' + struct.pack('<14HHB', *player['stats'],
                           player['free_points'], player['budget']))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_single_source_item_removal_is_required_actual_85(self):
        self.item['count'] = 1
        self.b.world['inventory']['pocket']['18'] = deepcopy(self.item)
        self.obj = self.intent()
        await self.submit()
        await self.stat()
        await self.receive(self.update(18, None))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertNotIn('18', self.b.world['inventory']['pocket'])

    async def test_target_identity_resource_and_generation_change_invalidates(self):
        for change in ('resource', 'generation', 'owner'):
            await self.restart()
            await self.submit()
            await self.reduce()
            if change == 'owner':
                self.b.client.character['slot'] += 1
                self.b.check_pet_stat_continuity()
            else:
                body = bytearray(packet(storage=0, slot=2))
                if change == 'resource':
                    struct.pack_into('<H', body, 3, 544)
                await self.receive(bytes(body))
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertTrue(self.aborted)
            self.assertEqual(len(self.frames), 1)

    async def test_real_entry_restores_only_readonly_history_not_old_ack(self):
        await self.submit()
        await self.reduce()
        self.b.set_phase('reconnecting')
        old = self.result()
        data = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        for value in data['entry_packets']:
            body = bytes.fromhex(value)
            if body[0] == 0x67:
                continue
            if body[0] == 0x68:
                await self.receive(packet(storage=0, slot=2))
            await self.receive(body)
        self.assertTrue(self.b.ready)
        self.assertIsNone(self.b.world['inventory_operation'])
        self.assertEqual(self.b.inventory_requests, {})
        self.assertEqual(self.b.world['inventory_previous']['operation'], old)
        await self.stat()
        self.assertEqual(self.b.world['inventory_previous']['operation'], old)
        payloads = [crypt(raw[3:], raw[2], self.b.client.zone.mix)[4:] for raw in self.frames]
        self.assertEqual(sum(body.startswith(b'\x84') for body in payloads), 1)
        self.assertEqual(sum(body.startswith(b'\x69') for body in payloads), 1)

    async def test_preexisting_shared_reservations_reject_without_writing(self):
        for kind in ('skill', 'shop', 'inventory', 'pet', 'npc', 'pickup'):
            await self.restart()
            if kind == 'skill':
                self.b.skill_intent = object()
            elif kind == 'shop':
                self.b.shop_session.uncertain = True
            elif kind == 'inventory':
                self.b.inventory_intent = object()
            elif kind == 'pet':
                self.b.pet_summon_pending = {'receipt': {'result': {'kind': 'pet_summon'}}}
            elif kind == 'npc':
                self.b.dialog_session.uncertain = True
            else:
                self.b.world['pickup_pending']['1'] = {}
            with self.assertRaises(ValueError):
                await self.submit()
            self.assertEqual(self.frames, [])
            self.b.skill_intent = self.b.inventory_intent = self.b.pet_summon_pending = None


if __name__ == '__main__':
    unittest.main()
