"""Finite static/pure review. Never import/execute wrappers, attest, tools or SQL."""
from pathlib import Path
import ast,copy,difflib,hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads((ROOT/p).read_bytes())
path=ROOT/'var/t1390_selected_save.py';source=path.read_text();tree=ast.parse(source)
old=(OUT/'wrapper-before-import-order.py').read_text()
(OUT/'import-order.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),source.splitlines(True),fromfile='before',tofile='current')))
(OUT/'wrapper-reviewed.py').write_text(source)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
allcalls=[n for n in ast.walk(main)if isinstance(n,ast.Call)]
calls=lambda name:[n for n in allcalls if isinstance(n.func,ast.Name)and n.func.id==name]
checks={}
modules=calls('module');source_asserts=[n for n in main.body if isinstance(n,ast.Assert)and "r['source_sha256'].items()"in ast.unparse(n)]
assert len(source_asserts)==2 and source_asserts[0].lineno<min(x.lineno for x in modules)<source_asserts[1].lineno
required=next(n.value for n in main.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='required' for t in n.targets))
assert 'var/t1387_dye807_prepared.py'in [x.value for x in required.elts if isinstance(x,ast.Constant)]
checks['import_order_fix_and_explicit_wrapper_pin']=True
q=calls('run_fixed_query');creds=calls('load_credentials');assert len(q)==len(creds)==1
assert ast.unparse(q[0].args[1])=='query' and [(k.arg,ast.unparse(k.value))for k in q[0].keywords]==[('allowed_queries','(query,)')]
assert creds[0] in list(ast.walk(q[0]))
for n in ast.walk(main):
 if isinstance(n,(ast.For,ast.While)):assert q[0]not in list(ast.walk(n))
assert "maximum_console_sessions=1, retries=0"in ast.unparse(main)
assert "'var/t1390-proof-pins.json'"in ast.unparse(next(n for n in main.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='names'for t in n.targets)))
check_branch=next(n for n in main.body if isinstance(n,ast.If)and "['--check']"in ast.unparse(n.test))
assert any(isinstance(n,ast.Return)for n in ast.walk(check_branch)) and check_branch.end_lineno<q[0].lineno
checks['one_query_singleton_allowlist_no_retry_check_returns_before_credentials']=True
# Only the pure T1382 constants/functions are compiled, not either wrapper.
pure=ast.parse((ROOT/'var/t1382/selected_save_draft.py').read_text())
assert all(isinstance(n,(ast.Assign,ast.FunctionDef,ast.Expr))for n in pure.body)
assert not any(isinstance(n,(ast.Import,ast.ImportFrom))for n in ast.walk(pure))
ns={};exec(compile(pure,'T1382-pure-matcher','exec'),ns)
query=(ROOT/'var/t1390/query.sql').read_text().strip()
assert query==ns['QUERY_TEMPLATE'].replace('{ACTUAL_SOURCE_SLOT}','13')
assert hashlib.sha256(query.encode()).hexdigest()=='8d5c349b128363fe318839737e76c77ea42f5b48eb7f28d8bd658af8cbfe9c34'
assert '{'not in query and query.endswith(' LIMIT 2;')
checks['exact_fixed22_single_owner_query']=True
r=read('var/t1387-dye807-prepared01/report.json');a=read('var/t1387-dye807-prepared01/root-audit.json');ind=read('var/t1389/audit.json');lease=read('var/t1387-lease01.json')
get=lambda name:next(q['state']for q in r['steps']if q['step']==name)
fresh,final=get('dye807_fresh'),get('root_final807');p=final['world']['player'];t=r['terminal_state']
assert (fresh['epoch'],final['epoch'],t['epoch'])==(855,856,857)
assert p['name']=='1707120702' and type(p['type'])is int and p['type']==0 and p['color']==23017 and p['gold']==7982724
assert t['phase']=='offline' and t['world']is None and t['ready']is t['connected']is False and t['pending']is None and t['latest']==[]
assert t['transport']['last_close']==dict(epoch=856,complete=True,roles=['login','manager','zone'])
assert t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]
selected=dict(final_gold=p['gold'],source_slot=13,protected8326=final['world']['inventory']['pocket']['0'])
assert selected==read('var/t1390/expected.json') and selected['protected8326']==fresh['world']['inventory']['pocket']['0']
assert final['world']['inventory']['equipment']=={} and '13'not in final['world']['inventory']['pocket']
assert not any(v['item']==807 for v in final['world']['inventory']['pocket'].values())
expected=ns['expected_rows'](selected);assert expected==read('var/t1390/expected-rows.json') and ns['matching_rows'](expected,selected)
for column in (12,16,18,21):
 bad=copy.deepcopy(expected);bad[0][column]+=1;assert not ns['matching_rows'](bad,selected)
for bad in (expected*2,[],[expected[0][:-1]]):assert not ns['matching_rows'](bad,selected)
bad=copy.deepcopy(expected);bad[0][5]=True;assert not ns['matching_rows'](bad,selected)
checks['actual856_selected_expected_and_finite_matcher_rejections']=True
reportsha=sha(ROOT/'var/t1387-dye807-prepared01/report.json');rawsha=sha(ROOT/'var/t1387-dye807-prepared01/packets.ndjson')
assert a['report_sha256']==ind['report_sha256']==lease['report_sha256']==reportsha
assert a['raw_sha256']==ind['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==rawsha
assert ind['status']=='independent_prepared807_actual_verified' and ind['archive_sha256']==sha(ROOT/'var/t1387-dye807-prepared01/execution-sources.tar.gz')
assert ind['source_count']==len(r['source_sha256'])==585 and ind['lease_released']is True and ind['offline_epoch']==857
assert lease['status']=='released' and lease['normal_close_verified']is True
assert all(sha(ROOT/p)==h for p,h in r['source_sha256'].items())
checks['actual_audits_release_archive_binding_and_current585_source_hashes']=True
# Boolean-only completion/release predicates, no wrapper function execution.
complete=next(n.value for n in ast.walk(main)if isinstance(n,ast.Assign)and any(ast.unparse(t)=="result['complete']"for t in n.targets))
release=next(n.test for n in main.body if isinstance(n,ast.If)and "result['console_logged_out']"in ast.unparse(n.test))
assert not any(isinstance(n,ast.Call)for expr in (complete,release)for n in ast.walk(expr))
evalexpr=lambda expr,value:eval(compile(ast.Expression(expr),'pure-result-predicate','eval'),{'result':value})
flags=dict(selected_fields_matched=True,console_logged_out=True,source_hashes_stable=True,evidence_stable=True,offline_unchanged=True)
assert evalexpr(complete,flags) and evalexpr(release,flags)
for key in flags:
 bad=dict(flags);bad[key]=False;assert not evalexpr(complete,bad)
 assert bool(evalexpr(release,bad))==(key=='selected_fields_matched')
bad=dict(flags,console_logged_out=1);assert not evalexpr(release,bad)
checks['completion_and_release_fail_closed_predicates']=True
paths=['var/t1390_selected_save.py','var/t1364_selected_save.py','var/t1390/query.sql','var/t1390/expected.json','var/t1390/expected-rows.json','var/t1382/selected_save_draft.py','var/t1387_dye807_prepared.py','var/t1387-dye807-prepared01/report.json','var/t1387-dye807-prepared01/packets.ndjson','var/t1387-dye807-prepared01/root-audit.json','var/t1387-dye807-prepared01/execution-sources.tar.gz','var/t1387-lease01.json','var/t1389/audit.json','tools/owned_console_query.py','tools/check_starter_reward_save.py']
(OUT/'source-sha256.json').write_text(json.dumps({p:sha(ROOT/p)for p in paths},indent=2)+'\n')
result=dict(status='finite_static_and_pure_checks_passed',checks=checks,wrapper_sha256=sha(path),query_sha256=hashlib.sha256(query.encode()).hexdigest(),pins_file_exists=(ROOT/'var/t1390-proof-pins.json').exists(),pins_not_yet_reviewed=True,wrapper_imported=False,wrapper_main_or_check_run=False,attest_run=False,credentials_read=False,SQLs=0,full_actual_reaudit=False)
(OUT/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
