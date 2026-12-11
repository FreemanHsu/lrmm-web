from pathlib import Path
from copy import deepcopy
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1787_root','var/t1787/growth_root.py');r.reference=module('t1787_ref',r.REFERENCE);ref=r.reference.load_reference();terminal=r.reference.fixed(r.reference.REFERENCE.files['report'])['terminal_state'];r.predecessor_offline(terminal)
assert ref['root_acceptance_verified']and ref['state']['epoch']==995 and ref['state']['world']['player']['experience']=='94539'and ref['state']['world']['pets']['1:1']['stats'][10:14]==[211,62,211,62]
for key,value in (('epoch',994),('retry',terminal['retry']+1),('pending',{}),('ready',True)):
 bad=deepcopy(terminal);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted')
from test_slot2_completed_growth_reference import future
s,rows,clocks=future(ref);proof=r.reference.compare_fresh(s,rows,**clocks);assert proof['full_assets_verified']and not proof['persistence_verified']
a=ast.parse((R/'var/t1771/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text().replace('t1787','t1771').replace('T1787','T1771'));fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=[n.name for n in a.body if isinstance(n,ast.FunctionDef)and n.name not in ('prior_reference','predecessor_offline')]
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
extra,source=r.sources();assert len(r.reference.OPAQUE_EVIDENCE)==1 and r.ROOT_REVIEWED is False
assert r.DEPLOYMENT_PURPOSE=='T1774 reviewed BA0..3 capture; own loopback only'
result=dict(status='root_completed995_reference_and_unchanged_growth_reviewed',actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,previous_game_epoch=995,previous_offline=996,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1787/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
