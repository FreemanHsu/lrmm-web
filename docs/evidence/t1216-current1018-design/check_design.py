"""Finite pure matcher/query design checks; never imports transport."""
import copy,hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;sys.path.insert(0,str(OUT))
import matcher_design as m
base=[list(m.EXPECTED_ROW)];assert m.matches(base)
checks=['exact original1x51 accepted']
def reject(name,value):
 assert m.matches(value)is False,name
 checks.append(name)
reject('missing row',[]);reject('duplicate/extra row',base+copy.deepcopy(base))
reject('non-list outer',tuple(base));reject('non-list row',[tuple(base[0])])
reject('missing column',[base[0][:-1]]);reject('extra column',[base[0]+[0]])
for name,field,value in [('bool zero','duration',False),('float equivalent','maxCnt',999.0),('numeric string','idx','1018'),('NULL sentinel','require_value',-1),('wrong identity','idx',1027),('wrong subtype','equip_type',5),('changed guarantee bit','restrict_type',66),('changed ordinary generation','make_synergy_level',1),('duplicate masked row count','item_count',2),('extra effect row','effect1018_count',1)]:
 row=copy.deepcopy(base);row[0][m.FIELDS.index(field)]=value;reject(name,row)
assert m.QUERY==(OUT/'query.sql').read_text().rstrip('\n')
assert m.QUERY.startswith('SELECT ')and m.QUERY.endswith('ORDER BY i.idx LIMIT 2;')and len(m.QUERY.encode())==1565
assert m.QUERY.count('1018')==3 and '9004'not in m.QUERY and 'U_Data'not in m.QUERY
assert all(token not in m.QUERY.upper()for token in ('INSERT ','UPDATE ','DELETE ','CALL ',' INTO ','--','/*','UNION '))
assert hashlib.sha256(m.QUERY.encode()).hexdigest()=='ebb762aa7243441f64b6899a5feb731fa318844755b2ce4751cc5c66cdf635fb'
checks.append('exact single1018 SELECT shape/SHA and no extra identity')
result=dict(status='pass',actual_queries=0,credential_reads=0,checks=checks,count=len(checks),limits='Pure design only; no SQL grammar execution, current configuration or console lease tested')
(OUT/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
