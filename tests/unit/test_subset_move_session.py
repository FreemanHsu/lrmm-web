"""T1032 original73/74 sequence through actual Connection; no sockets/account."""
import _paths
import asyncio
import unittest
from types import SimpleNamespace
from client import Connection, GameClient
from protocol import crypt
import test_selected_move_session as fixture

class SubsetMoveSessionTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await fixture.SelectedMoveSessionTests.asyncSetUp(self)
  self.frames=[];self.hook=None
  def abort():self.aborted=True
  async def drain():
   if self.hook:await self.hook()
  writer=SimpleNamespace(write=self.frames.append,drain=drain,transport=SimpleNamespace(abort=abort))
  self.zone=Connection(None,writer,0,'zone',lambda *a:None)
  self.b.client.zone=self.zone;self.b.client._closed=False
  client=self.b.client;client.send_guarded=lambda *a:GameClient.send_guarded(client,*a)
  # Fixture installed roster before replacing its synthetic zone. Bind the
  # same fixture entry to the actual Connection; production never swaps it.
  self.b.owner_pet_context=(self.b.epoch,client,self.b.world,self.zone,self.b.entry_generation)
  self.b.owner_motion_context=self.b.owner_pet_context
  self.b.owner_motion_commands.reset(self.b.epoch,self.b.entry_generation,[10,10])
 asyncTearDown=fixture.SelectedMoveSessionTests.asyncTearDown
 def payloads(self):return [crypt(f[3:],f[2],self.zone.mix)[4:]for f in self.frames]
 def obj(self,slots=(0,3),target=(14,14)):
  return dict(epoch=self.b.epoch,actors=[dict(slot=s,generation=self.b.latest[s]['generation'],target=list(target))for s in slots])
 async def move(self,**kw):return await self.b.api_post('/api/move-members',self.obj(**kw))
 async def report(self,slot,target=(14,14)):
  await self.b.authoritative_update(dict(slot=slot,cell=[10,10],target=list(target),budget=5,deadline=100),100)
 async def test_original_sequence_pending_and_exact_actor_stops(self):
  result=await self.move();self.assertEqual(self.payloads(),[b'\x73\x0e\x0e',b'\x74\x02\x0e\x0e'])
  self.assertEqual(result['written_slots'],[0,3]);self.assertFalse(result['atomic']);self.assertEqual(self.b.pending['slots'],[0,3]);self.assertFalse(self.b.pending['sending'])
  self.assertEqual([e['actor']for e in self.b.events if e['type']=='attack_stopped'],[3,2])
  await self.report(0);self.assertIsNotNone(self.b.pending);await self.report(3);self.assertIsNone(self.b.pending)
 async def test_pets_only_single_ticket_and_no_owner_proof(self):
  before=self.b.owner_motion_commands.sequence;await self.move(slots=(1,3))
  self.assertEqual(self.b.owner_motion_commands.sequence,before+1);self.assertEqual([p[:2]for p in self.payloads()],[b'\x74\x00',b'\x74\x02'])
  self.assertEqual(self.b.owner_motion_commands.command['kind'],'pet_move');self.assertIsNone(self.b.owner_motion_commands.command['target'])
 async def test_early_report_cannot_ack_unwritten_member_or_release_sending(self):
  async def hook():
   if len(self.frames)==1:
    await self.report(0);self.assertIsNotNone(self.b.pending);self.assertTrue(self.b.pending['sending'])
    await self.report(3);self.assertEqual(self.b.pending['slots'],[0]);self.assertEqual(self.b.pending['received'],[0])
    # An unrelated later target means the eventual74 still needs its own report.
    await self.report(3,(15,15))
  self.hook=hook;await self.move();self.assertEqual(self.b.pending['slots'],[0,3]);self.assertEqual(self.b.pending['received'],[0]);await self.report(3);self.assertIsNone(self.b.pending)
 async def test_all_acks_during_drains_hold_until_last_write_completes(self):
  async def hook():
   await self.report(0 if len(self.frames)==1 else 3)
   self.assertTrue(self.b.pending['sending'])
  self.hook=hook;await self.move();self.assertIsNone(self.b.pending)
 async def test_unchanged_targets_still_hold_batch_during_drain(self):
  async def hook():self.assertIsNotNone(self.b.pending);self.assertTrue(self.b.pending['sending']);self.assertEqual(self.b.pending['slots'],[])
  self.hook=hook;await self.move(target=(10,10));self.assertIsNone(self.b.pending);self.assertEqual(len(self.frames),2)
 async def test_second_drain_failure_reports_partial_unknown_and_aborts_owned(self):
  async def hook():
   if len(self.frames)==2:raise OSError('test drain')
  self.hook=hook
  with self.assertRaisesRegex(ValueError,'部分发送'):await self.move()
  self.assertEqual(len(self.frames),2);self.assertTrue(self.aborted);self.assertEqual(self.b.phase,'reconnecting');self.assertFalse(self.b.owner_motion_commands.view(self.b.latest.get(0))['confirmed'])
  event=next(e for e in self.b.events if e['type']=='members_move_unconfirmed');self.assertEqual(event['written_slots'],[0]);self.assertEqual(event['attempted_slots'],[0,3])
 async def test_first_drain_death_invalidates_whole_batch_before_pet_write(self):
  async def hook():self.b.world['pets']['0:2']['hp']=0
  self.hook=hook
  with self.assertRaisesRegex(ValueError,'部分发送'):await self.move()
  self.assertEqual(len(self.frames),1);self.assertTrue(self.aborted)
 async def test_waiting_socket_lock_rechecks_all_members(self):
  await self.zone.lock.acquire();task=asyncio.create_task(self.move())
  try:
   for _ in range(30):
    if self.b.pending:break
    await asyncio.sleep(0)
   self.b.world['pets']['0:2']['hp']=0
  finally:self.zone.lock.release()
  with self.assertRaises(ValueError):await task
  self.assertEqual(self.frames,[])
 async def test_new_entry_failure_cannot_abort_or_clear_replacement(self):
  replacement=object()
  async def hook():
   self.b.epoch+=1;self.b.entry_generation+=1;self.b.pending=replacement
  self.hook=hook
  with self.assertRaises(ValueError):await self.move()
  self.assertFalse(self.aborted);self.assertIs(self.b.pending,replacement);self.assertEqual(self.b.phase,'online');self.assertEqual(len(self.frames),1)
 async def test_owner_and_pet_collision_channels_checked_before_any_write(self):
  flags=bytearray(self.b.flags);flags[14*self.b.height+14]=2;self.b.flags=bytes(flags)
  with self.assertRaises(ValueError):await self.move()
  self.assertEqual(self.frames,[]);self.assertIsNone(self.b.pending)
 async def test_exact_http_shape_and_no_single_none_fallback(self):
  obj=self.obj()
  for bad in (obj|dict(epoch=True),obj|dict(extra=1),obj|dict(actors=[]),obj|dict(actors=obj['actors'][:1]),obj|dict(actors=obj['actors'][::-1])):
   with self.subTest(bad=bad),self.assertRaises(ValueError):await self.b.api_post('/api/move-members',bad)
  self.assertEqual(self.frames,[]);self.assertIsNone(self.b.pending)
if __name__=='__main__':unittest.main()
