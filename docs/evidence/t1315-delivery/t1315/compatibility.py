"""Compare complete old876/877/878/879 outputs, without transport or live data."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import refined_attack_assets as a
import test_refined_attack_assets as old
import test_refined_evasion_assets as ev
import test_refined_strength_assets as strength
import test_refined_agility_assets as agility
results={}
s=old.fixture();results['876-initial']=a.asset_observation(s,s,s,[])
s=old.fixture(True);after,r=old.enchanted(s);results['876-prepared']=a.asset_observation(s,s,after,[r])
for item,module in ((877,ev),(878,strength),(879,agility)):
 s,after,rs=module.acquired();results[f'{item}-acquisition']=module.check(s,s,after,rs)
 s=module.prepared();after,r=module.enchant(s);results[f'{item}-prepared']=module.check(s,s,after,[r],'prepared')
path=ROOT/'var/t1315/old-results.json'
if path.exists():
 assert a.equal(json.loads(path.read_text()),results);print('Eight complete old876/877/878/879 outputs exactly equal')
else:path.write_text(json.dumps(results,sort_keys=True,indent=2)+'\n');print('Saved eight old profile results')
