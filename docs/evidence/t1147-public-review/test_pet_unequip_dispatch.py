"""Root public API/state/SSE integration using production packet dispatch."""
import _paths
from copy import deepcopy
import unittest
import test_pet_unequip_session as fixture
from test_equipment_intent import delta

class PetUnequipDispatchTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.PetUnequipSessionTests.asyncSetUp
    asyncTearDown=fixture.PetUnequipSessionTests.asyncTearDown
    stats=fixture.PetUnequipSessionTests.stats
    result=fixture.PetUnequipSessionTests.result
    async def receive(self,body):await self.b.on_packet(body,110+self.b.skill_rx_seq)
    async def submit(self):return await self.b.api_post('/api/pets/equipment/unequip',deepcopy(self.obj))

    async def test_public_api_state_and_four_actual_dispatch_stages(self):
        origin=deepcopy(self.b.world['pets']['1:19']['origin'])
        op=await self.submit();self.assertEqual(op['status'],'pending')
        initial=self.b.state();self.assertEqual(initial['pet_unequip_operation'],op)
        self.assertIsNone(initial['pet_equipment_operation']);self.assertEqual(initial['pet_equipment_operations'],[])
        self.assertIn('3709',initial['pet_unequip_capabilities']['items'])
        for i,body in enumerate((delta(0,self.returned),self.stats(),bytes((0x4c,1,19,0,0)),self.stats())):
            await self.receive(body);op=self.b.state()['pet_unequip_operation']
            self.assertEqual(op['status'],'confirmed' if i==3 else 'pending')
        self.assertEqual(self.sent,[bytes((0x4d,19,0))])
        self.assertEqual(op['observations']['inventory']['item'],self.returned)
        self.assertEqual(self.b.world['pets']['1:19']['origin'],origin)
        self.assertEqual(self.b.world['pets']['1:19']['equipment_items'][0],0)
        self.assertTrue(self.b.world['pets']['1:19']['stats_current'])
        self.assertEqual(self.b.state()['pet_unequip_operations'],[op])
        self.b.reset_shop_purchase_entry();s=self.b.state()
        self.assertTrue(s['pet_unequip_operation']['prior_session']);self.assertEqual(s['pet_unequip_operations'],[])
        self.assertIsNone(s['pet_equipment_operation'])

    async def test_public_partial_disconnect_seals_uncertainty_without_inventing_removal(self):
        await self.submit();await self.receive(delta(0,self.returned))
        self.b.set_phase('reconnecting',reason='synthetic owned disconnect')
        op=self.b.state()['pet_unequip_operation']
        self.assertEqual(op['status'],'unconfirmed');self.assertTrue(op['inventory_observed'])
        self.assertFalse(op['removal_observed']);self.assertEqual(self.b.world['pets']['1:19']['equipment_items'][0],3709)
        self.assertEqual(self.sent,[bytes((0x4d,19,0))])

    async def test_public_rejection_and_stale_or_wrong_first_bag_never_send(self):
        original=deepcopy(self.obj)
        for key,value in (('epoch',self.b.epoch+1),('expected_bag_slot',1),('unexpected',1)):
            self.obj=dict(original,**{key:value})
            with self.subTest(key=key),self.assertRaises(ValueError):await self.submit()
        self.assertEqual(self.sent,[]);self.obj=original
        await self.submit();await self.receive(bytes((0x4b,2,2)))
        self.assertEqual(self.b.state()['pet_unequip_operation']['status'],'rejected')
        self.b.check_shop_idle();self.assertEqual(self.sent,[bytes((0x4d,19,0))])
