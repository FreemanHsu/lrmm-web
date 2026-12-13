"""Real gateway dispatcher/API and Connection with synthetic15/21 packets only."""
import _paths
from copy import deepcopy
import struct,unittest
from pet_target_skill import profile
import test_pet_target_integration as legacy
from test_pet_debuff_family import family_pet,effect,growth

class PetDebuffIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await legacy.PetTargetIntegrationTests.asyncSetUp(self)
        await self.prepare(327)

    asyncTearDown=legacy.PetTargetIntegrationTests.asyncTearDown

    async def prepare(self,resource):
        await self.b.on_packet(family_pet(resource),111)
        pet=self.b.world['pets']['0:0'];caster={k:pet[k]for k in ('slot','generation','resource','level')};p=profile(caster)
        self.obj.update(request_id='production-'+str(p['skill']),caster=caster,expected={k:p[k]for k in ('skill','level','mp_cost')})
        self.frames.clear()

    async def use(self):return await self.b.api_post('/api/skill/pet-target',deepcopy(self.obj))
    def result(self):return self.b.state()['pet_target_operation']
    async def alarm(self,skill):await self.b.on_packet(struct.pack('<BHBHH',0x99,(4<<10)|23,1,skill,0xbeef),120)
    async def apply_mp(self):await self.b.on_packet(struct.pack('<BBBH',0xbd,0,11,24),121)
    def observation(self):return self.b.world['entities']['4:23'].get('pet_skill_observations')

    async def test_same_generation_growth_keeps_cooldown_and_attack_exclusion(self):
        await self.use();await self.apply_mp();await self.alarm(15)
        until=self.result()['cooldown_until']
        await self.b.on_packet(growth(39),122)
        row,=self.b.state()['pet_target_capabilities']['casters']
        self.assertEqual(row['caster'],self.obj['caster']|{'level':39})
        self.assertEqual(row['cooldown_until'],until)
        self.assertEqual(self.result()['caster']['level'],38)
        self.b.pet_target_attack(0)
        await self.b.on_packet(growth(40),123)
        self.assertFalse(self.b.state()['pet_target_capabilities']['casters'])
        self.assertEqual(len(self.frames),1)

    async def test_inflight_growth_prevents_late_alarm_and_mp_from_confirming(self):
        await self.use()
        await self.b.on_packet(growth(39),122)
        self.assertEqual(self.result()['status'],'unconfirmed')
        await self.alarm(15);await self.apply_mp()
        self.assertEqual(self.result()['status'],'unconfirmed')
        self.assertEqual(len(self.frames),1)

    async def test_dispatch_45_end_before_mp_and_wrong_skill_isolation(self):
        await self.use();await self.alarm(15)
        self.assertEqual(self.result()['status'],'pending');self.assertEqual(self.observation()['active_skills'],[15])
        for skill in (4,11):await self.b.on_packet(effect(skill=skill,entity=23),122)
        self.assertEqual(self.observation()['active_skills'],[15])
        await self.b.on_packet(effect(entity=23),123);ended=deepcopy(self.observation())
        await self.apply_mp();await self.alarm(15)
        self.assertEqual(self.result()['status'],'confirmed');self.assertEqual(self.observation(),ended)
        self.assertEqual(ended['ended_skills'],[15]);self.assertEqual(len(self.frames),1)

    async def test_21_receipt_and_authoritative_monster_hp_do_not_create_stun(self):
        await self.prepare(341);await self.use();await self.apply_mp();await self.alarm(21)
        self.assertEqual(self.result()['status'],'confirmed');self.assertIsNone(self.observation())
        self.assertEqual(self.b.world['entities']['4:23']['hp'],100)
        await self.b.on_packet(struct.pack('<BBBHH',0xbd,4,10,0,23),124)
        self.assertEqual(self.b.world['entities']['4:23']['hp'],0)
        self.assertEqual(self.b.world['pets']['0:0']['stats'][11],24);self.assertEqual(len(self.frames),1)

    async def test_phase_clears_observation_without_late_result_ack(self):
        await self.use();await self.alarm(15);self.b.set_phase('reconnecting')
        self.assertIsNone(self.observation());self.assertEqual(self.result()['status'],'unconfirmed')
        await self.b.on_packet(effect(entity=23),125)
        self.assertIsNone(self.observation());self.assertEqual(len(self.frames),1)

if __name__=='__main__':unittest.main()
