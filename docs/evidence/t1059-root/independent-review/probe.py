import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, '/Users/jun/Repos/lrmm-web/tests/unit')
import asyncio, unittest, struct
from test_npc300_guidance_standalone import NPC300StandaloneTests
from test_npc300_guidance_session import dialog
from test_npc300_guidance import update

class Probe(NPC300StandaloneTests):
    async def test_raw_same_resource_replacement(self):
        await self.read(1, 'open')
        self.assertIsNotNone(self.b.npc300_guidance_view()['candidate'])
        x,y=self.b.world['entities']['5:3']['cell']
        raw=struct.pack('<BHHBBB',0x6b,(5<<13)|(3<<3),300<<5,0,x,y)+bytes(8)
        await self.b.on_packet(raw,202)
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.assertEqual(len(self.frames),1)
    async def test_raw_removal_after_closed_a7(self):
        await self.b.on_packet(update(165,1),200)
        await self.read(1,'open'); obj=await self.write()
        await self.b.api_post('/api/npc/close',dict(epoch=self.b.epoch,request_id=obj['request_id']))
        await self.b.on_packet(dialog('pass'),202)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'],'pending')
        await self.b.on_packet(struct.pack('<BH',0x6d,(5<<13)|(3<<3)),203)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'],'unconfirmed')
        self.assertTrue(self.aborted); self.assertEqual(len(self.frames),2)
    async def test_a7_first_two42_with_close_between(self):
        await self.b.on_packet(update(165,1),199); await self.b.on_packet(update(167,1),200)
        await self.read(1,'open'); obj=await self.write()
        await self.b.on_packet(dialog('pass'),202)
        await self.b.api_post('/api/npc/close',dict(epoch=self.b.epoch,request_id=obj['request_id']))
        await self.b.on_packet(update(167,2),203)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'],'pending')
        await self.b.on_packet(update(165,2),204)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'],'confirmed')
        self.assertFalse(self.aborted);self.assertEqual(len(self.frames),2)
    async def test_two42_first_a7_last(self):
        await self.b.on_packet(update(165,1),199); await self.b.on_packet(update(167,1),200)
        await self.read(1,'open'); await self.write()
        await self.b.on_packet(update(165,2),202);await self.b.on_packet(update(167,2),203)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'],'pending')
        await self.b.on_packet(dialog('pass'),204)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'],'confirmed')
        self.assertFalse(self.aborted);self.assertEqual(len(self.frames),2)
    async def test_phase_revokes_pending_and_late_a7_42(self):
        await self.read(1,'open');await self.write()
        self.b.set_phase('reconnecting')
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'],'unconfirmed')
        self.assertIsNone(self.b.npc300_guidance_pending)
        await self.b.on_packet(dialog('no_pass'),203);await self.b.on_packet(update(165,1),204)
        self.assertEqual(self.b.npc300_guidance_view()['operation']['status'],'unconfirmed')
        self.assertEqual(len(self.frames),2)
    async def test_terminal_watch_after_generic_read(self):
        await self.read(1,'open');await self.write();await self.b.on_packet(dialog('no_pass'),202)
        original=self.b.npc300_guidance_view()['operation']
        await self.read(12,'read12')
        self.assertIsNotNone(self.b.npc300_guidance_view()['candidate'])
        await self.b.on_packet(update(165,1),204)
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.npc300_guidance_view()['operation'],original)
        self.assertEqual(len(self.frames),3)

if __name__=='__main__':
    names=[x for x in Probe.__dict__ if x.startswith('test_')]
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Probe(x) for x in names))
    sys.exit(not result.wasSuccessful())
