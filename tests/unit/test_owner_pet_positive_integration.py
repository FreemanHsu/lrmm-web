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
from owner_pet_positive_intent import PROFILE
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

names=['OldHistoryRace.test_new_history_after_queue_with_cache_cleared_and_last_overwritten',
       'PublicRX.test_each_authoritative_channel_once_in_new_mro',
       'PublicRX.test_provider_mro_and_state_projection']
def load_tests(loader, tests, pattern):
    # Only these three integration probes; inherited fixture tests run in their own modules.
    return loader.loadTestsFromNames(names, sys.modules[__name__])

if __name__ == '__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names,sys.modules[__name__]))
    raise SystemExit(0 if result.wasSuccessful() else 1)
