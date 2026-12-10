"""Static signature/import closure only; never import wrapper or asset module."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
asset=ROOT/'var/t1149_root_assets.py';wrapper=ROOT/'var/t1149_root_runner01.py'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(asset)=='e7dc57b14353c964552179f20a82bfdcbbcc2b7cda4b6608d371cc6895d747e6'
assert sha(wrapper)=='b1c98870a6ac67fbe27942bf4314e36146bcdf0f6b8e267537eaec37704efb7b'
a=ast.parse(asset.read_text());w=ast.parse(wrapper.read_text())
f=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name=='asset_observation')
assert [v.arg for v in f.args.args]==['initial','previous','state','receipt']
assert [v.arg for v in f.args.kwonlyargs]==['known_equip_receipt'] and f.args.kw_defaults==[None]
assert len(f.args.defaults)==1 and isinstance(f.args.defaults[0],ast.Constant) and f.args.defaults[0].value is None
calls=[n for n in ast.walk(w) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='assets' and n.func.attr=='asset_observation']
assert len(calls)==1 and len(calls[0].args)==4 and [k.arg for k in calls[0].keywords]==['known_equip_receipt']
assert isinstance(calls[0].keywords[0].value,ast.Name) and calls[0].keywords[0].value.id=='KNOWN_EQUIP_RECEIPT'
prior=json.loads((OUT/'source-check-01.json').read_text());explicit=set(prior['explicit_sources'])
assert all((ROOT/p).is_file() for p in explicit)
covered=explicit|{str(p.relative_to(ROOT)) for folder in ('gateway','web') for p in (ROOT/folder).glob('*') if p.suffix in ('.py','.js','.html','.css')}
covered|={'tests/browser/live_owned_session.py','tests/browser/test_mp_consumable_live.py','tests/browser/live_navigation.js','web/navigation.js'}
roots=[ROOT/'tests/browser',ROOT/'gateway',ROOT]
def resolve(name):
 for base in roots:
  p=base/(name.replace('.','/')+'.py')
  if p.is_file():return p
  p=base/name.replace('.','/')/'__init__.py'
  if p.is_file():return p
 return None
pending=[asset];seen={};external=set()
while pending:
 p=pending.pop()
 if p in seen:continue
 t=ast.parse(p.read_text());deps=set()
 for n in ast.walk(t):
  if isinstance(n,ast.Import):deps.update(v.name for v in n.names)
  elif isinstance(n,ast.ImportFrom):
   assert not n.level,('relative import requires explicit resolution',p,n.lineno)
   if n.module:deps.add(n.module)
 seen[p]=sorted(deps)
 for name in deps:
  q=resolve(name)
  if q is not None:pending.append(q)
  else:external.add(name)
missing=[str(p.relative_to(ROOT)) for p in seen if str(p.relative_to(ROOT)) not in covered]
assert not missing,missing
result={'scope':'static_signature_and_project_import_closure_only_no_asset_execution',
 'wrapper_sha256':sha(wrapper),'asset_sha256':sha(asset),'call_line':calls[0].lineno,'signature_line':f.lineno,
 'signature_matches':True,'explicit_sources_now_all_exist':True,'previous_pending_resolved':prior['pending_not_product_failure'],
 'project_import_closure_count':len(seen),'project_import_closure_sha256':{str(p.relative_to(ROOT)):sha(p) for p in sorted(seen)},
 'uncovered_project_imports':missing,'nonproject_import_names':sorted(external),
 'coverage_rule':'existing source_hashes gateway/web immediate source files plus explicit wrapper/flow dependencies',
 'not_checked':['asset behavior matrix','dynamic runtime imports','main','attest','network','lease','live actions']}
(OUT/'assets-static-02.json').write_text(json.dumps(result,indent=2)+'\n')
print('asset signature matches; project imports covered:',len(seen),'uncovered:',missing)
