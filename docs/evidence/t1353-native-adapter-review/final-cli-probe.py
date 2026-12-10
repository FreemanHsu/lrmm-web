"""Evaluate only the mode predicate AST, never bridge/main/asyncio.run."""
import ast,hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace
root=Path('/Users/jun/Repos/lrmm-web');p=root/'gateway/bridge.py';b=p.read_bytes();tree=ast.parse(b)
choices=[n for n in ast.walk(tree) if isinstance(n,ast.If) and isinstance(n.test,(ast.Attribute,ast.Compare)) and 'observe_vitals' in ast.unparse(n.test)]
assert len(choices)==1
predicate=compile(ast.Expression(choices[0].test),str(p),'eval')
cases=[]
for value in (None,'','synthetic-journal.ndjson'):
 chosen=bool(eval(predicate,{'args':SimpleNamespace(observe_vitals=value)}))
 cases.append({'argument':value,'selected_passive_branch':chosen})
result={'source_sha256':hashlib.sha256(b).hexdigest(),'predicate':ast.unparse(choices[0].test),'cases':cases,'no_code_beyond_predicate_executed':True}
label=sys.argv[1] if len(sys.argv)>1 else '01'
(root/f'var/t1353/final-cli-{label}.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
