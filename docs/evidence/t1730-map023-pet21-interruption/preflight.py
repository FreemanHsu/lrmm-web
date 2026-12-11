from pathlib import Path
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True
R=Path.cwd()
def module(name,p):
 spec=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
r=module('t1730_review_root','var/t1730/growth_root.py');r.reference=module('t1730_fixed946',r.REFERENCE)
r.predecessor_offline(json.loads((R/'var/t1726-growth01/report.json').read_text())['terminal_state'])
old=ast.parse((R/'var/t1726/growth_root.py').read_text());new=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','approach_growth','current_growth_targets','build_session','attest','safe_failure','sources','growth_hooks','run_growth','main']
for name in unchanged:
 a,b=fn(old,name),fn(new,name)
 if name=='main':
  for n in ast.walk(b):
   if isinstance(n,ast.keyword) and n.arg=='tool':
    assert isinstance(n.value,ast.Constant) and n.value.value=='T1730';n.value.value='T1726'
 assert ast.dump(a)==ast.dump(b),name
extra,source=r.sources();pins=json.loads(r.PINS.read_text());assert set(r.reference.PINS)<=set(pins)and all(p not in source for p in r.reference.OPAQUE_EVIDENCE)
for m in list(sys.modules.values()):
 p=getattr(m,'__file__',None)
 if p:
  p=Path(p).resolve()
  if p.is_relative_to(R)and not p.is_relative_to(R/'.venv')and p.suffix=='.py' and p!=Path(__file__).resolve():
   rel=str(p.relative_to(R));assert rel in source,(rel,'missing runtime source')
assert r.BUDGET['max_attack']==r.BUDGET['max_summon']==r.BUDGET['max_recall']==3 and r.BUDGET['max_seconds']==600 and r.BUDGET['max_moves']==4
result=dict(status='fixed946_unchanged_three_cycle_root_reviewed',source_count=len(source),source_sha256=hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest(),unchanged_functions=unchanged,previous_selected=946,previous_offline=947,actual_future=False,game_actions=0,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1730/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
