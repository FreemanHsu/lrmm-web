"""Real Session MRO/Connection lock with synthetic equip events, no network.

Existing historical entry fixtures and their real reducers are reused. The
small host shim only routes the not-yet-integrated packet hooks; no pure model,
Connection guard, shared owner gate or lifecycle reducer is replaced.
"""
import _paths
import asyncio
from copy import copy, deepcopy
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from standalone import StandaloneBridge
from pet_equipment_session import PetEquipmentSession
from pet_equipment_profiles import profile
from client import ProtocolError
import test_standalone
import test_pet_summon_session as fixture
from test_owner_pet_session import packet, stats as active_stats
from test_equipment_intent import row, delta, full


class EquipmentBridge(StandaloneBridge, PetEquipmentSession):
    # C3 inserts this mixin between actual GrowthSession and EquipmentSession.
    def _pet_equipment_profile(self,item):return profile(item)


class PetEquipmentSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone,'StandaloneBridge',EquipmentBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.source=row(5,3709,option=0,option_level=0,duration=36000,synergy=0,synergy_level=0)
        await self.b.on_packet(full({'pocket':{'5':self.source},'equipment':{}}),101)
        self.obj=dict(epoch=self.b.epoch,entry_generation=self.b.entry_generation,request_id='pet-equip',
            pocket_slot=19,equipment_slot=0,bag_slot=5,
            expected_pet=deepcopy(self.b.world['pets']['1:19']),expected_item=deepcopy(self.source))
        self.frames.clear();self.aborted=False;self.sent=[]
        sender=self.b.client.send_guarded
        async def send(payload,guard):
            def record():
                allowed=guard()
                if allowed:self.sent.append(payload)
                return allowed
            return await sender(payload,record)
        self.b.client.send_guarded=send

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def submit(self,obj=None):
        return await self.b.equip_pocket_pet(self.obj if obj is None else obj)

    def result(self):return self.b.pet_equipment_operation_view()

    async def receive(self,body):
        before=copy(self.b.owner_pets);gold=self.b.world['player']['gold'];inventory=deepcopy(self.b.world['inventory'])
        if body[0] in (0x4e,0x4c,0x3d,0x4b) or (body[0]==0xbc and 10<=body[1]<=29):
            self.b.skill_rx_seq+=1
            self.b.observe_owner_pet(body,110+self.b.skill_rx_seq)
        else:
            await self.b.on_packet(body,110+self.b.skill_rx_seq)
        self.b.observe_pet_equipment(body,before,self.b.owner_pets,gold,self.b.world['player']['gold'],
            inventory_before=inventory,inventory_after=self.b.world['inventory'])
        self.b.check_pet_equipment_continuity()

    def equip(self):return struct.pack('<BBBHI',0x4e,19,0,3709,self.source['duration'])
    def stats(self):return struct.pack('<BB14HB',0xbc,29,*range(200,214),3)
    async def confirmed(self):
        await self.receive(delta(5));await self.receive(self.equip());await self.receive(self.stats())

    async def queued(self):
        lock=self.b.client.zone.lock;await lock.acquire()
        task=asyncio.create_task(self.submit())
        for _ in range(40):
            if self.b.pet_equipment_pending is not None:break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.pet_equipment_pending)
        return lock,task

    async def expire(self):
        with patch('pet_equipment_session.REPLY_TIMEOUT',0):await self.timers.pop()

    async def test_real_guard_three_proofs_duplicate_copy_and_history(self):
        before=deepcopy(self.b.world)
        receipt=await self.submit()
        self.assertEqual(receipt['status'],'pending');self.assertEqual(self.sent,[bytes((0x4f,19,0,5))])
        self.assertEqual(self.b.world,before)
        await self.receive(delta(5));self.assertTrue(self.result()['inventory_observed'])
        self.assertFalse(self.result()['equipment_observed'])
        await self.receive(self.equip());self.assertFalse(self.b.world['pets']['1:19']['stats_current'])
        await self.receive(self.stats());final=self.result()
        self.assertEqual(final['status'],'confirmed');self.assertFalse(self.aborted)
        self.assertEqual((await self.submit()),final);self.assertEqual(len(self.frames),1)
        self.b.check_shop_idle();self.assertIsNone(self.b._pet_equipment_reservation)
        final['expected_pet']['stats'][0]=65535
        self.assertNotEqual(self.result()['expected_pet']['stats'][0],65535)
        self.assertEqual(self.b.pet_equipment_operations_view(),[self.result()])
        origin=self.b.world['pets']['1:19']['origin']
        self.assertEqual(origin,before['pets']['1:19']['origin'])
        self.assertEqual(self.b.world['pets']['1:19']['equipment_durations'][0],36000)
        self.b.reset_shop_purchase_entry()
        self.assertTrue(self.result()['prior_session']);self.assertEqual(self.b.pet_equipment_operations_view(),[])
        self.b.world['player']['name']='different-owner';self.b.reset_shop_purchase_entry()
        self.assertIsNone(self.result())

    async def test_exact_fields_default_closed_profile_and_full_configuration(self):
        changes=[dict(extra=1),dict(epoch=True),dict(entry_generation=self.obj['entry_generation']+1),
                 dict(pocket_slot=20),dict(equipment_slot=3),dict(bag_slot=80),dict(request_id='unsafe id')]
        for change in changes:
            with self.subTest(change=change),self.assertRaises(ValueError):await self.submit(self.obj|change)
        with patch.object(self.b,'_pet_equipment_profile',return_value=None):
            self.assertEqual(self.b.pet_equipment_capabilities_view(),{'items':{}})
            with self.assertRaises(ValueError):await self.submit()
        for key,value in (('price',1),('type',1),('duration',36000),('require_level',True),('configuration_profile','caller')):
            supplied=profile(3709);supplied[key]=value
            with patch.object(self.b,'_pet_equipment_profile',return_value=supplied):
                with self.subTest(key=key),self.assertRaises(ValueError):await self.submit()
        self.assertEqual(self.sent,[])
        caps=self.b.pet_equipment_capabilities_view();self.assertEqual(caps['items']['3709']['source_count'],1)
        caps['items']['3709']['required_level']=65535
        self.assertEqual(self.b.pet_equipment_capabilities_view()['items']['3709']['required_level'],0)

    async def test_same_id_different_meaning_and_request_limit_never_send(self):
        await self.submit()
        bad=deepcopy(self.obj);bad['expected_pet']['generation']+=1
        with self.assertRaises(ValueError):await self.submit(bad)
        self.assertEqual((await self.submit())['status'],'pending');self.assertEqual(len(self.sent),1)
        await self.receive(bytes.fromhex('4b0102'))
        self.assertEqual(self.result()['status'],'rejected');self.assertFalse(self.aborted)
        for i in range(255):self.b.pet_equipment_requests[str(i)]={}
        with self.assertRaises(ValueError):await self.submit(self.obj|{'request_id':'limit'})
        self.assertEqual(len(self.sent),1)

    async def test_shared_owners_block_and_own_token_never_leaks(self):
        # Real dynamic gates, including owners missing from old Equipment's list.
        for attr,value in (('growth_pending',object()),('_growth_uncertain',True),
                           ('equipment_pending',object()),('pet_revive_all_pending',object()),
                           ('pet_synthesis_execution_pending',object()),('storage_pending',object()),
                           ('skill_intent',object()),('inventory_intent',object())):
            self.assertTrue(hasattr(self.b,attr),attr)
            old=getattr(self.b,attr);setattr(self.b,attr,value)
            try:
                with self.subTest(owner=attr),self.assertRaises(ValueError):await self.submit()
                self.assertIsNone(self.b._pet_equipment_reservation)
            finally:setattr(self.b,attr,old)
        self.assertEqual(self.sent,[])
        await self.submit()
        with self.assertRaises(ValueError):self.b.check_shop_idle()
        with self.assertRaises(ValueError):self.b._pet_equipment_other_idle(object())
        self.b._pet_equipment_other_idle(self.b.pet_equipment_pending)
        self.assertIsNone(self.b._pet_equipment_reservation)
        with self.assertRaises(ValueError):self.b.check_shop_idle()

    async def test_legacy_equipment_cannot_bypass_pet_reservation_or_uncertainty(self):
        ordinary=row(6,9004,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        await self.b.on_packet(full({'pocket':{'5':self.source,'6':ordinary},'equipment':{}}),102)
        self.b.world['player']['level']=200
        legacy=dict(epoch=self.b.epoch,request_id='legacy-equip',pocket_slot=6,
                    equipment_slot=6,expected_item=deepcopy(ordinary))
        await self.submit()
        with self.assertRaisesRegex(ValueError,'宠物穿装'):await self.b.equip_item(legacy)
        with self.assertRaisesRegex(ValueError,'宠物穿装'):self.b._equipment_other_idle()
        self.assertEqual(self.sent,[bytes((0x4f,19,0,5))])
        await self.receive(bytes.fromhex('4b0101'))
        # Rejection releases the new owner; legacy's own reservation remains legal.
        result=await self.b.equip_item(legacy)
        self.assertEqual(result['status'],'pending');self.assertEqual(len(self.sent),2)
        self.b.pet_equipment_uncertain=True
        with self.assertRaisesRegex(ValueError,'宠物穿装'):self.b._equipment_other_idle()
        self.b.pet_equipment_uncertain=False

    async def test_final_connection_guard_rechecks_growth_and_full_preimages(self):
        # Each case independently queues behind actual Connection.lock.
        edits=[lambda b:setattr(b,'_growth_uncertain',True),
               lambda b:b.world['inventory']['pocket']['5'].update(duration=35999),
               lambda b:b.world['pets']['1:19'].update(projection_revision=1),
               lambda b:b.client.character.update(slot=1),
               lambda b:setattr(b,'motion_proof',False),
               lambda b:setattr(b,'_pet_equipment_profile',lambda item:None)]
        for edit in edits:
            with self.subTest(edit=edits.index(edit)):
                other=type(self)('runTest');await other.asyncSetUp()
                try:
                    lock,task=await other.queued();edit(other.b);lock.release()
                    result=await task
                    self.assertEqual(result['status'],'unconfirmed');self.assertEqual(other.sent,[])
                    self.assertIsNone(other.b._pet_equipment_reservation)
                finally:await other.asyncTearDown()

    async def test_real_write_floor_excludes_earlier_global_packets(self):
        lock,task=await self.queued()
        self.b.skill_rx_seq+=7
        floor=self.b.skill_rx_seq;lock.release();await task
        self.assertEqual(self.b.pet_equipment_pending['sequence'],floor)
        await self.confirmed();self.assertEqual(self.result()['status'],'confirmed')
        self.assertGreater(self.result()['observations']['inventory']['sequence'],floor)

    async def test_non_target_pet_stats_are_real_continuous_projection(self):
        await self.b.on_packet(packet(storage=0,slot=2),102)
        await self.submit();await self.receive(active_stats())
        self.assertEqual(self.result()['status'],'pending');self.assertFalse(self.aborted)
        await self.confirmed();self.assertEqual(self.result()['status'],'confirmed')

    async def test_clean_rejection_releases_but_partial_or_unknown_recovers(self):
        await self.submit();await self.receive(bytes.fromhex('4b0101'))
        self.assertEqual(self.result()['status'],'rejected');self.b.check_shop_idle()
        await self.submit(self.obj|{'request_id':'next'})
        await self.receive(delta(5));await self.receive(bytes.fromhex('4b0102'))
        self.assertEqual(self.result()['status'],'conflict');self.assertTrue(self.result()['partial_observed'])
        self.assertTrue(self.aborted);self.assertTrue(self.b.pet_equipment_uncertain)
        with self.assertRaises(ValueError):self.b.check_shop_idle()

    async def test_timeout_abort_and_cancel_never_retry(self):
        await self.submit();await self.receive(delta(5));await self.expire()
        self.assertEqual(self.result()['status'],'unconfirmed');self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent),1);self.assertTrue(self.result()['partial_observed'])
        self.b.abort_pet_equipment();self.assertEqual(len(self.sent),1)
        other=type(self)('runTest');await other.asyncSetUp()
        try:
            lock,task=await other.queued();task.cancel()
            with self.assertRaises(asyncio.CancelledError):await task
            lock.release();self.assertEqual(other.sent,[])
            self.assertEqual(other.result()['status'],'unconfirmed');self.assertTrue(other.aborted)
        finally:await other.asyncTearDown()

    async def test_received_terminal_wins_drain_failure(self):
        async def after_write():
            await self.confirmed();raise OSError('synthetic drain failure after real observations')
        self.drain_hook=after_write
        result=await self.submit()
        self.assertEqual(result['status'],'confirmed');self.assertFalse(self.aborted);self.assertEqual(len(self.sent),1)

    async def test_unobserved_assets_or_forged_before_after_conflict(self):
        await self.submit()
        self.b.world['inventory']['pocket']['5']['duration']-=1
        self.b.check_pet_equipment_continuity()
        self.assertEqual(self.result()['status'],'conflict');self.assertTrue(self.aborted)

    async def test_unknown4b_and_forged_after_do_not_release_or_confirm(self):
        await self.submit();await self.receive(bytes.fromhex('4b0103'))
        self.assertEqual(self.result()['status'],'unconfirmed');self.assertTrue(self.aborted)
        self.assertFalse(self.result()['partial_observed'])
        other=type(self)('runTest');await other.asyncSetUp()
        try:
            await other.submit();before=copy(other.b.owner_pets)
            inventory=deepcopy(other.b.world['inventory']);gold=other.b.world['player']['gold']
            other.b.skill_rx_seq+=1
            forged=copy(other.b.owner_pets);forged.apply(other.equip(),other.b.epoch,other.b.skill_rx_seq)
            other.b.observe_pet_equipment(other.equip(),before,forged,gold,gold,
                inventory_before=inventory,inventory_after=inventory)
            self.assertEqual(other.result()['status'],'conflict');self.assertTrue(other.aborted)
            self.assertEqual(other.b.world['pets']['1:19']['equipment_items'],[0,0,0])
        finally:await other.asyncTearDown()

    async def test_send_timeout_and_new_zone_cannot_retry_or_abort_replacement(self):
        lock=self.b.client.zone.lock;await lock.acquire()
        try:
            with patch('pet_equipment_session.SEND_TIMEOUT',0.01):result=await self.submit()
        finally:lock.release()
        self.assertEqual(result['status'],'unconfirmed');self.assertEqual(self.sent,[]);self.assertTrue(self.aborted)
        other=type(self)('runTest');await other.asyncSetUp()
        try:
            lock,task=await other.queued();other.b.set_phase('entering',reason='replacement')
            new_abort=[]
            other.b.client.zone=SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=lambda:new_abort.append(True))))
            lock.release();result=await task
            self.assertEqual(result['status'],'unconfirmed');self.assertEqual(new_abort,[]);self.assertEqual(other.sent,[])
        finally:await other.asyncTearDown()

    async def test_new_entry_and_stale_timer_cannot_ack_or_touch_new_owner(self):
        await self.submit();old=self.b.pet_equipment_pending;timer=self.timers.pop()
        self.b.set_phase('reconnecting',reason='synthetic transition')
        self.assertEqual(old['receipt']['result']['status'],'unconfirmed')
        self.assertEqual(self.result()['status'],'unconfirmed')
        self.b.pet_equipment_operation={'epoch':self.b.epoch,'status':'new-context-marker'}
        self.b.pet_equipment_pending={'new':'reservation'}
        before=deepcopy(self.b.pet_equipment_operation);self.aborted=False
        with patch('pet_equipment_session.REPLY_TIMEOUT',0):await timer
        self.assertEqual(self.b.pet_equipment_operation,before);self.assertFalse(self.aborted)
        self.b.pet_equipment_pending=None


if __name__=='__main__':unittest.main()
