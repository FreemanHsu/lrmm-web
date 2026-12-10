"""Root production MRO/dispatch; original pet fixture, synthetic transactions.

Real Connection send_guarded lock and all reducers are used. No game I/O.
"""
import _paths
import copy
import struct
import unittest

import test_pet_summon_session as harness
from test_pet_equipment_projection import ORIGIN, EQUIP, TIMER, REMOVE, pocket_stats
from pet_equipment_profiles import PROFILE


class PetEquipmentDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await harness.PetSummonSessionTests.asyncSetUp(self)
        await self.b.on_packet(b'\x67'+ORIGIN,101)
        await self.b.on_packet(struct.pack('<BBBHHBBIBB',0x85,23,1,3709,1,0,0,36000,0,0),102)
        self.frames.clear()
        self.obj=dict(epoch=self.b.epoch,entry_generation=self.b.entry_generation,
            request_id='pet-equip-root',pocket_slot=0,equipment_slot=0,bag_slot=23,
            expected_pet=copy.deepcopy(self.b.world['pets']['1:0']),
            expected_item=copy.deepcopy(self.b.world['inventory']['pocket']['23']))

    async def asyncTearDown(self):
        await harness.PetSummonSessionTests.asyncTearDown(self)

    async def start(self):
        return await self.b.api_post('/api/pets/equipment/equip',self.obj)

    async def finish(self):
        await self.b.on_packet(b'\x85\x17\0',103)
        await self.b.on_packet(EQUIP,104)
        await self.b.on_packet(pocket_stats(),105)

    async def test_three_receipts_normal_dispatch_and_original_source(self):
        state=self.b.state()
        self.assertEqual(state['pet_equipment_capabilities']['items']['3709']['profile_id'],PROFILE)
        origin=copy.deepcopy(self.b.world['pets']['1:0']['origin'])
        raw_snapshot=copy.deepcopy(self.b.pet_snapshot.records)
        self.assertEqual((await self.start())['status'],'pending')
        self.assertEqual(len(self.frames),1)
        self.assertEqual(self.b.world['pets']['1:0']['equipment_items'],[0,0,0])
        with self.assertRaises(ValueError):self.b.check_shop_idle()
        await self.b.on_packet(b'\x85\x17\0',103)
        first=self.b.state()['pet_equipment_operation']
        self.assertTrue(first['inventory_observed']);self.assertFalse(first['equipment_observed'])
        await self.b.on_packet(EQUIP,104)
        second=self.b.state()['pet_equipment_operation']
        self.assertTrue(second['equipment_observed']);self.assertFalse(second['stats_observed'])
        self.assertFalse(self.b.world['pets']['1:0']['stats_current'])
        await self.b.on_packet(pocket_stats(),105)
        result=self.b.state()['pet_equipment_operation']
        self.assertEqual(result['status'],'confirmed')
        self.assertTrue(result['stats_observed']);self.b.check_shop_idle()
        self.assertEqual(self.b.world['pets']['1:0']['origin'],origin)
        self.assertEqual(self.b.pet_snapshot.records,raw_snapshot)
        self.assertEqual([e['operation']['status'] for e in self.b.events if e['type']=='pet_equipment_operation'][-1],'confirmed')
        await self.b.on_packet(TIMER,106)
        self.assertEqual(self.b.world['pets']['1:0']['equipment_durations'][0],35999)
        self.assertEqual(self.b.state()['pet_equipment_operation'],result)
        await self.b.on_packet(REMOVE,107)
        self.assertTrue(self.b.world['pets']['1:0']['stats_current'])
        self.assertEqual(self.b.world['pets']['1:0']['equipment_items'],[0,0,0])
        self.assertNotIn('23',self.b.world['inventory']['pocket'])
        self.assertEqual(await self.start(),result)
        self.assertEqual(len(self.frames),1)

    async def test_rejection_passes_notice_and_releases_shared_gate(self):
        await self.start();await self.b.on_packet(b'\x4b\x01\x02',103)
        result=self.b.state()['pet_equipment_operation']
        self.assertEqual(result['status'],'rejected')
        self.assertEqual(result['observations']['rejection']['code'],2)
        self.assertTrue(any(e['type']=='pet_notice' and e['notice']['opcode']==0x4b for e in self.b.events))
        self.b.check_shop_idle()
        self.assertEqual(self.b.world['inventory']['pocket']['23'],self.obj['expected_item'])
        self.assertEqual(self.b.world['pets']['1:0'],self.obj['expected_pet'])

    async def test_partial_disconnect_is_not_backfilled_or_replayed(self):
        await self.start();await self.b.on_packet(b'\x85\x17\0',103)
        self.b.set_phase('reconnecting')
        result=self.b.pet_equipment_operation_view()
        self.assertEqual(result['status'],'unconfirmed')
        self.assertTrue(result['partial_observed'])
        self.assertFalse(result['equipment_observed']);self.assertEqual(len(self.frames),1)

    async def test_source_and_entry_mismatch_never_write(self):
        for field,value in [('entry_generation',self.b.entry_generation+1),('equipment_slot',1),('bag_slot',24)]:
            obj=copy.deepcopy(self.obj);obj[field]=value
            with self.assertRaises(ValueError):await self.b.api_post('/api/pets/equipment/equip',obj)
        self.assertEqual(self.frames,[])


if __name__=='__main__':unittest.main()
