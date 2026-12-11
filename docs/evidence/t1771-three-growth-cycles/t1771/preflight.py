from pathlib import Path
from copy import deepcopy
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1771_root','var/t1771/growth_root.py');r.reference=module('t1771_ref',r.REFERENCE);ref=r.reference.load_reference();terminal=r.reference.fixed(r.reference.REFERENCE.files['report'])['terminal_state'];r.predecessor_offline(terminal)
assert ref['root_acceptance_verified']and ref['state']['epoch']==982 and ref['state']['world']['player']['experience']=='89339'
for key,value in (('epoch',981),('retry',0),('pending',{}),('ready',True)):
 bad=deepcopy(terminal);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted')
from test_slot2_completed_growth_reference import future
s,rows,clocks=future(ref);proof=r.reference.compare_fresh(s,rows,**clocks);assert proof['full_assets_verified']and not proof['persistence_verified']
a=ast.parse((R/'var/t1770/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text().replace('t1771','t1770').replace('T1771','T1770'));fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=[n.name for n in a.body if isinstance(n,ast.FunctionDef)and n.name!='predecessor_offline']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
extra,source=r.sources();assert len(r.reference.OPAQUE_EVIDENCE)==1 and r.ROOT_REVIEWED is False
result=dict(status='root_completed982_reference_and_unchanged_growth_reviewed',actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,previous_game_epoch=982,previous_offline=983,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1771/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
