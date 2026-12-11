from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,sys
R=Path.cwd();sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('root_candidate',R/'var/t1785/growth_root.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r);r.reference=r.module('completed993',r.REFERENCE)
ref=r.reference.load_reference();prior=r.reference.fixed(r.reference.REFERENCE.files['report'])['terminal_state'];r.predecessor_offline(prior)
for k,v in (('epoch',992),('pending',{}),('ready',True)):
 bad=deepcopy(prior);bad[k]=v
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Incorrect predecessor accepted')
a=ast.parse((R/'var/t1782/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text().replace('T1785','T1782').replace('t1785_original_auth','t1782_original_auth'))
fn=lambda tree,name:next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name==name)
for name in ('sources','attest','safe_events','safe_failure','aligned_fresh'):
 assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
oldclass=next(n for n in fn(a,'build_session').body if isinstance(n,ast.ClassDef));newclass=next(n for n in fn(b,'build_session').body if isinstance(n,ast.ClassDef))
for oldmethod in oldclass.body:
 if oldmethod.name in ('snapshot','prewrite'):continue
 assert ast.dump(oldmethod)==ast.dump(next(n for n in newclass.body if n.name==oldmethod.name)),oldmethod.name
assert r.BUDGET==dict(max_seconds=360,max_moves=0,max_attack=0,max_summon=1,max_recall=1,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
assert r.CAPS=={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/pets/recall':1,'/api/pets/summon':1}
# Exact changed method source is retained for independent review. No other
# authentication, cleanup, route guard or runtime source behavior changed.
changed={name:ast.unparse(fn(b,name))for name in ('growth_hooks','run_growth','main')}
changed.update({name:ast.unparse(next(n for n in newclass.body if n.name==name))for name in ('snapshot','prewrite')})
assert "prepared_active=False, cycle_index=0, map_id='023', recovery_only=True"in changed['run_growth']
assert "result['attack_count'] == 0"in changed['run_growth']and "not result.get('attack')"in changed['run_growth']
assert "< 300000"in changed['prewrite']and "< 30000"in changed['prewrite']
assert 'seconds=360'in changed['main']and '<= 360000'in changed['main']
assert not r.ROOT_REVIEWED
extra,source=r.sources();proof=dict(status='root_completed993_noncombat_recovery_candidate_reviewed',source_count=len(source),opaque_count=len(r.reference.OPAQUE_EVIDENCE),before_offline_epoch=994,actual_future=False,auth_cleanup_and_safe_event_functions_unchanged=True,scope=r.BUDGET,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest(),reviewed_methods=changed)
(R/'var/t1785/root-check.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps({k:v for k,v in proof.items()if k!='reviewed_methods'}))
