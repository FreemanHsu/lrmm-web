"""Public API/provider and production receive hooks; synthetic owned transport."""
import _paths
import unittest
import standalone
import test_pet_heal_session as fixture
from pet_heal_profiles import profile

class PetHealIntegrationTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.PetHealSessionTests.asyncSetUp
    asyncTearDown=fixture.PetHealSessionTests.asyncTearDown
    receive=fixture.PetHealSessionTests.receive
    intent=fixture.PetHealSessionTests.intent
    result=fixture.PetHealSessionTests.result
    hp=fixture.PetHealSessionTests.hp
    mp=fixture.PetHealSessionTests.mp
    alarm=fixture.PetHealSessionTests.alarm
    confirm=fixture.PetHealSessionTests.confirm

    async def test_public_route_provider_and_production_three_evidence_hooks(self):
        self.assertEqual(standalone.StandaloneBridge._pet_heal_profile(self.b),profile())
        result=await self.b.api_post('/api/skill/heal-pet',self.obj)
        self.assertEqual(result['status'],'pending');self.assertEqual(len(self.frames),1)
        await self.confirm()
        self.assertEqual(self.result()['status'],'confirmed')
        cached=await self.b.api_post('/api/skill/heal-pet',self.obj)
        self.assertEqual(cached['status'],'confirmed');self.assertEqual(len(self.frames),1)

    async def test_http_identity_fields_rejected_before_private_sender(self):
        for obj in (self.obj|{'identity':'forbidden'},self.obj|{'target':self.obj['target']|{'owner_entity':22}}):
            with self.assertRaises(ValueError):await self.b.api_post('/api/skill/heal-pet',obj)
        self.assertEqual(self.frames,[])

if __name__=='__main__':unittest.main()
