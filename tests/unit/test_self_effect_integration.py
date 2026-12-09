"""Real production API/provider wiring with synthetic private transport only."""
import _paths
import unittest
import test_self_effect_session as fixture

class SelfEffectIntegrationTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.SelfEffectSessionTests.asyncSetUp
    asyncTearDown=fixture.SelfEffectSessionTests.asyncTearDown
    asyncSetUpBase=fixture.SelfEffectSessionTests.asyncSetUpBase
    receive=fixture.SelfEffectSessionTests.receive
    select=fixture.SelfEffectSessionTests.select
    mp=fixture.SelfEffectSessionTests.mp
    alarm=fixture.SelfEffectSessionTests.alarm
    effect=fixture.SelfEffectSessionTests.effect
    confirm=fixture.SelfEffectSessionTests.confirm
    async def test_production_provider_snapshot_api_and_triple_receipt(self):
        del self.b._self_effect_profile
        self.assertEqual(len(self.b.state()['self_effect_capabilities']['profiles']),27)
        result=await self.b.api_post('/api/skill/self-effect',self.obj)
        self.assertEqual(result['kind'],'self_effect');self.assertEqual(result['status'],'pending')
        await self.confirm();self.assertEqual(self.b.world['skill_operation']['status'],'confirmed')
        self.assertEqual(self.b.world['skill_operation']['skill'],7)
    async def test_public_route_cannot_override_profile_or_target(self):
        del self.b._self_effect_profile
        for extra in ({'target':3},{'profile':{}},{'entity_id':0}):
            with self.assertRaises(ValueError):await self.b.api_post('/api/skill/self-effect',self.obj|extra)
        self.assertEqual(self.writes,[])

if __name__=='__main__':unittest.main()
