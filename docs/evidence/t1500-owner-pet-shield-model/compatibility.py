"""Finite default2 public comparison against original baseline; synthetic only."""
from pathlib import Path
import ast,hashlib,importlib.util,json,subprocess,sys
R=Path(__file__).resolve().parents[2];O=R/'var/t1500';sys.dont_write_bytecode=True
BASE='33f4502492714e10361dbc672b87161539d7d038'
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
oldbytes=subprocess.check_output(['git','show',BASE+':gateway/owner_pet_positive_intent.py'],cwd=R)
(O/'baseline-model.py').write_bytes(oldbytes)
a=load('t1500_old',O/'baseline-model.py');b=load('t1500_new',O/'candidate/gateway/owner_pet_positive_intent.py')
target=dict(kind=0,id=37,entry_generation=5,generation=7,resource=543,level=200)
alarm=dict(caster_kind=3,target_kind=0,target_id=37,skill=2,raw_result=1)
cases={
 'success_mp_first':[('observe_stats',{11:40},11),('observe_alarm',alarm,12)],
 'success_alarm_first':[('observe_alarm',alarm,11),('observe_stats',{11:40},12)],
 'natural':[('observe_stats',{11:120},11),('observe_stats',{11:60},12),('observe_alarm',alarm,13)],
 'wrong_debit':[('observe_stats',{11:50},11)],
 'wrong_skill':[('observe_alarm',dict(alarm,skill=7),11),('observe_stats',{11:40},12)],
 'non1':[('observe_alarm',dict(alarm,raw_result=14),11)],
 'success_then_non1':[('observe_alarm',alarm,11),('observe_alarm',dict(alarm,raw_result=14),12)],
 'mp_then_non1':[('observe_stats',{11:40},11),('observe_alarm',dict(alarm,raw_result=14),12)],
 'sequence':[('observe_other',12),('observe_alarm',alarm,11),('observe_stats',{11:40},12),('observe_alarm',alarm,13),('observe_stats',{11:40},14)],
 'unknown':[('observe_other',11),('finish','unconfirmed')],
 'max_change':[('observe_stats',{13:199},11)],
}
public_count=0
for name,events in cases.items():
 old=a.OwnerPetPositive('synthetic',target,10,mp=100,max_mp=200);new=b.OwnerPetPositive('synthetic',target,10,mp=100,max_mp=200)
 assert old.public()==new.public();public_count+=1
 for method,*args in events:
  assert getattr(old,method)(*args)==getattr(new,method)(*args)
  assert old.public()==new.public();public_count+=1
assert ast.get_source_segment(oldbytes.decode(),ast.parse(oldbytes).body[3]) is not None
out=dict(synthetic=True,actual_game_server=False,baseline=BASE,model_sha256=hashlib.sha256((O/'candidate/gateway/owner_pet_positive_intent.py').read_bytes()).hexdigest(),old_default_cases=len(cases),exact_public_comparisons=public_count,baseline_profile_unchanged=a.PROFILE==b.PROFILE)
(O/'compatibility.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
