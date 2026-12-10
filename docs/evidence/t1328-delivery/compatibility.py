"""Snapshot pure six-mode outputs; no credentials/SQL/main invocation."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tools'))
import check_enchant_configuration as d
result={}
for item in range(875,881):
 source,query,fields,expected=d.configuration(**({}if item==875 else {f'material{item}':True}))
 result[str(item)]=dict(source=str(source.relative_to(ROOT)),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),query=query,fields=fields,expected=expected)
p=ROOT/'var/t1328/old-outputs.json'
if p.exists():
 assert json.loads(p.read_text())==result;print('Six old mode complete source/query/field/expected outputs unchanged')
else:p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Saved six old mode complete outputs')
print(json.dumps({i:[hashlib.sha256(x['query'].encode()).hexdigest(),hashlib.sha256(json.dumps([x['fields'],x['expected']],separators=(',',':')).encode()).hexdigest()]for i,x in result.items()}))
