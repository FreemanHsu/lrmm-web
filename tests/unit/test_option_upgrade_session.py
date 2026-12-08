"""319 normal production adapters with synthetic transport; no real server claims."""
import _paths
import copy
import struct
import unittest
import test_equipment_enchant_session as enchant
import test_shop_purchase_session as shop
from shop_purchase_profile import ordinary_purchase_profile

class UpgradeSession(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await enchant.EquipmentEnchantSessionTests.asyncSetUp(self)
        self.material['item']=319
        self.target.update(option=1,option_level=1)
        self.obj.update(expected_material=copy.deepcopy(self.material),expected_target=copy.deepcopy(self.target))
        self.b.world['inventory']['pocket']={'18':copy.deepcopy(self.material),'19':copy.deepcopy(self.target)}
    asyncTearDown=enchant.EquipmentEnchantSessionTests.asyncTearDown
    fresh=enchant.EquipmentEnchantSessionTests.fresh
    use=enchant.EquipmentEnchantSessionTests.use
    update=enchant.EquipmentEnchantSessionTests.update
    result=enchant.EquipmentEnchantSessionTests.result
    async def test_four_actual_dispatch_outcomes_and_single_request(self):
        for code in (1,2,3,4):
            await self.fresh();await self.use()
            after=None if code==3 else dict(self.target,**({1:dict(option_level=2),2:{},4:dict(option=0,option_level=0)}.get(code,{})))
            if code==3:await self.b.on_packet(self.update(19,None),100)
            await self.b.on_packet(self.update(18,dict(self.material,count=1)),101)
            await self.b.on_packet(bytes((196,1,0,19)) if code==1 else bytes((196,code,0)),102)
            self.assertEqual(self.result()['status'],'confirmed' if code==3 else 'pending')
            await self.b.on_packet(self.update(19,after),103)
            self.assertEqual(self.result()['status'],'confirmed')
            self.assertEqual(self.result()['expected_after']['target'],after)
            self.assertEqual((await self.use())['status'],'confirmed')
            self.assertEqual(self.sent,[bytes.fromhex('c3001312')])
    async def test_incompatible_target_rejected_before_write(self):
        for patch in (dict(option=0,option_level=0),dict(option_level=2),dict(item=5910)):
            await self.fresh();self.target.update(patch)
            self.obj['expected_target']=copy.deepcopy(self.target)
            self.b.world['inventory']['pocket']['19']=copy.deepcopy(self.target)
            with self.assertRaises(ValueError):await self.use()
            self.assertEqual(self.sent,[])

class UpgradePurchase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):await shop.ShopPurchaseIntegration.asyncSetUp(self)
    async def asyncTearDown(self):await shop.ShopPurchaseIntegration.asyncTearDown(self)
    async def test_fresh_zero_catalog_real_provider_requires_85_and_same_value_be(self):
        self.b.world['map']='057';self.b.world['entities']['5:7']['resource']=77
        self.b.world['player']['gold']=0
        self.b.reset_shop_entry();self.b.shop_session.request('selected',7,77)
        await self.b.on_packet(b'\x9c\x07\0\x64\1'+struct.pack('<BII',2,319,0),100)
        self.obj.update(expected_resource=77,revision=1,expected=dict(kind=2,resource=319,base_price=0,tax_ratio=100,quantity=4,total=0,profile_id=ordinary_purchase_profile(319)['profile_id']))
        await self.b.api_post('/api/shop/buy',self.obj)
        await self.b.on_packet(struct.pack('<BI',0xbe,0),101)
        self.assertEqual(self.b.world['shop_operation']['status'],'pending')
        await self.b.on_packet(bytes([0x85,0,1])+struct.pack('<HHBBIBB',319,4,0,0,0,0,0),102)
        self.assertEqual(self.b.world['shop_operation']['status'],'confirmed')
        self.assertEqual((await self.b.api_post('/api/shop/buy',self.obj))['status'],'confirmed')
        self.assertEqual(self.sent,[bytes.fromhex('9d076401000400')])
