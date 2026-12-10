"""Only extracted listener assertions and real pure quote API; no wrapper imports."""
import ast,hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1320';checks=[]
for name in ('t1318_preflight.py','t1318_deploy.py'):
 source=(ROOT/'var'/name).read_text();tree=ast.parse(source)
 node=next(n for n in ast.walk(tree) if isinstance(n,ast.Assert) and 'len(ssh_listeners)' in ast.get_source_segment(source,n))
 code=compile(ast.Module(body=[node],type_ignores=[]),name,'exec')
 good=['HEADER']+[f'ssh PID TCP 127.0.0.1:{p} (LISTEN)' for p in (34005,33286,33167,33168)]
 for label,lines,accept in [('exact loopback forwards',good,True),('wildcard refused',[s.replace('127.0.0.1','*') for s in good],False),('extra listener refused',good+['ssh PID TCP 127.0.0.1:33333 (LISTEN)'],False),('missing port refused',good[:-1],False)]:
  try:exec(code,{'ssh_listeners':lines})
  except AssertionError:assert not accept
  else:assert accept
  checks.append(name+': '+label)
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as f
from enchant_profiles import enchant_capability
assert f.ACCURACY_PROFILE==enchant_capability(880)
x=SimpleNamespace(evasion=True,profile=deepcopy(f.ACCURACY_PROFILE),sources=deepcopy(f.ACCURACY_SOURCES))
for item,npc,price in ((201,33,2500),(880,57,5000000)):
 c=dict(resource=npc,mode=0,tax_ratio=100,items=[dict(kind=2,resource=item,base_price=price,slot=26)])
 quote,row=f.RefinedFlow.purchase_quote(x,c,item)
 assert quote==dict(kind=2,resource=item,base_price=price,tax_ratio=100,quantity=1,total=price,profile_id=f'ordinary-{item}-v1')
 assert row==c['items'][0];checks.append(f'real final root quote signature {item}')
 c['items'][0]['base_price']+=1
 try:f.RefinedFlow.purchase_quote(x,c,item)
 except AssertionError:pass
 else:raise AssertionError('over ceiling quote accepted')
 checks.append(f'real quote ceiling {item}')
files=['var/t1318_root_runner.py','var/t1318_preflight.py','var/t1318_deploy.py','docs/tasks/T1318-refined-accuracy-root-flow.md','tests/browser/test_equipment_enchant_live.py','tests/browser/refined_attack_assets.py']
result=dict(status='passed',checks=checks,count=len(checks),sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files},scope='AST listener assertions and pure real quote only; no main/prepare/execute/deploy, process/network/browser/credentials')
(OUT/'final-probe.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
