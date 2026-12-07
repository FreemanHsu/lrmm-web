"""Root production packet dispatch: observation generations, not permanent IDs."""
import _paths
import copy
import struct
import unittest
import test_gameplay

class EntityGeneration(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.host=test_gameplay.GameplaySession()
  await self.host.asyncSetUp()
  self.b=self.host.b
 async def asyncTearDown(self):
  await self.host.asyncTearDown()
 async def test_entries_replace_generation_but_motion_and_state_preserve_it(self):
  wire=bytes.fromhex('6a8483822e0036a078000000000000874b874b03')
  key='4:112'
  await self.b.on_packet(wire,100)
  self.assertEqual(self.b.world['entities'][key]['entry_generation'],1)
  await self.b.on_packet(bytes.fromhex('7870800236a0389f370dcf08'),101)
  self.assertEqual(self.b.world['entities'][key]['entry_generation'],1)
  await self.b.on_packet(bytes([0x6e])+struct.pack('<H',4<<13|112)+bytes([0,54,160])+bytes(5),102)
  self.assertEqual(self.b.world['entities'][key]['entry_generation'],1)
  await self.b.on_packet(bytes([0x6b])+wire[1:],103)
  self.assertEqual(self.b.world['entities'][key]['entry_generation'],2)
  await self.b.on_packet(bytes([0x6d])+struct.pack('<H',(4<<13)|(112<<3)),104)
  self.assertNotIn(key,self.b.world['entities'])
  await self.b.on_packet(wire,105)
  self.assertEqual(self.b.world['entities'][key]['entry_generation'],3)
  moving=bytes([0x6c])+struct.pack('<HHB4BIH',4<<13|112,372<<5|2,0,54,160,56,159,147785861,120)+bytes(10)
  await self.b.on_packet(moving,106)
  self.assertEqual(self.b.world['entities'][key]['entry_generation'],4)
  before=copy.deepcopy(self.b.world['entities'])
  with self.assertRaises(ValueError):await self.b.on_packet(wire[:10],107)
  self.assertEqual(self.b.world['entities'],before)
  self.assertEqual(self.b.world['entity_generation'],4)
