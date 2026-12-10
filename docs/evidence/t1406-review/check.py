"""Finite T1406 static/data checks; never import or run the root wrapper."""
import ast,copy,difflib,hashlib,json
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1406'
def read(p):return json.loads((ROOT/p).read_text())
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
new=(ROOT/'var/t1405_selected_save.py').read_text();old=(ROOT/'var/t1390_selected_save.py').read_text()
(OUT/'wrapper-reviewed.py').write_text(new)
(OUT/'wrapper.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='T1390',tofile='T1405')))
t=ast.parse(new);main=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='main')
oldmain=next(n for n in ast.parse(old).body if isinstance(n,ast.FunctionDef) and n.name=='main')
mt=ast.parse((ROOT/'var/t1402/selected_save_draft.py').read_text())
assert all(isinstance(n,(ast.Expr,ast.Assign,ast.FunctionDef)) for n in mt.body)
assert not any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(mt))
m={};exec(compile(mt,'pure-matcher','exec'),m)
r=read('var/t1400-dye808-actual01/report.json');a=read('var/t1400-dye808-actual01/root-audit.json');lease=read('var/t1400-lease01.json')
assert r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors'] and not r.get('failure')
assert all(r[k] is True for k in ('normal_close_verified','source_hashes_stable','ended_offline'))
assert a['status']=='root808_actual_verified' and all(a[k] is True for k in ('normal_close_verified','hard_refresh_no_replay','recovery_no_replay'))
assert (a['purchase_count'],a['dye_count'],a['move_count'])==(1,1,0)
assert a['report_sha256']==sha('var/t1400-dye808-actual01/report.json')
assert a['raw_sha256']==r['raw_sha256']==sha('var/t1400-dye808-actual01/packets.ndjson')
assert lease['status']=='released' and lease['normal_close_verified'] is True and lease['report_sha256']==a['report_sha256'] and lease['raw_sha256']==a['raw_sha256']
def state(name):
 states=[x['state'] for x in r['steps'] if x['step']==name];assert len(states)==1;return states[0]
fresh,final=state('dye808_fresh'),state('root_final808')
assert (fresh['epoch'],final['epoch'],r['terminal_state']['epoch'])==(859,860,861)
assert r['terminal_state']['phase']=='offline' and r['terminal_state']['transport']['last_close']==dict(epoch=860,complete=True,roles=['login','manager','zone'])
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/shop/open','/api/shop/buy','/api/shop/close','/api/inventory/use-dye','/api/resync','/api/logout']
p,d=r['root_purchase_proof'],r['root_dye_proof'];pr,dr=p['receipt'],d['receipt']
assert pr['status']==dr['status']=='confirmed' and pr['item']==808 and pr['quantity']==1
assert pr['slot']==dr['source_slot']==13 and pr['total_price']==100
assert pr['gold_before']==fresh['world']['player']['gold']==7982724
assert pr['expected_gold_after']==p['after']['world']['player']['gold']==final['world']['player']['gold']==7982624
assert dr['item']==p['after']['world']['inventory']['pocket']['13']
assert dr['state_before']=={'color':23017} and dr['expected_after']=={'color':22176}
assert (fresh['world']['player']['color'],final['world']['player']['color'])==(23017,22176)
assert '13' not in final['world']['inventory']['pocket'] and not any(v['item'] in (807,808) for v in final['world']['inventory']['pocket'].values())
protected=[v for v in final['world']['inventory']['pocket'].values() if v['item']==8326]
assert len(protected)==1 and protected==[v for v in fresh['world']['inventory']['pocket'].values() if v['item']==8326]
e=dict(final_gold=final['world']['player']['gold'],source_slot=dr['source_slot'],protected8326=protected[0])
assert e==read('var/t1405/expected.json');expected=m['expected_rows'](e)
assert expected==read('var/t1405/expected-rows.json') and len(expected)==1 and len(expected[0])==24
q=(ROOT/'var/t1405/query.sql').read_text().strip()
assert q==m['QUERY_TEMPLATE'].replace('{ACTUAL_SOURCE_SLOT}',str(dr['source_slot']))
assert hashlib.sha256(q.encode()).hexdigest()=='469b800b34a1577bd51b3f0fbd8352155e9d374b13a62b8cfbc3531336ce3e18'
assert '{' not in q and q.endswith('LIMIT 2;')
# Extract only the wrapper's pure row predicate, never its function/module body.
matched=next(n.value for n in ast.walk(main) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='matched' for x in n.targets))
code=compile(ast.Expression(matched),'matched-predicate','eval')
def accept(rows):return eval(code,{'rows':rows,'expected':expected})
assert accept(expected)
for bad in [None,[],expected*2,[expected[0][:-1]],tuple(expected),[tuple(expected[0])]]:
 assert not accept(bad)
for idx,val in [(4,7982724),(3,23017),(12,10799),(15,2),(16,2),(18,1),(19,1),(20,14),(21,1),(22,1),(23,1),(4,True),(4,float(e['final_gold'])),(4,None)]:
 bad=copy.deepcopy(expected);bad[0][idx]=val;assert not accept(bad)
calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
first_import=min(n.lineno for n in calls if isinstance(n.func,ast.Name) and n.func.id=='module')
checks=[n for n in ast.walk(main) if isinstance(n,ast.Assert) and "r['source_sha256']" in ast.unparse(n) and "sha(ROOT / p)" in ast.unparse(n)]
assert len(checks)==2 and min(n.lineno for n in checks)<first_import
assert 'var/t1400_dye808_root.py' in ast.unparse(next(n for n in main.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='required' for x in n.targets)))
assert len(r['source_sha256'])==593 and all(sha(path)==h for path,h in r['source_sha256'].items())
queries=[n for n in calls if isinstance(n.func,ast.Name) and n.func.id=='run_fixed_query'];assert len(queries)==1
assert ast.unparse(next(k.value for k in queries[0].keywords if k.arg=='allowed_queries'))=='(query,)'
credentials=[n for n in calls if isinstance(n.func,ast.Name) and n.func.id=='load_credentials'];assert len(credentials)==1 and credentials[0] in queries[0].args
checkif=next(n for n in main.body if isinstance(n,ast.If) and "'--check'" in ast.unparse(n.test));assert any(isinstance(n,ast.Return) for n in checkif.body) and checkif.end_lineno<queries[0].lineno
assert 'maximum_console_sessions=1, retries=0' in ast.unparse(main)
assert "'var/t1405-proof-pins.json'" in ast.unparse(next(n for n in main.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='names' for x in n.targets)))
for key in ['complete','offline_unchanged']:
 def value(body):return next(n.value for n in body.body if isinstance(n,ast.Assign) and any(ast.unparse(x)==f"result['{key}']" for x in n.targets))
 assert ast.dump(value(main))==ast.dump(value(oldmain))
release=lambda body:next(n.test for n in body.body if isinstance(n,ast.If) and "result['console_logged_out']" in ast.unparse(n.test))
assert ast.dump(release(main))==ast.dump(release(oldmain))
# Independent acceptance is a required future input, not synthesized if pending.
ind=ROOT/'var/t1404/audit.json';ind_status='pending_not_read'
if ind.exists():
 i=json.loads(ind.read_text());assert i['status']=='independent808_actual_verified'
 assert i['report_sha256']==a['report_sha256'] and i['raw_sha256']==a['raw_sha256']
 assert i['archive_sha256']==sha('var/t1400-dye808-actual01/execution-sources.tar.gz')
 assert i['source_count']==593 and i['lease_released'] is True and i['offline_epoch']==861
 ind_status='present_bound_fields_verified'
paths=['var/t1405_selected_save.py','var/t1390_selected_save.py','var/t1405/query.sql','var/t1405/expected.json','var/t1405/expected-rows.json','var/t1402/selected_save_draft.py','var/t1400-dye808-actual01/report.json','var/t1400-dye808-actual01/packets.ndjson','var/t1400-dye808-actual01/root-audit.json','var/t1400-lease01.json']
if ind.exists():paths.append('var/t1404/audit.json')
(OUT/'source-sha256.json').write_text(json.dumps({p:sha(p) for p in paths},indent=2)+'\n')
result=dict(status='finite_static_and_pure_checks_passed',checks=['actual_purchase_dye_recovery_selected_fields','fixed24_query_and_strict_row_predicate','root_actual_release_report_raw_bindings','all593_sources_before_dynamic_import','one_query_singleton_no_retry_check_before_credentials','completion_and_release_predicates_unchanged'],wrapper_sha256=sha(paths[0]),query_body_sha256=hashlib.sha256(q.encode()).hexdigest(),independent_review=ind_status,pins_present=(ROOT/'var/t1405-proof-pins.json').exists(),final_pins_reviewed=False,wrapper_imported=False,attest_called=False,credentials_read=False,SQLs=0,full_actual_reaudit=False)
(OUT/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
