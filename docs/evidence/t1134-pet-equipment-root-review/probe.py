import sys, unittest, copy, struct
sys.path[:0]=['/Users/jun/Repos/lrmm-web/tests/unit','/Users/jun/Repos/lrmm-web/gateway','/Users/jun/Repos/lrmm-web/tools']
from test_pet_equipment_dispatch import PetEquipmentDispatchTests
from test_pet_equipment_projection import pocket_stats
class Probe(PetEquipmentDispatchTests):
    async def test_review_noop_remote_equipment_and_other_pocket_stats(self):
        await self.start()
        await self.b.on_packet(b'\xfe',106)
        remote=(self.b.world['player']['entity_id']+1)%65536
        await self.b.on_packet(struct.pack('<BHHBB',0x8b,remote,0,2,255),107)
        await self.b.on_packet(bytes((0xbc,29))+pocket_stats()[2:],108)
        self.assertEqual(self.b.pet_equipment_operation_view()['status'],'pending')
        await self.finish()
        self.assertEqual(self.b.pet_equipment_operation_view()['status'],'confirmed')
        self.assertEqual(len(self.frames),1)
    async def test_review_pending_blocks_legacy_equip_and_movement_before_any_send(self):
        source=dict(slot=24,item=9004,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        await self.b.on_packet(struct.pack('<BBBHHBBIBB',0x85,24,1,9004,1,0,0,0,0,0),102)
        self.b.world['player']['level']=200
        await self.start()
        legacy=dict(epoch=self.b.epoch,request_id='legacy-review',pocket_slot=24,equipment_slot=6,expected_item=source)
        with self.assertRaisesRegex(ValueError,'宠物穿装'):await self.b.equip_item(legacy)
        with self.assertRaisesRegex(ValueError,'宠物穿装'):self.b.check_shop_idle()
        self.b._pet_equipment_other_idle(self.b.pet_equipment_pending)
        self.assertIsNone(self.b._pet_equipment_reservation)
        self.assertEqual(len(self.frames),1)
if __name__=='__main__':
    suite=unittest.TestSuite(Probe(n) for n in ('test_review_noop_remote_equipment_and_other_pocket_stats','test_review_pending_blocks_legacy_equip_and_movement_before_any_send'))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
