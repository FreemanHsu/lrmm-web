"""T1474 bounded public integration probes; real locks/reducers, fake writer."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/unit')]
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch
import standalone
from owner_pet_positive_session import OwnerPetPositiveSession
from pet_heal_session import PetHealSession
from fireball_session import FireballSession
from owner_pet_positive_intent import PROFILE, SHIELD_PROFILE
from client import GameClient
from types import MethodType
import test_owner_pet_shield_session as shield
import test_pet_heal_session as heal
import test_owner_pet_positive_session as positive
from test_owner_pet_session import delta

class OldHistoryRace(heal.PetHealSessionTests):
    async def test_new_history_after_queue_with_cache_cleared_and_last_overwritten(self):
        await self.b.request_lock.acquire()
        task=asyncio.create_task(self.b.cast_pet_heal(self.obj))
        await asyncio.sleep(0)
        self.assertFalse(task.done())
        # Explicit synthetic reset-end situation: only this family's history
        # retains the ID; last_skill_operation has since become another kind.
        self.b.skill_requests.clear()
        self.b._owner_pet_positive_history={'kind':'owner_pet_positive','request_id':self.obj['request_id'],'status':'result_observed'}
        self.b.last_skill_operation={'kind':'self_effect','request_id':'different','status':'confirmed'}
        self.b.request_lock.release()
        with self.assertRaises(ValueError):
            await task
            print("old-method contrast: synthetic writes=",len(self.frames))
        self.assertEqual(len(self.frames),0)

class PublicRX(positive.OwnerPetPositiveSessionTests):
    async def test_each_authoritative_channel_once_in_new_mro(self):
        await self.submit()
        pure=self.b._opp_active()['pure']
        with patch.object(pure,'observe_stats',wraps=pure.observe_stats) as mp, \
             patch.object(pure,'observe_alarm',wraps=pure.observe_alarm) as alarm, \
             patch.object(self.b,'observe_owner_pet_positive_owner',wraps=self.b.observe_owner_pet_positive_owner) as pet, \
             patch.object(self.b,'check_owner_pet_positive_continuity',wraps=self.b.check_owner_pet_positive_continuity) as end:
            await self.receive(delta(active=1,index=10,value=111))
            await self.mp(95)
            p=self.b.world['player'];stats=p['stats'][:];stats[11]=35
            await self.receive(struct.pack('<BB14HHB',0xbc,3,*stats,p['free_points'],p['budget']))
            await self.alarm()
            self.assertEqual(mp.call_count,2)
            self.assertEqual(alarm.call_count,1)
            self.assertEqual(pet.call_count,1)
            self.assertEqual(end.call_count,4)
            self.assertEqual(self.result()['status'],'result_observed')
            self.assertFalse(self.result()['effect_observed'])

    async def test_provider_mro_and_state_projection(self):
        chain=standalone.StandaloneBridge.__mro__
        self.assertEqual(chain.count(OwnerPetPositiveSession),1)
        self.assertLess(chain.index(FireballSession),chain.index(OwnerPetPositiveSession))
        self.assertLess(chain.index(OwnerPetPositiveSession),chain.index(PetHealSession))
        self.assertEqual(standalone.StandaloneBridge._owner_pet_positive_profile(self.b),PROFILE)
        with patch.object(standalone,'self_effect_profile',return_value={**PROFILE,'target':'self'}):
            self.assertIsNone(standalone.StandaloneBridge._owner_pet_positive_profile(self.b))
        with patch.object(standalone,'self_effect_profile',return_value=None):
            self.assertIsNone(standalone.StandaloneBridge._owner_pet_positive_profile(self.b))
        self.assertEqual(self.b.state()['owner_pet_positive_capability'],PROFILE)

class ShieldPublic(shield.OwnerPetShieldSessionTests):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.b._owner_pet_positive_profiles=MethodType(standalone.StandaloneBridge._owner_pet_positive_profiles,self.b)
        client=self.b.client
        client._send_self_skill_guarded=MethodType(GameClient._send_self_skill_guarded,client)
        client.send_owner_pet_positive_guarded=MethodType(GameClient.send_owner_pet_positive_guarded,client)

    async def test_real_provider_state_api_and_private_sender(self):
        self.assertEqual(self.b.state()['owner_pet_positive_capability'],PROFILE)
        self.assertEqual(self.b.state()['owner_pet_positive_capabilities'],[PROFILE,SHIELD_PROFILE])
        import owner_pet_positive_intent as pure
        with patch.object(pure,'owner_pet_positive_request',wraps=pure.owner_pet_positive_request)as encode:
            result=await self.b.api_post('/api/skill/owner-pet-positive',self.obj)
            self.assertEqual(result['status'],'pending')
            self.assertEqual(encode.call_count,1)
            self.assertEqual(encode.call_args.kwargs,dict(skill=7,level=5))
        self.assertEqual(len(self.frames),1)
        await self.mp(40);await self.alarm(skill=7)
        self.assertEqual(self.result()['status'],'result_observed')
        self.assertEqual(self.result()['expected']['cost'],50)
        self.assertFalse(self.result()['effect_observed'])

    async def test_one_invalid_trusted_row_does_not_authorize_shield(self):
        original=standalone.self_effect_profile
        for value in (None,dict(original(7,5),mp_cost=50.0),dict(original(7,5),extra=1)):
            def provider(skill,level):return value if (skill,level)==(7,5)else original(skill,level)
            with patch.object(standalone,'self_effect_profile',side_effect=provider):
                self.assertEqual(self.b.state()['owner_pet_positive_capabilities'],[PROFILE])
                self.assertEqual(self.b.state()['owner_pet_positive_capability'],PROFILE)
                with self.assertRaises(ValueError):await self.b.api_post('/api/skill/owner-pet-positive',self.obj)
        self.assertEqual(len(self.frames),0)
        self.assertEqual(self.b.skill_cooldown_until,0)

names=['OldHistoryRace.test_new_history_after_queue_with_cache_cleared_and_last_overwritten',
       'PublicRX.test_each_authoritative_channel_once_in_new_mro',
       'PublicRX.test_provider_mro_and_state_projection',
       'ShieldPublic.test_real_provider_state_api_and_private_sender',
       'ShieldPublic.test_one_invalid_trusted_row_does_not_authorize_shield']
def load_tests(loader, tests, pattern):
    # Only these five integration probes; inherited fixture tests run in their own modules.
    return loader.loadTestsFromNames(names, sys.modules[__name__])

if __name__ == '__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names,sys.modules[__name__]))
    raise SystemExit(0 if result.wasSuccessful() else 1)
