"""Entry completion integration from archived packets; never connects to a server."""
import _paths
import asyncio,json,unittest
import standalone
import test_standalone

class PetEntrySession(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_standalone.SessionTests.asyncSetUp(self)
  self.b.world=None;self.b.loaded=False;self.b.ready=False
  self.b.client.characters=[];self.b.client.character.update(pets=[])
  self.b.set_phase('entering')
  f=json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())
  self.packets=[bytes.fromhex(x) for x in f['entry_packets']]
 async def asyncTearDown(self):await test_standalone.SessionTests.asyncTearDown(self)
 async def test_real_packet_order_snapshot_before_full_ready_and_new_epoch_reset(self):
  for packet in self.packets:
   await self.b.on_packet(packet,100)
   if packet[0] in (0x66,0x67):self.assertFalse(self.b.world['pets_snapshot_complete'])
   else:self.assertTrue(self.b.world['pets_snapshot_complete'])
   if packet[0]!=0xce:self.assertFalse(self.b.ready);self.assertEqual(self.sent,[])
  self.assertTrue(self.b.ready);self.assertEqual(self.sent,[b'\x69'])
  self.assertEqual(len(self.b.world['pets']),6)
  self.b.set_phase('reconnecting');self.assertFalse(self.b.world['pets_snapshot_complete'])
  await self.b.on_packet(self.packets[0],200)
  self.assertFalse(self.b.world['pets_snapshot_complete']);self.assertFalse(self.b.pet_snapshot.complete)
 async def test_zero_pets_and_malformed_inventory_cannot_complete(self):
  await self.b.on_packet(self.packets[0],100)
  inv=next(x for x in self.packets if x[0]==0x68)
  with self.assertRaises(ValueError):await self.b.on_packet(inv[:-1],101)
  self.assertFalse(self.b.world['pets_snapshot_complete'])
  await self.b.on_packet(inv,102)
  self.assertTrue(self.b.world['pets_snapshot_complete']);self.assertEqual(self.b.world['pets'],{})
  self.assertFalse(self.b.ready);self.assertEqual(self.sent,[])
 async def test_conflicting_initial_record_rejected_before_replacing_authoritative_pet(self):
  await self.b.on_packet(self.packets[0],100)
  pet=next(x for x in self.packets if x[0]==0x67)
  await self.b.on_packet(pet,101);before=dict(self.b.world['pets'])
  changed=bytearray(pet);changed[-1]^=1
  with self.assertRaises(ValueError):await self.b.on_packet(changed,102)
  self.assertEqual(self.b.world['pets'],before);self.assertFalse(self.b.world['pets_snapshot_complete'])
 async def test_pre_entry_inventory_does_not_satisfy_new_epoch_barrier(self):
  await self.b.on_packet(b'\x68\0\0',99)
  for packet in self.packets:
   if packet[0] not in (0x67,0x68):await self.b.on_packet(packet,100)
  self.assertFalse(self.b.ready);self.assertFalse(self.b.world['pets_snapshot_complete']);self.assertEqual(self.sent,[])
  await self.b.on_packet(next(p for p in self.packets if p[0]==0x68),101)
  self.assertTrue(self.b.ready);self.assertEqual(self.sent,[b'\x69'])
 async def test_recalled_roster_actual059_does_not_wait_for_manager_active_slot(self):
  fixture=json.loads((_paths.ROOT/'tests/fixtures/recalled-pets-entry-059.json').read_text())
  folder=standalone.WEB/'maps/059';folder.mkdir(parents=True)
  (folder/'world.json').write_bytes((standalone.WEB/'maps/111/world.json').read_bytes())
  self.b.client.character['pets']=[{'slot':slot} for slot in fixture['old_manager_active_slots']]
  for packet in fixture['entry_packets']:await self.b.on_packet(bytes.fromhex(packet),100)
  self.assertTrue(self.b.ready);self.assertEqual(self.sent,[b'\x69'])
  self.assertEqual(self.b.world['map'],'059');self.assertEqual(set(self.b.latest),{0})
  records=self.b.owner_pets.snapshot()['records']
  self.assertEqual(len(records),fixture['expected_pocket_count'])
  self.assertTrue(all(r['projection']['view']['storage']==1 for r in records.values()))
  await self.b.on_packet(bytes.fromhex(fixture['entry_packets'][-1]),101)
  self.assertEqual(self.sent,[b'\x69'])
 async def test_current_active_roster_requires_matching_motion_even_when_manager_empty(self):
  for packet in self.packets[:-1]:await self.b.on_packet(packet,100)
  self.assertEqual(self.b.client.character['pets'],[])
  motion=self.b.latest.pop(1)
  await self.b.on_packet(self.packets[-1],101)
  self.assertFalse(self.b.ready);self.assertEqual(self.sent,[])
  self.b.latest[1]=dict(motion,generation=motion['generation']+100)
  await self.b.on_packet(self.packets[-1],102)
  self.assertFalse(self.b.ready);self.assertEqual(self.sent,[])
  self.b.latest[1]=motion
  await self.b.on_packet(self.packets[-1],103)
  self.assertTrue(self.b.ready);self.assertEqual(self.sent,[b'\x69'])
 async def test_motion_change_while_waiting_for_write_lock_blocks_ack(self):
  for packet in self.packets[:-1]:await self.b.on_packet(packet,100)
  original=self.b.client.send_guarded
  async def changed(payload,guard):
   self.b.latest.pop(1)
   await original(payload,guard)
  self.b.client.send_guarded=changed
  with self.assertRaises(standalone.ProtocolError):await self.b.on_packet(self.packets[-1],101)
  self.assertFalse(self.b.ready);self.assertFalse(self.b.loaded);self.assertEqual(self.sent,[])
 async def test_owner_context_change_while_waiting_for_write_lock_blocks_ack(self):
  for packet in self.packets[:-1]:await self.b.on_packet(packet,100)
  original=self.b.client.send_guarded
  async def changed(payload,guard):
   self.b.invalidate_owner_pet_context()
   await original(payload,guard)
  self.b.client.send_guarded=changed
  with self.assertRaises(standalone.ProtocolError):await self.b.on_packet(self.packets[-1],101)
  self.assertFalse(self.b.ready);self.assertFalse(self.b.loaded);self.assertEqual(self.sent,[])

if __name__=='__main__':unittest.main()
