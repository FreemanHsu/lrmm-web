"""T1429 AST + pure projection only; never imports/calls wrapper or transport."""
import ast,hashlib,json
from copy import deepcopy
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())
checks=[]
def ok(name,test):
 assert test,name;checks.append(name)
source=(ROOT/'var/t1428_selected_save.py').read_text();tree=ast.parse(source)
ok('reviewed_snapshot_unchanged',source==(P/'wrapper-reviewed.py').read_text())
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='run_fixed_query']
ok('one_fixed_query_call',len(calls)==1)
call=calls[0]
ok('no_retry_loop',not any(isinstance(n,(ast.For,ast.While,ast.AsyncFor))and call in list(ast.walk(n))for n in ast.walk(main)))
ok('exact_allowlist',any(k.arg=='allowed_queries' and ast.dump(k.value)==ast.dump(ast.Tuple(elts=[ast.Name(id='query',ctx=ast.Load())],ctx=ast.Load()))for k in call.keywords))
checkif=next(n for n in main.body if isinstance(n,ast.If)and "['--check']"in ast.unparse(n.test))
ok('check_returns_before_query',checkif.end_lineno<call.lineno and any(isinstance(n,ast.Return)for n in checkif.body))
ok('exclusive_output_and_active_first',source.index('assert not any(p.exists()')<source.index('put(active,lease)')<source.index('reply=run_fixed_query'))
ok('bounded_one_session_retry0',"maximum_console_sessions=1,retries=0"in source)
ok('query_pinned_strengthened_source',"32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3"in source and hashlib.sha256((ROOT/'var/t1424/query.sql').read_text().strip().encode()).hexdigest()=='32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3')
ok('independent_semantics_and_pin_file',"independent_single7_actual_verified"in source and "independent['lease_released'] is True"in source and "'var/t1428-proof-pins.json'"in source.split('names=',1)[1])
ok('finally_attest_and_full_completion',any(isinstance(n,ast.Try)and any('after=attest()'in ast.unparse(v).replace(' ','')for v in n.finalbody)for n in ast.walk(main)) and "result['complete']=result['selected_fields_matched'] and result['console_logged_out'] is True"in source)
ok('release_not_equal_match',"if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:"in source)
ok('no_secret_exception_text',"str(error)"not in source and "repr(error)"not in source and "diagnostic"not in source)
# Execute only pure def nodes from the previously reviewed projection, not its module imports.
projection=(ROOT/'var/t1424/expected_candidate.py').read_text();pt=ast.parse(projection)
ok('projection_module_has_no_runtime_IO',all(isinstance(n,(ast.FunctionDef,ast.Expr))for n in pt.body))
ns={};exec(compile(ast.Module(body=[n for n in pt.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),'pure_expected','exec'),ns)
r=read(ROOT/'var/t1422-learning01/report.json');a=read(ROOT/'var/t1422-learning01/root-audit.json');lease=read(ROOT/'var/t1422-lease01.json')
expected=ns['expected_seven'](r)
ok('actual_seven_rows_exact',expected==read(ROOT/'var/t1424/actual-expected.json') and len(expected)==7 and expected[0]==[0,7978624,8,0,1] and [1,7,0,0,1]in expected)
ok('root_audit_report_raw_bind',a['status']=='root_single7_actual_verified' and a['report_sha256']==sha(ROOT/'var/t1422-learning01/report.json') and a['raw_sha256']==r['raw_sha256']==sha(ROOT/'var/t1422-learning01/packets.ndjson'))
ok('actual_release_owner_close_bind',lease['status']=='released' and lease['owner']=='root' and type(lease['slot'])is int and lease['slot']==2 and lease['character']=='1707120702' and lease['offline_epoch']==r['terminal_state']['epoch']==873 and lease['normal_close_verified']is True and lease['report_sha256']==a['report_sha256'] and lease['raw_sha256']==a['raw_sha256'] and lease['audit_sha256']==sha(ROOT/'var/t1422-learning01/root-audit.json'))
ok('actual_archive_bound',a['execution_source_archive_sha256']==sha(ROOT/'var/t1422-learning01/execution-sources.tar.gz'))
ok('actual_source_closure_current',len(r['source_sha256'])==a['source_count']==583 and all(sha(ROOT/n)==h for n,h in r['source_sha256'].items()))
# Extract only the actual pure row-matching expression; test strict type and full equality.
assignment=next(n for n in ast.walk(main)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='matched'for t in n.targets))
expr=compile(ast.Expression(assignment.value),'pure_match','eval')
match=lambda rows:eval(expr,{'rows':rows,'expected':expected})
variants=[expected[:-1],expected+[[1,9,0,0,1]],list(reversed(expected))]
for index,value in ((1,True),(1,float(expected[0][1])),(4,2)):
 v=deepcopy(expected);v[0][index]=value;variants.append(v)
v=deepcopy(expected);v[-2][2]=1;variants.append(v)
ok('actual_match_and_bad_rows_reject',match(expected) and all(not match(v)for v in variants))
paths=['var/t1428_selected_save.py','var/t1364_selected_save.py','var/t1422_learning.py','var/t1424/expected_candidate.py','var/t1424/actual-expected.json','var/t1424/query.sql','var/t1422-learning01/report.json','var/t1422-learning01/root-audit.json','var/t1422-learning01/packets.ndjson','var/t1422-learning01/execution-sources.tar.gz','var/t1422-lease01.json','tools/owned_console_query.py','var/t1365/FINAL-ADDENDUM.md']
out=dict(status='finite_static_and_pure_checks_passed',checks=checks,sources={n:sha(ROOT/n)for n in paths},expected_rows=len(expected),source_count=583,independent_review_not_consumed=True,proof_pins_not_consumed=True,SQL_calls=0,wrapper_imported=False)
(P/'checks.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(dict(status=out['status'],checks=len(checks),SQL_calls=0)))
