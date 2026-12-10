"""Root one fixed19 five-row selected878 SELECT after verified zero-business recovery."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1292_selected_save.py'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 assert sys.argv[1:] in (['--check'],['--execute'])
 pins=read(ROOT/'var/t1292-proof-pins.json');assert all(sha(ROOT/p)==h for p,h in pins.items())
 observer=module('t1292_observer','var/t1290_observe_strength.py');m=observer.prior
 fixed=module('t1292_matcher','var/t1289/selected_save_matcher.py')
 assert sha(ROOT/'var/t1289/selected_save_matcher.py')=='b4c037099998dd2bcc3479cd12e664f16e7a16f534aab7aa8944ae4bbce836c9'
 assert hashlib.sha256(fixed.QUERY.encode()).hexdigest()=='0e191e350748f977ec92df614c7e008c051626c1d2361b48490edd5aac257a72'
 actual,audit,_=observer.predecessor();r=read(ROOT/'var/t1290-loading01/report.json');a=read(ROOT/'var/t1290-loading01/root-audit.json')
 assert r['status']=='observed_normal_entry_and_close' and not r['errors'] and r['source_hashes_stable'] is r['normal_close_verified'] is r['zero_business_intents'] is True
 assert a['status']=='root_zero_business_recovery_verified' and a['normal_close_verified'] is a['hard_refresh_no_replay'] is a['one_recovery'] is a['zero_business_intents'] is True
 assert a['report_sha256']==sha(ROOT/'var/t1290-loading01/report.json') and a['raw_sha256']==r['raw_sha256']==sha(ROOT/'var/t1290-loading01/packets.ndjson')
 lease=read(ROOT/'var/t1290-lease01.json');assert lease['status']=='released' and lease['normal_close_verified'] is True and lease['report_sha256']==a['report_sha256'] and lease['raw_sha256']==a['raw_sha256']
 assert all(sha(ROOT/p)==h for p,h in r['source_sha256'].items())
 states=[q['state'] for q in r['steps'] if q['step']=='final_assets'];assert len(states)==1;final=states[0]
 expected=dict(final_gold=final['world']['player']['gold'],expected_by_socket={'0:'+str(i):final['world']['inventory']['pocket'][str(i)] for i in (1,15,19,20,21)})
 assert expected==a['selected_save_expected']==read(ROOT/'var/t1289/expected-candidate-from-actual824.json')
 assert fixed._expected(expected) and expected['final_gold']==4159077335 and not any(v['item']==878 for group in final['world']['inventory'].values() for v in group.values())
 deployment=read(m.DEPLOY)
 def attest():
  s=m.attest(deployment)
  assert all(m.json_equal(s[k],r['terminal_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert s['epoch']==828 and s['transport']['last_close']==dict(epoch=827,complete=True,roles=['login','manager','zone'])
  return s
 before=attest();names=set(r['source_sha256'])|set(pins)|{SELF,'var/t1292-proof-pins.json','tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p) for p in sorted(names)}
 if sys.argv[1:] == ['--check']:
  print(json.dumps(dict(status='selected878_preflight_verified',source_count=len(hashes),proof_pins=len(pins),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1292-selected-save01.json';active=ROOT/'var/t1292-selected-save01-lease-active.json';released=ROOT/'var/t1292-selected-save01-lease.json'
 assert not any(p.exists() for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1292 one fixed five-row19 selected878 save SELECT',character='arlen1707',slot=0,game_actions=False,maximum_console_sessions=1,retries=0,
  before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same owned offline828')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,selected_save=True,query=fixed.QUERY,query_sha256=hashlib.sha256(fixed.QUERY.encode()).hexdigest(),columns=fixed.COLUMNS,expected=expected,proof_pins=pins,
  source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),original_actual_status=actual['status'],original_actual_failure=actual['failure'],
  accepted_actual_outcome='confirmed_8_1',zero_consumption_recovery_verified=True,complete=False,selected_fields_matched=False,console_logged_out=False,observed_start_utc=now(),
  limitations=['Only selected three201,876,8593 and zero878 residual with GP after normal closure.','Serial newly observed; no wire preimage or global uniqueness claim.','No full-database, combat benefit, Windows, active-pet-vitals or crash durability claim.'])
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
 if after is not None:put(ROOT/'var/t1292-selected-save01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k] for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}));return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
