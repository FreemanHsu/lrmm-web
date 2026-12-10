"""Synthetic decode/arithmetic checks only; not production1018 model or live proof."""
import copy,json,sys,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'gateway'))
from gameplay import inventory_delta
from equipment_enchant import enchant_request,enchant_result
from equipment_profiles import profile
from equipment_intent import EquipmentIntent
s=json.loads((OUT/'source-evidence.json').read_text());current=s['current'];r=json.loads((ROOT/current['report']).read_text());snap=next(x['state']for x in r['steps']if x['step']==current['step']);inv=snap['world']['inventory'];tests=[]
def checked(name):tests.append(name)
assert enchant_request(21,14).hex()=='c300150e';checked('existing C3/00 codec: synthetic bag21 target/bag14 source')
for args in [(True,14),(21,False),(80,14),(14,14)]:
 try:enchant_request(*args)
 except ValueError:pass
 else:raise AssertionError(args)
checked('existing strict slot and distinct-source codec gates')
for result in (0,2,5,6):
 body=bytes((0xc4,result,2,21))
 try:enchant_result(body)
 except ValueError:pass
 else:raise AssertionError('Old kind0 parser must not silently accept synergy kind2')
checked('all four relevant kind2 C4 bodies require new parser, old parser unchanged')
def original_result(level,roll=None):
 assert type(level)is int and 0<=level<=255
 if level>=25:return 6,level
 if level==0:return 5,level
 assert type(roll)is int and 1<=roll<=10000
 threshold=max(2800,11200-1200*level)
 return (0,level+1)if roll<=threshold else (2,level-1)
assert original_result(0)==(5,0)and original_result(25)==(6,25)and original_result(255)==(6,255)
assert original_result(24,2800)==(0,25)and original_result(24,2801)==(2,23)
assert original_result(1,10000)==(0,2)and original_result(2,8801)==(2,1)
checked('source-derived normal1018 threshold boundaries and zero/max refusal; synthetic rolls')
assert all(v['synergy_level']==0 and original_result(v['synergy_level'])==(5,0)for v in current['target201'])
assert original_result(0)==(5,0) # hypothetical ordinary201; not a current owned ordinary201 claim
assert current['pocket_positive_synergy']==[]and len(current['pets'])==8
checked('actual810 two optioned201 still zero synergy level; no current bag candidate; pets out of domain')
item=current['equipped9004'];p=profile(9004)
assert p['type']==1 and p['duration']==p['duration_type']==0 and p['equip_part0']==6
assert item['count']==1 and item['duration']==0 and p['maxCnt']==0
intent=EquipmentIntent('unequip','synthetic-t1213',810,actor=snap['world']['player']['entity_id'],equipment_slot=6,inventory=inv,sequence=0)
assert intent.public()['item']==item and intent.public()['pocket_slot']==21
assert intent.payload.hex()=='8906'
checked('actual9004 exact eight fields accepted by existing ordinary profile and pure unequip intent; no session/dispatch')
def packet(slot,record):
 if record is None:return bytes((0x85,slot,0))
 b=record['item'].to_bytes(2,'little')+record['count'].to_bytes(2,'little')+bytes((record['option'],record['option_level']))+record['duration'].to_bytes(4,'little')+bytes((record['synergy'],record['synergy_level']))
 return bytes((0x85,slot,1))+b
material=copy.deepcopy(current['material']);material['count']-=1
assert inventory_delta(packet(14,material))==(14,material)
assert inventory_delta(packet(14,None))==(14,None)
for result,level in ((0,25),(2,23)):
 target=dict(item,slot=21,synergy_level=level)
 assert inventory_delta(packet(21,target))==(21,target)
 assert all(target[k]==item[k]for k in item if k not in ('slot','synergy_level'))
checked('existing85 decoder preserves complete source/target aux for synthetic success/failure; no actual packets')
out=dict(status='pass',synthetic=True,actual_sends=0,checks=tests,check_count=len(tests),source_evidence_sha256=hashlib.sha256((OUT/'source-evidence.json').read_bytes()).hexdigest(),limits='No original machine code executed, no product1018 implementation or server acceptance tested')
(OUT/'finite-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
