"""T1374 synthetic ordinary807 quotes/receipts; no real purchase or dye use."""
import _paths
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
import struct
import unittest

from shop_purchase import OrdinaryPurchase, purchase_quote
from shop_purchase_profile import ordinary_purchase_profile, ordinary_purchase_profiles
import test_shop_purchase_session as legacy

ROOT = Path(__file__).resolve().parents[2]


def record(slot, item=807, **changes):
    return dict(slot=slot, item=item, count=1, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0) | changes


def before():
    return {'0': record(0), '2': record(2, 806)}


def intent():
    return OrdinaryPurchase(request_id='synthetic807', pocket=before(), gold=1000,
                            rx_seq=10, profile=ordinary_purchase_profile(807),
                            quantity=1, unit_price=137)


class Dye807PurchaseTests(unittest.TestCase):
    def test_independent_original_and_actual_full_configuration(self):
        p = ordinary_purchase_profile(807)
        original_bytes = (ROOT / p['evidence'][0]).read_bytes()
        self.assertEqual(hashlib.sha256(original_bytes).hexdigest(), p['evidence_sha'])
        original = json.loads(original_bytes)
        row, = [r for r in original['rows'] if r['item'] == 807]
        self.assertEqual(p['source_version'], original['source_sha256']['server'])
        self.assertEqual(p['source_table_sha256'], original['source_sha256']['s_item.MYD'])
        self.assertEqual(p['source_item_offset'], row['item_offset'])
        self.assertEqual(p['configuration'], {k: int(row['item_row'][k]) for k in p['configuration']})
        # Explicit local evidence override only for the isolated implementation
        # tree predating root's archive commit; integrated tests use the archive.
        archive = Path(os.environ.get('T1374_CURRENT_CONFIGURATION_ARCHIVE',
                                      ROOT / p['current_configuration_evidence']))
        packed = archive.read_bytes()
        self.assertEqual(hashlib.sha256(packed).hexdigest(), p['current_configuration_sha256'])
        raw = gzip.decompress(packed)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), p['current_configuration_uncompressed_sha256'])
        actual = json.loads(raw)
        for key in ('complete', 'configuration_matched', 'console_logged_out',
                    'source_hashes_stable', 'evidence_stable', 'offline_unchanged'):
            self.assertIs(actual[key], True)
        self.assertEqual(actual['rows'], [[807, 2, 200] + [0] * 19 + [1, 1, 5, 200, 23017]])
        self.assertTrue(all(type(x) is int for x in actual['rows'][0]))
        self.assertEqual(dict(zip(actual['fields'][:22], actual['rows'][0][:22])), p['configuration'])
        self.assertEqual([int(x) for x in row['effect_row'][2:5]], actual['rows'][0][-3:])
        self.assertEqual((p['raw_max_count'], p['max_count']), (0, 1))
        self.assertEqual(p['expected_new_fields'], dict(option=0, option_level=0,
                         duration=0, synergy=0, synergy_level=0))
        for key in ('unit_price', 'catalog_slot', 'npc_resource', 'color'):
            self.assertNotIn(key, p)
        self.assertNotEqual(p['evidence_sha'], ordinary_purchase_profile(806)['evidence_sha'])

    def test_all_76_old_outputs_byte_identical_and_new_return_isolation(self):
        values = ordinary_purchase_profiles()
        values.pop('808')  # T1397 separately pins the preceding 77 profiles.
        self.assertEqual(len(values), 77)
        p = values.pop('807')
        raw = json.dumps(values, ensure_ascii=False, separators=(',', ':')).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         'ee3333497b99ca47e97a6e34994547e3cfecff7b5516ff68b70f168ad0e7be48')
        p['configuration']['price'] = 1
        p['expected_new_fields']['duration'] = 9
        p['evidence'].clear()
        self.assertEqual(ordinary_purchase_profile(807)['configuration']['price'], 200)
        self.assertEqual(ordinary_purchase_profile(807)['expected_new_fields']['duration'], 0)
        self.assertTrue(ordinary_purchase_profile(807)['evidence'])
        for value in (809, 810, True, 807.0, '807', None):
            self.assertIsNone(ordinary_purchase_profile(value))

    def test_current_price_and_count_one(self):
        p = ordinary_purchase_profile(807)
        for price in (1, 137, 211):
            q = purchase_quote(p, 1, price, 1000)
            self.assertEqual((q['total_price'], q['affordable_max']), (price, 1))
        for quantity, price, gold in ((2, 100, 1000), (True, 100, 1000),
                                      (1, 0, 1000), (1, 137, 136)):
            with self.assertRaises(ValueError):
                purchase_quote(p, quantity, price, gold)

    def test_first_empty_no_merge_and_both_receipt_orders(self):
        after = before() | {'1': record(1)}
        for inventory_first in (True, False):
            use = intent()
            calls = [lambda: use.observe_inventory(after, 1, 11),
                     lambda: use.observe_gold(863, 12)]
            if not inventory_first:
                calls.reverse()
            self.assertIsNone(calls[0]())
            self.assertEqual(calls[1](), 'confirmed')
            self.assertEqual((use.public()['slot'], use.public()['item']), (1, 807))
        for after, slot in ((before() | {'3': record(3)}, 3),
                            (before() | {'0': record(0, count=2)}, 0)):
            self.assertEqual(intent().observe_inventory(after, slot, 11), 'conflict')

    def test_wrong_aux_or_non_target_asset_and_gold_are_not_receipts(self):
        for field in ('option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            after = before() | {'1': record(1, **{field: 1})}
            self.assertEqual(intent().observe_inventory(after, 1, 11), 'conflict')
        after = before() | {'1': record(1)}
        after['2']['item'] = 808
        self.assertEqual(intent().observe_inventory(after, 1, 11), 'conflict')
        self.assertEqual(intent().observe_gold(900, 11), 'conflict')
        use = intent()
        self.assertIsNone(use.observe_inventory(before() | {'1': record(1)}, 1, 11))
        use.finish('unconfirmed')
        self.assertEqual(use.observe_gold(863, 99), 'unconfirmed')


class Dye807SessionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = legacy.ShopPurchaseIntegration.asyncSetUp
    asyncTearDown = legacy.ShopPurchaseIntegration.asyncTearDown

    async def catalog(self):
        self.b.shop_session.request('catalog807', 7, 66)
        rows = ((806, 100), (807, 211), (807, 137))
        await self.b.on_packet(b'\x9c\x07\0\x64\3' + b''.join(
            struct.pack('<BII', 2, item, price) for item, price in rows), 200)
        self.b.world['inventory']['pocket'] = before()
        return {**self.obj, 'request_id': 'synthetic807', 'slot': 2,
                'revision': self.b.shop_session.catalog['revision'],
                'expected': dict(kind=2, resource=807, base_price=137,
                                 tax_ratio=100, quantity=1, total=137,
                                 profile_id='ordinary-807-v1')}

    async def test_existing_api_real_dispatch_keeps_duplicate_catalog_slots(self):
        obj = await self.catalog()
        result = await self.b.api_post('/api/shop/buy', obj)
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(self.sent, [bytes.fromhex('9d076401020100')])
        await self.b.on_packet(bytes([0x85, 1, 1]) + struct.pack('<HHBBIBB', 807, 1, 0, 0, 0, 0, 0), 201)
        self.assertEqual(self.b.world['shop_operation']['status'], 'pending')
        await self.b.on_packet(struct.pack('<BI', 0xbe, 863), 202)
        result = self.b.world['shop_operation']
        self.assertEqual((result['status'], result['item'], result['slot']), ('confirmed', 807, 1))
        self.assertEqual(result['profile_id'], 'ordinary-807-v1')
        self.assertEqual((await self.b.api_post('/api/shop/buy', obj))['status'], 'confirmed')
        self.assertEqual(len(self.sent), 1)

    async def test_existing_identity_tax_quantity_and_unsupported_item_gates(self):
        obj = await self.catalog()
        for change in ({'profile_id': 'ordinary-806-v1'}, {'base_price': 200},
                       {'quantity': 2, 'total': 274}, {'quantity': True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.b.api_post('/api/shop/buy', {**obj, 'expected': obj['expected'] | change})
        self.b.shop_session.catalog['tax_ratio'] = 101
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/shop/buy', {**obj, 'expected': obj['expected'] | {'tax_ratio': 101}})
        self.b.shop_session.catalog['tax_ratio'] = 100
        self.b.shop_session.catalog['items'][2]['resource'] = 809
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/shop/buy', {**obj, 'expected': obj['expected'] | {'resource': 809, 'profile_id': 'ordinary-809-v1'}})
        self.assertEqual(self.sent, [])

    async def test_full_snapshot_cannot_complete_partial807(self):
        obj = await self.catalog()
        await self.b.api_post('/api/shop/buy', obj)
        await self.b.on_packet(struct.pack('<BI', 0xbe, 863), 201)
        await self.b.on_packet(b'\x68\0\0', 202)
        self.assertEqual(self.b.world['shop_operation']['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent), 1)


if __name__ == '__main__':
    unittest.main()
