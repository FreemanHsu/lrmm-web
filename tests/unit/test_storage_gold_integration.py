"""Root gold HTTP/production packet dispatch checks; synthetic, no network."""
import _paths
import copy
import struct
import unittest

import test_storage_integration as storage_tests


class GoldIntegration(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = storage_tests.StorageIntegrationTests.asyncSetUp
    asyncTearDown = storage_tests.StorageIntegrationTests.asyncTearDown
    open = storage_tests.StorageIntegrationTests.open

    async def prepare(self, gold=9000, stored=4200000000):
        self.b.world['player'].update(name='arlen1707', type=0, gold=gold,
                                      hp=100, max_hp=100, status=0)
        self.b.world.update(pets_snapshot_complete=True, skills_snapshot_complete=True)
        self.b.seen.add(0x68)
        self.b.reset_owner_pet_entry()
        self.b.gold_context = (self.b.epoch, self.b.client, self.b.world)
        await self.open()
        await self.b.on_packet(bytes.fromhex('f809003c003c00') + struct.pack('<I', stored), 100)
        return self.intent()

    def intent(self, **changes):
        f = self.b.storage_session_view()
        return dict(epoch=self.b.epoch, request_id='gold-one', session_id=f['session_id'],
                    generation=f['generation'], revision=f['state']['revision'],
                    direction='withdraw', amount=100,
                    expected_gold=self.b.world['player']['gold'],
                    expected_stored_gold=f['state']['catalog']['stored_gold']) | changes

    async def send(self, obj):
        return await self.b.api_post('/api/storage/gold', obj)

    async def carried(self, value):
        await self.b.on_packet(b'\xbe' + struct.pack('<I', value), 101)

    async def stored(self, value):
        await self.b.on_packet(b'\xf8\x0b\x01' + struct.pack('<I', value), 102)

    async def test_real_router_and_dual_balance_roundtrip_no_replay(self):
        obj = await self.prepare()
        assets = copy.deepcopy(self.b.world['inventory'])
        await self.send(obj)
        self.assertEqual(self.sent[-1], bytes.fromhex('f7070a0264000000'))
        for gate in (self.b.check_shop_idle, self.b._pet_summon_other_idle,
                     self.b._pet_revive_other_idle):
            with self.assertRaises(ValueError): gate()
        await self.carried(9100)
        self.assertEqual(self.b.storage_gold_operation_view()['status'], 'pending')
        await self.stored(4199999900)
        self.assertEqual(self.b.storage_gold_operation_view()['status'], 'confirmed')
        self.assertEqual(self.b.state()['storage_gold_operation']['kind'], 'storage_gold')
        self.assertEqual(len(self.b.state()['storage_gold_operations']), 1)
        count = len(self.sent)
        self.assertEqual((await self.send(obj))['status'], 'confirmed')
        self.assertEqual(len(self.sent), count)
        obj = self.intent(request_id='gold-return', direction='deposit')
        await self.send(obj)
        await self.carried(9000)
        await self.stored(4200000000)
        self.assertEqual(self.b.storage_gold_operation_view()['status'], 'confirmed')
        self.assertEqual(self.b.world['inventory'], assets)
        self.assertEqual(self.b.storage_state.catalog['stored_gold'], 4200000000)
        self.assertTrue(self.b.storage_capabilities_view()['84']['gold'])

    async def test_destination_limit_refusal_does_not_mutate_or_route_to_items(self):
        await self.prepare()
        obj = self.intent(direction='deposit')
        await self.send(obj)
        await self.b.on_packet(bytes.fromhex('f80503'), 101)
        op = self.b.storage_gold_operation_view()
        self.assertEqual((op['status'], op['raw_result']), ('rejected', 3))
        self.assertIsNone(self.b.storage_operation_view())
        self.assertEqual(self.b.world['player']['gold'], 9000)
        self.assertEqual(self.b.storage_state.catalog['stored_gold'], 4200000000)
        self.b.check_storage_idle()

    async def test_source_insufficient_uses_known_shared_mode9(self):
        await self.prepare(stored=50)
        await self.send(self.intent())
        await self.b.on_packet(bytes.fromhex('f80509'), 101)
        op = self.b.storage_gold_operation_view()
        self.assertEqual((op['status'], op['raw_result']), ('rejected', 9))
        self.assertEqual(self.b.world['player']['gold'], 9000)
        self.assertEqual(self.b.storage_state.catalog['stored_gold'], 50)

    async def test_partial_then_refusal_recovers_without_synthetic_refund(self):
        obj = await self.prepare()
        await self.send(obj)
        await self.carried(9100)
        await self.b.on_packet(bytes.fromhex('f80509'), 102)
        self.assertEqual(self.b.storage_gold_operation_view()['status'], 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['player']['gold'], 9100)
        self.assertEqual(len(self.sent), 2)

    async def test_full_inventory_replacement_is_not_gold_ack(self):
        obj = await self.prepare()
        await self.send(obj)
        self.b.world['initial_sections'] = {}
        await self.b.on_packet(bytes.fromhex('680000'), 101)
        self.assertEqual(self.b.storage_gold_operation_view()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_invalid_or_stale_intents_do_not_write(self):
        obj = await self.prepare()
        for patch in ({'amount':0}, {'amount':True}, {'amount':4200000001},
                      {'expected_gold':9001}, {'revision':0}, {'epoch':0},
                      {'expected_stored_gold':4200000001}, {'raw_action':1}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                await self.send(obj | patch)
        self.assertEqual(len(self.sent), 1)

    async def test_unsolicited_gold_delta_updates_catalog_not_an_ack(self):
        await self.prepare()
        revision = self.b.storage_state.revision
        await self.stored(4199999900)
        self.assertEqual(self.b.storage_state.catalog['stored_gold'], 4199999900)
        self.assertEqual(self.b.storage_state.revision, revision+1)
        self.assertIsNone(self.b.storage_gold_operation_view())


if __name__ == '__main__': unittest.main()
