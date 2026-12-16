"""Town supply merchants, real handlers and synthetic in-memory transport only."""
import _paths
import csv
import struct
import unittest

from shop_session import shop_capabilities
from shop_purchase_profile import ordinary_purchase_profiles
from shop_towns import TOWNS, town_purchase_profile
import test_shop_purchase_session as purchase
import test_shop_sale_session as sale


class TownPurchases(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = purchase.ShopPurchaseIntegration.asyncSetUp
    asyncTearDown = purchase.ShopPurchaseIntegration.asyncTearDown

    async def catalog(self, merchant, item):
        b = self.b
        b.world['map'] = TOWNS[merchant][0]
        b.world['entities']['5:7']['resource'] = merchant
        b.reset_shop_entry()
        await b.api_post('/api/shop/open', dict(epoch=1, request_id='town',
            npc_key='5:7', expected_resource=merchant))
        self.assertEqual(self.sent, [bytes.fromhex('9b0700')])
        # Deliberately different from any static price.
        await b.on_packet(b'\x9c\x07\0\x64\1' + struct.pack('<BII', 2, item, 731), 100)
        self.obj.update(expected_resource=merchant,
            expected=dict(kind=2, resource=item, base_price=731, tax_ratio=100,
                          quantity=1, total=731, profile_id=f'ordinary-{item}-v1'))

    async def buy(self):
        return await self.b.api_post('/api/shop/buy', self.obj)

    async def confirm(self, merchant, item):
        await self.catalog(merchant, item)
        self.assertEqual((await self.buy())['status'], 'pending')
        await purchase.ShopPurchaseIntegration.item(self, item=item)
        self.assertEqual(self.b.world['shop_operation']['status'], 'pending')
        await purchase.ShopPurchaseIntegration.gold(self, 269)
        result = await self.buy()
        self.assertEqual((result['status'], result['npc_resource']), ('confirmed', merchant))
        self.assertEqual(self.sent, [bytes.fromhex('9b0700'), bytes.fromhex('9d076401000100')])

    async def test_catalog_before_request_write_ignored(self):
        original = self.b.client.send_guarded

        async def early(body, guard):
            await self.b.on_packet(bytes.fromhex('9c07006400'), 99)
            self.assertIsNone(self.b.shop_session.catalog)
            await original(body, guard)
        self.b.client.send_guarded = early
        await self.catalog(55, 6050)
        self.assertEqual(self.b.shop_session.catalog['items'][0]['resource'], 6050)

    async def test_057_level_12_weapon(self):
        self.b.world['player'].update(type=3, level=12)
        await self.confirm(33, 211)
        self.assertEqual(self.b.world['inventory']['pocket']['0']['item'], 211)

    async def test_059_repeated_herb_slots_keep_separate_quotes_and_receipts(self):
        # Only the row order and item IDs are sourced. Both prices are test inputs.
        with (_paths.ROOT / 'research/s0/c/npc_sale.csv').open(encoding='utf-8') as source:
            stock = [int(r['sale_idx']) for r in csv.DictReader(source) if r['npc_idx'] == '58']
        self.assertEqual(len(stock), 57)
        self.assertEqual([i for i, item in enumerate(stock) if item == 299], [0, 29])
        self.assertEqual([i for i, item in enumerate(stock) if item == 4368], [14, 43])
        b = self.b
        b.world['map'] = '059'
        b.world['entities']['5:7']['resource'] = 58
        b.reset_shop_entry()
        await b.api_post('/api/shop/open', dict(epoch=1, request_id='herbs',
            npc_key='5:7', expected_resource=58))
        offers = b''.join(struct.pack('<BII', 2, item, 7 if slot == 29 else 2)
                          for slot, item in enumerate(stock))
        await b.on_packet(bytes([0x9c, 7, 0, 100, len(stock)]) + offers, 100)
        balance, count = 1000, 0
        wires = [bytes.fromhex('9b0700')]
        for slot, unit, quantity in ((29, 7, 3), (0, 2, 2)):
            obj = dict(self.obj, request_id=f'buy-{slot}', expected_resource=58, slot=slot,
                       expected=dict(kind=2, resource=299, base_price=unit, tax_ratio=100,
                                     quantity=quantity, total=quantity * unit, profile_id='ordinary-299-v1'))
            with self.assertRaisesRegex(ValueError, '价格'):
                await b.api_post('/api/shop/buy', dict(obj, slot=29-slot))
            self.assertEqual(self.sent, wires)
            pending = await b.api_post('/api/shop/buy', obj)
            self.assertEqual((pending['status'], pending['catalog_slot']), ('pending', slot))
            wires.append(bytes([0x9d, 7, 100, 1, slot, quantity, 0]))
            self.assertEqual(self.sent, wires)
            balance -= quantity * unit
            count += quantity
            await b.on_packet(bytes([0x85, 0, 1])+struct.pack('<HHBBIBB', 299, count, 0, 0, 0, 0, 0), 101)
            self.assertEqual(b.world['shop_operation']['status'], 'pending')
            await purchase.ShopPurchaseIntegration.gold(self, balance)
            result = await b.api_post('/api/shop/buy', obj)
            self.assertEqual((result['status'], result['catalog_slot'], result['slot'],
                              result['unit_price'], result['total_price']),
                             ('confirmed', slot, 0, unit, quantity * unit))
            self.assertEqual(self.sent, wires, 'receipt lookup must not repeat a purchase')
        self.assertEqual(b.world['inventory']['pocket']['0']['count'], 5)
        self.assertEqual(b.world['player']['gold'], 975)

    async def test_059_level_22_weapon(self):
        await self.confirm(11, 212)

    async def test_063_armor(self):
        await self.confirm(31, 233)

    async def test_060_armor_first_slot(self):
        await self.confirm(30, 6035)

    async def test_067_general_store(self):
        await self.confirm(61, 4376)

    async def test_wrong_vendor_even_if_catalog_lists_item(self):
        await self.catalog(30, 6042)
        with self.assertRaises(ValueError):
            await self.buy()
        self.assertEqual(len(self.sent), 1)

    async def test_merchant_replaced_while_waiting_on_writer(self):
        await self.catalog(14, 6045)
        original = self.b.client.send_guarded

        async def replaced(body, guard):
            entities = self.b.world['entities']
            entities['5:7'] = entities['5:7'].copy()
            await original(body, guard)
        self.b.client.send_guarded = replaced
        self.assertEqual((await self.buy())['status'], 'unconfirmed')
        self.assertEqual(len(self.sent), 1)

    async def test_prewrite_matching_deltas_are_not_receipts(self):
        await self.catalog(53, 6040)
        original = self.b.client.send_guarded

        async def early(body, guard):
            await purchase.ShopPurchaseIntegration.item(self, item=6040)
            await purchase.ShopPurchaseIntegration.gold(self, 269)
            self.assertEqual(self.b.world['shop_operation']['status'], 'pending')
            await original(body, guard)
        self.b.client.send_guarded = early
        result = await self.buy()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertFalse(result['inventory_observed'] or result['gold_received'])
        self.assertEqual(len(self.sent), 1)

    def test_npc_bound_profiles_and_wear_levels(self):
        caps = shop_capabilities()
        self.assertEqual(set(TOWNS), {12, 14, 30, 34, 53, 55, 59, 61, 11, 13, 29, 31, 33, 52, 54})
        gear = set()
        for resource, (map_id, name, _, items) in TOWNS.items():
            cap = caps[str(resource)]
            self.assertEqual((cap['map'], cap['name'], cap['sell']), (map_id, name, True))
            expected = set(map(str, items))
            if resource == 33:
                expected.update(ordinary_purchase_profiles())
            self.assertEqual(set(cap['purchase_profiles']), expected)
            for item in items:
                p = town_purchase_profile(resource, item)
                if resource not in (59, 61):
                    gear.add(item)
                    self.assertEqual(p['max_count'], 1)
                    self.assertEqual(cap['purchase_profiles'][str(item)]['wear_level'],
                                     p['configuration']['require_level'])
                    if item != 201:
                        self.assertNotIn(str(item), caps['90']['purchase_profiles'])
        self.assertEqual(len(gear), 137)
        self.assertEqual([caps['33']['purchase_profiles'][str(i)]['wear_level'] for i in range(209, 213)], [0, 5, 12, 22])
        self.assertNotIn('211', caps['13']['purchase_profiles'])
        for merchant in (33, 11, 13):
            self.assertIsNone(town_purchase_profile(merchant, 5914))
            self.assertIsNone(town_purchase_profile(merchant, 5925))
        self.assertEqual(caps['12']['purchase_profiles']['196']['wear_level'], 62)
        self.assertEqual(caps['14']['purchase_profiles']['6053']['wear_level'], 112)
        for merchant, item in ((14, 6251), (12, 6035), (59, 4380), (61, 4366), (55, 4376), (34, 6035.0)):
            self.assertIsNone(town_purchase_profile(merchant, item))


class TownSales(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = sale.SaleSessionTests.asyncSetUp
    asyncTearDown = sale.SaleSessionTests.asyncTearDown

    async def test_same_city_other_merchant_cannot_inherit_offer(self):
        b = self.b
        b.world['entities']['5:3']['resource'] = self.open_obj['expected_resource'] = 59
        with self.assertRaises(ValueError):
            await b.open_shop_sale(self.open_obj)  # Wrong map.
        self.assertEqual(self.sent, [])
        b.world['map'] = '060'
        await sale.SaleSessionTests.opened(self)
        self.obj['expected_resource'] = 59
        with self.assertRaises(ValueError):
            await b.sell_shop_item(dict(self.obj, expected_resource=12))
        await b.sell_shop_item(self.obj)
        await b.on_packet(sale.delta(3), 104)
        await b.on_packet(sale.be(1275), 105)
        result = await b.sell_shop_item(self.obj)
        self.assertEqual((result['status'], result['npc_resource']), ('confirmed', 59))
        self.assertEqual(len(self.sent), 2)
