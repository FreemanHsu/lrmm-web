"""Real Standalone/Connection and lifecycle; synthetic four-packet unequip.

Fresh equipped67 is sufficient: no previous web equip receipt is fabricated.
All received packets go through the existing production dispatcher.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from pet_equipment_profiles import profile
import test_pet_equipment_session as equip_fixture
from test_equipment_intent import row, delta, full


class PetUnequipSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await equip_fixture.PetEquipmentSessionTests.asyncSetUp(self)
        raw=bytearray.fromhex(self.b.world['pets']['1:19']['record_hex'])
        struct.pack_into('<HI',raw,102,3709,36000)
        await self.b.on_packet(b'\x67'+raw,102)
        self.obj=dict(epoch=self.b.epoch,entry_generation=self.b.entry_generation,
            request_id='pet-unequip',pocket_slot=19,equipment_slot=0,
            expected_pet=deepcopy(self.b.world['pets']['1:19']),expected_bag_slot=0)
        self.returned=row(0,3709,count=1,option=7,option_level=2,duration=36000,synergy=3,synergy_level=4)
        self.frames.clear();self.sent.clear()

    async def asyncTearDown(self):
        await equip_fixture.PetEquipmentSessionTests.asyncTearDown(self)

    async def submit(self,obj=None):
        return await self.b.unequip_pocket_pet(self.obj if obj is None else obj)

    def result(self):return self.b.pet_unequip_operation_view()
    async def receive(self,body):await self.b.on_packet(body,110+self.b.skill_rx_seq)
    def stats(self):return struct.pack('<BB14HB',0xbc,29,*self.obj['expected_pet']['stats'],0)
    def equip_obj(self,request_id='equip-other'):
        pet=deepcopy(self.b.world['pets']['1:19'])
        slot=next(i for i in range(pet['equipment_slots']) if pet['equipment_items'][i]==0)
        return dict(epoch=self.b.epoch,entry_generation=self.b.entry_generation,request_id=request_id,
            pocket_slot=19,equipment_slot=slot,bag_slot=5,expected_pet=pet,expected_item=deepcopy(self.source))
    async def confirmed(self):
        for body in (delta(0,self.returned),self.stats(),bytes((0x4c,1,19,0,0)),self.stats()):
            await self.receive(body)
    queued=equip_fixture.PetEquipmentSessionTests.queued
    expire=equip_fixture.PetEquipmentSessionTests.expire

    async def test_fresh_without_history_four_real_packets_nonzero_aux_and_copy(self):
        self.assertIsNone(self.b.pet_equipment_history)
        before=deepcopy(self.b.world)
        receipt=await self.submit()
        self.assertEqual(receipt['kind'],'pet_equipment_unequip')
        self.assertEqual(self.sent,[bytes((0x4d,19,0))]);self.assertEqual(self.b.world,before)
        self.assertIsNone(self.b.pet_equipment_operation_view())
        await self.receive(delta(0,self.returned))
        self.assertTrue(self.result()['inventory_observed'])
        await self.receive(self.stats())
        self.assertTrue(self.result()['stats_before_observed'])
        self.assertEqual(self.b.world['pets']['1:19']['equipment_items'][0],3709)
        await self.receive(bytes((0x4c,1,19,0,0)))
        self.assertEqual(self.result()['status'],'pending')
        self.assertEqual(self.b.world['pets']['1:19']['equipment_items'][0],0)
        await self.receive(self.stats())
        final=self.result();self.assertEqual(final['status'],'confirmed')
        self.assertEqual(final['observations']['inventory']['item'],self.returned)
        self.assertFalse(final['hidden_source_fields_verified'])
        self.assertLess(final['observations']['stats_before']['sequence'],final['observations']['removal']['sequence'])
        self.assertLess(final['observations']['removal']['sequence'],final['observations']['stats_after']['sequence'])
        self.assertEqual(final['observations']['stats_before']['stats'],final['observations']['stats_after']['stats'])
        self.assertEqual(self.b.world['pets']['1:19']['origin'],before['pets']['1:19']['origin'])
        self.assertEqual(await self.submit(),final);self.assertEqual(len(self.sent),1)
        final['observations']['inventory']['item']['option']=0
        self.assertEqual(self.result()['observations']['inventory']['item']['option'],7)
        self.b.check_shop_idle();self.assertFalse(self.aborted)

    async def test_exact_seven_fields_profile_capability_and_no_arbitrary_destination(self):
        for change in ({'extra':1},{'epoch':True},{'equipment_slot':3},{'expected_bag_slot':1},
                       {'expected_bag_slot':True},{'expected_bag_slot':80},{'request_id':'bad id'},
                       {'entry_generation':self.obj['entry_generation']+1}):
            with self.subTest(change=change),self.assertRaises(ValueError):await self.submit(self.obj|change)
        with patch.object(self.b,'_pet_equipment_profile',return_value=None):
            self.assertEqual(self.b.pet_unequip_capabilities_view(),{'items':{}})
            with self.assertRaises(ValueError):await self.submit()
        supplied=profile(3709);supplied['maxCnt']=1
        with patch.object(self.b,'_pet_equipment_profile',return_value=supplied):
            with self.assertRaises(ValueError):await self.submit()
        caps=self.b.pet_unequip_capabilities_view()['items']['3709']
        self.assertEqual(set(caps),{'item','profile_id','source_count','duration_type'})
        self.assertIn('required_level',self.b.pet_equipment_capabilities_view()['items']['3709'])
        self.assertEqual(self.sent,[])

    async def test_closed_unknown_dependency_zero_duration_and_full_bag_reject(self):
        original=bytes.fromhex(self.obj['expected_pet']['record_hex'])
        for name,mutate in (
                ('closed',lambda r:r.__setitem__(101,0)),
                ('unknown_dependency',lambda r:struct.pack_into('<HI',r,108,9999,20)),
                ('half_empty',lambda r:struct.pack_into('<HI',r,108,0,20)),
                ('zero_duration',lambda r:struct.pack_into('<I',r,104,0))):
            raw=bytearray(original);mutate(raw);await self.receive(b'\x67'+raw)
            obj=self.obj|{'expected_pet':deepcopy(self.b.world['pets']['1:19'])}
            with self.subTest(case=name),self.assertRaises(ValueError):await self.submit(obj)
        await self.receive(b'\x67'+original)
        await self.receive(full({'pocket':{str(i):row(i,3709,duration=36000) for i in range(80)},'equipment':{}}))
        with self.assertRaises(ValueError):
            await self.submit(self.obj|{'expected_pet':deepcopy(self.b.world['pets']['1:19'])})
        self.assertEqual(self.sent,[])

    async def test_mixed_kind_filters_shared_id_space_and_last_history_only(self):
        await self.submit();await self.confirmed();unequip=self.result()
        eq=self.equip_obj(self.obj['request_id'])
        with self.assertRaises(ValueError):await self.b.equip_pocket_pet(eq)
        eq['request_id']='other-direction'
        await self.b.equip_pocket_pet(eq)
        with self.assertRaises(ValueError):await self.submit(self.obj|{'request_id':eq['request_id']})
        self.assertIsNone(self.result())
        self.assertEqual(self.b.pet_unequip_operations_view(),[unequip])
        await self.receive(delta(5))
        await self.receive(struct.pack('<BBBHI',0x4e,19,0,3709,36000))
        await self.receive(self.stats())
        self.assertEqual(self.b.pet_equipment_operation_view()['status'],'confirmed')
        self.assertEqual(len(self.b.pet_equipment_operations_view()),1)
        self.b.reset_shop_purchase_entry()
        self.assertTrue(self.b.pet_equipment_operation_view()['prior_session'])
        self.assertIsNone(self.result());self.assertEqual(self.b.pet_unequip_operations_view(),[])

    async def test_reverse_gates_other_owners_and_legacy_equipment_send_zero(self):
        ordinary=row(6,9004,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        await self.receive(full({'pocket':{'5':self.source,'6':ordinary},'equipment':{}}))
        for attr in ('growth_pending','pet_revive_all_pending','equipment_pending'):
            old=getattr(self.b,attr);setattr(self.b,attr,object())
            try:
                with self.subTest(owner=attr),self.assertRaises(ValueError):await self.submit()
            finally:setattr(self.b,attr,old)
        await self.submit()
        with self.assertRaises(ValueError):await self.b.equip_pocket_pet(self.equip_obj())
        legacy=dict(epoch=self.b.epoch,request_id='legacy',pocket_slot=6,equipment_slot=6,expected_item=ordinary)
        with self.assertRaises(ValueError):await self.b.equip_item(legacy)
        self.b._pet_equipment_other_idle(self.b.pet_equipment_pending)
        self.assertIsNone(self.b._pet_equipment_reservation)
        with self.assertRaises(ValueError):self.b.check_shop_idle()
        self.assertEqual(self.sent,[bytes((0x4d,19,0))])

    async def test_pending_equip_blocks_unequip_without_replacing_same_owner(self):
        await self.b.equip_pocket_pet(self.equip_obj())
        pending=self.b.pet_equipment_pending
        self.assertEqual(pending['receipt']['result']['kind'],'pet_equipment')
        with self.assertRaises(ValueError):await self.submit()
        self.assertIs(self.b.pet_equipment_pending,pending)
        self.assertEqual(self.sent,[bytes((0x4f,19,1,5))])
        self.assertEqual(self.b.pet_unequip_operations_view(),[])
        self.assertIsNone(self.result())

    async def test_final_guard_first_empty_source_identity_and_shared_owner_races(self):
        edits=[lambda b:b.world['inventory']['pocket'].__setitem__('0',deepcopy(self.returned)),
               lambda b:b.world['pets']['1:19']['equipment_durations'].__setitem__(0,35999),
               lambda b:b.client.character.update(slot=2),
               lambda b:setattr(b,'_growth_uncertain',True),
               lambda b:setattr(b,'_pet_equipment_profile',lambda item:None)]
        for edit in edits:
            with self.subTest(case=edits.index(edit)):
                other=type(self)('runTest');await other.asyncSetUp()
                try:
                    lock,task=await other.queued();edit(other.b);lock.release()
                    result=await task
                    self.assertEqual(result['status'],'unconfirmed');self.assertEqual(other.sent,[])
                    self.assertIsNone(other.b._pet_equipment_reservation)
                finally:await other.asyncTearDown()

    async def test_known_rejection_releases_unknown_code1_recovers(self):
        await self.submit();await self.receive(bytes.fromhex('4b0202'))
        self.assertEqual(self.result()['status'],'rejected');self.b.check_shop_idle()
        await self.submit(self.obj|{'request_id':'unknown'})
        await self.receive(bytes.fromhex('4b0201'))
        self.assertEqual(self.result()['status'],'unconfirmed');self.assertTrue(self.aborted)
        self.assertFalse(self.result()['partial_observed'])
        with self.assertRaises(ValueError):await self.b.equip_pocket_pet(self.equip_obj())
        self.assertEqual(len(self.sent),2)

    async def test_partial4b_and_missing85_never_confirm(self):
        await self.submit();await self.receive(delta(0,self.returned));await self.receive(bytes.fromhex('4b0202'))
        self.assertEqual(self.result()['status'],'conflict');self.assertTrue(self.result()['partial_observed'])
        self.assertTrue(self.aborted)
        other=type(self)('runTest');await other.asyncSetUp()
        try:
            await other.submit();await other.receive(other.stats())
            self.assertEqual(other.result()['status'],'conflict');self.assertEqual(len(other.sent),1)
        finally:await other.asyncTearDown()

    async def test_timeout_then_reentry_filters_history_and_late_timer_cannot_abort_new_zone(self):
        await self.submit();await self.receive(delta(0,self.returned));await self.expire()
        self.assertEqual(self.result()['status'],'unconfirmed');self.assertTrue(self.aborted)
        self.b.reset_shop_purchase_entry()
        self.assertTrue(self.result()['prior_session']);self.assertIsNone(self.b.pet_equipment_operation_view())
        self.assertEqual(self.b.pet_unequip_operations_view(),[])
        self.b.world['player']['name']='different-owner';self.b.reset_shop_purchase_entry()
        self.assertIsNone(self.result())
        other=type(self)('runTest');await other.asyncSetUp()
        try:
            lock,task=await other.queued();other.b.set_phase('entering',reason='synthetic replacement')
            aborted=[];other.b.client.zone=SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=lambda:aborted.append(True))))
            lock.release();result=await task
            self.assertEqual(result['status'],'unconfirmed');self.assertEqual(aborted,[]);self.assertEqual(other.sent,[])
        finally:await other.asyncTearDown()

    async def test_real_write_floor_and_terminal_receipt_survive_drain_failure(self):
        lock,task=await self.queued();self.b.skill_rx_seq+=5;floor=self.b.skill_rx_seq
        async def reply_then_fail():
            await self.confirmed();raise OSError('synthetic drain failure after four observations')
        self.drain_hook=reply_then_fail;lock.release();result=await task
        self.assertEqual(result['status'],'confirmed');self.assertFalse(self.aborted)
        self.assertGreater(result['observations']['inventory']['sequence'],floor)
        self.assertEqual(len(self.sent),1)


if __name__=='__main__':unittest.main()
