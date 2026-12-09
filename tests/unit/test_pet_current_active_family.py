"""T918 synthetic current-active family vectors; no live or DB claim."""
import _paths
import asyncio
from copy import deepcopy
import itertools
import unittest
import pet_target_session

from pet_target_skill import PetTargetCast, caster_variant, profile
import test_pet_debuff_family as family


class ActiveProfiles(unittest.TestCase):
    def test_exact_new_profiles_and_legacy_compatibility(self):
        for resource,skill,cd in ((2035,15,5500),(2034,21,5000)):
            caster=family.caster(resource,level=200)
            self.assertEqual(profile(caster),dict(profile_id=f'own-pet{skill}-level7-v1',skill=skill,
                level=7,resource=resource,pet_generation=3,pet_level=200,mp_cost=50,
                max_distance=8,cooldown_ms=cd,target='monster'))
            self.assertEqual(caster_variant(caster),0)
            for level in (38,199,201,True,200.0,'200'):
                self.assertIsNone(profile(caster|{'level':level}))
            for wrong in (2033,2036,327,341,269,208):
                self.assertIsNone(profile(caster|{'resource':wrong}))
        for resource,level,skill,cost in ((327,38,15,16),(341,38,21,16),(269,16,20,10),(208,16,20,10)):
            p=profile(family.caster(resource,level=level))
            self.assertEqual((p['skill'],p['mp_cost'],p['cooldown_ms']),(skill,cost,5000))

    def test_50mp_both_orders_natural_recovery_and_wrong_sources(self):
        for resource,raw,first in itertools.product((2035,2034),(1,14),('mp','alarm')):
            caster=family.caster(resource,level=200)
            model=PetTargetCast('active',caster,dict(kind=4,id=37,generation=4,resource=201),60,10)
            parsed=dict(caster_kind=0,target_kind=4,target_id=37,skill=profile(caster)['skill'],raw_result=raw)
            model.observe_stats(0,{11:70},11)
            model.observe_stats(0,{11:54},12)  # 3-level cost cannot confirm 7-level.
            model.observe_stats(1,{11:4},13)
            model.observe_stats(3,{11:4},14)
            self.assertFalse(model.public()['mp_observed'])
            for seq,kind in enumerate((first,'alarm' if first=='mp' else 'mp'),15):
                result=model.observe_stats(0,{11:4},seq) if kind=='mp' else model.observe_alarm(parsed,seq)
                self.assertEqual(result,None if seq==15 else 'confirmed' if raw==1 else 'resisted')
            self.assertEqual(model.public()['expected'],{'mp':60,'cost':50})


class ActiveSessions(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=family.PetDebuffSessionTests.asyncSetUp
    asyncTearDown=family.PetDebuffSessionTests.asyncTearDown
    observe_effect=family.PetDebuffSessionTests.observe_effect
    observation=family.PetDebuffSessionTests.observation

    def fresh(self,resource=2035,variant=0,level=200,mp=80):
        return family.PetDebuffSessionTests.fresh(self,resource,variant,level,mp)

    async def test_exact_state_level_mp_and_mixed_expected_refused_without_write(self):
        for resource,skill in ((2035,15),(2034,21)):
            for changes in ({'variant':1},{'variant':2},{'level':199},{'level':201},{'mp':49}):
                b,obj=self.fresh(resource,**changes)
                with self.assertRaises(ValueError): await b.cast_pet_target(obj)
                self.assertFalse(b.client.attempts)
            for expected in ({'skill':skill,'level':3,'mp_cost':16},
                             {'skill':skill,'level':7,'mp_cost':16},
                             {'skill':skill,'level':3,'mp_cost':50}):
                b,obj=self.fresh(resource)
                with self.assertRaises(ValueError): await b.cast_pet_target(obj|{'expected':expected})
                self.assertFalse(b.client.attempts)
            b,obj=self.fresh(327 if skill==15 else 341,level=38)
            with self.assertRaises(ValueError):
                await b.cast_pet_target(obj|{'expected':{'skill':skill,'level':7,'mp_cost':50}})
            self.assertFalse(b.client.attempts)

    async def test_result_orders_frozen_cost_and_exact_cooldown(self):
        for resource,first,raw in itertools.product((2035,2034),('mp','alarm'),(1,14)):
            b,obj=self.fresh(resource);before=deepcopy(b.world);skill=obj['expected']['skill']
            await b.cast_pet_target(obj)
            self.assertEqual(b.world,before)
            for kind in (first,'alarm' if first=='mp' else 'mp'):
                if kind=='mp': b.pet(family.delta(value=30))
                else: b.result(family.alarm(raw,skill=skill))
            self.assertEqual(b.result()['status'],'confirmed' if raw==1 else 'resisted')
            self.assertEqual(b.result()['expected'],{'mp':80,'cost':50})
            self.assertEqual(b.result()['cooldown_until'],1000.25+(5500 if skill==15 else 5000))
            await b.cast_pet_target(obj)
            self.assertEqual(len(b.client.zone.writer.frames),1)
            self.assertEqual(b.skill_cooldown_until,10**15)

    async def test_queued_recovery_write_baseline_and_guard(self):
        for resource in (2035,2034):
            b,obj=self.fresh(resource);await b.client.zone.lock.acquire()
            pending=asyncio.create_task(b.cast_pet_target(obj));await b.client.entered.wait()
            b.pet(family.delta(value=90));b.client.zone.lock.release();await pending
            self.assertEqual(b.result()['expected']['mp'],90)
            b.pet(family.delta(value=74));b.result(family.alarm(skill=obj['expected']['skill']))
            self.assertEqual(b.result()['status'],'pending')
            b.pet(family.delta(value=75));b.pet(family.delta(value=25))
            self.assertEqual(b.result()['status'],'confirmed')
            b,obj=self.fresh(resource);await b.client.zone.lock.acquire()
            pending=asyncio.create_task(b.cast_pet_target(obj));await b.client.entered.wait()
            b.pet(family.delta(value=49));b.client.zone.lock.release();await pending
            self.assertFalse(b.client.zone.writer.frames)

    async def test_stun_end_before_mp_and_shared_pending_with_individual_cooldown(self):
        b,obj=self.fresh();b.pet(family.family_pet(2034,level=200,mp=80,slot=1))
        b.world['entities']['4:37']['skill_observations']={'active_skills':[4]}
        await b.cast_pet_target(obj)
        other=b.intent(1,'other')|{'expected':{'skill':21,'level':7,'mp_cost':50}}
        with self.assertRaises(ValueError): await b.cast_pet_target(other)
        b.result(family.alarm(skill=15));self.observe_effect(b)
        ended=deepcopy(self.observation(b));b.result(family.alarm(skill=15));b.pet(family.delta(value=30))
        self.assertEqual(b.result()['status'],'confirmed');self.assertEqual(self.observation(b),ended)
        self.assertEqual(ended['ended_skills'],[15])
        self.assertEqual(b.world['entities']['4:37']['skill_observations'],{'active_skills':[4]})
        with self.assertRaises(ValueError): await b.cast_pet_target(obj|{'request_id':'too-early'})
        await b.cast_pet_target(other);b.result(family.alarm(0,slot=1,skill=21))
        self.assertEqual(b.result()['status'],'failed');self.assertEqual(len(b.client.zone.writer.frames),2)
        pet_target_session.now.return_value=6000.25
        b.pet(family.delta(value=80));b.pet(family.delta(slot=1,value=80))
        with self.assertRaises(ValueError): await b.cast_pet_target(obj|{'request_id':'still-500ms'})
        await b.cast_pet_target(other|{'request_id':'21-ready'});b.result(family.alarm(0,slot=1,skill=21))
        pet_target_session.now.return_value=6500.25
        await b.cast_pet_target(obj|{'request_id':'15-ready'});b.result(family.alarm(0,skill=15))
        self.assertEqual(len(b.client.zone.writer.frames),4)

    async def test_reentry_missing_mp_does_not_backfill_or_resend(self):
        for resource in (2035,2034):
            b,obj=self.fresh(resource);await b.cast_pet_target(obj)
            b.result(family.alarm(skill=obj['expected']['skill']));client=b.client;b.relogin()
            b.pet(family.family_pet(resource,level=200,mp=30))
            b.result(family.alarm(skill=obj['expected']['skill']))
            self.assertEqual(b.result()['status'],'unconfirmed');self.assertTrue(b.result()['prior_session'])
            self.assertIsNone(self.observation(b));self.assertEqual(len(client.zone.writer.frames),1)
            self.assertFalse(b.client.zone.writer.frames)


if __name__=='__main__': unittest.main()
