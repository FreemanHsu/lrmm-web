import _paths
import json,unittest
from pathlib import Path
from entry import map_entry,pet_entry,entity_entry,entity_motion,characters,npc_dialog

class EntryTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.packets=[bytes.fromhex(p['data'])for p in json.loads((_paths.ROOT/'tests/fixtures/entry-packets.json').read_text())]
 def test_real_player_snapshot_separates_map_from_entity_id(self):
  packet=next(p for p in self.packets if p[0]==0x66);s=map_entry(packet,123)
  self.assertEqual(s['map'],'057');self.assertEqual(s['player']['name'],'arlen1707')
  self.assertEqual(s['player']['cell'],[73,78]);self.assertEqual(s['player']['budget'],5)
  self.assertEqual(s['player']['level'],200);self.assertNotEqual(s['player']['entity_id'],57)
  self.assertEqual(s['clock']['received_ms'],123)
  self.assertEqual(s['player']['color'],8569);self.assertEqual(s['player']['appearance'],17)
  self.assertEqual(s['player']['free_points'],0)
  for n in range(len(packet)):
   with self.assertRaises((ValueError,IndexError)):map_entry(packet[:n],0)
 def test_entry_free_points_u16_is_independent_of_adjacent_fields(self):
  # Synthetic nonzero values distinguish the verified offset and byte order;
  # historical zero-valued packet alone cannot establish either.
  packet=bytearray(next(p for p in self.packets if p[0]==0x66))
  packet[7+79:7+81]=b'\x12\x34'
  packet[7+104:7+106]=b'\x56\x78'
  for value in (1,0x1234,65535):
   packet[7+97:7+99]=value.to_bytes(2,'little')
   player=map_entry(bytes(packet),0)['player']
   self.assertEqual(player['free_points'],value)
   self.assertEqual(player['nickname'],0x7856)
 def test_entry_experience_preserves_unsigned_64bit_precision(self):
  packet=bytearray(next(p for p in self.packets if p[0]==0x66))
  values=(2**53+17,2**53+3,2**64-1)
  for offset,value in zip((26,34,42),values):packet[7+offset:7+offset+8]=value.to_bytes(8,'little')
  player=map_entry(bytes(packet),0)['player']
  self.assertEqual([player[k]for k in ('experience','base_experience','next_experience')],[str(x)for x in values])
  self.assertEqual(player['budget'],5)
 def test_active_and_stored_pets_are_distinct(self):
  pets=[pet_entry(p)for p in self.packets if p[0]==0x67]
  self.assertEqual(len(pets),6)
  self.assertEqual([(p['storage'],p['slot'])for p in pets],[(0,0),(0,1),(0,2),(1,0),(1,1),(1,2)])
  self.assertEqual([p['resource']for p in pets[:3]],[1318,2035,2034])
  self.assertTrue(all(p['budget']==0 for p in pets[:3]))
 def test_five_real_npc_spawns(self):
  entities=[entity_entry(p)for p in self.packets if p[0]==0x6a]
  self.assertEqual(len(entities),5);self.assertTrue(all(e['kind']==5 for e in entities))
  self.assertEqual(entities[0]['cell'],[76,70]);self.assertEqual(len({e['key']for e in entities}),5)
 def test_character_list(self):
  data=bytes.fromhex('02010061726c656e313730370000c80079216324292300803a09000300260501f30702f207')
  c=characters(data)[0];self.assertEqual((c['slot'],c['name'],c['level']),(0,'arlen1707',200))
  self.assertEqual(len(c['pets']),3)
 def test_real_coast_monster_spawn_and_motion_share_identity(self):
  spawn=entity_entry(bytes.fromhex('6a8483822e0036a078000000000000874b874b03'))
  wire=bytes.fromhex('7870800236a0389f370dcf08');motion=entity_motion(wire)
  self.assertEqual(spawn['key'],'4:112');self.assertEqual(motion['key'],spawn['key'])
  self.assertEqual((spawn['resource'],spawn['level'],spawn['direction']),(372,120,4))
  self.assertEqual(motion['cell'],spawn['cell']);self.assertEqual(motion['target'],[56,159])
  self.assertEqual(motion['budget'],2)
  for n in range(len(wire)):
   with self.assertRaises(ValueError):entity_motion(wire[:n])
 def test_moving_spawn_layout_from_native_handler(self):
  # Constructed fixture, distinct from the observed 0x6a/0x78 samples.
  import struct
  wire=bytes([0x6c])+struct.pack('<HHB4BIH',4<<13|112,372<<5|2,0,54,160,56,159,147785861,120)+bytes(10)
  e=entity_entry(wire);self.assertEqual(e['key'],'4:112')
  self.assertEqual((e['cell'],e['target'],e['resource']),([54,160],[56,159],372))
  for n in range(21):
   with self.assertRaises(ValueError):entity_entry(wire[:n])
 def test_actual_snow_teleport_dialog(self):
  fixture=json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())
  packet=bytes.fromhex(fixture['dialog_packet']);d=npc_dialog(packet)
  self.assertEqual(d['npc'],32);self.assertEqual(d['options'][0],{'id':2,'text':'[布鲁迈雪地传送]','text_encoding_valid':True})
  for n in range(len(packet)):
   with self.assertRaises(ValueError):npc_dialog(packet[:n])
if __name__=='__main__':unittest.main()
