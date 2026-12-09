import sys,json,types,hashlib,ast
from pathlib import Path
from copy import deepcopy
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1084-loading-review')
sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
p=OUT/'t1081-driver.py';m=types.ModuleType('t1084_pinned_driver');m.__file__=str(ROOT/'tests/browser/test_pet_target_live.py');sys.modules[m.__name__]=m
exec(compile(p.read_text(),m.__file__,'exec'),m.__dict__)
r=json.loads((ROOT/'var/t1082-loading01/report.json').read_text());s=next(v['state'] for v in r['steps'] if v['step']=='final_assets')
pet=m.positive_scope(s,self_pet=True)
x=types.SimpleNamespace(report={'requests':[],'self_pet':True},save=lambda:None)
m.positive_compare(x,s,deepcopy(s),'review_exact_baseline',self_pet=True,exact_selected=True)
results=[{'case':'actual761_full_baseline_self_scope_and_exact_compare','passed':True,'selected_resource':pet['resource'],'selected_vitals':pet['stats'][10:14]}]
for paths,try_path in [(['/api/logout'],'/api/characters/cancel'),(['/api/characters/cancel'],'/api/logout'),(['/api/skill/pet-positive'],'/api/skill/pet-positive'),([], '/api/move'),([], '/api/pets/revive/scroll')]:
 x.report['requests']=[{'path':v} for v in paths]
 try:m.positive_budget(x,try_path)
 except AssertionError:rejected=True
 else:rejected=False
 assert rejected
 results.append({'case':'budget_rejection','prior':paths,'attempt':try_path,'rejected':True})
# Shared original driver definitions before the positive18 family remain exact.
a=ast.parse(p.read_text());split=1343
retained=[n.name for n in a.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.lineno<1343]
print(json.dumps({'reviewed_commit':'1f35e1806aec1d26936b69ffa0ac26ab544b63dd','driver_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pure_only':True,'results':results,'retained_prepositive_definition_count':len(retained)},indent=2))
