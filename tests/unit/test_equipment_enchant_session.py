"""T796: real Standalone API/dispatcher, synthetic transport, no external I/O."""
import _paths
import asyncio
import copy
import itertools
import json
import unittest

import test_dye_item_session
from client import ProtocolError


class EquipmentEnchantSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_dye_item_session.DyeItemSessionTests.asyncSetUp(self)
        self.material = dict(self.item, item=875, count=2)
        self.target = dict(self.item, slot=19, item=201)
        self.obj = dict(epoch=1, request_id='enchant-offline-1', material_slot=18,
                        expected_material=copy.deepcopy(self.material), target_slot=19,
                        expected_target=copy.deepcopy(self.target))
        self.b.world['inventory']['pocket'] = {
            '18': copy.deepcopy(self.material), '19': copy.deepcopy(self.target)}

    asyncTearDown = test_dye_item_session.DyeItemSessionTests.asyncTearDown
    update = test_dye_item_session.DyeItemSessionTests.update
    fresh = test_dye_item_session.DyeItemSessionTests.fresh
    result = test_dye_item_session.DyeItemSessionTests.result

    async def use(self, obj=None):
        return await self.b.api_post('/api/inventory/enchant', self.obj if obj is None else obj)

    async def receipt(self, kind):
        if kind == 'material':
            after = dict(self.material, count=self.material['count'] - 1)
            packet = self.update(18, after if after['count'] else None)
        elif kind == 'target':
            packet = self.update(19, dict(self.target, option=1, option_level=1))
        else:
            packet = bytes.fromhex('c4010013')
        await self.b.on_packet(packet, 100)

    def change_context(self, coordinate):
        if coordinate == 'owner':
            self.b.owner_pet_context = None
        elif coordinate == 'entity':
            self.b.world['player']['entity_id'] += 1
        elif coordinate == 'name':
            self.b.world['player']['name'] = 'replacement-owner'
        elif coordinate == 'entry':
            self.b.entry_generation += 1
        elif coordinate == 'epoch':
            self.b.epoch += 1
        elif coordinate == 'client':
            self.b.client = copy.copy(self.b.client)
        elif coordinate == 'zone':
            self.b.client.zone = copy.copy(self.b.client.zone)
        elif coordinate == 'world':
            self.b.world = copy.deepcopy(self.b.world)

    async def test_both_targets_all_three_receipt_orders_and_duplicate_id(self):
        for target in (201, 5910):
            for order in itertools.permutations(('material', 'result', 'target')):
                with self.subTest(target=target, order=order):
                    await self.fresh()
                    self.target['item'] = target
                    self.obj['expected_target'] = copy.deepcopy(self.target)
                    self.b.world['inventory']['pocket']['19'] = copy.deepcopy(self.target)
                    before = copy.deepcopy(self.b.world['inventory'])
                    self.assertEqual((await self.use())['status'], 'pending')
                    self.assertEqual(self.b.world['inventory'], before)
                    self.assertEqual((await self.use())['status'], 'pending')
                    for index, kind in enumerate(order):
                        await self.receipt(kind)
                        self.assertEqual(self.result()['status'], 'confirmed' if index == 2 else 'pending')
                    self.assertEqual(self.result()['observed'], dict(
                        material=True, target=True, result=dict(result=1, target_slot=19)))
                    for kind in order:
                        await self.receipt(kind)
                    replay = await self.use()
                    replay['observed']['material'] = False
                    self.assertTrue((await self.use())['observed']['material'])
                    self.assertEqual(self.sent, [bytes.fromhex('c3001312')])

    async def test_last_material_consumption_clears_slot(self):
        self.material['count'] = 1
        self.obj['expected_material'] = copy.deepcopy(self.material)
        self.b.world['inventory']['pocket']['18'] = copy.deepcopy(self.material)
        await self.use()
        for kind in ('material', 'result', 'target'):
            await self.receipt(kind)
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertIsNone(self.result()['expected_after']['material'])
        self.assertNotIn('18', self.b.world['inventory']['pocket'])

    async def test_strict_api_inputs_and_stale_sources_are_zero_write(self):
        patches = ({'epoch': True}, {'epoch': 0}, {'material_slot': True},
                   {'target_slot': 80}, {'target_slot': 18}, {'quantity': 1},
                   {'request_id': 'bad id'}, {'expected_material': dict(self.material, count=3)},
                   {'expected_material': dict(self.material, item=311)},
                   {'expected_material': dict(self.material, count=True)},
                   {'expected_target': dict(self.target, option=1)},
                   {'expected_target': dict(self.target, item=101)},
                   {'expected_target': dict(self.target, count=2)})
        for patch in patches:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                await self.use(dict(self.obj, **patch))
        self.assertEqual(self.sent, [])

    async def test_shared_inventory_mutex_and_id_namespace(self):
        await self.use()
        with self.assertRaises(ValueError):
            await self.use(dict(self.obj, request_id='another'))
        with self.assertRaises(ValueError):
            await self.use(dict(self.obj, expected_target=dict(self.target, item=5910)))
        move = dict(epoch=1, request_id=self.obj['request_id'], source_slot=18,
                    target_slot=79, expected=self.material)
        for rid in (self.obj['request_id'], 'move-other'):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/inventory/move', dict(move, request_id=rid))
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/pickup', {'epoch': 1, 'drop_id': 0})
        self.assertEqual(self.sent, [bytes.fromhex('c3001312')])
        await self.fresh()
        await self.b.api_post('/api/inventory/move', move)
        with self.assertRaises(ValueError):
            await self.use()
        self.assertEqual(self.sent, [bytes.fromhex('8300124f0200')])

    async def test_epoch_rechecked_after_request_lock_wait(self):
        await self.b.request_lock.acquire()
        task = asyncio.create_task(self.use())
        await asyncio.sleep(0)
        self.b.epoch += 1
        self.b.request_lock.release()
        with self.assertRaises(ValueError):
            await task
        self.assertEqual(self.sent, [])

    async def test_write_guard_rechecks_both_sources_death_and_all_owner_coordinates(self):
        for change in ('material', 'target', 'death', 'owner', 'entity', 'name',
                       'entry', 'epoch', 'client', 'zone', 'world'):
            with self.subTest(change=change):
                await self.fresh()
                entered, release = asyncio.Event(), asyncio.Event()
                async def guarded(payload, guard):
                    entered.set()
                    await release.wait()
                    if not guard():
                        raise ProtocolError('synthetic write guard rejected')
                    self.sent.append(payload)
                self.b.client.send_guarded = guarded
                task = asyncio.create_task(self.use())
                await asyncio.wait_for(entered.wait(), 1)
                if change in ('material', 'target'):
                    slot = '18' if change == 'material' else '19'
                    self.b.world['inventory']['pocket'][slot]['count'] += 1
                elif change == 'death':
                    self.b.world['player']['hp'] = 0
                else:
                    self.change_context(change)
                release.set()
                if change in ('owner', 'entity', 'name', 'entry', 'epoch', 'client', 'zone', 'world'):
                    with self.assertRaises(ValueError):
                        await task
                else:
                    self.assertEqual((await task)['status'], 'unconfirmed')
                self.assertEqual(self.sent, [])

    async def test_prewrite_packets_project_authority_without_receipts(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def guarded(payload, guard):
            entered.set()
            await release.wait()
            if not guard():
                raise ProtocolError('synthetic write guard rejected')
            self.sent.append(payload)
        self.b.client.send_guarded = guarded
        task = asyncio.create_task(self.use())
        await asyncio.wait_for(entered.wait(), 1)
        for kind in ('material', 'result', 'target'):
            await self.receipt(kind)
        operation = self.b.inventory_intent
        self.assertEqual(operation.public()['observed'], dict(material=False, target=False, result=None))
        self.assertEqual(self.result()['status'], 'pending')
        self.assertEqual(self.b.world['inventory']['pocket']['19']['option'], 1)
        release.set()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.sent, [])

    async def test_rx_floor_rejects_all_three_evidence_sources(self):
        await self.use()
        operation = self.b.inventory_intent
        self.b.skill_rx_seq = operation._gateway_rx_floor
        self.b.world['inventory']['pocket']['18']['count'] = 1
        self.b.world['inventory']['pocket']['19'].update(option=1, option_level=1)
        self.b.observe_inventory(slot=18)
        self.b.observe_inventory(slot=19)
        self.b.observe_enchant_result(dict(result=1, target_slot=19))
        self.assertEqual(operation.public()['observed'], dict(material=False, target=False, result=None))
        self.assertEqual(self.result()['status'], 'pending')

    async def test_refusal_without_changes_rejected_with_either_change_conflicts(self):
        for changed in (None, 'material', 'target'):
            with self.subTest(changed=changed):
                await self.fresh()
                before = copy.deepcopy(self.b.world['inventory'])
                await self.use()
                if changed:
                    await self.receipt(changed)
                await self.b.on_packet(bytes.fromhex('c40000'), 102)
                self.assertEqual(self.result()['status'], 'conflict' if changed else 'rejected')
                self.assertEqual(self.aborted, changed is not None)
                if not changed:
                    self.assertEqual(self.b.world['inventory'], before)
                    self.assertIsNone(self.b.inventory_intent)
                    self.assertEqual((await self.use())['status'], 'rejected')
                self.assertEqual(len(self.sent), 1)

    async def test_wrong_target_c4_conflicts(self):
        await self.use()
        await self.b.on_packet(bytes.fromhex('c4010014'), 101)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent), 1)

    async def test_unknown_c4_preserves_authority_and_recovers_pending_only(self):
        for packet in (b'\xc4', bytes.fromhex('c40100'), bytes.fromhex('c4000013'),
                       bytes.fromhex('c40500'), bytes.fromhex('c4010113'),
                       bytes.fromhex('c4010050'), bytes.fromhex('c401001300')):
            with self.subTest(packet=packet.hex()):
                await self.fresh()
                await self.use()
                await self.receipt('material')
                before = copy.deepcopy(self.b.world['inventory'])
                sequence = self.b.skill_rx_seq
                await self.b.on_packet(packet, 102)
                self.assertEqual(self.b.skill_rx_seq, sequence)
                self.assertEqual(self.b.world['inventory'], before)
                self.assertEqual(self.result()['status'], 'unconfirmed')
                self.assertTrue(self.aborted)
                self.assertTrue(any(e['type'] == 'enchant_result_ignored' for e in self.b.events))
                self.assertEqual(len(self.sent), 1)

    async def test_known_downgrade_c4_conflicts_with_old_fixed_profile(self):
        await self.use()
        before = copy.deepcopy(self.b.world['inventory'])
        await self.b.on_packet(bytes.fromhex('c40400'), 101)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['inventory'], before)
        self.assertFalse(any(e['type']=='enchant_result_ignored' for e in self.b.events))
        self.assertEqual(len(self.sent), 1)

    async def test_late_c4_and_85_cannot_rewrite_any_terminal_receipt(self):
        for terminal in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            with self.subTest(terminal=terminal):
                await self.fresh()
                await self.use()
                if terminal == 'confirmed':
                    for kind in ('material', 'result', 'target'):
                        await self.receipt(kind)
                elif terminal == 'rejected':
                    await self.b.on_packet(bytes.fromhex('c40000'), 101)
                elif terminal == 'conflict':
                    await self.b.on_packet(bytes.fromhex('c4010014'), 101)
                else:
                    await self.b.on_packet(b'\xc4', 101)
                result, history = copy.deepcopy(self.result()), copy.deepcopy(self.b._inventory_previous)
                for packet in (b'\xc4', bytes.fromhex('c4010013'), bytes.fromhex('c40000')):
                    await self.b.on_packet(packet, 102)
                for kind in ('material', 'target'):
                    await self.receipt(kind)
                self.assertEqual(self.result(), result)
                self.assertEqual(self.b.inventory_requests[self.obj['request_id']], result)
                self.assertEqual(self.b._inventory_previous, history)
                self.assertEqual(len(self.sent), 1)

    async def test_replaced_owner_cannot_receive_old_evidence_or_unknown_c4_recovery(self):
        for coordinate in ('owner', 'entity', 'name', 'entry', 'epoch', 'client', 'zone', 'world'):
            with self.subTest(coordinate=coordinate):
                await self.fresh()
                await self.use()
                await self.receipt('material')
                operation = self.b.inventory_intent
                before = operation.public()
                self.change_context(coordinate)
                await self.receipt('result')
                await self.receipt('target')
                await self.b.on_packet(b'\xc4', 102)
                self.assertEqual(operation.public(), before)
                self.assertFalse(self.aborted)
                self.assertEqual(len(self.sent), 1)

    async def test_full_68_cannot_supply_missing_ack_or_slots(self):
        for present in (('material', 'target'), ('result',)):
            with self.subTest(present=present):
                await self.fresh()
                await self.use()
                for kind in present:
                    await self.receipt(kind)
                self.b.world['initial_sections'] = {}
                # Full inventory contains exactly the expected post-state, still not an ACK.
                records = [dict(self.material, count=1), dict(self.target, option=1, option_level=1)]
                packet = b'\x68\x02' + b''.join(bytes([r['slot']]) + self.update(r['slot'], r)[3:] for r in records) + b'\x00'
                await self.b.on_packet(packet, 103)
                self.assertEqual(self.result()['status'], 'unconfirmed')
                self.assertTrue(self.aborted)
                self.assertEqual(len(self.sent), 1)

    async def test_disconnect_history_new_entry_cannot_replay_or_backfill(self):
        await self.use()
        await self.receipt('material')
        operation = self.b.inventory_intent
        self.b.set_phase('reconnecting')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.b.epoch += 1
        self.b.inventory_intent = None
        self.b.inventory_requests = {}
        self.b.client.characters = []
        entry = next(bytes.fromhex(p['data']) for p in json.loads(
            (_paths.ROOT / 'tests/fixtures/entry-packets.json').read_text())
            if p['data'].startswith('66'))
        await self.b.on_packet(entry, 200)
        previous = copy.deepcopy(self.b.world['inventory_previous'])
        self.assertEqual(previous['original_epoch'], 1)
        self.assertTrue(previous['prior_session'])
        self.assertEqual(previous['operation']['status'], 'unconfirmed')
        self.b.phase, self.b.ready = 'online', True
        for kind in ('material', 'target', 'result'):
            await self.receipt(kind)
        self.assertEqual(self.b.world['inventory_previous'], previous)
        self.assertEqual(operation.public()['status'], 'unconfirmed')
        self.assertIsNone(self.b.world['inventory_operation'])
        self.assertEqual(self.b.inventory_requests, {})
        with self.assertRaises(ValueError):
            await self.use(dict(self.obj, epoch=self.b.epoch))
        self.assertEqual(self.sent, [bytes.fromhex('c3001312')])

    async def test_source_replacement_preserves_authority_and_conflicts(self):
        for slot, original in ((18, self.material), (19, self.target)):
            with self.subTest(slot=slot):
                await self.fresh()
                await self.use()
                replacement = dict(original, item=107)
                await self.b.on_packet(self.update(slot, replacement), 101)
                self.assertEqual(self.result()['status'], 'conflict')
                self.assertEqual(self.b.world['inventory']['pocket'][str(slot)], replacement)
                self.assertTrue(self.aborted)
                self.assertEqual(len(self.sent), 1)

    async def test_missing_c4_times_out_without_replay(self):
        await self.use()
        await self.receipt('material')
        await self.receipt('target')
        self.assertEqual(self.result()['status'], 'pending')
        await asyncio.gather(*list(self.b.tasks))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        await self.receipt('result')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(len(self.sent), 1)

    async def test_old_send_completion_cannot_abort_or_schedule_new_epoch(self):
        for failure in (False, True):
            with self.subTest(failure=failure):
                await self.fresh()
                async def replaced(payload, guard):
                    self.assertTrue(guard())
                    self.sent.append(payload)
                    self.b.epoch += 1
                    self.b.client = copy.copy(self.b.client)
                    self.b.inventory_intent = None
                    self.b.inventory_requests = {}
                    if failure:
                        raise OSError('synthetic old send failure')
                self.b.client.send_guarded = replaced
                with self.assertRaises(ValueError):
                    await self.use()
                self.assertFalse(self.aborted)
                self.assertTrue(self.b.ready)
                self.assertFalse(self.b.tasks)
                self.assertEqual(len(self.sent), 1)

    async def test_ambiguous_send_failure_never_rolls_back_or_retries(self):
        before = copy.deepcopy(self.b.world['inventory'])
        async def broken(payload):
            self.sent.append(payload)
            raise OSError('synthetic ambiguous send failure')
        self.b.client.send = broken
        self.assertEqual((await self.use())['status'], 'unconfirmed')
        self.assertEqual(self.b.world['inventory'], before)
        self.assertTrue(self.aborted)
        self.assertEqual(self.sent, [bytes.fromhex('c3001312')])

    async def test_old_send_completion_cannot_recover_replacement_owner(self):
        for failure in (False, True):
            with self.subTest(failure=failure):
                await self.fresh()
                async def replaced(payload, guard):
                    self.assertTrue(guard())
                    self.sent.append(payload)
                    self.change_context('owner')
                    if failure:
                        raise OSError('synthetic owner replaced during drain')
                self.b.client.send_guarded = replaced
                try:
                    await self.use()
                except ValueError:
                    pass  # A stale HTTP completion may be rejected.
                self.assertFalse(self.aborted, 'Old sender aborted replacement owner')
                self.assertFalse(self.b.tasks, 'Old sender scheduled recovery after owner replacement')
                self.assertTrue(self.b.ready)
                self.assertEqual(self.sent, [bytes.fromhex('c3001312')])


if __name__ == '__main__':
    unittest.main()
