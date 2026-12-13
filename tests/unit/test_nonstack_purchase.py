"""T801: preserve existing enhanced equipment during ordinary purchase.

Offline pure and production-session synthetic receipts; no live asset claims.
"""
import _paths
import copy
import struct
import unittest

import equipment_profiles
import test_shop_purchase_session as old
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile
from test_ordinary_purchase import record


def pocket():
    # Deliberately unordered: first empty is 1, existing enhanced201 is slot2.
    return {'2': record(2, 201, option=6, option_level=1, duration=90,
                        synergy=3, synergy_level=2), '0': record(0, 123)}


def purchased():
    return pocket() | {'1': record(1, 201)}


def intent(**changes):
    return OrdinaryPurchase(**(dict(request_id='nonstack', pocket=pocket(),
        gold=1000, rx_seq=10, profile=ordinary_purchase_profile(201),
        quantity=1, unit_price=100) | changes))


class NonstackPurchase(unittest.TestCase):
    def test_enhanced201_and_new_zero201_both_receipt_orders(self):
        for inventory_first in (True, False):
            use = intent()
            changed = purchased()
            original = copy.deepcopy(changed)
            calls = [lambda: use.observe_inventory(changed, 1, 11),
                     lambda: use.observe_gold(900, 12)]
            if not inventory_first:
                calls.reverse()
            self.assertIsNone(calls[0]())
            self.assertEqual(calls[1](), 'confirmed')
            self.assertEqual(use.public()['slot'], 1)
            self.assertEqual(changed, original)

    def test_old_nonstack_duration_can_elapse_before_and_after_new_record(self):
        use = intent()
        before = pocket()
        before['2']['duration'] = 89
        self.assertIsNone(use.observe_inventory(before, 2, 11))
        changed = purchased()
        changed['2']['duration'] = 0
        self.assertIsNone(use.observe_inventory(changed, 1, 12))
        self.assertEqual(use.observe_gold(900, 13), 'confirmed')

    def test_every_old_stable_field_mutation_conflicts_even_after_partial_receipt(self):
        for slot in ('0', '2'):
            for field in ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level'):
                for inventory_seen in (False, True):
                    with self.subTest(slot=slot, field=field, partial=inventory_seen):
                        use = intent()
                        if inventory_seen:
                            use.observe_inventory(purchased(), 1, 11)
                        changed = purchased()
                        changed[slot][field] += 1
                        self.assertEqual(use.observe_inventory(changed, int(slot), 12), 'conflict')
                        self.assertEqual(use.observe_gold(900, 13), 'conflict')

    def test_old_same_id_duration_increase_conflicts_before_and_after_partial_receipt(self):
        for stage in ('before', 'after', 'partial'):
            with self.subTest(stage=stage):
                use = intent()
                if stage == 'partial':
                    use.observe_inventory(purchased(), 1, 11)
                changed = pocket() if stage == 'before' else purchased()
                changed['2']['duration'] += 1
                self.assertEqual(use.observe_inventory(changed, 2, 12), 'conflict')
                self.assertEqual(use.observe_gold(900, 13), 'conflict')

    def test_new_record_must_be_exact_and_preserve_all_old_slots(self):
        variants = []
        for field in ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            changed = purchased()
            changed['1'][field] += 1
            variants.append(changed)
        changed = purchased(); del changed['2']; variants.append(changed)
        changed = purchased(); changed['3'] = changed.pop('2'); changed['3']['slot'] = 3
        variants.append(changed)
        variants.append(purchased() | {'3': record(3, 201)})
        variants.append(pocket() | {'3': record(3, 201)})
        changed = pocket(); changed['2'] = record(2, 201); variants.append(changed)
        for changed in variants:
            with self.subTest(changed=changed):
                self.assertEqual(intent().observe_inventory(changed, 1, 11), 'conflict')

    def test_wrong_delta_and_prebarrier_events_cannot_supply_proof(self):
        use = intent()
        self.assertIsNone(use.observe_inventory(purchased(), 1, 10))
        self.assertIsNone(use.observe_gold(900, 10))
        self.assertIsNone(use.observe_gold(900, 11))
        self.assertIsNone(use.observe_inventory(purchased(), 2, 12))
        self.assertFalse(use.public()['inventory_observed'])
        self.assertEqual(use.observe_inventory(purchased(), 1, 13), 'confirmed')

    def test_nonstack_count_and_full_pocket_still_rejected(self):
        for count in (0, 2, 65535):
            before = pocket(); before['2']['count'] = count
            with self.subTest(count=count), self.assertRaises(ValueError):
                intent(pocket=before)
        for quantity in (0, 2, True):
            with self.assertRaises(ValueError):
                intent(quantity=quantity)
        full = {str(i): record(i, 201, option=6, option_level=1) for i in range(80)}
        with self.assertRaisesRegex(ValueError, 'capacity'):
            intent(pocket=full)

    def test_stack875_nonordinary_records_still_rejected(self):
        for field in ('option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            before = {'2': record(2, 875, **{field: 1})}
            with self.subTest(field=field), self.assertRaises(ValueError):
                intent(pocket=before, profile=ordinary_purchase_profile(875))

    def test_profile_and_preimage_are_cloned_without_granting_wear_permission(self):
        before, approved = pocket(), ordinary_purchase_profile(201)
        frozen = copy.deepcopy(approved)
        self.assertEqual(approved['configuration']['equip_type'], 4)
        self.assertEqual(approved['configuration']['require_level'], 12)
        self.assertEqual(equipment_profiles.hero_mask(0) & (1 << 4), 0)
        # Wear permission is separately sourced from s_hero and s_item.
        self.assertEqual(equipment_profiles.profile(201)['equip_type'], 4)
        self.assertTrue(equipment_profiles.hero_mask(1) & (1 << 4))
        use = intent(pocket=before, profile=approved)
        before['2']['option_level'] = 0
        approved['configuration']['equip_type'] = 0
        approved['expected_new_fields']['option'] = 6
        approved['item'] = 123
        use.public()['status'] = 'confirmed'
        self.assertEqual(ordinary_purchase_profile(201), frozen)
        self.assertIsNone(use.observe_inventory(purchased(), 1, 11))
        self.assertEqual(use.observe_gold(900, 12), 'confirmed')


class NonstackSession(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await old.ShopPurchaseIntegration.asyncSetUp(self)
        self.b.world['map'] = '057'
        self.b.world['entities']['5:7']['resource'] = 33
        self.b.world['inventory']['pocket'] = pocket()
        self.b.shop_session.catalog.update(resource=33,
            items=[dict(slot=0, kind=2, resource=201, base_price=100)])
        self.obj.update(expected_resource=33, expected=dict(kind=2, resource=201,
            base_price=100, tax_ratio=100, quantity=1, total=100,
            profile_id='ordinary-201-v1'))

    async def asyncTearDown(self):
        await old.ShopPurchaseIntegration.asyncTearDown(self)

    async def buy(self):
        return await self.b.api_post('/api/shop/buy', self.obj)

    async def item(self):
        await self.b.on_packet(bytes([0x85, 1, 1]) +
            struct.pack('<HHBBIBB', 201, 1, 0, 0, 0, 0, 0), 101)

    async def gold(self):
        await self.b.on_packet(struct.pack('<BI', 0xbe, 900), 102)

    async def check_receipts(self, inventory_first):
        before = copy.deepcopy(self.b.world['inventory']['pocket'])
        self.assertEqual((await self.buy())['status'], 'pending')
        self.assertEqual(self.b.world['inventory']['pocket'], before)
        calls = [self.item, self.gold] if inventory_first else [self.gold, self.item]
        await calls[0]()
        self.assertEqual(self.b.world['shop_operation']['status'], 'pending')
        await calls[1]()
        self.assertEqual((await self.buy())['status'], 'confirmed')
        self.assertEqual(self.sent, [bytes.fromhex('9d076401000100')])
        self.assertEqual(self.b.world['inventory']['pocket'], purchased())

    async def test_85_then_be_and_duplicate_never_resends(self):
        await self.check_receipts(True)

    async def test_be_then_85_and_duplicate_never_resends(self):
        await self.check_receipts(False)

    async def test_partial_recovery_keeps_unknown_and_never_replays(self):
        await self.buy()
        await self.item()
        self.b.set_phase('reconnecting')
        self.b.epoch += 1
        self.b.world = copy.deepcopy(self.b.world)
        self.b.reset_shop_entry()
        self.b.reset_shop_purchase_entry()
        await self.gold()
        op = self.b.world['shop_operation']
        self.assertEqual(op['status'], 'unconfirmed')
        self.assertTrue(op['prior_session'] and op['inventory_observed'])
        self.assertFalse(op['gold_observed'])
        self.assertEqual(self.sent, [bytes.fromhex('9d076401000100')])


if __name__ == '__main__':
    unittest.main()
