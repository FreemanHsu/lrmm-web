"""Only corrected offline predicates and immutable local lease; no wrapper execution."""
import ast
from copy import deepcopy
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
p=ROOT/'var/t1377_stop_preflight.py';tree=ast.parse(p.read_text())
assertions=[n for n in ast.walk(tree) if isinstance(n,ast.Assert) and any(isinstance(q,ast.Name) and q.id in ('s','released','latest_lease') for q in ast.walk(n.test))]
assert len(assertions)==6
leasepath=ROOT/'var/t1372-current-configuration01-lease.json';released=json.loads(leasepath.read_text());base=released['before']
def accepted(s,r=released):
 ns={'s':s,'released':r,'latest_lease':leasepath,'sha':lambda p:hashlib.sha256(p.read_bytes()).hexdigest()}
 return all(eval(compile(ast.Expression(n.test),'<pure corrected predicates>','eval'),ns) for n in assertions)
assert accepted(base)
cases=[]
for key in ('epoch','entry_generation','retry'):
 s=deepcopy(base);s[key]+=1;assert not accepted(s);cases.append(key)
s=deepcopy(base);s['transport']['last_close']['complete']=False;assert not accepted(s);cases.append('incomplete_close')
s=deepcopy(base);s['transport']['last_close']['roles']=[];assert not accepted(s);cases.append('close_roles')
r=deepcopy(released);r['status']='active';assert not accepted(base,r);cases.append('lease_not_released')
result={'status':'corrected_preflight_predicates_verified','actual_archived850_accepted':True,'mutations_rejected':cases,'preflight_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lease_sha256':hashlib.sha256(leasepath.read_bytes()).hexdigest(),'scope':'archived local state only, no current service check'}
(OUT/'checks-final.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
