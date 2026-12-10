"""Root one fixed201/878/5910 configuration SELECT; existing private transport."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1269_current_configuration.py'
PINS={'var/t1255_root_runner.py': '38c7775878a9a706d22d510b989f3f921b1af26ff6143fa9f03fbd45ed4d4824', 'var/t1265-selected-save01.json': 'c94b3966cd71c8a9daf6f1165d4beb8e4b6d9f0fab7c72a13f9dace43ac7cbb7', 'var/t1265-selected-save01-lease.json': '5edfb8710f7ed53975e5ee3f66abda8b9b62ceac0e7525cc3e2e88d26df2e55a', 'var/t1265-selected-save01-offline-after.json': '808d24ff4c52d3bdf67f482b872e8c5b4d6460617dcec4d59d658d1a1a5f2422', 'tools/check_enchant_configuration.py': '9cb6b71cd9aafb272ec4ee173f770ca065a97073ad2be3c40ae0995aee3cbc28', 'tests/unit/test_refined_strength_configuration.py': 'd3080202710c93e6d724c645ef1e7e9344bfa0f31c89f64afa137c933a9be424', 'docs/tasks/T1266-refined-strength-shared-contract.md': '524a6d489f48b4538da2e7f3b18677e5223e755ba066acc0798cad1e78732ffb', 'docs/tasks/T1267-refined-strength-config.md': '33aede8ca67d7a9786a74acb50ddee4d104f601d781dc215ba7173bb757fb420', 'docs/evidence/t1182-evasion-source/source-evidence.json': '5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1', 'docs/evidence/t1264-strength-contract-review/fixed-query-proposal.json': 'ca91b5b1e12fd0589bab70d4c3858cf63150d3023e07c239ff0217a4fc80f662', 'docs/evidence/t1264-strength-contract-review/REVIEW.md': 'cfc6ada18f2ba5786aa8ae1d4e3486f37040168665e19a6f4b56ee439802dd6d'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):
 assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 assert sys.argv[1:] in (['--check'],['--execute'])
 assert all(sha(ROOT/p)==h for p,h in PINS.items()),'Frozen proof/design changed'
 m=module('t1269_owned_attestation','var/t1255_root_runner.py');fixed=module('t1269_configuration','tools/check_enchant_configuration.py')
 source,query,fields,expected=fixed.configuration(material878=True)
 proposal=read(ROOT/'docs/evidence/t1264-strength-contract-review/fixed-query-proposal.json')
 assert query==proposal['query'] and fields==proposal['fields'] and expected==proposal['expected_original']
 assert len(expected)==3 and all(len(row)==54 for row in expected)
 assert all(row[49:]==[1,1,3,1,3] for row in expected)
 saved=read(ROOT/'var/t1265-selected-save01.json');lease_prior=read(ROOT/'var/t1265-selected-save01-lease.json');terminal=read(ROOT/'var/t1265-selected-save01-offline-after.json')
 assert all(saved[k] is True for k in ('complete','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')) and lease_prior['status']=='released'
 current=m.sources()[1];deployment=read(m.DEPLOY)
 def attest():
  state=m.attest(deployment)
  assert all(m.json_equal(state[k],terminal[k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert state['epoch']==820 and state['transport']['last_close']==dict(epoch=819,complete=True,roles=['login','manager','zone'])
  return state
 before=attest()
 names=set(current)|set(PINS)|{SELF,'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p)for p in sorted(names)}
 if sys.argv[1]=='--check':
  print(json.dumps(dict(status='fixed_configuration_preflight_verified',source_count=len(hashes),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1269-current-configuration01.json';active=ROOT/'var/t1269-current-configuration01-lease-active.json';released=ROOT/'var/t1269-current-configuration01-lease.json'
 assert not any(p.exists()for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1269 one fixed201/878/5910 configuration SELECT',character=None,game_actions=False,maximum_console_sessions=1,retries=0,before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same owned offline820')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,configuration_only=True,query=query,query_sha256=hashlib.sha256(query.encode()).hexdigest(),fields=fields,expected_original=expected,proof_pins=PINS,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),complete=False,configuration_matched=False,console_logged_out=False,observed_start_utc=now(),limitations=['Only current201/878/5910 complete49 numeric configuration and unique878 effect3/1/3.','No gameplay,random/upgrade outcome,assets or save acceptance.','No capability enabled merely by this query.'])
 after=None
 try:
  reply=run_fixed_query(load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),query,allowed_queries=(query,))
  result.update(rows=reply.get('tabular_rows'),console_logged_out=reply.get('console_logged_out'),configuration_matched=fixed.classify_rows(reply.get('tabular_rows'),expected))
 except Exception as error:result['error_type']=type(error).__name__
 finally:
  try:after=attest()
  except Exception as error:result['offline_error_type']=type(error).__name__
 result.update(source_sha256_end={p:sha(ROOT/p)for p in names},observed_end_utc=now())
 result['source_hashes_stable']=result['source_sha256_start']==result['source_sha256_end']
 result['evidence_stable']=all(sha(ROOT/p)==h for p,h in PINS.items())
 result['offline_unchanged']=after is not None and all(m.json_equal(before[k],after[k])for k in ('mode','epoch','phase','world','pending','latest','ready','connected','transport','retry'))
 result['complete']=result['configuration_matched'] and result['console_logged_out'] is True and result['source_hashes_stable'] and result['evidence_stable'] and result['offline_unchanged']
 put(out,result)
 if after is not None:put(ROOT/'var/t1269-current-configuration01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k]for k in ('complete','configuration_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}))
 return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
