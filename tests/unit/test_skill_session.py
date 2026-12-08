"""Historical entry sections, synthetic failures; no network or skill sends."""
import _paths
import base64,copy,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import bridge,standalone

class SkillSessionTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  root=Path(self.temp.name).resolve()
  for module,name in ((bridge,'RUNTIME'),(standalone,'RUNTIME'),(standalone,'WEB')):
   p=patch.object(module,name,root);p.start();self.addCleanup(p.stop)
  self.b=standalone.StandaloneBridge();self.b.epoch=7;self.sent=[];self.aborts=0
  async def send(body):self.sent.append(body)
  def abort():self.aborts+=1
  self.b.client=SimpleNamespace(characters=[],character={'pets':[]},send=send,zone=SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=abort))))
  async def send_guarded(body,guard):
   if not guard():raise standalone.ProtocolError('Stale synthetic entry')
   await self.b.client.send(body)
  self.b.client.send_guarded=send_guarded
  fixture=json.loads((_paths.ROOT/'tests/fixtures/entry-packets.json').read_text())
  self.frames=[bytes.fromhex(r['data']) for r in fixture]
  self.list=next(b for b in self.frames if b[0]==0x4a)
  self.points=next(b for b in self.frames if b[0]==0x46)
  self.entry=next(b for b in self.frames if b[0]==0x66)
  await self.b.on_packet(self.entry,100)
  mapid=self.b.world['map'];path=root/('world.json' if mapid=='057' else f'maps/{mapid}/world.json')
  path.parent.mkdir(parents=True,exist_ok=True)
  path.write_text(json.dumps({'flags_b64':base64.b64encode(bytes(4)).decode(),'width':2,'height':2}))

 async def remaining(self):
  for op in (0x67,0x68,0x44,0xce):
   for frame in self.frames:
    if frame[0]==op:await self.b.on_packet(frame,101)

 async def test_complete_entry_needs_both_valid_sections_and_never_exposes_tail(self):
  await self.remaining();await self.b.on_packet(self.list,102)
  self.assertFalse(self.b.ready);self.assertFalse(self.b.world['skills_snapshot_complete']);self.assertEqual(self.sent,[])
  await self.b.on_packet(self.points,103)
  self.assertTrue(self.b.ready);self.assertEqual(self.sent,[b'\x69'])
  self.assertEqual((len(self.b.world['skills']),self.b.world['skill_points']),(18,90))
  for row in self.b.world['skills']:self.assertEqual(set(row),{'skill','level','allocated_sp'})
  self.assertNotIn('0x4a',self.b.world['initial_sections'])
  self.assertNotIn('06180618',json.dumps(self.b.world['skills']))
  event=next(e for e in reversed(self.b.events) if e['type']=='skills_state')
  self.assertTrue(event['complete']);self.b.world['skills'][0]['level']=0
  self.assertEqual(event['skills'][0]['level'],7)

 async def test_points_first_and_empty_confirmed_list_are_valid(self):
  await self.remaining();await self.b.on_packet(self.points,102)
  self.assertFalse(self.b.ready)
  await self.b.on_packet(b'\x4a\x00',103)
  self.assertEqual(self.b.world['skills'],[]);self.assertTrue(self.b.world['skills_snapshot_complete']);self.assertTrue(self.b.ready)

 async def test_malformed_section_never_counts_or_partially_changes(self):
  await self.remaining()
  for frame in (self.list[:-1],self.points+b'\x00'):
   before=copy.deepcopy(self.b.world)
   with self.assertRaises(ValueError):await self.b.on_packet(frame,102)
   self.assertEqual(self.b.world,before);self.assertNotIn(frame[0],self.b.seen)
   self.assertFalse(self.b.ready);self.assertEqual(self.sent,[])

 async def test_learning_49_appends_current_complete_list_without_sp_guess_or_raw_tail(self):
  await self.remaining();await self.b.on_packet(self.list,102);await self.b.on_packet(self.points,103)
  before=copy.deepcopy(self.b.world['skills']);self.sent.clear();self.b.capture_packets=True
  await self.b.on_packet(bytes.fromhex('4909000000deadbeef'),104)
  self.assertEqual(self.b.world['skills'],before+[dict(skill=9,level=0,allocated_sp=0)])
  self.assertEqual(self.b.world['skill_points'],90);self.assertTrue(self.b.ready)
  self.assertEqual(self.sent,[]);self.assertEqual(self.aborts,0)
  capture=(standalone.RUNTIME/'transition-packets.ndjson').read_text()
  self.assertNotIn('deadbeef',capture)
  self.assertEqual([json.loads(line) for line in capture.splitlines()],
   [dict(epoch=7,received_ms=104,data='490900000000000000',redactions=[dict(offset=5,length=4,
    reason='server_bytes_without_initialization_guarantee')])])
  event=next(e for e in reversed(self.b.events) if e['type']=='skills_state')
  self.assertEqual(event['skills'][-1],dict(skill=9,level=0,allocated_sp=0))
  self.assertIsNone(self.b.skill_allocation_operation_view())
  await self.b.on_packet(bytes.fromhex('490900000000000000'),105)
  self.assertFalse(self.b.ready);self.assertFalse(self.b.world['skills_snapshot_complete']);self.assertEqual(self.aborts,1)

 async def test_learning_49_before_complete_entry_cannot_create_usable_skills(self):
  await self.b.on_packet(bytes.fromhex('4901000000deadbeef'),102)
  self.assertFalse(self.b.ready);self.assertFalse(self.b.world['skills_snapshot_complete']);self.assertEqual(self.aborts,1)
  await self.b.on_packet(self.list,103)
  self.assertFalse(self.b.world['skills_snapshot_complete']);self.assertEqual(self.sent,[])

 async def test_unparsed_skill_changes_invalidate_and_resync_without_sends(self):
  for op in (0x47,0x49):
   await self.b.on_packet(self.entry,101)
   await self.b.on_packet(self.list,102);await self.b.on_packet(self.points,103)
   self.assertTrue(self.b.world['skills_snapshot_complete'])
   await self.b.on_packet(bytes([op]),104)
   self.assertEqual(self.b.world['skills'],[]);self.assertIsNone(self.b.world['skill_points'])
   self.assertFalse(self.b.world['skills_snapshot_complete']);self.assertEqual(self.b.phase,'reconnecting')
   await self.b.on_packet(self.list,105);await self.b.on_packet(self.points,106)
   self.assertFalse(self.b.world['skills_snapshot_complete']);self.assertEqual(self.b.world['skills'],[])
   self.assertFalse({0x4a,0x46}&self.b.seen)
  self.assertEqual(self.aborts,2);self.assertEqual(self.sent,[])

 async def test_new_entry_and_non_online_phase_invalidate_previous_skills(self):
  await self.b.on_packet(self.list,102);await self.b.on_packet(self.points,103)
  self.b.set_phase('reconnecting');self.assertFalse(self.b.world['skills_snapshot_complete'])
  await self.b.on_packet(self.points,103);await self.b.on_packet(self.list,103)
  self.assertFalse(self.b.world['skills_snapshot_complete'])
  await self.b.on_packet(self.entry,104)
  self.assertEqual(self.b.world['skills'],[]);self.assertIsNone(self.b.world['skill_points'])
  self.assertFalse(self.b.world['skills_snapshot_complete']);self.assertEqual(self.b.epoch,8)
  await self.b.on_packet(self.points,105);self.assertFalse(self.b.world['skills_snapshot_complete'])

 async def test_no_world_sections_cannot_be_inherited_by_new_entry(self):
  self.b.begin_transition(101)
  await self.b.on_packet(self.list,102);await self.b.on_packet(self.points,103)
  await self.b.on_packet(self.entry,104)
  self.assertFalse(self.b.world['skills_snapshot_complete']);self.assertEqual(self.b.seen,{0x66})

if __name__=='__main__':unittest.main()
