"""T1214: AST-only extraction of real matcher/parser, no module import or I/O boundary calls."""
import argparse,ast,contextlib,copy,hashlib,io,json,sys
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web')
OUT=ROOT/'var/t1214'
p=Path(sys.argv[1]) if len(sys.argv)>1 else OUT/'candidate-before.py'
source=p.read_text();tree=ast.parse(source);old=ast.parse((ROOT/'tools/check_enchant_result_save.py').read_text())
results=[]
def check(name,condition):
 results.append({'case':name,'passed':bool(condition)})
def functions(t):return {n.name:n for n in t.body if isinstance(n,ast.FunctionDef)}
def constants(t):return {n.targets[0].id:n for n in t.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
f=functions(tree);of=functions(old);c=constants(tree);oc=constants(old)
for name,n in of.items():
 if name!='main':check('old function unchanged: '+name,ast.dump(n)==ast.dump(f[name]))
for name in ['QUERY','RANDOM_QUERY','OPTION_QUERY','REFINED_QUERY','WEAR_QUERY']:
 check('old SQL AST unchanged: '+name,ast.dump(c[name])==ast.dump(oc[name]))
query=ast.literal_eval(c['EVASION_QUERY'].value);cols=ast.literal_eval(c['EVASION_COLUMNS'].value)
check('fixed SQL byte-for-byte T1203',query.encode()==(ROOT/'docs/evidence/t1203-review/selected877-query.sql').read_bytes().rstrip(b'\n'))
check('19 columns exactly T1203',cols==json.loads((ROOT/'docs/evidence/t1203-review/columns.json').read_text()))
check('fixed query 1209 bytes',len(query.encode())==1209)
# Remove only the new CLI flag and new dispatch: complete old main must remain the same.
main=copy.deepcopy(f['main'])
def added_flag(n):
 return isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and any(isinstance(a,ast.Constant) and a.value=='--material877' for a in n.value.args)
def added_dispatch(n):return isinstance(n,ast.If) and any(isinstance(a,ast.Name) and a.id=='evasion_main' for a in ast.walk(n))
main.body=[n for n in main.body if not added_flag(n) and not added_dispatch(n)]
check('entire old main AST unchanged after removing 877 additions',ast.dump(main)==ast.dump(of['main']))
ns={};exec(compile(ast.Module(body=[f['evasion_matching_rows']],type_ignores=[]),str(p),'exec'),ns)
match=ns['evasion_matching_rows']
expected={'expected_by_socket':{'0:1':[8593,93,0,0,0,0,0,0],'0:15':[876,9,0,0,0,0,0,0],'0:19':[201,1,2,1,0,0,0,7717507879908483079],'0:20':[201,1,4,1,0,0,0,None]},'new_target_slot':20,'final_gold':4164079835,'old201_serial':7717507879908483079}
rows=[]
for key,values in expected['expected_by_socket'].items():
 vals=list(values)
 if vals[-1] is None:vals[-1]=7717507879908483080 # synthetic new SQL serial, never actual saved evidence
 rows.append([1,0,0,expected['final_gold'],1,4,0,0,1,0,int(key.split(':')[1])]+vals)
check('matching synthetic SQL rows',match(rows,expected));check('row-order independent',match(rows[::-1],expected))
for ri in range(4):
 for ci in range(19):
  for tag,v in [('bool',bool(rows[ri][ci])),('float',float(rows[ri][ci])),('string',str(rows[ri][ci])),('null',None)]:
   bad=copy.deepcopy(rows);bad[ri][ci]=v;check(f'reject {tag} r{ri} c{ci}',not match(bad,expected))
  if (ri,ci)!=(3,18):
   bad=copy.deepcopy(rows);bad[ri][ci]+=1;check(f'reject altered r{ri} c{ci}',not match(bad,expected))
for label,bad in [('3 rows',rows[:3]),('5 rows',rows+[rows[0]]),('duplicate address',rows[:3]+[rows[2]]),('tuple',tuple(rows)),('short column',[r[:-1]for r in rows]),('extra column',[r+[0]for r in rows])]:check('reject '+label,not match(bad,expected))
for v in [0,-1,expected['old201_serial']]:
 bad=copy.deepcopy(rows);bad[3][18]=v;check('reject new serial '+str(v),not match(bad,expected))
# Execute only argparse construction statements, ending before parse_args; never main.
construction=[]
for n in f['main'].body:
 if any(isinstance(a,ast.Call) and isinstance(a.func,ast.Attribute) and a.func.attr=='parse_args' for a in ast.walk(n)):break
 construction.append(n)
parserns={'argparse':argparse,'Path':Path,'__doc__':'isolated CLI grammar only'}
exec(compile(ast.Module(body=construction,type_ignores=[]),str(p),'exec'),parserns)
parser=parserns['p'];base=['--setup-doc','unused','--report','unused','--output','unused']
for flag in ['--material311','--material319','--wear5910','--material876']:
 try:
  with contextlib.redirect_stderr(io.StringIO()):parser.parse_args(base+['--material877',flag])
 except SystemExit as e:check('CLI mutually exclusive '+flag,e.code==2)
 else:check('CLI mutually exclusive '+flag,False)
check('CLI 877 only accepted',parser.parse_args(base+['--material877']).material877 is True)
check('CLI default 877 false',parser.parse_args(base).material877 is False)
res={'scope':'AST-only real matcher and parser; synthetic SQL values; no module import, expectation/main/network/credential/query execution','source_sha256':hashlib.sha256(source.encode()).hexdigest(),'cases':len(results),'passed':sum(x['passed']for x in results),'failed':[r for r in results if not r['passed']],'results':results}
print(json.dumps(res,indent=2));sys.exit(bool(res['failed']))
