"""T1242 static SQL shape and pure-matcher review only; no SQL engine/transport."""
import ast,hashlib,json,re
from pathlib import Path
from copy import deepcopy
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1242'
p=ROOT/'var/t1241/matcher_design.py';raw=p.read_bytes();tree=ast.parse(raw)
assert all(isinstance(x,(ast.Expr,ast.Assign,ast.FunctionDef))for x in tree.body)
assert not any(isinstance(x,(ast.Import,ast.ImportFrom))for x in ast.walk(tree))
for x in tree.body:
 if isinstance(x,ast.Assign):assert not any(isinstance(n,ast.Call)for n in ast.walk(x))
ns={};exec(compile(tree,str(p),'exec'),ns);q=(ROOT/'var/t1241/query.sql').read_text().rstrip('\n');assert ns['QUERY']==q and ns['ALLOWED_QUERIES']==(q,)
f=json.loads((ROOT/'var/t1240/configuration-fields.json').read_text());orig=json.loads((ROOT/'var/t1240/evidence.json').read_text())
item1027=[int(f['item1027']['expected_numeric_fields'][k])for k in ns['BRANCH_COLUMNS']['12410'][1:50]]
item9003=[int(orig['item9003']['fields'][k])for k in f['item9003']['fields']]
expected=[[12410,*item1027,1,0],[12411,*item9003,1,*([0]*32)],[12412,0,orig['checks']['hero_mask'],1,*([0]*48)]]
assert len(item1027)==49 and len(item9003)==18 and all(len(r)==52 for r in expected)
assert [tuple(r)for r in expected]==list(ns['EXPECTED_ROWS'])
# Independently parse each literal data SELECT list by parenthesis level.
branches=[]
for marker,tail in ((12410,' FROM S_Data.s_item i WHERE i.idx=1027'),(12411,' FROM S_Data.s_item i WHERE i.idx=9003'),(12412,' FROM S_Data.s_hero h WHERE h.type=0')):
 start=q.index('SELECT '+str(marker)+' AS marker')+7;end=q.index(tail,start);fragment=q[start:end]
 depth=0;quote=None;at=0;parts=[]
 for i,c in enumerate(fragment):
  if quote:
   if c==quote:quote=None
  elif c in "'`":quote=c
  elif c=='(':depth+=1
  elif c==')':depth-=1
  elif c==','and depth==0:parts.append(fragment[at:i]);at=i+1
 parts.append(fragment[at:]);assert depth==0 and len(parts)==52
 aliases=[re.search(r' AS (marker|v[0-9]{2})$',s)[1]for s in parts]
 assert aliases==['marker']+['v'+str(i).zfill(2)for i in range(1,52)]
 count=49 if marker==12410 else 18 if marker==12411 else 2
 prefix='i'if marker!=12412 else'h';fields=ns['BRANCH_COLUMNS'][str(marker)][1:count+1]
 assert parts[1:count+1]==[f'COALESCE({prefix}.`{field}`,-1) AS v{i:02}'for i,field in enumerate(fields,1)]
 pad=0 if marker==12410 else 32 if marker==12411 else 48
 if pad:assert all(s==f'0 AS v{i:02}'for i,s in enumerate(parts[-pad:],52-pad))
 branches.append(dict(marker=marker,width=52,fields=fields,padding=pad))
assert q.count(' UNION ALL ')==2 and q.count('LIMIT 2')==6 and q.endswith(' ORDER BY marker LIMIT 4;')
assert q.count(';')==1 and len(q.encode())<12000 and not any(x in q for x in ('gamedata','u_hero','u_item','information_schema','\n','\r','\0','9004','1018'))
checks=[]
def check(n,v):assert v,n;checks.append(n)
base=deepcopy(expected);check('original fields',ns['matches'](base));check('order independent',ns['matches'](base[::-1]))
for name,rows in [('missing',base[:2]),('duplicate',[base[0],base[0],base[2]]),('overflow',base+[base[0]]),('wrongwidth',[base[0][:-1],*base[1:]])]:check(name,not ns['matches'](rows))
for name,ri,ci,value in [('1027NULL',0,47,-1),('9003NULL',1,7,-1),('heroNULL',2,2,-1),('hidden1027duplicate',0,50,2),('hidden9003duplicate',1,19,2),('hiddenheroduplicate',2,3,2),('unexpectedEffect',0,51,1),('providerMismatch',1,8,6),('heroMask',2,2,0),('padding9003',1,51,1),('paddingHero',2,4,1),('bool',0,50,True),('float',2,2,float(base[2][2])),('string',0,1,'1027'),('null',0,2,None),('u32Overflow',0,2,1<<32)]:
 rows=deepcopy(base);rows[ri][ci]=value;check(name,not ns['matches'](rows))
check('nonmutation',base==expected)
result=dict(matcher_sha256=hashlib.sha256(raw).hexdigest(),query_sha256=hashlib.sha256(q.encode()).hexdigest(),query_bytes=len(q.encode()),branches=branches,checks=checks,checks_passed=len(checks),sql_executed=False,legacy_syntax='static review only; derived noncorrelated UNION ALL and LIMIT, no CTE/window/lateral or LIMIT inside IN/ALL/ANY/SOME')
(OUT/'probe.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'matcher-reviewed.py').write_bytes(raw)
print('PASS',len(checks),'finite independent matcher checks; three exact52-column branches and original fields; no SQL execution')
