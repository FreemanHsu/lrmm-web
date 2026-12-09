import asyncio, hashlib, json, sys, unittest, uuid
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=['/Users/jun/Repos/lrmm-web/tests/unit','/Users/jun/Repos/lrmm-web/gateway','/Users/jun/.codex/worktrees/t1042/lrmm-web/gateway']
import test_pet_summon_session as fixture
from bridge import Bridge
from quest_handoff import HANDOFF_TEXT
from test_quest_action_session import dialog
from pet_summon_session import SAFE_INTEGER
SOURCES=['gateway/quest_handoff_session.py','gateway/standalone.py','tests/unit/test_quest_handoff_session.py']
ROOT=Path('/Users/jun/Repos/lrmm-web')
fingerprints={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES}
class Probe(unittest.IsolatedAsyncioTestCase):
 async def setup(self):
  await fixture.PetSummonSessionTests.asyncSetUp(self)
  b=self.b;b.task=Bridge.task.__get__(b);b.advance_quest_handoff_epoch();b.world['map']='017'
  b.world['entities']['5:3']={'key':'5:3','kind':5,'id':3,'resource':251,'cell':list(b.latest[0]['cell'])}
  await b.on_packet(bytes.fromhex('430100020002'),200)
  self.assertTrue(b.quest_handoff_view()['available'],b.quest_handoff_view()['reason'])
 async def close(self):await fixture.PetSummonSessionTests.asyncTearDown(self)
 def request(self):return self.b.quest_handoff_view()['candidates'][0]|{'request_id':str(uuid.uuid4())}
async def main():
 results=[]
 p=Probe();await p.setup()
 try:
  b=p.b;r=await b.api_post('/api/quests/tree-handoff',p.request());assert r['status']=='pending';assert len(p.frames)==1
  await b.on_packet(dialog(HANDOFF_TEXT),201);view=b.quest_handoff_view()
  assert view['operations'][0]['status']=='reply_observed';assert b.dialog_session.dialog is None
  results.append({'name':'actual_mro_and_a7_route','status':'passed','frames':len(p.frames)})
 finally:await p.close()
 p=Probe();await p.setup()
 try:
  b=p.b;b._handoff_revision=SAFE_INTEGER;b.world['player']['gold']+=1
  views=[b.quest_handoff_view() for _ in range(3)]
  assert not any(v['available'] for v in views)
  results.append({'name':'revision_exhaustion','status':'passed','available':[v['available'] for v in views]})
 finally:await p.close()
 p=Probe();await p.setup()
 try:
  b=p.b;request=p.request();original=b._handoff_journal._store.write;writes=0
  def fail_second(data):
   nonlocal writes
   writes+=1
   if writes==2:raise OSError('injected real-store terminal failure')
   return original(data)
  with patch.object(b.dialog_session,'request',side_effect=ValueError('injected reservation collision')),patch.object(b._handoff_journal._store,'write',side_effect=fail_second):
   try:await b.quest_handoff_action(request)
   except (ValueError,OSError) as e:err=type(e).__name__
  view=b.quest_handoff_view();row=view['operations'][0]
  assert b._handoff_journal.faulted
  assert view['storage_fault'] and not view['available']
  assert row['status']=='unconfirmed' and row['delivery']=='not_sent' and not row['may_have_sent']
  assert b.dialog_session.pending is None and len(p.frames)==0
  results.append({'name':'real_store_reservation_finish_failure','status':'passed','error':err,'record':{k:row[k] for k in ['status','delivery','storage_fault','may_have_sent']},'blocks_actions':view['blocks_actions'],'frames':len(p.frames)})
 finally:await p.close()
 gates=['check_pet_synthesis_idle','check_hero_revival_idle','check_return_scroll_idle','check_pet_target_idle','check_pet_positive_idle','check_pet_summon_idle','check_pet_revive_idle','check_starter_reward_idle','check_storage_idle']
 for method in gates:
  p=Probe();await p.setup()
  try:
   b=p.b;request=p.request();original=b.client.send_guarded
   async def send(body,guard):
    with patch.object(b,method,side_effect=ValueError('injected competing owner')):
     return await original(body,guard)
   b.client.send_guarded=send;r=await b.quest_handoff_action(request)
   assert r['delivery']=='not_sent' and len(p.frames)==0,method
   results.append({'name':'final_guard_'+method,'status':'passed','delivery':r['delivery'],'frames':len(p.frames)})
  finally:await p.close()
 result={'fingerprints':fingerprints,'source_unchanged':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in fingerprints.items()),'results':results}
 Path('/private/tmp/t1041-host-review/probe-followup-results.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result,indent=2))
asyncio.run(main())
