"""Finite independent pure matcher probe; no SQL, imports from transport, or actual query rows."""
from pathlib import Path
from copy import deepcopy
import ast,hashlib,json
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1238'
p=ROOT/'var/t1237/selected_save_matcher.py';raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
assert digest=='aaf7112e24ef6b813740706e30b51c4fd322b12c182734cf3aae9c96137c3f2c'
tree=ast.parse(raw);assert all(isinstance(n,(ast.Expr,ast.Assign,ast.FunctionDef))for n in tree.body)
ns={};exec(compile(tree,str(p),'exec'),ns)
q=(ROOT/'docs/evidence/t1232-selected-save-design/query.sql').read_text().rstrip('\n');assert ns['QUERY']==q and ns['ALLOWED_QUERIES']==(q,)
# Synthetic exact fields matching the root-reported actual outcome, not SQL or independently replayed actual evidence.
e={'final_gold':4164079835,'material':dict(slot=14,item=1018,count=93,option=0,option_level=0,duration=0,synergy=0,synergy_level=0),'target':dict(slot=6,item=9004,count=1,option=8,option_level=10,duration=0,synergy=194,synergy_level=25)}
def rows(e):
 m=e['material'];n=1+int(m is not None);prefix=[1,0,0,e['final_gold'],1,n,int(m is not None),m['count']if m else 0,1]
 return [prefix+[socket,r['slot']]+[r[k]for k in ns['FIELDS']]+[0]for socket,r in ([(0,m)]if m else[])+[(2,e['target'])]]
r=rows(e);original=deepcopy((r,e));checks=[]
def check(name,v):assert v,name;checks.append(name)
check('two complete records',ns['matching_rows'](r,e));check('order-independent',ns['matching_rows'](r[::-1],e))
for key,col,val in [('owner',0,2),('order',1,1),('type',2,1),('gold',3,0),('duplicatehero',4,2),('hiddenextra',5,3),('hiddenstack',6,2),('amount',7,94),('collision',8,2),('wrongsocket',9,2),('wrongslot',10,13),('item',11,9004),('sourcecount',12,94),('nullaux',16,-1),('bool',0,True),('float',3,float(e['final_gold']))]:
 b=deepcopy(r);b[0][col]=val;check(key,not ns['matching_rows'](b,e))
check('duplicateaddress',not ns['matching_rows']([r[0],r[0]],e));check('thirdrow',not ns['matching_rows'](r+[r[1]],e));check('missingtarget',not ns['matching_rows'](r[:1],e))
for serial in (0,(1<<64)-1):
 b=deepcopy(r)
 for x in b:x[-1]=serial
 check('serial '+str(serial),ns['matching_rows'](b,e)and all(x['serial_decimal']==str(serial)for x in ns['serial_observations'](b,e)))
for serial in (-1,1<<64,True):
 b=deepcopy(r);b[-1][-1]=serial;check('bad serial '+str(serial),not ns['matching_rows'](b,e))
last=deepcopy(e);last['material']=None;lastrows=rows(last)
check('last material absent',ns['matching_rows'](lastrows,last));lastrows[0][6]=1;check('last material hidden row',not ns['matching_rows'](lastrows,last))
dynamic=deepcopy(e);dynamic['material']['slot']=79;check('dynamic source',ns['matching_rows'](rows(dynamic),dynamic));check('inputs unmodified',(r,e)==original)
(OUT/'matcher-reviewed.py').write_bytes(raw)
(OUT/'matcher-probe.json').write_text(json.dumps(dict(matcher_sha256=digest,checks=checks,count=len(checks),passed=True,sql_rows='synthetic only',query_executed=False),indent=2)+'\n')
print('PASS',len(checks),'finite pure-matcher assertions; original pinned source unchanged')
