from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1420'
p=ROOT/'tests/browser/counter_learning_assets.py';old=p.read_text();new=(OUT/'counter_learning_assets.py').read_text();base=json.loads((OUT/'base-source.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==base['sha256']
a,b=ast.parse(old),ast.parse(new)
functions=lambda tree:{n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
x,y=functions(a),functions(b);allowed={'entry','learning_proof','CounterLearningAssets'}
assert set(y)-set(x)=={'learned_skill'} and not(set(x)-set(y))
assert all(x[k]==y[k]for k in x if k not in allowed)
assert next(n.value for n in a.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='NEW_SKILL'for v in n.targets)) is not None
out=dict(status='bounded_candidate_scope_verified',unchanged_functions=sorted(set(x)-allowed),changed_functions=sorted(allowed),added_functions=['learned_skill'],public_source_sha256=base['sha256'],candidate_sha256=hashlib.sha256(new.encode()).hexdigest())
(OUT/'scope-check.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
