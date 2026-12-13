"""Static source cross-checks and a synthetic merchant. No sockets or live data."""
import csv
import hashlib
import json
import struct
import unittest
from unittest.mock import patch

import _paths
from shop_purchase import purchase_quote
from shop_purchase_profile import ordinary_purchase_profile, travel_ring_profile
from shop_purchase_session import ShopPurchaseSession
from shop_session import shop_capabilities
from test_shop_purchase import record
from test_shop_session import Harness


def rows(table, key, value):
    with (_paths.ROOT / 'research/s0/c' / (table + '.csv')).open(encoding='utf8') as stream:
        return [row for row in csv.DictReader(stream) if row[key] == str(value)]


class TravelRingProfile(unittest.TestCase):
    def test_unique_sale_and_full_static_generation_fields(self):
        npc, = rows('npc', 'idx', 90)
        sale, = rows('npc_sale', 'sale_idx', 170)
        item, = rows('item', 'idx', 170)
        self.assertTrue(all(r['status'] == 'verified' for r in (npc, sale, item)))
        self.assertEqual((npc['source'], npc['birth_zone_idx'], npc['type']), ('s_npc@4280', '57', '2'))
        self.assertEqual((sale['source'], sale['npc_idx'], sale['sale_type'], sale['buy_ratio']),
                         ('s_npc_sale@13680', '90', '2', '50'))
        self.assertEqual((item['source'], item['name'], item['price']), ('s_item@22352', '猎人-传送戒指', '0'))
        p = travel_ring_profile(90)
        source = (_paths.ROOT / p['evidence'][0]).read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(), p['evidence_sha'])
        audit = json.loads(source)
        self.assertEqual(audit['original_member_sha256']['s_item.MYD'], p['source_table_sha256'])
        fields = audit['item170']['named_fields']
        self.assertEqual(len(p['configuration']), 22)
        for key, value in p['configuration'].items():
            self.assertEqual(value, int(fields[key]), key)
            if key in item:
                self.assertEqual(value, int(item[key]), key)
        self.assertEqual(purchase_quote(p, 1, 0, 0)['affordable_max'], 1)
        for q, price in [(1, 1), (1, False), (True, 0), (2, 0)]:
            with self.assertRaises(ValueError):
                purchase_quote(p, q, price, 10)

    def test_merchant_only_and_isolated_from_other_zero_offers(self):
        caps = shop_capabilities()
        self.assertEqual([k for k, v in caps.items() if '170' in v['purchase_profiles']], ['90'])
        self.assertEqual(caps['90']['purchase_profiles']['170'],
                         dict(item=170, profile_id='ordinary-170-v1', max_count=1, generation='ordinary-zero-v1'))
        self.assertIsNone(ordinary_purchase_profile(170))
        for merchant in (90.0, '90', 33, 66):
            self.assertIsNone(travel_ring_profile(merchant))
        with self.assertRaises(ValueError):
            purchase_quote(ordinary_purchase_profile(806), 1, 0, 1)


class Shop(ShopPurchaseSession, Harness):
    def __init__(self):
        super().__init__()
        self.init_shop_purchase()
        self.seen = {0x68}
        self.world.update(pets_snapshot_complete=True, skills_snapshot_complete=True)
        self.world['player']['gold'] = 0
        self.gold_context = self.epoch, self.client, self.world
        self.world['inventory']['pocket'] = {'0': record(0, 170)}
        self.skill_rx_seq = 10


class TravelRingCheckout(unittest.IsolatedAsyncioTestCase):
    async def catalog(self, *, merchant=90, item=170, kind=2, price=0, tax=100):
        h = Shop()
        self.addCleanup(h.cleanup)
        h.world['entities']['5:7']['resource'] = merchant
        await h.open(expected_resource=merchant)
        # Same item twice with distinct prices. Only the selected slot is sent.
        rows = [(2, 170, 7), (2, 806, 100), (kind, item, price)]
        h.observe_shop_catalog(bytes([0x9c, 7, 0, tax, 3]) +
                               b''.join(struct.pack('<BII', *r) for r in rows), 100)
        obj = h.request('buy', expected_resource=merchant, slot=2, revision=1,
                        expected=dict(kind=kind, resource=item, quantity=1, tax_ratio=tax,
                                      total=price, base_price=price, profile_id=f'ordinary-{item}-v1'))
        return h, obj

    async def test_single_wire_slot_dual_receipts_and_no_replay(self):
        h, obj = await self.catalog()
        buy = h.buy_ordinary_shop_item
        self.assertEqual((await buy(obj))['status'], 'pending')
        self.assertEqual(h.client.sent[-1], bytes.fromhex('9d076401020100'))
        self.assertEqual(len(h.world['inventory']['pocket']), 1)
        h.observe_shop_purchase_gold(0)
        self.assertFalse((await buy(obj))['gold_received'])  # stale sequence
        h.skill_rx_seq += 1
        h.observe_shop_purchase_gold(0)
        self.assertEqual((await buy(obj))['status'], 'pending')
        with self.assertRaises(ValueError):
            await buy(dict(obj, request_id='second'))
        h.world['inventory']['pocket']['1'] = record(1, 170)
        h.skill_rx_seq += 1
        h.observe_shop_purchase_inventory(1)
        receipt = await buy(obj)
        self.assertEqual((receipt['status'], receipt['catalog_slot'], receipt['slot']), ('confirmed', 2, 1))
        with self.assertRaises(ValueError):
            await buy(dict(obj, slot=0))
        self.assertEqual(len(h.client.sent), 2)

    async def test_other_merchants_kinds_and_prices_are_not_accepted(self):
        for change in (dict(merchant=57), dict(merchant=33), dict(kind=1), dict(tax=99),
                       dict(price=1), dict(item=119), dict(item=806)):
            with self.subTest(change=change):
                h, obj = await self.catalog(**change)
                h.world['player']['gold'] = 100
                with self.assertRaises(ValueError):
                    await h.buy_ordinary_shop_item(obj)
                self.assertEqual(len(h.client.sent), 1)

    async def test_request_and_capacity_checks(self):
        h, obj = await self.catalog()
        for changes in (dict(slot=0), dict(revision=2), dict(epoch=5),
                        *(dict(expected={**obj['expected'], **m}) for m in
                          (dict(quantity=2), dict(profile_id='ordinary-311-v1'), dict(base_price=1), dict(total=1)))):
            with self.assertRaises(ValueError):
                await h.buy_ordinary_shop_item(dict(obj, **changes))
        h.world['inventory']['pocket'] = {str(i): record(i) for i in range(80)}
        with self.assertRaises(ValueError):
            await h.buy_ordinary_shop_item(obj)
        self.assertEqual(len(h.client.sent), 1)

    async def test_catalog_changed_during_writer_wait_no_purchase_sent(self):
        h, obj = await self.catalog()

        async def changed(body, guard):
            h.shop_session.catalog['items'][2]['base_price'] = 1
            self.assertFalse(guard())
            raise OSError('catalog changed')

        h.client.send_guarded = changed
        self.assertEqual((await h.buy_ordinary_shop_item(obj))['status'], 'unconfirmed')
        self.assertFalse(h.ready)
        self.assertEqual(len(h.client.sent), 1)

    async def test_missing_gold_or_wrong_generation_freezes_without_retry(self):
        for synergy in (0, 1):
            h, obj = await self.catalog()
            await h.buy_ordinary_shop_item(obj)
            h.world['inventory']['pocket']['1'] = record(1, 170, synergy=synergy)
            h.skill_rx_seq += 1
            h.observe_shop_purchase_inventory(1)
            if not synergy:
                with patch('shop_purchase_session.REPLY_TIMEOUT', 0):
                    await h.timers.pop()
            h.skill_rx_seq += 1
            h.observe_shop_purchase_gold(0)
            self.assertEqual(h.world['shop_operation']['status'], 'conflict' if synergy else 'unconfirmed')
            self.assertFalse(h.ready)
            self.assertEqual(h.client.aborts, 1)
            self.assertEqual(len(h.client.sent), 2)
