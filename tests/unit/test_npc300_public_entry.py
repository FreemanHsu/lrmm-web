"""Normal API NPC300 read boundary using synthetic transport; no live claim."""
import _paths
import unittest
import test_npc_session as fixtures
from npc_policy import POLICY, capabilities
from quest_action_profile import menu_allowed

class NPC300PublicEntryTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await fixtures.NpcSessionTests.asyncSetUp(self)
  self.b.world['map']='113'
  self.b.world['entities']['5:3']['resource']=300
  self.obj['expected_resource']=300
 async def asyncTearDown(self):
  await fixtures.NpcSessionTests.asyncTearDown(self)
 async def test_original_read_open_and_no_generic_writes(self):
  await self.b.api_post('/api/npc/open',self.obj)
  self.assertEqual(self.sent,[bytes.fromhex('a603000100')])
  await self.b.on_packet(fixtures.NpcSessionTests.packet(self),1)
  for choice in (2,32,22):
   with self.assertRaises(ValueError):
    await self.b.api_post('/api/npc/select',dict(self.obj,request_id='write-'+str(choice),choice=choice,revision=self.b.dialog['revision']))
  self.assertEqual(len(self.sent),1)
 async def test_wrong_map_rejects_before_send(self):
  for value in ('111','116',None):
   self.b.world['map']=value
   with self.assertRaises(ValueError):await self.b.api_post('/api/npc/open',self.obj)
  self.assertEqual(self.sent,[])
 def test_only_reviewed_reads_are_public_capabilities(self):
  self.assertEqual(POLICY[300]['choices'],{12:'read_only'})
  self.assertEqual(capabilities()['300'],{'open':True,'choices':[12]})
  self.assertTrue(menu_allowed(300,{'map':'113'}))
  self.assertFalse(menu_allowed(300,{'map':'116'}))

if __name__=='__main__':unittest.main()
