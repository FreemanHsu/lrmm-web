from pathlib import Path
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True;R=Path.cwd()
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1752_root','var/t1752/growth_root.py');r.reference=module('t1752_fixed957',r.REFERENCE)
r.predecessor_offline(json.loads((R/'var/t1750-growth01/report.json').read_text())['terminal_state'])
a=ast.parse((R/'var/t1744/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','approach_growth','current_growth_targets','attest','safe_failure','sources','growth_hooks','run_growth']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
for n in ast.walk(fn(b,'main')):
 if isinstance(n,ast.keyword)and n.arg=='tool':assert n.value.value=='T1752';n.value.value='T1744'
assert ast.dump(fn(a,'main'))==ast.dump(fn(b,'main'))
build=fn(b,'build_session');pre=next(n for n in ast.walk(build)if isinstance(n,ast.FunctionDef)and n.name=='prewrite');branch=next(n for n in ast.walk(pre)if isinstance(n,ast.If)and ast.unparse(n.test)=="kind == 'attack'")
assert "attack_geometry_candidates"in ast.unparse(branch.body[2])and ast.unparse(branch.body[3])=='self.save()';del branch.body[2:4]
assert ast.dump(build)==ast.dump(fn(a,'build_session'))
extra,source=r.sources();pins=json.loads(r.PINS.read_text());assert set(r.reference.PINS)<=set(pins)and not(set(source)&set(r.reference.OPAQUE_EVIDENCE))
for m in list(sys.modules.values()):
 p=getattr(m,'__file__',None)
 if p:
  p=Path(p).resolve()
  if p.is_relative_to(R)and not p.is_relative_to(R/'.venv')and p.suffix=='.py'and p!=Path(__file__).resolve():assert str(p.relative_to(R))in source,p
assert r.ROOT_REVIEWED is True and r.BUDGET==dict(max_seconds=600,max_moves=4,max_attack=3,max_summon=3,max_recall=3,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
result=dict(status='root_fixed957_growth_with_original_geometry_diagnostics_reviewed',actual_future=False,source_count=len(source),opaque_count=len(r.reference.OPAQUE_EVIDENCE),unchanged_functions=unchanged,only_behavior_change='Record actual arm/dispatch geometry before the unchanged refusal gate',previous_online=957,previous_offline=958,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1752/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
