from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1766_root','var/t1766/growth_root.py');r.reference=module('t1766_ref',r.REFERENCE)
f=r.reference.REFERENCE.files;previous=r.reference.fixed(f['report']);r.predecessor_offline(previous['terminal_state'])
from test_slot2_completed_growth_reference import future
ref=r.reference.load_reference();s,rows,clocks=future(ref);proof=r.reference.compare_fresh(s,rows,**clocks);assert proof['owner_position_exception_used']and proof['expected_saved_cell']==[187,130]
for key,value in (('epoch',969),('pending',{}),('ready',True)):
 bad=deepcopy(previous['terminal_state']);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted')
a=ast.parse((R/'var/t1764/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','current_growth_targets','attest','safe_failure','sources','growth_hooks','build_session','run_growth']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
new=deepcopy(fn(b,'main'))
for n in ast.walk(new):
 if isinstance(n,ast.keyword)and n.arg=='tool':assert n.value.value=='T1766';n.value.value='T1764'
assert ast.dump(fn(a,'main'))==ast.dump(new)
old=fn(a,'approach_growth');new=deepcopy(fn(b,'approach_growth'));old_if=next(n for n in old.body if isinstance(n,ast.If));new_for=next(n for n in new.body if isinstance(n,ast.For));new.body[new.body.index(new_for)]=old_if;assert ast.dump(old)==ast.dump(new)
assert r.PET_APPROACH_HINT==module('t1764_old','var/t1764/growth_root.py').PET_APPROACH_HINT and r.CANDIDATE_MAX_DISTANCE==8
# Real old navigation snapshot only as data; all following movement is synthetic.
seed=deepcopy(previous['navigation_boundary']);cases=[]
for label,ready_at,advance,wanted in (('ready_after_second_current_hint',2,True,2),('four_move_budget_only',99,True,4),('zero_progress_stops',99,False,1)):
 calls=[];current=deepcopy(seed)
 x=SimpleNamespace(growth=None,route_pending=None,report={},batch_budget=SimpleNamespace(moves=0),save=lambda:None,asset_gate=lambda *a:None,state=lambda:deepcopy(current),snapshot=lambda name,s:deepcopy(s))
 entity=next(v for v in current['world']['entities'].values()if v.get('kind')==4 and v.get('resource')==197 and v.get('hp',0)>0)
 x.page=SimpleNamespace(evaluate=lambda script:dict(epoch=current['epoch'],candidates=[dict(entity=deepcopy(entity))]if len(calls)>=ready_at else[]))
 def approach(owned,state,**kwargs):
  assert owned is x and kwargs['resources']==(197,)and kwargs['max_path_points']==33 and state==current
  calls.append(deepcopy(state));current['bridge_ms']+=1
  if advance:x.batch_budget.moves+=1
  return deepcopy(current)
 r.approach_visible_monster=approach;r.approach_growth(x,deepcopy(current))
 assert len(calls)==wanted and x.batch_budget.moves<=4 and x.report['approach_moves']==x.batch_budget.moves
 assert all(calls[i]['bridge_ms']<calls[i+1]['bridge_ms']for i in range(len(calls)-1))
 cases.append(dict(case=label,calls=len(calls),moves=x.batch_budget.moves,actual=False))
extra,source=r.sources();assert len(r.reference.OPAQUE_EVIDENCE)==1 and r.ROOT_REVIEWED is False
result=dict(status='root_actual970_reference_and_bounded_reapproach_reviewed',actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,synthetic_reapproach=cases,previous_online=970,previous_offline=971,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1766/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
