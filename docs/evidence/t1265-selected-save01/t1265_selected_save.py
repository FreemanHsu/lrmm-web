"""Root one fixed selected1027/9003 SELECT; reuse existing private transport."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1265_selected_save.py'
PINS={'var/t1255-actual01/report.json': '3180a49cb1dc302b8b17f78028fe5d1e833e40a1a486e5b6276f3500b0a3d813', 'var/t1255-actual01/packets.ndjson': 'd22b5ee2e1af0854f87b4ddaf779a1537511c67c8f3a75f563998344652498bb', 'var/t1255-actual01/root-audit.json': '47691fe1d517e5abcc9a119cde5f1f451c16e95f922f216eee0e7ffad53c3d18', 'docs/evidence/t1255-blessed-synergy-actual01/execution-sources.tar.gz': 'd8840e4362e6bea47651f62f76bda58cf3f092283e9b1ce774ac0194a2e07916', 'docs/evidence/t1258-blessed-actual-review/audit.json': '9c828b8c642b4feac005710360bee1c07c29e113647e9944a72783acde42bdc4', 'var/t1255-actual01-lease.json': 'e7e8412013bfbc33107c4ecac23c55c7188f86b66150a02156bea880b670398a', 'var/t1255_root_runner.py': '38c7775878a9a706d22d510b989f3f921b1af26ff6143fa9f03fbd45ed4d4824', 'var/t1260/selected_save_matcher.py': '51f2ec9eb54e43468cdd9fde2b002ff1e4243448ce3d89993edf10c39411ddff', 'var/t1260/expected-from-actual819.json': '437225fcafef114acea50f7bd2c36978dfa7e8a986c174b5742c557d49a549d8', 'var/t1260/actual-references.json': '4c58853151a84031515b517f0c46a77c0df2945ac11a7520646eb031b4d8f0ce', 'var/t1260/query-design.json': '30d74a8b470e0e0c4e128ed7e923e55cc6ee2e3b399db16da79e9e0a2bf81152', 'var/t1261-reviewed-source-changes.json': 'f603aa91b28dd3ff2cb6c0b5f0d07c518c510e0f76f81627be3225279861e96e', 'var/t1261_actual_audit.py': '34dac97e301008b5d27f4eba07c3737235e320a56f25a9ce434abcd0f75fe093'}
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
 m=module('t1265_owned_attestation','var/t1255_root_runner.py');fixed=module('t1265_matcher','var/t1260/selected_save_matcher.py')
 assert sha(ROOT/'var/t1260/selected_save_matcher.py')=='51f2ec9eb54e43468cdd9fde2b002ff1e4243448ce3d89993edf10c39411ddff'
 assert hashlib.sha256(fixed.QUERY.encode()).hexdigest()=='f34f23c02b4c32cb13591786af438d9bf9102f02e85b11f05392855e0c76e694'
 r=read(ROOT/'var/t1255-actual01/report.json');audit=read(ROOT/'var/t1255-actual01/root-audit.json');ind=read(ROOT/'docs/evidence/t1258-blessed-actual-review/audit.json')
 assert r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Only known bounded fresh-entry timer decrease')
 assert r['normal_close_verified'] is True and r['ended_offline'] is True and r['source_hashes_stable'] is True and not r['errors'] and r['root_action_required'] is False
 assert audit['status']=='root_synergy_upgrade_verified' and audit['outcome']=='upgraded' and audit['normal_close_verified'] is True
 for proof in (audit,ind):assert proof['report_sha256']==PINS['var/t1255-actual01/report.json'] and proof['raw_sha256']==PINS['var/t1255-actual01/packets.ndjson']
 assert len(ind['checks'])==83 and all(v is True for v in ind['checks'].values())
 assert audit['execution_source_archive_sha256']==PINS['docs/evidence/t1255-blessed-synergy-actual01/execution-sources.tar.gz']
 prior_lease=read(ROOT/'var/t1255-actual01-lease.json');assert prior_lease['status']=='released' and prior_lease['normal_close_verified'] is True
 current=m.sources()[1];changed={n:dict(executed=h,current=current[n])for n,h in r['source_sha256'].items()if current[n]!=h}
 assert changed==audit['reviewed_helper_changes'],'Only independently reviewed finite recovery-helper changes allowed'
 states=[q['state']for q in r['steps']if q['step']=='root_failed_current'];assert len(states)==1
 final=states[0];op=r['synergy_upgrade_receipts'][1]['receipt'];inventory=final['world']['inventory']
 expected=dict(final_gold=final['world']['player']['gold'],material=inventory['pocket'].get(str(op['material_slot'])),target=inventory['equipment']['2'])
 assert m.json_equal(expected['material'],op['expected_after']['material']) and m.json_equal(expected['target'],dict(op['expected_after']['target'],slot=2))
 assert m.json_equal(expected,read(ROOT/'var/t1260/expected-from-actual819.json'))
 assert expected['final_gold']==4164079835 and expected['material']['count']==86 and expected['target']['synergy_level']==25
 deployment=read(m.DEPLOY)
 def attest():
  s=m.attest(deployment)
  assert all(m.json_equal(s[k],r['terminal_state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert s['epoch']==820 and s['transport']['last_close']==dict(epoch=819,complete=True,roles=['login','manager','zone'])
  return s
 before=attest()
 names=set(current)|set(PINS)|{SELF,'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p)for p in sorted(names)}
 if sys.argv[1]=='--check':
  print(json.dumps(dict(status='fixed_selected_save_preflight_verified',source_count=len(hashes),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1265-selected-save01.json';active=ROOT/'var/t1265-selected-save01-lease-active.json';released=ROOT/'var/t1265-selected-save01-lease.json'
 assert not any(p.exists()for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1265 one fixed selected1027/9003 save SELECT',character='arlen1707',slot=0,game_actions=False,maximum_console_sessions=1,retries=0,before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same owned offline820')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,selected_save=True,query=fixed.QUERY,query_sha256=hashlib.sha256(fixed.QUERY.encode()).hexdigest(),columns=fixed.COLUMNS,expected=expected,proof_pins=PINS,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),original_actual_status=r['status'],original_actual_failure=r['failure'],accepted_actual_outcome='upgraded',complete=False,selected_fields_matched=False,console_logged_out=False,observed_start_utc=now(),limitations=['Only selected1027/9003 fields and GP after normal close.','Serial newly read without wire preimage; no global uniqueness claim.','No full-database, vitals, benefit, Windows or crash-durability claim.'])
 after=None
 try:
  reply=run_fixed_query(load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),fixed.QUERY,allowed_queries=fixed.ALLOWED_QUERIES)
  result.update(rows=reply.get('tabular_rows'),console_logged_out=reply.get('console_logged_out'),selected_fields_matched=fixed.matching_rows(reply.get('tabular_rows'),expected))
  if result['selected_fields_matched']:result['serial_observations']=fixed.serial_observations(result['rows'],expected)
 except Exception as error:result['error_type']=type(error).__name__
 finally:
  try:after=attest()
  except Exception as error:result['offline_error_type']=type(error).__name__
 result.update(source_sha256_end={p:sha(ROOT/p)for p in names},observed_end_utc=now())
 result['source_hashes_stable']=result['source_sha256_start']==result['source_sha256_end']
 result['evidence_stable']=all(sha(ROOT/p)==h for p,h in PINS.items())
 result['offline_unchanged']=after is not None and all(m.json_equal(before[k],after[k])for k in ('mode','epoch','phase','world','pending','latest','ready','connected','transport','retry'))
 result['complete']=result['selected_fields_matched'] and result['console_logged_out'] is True and result['source_hashes_stable'] and result['evidence_stable'] and result['offline_unchanged']
 put(out,result)
 if after is not None:put(ROOT/'var/t1265-selected-save01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k]for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}))
 return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
