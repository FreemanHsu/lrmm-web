from pathlib import Path
from copy import deepcopy
import ast,json,sys,hashlib,importlib.util,subprocess
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1767_root','var/t1767/growth_root.py');r.reference=module('t1767_ref',r.REFERENCE)
f=r.reference.REFERENCE.files;previous=r.reference.fixed(f['report']);r.predecessor_offline(previous['terminal_state'])
from test_slot2_completed_growth_reference import future
ref=r.reference.load_reference();s,rows,clocks=future(ref);proof=r.reference.compare_fresh(s,rows,**clocks);assert proof['owner_position_exception_used']and proof['expected_saved_cell']==[196,135]
for key,value in (('epoch',971),('pending',{}),('ready',True)):
 bad=deepcopy(previous['terminal_state']);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted')
a=ast.parse((R/'var/t1766/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','current_growth_targets','attest','safe_failure','sources','growth_hooks','build_session','run_growth','approach_growth']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
new=deepcopy(fn(b,'main'))
for n in ast.walk(new):
 if isinstance(n,ast.keyword)and n.arg=='tool':assert n.value.value=='T1767';n.value.value='T1766'
assert ast.dump(fn(a,'main'))==ast.dump(new)
old=module('t1766_old','var/t1766/growth_root.py');assert r.PET_APPROACH_HINT==old.PET_APPROACH_HINT.replace('d<=8','d<=16') and r.CANDIDATE_MAX_DISTANCE==16
from test_fireball_growth_candidate_distance import CandidateDistanceTests,NODE
pet=CandidateDistanceTests();cases=[]
js='''const cfg=JSON.parse(process.argv[1]);global.worldPreview={live:{ready:true,epoch:100,motion:new Map([[0,{generation:1,cell:cfg.reported}]]),pending:new Map()},sim:{pets:[],player:{generation:1,cell:{x:cfg.local[0],y:cfg.local[1]},action:null,route:[],segment:null}},liveWorld:{map:'023',map_collision:{metadata_b64:Buffer.alloc(131072).toString('base64')},entities:{'4:175':{kind:4,id:175,key:'4:175',resource:197,entry_generation:15,hp:80,status:0,cell:cfg.cell,target:cfg.target}}},nav:{findNative:(start,goal)=>({status:'ok',path:[goal]})}};console.log(JSON.stringify(eval(process.argv[2])()));'''
for cfg,accepted in ((dict(cell=[205,132],target=[209,137],local=[196,135],reported=[194,135]),True),(dict(cell=[185,123],target=[181,118],local=[177,140],reported=[177,140]),False),(dict(cell=[212,135],target=[212,135],local=[196,135],reported=[196,135]),True),(dict(cell=[213,135],target=[212,135],local=[196,135],reported=[196,135]),False)):
 hint=json.loads(subprocess.check_output([NODE,'-e',js,json.dumps(cfg),r.PET_APPROACH_HINT],text=True));candidate=pet.evaluate(**cfg,limit=16)
 assert bool(hint['candidates'])==bool(candidate['candidates'])==accepted;cases.append(dict(**cfg,accepted=accepted,synthetic_native_path=True))
extra,source=r.sources();assert len(r.reference.OPAQUE_EVIDENCE)==1 and r.ROOT_REVIEWED is False
assert r.BUDGET==dict(max_seconds=600,max_moves=4,max_attack=3,max_summon=3,max_recall=3,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
result=dict(status='root_actual972_reference_and_explicit16_candidates_reviewed',actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,synthetic_geometry=cases,previous_online=972,previous_offline=973,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1767/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
