"""Root production provider/HTTP route, using owned synthetic Connection fixture."""
import _paths
import unittest
from types import MethodType
from standalone import StandaloneBridge
import test_owner_weaken_session as fixture
from owner_weaken_verified import profile

class OwnerWeakenHostTests(unittest.IsolatedAsyncioTestCase):
    receive=fixture.OwnerWeakenSessionTests.receive
    select_level=fixture.OwnerWeakenSessionTests.select_level
    entity=fixture.OwnerWeakenSessionTests.entity
    stop_monster=fixture.OwnerWeakenSessionTests.stop_monster
    alarm_packet=fixture.OwnerWeakenSessionTests.alarm_packet
    mp=fixture.OwnerWeakenSessionTests.mp
    result=fixture.OwnerWeakenSessionTests.result
    asyncTearDown=fixture.OwnerWeakenSessionTests.asyncTearDown
    async def asyncSetUp(self):
        await fixture.OwnerWeakenSessionTests.asyncSetUp(self)
        self.b._owner_weaken_profile=MethodType(StandaloneBridge._owner_weaken_profile,self.b)

    async def test_real_provider_and_fixed_api_one_guarded_write(self):
        self.assertEqual(self.b.owner_weaken_capability_view(),profile(1))
        self.assertEqual((await self.b.api_post('/api/skill/owner-weaken',self.obj))['status'],'pending')
        self.assertEqual(len(self.frames),1)
        await self.mp();await self.receive(self.alarm_packet())
        self.assertEqual(self.result()['status'],'confirmed')
        self.assertEqual(self.result()['kind'],'owner_weaken')
        self.assertEqual((await self.b.api_post('/api/skill/owner-weaken',self.obj))['status'],'confirmed')
        self.assertEqual(len(self.frames),1)

    async def test_zero_or_missing_learned_skill_has_no_production_permission(self):
        await self.select_level(0)
        self.assertIsNone(self.b.owner_weaken_capability_view())
        with self.assertRaises(ValueError):await self.b.api_post('/api/skill/owner-weaken',self.obj)
        self.b.world['skills']=[r for r in self.b.world['skills']if r['skill']!=9]
        self.assertIsNone(self.b.owner_weaken_capability_view());self.assertEqual(self.frames,[])

if __name__=='__main__':unittest.main()
