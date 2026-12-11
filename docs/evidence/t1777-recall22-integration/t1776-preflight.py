from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,sys
R=Path.cwd();sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('root_candidate',R/'var/t1776/growth_root.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r);r.reference=r.module('fixed986',r.REFERENCE)
ref=r.reference.load_reference();deploy=r.read(r.DEPLOY);r.predecessor_offline(deploy['offline_state'])
for key,value in (('epoch',987),('pending',{}),('ready',True)):
 bad=deepcopy(deploy['offline_state']);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Incorrect latest startup accepted')
a=ast.parse((R/'var/t1758/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text().replace('T1776','T1758').replace('t1776_original_auth','t1758_original_auth'))
fn=lambda tree,name:next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name==name)
unchanged=['sources','attest','safe_events','growth_hooks','safe_failure','CurrentActiveEntry','main']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
oldclass=next(v for v in fn(a,'build_session').body if isinstance(v,ast.ClassDef));newclass=deepcopy(next(v for v in fn(b,'build_session').body if isinstance(v,ast.ClassDef)));newclass.body=[v for v in newclass.body if v.name!='initial_auth'];assert ast.dump(oldclass)==ast.dump(newclass)
base=ast.parse((R/'var/t1772/growth_root.py').read_text());oldauth=next(v for v in ast.walk(fn(base,'build_session'))if isinstance(v,ast.FunctionDef)and v.name=='initial_auth');newauth=next(v for v in ast.walk(fn(b,'build_session'))if isinstance(v,ast.FunctionDef)and v.name=='initial_auth');assert ast.dump(oldauth)==ast.dump(newauth)
assert ast.dump(fn(base,'aligned_fresh'))==ast.dump(fn(b,'aligned_fresh'))
run=deepcopy(fn(b,'run_growth'))
for n in ast.walk(run):
 if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='wait'and n.args and isinstance(n.args[0],ast.Lambda):n.args[0]=ast.Name(id='complete',ctx=ast.Load())
assert ast.dump(run)==ast.dump(fn(a,'run_growth'))
assert r.BUDGET==dict(max_seconds=180,max_moves=0,max_attack=0,max_summon=0,max_recall=1,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
assert r.CAPS=={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/pets/recall':1}
extra,source=r.sources();assert len(r.reference.OPAQUE_EVIDENCE)==1 and not r.ROOT_REVIEWED
result=dict(status='root_fixed986_save_and_single_recall_reviewed',historical_full_RX_payload_coverage=False,previous_game_epoch=986,latest_startup_epoch=988,actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,normal_recall_flow_unchanged=True,auth_cancel_override_reused=True,bounded_readiness_reused=True,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1776/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
