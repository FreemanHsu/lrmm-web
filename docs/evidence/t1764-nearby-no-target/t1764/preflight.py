from pathlib import Path
import ast,json,sys,hashlib,importlib.util,subprocess
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1764_root','var/t1764/growth_root.py');r.reference=module('t1764_completed968',r.REFERENCE)
f=r.reference.REFERENCE.files;t=r.reference.fixed(f['report'])['terminal_state'];r.predecessor_offline(t)
from copy import deepcopy
for key,value in (('epoch',967),('pending',{}),('ready',True)):
 bad=deepcopy(t);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted: '+key)
from test_slot2_completed_growth_reference import future
ref=r.reference.load_reference();s,rows,clocks=future(ref);proof=r.reference.compare_fresh(s,rows,**clocks);assert proof['full_assets_verified']
a=ast.parse((R/'var/t1760/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','approach_growth','current_growth_targets','attest','safe_failure','sources','growth_hooks']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
removed=[]
for name in ('build_session','run_growth','main'):
 new=deepcopy(fn(b,name))
 for n in ast.walk(new):
  if not isinstance(n,ast.Call):continue
  for kw in n.keywords[:]:
   if kw.arg in ('candidate_max_distance','max_distance'):
    assert isinstance(kw.value,ast.Name)and kw.value.id=='CANDIDATE_MAX_DISTANCE';removed.append((name,kw.arg));n.keywords.remove(kw)
   elif kw.arg=='tool':assert kw.value.value=='T1764';kw.value.value='T1760'
 assert ast.dump(new)==ast.dump(fn(a,name)),name
assert removed==[('build_session','max_distance'),('run_growth','candidate_max_distance')]
assert r.CANDIDATE_MAX_DISTANCE==8 and r.ROOT_REVIEWED is False
# Both approach-ready and pet arm/dispatch evaluate the same distance contract.
from test_fireball_growth_candidate_distance import CandidateDistanceTests,NODE
pet=CandidateDistanceTests();cases=[]
js='''const cfg=JSON.parse(process.argv[1]);global.worldPreview={live:{ready:true,epoch:100,motion:new Map([[0,{generation:1,cell:cfg.reported}]]),pending:new Map()},sim:{pets:[],player:{generation:1,cell:{x:177,y:140},action:null,route:[],segment:null}},liveWorld:{map:'023',map_collision:{metadata_b64:Buffer.alloc(131072).toString('base64')},entities:{'4:175':{kind:4,id:175,key:'4:175',resource:197,entry_generation:15,hp:80,status:0,cell:cfg.cell,target:cfg.target}}},nav:{findNative:(start,goal)=>({status:'ok',path:[goal]})}};console.log(JSON.stringify(eval(process.argv[2])()));'''
for cell,target,reported,accepted in (((181,143),(183,145),(177,140),True),((185,148),(185,148),(177,140),True),((185,123),(181,118),(177,140),False),((181,143),(186,140),(177,140),False),((181,143),(183,145),(169,140),False)):
 cfg=dict(cell=cell,target=target,reported=reported);hint=json.loads(subprocess.check_output([NODE,'-e',js,json.dumps(cfg),r.PET_APPROACH_HINT],text=True));candidate=pet.evaluate(**cfg)
 assert bool(hint['candidates'])==bool(candidate['candidates'])==accepted
 cases.append(dict(**cfg,accepted=accepted))
extra,source=r.sources();pins=json.loads(r.PINS.read_text());assert set(r.reference.PINS)<=set(pins)and not(set(source)&set(r.reference.OPAQUE_EVIDENCE))
assert len(r.reference.OPAQUE_EVIDENCE)==1
assert r.BUDGET==dict(max_seconds=600,max_moves=4,max_attack=3,max_summon=3,max_recall=3,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
result=dict(status='root_completed968_explicit8_growth_integration_reviewed',actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,normalized_option_calls=removed,synthetic_geometry_cases=cases,previous_online=968,previous_offline=969,historical_opaque_rehashed=False,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1764/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
