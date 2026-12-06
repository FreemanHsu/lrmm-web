import _paths
import struct,unittest
import test_gameplay
from navigation_blocks import apply_npc_block

class NpcPlacementTests(unittest.TestCase):
 def test_known_failed_target_overlap_and_clipped_edges(self):
  raw=bytes(256*256);flags=bytearray(raw)
  apply_npc_block(flags,256,256,[133,89])
  self.assertEqual(flags[132*256+88],7)
  self.assertEqual(flags[133*256+87],0)
  self.assertEqual(sum(bool(x) for x in flags),9)
  apply_npc_block(flags,256,256,[133,89])
  self.assertEqual(sum(bool(x) for x in flags),9)
  apply_npc_block(flags,256,256,[134,89])
  self.assertEqual(sum(bool(x) for x in flags),12)
  for cell in ([0,0],[255,255]):apply_npc_block(flags,256,256,cell)
  self.assertEqual(sum(bool(x) for x in flags),20)
  self.assertFalse(any(raw))

class NpcPlacementSession(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_gameplay.GameplaySession.asyncSetUp(self)
  self.b.world['map']='111'
 async def asyncTearDown(self):await test_gameplay.GameplaySession.asyncTearDown(self)
 async def test_visibility_removal_keeps_blocking_and_rejects_without_wire_send(self):
  packet=struct.pack('<BHHB2BH',0x6a,(5<<13)|(3<<3),281<<5,0,13,12,1)+bytes(5)
  for _ in range(2):await self.b.on_packet(packet,100)
  self.assertEqual(self.b.world['npc_block_centers'],[[13,12]])
  self.assertEqual(len([e for e in self.b.events if e['type']=='npc_blocks']),1)
  await self.b.on_packet(b'\x6d'+struct.pack('<H',(5<<13)|(3<<3)),101)
  self.assertEqual(self.b.world['npc_block_centers'],[[13,12]])
  with self.assertRaisesRegex(ValueError,'不可通行'):await self.b.send_move([[12,11]]*4)
  self.assertEqual(self.sent,[])
  self.b.begin_transition(102)
  self.assertIsNone(self.b.world);self.assertFalse(self.b.loaded)

if __name__=='__main__':unittest.main()
