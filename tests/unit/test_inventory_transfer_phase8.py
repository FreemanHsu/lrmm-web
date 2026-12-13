"""Phase 8 item boundaries. Synthetic pocket, owner, transport and warehouse."""
import _paths
from copy import deepcopy
import struct
import unittest

import test_standalone
from inventory_transfer_profiles import ordinary_stack, transfer_capability
from player_trade import plain, public_item
from quest_consumption import ConsumptionQuestIntent
from shop_sale_price import profile as sale_profile
from test_inventory_transfer import record


LEGACY = [311, 319, 875, 3704, 3705, 8101, 8127, 8143, 8144, 8205, 8344, 8345, 9391]
CURRENT = [311, 319, 357, 875, 3704, 3705, 8101, 8127, 8143, 8144, 8205, 8344, 8345, 9391]


def update(row):
    return struct.pack('<BBBHHBBIBB', 0x85, row['slot'], 1, row['item'], row['count'],
                       row['option'], row['option_level'], row['duration'],
                       row['synergy'], row['synergy_level'])


class Phase8Items(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_standalone.SessionTests.asyncSetUp(self)
        self.b.loaded = True
        self.b.client.characters = []
        self.b.world['player'].update(name=self.b.client.character['name'], type=0, entity_id=22,
                                      hp=100, max_hp=100, status=0, gold=9000)
        self.source = record(1, 357, 999)
        self.b.world.update(map='057', pets={}, entities={}, pickup_pending={}, drops={},
                            inventory=dict(pocket={'1': self.source}, equipment={}),
                            pets_snapshot_complete=True, skills_snapshot_complete=True, initial_sections={})
        self.b.seen.add(0x68)
        self.b.reset_owner_pet_entry()
        self.obj = dict(epoch=1, request_id='split', source_slot=1, target_slot=79, count=1,
                        expected_source=deepcopy(self.source), expected_target=None)

    async def asyncTearDown(self):
        await test_standalone.SessionTests.asyncTearDown(self)

    async def transfer(self, **changes):
        return await self.b.api_post('/api/inventory/transfer', self.obj | changes)

    def test_two_fresh_capabilities_do_not_change_sale_trade_or_storage(self):
        state = self.b.state()
        self.assertEqual(state['inventory_transfer_capability'],
                         dict(profile_id='ordinary-stack-transfer-v1', items=LEGACY, max_count=999))
        self.assertEqual(state['inventory_transfer_capability_v2'],
                         dict(profile_id='ordinary-stack-transfer-v2', items=CURRENT, max_count=999))
        state['inventory_transfer_capability_v2']['items'].clear()
        self.assertEqual(transfer_capability(version=2)['items'], CURRENT)
        self.assertEqual(transfer_capability()['items'], LEGACY)
        for version in (True, False, '2', 2.0, 0, 3, None):
            with self.assertRaises(ValueError):
                transfer_capability(version=version)
        self.assertTrue(ordinary_stack(self.source, 1))
        self.assertFalse(ordinary_stack(record(1, 5917, 1), 1))
        self.assertIsNone(sale_profile(357))
        self.assertEqual(sale_profile(5917)['base_price'], 2750)
        self.assertFalse(plain(public_item(record(1, 357, 1))))
        self.assertTrue(plain(public_item(record(1, 5917, 1))))
        for cap in state['storage_capabilities'].values():
            self.assertEqual(cap['item_ids'], [5904, 5917, 8115])
            self.assertEqual(cap['stack_limits'], {'8115': 999})

    async def test_leaf_split_and_merge_at_limit_need_both_real_slots(self):
        self.assertEqual((await self.transfer(count=998))['status'], 'pending')
        self.assertEqual(self.b.world['inventory']['pocket']['1']['count'], 999)
        left, right = record(1, 357, 1), record(79, 357, 998)
        await self.b.on_packet(update(left), 100)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        await self.b.on_packet(update(right), 101)
        self.assertEqual((await self.transfer(count=998))['status'], 'confirmed')
        merge = dict(request_id='merge', expected_source=left, expected_target=right)
        self.assertEqual((await self.transfer(**merge))['mode'], 'merge')
        await self.b.on_packet(b'\x85\1\0', 102)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        await self.b.on_packet(update(record(79, 357, 999)), 103)
        self.assertEqual((await self.transfer(**merge))['status'], 'confirmed')
        self.assertEqual(self.b.world['inventory']['pocket'], {'79': record(79, 357, 999)})
        self.assertEqual(self.sent, [bytes.fromhex('8300014fe603'), bytes.fromhex('8300014f0100')])

    async def test_no_wire_for_full_destination_overflow_nonordinary_or_wrong_item(self):
        pocket = self.b.world['inventory']['pocket']
        for destination, quantity in ((999, 1), (998, 2), (500, 500), (1, 999)):
            target = pocket['79'] = record(79, 357, destination)
            with self.assertRaises(ValueError):
                await self.transfer(count=quantity, expected_target=target)
        for changes in [dict(item=5917), dict(count=1000), dict(count=True),
                        *[{field: 1} for field in ('option', 'option_level', 'duration',
                                                    'synergy', 'synergy_level')]]:
            invalid = dict(record(79, 357, 1), **changes)
            pocket['79'] = invalid
            with self.assertRaises(ValueError):
                await self.transfer(expected_target=invalid)
            pocket.pop('79')
            bad_source = dict(self.source, **changes)
            with self.assertRaises(ValueError):
                await self.transfer(expected_source=bad_source)
        for amount in (0, 999, 1000, False, '1'):
            with self.assertRaises(ValueError):
                await self.transfer(count=amount)
        self.assertEqual(self.sent, [])

    async def test_partial_leaf_and_new_snapshot_never_confirm_or_replay(self):
        await self.transfer()
        await self.b.on_packet(update(record(1, 357, 998)), 100)
        self.b.world['inventory']['pocket']['79'] = record(79, 357, 1)
        self.b.observe_inventory(full=True)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent), 1)

    def test_split_quest_item_still_consumes_one_at_lowest_slot(self):
        inventory = dict(pocket={'79': record(79, 357, 998), '1': record(1, 357, 1)}, equipment={})
        before = dict(inventory=inventory, quests={'1': 2, '2': 1}, gold=9000)
        for slot in (1, 79):
            op = ConsumptionQuestIntent(request_id='one', action='submit', expected=deepcopy(before),
                                        npc=3, sequence=10)
            after = deepcopy(inventory)
            if slot == 1:
                del after['pocket']['1']
                result = op.observe(b'\x85\1\0', sequence=11, inventory=after)
                self.assertIsNone(result)
                self.assertEqual(op.public()['observed']['consumed'][0]['slot'], 1)
            else:
                row = after['pocket']['79'] = record(79, 357, 997)
                self.assertEqual(op.observe(update(row), sequence=11, inventory=after), 'conflict')

    async def warehouse(self):
        self.b.world['entities']['5:7'] = dict(key='5:7', kind=5, id=7, resource=84, cell=[11, 11])
        self.b.reset_storage_entry()
        await self.b.api_post('/api/storage/open', dict(epoch=1, request_id='open', npc_key='5:7',
                                                       expected_resource=84))
        await self.b.on_packet(bytes.fromhex('f809001400140000000000'), 100)

    async def store(self, row, direction='deposit', request='store', quantity=1):
        flow = self.b.storage_session_view()
        return await self.b.api_post('/api/storage/item', dict(
            epoch=1, request_id=request, session_id=flow['session_id'], generation=flow['generation'],
            revision=flow['state']['revision'], direction=direction, source_slot=row['slot'],
            quantity=quantity, expected_source=deepcopy(row)))

    async def test_glove_only_one_piece_storage_and_no_same_id_destination(self):
        await self.warehouse()
        glove = record(3, 5917, 1)
        self.b.world['inventory']['pocket']['3'] = glove
        await self.store(glove)
        self.assertEqual(self.sent[-1], bytes.fromhex('f7070401030100'))
        await self.b.on_packet(bytes.fromhex('f8050100') + update(glove)[3:], 101)
        self.assertEqual(self.b.storage_operation_view()['status'], 'pending')
        await self.b.on_packet(b'\x85\3\0', 102)
        self.assertEqual(self.b.storage_operation_view()['status'], 'confirmed')
        stored = self.b.storage_state.detailed_item(0)
        self.assertEqual(stored, record(0, 5917, 1))
        self.b.world['inventory']['pocket']['7'] = record(7, 5917, 1)
        with self.assertRaises(ValueError):
            await self.store(stored, 'withdraw', 'duplicate')
        del self.b.world['inventory']['pocket']['7']
        await self.store(stored, 'withdraw', 'take')
        self.assertEqual(self.sent[-1], bytes.fromhex('f7070402000100'))
        await self.b.on_packet(update(record(2, 5917, 1)), 103)
        self.assertEqual(self.b.storage_operation_view()['status'], 'pending')
        await self.b.on_packet(bytes.fromhex('f8050000'), 104)
        self.assertEqual(self.b.storage_operation_view()['status'], 'confirmed')
        self.assertEqual(self.b.world['inventory']['pocket'], {'1': self.source, '2': record(2, 5917, 1)})
        self.assertEqual(len(self.sent), 3)

    async def test_warehouse_rejects_leaves_timed_modified_and_extra_quantity(self):
        await self.warehouse()
        for changes in [dict(item=357), dict(item=5916), dict(item=5918), dict(count=2),
                        *[{field: 1} for field in ('option', 'option_level', 'duration',
                                                    'synergy', 'synergy_level')]]:
            row = self.b.world['inventory']['pocket']['3'] = dict(record(3, 5917, 1), **changes)
            with self.assertRaises(ValueError):
                await self.store(row)
        glove = self.b.world['inventory']['pocket']['3'] = record(3, 5917, 1)
        with self.assertRaises(ValueError):
            await self.store(glove, quantity=2)
        self.assertEqual(self.sent, [bytes.fromhex('f70708')])
