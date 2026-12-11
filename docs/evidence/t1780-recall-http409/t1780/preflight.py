from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,sys
R=Path.cwd();sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('root_candidate',R/'var/t1780/growth_root.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r);r.reference=r.module('fixed989',r.REFERENCE)
ref=r.reference.load_reference();prior=r.reference.fixed('var/t1776-growth01/report.json')['terminal_state'];r.predecessor_offline(prior)
for key,value in (('epoch',988),('pending',{}),('ready',True)):
 bad=deepcopy(prior);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Incorrect predecessor accepted')
a=ast.parse((R/'var/t1776/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text().replace('T1780','T1776').replace('t1780_original_auth','t1776_original_auth'))
fn=lambda tree,name:next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name==name)
unchanged=['sources','attest','safe_events','growth_hooks','safe_failure','CurrentActiveEntry','main','aligned_fresh','run_growth']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
oldclass=fn(a,'build_session');newclass=deepcopy(fn(b,'build_session'))
method=next(n for n in ast.walk(newclass)if isinstance(n,ast.FunctionDef)and n.name=='prewrite')
added=[n for n in method.body if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Attribute)and n.value.func.attr=='recheck_unsent_recall'];assert len(added)==1
assert ast.unparse(added[0])=='self.segment.recheck_unsent_recall(self, s, body, dispatch=dispatch)'
index=method.body.index(added[0]);assert isinstance(method.body[index+1],ast.Assign) and ast.unparse(method.body[index+1]).startswith('proof = self.growth.prewrite(')
method.body.remove(added[0]);assert ast.dump(oldclass)==ast.dump(newclass)
assert r.BUDGET==dict(max_seconds=180,max_moves=0,max_attack=0,max_summon=0,max_recall=1,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
assert r.CAPS=={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/pets/recall':1}
extra,source=r.sources();assert len(r.reference.OPAQUE_EVIDENCE)==1 and not r.ROOT_REVIEWED
result=dict(status='root_fixed989_save_and_bounded_unsent_recall_reviewed',previous_game_epoch=989,latest_offline_epoch=990,actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,only_business_change='optional complete-proof unsent recall hook before original prewrite',wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1780/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
