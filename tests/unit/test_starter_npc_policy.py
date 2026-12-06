"""Actual adapter with synthetic packets: never claims live starter rewards."""
import _paths
import copy
import struct
import unittest
import test_npc_session as fixtures
from npc_policy import POLICY, capabilities


class StarterMenuTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.NpcSessionTests.asyncSetUp(self)
        self.b.world['map'] = '130'
        self.b.world['entities']['5:3']['resource'] = 383
        self.obj['expected_resource'] = 383

    async def asyncTearDown(self):
        await fixtures.NpcSessionTests.asyncTearDown(self)

    def menu(self):
        return bytes([0xa7,3,0,2,0,0])+b'starter menu\0'+struct.pack('<H',2)+b'compound reward\0'

    async def test_menu_replay_refusal_and_close_leave_assets_unchanged(self):
        before = copy.deepcopy({k:self.b.world[k] for k in ('inventory','pets','map')})
        result = await self.b.api_post('/api/npc/open',self.obj)
        self.assertEqual(result['status'],'pending')
        self.assertEqual(self.sent,[bytes.fromhex('a603000100')])
        await self.b.on_packet(self.menu(),1)
        self.assertEqual(self.b.dialog['resource'],383)
        self.assertEqual([o['id'] for o in self.b.dialog['options']],[2])
        self.assertEqual((await self.b.api_post('/api/npc/open',self.obj))['status'],'received')
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/select',dict(self.obj,request_id='reward',choice=2,revision=self.b.dialog['revision']))
        await self.b.api_post('/api/npc/close',dict(epoch=1,request_id=self.obj['request_id']))
        self.assertIsNone(self.b.dialog)
        self.assertEqual(len(self.sent),1)
        self.assertEqual(before,{k:self.b.world[k] for k in before})

    async def test_close_pending_and_late_reply_cannot_reopen(self):
        await self.b.api_post('/api/npc/open',self.obj)
        await self.b.api_post('/api/npc/close',dict(epoch=1,request_id=self.obj['request_id']))
        self.assertIsNotNone(self.b.dialog_session.pending)
        await self.b.on_packet(self.menu(),1)
        self.assertIsNone(self.b.dialog)
        self.assertEqual(self.b.dialog_session.requests[self.obj['request_id']]['status'],'closed')
        self.assertEqual(len(self.sent),1)

    def test_no_compound_reward_capability(self):
        self.assertEqual(POLICY[383]['choices'],{})
        self.assertEqual(capabilities()['383'],{'open':True,'choices':[]})
        self.assertEqual(POLICY[283]['choices'],{2:'transition'})

if __name__=='__main__':
    unittest.main()
