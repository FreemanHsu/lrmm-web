import sys,asyncio,json,struct
from pathlib import Path
from types import MethodType
from unittest.mock import patch
sys.path.insert(0,'/Users/jun/Repos/lrmm-web/tests/unit')
import test_pet_positive_other_session as h
from client import GameClient
from protocol import crypt
owners=[]
def fresh():
 b=h.Owner();owners.append(b)
 b.client.send_pet_positive_other=MethodType(GameClient.send_pet_positive_other,b.client)
 row=b.world['pets']['0:1'];obj=b.intent(request_id='review-other18')
 obj['target']=dict(kind=1,id=12,entry_generation=b.entry_generation,**{k:row[k] for k in ('generation','resource','level')})
 return b,obj
async def main():
 for revoke in ('identity','target'):
  b,obj=fresh();z=b.client.zone
  await z.lock.acquire();task=asyncio.create_task(b.cast_pet_positive(obj))
  for _ in range(4):await asyncio.sleep(0)
  assert b._pet_positive_pending is not None
  if revoke=='identity':b.client._self_heal_identity=bytes(bytearray(b'ABCDE'))
  else:b.pet(h.h.pet_packet(slot=1,resource=208,level=20,mp=0))
  z.lock.release();r=await task
  assert r['status']=='unconfirmed' and r['write_started_ms'] is None
  assert not z.writer.frames and not b._pet_target_cooldowns
 print('PASS real sender queued private identity or target generation replacement: zero write/CD')
 b,obj=fresh()
 state=dict(epoch=b.epoch,entry_generation=b.entry_generation,ready=True,last_event_id=5,
  pet_positive_capabilities=b.pet_positive_capability_view(),pet_positive_operation=None,world=b.world)
 state=json.loads(json.dumps(state));motion=json.loads(json.dumps(b.latest))
 await b.cast_pet_positive(obj)
 wire,=b.client.zone.writer.frames
 assert crypt(wire[3:],wire[2],b.client.zone.mix)[4:]==bytes((0x98,0,18,1,12,0))+b'ABCDE'
 b.pet(h.h.delta(slot=1,value=16));b.pet(h.h.delta(slot=1,value=0));b.result(h.h.alarm(kind=1))
 assert b.result()['status']=='pending' and not b.result()['mp_observed']
 pending=b.result();b.pet(h.h.delta(value=24));success=b.result()
 assert success['status']=='result_observed' and not success['effect_observed']
 b.pet(b'\x53\x01');assert b.result()==success
 Path('/tmp/t1089-integration-review/backend-shapes.json').write_text(json.dumps(dict(state=state,motion=motion,pending=pending,success=success),indent=2)+'\n')
 print('PASS real sender frame, target MP exclusion, source debit and terminal target recall freeze')
 b,obj=fresh();await b.cast_pet_positive(obj);writer=b.client.zone.writer
 with patch.object(writer,'abort',wraps=writer.abort) as abort:
  body=bytes((0x6e,))+struct.pack('<H',1<<13|12)+bytes((1,3,4,0,0,0,0,0))
  b.pet(body);before=b.result()
  assert before['status']=='unconfirmed' and before['target']==obj['target']
  b.check_pet_positive_continuity();b._pet_positive_recover(b._pet_positive_pending)
  b.result(h.h.alarm(kind=1));assert b.result()==before and abort.call_count==1
 print('PASS accepted 6E target death seals old target once; late99 cannot rewrite receipt')
 tasks=[t for b in owners for t in b.tasks]
 for t in tasks:t.cancel()
 await asyncio.gather(*tasks,return_exceptions=True)
asyncio.run(main())
