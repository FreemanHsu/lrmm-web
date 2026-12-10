"""Synthetic model paths, no game actions; epoch/time are fixture metadata."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'gateway'))
from owner_pet_positive_intent import OwnerPetPositive,PROFILE
src=ROOT/'gateway/owner_pet_positive_intent.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='4511aca3a0911e9192bf617519785c9287f3668aa0435a7cfc4081cee8805ae0'
target=dict(kind=0,id=22,entry_generation=8,generation=10,resource=543,level=200)
scenarios={
 'mp_then_99':[('stats',{11:120}),('alarm',1)],
 '99_then_mp':[('alarm',1),('stats',{11:120})],
 'natural_then_debit':[('stats',{11:190}),('stats',{11:130}),('alarm',1)],
 'unknown_result':[('alarm',9)],
 'debit_unknown_result':[('stats',{11:120}),('alarm',9)],
 'contradictory_reply':[('alarm',1),('alarm',0)],
 'wrong_debit':[('stats',{11:119})],
 'max_mp_changed':[('stats',{13:201})],
 'partial_timeout':[('stats',{11:120}),('finish','unconfirmed')],
 'duplicate_success_before_mp':[('alarm',1),('alarm',1),('stats',{11:120})],
}
result=[]
for name,steps in scenarios.items():
 m=OwnerPetPositive('owner-positive-1',target,0,mp=180,max_mp=200)
 def public():return dict(m.public(),epoch=3,started_ms=123.5)
 rows=[public()]
 for sequence,(method,value) in enumerate(steps,1):
  if method=='stats':m.observe_stats(value,sequence)
  elif method=='alarm':m.observe_alarm(dict(caster_kind=3,target_kind=0,target_id=22,skill=2,raw_result=value),sequence)
  else:m.finish(value)
  rows.append(public())
 result.append(dict(name=name,rows=rows))
print(json.dumps({'synthetic':True,'model_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'profile':PROFILE,'scenarios':result},indent=2))
