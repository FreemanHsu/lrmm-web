"""Read-only T1159 real model -> JSON public traces for T1160 UI; no live I/O."""
import sys,json,hashlib
from copy import deepcopy
from pathlib import Path
sys.dont_write_bytecode=True
BACKEND=Path('/Users/jun/.codex/worktrees/t1159/lrmm-web/gateway')
sys.path.insert(0,str(BACKEND))
from equipment_enchant import EquipmentEnchant,enchant_result
from enchant_profiles import enchant_capabilities
paths=[BACKEND/'equipment_enchant.py',BACKEND/'enchant_profiles.py']
hashes=lambda:{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
before=hashes();cases=[]
def record(item,slot,count=1):return dict(slot=slot,item=item,count=count,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
def case(name,count=10,target=201):
 m,t=record(876,6,count),record(target,1)
 op=EquipmentEnchant(name,6,m,1,t);p={'6':m,'1':t};row=dict(name=name,operations=[op.public()]);cases.append(row)
 return op,p,row

def observe(op,p,row,kind):
 if kind=='result':op.observe_result(p,enchant_result(bytes.fromhex('c4010001')))
 else:
  slot=6 if kind=='material' else 1;after=op.public()['expected_after'][kind]
  if after is None:p.pop(str(slot),None)
  else:p[str(slot)]=deepcopy(after)
  op.observe(p,slot=slot)
 row['operations'].append(op.public())
for count in (1,999):
 for target in (201,5910):
  op,p,row=case(f'success-{count}-{target}',count,target)
  for kind in ('material','result','target'):observe(op,p,row,kind)
  assert op.public()['status']=='confirmed'
for mode in ('rejected','partial-refusal','wrong-option','wrong-C4-target','random2','random3','random4','full68','timeout','unknown-result'):
 op,p,row=case(mode)
 if mode!='rejected':observe(op,p,row,'material')
 if mode in ('rejected','partial-refusal'):op.observe_result(p,enchant_result(bytes.fromhex('c40000')))
 elif mode=='wrong-option':p['1']=dict(p['1'],option=1,option_level=1);op.observe(p,slot=1)
 elif mode=='wrong-C4-target':op.observe_result(p,enchant_result(bytes.fromhex('c4010002')))
 elif mode.startswith('random'):op.observe_result(p,enchant_result(bytes((0xc4,int(mode[-1]),0))))
 elif mode=='full68':op.observe(p,full=True)
 elif mode=='unknown-result':
  try:enchant_result(bytes.fromhex('c40500'))
  except ValueError:op.finish('unconfirmed')
  else:raise AssertionError('Unknown C4 accepted')
 else:op.finish('unconfirmed')
 row['operations'].append(op.public())
 assert op.public()['status'] in ('rejected','conflict','unconfirmed')
 assert all(s['expected_after']['target']['option']==2 for s in row['operations'])
assert hashes()==before
print(json.dumps(dict(source_sha256=before,source_stable=True,capabilities=enchant_capabilities(),cases=cases),ensure_ascii=False,indent=2))
