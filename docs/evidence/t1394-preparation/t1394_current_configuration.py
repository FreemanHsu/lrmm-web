"""Root one fixed808 configuration SELECT; existing private transport."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1394_current_configuration.py'
PINS=json.loads((ROOT/'var/t1394-proof-pins.json').read_text())

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):
 assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 assert sys.argv[1:] in (['--check'],['--execute'])
 assert {SELF,'var/t1394/matcher.py','var/t1394/query.sql','var/t1394/expected.json','var/t1394/schema.json','var/t1392/checks.json','var/t1392/REVIEW.md','var/t1387_dye807_prepared.py','var/t1390-selected-save01.json','var/t1390-selected-save01-lease.json','var/t1390-selected-save01-offline-after.json'}<=set(PINS)
 assert all(sha(ROOT/p)==h for p,h in PINS.items()),'Frozen proof/design changed'
 saved_before_import=read(ROOT/'var/t1390-selected-save01.json')
 assert all(sha(ROOT/p)==h for p,h in saved_before_import['source_sha256_start'].items()),'Latest selected-save sources changed'
 m=module('t1394_owned_attestation','var/t1387_dye807_prepared.py');fixed=module('t1394_configuration','var/t1394/matcher.py')
 query,fields,expected=fixed.QUERY,list(fixed.FIELDS),fixed.expected_rows()
 assert query==(ROOT/'var/t1394/query.sql').read_text().strip()
 assert hashlib.sha256(query.encode()).hexdigest()=='b6cb5fe1e458b5fa3c49c974a098a9d09094f68c8e7f9519d4da875f49aab7ff'
 assert expected==read(ROOT/'var/t1394/expected.json') and len(expected)==1 and len(expected[0])==27
 assert expected[0]==[808,2,200]+[0]*19+[1,1,5,200,22176]
 saved=read(ROOT/'var/t1390-selected-save01.json');lease_prior=read(ROOT/'var/t1390-selected-save01-lease.json');terminal=read(ROOT/'var/t1390-selected-save01-offline-after.json')
 assert all(saved[k] is True for k in ('complete','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')) and lease_prior['status']=='released' and lease_prior['result_sha256']==sha(ROOT/'var/t1390-selected-save01.json')
 current=m.sources()[1];deployment=read(m.DEPLOY)
 def attest():
  state=m.attest(deployment)
  assert all(equal(state[k],terminal[k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert state['epoch']==857 and state['transport']['last_close']==dict(epoch=856,complete=True,roles=['login','manager','zone'])
  return state
 before=attest()
 names=set(current)|set(PINS)|{SELF,'var/t1394-proof-pins.json','tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','var/t1394/matcher.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p)for p in sorted(names)}
 if sys.argv[1]=='--check':
  print(json.dumps(dict(status='fixed_configuration_preflight_verified',source_count=len(hashes),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1394-current-configuration01.json';active=ROOT/'var/t1394-current-configuration01-lease-active.json';released=ROOT/'var/t1394-current-configuration01-lease.json'
 assert not any(p.exists()for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1394 one fixed808 configuration SELECT',character=None,game_actions=False,maximum_console_sessions=1,retries=0,before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same owned offline857')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,configuration_only=True,query=query,query_sha256=hashlib.sha256(query.encode()).hexdigest(),fields=fields,expected_original=expected,proof_pins=PINS,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),complete=False,configuration_matched=False,console_logged_out=False,observed_start_utc=now(),limitations=['Only current808 complete22 numeric purchase configuration and unique effect5/200/22176.','No gameplay,random/upgrade outcome,assets or save acceptance.','No capability enabled merely by this query.'])
 after=None
 try:
  reply=run_fixed_query(load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),query,allowed_queries=(query,))
  result.update(rows=reply.get('tabular_rows'),console_logged_out=reply.get('console_logged_out'),configuration_matched=fixed.classify_rows(reply.get('tabular_rows')))
 except Exception as error:result['error_type']=type(error).__name__
 finally:
  try:after=attest()
  except Exception as error:result['offline_error_type']=type(error).__name__
 result.update(source_sha256_end={p:sha(ROOT/p)for p in names},observed_end_utc=now())
 result['source_hashes_stable']=result['source_sha256_start']==result['source_sha256_end']
 result['evidence_stable']=all(sha(ROOT/p)==h for p,h in PINS.items())
 result['offline_unchanged']=after is not None and all(equal(before[k],after[k])for k in ('mode','epoch','phase','world','pending','latest','ready','connected','transport','retry'))
 result['complete']=result['configuration_matched'] and result['console_logged_out'] is True and result['source_hashes_stable'] and result['evidence_stable'] and result['offline_unchanged']
 put(out,result)
 if after is not None:put(ROOT/'var/t1394-current-configuration01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k]for k in ('complete','configuration_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}))
 return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
