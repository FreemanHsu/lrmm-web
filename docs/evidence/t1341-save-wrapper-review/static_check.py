"""Read-only AST/source checks; never imports or executes the wrapper."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
old=(ROOT/'var/t1325_selected_save.py').read_text()
source=(ROOT/'var/t1341_selected_save.py').read_text()
tree=ast.parse(source);previous=ast.parse(old)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
checks=[]
def ok(name,condition):
 assert condition,name
 checks.append(name)
def call_name(n):return n.func.id if isinstance(n.func,ast.Name)else None
calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)]
fixed=ast.parse((ROOT/'var/t1340/matcher.py').read_text())
constants={n.targets[0].id:ast.literal_eval(n.value)for n in fixed.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('QUERY','COLUMNS','_FIXED')}
q=constants['QUERY'];c=constants['COLUMNS'];records=constants['_FIXED']
ok('one fixed nineteen-column eight-row query and overflow limit',len(c)==19 and q.endswith('LIMIT 9;') and q.encode()==(ROOT/'var/t1340/query.sql').read_bytes() and len(records)==7 and q.count('j.item_idx IN (878,879,880,881)')==2)
ok('seven fixed sockets and root dynamic target64',"target not in (1,15,19,20,21,22,23)"in source and "for i in (1,15,19,20,21,22,23,target)"in source and "target=a['target_slot'];assert type(target) is int and 0<=target<80"in source and "['option']==64"in source and 'fixed._expected(expected)'in source)
ok('actual state expected and old assets not theoretical',"final_gold=final['world']['player']['gold']"in source and "refined_before_close"in source and 'assert len(states)==1' in source and "expected==read(ROOT/'var/t1341-expected-from-actual-completed.json')"in source)
ok('future report raw audit and released close binding',all(text in source for text in ["root_prepared_enchant_verified","r['normal_close_verified'] is r['ended_offline'] is True","lease['status']=='released'","lease['report_sha256']==a['report_sha256']","lease['raw_sha256']==a['raw_sha256']","a['report_sha256']==sha(ROOT/'var/t1337-prepared01/report.json')","a['raw_sha256']==r['raw_sha256']==sha(ROOT/'var/t1337-prepared01/packets.ndjson')"]))
query=[n for n in calls if call_name(n)=='run_fixed_query']
ok('exactly one dispatch no retry path',len(query)==1 and ast.unparse(query[0].args[1])=='fixed.QUERY' and [(k.arg,ast.unparse(k.value))for k in query[0].keywords]==[('allowed_queries','fixed.ALLOWED_QUERIES')] and not any(isinstance(n,(ast.For,ast.While)) for n in ast.walk(main)))
check=next(n for n in main.body if isinstance(n,ast.If) and "['--check']" in ast.unparse(n.test))
ok('check returns before credential query',any(isinstance(n,ast.Return)for n in check.body) and check.end_lineno<query[0].lineno)
oldmain=next(n for n in previous.body if isinstance(n,ast.FunctionDef)and n.name=='main')
for name in ('sha','read','put','now','module'):
 a=next(n for n in previous.body if isinstance(n,ast.FunctionDef)and n.name==name)
 b=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name==name)
 assert ast.dump(a)==ast.dump(b)
a=next(n for n in oldmain.body if isinstance(n,ast.FunctionDef)and n.name=='attest')
b=next(n for n in main.body if isinstance(n,ast.FunctionDef)and n.name=='attest')
ok('owned offline and normal close attest unchanged',ast.dump(a)==ast.dump(b))
ok('query error never retry, logout and source guards retained',"except Exception as error:result['error_type']=type(error).__name__"in source and "finally:"in source and "try:after=attest()"in source and "result['complete']=result['selected_fields_matched'] and result['console_logged_out'] is True and result['source_hashes_stable'] and result['evidence_stable'] and result['offline_unchanged']"in source and "if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:"in source)
print(json.dumps(dict(scope='static_only_no_wrapper_import_or_execution',checks=checks,passed=len(checks),wrapper_sha256=hashlib.sha256(source.encode()).hexdigest()),indent=2))
