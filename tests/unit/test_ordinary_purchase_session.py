"""T545 production gateway with synthetic catalog/85/BE, never real trading.

Stack profile below is explicitly a test-only fixture, not item3704 approval.
"""
import _paths
import copy
import struct
import unittest
from unittest.mock import patch
import test_shop_purchase_session as old
from shop_purchase_profile import ordinary_purchase_profile


def record(slot,item=3704,count=1):
    return dict(slot=slot,item=item,count=count,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)


class OrdinarySession(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await old.ShopPurchaseIntegration.asyncSetUp(self)
        self.b.world['map']='057'
        self.b.world['entities']['5:7']['resource']=90
        self.b.shop_session.catalog.update(resource=90,items=[dict(slot=0,kind=2,resource=3704,base_price=7)])
        self.profile=ordinary_purchase_profile(806)
        self.profile.update(item=3704,max_count=99,raw_max_count=99,profile_id='synthetic-stack-only')
        self.provider=patch('shop_purchase_session.ordinary_purchase_profile',side_effect=lambda item:copy.deepcopy(self.profile) if item==3704 else ordinary_purchase_profile(item))
        self.provider.start()
        self.obj.update(expected_resource=90,expected=dict(kind=2,resource=3704,base_price=7,tax_ratio=100,quantity=3,total=21,profile_id='synthetic-stack-only'))

    async def asyncTearDown(self):
        self.provider.stop()
        await old.ShopPurchaseIntegration.asyncTearDown(self)

    async def buy(self,obj=None):
        return await self.b.api_post('/api/shop/buy',obj or self.obj)

    async def item(self,slot,count):
        await self.b.on_packet(bytes([0x85,slot,1])+struct.pack('<HHBBIBB',3704,count,0,0,0,0,0),101)

    async def gold(self,value=979):
        await self.b.on_packet(struct.pack('<BI',0xbe,value),102)

    def operation(self):
        return self.b.world['shop_operation']

    async def test_actual_wire_quantity_and_dual_evidence_new_slot(self):
        before=copy.deepcopy(self.b.world['inventory'])
        result=await self.buy()
        self.assertEqual(self.sent,[bytes.fromhex('9d076401000300')])
        self.assertEqual(self.b.world['inventory'],before)
        self.assertEqual((result['kind'],result['quantity'],result['total_price']),('shop_purchase',3,21))
        await self.item(0,3)
        self.assertEqual(self.operation()['status'],'pending')
        await self.gold()
        self.assertEqual(self.operation()['status'],'confirmed')
        await self.buy()
        self.assertEqual(len(self.sent),1)
        with self.assertRaises(ValueError):
            await self.buy(dict(self.obj,expected=dict(self.obj['expected'],quantity=4,total=28)))

    async def test_native_checkout_with_empty_slot_adds_to_first_fully_fitting_stack(self):
        pocket={str(i):record(i,item=123) for i in range(79)}
        pocket['0']=record(0,count=98)
        pocket['4']=record(4,count=95)
        pocket['7']=record(7,count=10)
        self.b.world['inventory']['pocket']=pocket
        await self.buy();await self.gold();await self.item(4,98)
        self.assertEqual(self.operation()['status'],'confirmed')
        self.assertEqual(self.operation()['slot'],4)
        self.assertEqual(pocket['0']['count'],98)
        self.assertEqual(pocket['7']['count'],10)

    async def test_native_single_row_checkout_refuses_full_bag_even_with_stack_capacity(self):
        self.b.world['inventory']['pocket']={str(i):record(i,count=1) for i in range(80)}
        with self.assertRaisesRegex(ValueError,'至少一个空背包槽'):await self.buy()
        self.assertEqual(self.sent,[])
        self.assertIsNone(self.b.shop_purchase_intent)

    async def test_partial_stacks_do_not_split_and_fall_back_to_first_empty(self):
        self.b.world['inventory']['pocket']={'0':record(0,count=98),'2':record(2,count=98)}
        await self.buy();await self.item(1,3);await self.gold()
        self.assertEqual(self.operation()['status'],'confirmed')

    async def test_wrong_slot_even_correct_quantity_conflicts_without_faking_assets(self):
        await self.buy();await self.item(17,3)
        self.assertEqual(self.operation()['status'],'conflict')
        self.assertEqual(self.b.world['inventory']['pocket']['17']['count'],3)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent),1)

    async def test_profile_quote_quantity_and_full_capacity_fail_before_wire(self):
        changes=[dict(quantity=True),dict(quantity=0),dict(quantity=100),dict(quantity=3.0),dict(total=20),dict(total=True),dict(profile_id='old'),dict(resource=3705),dict(tax_ratio=50)]
        for change in changes:
            with self.subTest(change=change),self.assertRaises(ValueError):
                await self.buy(dict(self.obj,expected=dict(self.obj['expected'],**change)))
        self.profile['profile_id']='revised'
        with self.assertRaises(ValueError):await self.buy()
        self.profile['profile_id']='synthetic-stack-only'
        self.b.world['inventory']['pocket']={str(i):record(i,count=98) for i in range(80)}
        with self.assertRaises(ValueError):await self.buy()
        self.assertEqual(self.sent,[])

    async def test_supported_item_still_requires_fresh_tax_price_and_current_gold(self):
        for tax,price in ((50,7),(100,0),(100,0xffffffff)):
            self.b.shop_session.catalog.update(tax_ratio=tax)
            self.b.shop_session.catalog['items'][0]['base_price']=price
            obj=dict(self.obj,expected=dict(self.obj['expected'],base_price=price,tax_ratio=tax,total=price*3))
            with self.subTest(tax=tax,price=price),self.assertRaises(ValueError):await self.buy(obj)
        self.b.shop_session.catalog['tax_ratio']=100
        self.b.shop_session.catalog['items'][0]['base_price']=7
        self.b.gold_context=None
        with self.assertRaises(ValueError):await self.buy()
        self.assertEqual(self.sent,[])

    async def test_stack_partial_recovery_keeps_old_receipt_unconfirmed(self):
        self.b.world['inventory']['pocket']={'0':record(0,count=10)}
        await self.buy();await self.item(0,13)
        self.b.set_phase('reconnecting')
        self.b.epoch+=1;self.b.world=copy.deepcopy(self.b.world)
        self.b.reset_shop_entry();self.b.reset_shop_purchase_entry()
        await self.gold()
        self.assertEqual(self.operation()['status'],'unconfirmed')
        self.assertTrue(self.operation()['prior_session'])
        self.assertTrue(self.operation()['inventory_observed'])
        self.assertFalse(self.operation()['gold_observed'])
        self.assertEqual(len(self.sent),1)

if __name__=='__main__':unittest.main()
