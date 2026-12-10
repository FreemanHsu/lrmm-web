"""T1268 offline static/pure matcher review. Never imports or invokes wrappers."""
from pathlib import Path
import ast,hashlib,json
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
checks={}
def verify(name,value):
 checks[name]=bool(value)
 assert value,name
def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def read(path):return json.loads((ROOT/path).read_text())
paths=['var/t1265_selected_save.py','var/t1260/selected_save_matcher.py','var/t1260/query.sql','var/t1260/query-design.json','var/t1260/expected-from-actual819.json','var/t1260/actual-references.json','var/t1239_selected_save.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','var/t1255_root_runner.py','var/t1082_observe_slot2.py']
start={p:sha(p)for p in paths}
wrapper=ast.parse((ROOT/paths[0]).read_text());pins=next(ast.literal_eval(n.value)for n in wrapper.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='PINS'for t in n.targets))
verify('thirteen_final_pins',type(pins)is dict and len(pins)==13)
verify('all_final_pins_match',all(sha(p)==h for p,h in pins.items()))
source=(ROOT/paths[1]).read_text();tree=ast.parse(source)
verify('matcher_top_level_pure',all(isinstance(n,(ast.Expr,ast.Assign,ast.FunctionDef)) for n in tree.body))
namespace={};exec(compile(tree,paths[1],'exec'),namespace)
q=namespace['QUERY'];match=namespace['matching_rows'];columns=namespace['COLUMNS'];fields=namespace['FIELDS']
old=ast.parse((ROOT/'var/t1237/selected_save_matcher.py').read_text());oldq=next(ast.literal_eval(n.value)for n in old.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='QUERY'for t in n.targets))
verify('query_only_changes_two_item_ids',q==oldq.replace('1018','1027').replace('9004','9003'))
verify('query_fixed_single19_limit3',q.startswith('SELECT ')and q.endswith(' LIMIT 3;')and q.count(';')==1 and len(columns)==19 and len(set(columns))==19 and namespace['ALLOWED_QUERIES']==(q,))
verify('query_files_identical',q==(ROOT/'var/t1260/query.sql').read_text().strip()==read('var/t1260/query-design.json')['query'])
verify('query_hash',hashlib.sha256(q.encode()).hexdigest()=='f34f23c02b4c32cb13591786af438d9bf9102f02e85b11f05392855e0c76e694')
r=read('var/t1255-actual01/report.json');raw=[json.loads(x)for x in(ROOT/'var/t1255-actual01/packets.ndjson').read_text().splitlines()];refs=read('var/t1260/actual-references.json')
verify('actual_report_remains_failed',r['status']=='failed'and r['failure']==dict(type='AssertionError',message='Only known bounded fresh-entry timer decrease'))
verify('references_bound',refs['report_sha256']==pins['var/t1255-actual01/report.json']and refs['raw_sha256']==pins['var/t1255-actual01/packets.ndjson']==r['raw_sha256']and refs['archive_sha256']==pins['docs/evidence/t1255-blessed-synergy-actual01/execution-sources.tar.gz'])
verify('three_actual_receipt_references',len(refs['proofs'])==3 and [x['kind']for x in r['synergy_upgrade_receipts']]==['unequip','synergy_upgrade','equip'])
for ref,receipt in zip(refs['proofs'],r['synergy_upgrade_receipts']):
 kind=receipt['kind'];stored=r['synergy_upgrade_raw_proofs'][kind]
 verify(kind+'_full_receipt',ref['kind']==kind and ref['receipt']==receipt['receipt']==stored['receipt'])
 verify(kind+'_raw_lines',all(dict((k,v)for k,v in row.items()if k!='line')==raw[row['line']-1]for row in ref['raw_references'])and [dict((k,v)for k,v in row.items()if k!='line')for row in ref['raw_references']]==stored['raw'])
 requests=[x for x in r['requests']if x['body'].get('request_id')==receipt['body']['request_id']]
 verify(kind+'_unique_actual_request',len(requests)==1 and requests[0]['body']==receipt['body']and requests[0]['http_status']==200)
final=[x['state']for x in r['steps']if x['step']=='root_failed_current'];verify('unique_final819',len(final)==1 and final[0]['epoch']==819)
final=final[0];op=r['synergy_upgrade_receipts'][1]['receipt'];expected=dict(final_gold=final['world']['player']['gold'],material=final['world']['inventory']['pocket']['13'],target=final['world']['inventory']['equipment']['2'])
verify('complete_expected_from_actual',expected==read('var/t1260/expected-from-actual819.json')and expected['material']==op['expected_after']['material']and expected['target']==dict(op['expected_after']['target'],slot=2))
verify('prior_actual_normalclose_released',r['normal_close_verified']is True and r['ended_offline']is True and r['terminal_state']['epoch']==820 and r['terminal_state']['transport']['last_close']==dict(epoch=819,complete=True,roles=['login','manager','zone'])and read('var/t1255-actual01-lease.json')['status']=='released')
audit=read('var/t1255-actual01/root-audit.json');ind=read('docs/evidence/t1258-blessed-actual-review/audit.json')
verify('actual_root_independent_audits_bound',audit['status']=='root_synergy_upgrade_verified'and audit['outcome']=='upgraded'and all(p['report_sha256']==refs['report_sha256']and p['raw_sha256']==refs['raw_sha256']for p in(audit,ind))and len(ind['checks'])==83 and all(v is True for v in ind['checks'].values()))
verify('archive_root_audit_same',sha('var/t1255-actual01/root-audit.json')==sha('docs/evidence/t1261-root-acceptance/root-audit.json'))
changes={p:dict(executed=h,current=sha(p))for p,h in r['source_sha256'].items()if sha(p)!=h}
verify('reviewed_source_change_only',changes==audit['reviewed_helper_changes']and set(changes)=={'tests/browser/synergy_upgrade_assets.py'})
# SQL rows are deliberately synthetic; actual query is not executed.
prefix=[1,0,0,expected['final_gold'],1,2,1,86,1]
rows=[prefix+[address,record['slot']]+[record[k]for k in fields]+[serial]for address,record,serial in((0,expected['material'],0),(2,expected['target'],(1<<64)-1))]
saved=deepcopy((rows,expected));verify('synthetic_match',match(rows,expected));verify('synthetic_reordered_match',match(rows[::-1],expected))
for index in range(19):
 bad=deepcopy(rows);bad[0][index]=-1
 verify('bad_column_'+str(index),not match(bad,expected))
for name,bad in [('missing',rows[:1]),('duplicate',[rows[0],rows[0]]),('third',rows+[rows[0]])]:verify(name,not match(bad,expected))
for value in (True,1.0,None,'1',1<<64):
 bad=deepcopy(rows);bad[0][-1]=value;verify('bad_serial_'+repr(value),not match(bad,expected))
serials=namespace['serial_observations'](rows,expected)
verify('serial_exact_decimal',serials[-1]['serial_decimal']==str((1<<64)-1)and all(x['provenance']=='newly_observed_no_wire_preimage'for x in serials))
verify('inputs_unchanged',(rows,expected)==saved)
main=next(n for n in wrapper.body if isinstance(n,ast.FunctionDef)and n.name=='main');calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)]
verify('one_fixed_transport_call',sum(isinstance(n.func,ast.Name)and n.func.id=='run_fixed_query'for n in calls)==1)
verify('one_credential_load_after_local_proofs',sum(isinstance(n.func,ast.Name)and n.func.id=='load_credentials'for n in calls)==1 and next(n.lineno for n in calls if isinstance(n.func,ast.Name)and n.func.id=='load_credentials')>next(n.lineno for n in calls if isinstance(n.func,ast.Name)and n.func.id=='attest'))
end={p:sha(p)for p in paths};verify('reviewed_sources_stable',start==end)
result=dict(status='finite_offline_review_passed',checks=checks,source_sha256=start,final_pins=pins,query_sha256=hashlib.sha256(q.encode()).hexdigest(),expected=expected,synthetic_SQL_rows=True,actual_SQL_queries=0,wrapper_executed=False,attestation_executed=False,credentials_read=False,original_actual_status=r['status'],runtime_gate_not_executed=True)
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=len(checks),wrapper_sha256=start[paths[0]])))
