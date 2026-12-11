"""Finite T1742 review probes: pure candidate/model/fixture, no wrapper or IO execution."""
from pathlib import Path
from copy import deepcopy
import importlib.util,sys,json,hashlib,struct
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'var/t1742'),str(R/'tests/browser'),str(R/'tests/unit'),str(R/'gateway')]
spec=importlib.util.spec_from_file_location('_t1747_fixture',R/'var/t1742/check.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f);a=f.a
out=[]
def fresh_guard():
 s,r=f.fixture()
 with patch.object(a,'ROOT_REVIEWED',True):g=a.SkillEightAllocationAssets(s,r,enabled=True)
 g.cancelled(s,r)
 return g,s,r
# Match actual OwnedSession fresh=True arm shape, no future UI UUID available.
g,s,r=fresh_guard();body=g.intent(s)
try:g.prewrite(s,body,r)
except (AssertionError,ValueError) as e:out.append(dict(case='normal_arm_without_not_yet_generated_UI_UUID',outcome='rejected',error=str(e),poisoned=g.poisoned,body=body))
else:raise AssertionError('Expected candidate UUID interface gap not reproduced')
assert out[-1]['poisoned'] is True

def chain():
 g,s,r,b=f.guard();s=deepcopy(s);r=deepcopy(r);es=[]
 s['packet_counts']['zone:send:72']=1
 model=f.SkillAllocationIntent(b['request_id'],8,5,b['expected'],f.profile(8),sequence=0)
 for wire in(bytes.fromhex('47000108010500aabbccdd00'),bytes.fromhex('460000')):f.project(s,r,model,wire,es)
 req=[dict(path=a.PATH,body=deepcopy(b),http_status=200)]
 return g,s,r,es,b,req
# Baseline two packets and existing synthetic UUID scheme.
g,s,r,es,b,req=chain();p=g.result(s,r,requests=req,skill_events=es);assert p['proof']['allocation_confirmed'];out.append(dict(case='synthetic_final_complete_baseline',outcome='confirmed'))
# A confirmed operation before raw47/46 cannot be an actual receipt for those packets.
g,s,r,es,b,req=chain();before=g.dispatch['before'];states=[deepcopy(e)for e in es if e['type']=='skills_state'];op=deepcopy(next(e for e in reversed(es)if e['type']=='skill_allocation_operation'))
op['id']=before['last_event_id']+1;op['bridge_ms']=before['bridge_ms']
for i,e in enumerate(states,2):e['id']=before['last_event_id']+i
bad=[op,*states]
assert op['bridge_ms']<min(e['bridge_ms']for e in states)
p=g.result(s,r,requests=req,skill_events=bad)
assert p['proof']['allocation_confirmed']is True
out.append(dict(case='confirmed_operation_before_actual47_46',outcome='incorrectly_confirmed',dispatch_ms=before['bridge_ms'],operation_ms=op['bridge_ms'],raw_result_times=[q['received_ms']for q in r if q['received_ms']>before['bridge_ms']and q['data'][:2]in('47','46')],events=bad))
# Existing strict gates independently observed; these are not future/live evidence.
for lv,sp in[(20,3),(20,5),(22,4)]:
 s,r=f.fixture(sp,lv)
 with patch.object(a,'ROOT_REVIEWED',True):
  try:a.SkillEightAllocationAssets(s,r,enabled=True)
  except AssertionError as e:out.append(dict(case=f'level{lv}_SP{sp}',outcome='rejected',error=str(e)))
  else:raise AssertionError('Prerequisite bypass')
(O/'probe-results.json').write_text(json.dumps(dict(synthetic=True,source_sha256=hashlib.sha256((R/'var/t1742/skill8_allocation_assets.py').read_bytes()).hexdigest(),cases=out),indent=2)+'\n')
print('PASS baseline and3prerequisites; reproduced UUID normal-arm rejection and pre-RX confirmed SSE incorrectly accepted; no live action')
