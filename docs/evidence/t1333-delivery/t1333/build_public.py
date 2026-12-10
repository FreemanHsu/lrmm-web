"""Generate synthetic public snapshots from the real model; no transport."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'gateway'),str(ROOT/'tools')]
from test_refined_wisdom_enchant import make,observe
from equipment_enchant import enchant_result
from enchant_profiles import enchant_capabilities
cases={}
for target in (201,5910):
 for count in (1,2):
  intent,pocket=make(count,target);stages=[intent.public()]
  for event in ('material','result','target'):observe(intent,pocket,event);stages.append(intent.public())
  cases[f'success_{target}_count{count}']=stages
for code in (0,2,3,4):
 intent,pocket=make();intent.observe_result(pocket,enchant_result(bytes((0xc4,code,0))))
 cases[f'result{code}']=[intent.public()]
for option in (1,2,4,8,16,32):
 intent,pocket=make();pocket['3']=dict(pocket['3'],option=option,option_level=1);intent.observe(pocket,3)
 cases[f'wrong_option{option}']=[intent.public()]
for missing in ('material','result','target'):
 intent,pocket=make(2)
 for event in ('material','result','target'):
  if event!=missing:observe(intent,pocket,event)
 stages=[intent.public()];intent.finish('unconfirmed');stages.append(intent.public());cases['missing_'+missing]=stages
out=Path(__file__).with_name('public-fixtures.json')
out.write_text(json.dumps(dict(kind='synthetic_real_model_not_actual_game',capabilities=enchant_capabilities(),cases=cases),ensure_ascii=False,indent=2)+'\n')
print('cases',len(cases),'public_snapshots',sum(map(len,cases.values())))
