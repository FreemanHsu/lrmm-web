"""T1365 AST/text only; never imports or executes any wrapper/loader/main."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1365'
p=ROOT/'var/t1364_selected_save.py';source=p.read_text();tree=ast.parse(source)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)]
named=lambda n,name:isinstance(n.func,ast.Name)and n.func.id==name
query_calls=[n for n in calls if named(n,'run_fixed_query')]
assert len(query_calls)==1
q=query_calls[0];assert isinstance(q.args[1],ast.Name)and q.args[1].id=='query'
assert ast.dump(q.keywords[0].value)==ast.dump(ast.Tuple(elts=[ast.Name(id='query',ctx=ast.Load())],ctx=ast.Load()))
load=[n for n in calls if named(n,'load_credentials')];assert len(load)==1 and q.args[0] is load[0]
# Dispatch isn't nested in a loop; --check returns before the one dispatch site.
for node in ast.walk(main):
 if isinstance(node,(ast.For,ast.While,ast.AsyncFor)):
  assert not any(x is q for x in ast.walk(node))
check_branch=next(n for n in main.body if isinstance(n,ast.If)and "['--check']" in ast.unparse(n.test))
assert any(isinstance(n,ast.Return)for n in check_branch.body)and check_branch.end_lineno<q.lineno
assert source.index('put(active,lease)')<source.index('reply=run_fixed_query')
assert 'maximum_console_sessions=1,retries=0' in source
checks=['one_fixed_dispatch_no_loop_or_retry','credential_loader_only_inside_dispatch','check_returns_without_SQL','active_record_written_before_dispatch']
query=(ROOT/'var/t1359/query-proposal.sql').read_text().strip();expected_hash='32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3'
assert hashlib.sha256(query.encode()).hexdigest()==expected_hash and expected_hash in source
assert query.count(';')==1 and query.endswith('ORDER BY 1,2 LIMIT 34;') and query.count('UNION ALL')==1
assert '(SELECT COUNT(*) FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2)' in query
assert query.count("h.hero_type=0 AND BINARY h.name=BINARY '1707120702'")==2
assert 's.heroIndex=1 AND s.heroSocketNum=2' in query and 's.skillIndex=3' not in query
assert (ROOT/'var/t1363/query.sql').read_text().strip()==query
checks+=['fixed_query_sha_and_only_one_statement','full_owned_skill_rows_and_strict_hero_count','T1363_query_matches_T1359']
# Evaluate only the isolated, checked pure matching expression against fixtures;
# no wrapper function/module or statement is executed.
match=next(n.value for n in ast.walk(main)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='matched'for t in n.targets))
for n in ast.walk(match):
 if isinstance(n,ast.Call):assert isinstance(n.func,ast.Name)and n.func.id in ('type','len','all')
assert not any(isinstance(n,(ast.Attribute,ast.Lambda,ast.NamedExpr))for n in ast.walk(match))
code=compile(ast.Expression(match),'<isolated numeric matcher>','eval')
expected=[[0,12345,8,0,1],[1,1,2,8,1],[1,2,1,3,1],[1,3,0,0,1],[1,4,0,0,1],[1,8,0,0,1]]
def matches(rows):return eval(code,{'__builtins__':{},'type':type,'list':list,'int':int,'len':len,'all':all,'rows':rows,'expected':expected})
assert matches(deepcopy(expected))
for mutation in (lambda r:r.pop(),lambda r:r.append(r[-1][:]),lambda r:r.reverse(),
                 lambda r:r[0].__setitem__(1,True),lambda r:r[0].__setitem__(1,12345.0),
                 lambda r:r[0].__setitem__(1,'12345'),lambda r:r[0].append(1),
                 lambda r:r[3].__setitem__(2,1),lambda r:r[2].__setitem__(4,2)):
 rows=deepcopy(expected);mutation(rows);assert not matches(rows)
assert not matches(None)
checks+=['isolated_actual_match_expression_accepts_synthetic_complete_rows','reject_missing_extra_order_bool_float_string_width_value_duplicate_count_None']
assert 'except Exception as error:result[\'error_type\']=type(error).__name__' in source
assert 'str(error)' not in source and 'repr(error)' not in source and "reply.get('diagnostic')" not in source
assert "finally:\n  try:after=attest()" in source
assert "result['console_logged_out'] is True" in source and "result['offline_unchanged']" in source
assert "result['complete']=result['selected_fields_matched']" in source
release=next(n for n in main.body if isinstance(n,ast.If)and any(isinstance(c,ast.Call)and named(c,'put')and isinstance(c.args[0],ast.Name)and c.args[0].id=='released'for c in ast.walk(n)))
assert all(k in ast.unparse(release.test)for k in ('console_logged_out','offline_unchanged','source_hashes_stable','evidence_stable'))
assert 'selected_fields_matched' not in ast.unparse(release.test)
checks+=['exceptions_only_types_no_transcript','postquery_attest_runs_in_finally','completion_requires_matching_and_normal_close_stability','release_distinct_from_success_requires_close_and_offline_source_proof']
paths=['var/t1364_selected_save.py','var/t1360_counter_learning.py','tools/check_learning_result_save.py','tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','var/t1325_selected_save.py','var/t1359/query-proposal.sql','var/t1359/REVIEW.md','var/t1363/matcher.py','var/t1363/prepare.py','var/t1363/query.sql','var/t1363/expected.json','var/t1363/metadata.json','var/t1360-learning01/report.json','var/t1360-learning01/root-audit.json','var/t1360-lease01.json']
sha=lambda p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
pins={p:sha(p)for p in paths}
result=dict(status='finite_static_checks_passed',checks=checks,check_groups=len(checks),wrapper_sha256=pins['var/t1364_selected_save.py'],sources=pins,wrapper_imported=False,attest_called=False,credential_loader_called=False,SQLs=0,network_calls=0,synthetic_matcher_only=True)
(OUT/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');assert pins=={p:sha(p)for p in paths}
print(json.dumps(dict(status=result['status'],check_groups=len(checks),wrapper_sha256=result['wrapper_sha256'],SQLs=0,network_calls=0),indent=2))
