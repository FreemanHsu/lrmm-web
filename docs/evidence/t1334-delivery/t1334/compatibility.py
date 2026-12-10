"""Finite old five-mode full-output comparison, offline synthetic only."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_refined_attack_assets as old
import test_refined_evasion_assets as ev
import test_refined_strength_assets as st
import test_refined_agility_assets as ag
import test_refined_accuracy_assets as ac
import refined_attack_assets as a
result={}
s=old.fixture(); landed,r=old.returned(s,True)
b=old.purchase_before(landed);after,p=old.purchased(b)
result['876-acquisition']=a.asset_observation(s,b,after,[r,p])
s=old.fixture(True);after,r=old.enchanted(s)
result['876-prepared']=a.asset_observation(s,s,after,[r])
for module in (ev,st,ag,ac):
 s,after,rs=module.acquired()
 result[module.PROFILE+'-acquisition']=module.check(s,rs[0]['after'],after,rs)
 s=module.prepared();after,r=module.enchant(s)
 result[module.PROFILE+'-prepared']=module.check(s,s,after,[r],'prepared')
path=ROOT/'var/t1334/old-results.json'
if '--save' in sys.argv:path.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
else:assert result==json.loads(path.read_text())
print('Ten complete old outputs equal' if '--save' not in sys.argv else 'Saved ten complete old outputs')
