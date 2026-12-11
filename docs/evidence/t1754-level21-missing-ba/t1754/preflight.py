from pathlib import Path
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True;R=Path.cwd()
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1754_root','var/t1754/growth_root.py');r.reference=module('t1754_completed959',r.REFERENCE)
f=r.reference.REFERENCE.files
terminal=r.reference.fixed(f['report'])['terminal_state'];r.predecessor_offline(terminal)
from copy import deepcopy
for key,value in (('epoch',958),('pending',{}),('ready',True)):
 bad=deepcopy(terminal);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted: '+key)
a=ast.parse((R/'var/t1752/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','approach_growth','current_growth_targets','attest','safe_failure','sources','growth_hooks','run_growth','build_session']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
for n in ast.walk(fn(b,'main')):
 if isinstance(n,ast.keyword)and n.arg=='tool':assert n.value.value=='T1754';n.value.value='T1752'
assert ast.dump(fn(a,'main'))==ast.dump(fn(b,'main'))
extra,source=r.sources();pins=json.loads(r.PINS.read_text());assert set(r.reference.PINS)<=set(pins)and not(set(source)&set(r.reference.OPAQUE_EVIDENCE))
assert len(r.reference.OPAQUE_EVIDENCE)==1
for m in list(sys.modules.values()):
 p=getattr(m,'__file__',None)
 if p:
  p=Path(p).resolve()
  if p.is_relative_to(R)and not p.is_relative_to(R/'.venv')and p.suffix=='.py'and p!=Path(__file__).resolve():assert str(p.relative_to(R))in source,p
assert r.ROOT_REVIEWED is False and r.BUDGET==dict(max_seconds=600,max_moves=4,max_attack=3,max_summon=3,max_recall=3,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
result=dict(status='root_completed959_growth_reference_integration_reviewed',actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,only_behavior_change='Reuse pinned completed-growth reference; all business and geometry gates unchanged',previous_online=959,previous_offline=960,historical_opaque_rehashed=False,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1754/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
