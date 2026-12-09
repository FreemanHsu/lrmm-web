import asyncio, json, os, sys, tempfile, traceback, struct, hashlib
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
os.environ['TMPDIR']=str(ROOT/'results'/'tmp'); Path(os.environ['TMPDIR']).mkdir(parents=True,exist_ok=True); tempfile.tempdir=os.environ['TMPDIR']
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'gateway')]
import standalone, bridge
import test_owner_cleanse_session as f
from test_owner_pet_session import delta, packet
from client import GameClient
f.CleanseBridge=standalone.StandaloneBridge
out=[]
async def case(name,fn):
 t=f.OwnerCleanseSessionTests('runTest'); await t.asyncSetUp()
 try:
  assert type(t.b) is standalone.StandaloneBridge
  r=await fn(t); out.append(dict(name=name,status='pass',evidence=r))
 except Exception as e:
  out.append(dict(name=name,status='fail',error=str(e),trace=traceback.format_exc()))
 finally: await t.asyncTearDown()
async def timing(t):
 clock=[1000]
 with patch.object(bridge,'now',lambda:clock[0]):
  lock,task=await t.queued(); clock[0]=2000; lock.release(); await task
  await t.mp(); await t.alarm()
 receipts=[deepcopy(e['operation']) for e in t.b.events if e['type']=='skill_operation' and e['operation'].get('kind')=='owner_cleanse']
 assert receipts[0]['started_ms']==1000 and receipts[-1]['started_ms']==2000
 assert receipts[-1]['status']=='confirmed'
 (ROOT/'results'/'timing-receipts.json').write_text(json.dumps(receipts,indent=2))
 return dict(started=[r['started_ms'] for r in receipts],statuses=[r['status'] for r in receipts],writes=len(t.frames))
async def raw45(t):
 t.preimage([(23,8),(24,9),(31,15)])
 await t.b.api_post('/api/skill/owner-cleanse',t.obj)
 await t.effect([(23,8)]); await t.alarm(); await t.mp(); await t.effect([(31,15),(25,10)])
 r=t.result(); assert r['status']=='confirmed' and r['expected_effects_all_ended_observed']
 assert t.b.world['skill_effects']['effects']==[dict(skill=24,effect=9)]
 assert r==t.b.skill_requests['cleanse']==t.b._owner_cleanse_history==t.b.last_skill_operation
 assert not r['effect_end_causality_proven']
 return r
async def petvitals(t):
 await t.pet(1); await t.pet(0); await t.submit(); await t.alarm()
 pet=t.b.world['pets']['0:0']; values=pet['stats'][:]; values[10:12]=[75,71]
 await t.receive(struct.pack('<BB14HB',0xbc,0,*values,pet['synergy']))
 await t.receive(delta(active=1,index=11,value=91))
 assert t.result()['status']=='pending' and not t.result()['mp_observed']
 await t.mp(); await t.receive(delta(active=0,index=10,value=60)); await t.effect([(23,8),(31,15),(25,10)])
 r=t.result(); assert r['status']=='confirmed' and len(r['ended_effects_observed'])==3 and not r['effects_complete']
 assert not r['expected_effects_all_ended_observed']
 return r
async def newop(t):
 await t.submit(); await t.mp(); await t.alarm(); old=t.result()
 t.b.skill_cooldown_until=0
 t.obj['request_id']='new-cleanse';t.obj['expected']['mp']=60
 await t.b.api_post('/api/skill/owner-cleanse',t.obj)
 await t.effect([(23,8)])
 assert t.b.skill_requests['cleanse']==old
 assert t.result()['request_id']=='new-cleanse' and t.result()['ended_effects_observed']==[dict(skill=23,effect=8)]
 return dict(previous_unchanged=True,new_receipt=t.result(),note='45 has no request ID; belongs to current bounded observation, causality false')
async def guard(t):
 lock,task=await t.queued();t.b.client._self_heal_identity=b'\x01\x00\x00\x00\x00';lock.release();await task
 assert not t.frames and t.result()['status']=='unconfirmed'
 return dict(writes=0,status=t.result()['status'])
async def history(t):
 t.b._owner_cleanse_history=dict(request_id='retained');t.b.last_skill_operation=dict(request_id='newer')
 routes=['cast_self_heal','cast_self_effect','cast_pet_heal','cast_fireball','cast_owner_snatcher','cast_monster_stun','cast_owner_weaken','cast_owner_bind','cast_area_stun','cast_area_heal','cast_area_damage']
 for name in routes:
  try:await getattr(t.b,name)(dict(request_id='retained'))
  except ValueError as e:assert '编号' in str(e)
  else:raise AssertionError(name)
 assert not t.frames
 return dict(blocked_routes=routes,writes=0)
async def death(t):
 await t.pet();await t.submit();await t.mp();await t.alarm();saved=t.result()
 await t.receive(delta(active=0,index=10,value=0));await t.effect([(23,8)])
 assert t.result()==saved and t.b._owner_cleanse_observation is None
 return dict(confirmed_retained=True,late_ends_ignored=True)
async def main():
 for n,fn in [('public_timing_receipts',timing),('self_raw45_afterreducer',raw45),('pet_BC_BD_natural_vitals',petvitals),('new_operation_isolation',newop),('final_socket_identity_guard',guard),('cross_family_historical_ID',history),('confirmed_pet_death_retirement',death)]: await case(n,fn)
 (ROOT/'results'/'python.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
 paths=['gateway/standalone.py','gateway/monster_stun_session.py','gateway/owner_cleanse_session.py','gateway/owner_cleanse_intent.py','gateway/client.py','web/owner-cleanse-ui.js','web/world-player.js','web/quickbar-integration.js','docs/evidence/t999-owner-cleanse-contract/source.json']
 (ROOT/'source-hashes').write_text('\n'.join(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()+'  '+p for p in paths)+'\n')
asyncio.run(main())
