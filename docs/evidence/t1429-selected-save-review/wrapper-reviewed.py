"""Root single SELECT for actual slot2 GP/SP/full skills after learned7 logout."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1428_selected_save.py'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 assert sys.argv[1:] in (['--check'],['--execute'])
 pins=read(ROOT/'var/t1428-proof-pins.json')
 required={SELF,'var/t1422-learning01/report.json','var/t1422-learning01/packets.ndjson','var/t1422-learning01/root-audit.json','var/t1422-learning01/execution-sources.tar.gz','var/t1422-learning01/execution-source-members.json','var/t1422-lease01.json','var/t1427/audit.json','var/t1427/REVIEW.md','var/t1424/actual-expected.json','var/t1424/query.sql','var/t1424/expected_candidate.py','var/t1424/REVIEW.md','var/t1424/check-01.log','tools/check_learning_result_save.py'}
 assert required<=set(pins) and all(sha(ROOT/p)==h for p,h in pins.items())
 m=module('t1428_owned','var/t1422_learning.py')
 original=module('t1428_projection','var/t1424/expected_candidate.py')
 query=(ROOT/'var/t1424/query.sql').read_text().strip()
 assert hashlib.sha256(query.encode()).hexdigest()=='32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3'
 r=read(ROOT/'var/t1422-learning01/report.json');a=read(ROOT/'var/t1422-learning01/root-audit.json')
 assert r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors'] and not r.get('failure')
 assert r['normal_close_verified'] is r['source_hashes_stable'] is r['ended_offline'] is True
 assert a['status']=='root_single7_actual_verified' and a['normal_close_verified'] is a['one_learning'] is a['hard_refresh_no_replay'] is a['recovery_no_replay'] is True
 assert a['report_sha256']==sha(ROOT/'var/t1422-learning01/report.json') and a['raw_sha256']==r['raw_sha256']==sha(ROOT/'var/t1422-learning01/packets.ndjson')
 independent=read(ROOT/'var/t1427/audit.json')
 assert independent['status']=='independent_single7_actual_verified' and independent['report_sha256']==a['report_sha256'] and independent['raw_sha256']==a['raw_sha256'] and independent['archive_sha256']==sha(ROOT/'var/t1422-learning01/execution-sources.tar.gz')
 assert independent['source_count']==len(r['source_sha256']) and independent['lease_released'] is True and independent['offline_epoch']==r['terminal_state']['epoch']
 lease=read(ROOT/'var/t1422-lease01.json');assert lease['status']=='released' and lease['normal_close_verified'] is True and lease['report_sha256']==a['report_sha256'] and lease['raw_sha256']==a['raw_sha256']
 assert all(sha(ROOT/p)==h for p,h in r['source_sha256'].items())
 expected=original.expected_seven(r);assert expected==read(ROOT/'var/t1424/actual-expected.json')
 assert type(expected) is list and 1<=len(expected)<=32 and all(type(row) is list and len(row)==5 and all(type(v) is int for v in row) for row in expected)
 assert expected[0][0]==0 and 0<=expected[0][1]<=0xffffffff and 0<=expected[0][2]<=65535 and expected[0][3:]==[0,1]
 assert all(row[0]==1 and 1<=row[1]<=31 and 0<=row[2]<=9 and 0<=row[3]<=65535 and row[4]==1 for row in expected[1:])
 assert len({row[1] for row in expected[1:]})==len(expected)-1 and [1,7,0,0,1] in expected
 states=lambda name:[q['state'] for q in r['steps'] if q['step']==name]
 assert len(states('fresh_entry'))==len(states('recovered'))==1
 fresh,final=states('fresh_entry')[0],states('recovered')[0]
 assert final['world']['player']['gold']==fresh['world']['player']['gold']-4000 and final['world']['skill_points']==fresh['world']['skill_points']
 assert not any(q['skill']==7 for q in fresh['world']['skills'])
 assert sorted(final['world']['skills'],key=lambda q:q['skill'])==sorted(fresh['world']['skills']+[dict(skill=7,level=0,allocated_sp=0)],key=lambda q:q['skill'])
 assert [q['body']['skill'] for q in r['requests'] if q['path']=='/api/skills/learn']==[7]
 deployment=read(m.DEPLOY)
 def attest():
  s=m.attest(deployment)
  assert all(s[k]==r['terminal_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert s['epoch']==final['epoch']+1 and s['transport']['last_close']==dict(epoch=final['epoch'],complete=True,roles=['login','manager','zone'])
  return s
 before=attest();names=set(r['source_sha256'])|set(pins)|{SELF,'var/t1428-proof-pins.json','tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_learning_result_save.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p) for p in sorted(names)}
 if sys.argv[1:] == ['--check']:
  print(json.dumps(dict(status='selected_learning7_preflight_verified',source_count=len(hashes),proof_pins=len(pins),expected_rows=len(expected),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1428-selected-save01.json';active=ROOT/'var/t1428-selected-save01-lease-active.json';released=ROOT/'var/t1428-selected-save01-lease.json'
 assert not any(p.exists() for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1428 one fixed5 full-skills GP SP selected save SELECT after actual7',character='1707120702',slot=2,game_actions=False,maximum_console_sessions=1,retries=0,before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same reviewed own offline')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,selected_save=True,query=query,query_sha256=hashlib.sha256(query.encode()).hexdigest(),columns=5,expected=expected,proof_pins=pins,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),original_actual_status=r['status'],complete=False,selected_fields_matched=False,console_logged_out=False,observed_start_utc=now(),limitations=['Only owned slot2 GP/SP and all skill rows after normal logout.','No full database, active-pet vitals, level0 casting, Windows or crash durability claim.'])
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
 if after is not None:put(ROOT/'var/t1428-selected-save01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k] for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}));return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
