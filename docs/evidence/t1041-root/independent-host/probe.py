import asyncio, hashlib, json, sys, unittest, uuid
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=['/Users/jun/Repos/lrmm-web/tests/unit','/Users/jun/Repos/lrmm-web/gateway','/Users/jun/.codex/worktrees/t1042/lrmm-web/gateway']
import test_pet_summon_session as fixture
from bridge import Bridge
from quest_handoff import HANDOFF_TEXT
from test_quest_action_session import dialog
from pet_summon_session import SAFE_INTEGER

class Probe(unittest.IsolatedAsyncioTestCase):
 async def setup(self):
  await fixture.PetSummonSessionTests.asyncSetUp(self)
  b=self.b
  b.task=Bridge.task.__get__(b)
  b.advance_quest_handoff_epoch()
  b.world['map']='017'
  b.world['entities']['5:3']={'key':'5:3','kind':5,'id':3,'resource':251,'cell':list(b.latest[0]['cell'])}
  await b.on_packet(bytes.fromhex('430100020002'),200)
  self.assertTrue(b.quest_handoff_view()['available'], b.quest_handoff_view()['reason'])
 async def close(self):
  await fixture.PetSummonSessionTests.asyncTearDown(self)
 def request(self):
  return self.b.quest_handoff_view()['candidates'][0]|{'request_id':str(uuid.uuid4())}

async def main():
 results=[]
 p=Probe();await p.setup()
 try:
  b=p.b;r=await b.api_post('/api/quests/tree-handoff',p.request())
  assert r['status']=='pending'
  assert len(p.frames)==1
  blocked=[]
  for method in ['check_skill_idle','check_shop_idle','check_storage_shared_idle','_pet_summon_other_idle','_pet_revive_other_idle','_pet_synthesis_other_idle','_starter_reward_other_idle']:
   try:getattr(b,method)()
   except ValueError:blocked.append(method)
  await b.on_packet(dialog(HANDOFF_TEXT),201)
  result=b.quest_handoff_view()
  results.append({'name':'actual_mro_a7_route','status':result['operations'][0]['status'],'dialog':b.dialog_session.dialog,'frames':len(p.frames),'blocked_gates':blocked})
 finally:await p.close()
 p=Probe();await p.setup()
 try:
  b=p.b;b._handoff_revision=SAFE_INTEGER;b.world['player']['gold']+=1
  first=b.quest_handoff_view();second=b.quest_handoff_view()
  results.append({'name':'candidate_revision_exhaustion','first_available':first['available'],'second_available':second['available'],'first_revision':first['revision'],'second_revision':second['revision']})
 finally:await p.close()
 p=Probe();await p.setup()
 try:
  b=p.b;request=p.request();b.dialog_session.requests[request['request_id']]={'request_id':request['request_id'],'npc':4,'resource':251,'choice':1,'requested_revision':None,'status':'closed'}
  with patch.object(b._handoff_journal,'finish',side_effect=OSError('injected reservation terminal failure')):
   try:await b.quest_handoff_action(request)
   except (ValueError,OSError) as e:err=type(e).__name__
  view=b.quest_handoff_view()
  results.append({'name':'reservation_failure_finish_raises','error':err,'operations':[{k:r[k] for k in ['status','delivery','storage_fault']} for r in view['operations']],'blocks_actions':view['blocks_actions'],'storage_fault':view['storage_fault'],'available':view['available'],'frames':len(p.frames)})
 finally:await p.close()
 for label,edit in [('synthesis_busy',lambda b:setattr(b.pet_synthesis_flow,'uncertain',True))]:
  p=Probe();await p.setup()
  try:
   b=p.b;request=p.request();original=b.client.send_guarded
   async def send(body,guard):
    edit(b)
    return await original(body,guard)
   b.client.send_guarded=send
   r=await b.quest_handoff_action(request)
   results.append({'name':'actual_guard_'+label,'status':r['status'],'delivery':r['delivery'],'frames':len(p.frames)})
  finally:await p.close()
 Path('/private/tmp/t1041-host-review/probe-results.json').write_text(json.dumps(results,indent=2))
 print(json.dumps(results,indent=2))
asyncio.run(main())
