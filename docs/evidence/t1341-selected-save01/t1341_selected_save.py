"""Root one fixed19 eight-row selected881 SELECT after reviewed actual recovery."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1341_selected_save.py'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 assert sys.argv[1:] in (['--check'],['--execute'])
 pins=read(ROOT/'var/t1341-proof-pins.json');assert all(sha(ROOT/p)==h for p,h in pins.items())
 m=module('t1341_owned','var/t1337_root_runner.py')
 fixed=module('t1341_matcher','var/t1340/matcher.py')
 assert sha(ROOT/'var/t1340/matcher.py')==pins['var/t1340/matcher.py']
 assert fixed.QUERY==(ROOT/'var/t1340/query.sql').read_text().strip()
 r=read(ROOT/'var/t1337-prepared01/report.json');a=read(ROOT/'var/t1337-prepared01/root-audit.json')
 assert r['status']=='observed_refined_prepared_requires_root_review' and not r['errors'] and not r.get('failure')
 assert r['source_hashes_stable'] is r['normal_close_verified'] is r['ended_offline'] is True
 assert a['status']=='root_prepared_enchant_verified' and a['normal_close_verified'] is a['hard_refresh_no_replay'] is a['one_enchant'] is a['recovery_no_replay'] is True
 assert a['report_sha256']==sha(ROOT/'var/t1337-prepared01/report.json') and a['raw_sha256']==r['raw_sha256']==sha(ROOT/'var/t1337-prepared01/packets.ndjson')
 lease=read(ROOT/'var/t1337-prepared01-lease.json');assert lease['status']=='released' and lease['normal_close_verified'] is True and lease['report_sha256']==a['report_sha256'] and lease['raw_sha256']==a['raw_sha256']
 assert all(sha(ROOT/p)==h for p,h in r['source_sha256'].items())
 states=[q['state'] for q in r['steps'] if q['step']=='refined_before_close'];assert len(states)==1;final=states[0]
 target=a['target_slot'];assert type(target) is int and 0<=target<80 and target not in (1,15,19,20,21,22,23)
 expected=dict(final_gold=final['world']['player']['gold'],expected_by_socket={'0:'+str(i):final['world']['inventory']['pocket'][str(i)] for i in (1,15,19,20,21,22,23,target)})
 assert expected==read(ROOT/'var/t1341-expected-from-actual-completed.json')
 assert fixed._expected(expected) and not any(v['item'] in (878,879,880,881) for group in final['world']['inventory'].values() for v in group.values())
 assert a['material_item']==881 and a['target_slot']==target and type(a['material_slot']) is int and 0<=a['material_slot']<80 and a['material_slot']!=target
 assert r['refined_profile_id']=='refined-wisdom-stone-881-v1' and final['world']['inventory']['pocket'][str(target)]['option']==64
 deployment=read(m.DEPLOY)
 def attest():
  s=m.attest(deployment)
  assert all(m.json_equal(s[k],r['terminal_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert s['epoch']==final['epoch']+1 and s['transport']['last_close']==dict(epoch=final['epoch'],complete=True,roles=['login','manager','zone'])
  return s
 before=attest();names=set(r['source_sha256'])|set(pins)|{SELF,'var/t1341-proof-pins.json','tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p) for p in sorted(names)}
 if sys.argv[1:] == ['--check']:
  print(json.dumps(dict(status='selected881_preflight_verified',source_count=len(hashes),proof_pins=len(pins),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1341-selected-save01.json';active=ROOT/'var/t1341-selected-save01-lease-active.json';released=ROOT/'var/t1341-selected-save01-lease.json'
 assert not any(p.exists() for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1341 one fixed eight-row19 selected881 save SELECT',character='arlen1707',slot=0,game_actions=False,maximum_console_sessions=1,retries=0,
  before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same reviewed owned offline')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,selected_save=True,query=fixed.QUERY,query_sha256=hashlib.sha256(fixed.QUERY.encode()).hexdigest(),columns=fixed.COLUMNS,expected=expected,proof_pins=pins,
  source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),original_actual_status=r['status'],original_actual_failure=r.get('failure'),
  accepted_actual_outcome='confirmed_64_1',completed_recovery_verified=True,complete=False,selected_fields_matched=False,console_logged_out=False,observed_start_utc=now(),
  limitations=['Only selected six201,876,8593 and zero878/879/880/881 residual with GP after normal closure.','Serial newly observed; no wire preimage or global uniqueness claim.','No full-database, combat benefit, Windows, active-pet-vitals or crash durability claim.'])
 after=None
 try:
  reply=run_fixed_query(load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),fixed.QUERY,allowed_queries=fixed.ALLOWED_QUERIES)
  result.update(rows=reply.get('tabular_rows'),console_logged_out=reply.get('console_logged_out'),selected_fields_matched=fixed.matching_rows(reply.get('tabular_rows'),expected))
  if result['selected_fields_matched']:result['serial_observations']=fixed.serial_observations(result['rows'],expected)
 except Exception as error:result['error_type']=type(error).__name__
 finally:
  try:after=attest()
  except Exception as error:result['offline_error_type']=type(error).__name__
 result.update(source_sha256_end={p:sha(ROOT/p) for p in names},observed_end_utc=now())
 result['source_hashes_stable']=result['source_sha256_start']==result['source_sha256_end'];result['evidence_stable']=all(sha(ROOT/p)==h for p,h in pins.items())
 result['offline_unchanged']=after is not None and all(m.json_equal(before[k],after[k]) for k in ('mode','epoch','phase','world','pending','latest','ready','connected','transport','retry'))
 result['complete']=result['selected_fields_matched'] and result['console_logged_out'] is True and result['source_hashes_stable'] and result['evidence_stable'] and result['offline_unchanged'];put(out,result)
 if after is not None:put(ROOT/'var/t1341-selected-save01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k] for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}));return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
