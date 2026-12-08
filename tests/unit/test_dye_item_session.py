"""T788: production Standalone API/dispatcher tests; synthetic, no networking."""
import _paths
import asyncio
import copy
import json
import struct
import unittest

import test_hp_session
from client import ProtocolError


class DyeItemSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_hp_session.HpSessionTests.asyncSetUp(self)
        self.item.update(item=806, count=1)
        self.b.world['inventory']['pocket'] = {'18': copy.deepcopy(self.item)}
        self.b.world['player'].update(name='arlen1707', color=1234, status=0)
        self.b.world.update(map='111', pets_snapshot_complete=True,
                            skills_snapshot_complete=True)
        self.b.seen.add(0x68)
        self.b.reset_owner_pet_entry()
        self.b.world['pets_snapshot_complete'] = True
        self.b.gold_context = (self.b.epoch, self.b.client, self.b.world)
        self.obj.update(expected=copy.deepcopy(self.item), expected_color=1234,
                        request_id='dye-offline-1')

    asyncTearDown = test_hp_session.HpSessionTests.asyncTearDown
    update = test_hp_session.HpSessionTests.update

    async def fresh(self):
        await self.asyncTearDown()
        await self.asyncSetUp()

    async def use(self, obj=None):
        return await self.b.api_post('/api/inventory/use-dye', self.obj if obj is None else obj)

    async def color(self, value=8569):
        await self.b.on_packet(b'\xfc\x00' + struct.pack('<H', value), 100)

    async def remove(self):
        await self.b.on_packet(self.update(18), 101)

    def result(self):
        return self.b.world['inventory_operation']

    async def test_three_fixed_profiles_both_packet_orders_and_duplicate_id(self):
        for item, color in ((806, 8569), (807, 23017), (808, 22176)):
            for color_first in (True, False):
                with self.subTest(item=item, color_first=color_first):
                    await self.fresh()
                    self.item['item'] = item
                    self.obj['expected'] = copy.deepcopy(self.item)
                    self.b.world['inventory']['pocket']['18'] = copy.deepcopy(self.item)
                    before = copy.deepcopy(self.b.world['inventory'])
                    result = await self.use()
                    self.assertEqual(result['status'], 'pending')
                    self.assertEqual(result['expected_after'], {'color': color})
                    self.assertEqual(self.sent, [bytes.fromhex('841203')])
                    self.assertEqual(self.b.world['inventory'], before)
                    self.assertEqual(self.b.world['player']['color'], 1234)
                    if color_first:
                        await self.color(color)
                    else:
                        await self.remove()
                    self.assertEqual(self.result()['status'], 'pending')
                    if color_first:
                        await self.remove()
                    else:
                        await self.color(color)
                    self.assertEqual(self.result()['status'], 'confirmed')
                    self.assertEqual(self.result()['observed'], {'source': True, 'color': color})
                    self.assertNotIn('18', self.b.world['inventory']['pocket'])
                    self.assertEqual(self.b.world['player']['color'], color)
                    await self.color(color)
                    await self.remove()
                    replay = await self.use()
                    self.assertEqual(replay['status'], 'confirmed')
                    replay['observed']['source'] = False
                    self.assertTrue((await self.use())['observed']['source'])
                    self.assertEqual(self.sent, [bytes.fromhex('841203')])

    async def test_same_color_requires_actual_source_removal_and_still_consumes(self):
        self.obj['expected_color'] = self.b.world['player']['color'] = 8569
        await self.use()
        await self.color()
        await self.b.on_packet(self.update(18, self.item), 101)
        self.assertEqual(self.result()['status'], 'pending')
        await self.remove()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.sent, [bytes.fromhex('841203')])

    async def test_input_rejection_and_shared_request_id_never_add_writes(self):
        for patch in ({'epoch': True}, {'epoch': 0}, {'source_slot': True},
                      {'expected_color': True}, {'expected_color': -1},
                      {'expected_color': 65536}, {'expected_color': 1235},
                      {'target': 3}, {'quantity': 1}, {'color': 8569},
                      {'expected': dict(self.item, count=2)},
                      {'expected': dict(self.item, duration=1)},
                      {'expected': dict(self.item, item=809)}, {'request_id': 'bad id'}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                await self.use(dict(self.obj, **patch))
        self.assertEqual(self.sent, [])
        await self.use()
        for patch in ({'request_id': 'second'}, {'expected_color': 4321},
                      {'expected': dict(self.item, item=807)}):
            with self.assertRaises(ValueError):
                await self.use(dict(self.obj, **patch))
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/inventory/move', dict(
                epoch=1, request_id=self.obj['request_id'], source_slot=18,
                target_slot=79, expected=self.item))
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/pickup', {'epoch': 1, 'drop_id': 0})
        self.assertEqual(len(self.sent), 1)

    async def test_epoch_rechecked_after_request_lock_wait(self):
        await self.b.request_lock.acquire()
        task = asyncio.create_task(self.use())
        await asyncio.sleep(0)
        self.b.epoch += 1
        self.b.request_lock.release()
        with self.assertRaises(ValueError):
            await task
        self.assertEqual(self.sent, [])

    async def test_write_lock_rechecks_source_color_death_and_owner(self):
        for change in ('source', 'color', 'death', 'owner', 'entity', 'name', 'entry'):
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
                if change == 'source':
                    self.b.world['inventory']['pocket']['18']['count'] = 2
                elif change == 'color':
                    await self.color()
                elif change == 'death':
                    self.b.world['player']['hp'] = 0
                elif change == 'owner':
                    self.b.owner_pet_context = None
                elif change == 'entity':
                    self.b.world['player']['entity_id'] += 1
                elif change == 'name':
                    self.b.world['player']['name'] = 'different-owner'
                else:
                    self.b.entry_generation += 1
                release.set()
                if change == 'entry':
                    with self.assertRaises(ValueError):
                        await task
                else:
                    self.assertEqual((await task)['status'], 'unconfirmed')
                self.assertEqual(self.sent, [])

    async def test_prewrite_packets_update_authority_but_cannot_confirm(self):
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
        await self.color()
        await self.remove()
        self.assertEqual(self.b.world['player']['color'], 8569)
        self.assertEqual(self.result()['status'], 'pending')
        self.assertEqual(self.b.inventory_intent.public()['observed'], {'source': False, 'color': None})
        release.set()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.sent, [])

    async def test_full_68_cannot_supply_missing_consumption_evidence(self):
        await self.use()
        await self.color()
        # Empty complete inventory: no equipment, no pocket entries.
        self.b.world['initial_sections'] = {}
        await self.b.on_packet(b'\x68\x00\x00', 102)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent), 1)

    async def test_wrong_color_preserves_authority_and_conflicts(self):
        await self.use()
        await self.remove()
        await self.color(23017)
        self.assertEqual(self.b.world['player']['color'], 23017)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.result()['observed'], {'source': True, 'color': 23017})
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent), 1)

    async def test_late_malformed_fc_cannot_rewrite_conflict_receipt(self):
        await self.use()
        await self.remove()
        await self.color(23017)
        terminal = copy.deepcopy(self.result())
        history = copy.deepcopy(self.b._inventory_previous)
        await self.b.on_packet(b'\xfc\x01\x79\x21', 103)
        self.assertEqual(self.result(), terminal)
        self.assertEqual(self.b.inventory_requests[self.obj['request_id']], terminal)
        self.assertEqual(self.b._inventory_previous, history)
        self.assertEqual(self.b.world['player']['color'], 23017)
        self.assertEqual(len(self.sent), 1)

    async def test_malformed_fc_cannot_abort_replacement_owner_for_old_intent(self):
        await self.use()
        operation = self.b.inventory_intent
        before = operation.public()
        self.b.owner_pet_context = None
        await self.b.on_packet(b'\xfc\x01\x79\x21', 103)
        self.assertEqual(operation.public(), before)
        self.assertFalse(self.aborted)
        self.assertTrue(self.b.ready)
        self.assertEqual(self.b.world['player']['color'], 1234)
        self.assertEqual(len(self.sent), 1)

    async def test_malformed_or_unknown_fc_does_not_pollute_authority(self):
        for packet in (b'\xfc', b'\xfc\x00\x79', b'\xfc\x00\x79\x21\x00',
                       b'\xfc\x01\x79\x21', b'\xfc\xff\x79\x21'):
            with self.subTest(packet=packet.hex()):
                await self.fresh()
                await self.use()
                await self.remove()
                before = self.b.skill_rx_seq
                await self.b.on_packet(packet, 102)
                self.assertEqual(self.b.world['player']['color'], 1234)
                self.assertEqual(self.b.skill_rx_seq, before)
                self.assertEqual(self.result()['status'], 'unconfirmed')
                self.assertFalse(any(e['type'] == 'character_color' for e in self.b.events))
                self.assertTrue(self.aborted)
                self.assertEqual(len(self.sent), 1)

    async def test_passive_fc_updates_only_current_owner_without_intent(self):
        remote = copy.deepcopy(self.b.world['entities'])
        await self.color(23017)
        self.assertEqual(self.b.world['player']['color'], 23017)
        self.assertEqual(self.b.world['entities'], remote)
        event = [e for e in self.b.events if e['type'] == 'character_color'][-1]
        self.assertEqual((event['channel'], event['color'], event['epoch']), (0, 23017, 1))
        self.assertIsNone(self.b.inventory_intent)
        self.assertEqual(self.sent, [])
        self.b.set_phase('reconnecting')
        await self.color(22176)
        self.assertEqual(self.b.world['player']['color'], 23017)

    async def test_rx_floor_cannot_accumulate_either_evidence(self):
        await self.use()
        operation = self.b.inventory_intent
        self.b.skill_rx_seq = operation._gateway_rx_floor
        self.b.observe_dye_color(0, 8569)
        self.b.world['inventory']['pocket'].pop('18')
        self.b.observe_inventory(slot=18)
        self.assertEqual(operation.public()['observed'], {'source': False, 'color': None})
        self.assertEqual(self.result()['status'], 'pending')

    async def test_disconnect_history_and_new_entry_never_replay_or_backfill(self):
        await self.use()
        await self.remove()
        operation = self.b.inventory_intent
        self.b.set_phase('reconnecting')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        await self.color()
        self.assertEqual(self.b.world['player']['color'], 1234)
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
        self.b.phase = 'online'
        self.b.ready = True
        await self.color()
        await self.remove()
        self.assertEqual(self.b.world['inventory_previous'], previous)
        self.assertEqual(operation.public()['status'], 'unconfirmed')
        self.assertEqual(self.b.inventory_requests, {})
        self.assertIsNone(self.b.world['inventory_operation'])
        with self.assertRaises(ValueError):
            await self.use(dict(self.obj, epoch=self.b.epoch))
        self.assertEqual(self.sent, [bytes.fromhex('841203')])

    async def test_old_send_completion_cannot_abort_or_schedule_new_session(self):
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
                        raise OSError('synthetic old transport failure')
                self.b.client.send_guarded = replaced
                with self.assertRaises(ValueError):
                    await self.use()
                self.assertFalse(self.aborted)
                self.assertTrue(self.b.ready)
                self.assertFalse(self.b.tasks)
                self.assertEqual(len(self.sent), 1)

    async def test_changed_owner_after_color_cannot_confirm_from_late_source(self):
        for coordinate in ('owner', 'entity', 'name', 'entry', 'epoch', 'client', 'zone', 'world'):
            for color_first in (True, False):
                with self.subTest(coordinate=coordinate, color_first=color_first):
                    await self.fresh()
                    await self.use()
                    if color_first:
                        await self.color()
                    else:
                        await self.remove()
                    operation = self.b.inventory_intent
                    before = operation.public()
                    if coordinate == 'owner':
                        self.b.owner_pet_context = None
                    elif coordinate == 'entity':
                        self.b.world['player']['entity_id'] += 1
                    elif coordinate == 'name':
                        self.b.world['player']['name'] = 'different-owner'
                    elif coordinate == 'entry':
                        self.b.entry_generation += 1
                    elif coordinate == 'epoch':
                        self.b.epoch += 1
                    elif coordinate == 'client':
                        self.b.client = copy.copy(self.b.client)
                    elif coordinate == 'zone':
                        self.b.client.zone = copy.copy(self.b.client.zone)
                    else:
                        self.b.world = copy.deepcopy(self.b.world)
                    if color_first:
                        await self.remove()
                    else:
                        await self.color()
                    self.assertEqual(operation.public(), before)
                    self.assertNotEqual(self.result()['status'], 'confirmed')
                    self.assertEqual(len(self.sent), 1)

    async def test_source_replacement_is_conflict_without_asset_rollback(self):
        await self.use()
        await self.color()
        replacement = dict(self.item, item=807)
        await self.b.on_packet(self.update(18, replacement), 102)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.b.world['inventory']['pocket']['18'], replacement)
        self.assertEqual(self.b.world['player']['color'], 8569)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent), 1)

    async def test_partial_timeout_reconciles_once_without_replay(self):
        await self.use()
        await self.color()
        await asyncio.gather(*list(self.b.tasks))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertFalse(self.b.ready)
        await self.remove()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(len(self.sent), 1)

    async def test_ambiguous_send_failure_preserves_authority_and_never_retries(self):
        before = copy.deepcopy(self.b.world['inventory'])
        async def broken(payload):
            self.sent.append(payload)
            raise OSError('synthetic ambiguous send failure')
        self.b.client.send = broken
        result = await self.use()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['inventory'], before)
        self.assertEqual(self.b.world['player']['color'], 1234)
        self.assertEqual(self.sent, [bytes.fromhex('841203')])


if __name__ == '__main__':
    unittest.main()
