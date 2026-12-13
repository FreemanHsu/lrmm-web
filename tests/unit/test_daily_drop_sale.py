"""T1797 narrow5917 extension: actual configuration pin and offline sale guards."""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import shop_sale_price
from test_shop_sale import inventory, intent, remove, sold, observe, be, delta, row
import test_shop_sale_session as session_fixture


class DailyDropSaleTests(unittest.TestCase):
    def test_independent_current_configuration_pin_and_legacy_sources(self):
        root=Path(__file__).resolve().parents[2]
        raw=(root/'docs/evidence/t1797-daily-supply-route/actual01.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),shop_sale_price.DAILY_DROP_EVIDENCE_SHA256)
        report=json.loads(raw)
        self.assertEqual(report['status'],'configuration_observed')
        self.assertTrue(report['console_logged_out'])
        self.assertEqual(report['configuration']['item'],dict(idx=5917,type=1,price=2750,maxCnt=0,
            duration=0,duration_type=0,restrict_type=2,make_synergy_type=0,make_synergy_level=0))
        self.assertEqual(shop_sale_price.profile(5917)['price_profile'],shop_sale_price.DAILY_DROP_PROFILE)
        for item in range(5904,5911):
            self.assertEqual(shop_sale_price.profile(item)['price_profile'],shop_sale_price.PROFILE)
        for item in (357,5911,5916,5918,True,'5917',5917.0):
            self.assertIsNone(shop_sale_price.profile(item))

    def test_petal_deployment_and_dual_evidence(self):
        raw=(Path(__file__).resolve().parents[2]/'docs/evidence/t1802-world/sale-proof.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),shop_sale_price.PETAL_EVIDENCE_SHA256)
        report=json.loads(raw)
        self.assertEqual(report['count'],[3782,11])
        self.assertEqual(len(report['rows']),11)
        for item,data in enumerate(report['rows'],5926):
            price=3000 if item<5930 else 4500 if item<5933 else 5500
            self.assertEqual(data,[3781,item,1,price,0,0,0,2,0,0])
            self.assertEqual(shop_sale_price.profile(item)['price_profile'],shop_sale_price.PETAL_PROFILE)
            inv=inventory(item=item)
            with self.assertRaises(ValueError):intent(inventory=inv,base_price=price+1)
            op=intent(inventory=inv,base_price=price)
            self.assertIsNone(remove(op,inv))
            gold=1000+price//2
            self.assertEqual(observe(op,be(gold),sold(inv),gold_after=gold,sequence=12),'confirmed')
        for item in (5925,5937,5936.0,'5936'):
            self.assertIsNone(shop_sale_price.profile(item))

    def test_current_ratio_and_exact_dual_evidence(self):
        inv=inventory(item=5917)
        for ratio in (1,49,50,100,255):
            op=intent(inventory=inv,base_price=2750,offer=dict(npc=2,mode=1,sell_type=2,sell_ratio=ratio))
            revenue=2750*ratio//100
            self.assertEqual(op.public()['revenue'],revenue)
            self.assertIsNone(remove(op,inv))
            self.assertEqual(observe(op,be(1000+revenue),sold(inv),gold_after=1000+revenue,sequence=12),'confirmed')

    def test_price_drift_attributes_quantity_and_unknown_ids_rejected(self):
        for price in (0,550,2749,2751):
            with self.assertRaises(ValueError):intent(inventory=inventory(item=5917),base_price=price)
        for field in ('option','option_level','duration','synergy','synergy_level','count'):
            inv=inventory(item=5917);inv['pocket']['3'][field]=2 if field=='count' else 1
            with self.assertRaises(ValueError):intent(inventory=inv,base_price=2750)
        for item in (357,5911,5916,5918):
            with self.assertRaises(ValueError):intent(inventory=inventory(item=item),base_price=2750)

    def test_source_only_stays_unknown_and_late_gold_cannot_promote(self):
        inv=inventory(item=5917);op=intent(inventory=inv,base_price=2750)
        self.assertIsNone(remove(op,inv))
        self.assertFalse(op.public()['gold_received'])
        op.finish('unconfirmed')
        self.assertEqual(observe(op,be(2375),sold(inv),gold_after=2375,sequence=12),'unconfirmed')


class DailyDropSaleSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await session_fixture.SaleSessionTests.asyncSetUp(self)
        # Use the production provider, replacing only the fixture's old7 stub.
        self.b._shop_sale_profile=shop_sale_price.profile
        await self.b.on_packet(delta(3,row(item=5917)),103)

    async def asyncTearDown(self):
        await session_fixture.SaleSessionTests.asyncTearDown(self)

    async def opened(self):
        offer=await session_fixture.SaleSessionTests.opened(self)
        self.obj['expected_quote']=copy.deepcopy(next(q for q in offer['quotes'] if q['item']==5917))
        return offer

    async def test_production_quote_dual_packets_and_request_dedup(self):
        offer=await self.opened()
        self.assertEqual(len(offer['quotes']),19)
        self.assertEqual(self.obj['expected_quote']['revenue'],1375)
        self.assertEqual((await self.b.sell_shop_item(self.obj))['status'],'pending')
        await self.b.on_packet(delta(3),104)
        self.assertEqual(self.b.shop_sale_operation_view()['status'],'pending')
        await self.b.on_packet(be(2375),105)
        self.assertEqual(self.b.shop_sale_operation_view()['status'],'confirmed')
        self.assertEqual((await self.b.sell_shop_item(self.obj))['status'],'confirmed')
        self.assertEqual(self.sent,[b'\x9b\x03\x01',b'\x9e\x03\x01\x03\x01\x00'])

    async def test_provider_drift_removes_quote_and_prevents_send(self):
        await self.opened()
        original=shop_sale_price.profile
        def changed(item):
            value=original(item)
            return dict(value,base_price=2751) if item==5917 else value
        with patch.object(self.b,'_shop_sale_profile',side_effect=changed):
            self.assertNotIn(5917,[q['item'] for q in self.b.shop_sale_session_view()['offer']['quotes']])
            with self.assertRaises(ValueError):await self.b.sell_shop_item(self.obj)
        self.assertEqual(self.sent,[b'\x9b\x03\x01'])

    async def test_one_source_packet_then_invalidation_never_replays(self):
        await self.opened()
        await self.b.sell_shop_item(self.obj)
        await self.b.on_packet(delta(3),104)
        self.b.invalidate_shop_sale()
        self.assertEqual(self.b.shop_sale_operation_view()['status'],'unconfirmed')
        with self.assertRaisesRegex(ValueError,'重新入图'):
            await self.b.sell_shop_item(self.obj)
        self.assertEqual(self.sent,[b'\x9b\x03\x01',b'\x9e\x03\x01\x03\x01\x00'])


if __name__=='__main__':unittest.main()
