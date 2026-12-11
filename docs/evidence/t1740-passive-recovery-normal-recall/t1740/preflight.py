from pathlib import Path
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True
R=Path.cwd()
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
r=load('t1740_root','var/t1740/growth_root.py');r.reference=load('t1740_fixed950',r.REFERENCE)
r.predecessor_offline(json.loads((R/'var/t1736-growth01/report.json').read_text())['terminal_state'])
a=ast.parse((R/'var/t1736/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text())
node=lambda tree,name:next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name==name)
unchanged=['sources','attest','safe_events','safe_failure','CurrentActiveEntry']
for name in unchanged:assert ast.dump(node(a,name))==ast.dump(node(b,name)),name
assert r.ROOT_REVIEWED is True
assert r.BUDGET==dict(max_seconds=300,max_moves=0,max_attack=0,max_summon=0,max_recall=1,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
assert r.CAPS=={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/pets/recall':1}
extra,source=r.sources();pins=json.loads(r.PINS.read_text());assert set(r.reference.PINS)<=set(pins)
assert not(set(source)&set(r.reference.OPAQUE_EVIDENCE))
for m in list(sys.modules.values()):
 p=getattr(m,'__file__',None)
 if p:
  p=Path(p).resolve()
  if p.is_relative_to(R)and not p.is_relative_to(R/'.venv')and p.suffix=='.py'and p!=Path(__file__).resolve():assert str(p.relative_to(R))in source,p
result=dict(status='root_strict950_passive_recovery_and_one_recall_reviewed',actual_future=False,game_actions=0,source_count=len(source),opaque_count=len(r.reference.OPAQUE_EVIDENCE),unchanged_functions=unchanged,previous_online=950,previous_offline=951,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest(),diff_review='root-vs1736.diff',independent_review='var/t1739/APPENDUM.md',passive_max_ms=120000,whole_max_ms=300000,recall_start_before_ms=150000,recall_lease_remaining_min_seconds=150)
(R/'var/t1740/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
