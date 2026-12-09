"""NPC300 production MRO/dispatcher with synthetic packets and a memory writer."""
import _paths
import unittest
import uuid
import test_pet_summon_session as fixture
from test_npc300_guidance_session import dialog
from test_npc300_guidance import update


class NPC300StandaloneTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.b.world['map'] = '113'
        self.b.world['entities']['5:3'] = dict(key='5:3', kind=5, id=3, resource=300,
                                              cell=list(self.b.latest[0]['cell']))
        await self.b.on_packet(bytes.fromhex('430000'), 200)
        self.base = dict(epoch=self.b.epoch, npc_key='5:3', expected_resource=300)

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def read(self, choice, branch):
        obj = self.base | dict(request_id=str(uuid.uuid4()))
        if choice != 1:
            obj.update(choice=choice, revision=self.b.dialog['revision'])
        await self.b.api_post('/api/npc/open' if choice == 1 else '/api/npc/select', obj)
        await self.b.on_packet(dialog(branch), 201)

    async def write(self):
        obj = self.b.npc300_guidance_view()['candidate'] | dict(request_id=str(uuid.uuid4()))
        result = await self.b.api_post('/api/quests/npc300-guidance', obj)
        self.assertEqual(result['status'], 'pending')
        return obj

    async def test_real_menu_chain_projection_receipts_close_and_exact_replay(self):
        await self.read(1, 'open')
        first = await self.write()
        for method in ('check_skill_idle', 'check_shop_idle', 'check_storage_shared_idle',
                       '_pet_summon_other_idle', '_pet_revive_other_idle',
                       '_pet_synthesis_other_idle', '_starter_reward_other_idle'):
            with self.subTest(method=method), self.assertRaises(ValueError):
                getattr(self.b, method)()
        await self.b.on_packet(dialog('no_pass'), 202)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['result'], 'no_pass')
        self.assertEqual(len(self.frames), 2)
        await self.read(12, 'read12')
        second = await self.write()
        await self.b.api_post('/api/npc/close', dict(epoch=self.b.epoch, request_id=second['request_id']))
        self.assertIsNotNone(self.b.npc300_guidance_pending)
        await self.b.on_packet(dialog('guidance'), 203)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'], 'pending')
        await self.b.on_packet(update(165, 1), 204)
        receipt = self.b.npc300_guidance_view()['operation']
        self.assertEqual((receipt['status'], receipt['result']), ('confirmed', 'started'))
        self.assertEqual(self.b.world['quests'], {'165': 1})
        self.assertFalse(receipt['persistence_verified'])
        self.assertEqual(await self.b.api_post('/api/quests/npc300-guidance', second), receipt)
        self.assertEqual(len(self.frames), 4)
        self.assertIsNone(self.b.dialog)
        self.assertEqual(self.b.state()['npc300_guidance']['operation'], receipt)
        await self.b.on_packet(update(165, 2), 205)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 4)

    async def test_npc_replacement_revokes_menu_before_same_resource_returns(self):
        await self.read(1, 'open')
        self.assertIsNotNone(self.b.npc300_guidance_view()['candidate'])
        self.b.invalidate_npc('5:3')
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.assertEqual(len(self.frames), 1)


if __name__ == '__main__':
    unittest.main()
