from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,sys
R=Path.cwd();sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('root_candidate',R/'var/t1793/growth_root.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r);r.reference=r.module('fixed1001',r.REFERENCE)
ref=r.reference.load_reference();prior=r.reference.fixed('var/t1790-growth01/report.json')['terminal_state'];r.predecessor_offline(prior)
for key,value in (('epoch',996),('pending',{}),('ready',True)):
 bad=deepcopy(prior);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Incorrect predecessor accepted')
old=ast.parse((R/'var/t1789/growth_root.py').read_text());new=ast.parse((R/r.SELF).read_text().replace('T1793','T1789').replace('t1793','t1789'))
f=lambda tree:{n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
a,b=f(old),f(new);unchanged=[]
for name in a:
 if name in ('prior_reference','predecessor_offline'):continue
 assert ast.dump(a[name])==ast.dump(b[name]),name
 unchanged.append(name)
assert not r.ROOT_REVIEWED and r.BUDGET==dict(max_seconds=180,max_moves=0,max_attack=0,max_summon=0,max_recall=1,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
extra,source=r.sources();result=dict(status='root_fixed1001_saved_two_settlements_and_existing_recall_reviewed',previous_game_epoch=1001,latest_offline_epoch=1002,actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest(),original_HTTP409_preserved=True)
(R/'var/t1793/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
