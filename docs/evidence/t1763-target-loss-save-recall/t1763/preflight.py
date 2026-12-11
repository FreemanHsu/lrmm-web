from pathlib import Path
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True;R=Path.cwd()
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
r=load('t1763_root','var/t1763/growth_root.py');r.reference=load('t1763_fixed966',r.REFERENCE)
t=r.reference.fixed('var/t1760-growth01/report.json')['terminal_state'];r.predecessor_offline(t)
from copy import deepcopy
for key,value in (('epoch',965),('pending',{}),('ready',True)):
 bad=deepcopy(t);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted: '+key)
a=ast.parse((R/'var/t1758/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text())
node=lambda tree,name:next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name==name)
unchanged=['sources','attest','safe_events','growth_hooks','build_session','safe_failure','CurrentActiveEntry','run_growth','main']
for name in unchanged:
 old,new=node(a,name),node(b,name)
 if name=='main':
  for n in ast.walk(new):
   if isinstance(n,ast.keyword)and n.arg=='tool':assert n.value.value=='T1763';n.value.value='T1758'
 assert ast.dump(old)==ast.dump(new),name
assert r.ROOT_REVIEWED is False
extra,source=r.sources();pins=json.loads(r.PINS.read_text());assert set(r.reference.PINS)<=set(pins)
assert not(set(source)&set(r.reference.OPAQUE_EVIDENCE))
for m in list(sys.modules.values()):
 p=getattr(m,'__file__',None)
 if p:
  p=Path(p).resolve()
  if p.is_relative_to(R)and not p.is_relative_to(R/'.venv')and p.suffix=='.py'and p!=Path(__file__).resolve():assert str(p.relative_to(R))in source,p
assert r.BUDGET==dict(max_seconds=180,max_moves=0,max_attack=0,max_summon=0,max_recall=1,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
assert r.CAPS=={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/pets/recall':1}
result=dict(status='root_fixed966_normal_recall_integration_reviewed',actual_future=False,game_actions=0,source_count=len(source),opaque_count=len(r.reference.OPAQUE_EVIDENCE),unchanged_functions=unchanged,previous_online=966,previous_offline=967,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1763/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
