"""T916 synthetic offline checks; production dispatcher, no network/server.
Run: python3 -B docs/evidence/t916-pet-family-review/review_checks.py
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tests'/'unit'))
import _paths
import struct,unittest
from copy import deepcopy
from test_pet_debuff_integration import PetDebuffIntegrationTests as Harness
from test_pet_debuff_family import effect,family_pet

class ReviewChecks(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=Harness.asyncSetUp
    asyncTearDown=Harness.asyncTearDown
    prepare=Harness.prepare
    use=Harness.use
    result=Harness.result
    alarm=Harness.alarm
    apply_mp=Harness.apply_mp
    observation=Harness.observation

    async def boundary(self,name):
        if name=='hp0': await self.b.on_packet(bytes.fromhex('bd040a00001700'),124)
        elif name=='remove': await self.b.on_packet(bytes.fromhex('6db880'),124)
        else:
            # Explicit synthetic state mutation, not a claimed wire death packet.
            self.b.world['entities']['4:23']['status']=1
            self.b.check_pet_target_continuity()

    async def scenario(self,boundary,first):
        await self.prepare(341);await self.use()
        if first=='mp': await self.apply_mp()
        elif first=='alarm': await self.alarm(21)
        await self.boundary(boundary)
        expected='unconfirmed' if boundary=='remove' else 'pending'
        self.assertEqual(self.result()['status'],expected)
        if first!='alarm': await self.alarm(21)
        if first!='mp': await self.apply_mp()
        self.assertEqual(self.result()['status'],'unconfirmed' if boundary=='remove' else 'confirmed')
        if boundary=='remove':
            self.assertEqual(self.b.phase,'reconnecting');self.assertTrue(self.aborted)
            self.assertEqual(self.result()['mp_observed'],first=='mp')
            self.assertEqual(self.result()['result_observed'],first=='alarm')
            self.assertNotIn('4:23',self.b.world['entities'])
        else:
            self.assertEqual(self.b.world['entities']['4:23']['entry_generation'],900001)
            self.assertEqual(self.b.world['entities']['4:23']['hp' if boundary=='hp0' else 'status'],0 if boundary=='hp0' else 1)
            self.assertIsNone(self.observation())
        self.assertEqual(len(self.frames),1)

    async def test_21_hp0_before_both(self): await self.scenario('hp0','none')
    async def test_21_hp0_between_mp_and_alarm(self): await self.scenario('hp0','mp')
    async def test_21_hp0_between_alarm_and_mp(self): await self.scenario('hp0','alarm')
    async def test_21_same_generation_dead_before_both(self): await self.scenario('dead','none')
    async def test_21_removed_before_both(self): await self.scenario('remove','none')
    async def test_21_removed_between_mp_and_alarm(self): await self.scenario('remove','mp')
    async def test_21_removed_between_alarm_and_mp(self): await self.scenario('remove','alarm')

    async def test_21_generation_replacement_cannot_borrow_proofs(self):
        await self.prepare(341);await self.use();await self.alarm(21)
        self.b.world['entities']['4:23']['entry_generation']+=1
        self.b.check_pet_target_continuity();await self.apply_mp()
        self.assertEqual(self.result()['status'],'unconfirmed')
        self.assertFalse(self.result()['mp_observed']);self.assertEqual(len(self.frames),1)

    async def test_21_owner_other_pet_mp_not_debit(self):
        await self.prepare(341);await self.b.on_packet(family_pet(327,slot=1),112)
        await self.use();await self.alarm(21)
        owner_mp=self.b.world['player']['stats'][11]
        await self.b.on_packet(struct.pack('<BBBH',0xbd,3,11,max(0,owner_mp-16)),121)
        await self.b.on_packet(bytes.fromhex('bd010b1800'),122)
        self.assertEqual(self.result()['status'],'pending');self.assertFalse(self.result()['mp_observed'])
        await self.apply_mp();self.assertEqual(self.result()['status'],'confirmed')
        self.assertEqual(len(self.frames),1)

    async def test_15_end_late_mp_no_reopen_or_owner4_pollution(self):
        sentinel={'active_skills':[4],'ended_skills':[],'complete':False}
        self.b.world['entities']['4:23']['skill_observations']=deepcopy(sentinel)
        await self.use();await self.alarm(15)
        await self.b.on_packet(effect(entity=23),123);ended=deepcopy(self.observation())
        self.assertEqual(ended['ended_skills'],[15]);self.assertEqual(self.result()['status'],'pending')
        await self.alarm(15);await self.apply_mp();await self.alarm(15)
        self.assertEqual(self.result()['status'],'confirmed');self.assertEqual(self.observation(),ended)
        self.assertEqual(self.b.world['entities']['4:23']['skill_observations'],sentinel)
        self.assertEqual(len(self.frames),1)

if __name__=='__main__':unittest.main(defaultTest='ReviewChecks',verbosity=2)
