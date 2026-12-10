"""Root single SELECT for actual slot2 GP/SP/full skills after completed7 reentry/recovery logout."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1449_selected_save.py'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 assert sys.argv[1:] in (['--check'],['--execute'])
 pins=read(ROOT/'var/t1449-proof-pins.json')
 required={SELF,'var/t1444_completed.py','var/t1444-completed01/report.json','var/t1444-completed01/packets.ndjson','var/t1444-completed01/root-audit.json','var/t1444-completed01/execution-sources.tar.gz','var/t1444-completed01/execution-source-members.json','var/t1444-lease01.json','var/t1448/audit.json','var/t1448/REVIEW.md','var/t1447/expected_candidate.py','var/t1447/REVIEW.md','var/t1424/query.sql','var/t1433-single7-02/report.json','var/t1433-single7-02/root-audit.json','var/t1443/audit.json','var/t1433-lease02.json'}
 assert required<=set(pins) and all(sha(ROOT/p)==h for p,h in pins.items())
 frozen=read(ROOT/'var/t1444-completed01/report.json')
 assert all(sha(ROOT/p)==h for p,h in frozen['source_sha256'].items())
 m=module('t1449_owned','var/t1444_completed.py')
 original=module('t1449_projection','var/t1447/expected_candidate.py')
 query=(ROOT/'var/t1424/query.sql').read_text().strip()
 assert query==original.QUERY and hashlib.sha256(query.encode()).hexdigest()==original.QUERY_SHA256=='32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3'
 prior,_,_=m.prior_reference()
 r=read(ROOT/'var/t1444-completed01/report.json');a=read(ROOT/'var/t1444-completed01/root-audit.json');independent=read(ROOT/'var/t1448/audit.json')
 assert a['status']=='root_completed7_reentry_recovery_verified' and all(a[k]is True for k in ('full_assets','zero_business','hard_refresh_no_replay','completed_recovery','normal_close_verified'))
 assert a['report_sha256']==sha(ROOT/'var/t1444-completed01/report.json') and a['raw_sha256']==r['raw_sha256']==sha(ROOT/'var/t1444-completed01/packets.ndjson')
 assert independent['status']=='independent_completed7_reentry_recovery_verified' and independent['report_sha256']==a['report_sha256'] and independent['raw_sha256']==a['raw_sha256']
 assert independent['archive_sha256']==a['archive_sha256']==sha(ROOT/'var/t1444-completed01/execution-sources.tar.gz') and independent['lease_released']is True
 lease=read(ROOT/'var/t1444-lease01.json');assert lease['status']=='released' and lease['normal_close_verified']is True and lease['report_sha256']==a['report_sha256'] and lease['raw_sha256']==a['raw_sha256']
 assert all(sha(ROOT/p)==h for p,h in r['source_sha256'].items())
 expected=original.expected_completed_seven(r,prior);assert original.matching_rows(expected,expected)
 final=next(q['state']for q in r['steps']if q['step']=='recovered')
 deployment=read(m.DEPLOY)
 def attest():
  s=m.attest(deployment)
  assert all(s[k]==r['terminal_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert s['epoch']==final['epoch']+1 and s['transport']['last_close']==dict(epoch=final['epoch'],complete=True,roles=['login','manager','zone'])
  return s
 before=attest();names=set(r['source_sha256'])|set(pins)|{SELF,'var/t1449-proof-pins.json','tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_learning_result_save.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p) for p in sorted(names)}
 if sys.argv[1:] == ['--check']:
  print(json.dumps(dict(status='selected_completed7_preflight_verified',source_count=len(hashes),proof_pins=len(pins),expected_rows=len(expected),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1449-selected-save01.json';active=ROOT/'var/t1449-selected-save01-lease-active.json';released=ROOT/'var/t1449-selected-save01-lease.json'
 assert not any(p.exists() for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1449 one fixed5 full-skills GP SP selected save SELECT after actual completed7',character='1707120702',slot=2,game_actions=False,maximum_console_sessions=1,retries=0,before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same reviewed own offline')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,selected_save=True,query=query,query_sha256=hashlib.sha256(query.encode()).hexdigest(),columns=5,expected=expected,proof_pins=pins,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),original_actual_status=prior['status'],completed_actual_status=r['status'],complete=False,selected_fields_matched=False,console_logged_out=False,observed_start_utc=now(),limitations=['Only owned slot2 GP/SP and all skill rows after normal logout.','No full database, active-pet vitals, combat benefit, Windows or crash durability claim.'])
 after=None
 try:
  reply=run_fixed_query(load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),query,allowed_queries=(query,))
  rows=reply.get('tabular_rows');matched=type(rows) is list and all(type(row) is list and len(row)==5 and all(type(v) is int for v in row) for row in rows) and rows==expected
  result.update(rows=rows,console_logged_out=reply.get('console_logged_out'),selected_fields_matched=matched)
 except Exception as error:result['error_type']=type(error).__name__
 finally:
  try:after=attest()
  except Exception as error:result['offline_error_type']=type(error).__name__
 try:ending={p:sha(ROOT/p) for p in names};result.update(source_sha256_end=ending,source_hashes_stable=hashes==ending,evidence_stable=all(sha(ROOT/p)==h for p,h in pins.items()))
 except Exception as error:result.update(source_hashes_stable=False,evidence_stable=False,source_audit_error_type=type(error).__name__)
 result['observed_end_utc']=now();result['offline_unchanged']=after is not None and all(before[k]==after[k] for k in ('mode','epoch','phase','world','pending','latest','ready','connected','transport','retry'))
 result['complete']=result['selected_fields_matched'] and result['console_logged_out'] is True and result['source_hashes_stable'] and result['evidence_stable'] and result['offline_unchanged'];put(out,result)
 if after is not None:put(ROOT/'var/t1449-selected-save01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k] for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}));return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
