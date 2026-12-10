"""Offline full old876/877/878 results, before/after helper changes."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import refined_attack_assets as a
import test_refined_attack_assets as old
import test_refined_evasion_assets as ev
import test_refined_strength_assets as strength
results={}
s=old.fixture();results['876-initial']=a.asset_observation(s,s,s,[])
s=old.fixture(True);after,r=old.enchanted(s);results['876-prepared']=a.asset_observation(s,s,after,[r])
for item,module in ((877,ev),(878,strength)):
 s,after,rs=module.acquired();results[f'{item}-acquisition']=module.check(s,s,after,rs)
 s=module.prepared();after,r=module.enchant(s);results[f'{item}-prepared']=module.check(s,s,after,[r],'prepared')
path=ROOT/'var/t1298/old-results.json'
if path.exists():
 old_results=json.loads(path.read_text());assert a.equal(old_results,results)
 print('Six complete old876/877/878 outputs exactly equal')
else:
 path.write_text(json.dumps(results,sort_keys=True,indent=2)+'\n');print('Saved six old profile results')
