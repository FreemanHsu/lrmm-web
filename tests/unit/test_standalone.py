import _paths
"""Session regressions without network access or credentials."""
import asyncio,tempfile,unittest,json,struct,base64
from unittest.mock import patch
import standalone,bridge
from pathlib import Path
from types import SimpleNamespace
from standalone import StandaloneBridge

class SessionTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  runtime=Path(self.tmp.name).resolve()/'runtime';runtime.mkdir()
  self.runtime_patch=patch.object(standalone,'RUNTIME',runtime);self.runtime_patch.start()
  self.bridge_runtime_patch=patch.object(bridge,'RUNTIME',runtime);self.bridge_runtime_patch.start()
  # This test exercises entry/reset ordering, not map parsing. Use a bounded synthetic map.
  web=Path(self.tmp.name)/'web';folder=web/'maps/111';folder.mkdir(parents=True)
  (folder/'world.json').write_text(json.dumps({'width':256,'height':256,'flags_b64':base64.b64encode(bytes(65536)).decode()}))
  self.web_patch=patch.object(standalone,'WEB',web);self.web_patch.start()
  self.b=StandaloneBridge();self.b.log=Path(self.tmp.name)/'events'
  self.b.ready=True;self.b.phase='online';self.b.epoch=1
  self.b.world={'player':{'budget':5},'combat':{'target':None,'events':[]}};self.b.width=self.b.height=100;self.b.flags=bytes(10000)
  self.b.latest={s:{'slot':s,'cell':[10,10],'target':[10,10],'budget':5}for s in range(4)}
  self.sent=[];self.aborted=False
  async def send(payload):self.sent.append(payload)
  def abort():self.aborted=True
  self.b.client=SimpleNamespace(character=dict(slot=0,name='arlen1707',type=0,pets=[]),send=send,zone=SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=abort))))
  # This fixture builds its initial world directly, including the selected owner.
  self.b.advance_starter_reward_epoch();self.b.reset_starter_reward_entry()
  async def send_guarded(payload,guard):
   if not guard():raise standalone.ProtocolError('Stale synthetic send')
   await self.b.client.send(payload)
  self.b.client.send_guarded=send_guarded
 async def asyncTearDown(self):
  for task in self.b.tasks:task.cancel()
  await asyncio.gather(*self.b.tasks,return_exceptions=True);self.web_patch.stop();self.runtime_patch.stop();self.bridge_runtime_patch.stop();self.tmp.cleanup()
 async def test_declined_account_stops_before_reconnect(self):
  attempts=[]
  class Declined:
   def __init__(self,packet,phase,trace):
    self.characters=[];self.zone=None
   async def connect(self):
    attempts.append('connect')
    raise standalone.AccountRejected('private failure detail')
   async def close(self):attempts.append('close')
  self.b.desired=True
  with patch.object(standalone,'GameClient',Declined):
   await asyncio.wait_for(self.b.run_session(),1)
  self.assertEqual(attempts,['connect','close'])
  self.assertFalse(self.b.desired)
  self.assertEqual(self.b.phase,'failed')
  self.assertIn('account_rejected',self.b.log.read_text())
  self.assertNotIn('private failure detail',self.b.log.read_text())
 async def test_opt_in_journal_preserves_owner_and_pet_movement_without_auth_packets(self):
  # Synthetic non-auth movement bodies; the actual parser remains unchanged.
  self.b.world=None
  owner=bytes((0x75,10,11,12,13))+struct.pack('<I',12345)
  pet=bytes((0x76,3,14,15,16,17))+struct.pack('<I',12346)
  journal=standalone.RUNTIME/'transition-packets.ndjson'
  await self.b.on_packet(owner,100)
  self.assertFalse(journal.exists())
  self.b.capture_packets=True
  await self.b.on_packet(owner,101)
  await self.b.on_packet(pet,102)
  await self.b.on_packet(b'\x02synthetic-auth-negative',103)
  self.b.capture_packets=False
  await self.b.on_packet(owner,104)
  rows=[json.loads(line) for line in journal.read_text().splitlines()]
  self.assertEqual(rows,[dict(epoch=1,received_ms=101,data=owner.hex()),dict(epoch=1,received_ms=102,data=pet.hex())])

 async def test_unchanged_pet_target_needs_no_ack(self):
  targets=[[14,14],[13,13],[10,10],[11,11]]
  await self.b.send_move(targets)
  self.assertEqual(self.b.pending['slots'],[0,1,3])
  for s in [0,3,1]:
   await self.b.authoritative_update({'slot':s,'cell':[10,10],'target':targets[s],'budget':None if s==0 else 5,'deadline':1000},100)
  self.assertIsNone(self.b.pending);self.assertEqual(len(self.sent),1)
 async def test_fault_freezes_and_old_delayed_update_is_discarded(self):
  self.b.delay_ms=10
  await self.b.authoritative_update({'slot':0,'cell':[10,10],'target':[11,11],'budget':None,'deadline':1000},100)
  result=await self.b.api_post('/api/fault',{'outage_ms':0})
  self.assertTrue(result['dropped'] and self.aborted);self.assertFalse(self.b.ready)
  with self.assertRaises(ValueError):await self.b.send_move([[11,11]]*4)
  self.b.epoch=2;self.b.ready=True
  await asyncio.sleep(.03)
  self.assertEqual(self.b.dropped_old_updates,1)
  self.assertFalse(any(e['type']=='update'for e in self.b.events))
 async def test_real_map_transfer_resets_every_entry_section(self):
  fixture=json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())
  self.b.world.update(map='057',entities={'5:32':{'resource':283}})
  self.b.loaded=True;self.b.seen={0x66,0x68,0x4a,0x46,0x44,0xce}
  self.b.client.characters=[];self.b.client.character={'pets':[{'slot':s}for s in range(3)]}
  self.b.delay_ms=10
  await self.b.authoritative_update({'slot':0,'cell':[10,10],'target':[11,11],'budget':None,'deadline':1000},100)
  await self.b.on_packet(bytes.fromhex(fixture['leave']),200)
  self.assertFalse(self.b.ready);self.assertIsNone(self.b.world);self.assertEqual(self.b.latest,{})
  self.assertEqual(self.b.seen,set());self.assertEqual(self.b.epoch,2)
  with self.assertRaises(ValueError):await self.b.api_post('/api/move',{'epoch':1,'targets':[[11,11]]*4})
  packets=[bytes.fromhex(p)for p in fixture['entry_packets']]
  for p in packets[:-1]:
   await self.b.on_packet(p,300);self.assertFalse(self.b.ready,'Previous entry sections cannot satisfy this entry')
  await self.b.on_packet(packets[-1],300)
  self.assertTrue(self.b.ready);self.assertEqual(self.b.world['map'],'111')
  self.assertEqual(self.b.world['player']['cell'],fixture['expected_cell'])
  self.assertEqual(self.b.world['entities'],{});self.assertEqual(len(self.b.latest),4)
  self.assertEqual(len(self.b.world['pets']),6);self.assertEqual(self.sent,[b'\x69'])
  await asyncio.sleep(.03);self.assertEqual(self.b.dropped_old_updates,1)
 async def test_visibility_removal_uses_npc_packed_identity(self):
  self.b.world['entities']={'5:32':{'resource':283},'5:1':{'resource':25}}
  await self.b.on_packet(b'\x6d'+struct.pack('<H',(5<<13)|(32<<3)),100)
  self.assertEqual(list(self.b.world['entities']),['5:1'])

if __name__=='__main__':unittest.main()
