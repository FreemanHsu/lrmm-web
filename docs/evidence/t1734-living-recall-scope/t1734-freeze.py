from pathlib import Path
import ast,difflib,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
names=['fireball_growth_once.py','fireball_growth_assets.py','fireball_growth_motion_ledger.py']
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def functions(s):
 out={}
 for n in ast.parse(s).body:
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):out[n.name]=ast.dump(n,include_attributes=False)
  elif isinstance(n,ast.ClassDef):
   for m in n.body:
    if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef)):out[n.name+'.'+m.name]=ast.dump(m,include_attributes=False)
 return out
changed={};pins={}
allowed={'fireball_growth_once.py':{'fresh_scope'},'fireball_growth_assets.py':{'GrowthAssets.__init__','GrowthAssets.check'},'fireball_growth_motion_ledger.py':{'MotionLedger.__init__','MotionLedger.from_checkpoint'}}
for name in names:
 original=(D/(name+'.before')).read_text();candidate=(D/name).read_text()
 a,b=functions(original),functions(candidate);changed[name]=[k for k in a if a[k]!=b.get(k)]
 assert set(changed[name])==allowed[name];assert set(b)-set(a)=={'_recall_source'}
 assert (R/'tests/browser'/name).read_text()==original,'Public source changed; do not overwrite baseline'
 (D/(name+'.patch')).write_text(''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),fromfile='a/tests/browser/'+name,tofile='b/tests/browser/'+name)))
 pins[name]={'before':sha(D/(name+'.before')),'candidate':sha(D/name)}
(D/'candidate-sha256.json').write_text(json.dumps(pins,indent=2)+'\n')
(D/'unchanged-default-functions.json').write_text(json.dumps(dict(changed=changed,added='_recall_source in each module',run_growth_once_identical=True,all_other_existing_function_AST_identical=True),indent=2)+'\n')
sources=['tests/browser/'+n for n in names]+['tests/browser/fireball_growth_motion.py','tests/browser/fireball_prerequisite_growth.py','tests/browser/test_pet_leaf_collection_live.py','tests/browser/test_pet_target_live.py','tests/browser/counter_learning_assets.py','gateway/gameplay.py','gateway/entry.py','gateway/pet_lifecycle.py','gateway/pet_view.py','gateway/pet_recall.py','gateway/owner_pet_session.py','var/t1635/fixture.py','var/t1619/check.py','var/t1715/check.py','var/t1711-growth01/report.json','var/t1711-growth01/packets.ndjson','var/t1711-growth01/growth-safe-events.json','var/t1730-growth01/report.json','var/t1730-growth01/packets.ndjson']
(D/'source-sha256.json').write_text(json.dumps({p:dict(sha256=sha(R/p),bytes=(R/p).stat().st_size)for p in sources},indent=2)+'\n')
print(json.dumps(pins,indent=2))
