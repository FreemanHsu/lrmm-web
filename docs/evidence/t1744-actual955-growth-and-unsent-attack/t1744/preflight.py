from pathlib import Path
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True;R=Path.cwd()
def module(name,p):
 spec=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
r=module('t1744_review_root','var/t1744/growth_root.py');r.reference=module('t1744_fixed952',r.REFERENCE)
r.predecessor_offline(json.loads((R/'var/t1740-growth01/report.json').read_text())['terminal_state'])
a=ast.parse((R/'var/t1730/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','approach_growth','current_growth_targets','attest','safe_failure','sources','growth_hooks']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
for n in ast.walk(fn(b,'main')):
 if isinstance(n,ast.keyword)and n.arg=='tool':assert n.value.value=='T1744';n.value.value='T1730'
assert ast.dump(fn(a,'main'))==ast.dump(fn(b,'main'))
newbuild=fn(b,'build_session');prewrite=next(n for n in ast.walk(newbuild)if isinstance(n,ast.FunctionDef)and n.name=='prewrite')
found=[n for n in prewrite.body if isinstance(n,ast.If)and ast.unparse(n.test)=="kind == 'summon'"];assert len(found)==1;prewrite.body.remove(found[0]);assert ast.dump(newbuild)==ast.dump(fn(a,'build_session'))
newrun=fn(b,'run_growth');loop=next(n for n in newrun.body if isinstance(n,ast.For));first=loop.body.pop(0);assert isinstance(first,ast.If)and '360000'in ast.unparse(first.test)and '240'in ast.unparse(first.test);assert ast.dump(newrun)==ast.dump(fn(a,'run_growth'))
extra,source=r.sources();pins=json.loads(r.PINS.read_text());assert set(r.reference.PINS)<=set(pins)and all(p not in source for p in r.reference.OPAQUE_EVIDENCE)
for m in list(sys.modules.values()):
 p=getattr(m,'__file__',None)
 if p:
  p=Path(p).resolve()
  if p.is_relative_to(R)and not p.is_relative_to(R/'.venv')and p.suffix=='.py'and p!=Path(__file__).resolve():assert str(p.relative_to(R))in source,p
assert r.ROOT_REVIEWED is True and r.BUDGET==dict(max_seconds=600,max_moves=4,max_attack=3,max_summon=3,max_recall=3,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
result=dict(status='root_fixed952_recover_before_attack_three_cycle_reviewed',source_count=len(source),opaque_count=len(r.reference.OPAQUE_EVIDENCE),unchanged_functions=unchanged,only_root_behavior_changes='six-pocket iteration and summon arm/dispatch timing admission',previous_selected=952,previous_offline=953,actual_future=False,game_actions=0,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1744/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
