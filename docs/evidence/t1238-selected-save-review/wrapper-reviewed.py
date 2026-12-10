"""Root one fixed selected1018/9004 SELECT; reuse existing private transport."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1239_selected_save.py'
PINS={'var/t1227-actual01/report.json': '1cc49355b9f2d6320d62a530879e3297c619e76439f5a634e94812fb79348874', 'var/t1227-actual01/packets.ndjson': '4ba363c109526b7762951525c9d4d13c8b1450e84f8fff1661f1a54e1133ded1', 'var/t1227-actual01/root-audit.json': '4448925944404dfb5ab6ca6c531615b3547971bd74ed1c35086b276a5978d5ab', 'docs/evidence/t1227-synergy-actual01/execution-sources.tar.gz': '875664f75877b51eec8955876e24bcbcd1361193cd2b3e372842a229016075bd', 'docs/evidence/t1235-synergy-actual-review/audit.json': '2d4967e3df8d2fab69252517f30644883a8da894a7d4edf9e36960ecc1617a93', 'var/t1227-actual01-lease.json': 'b673e89ae09b4b7508125ec68e04b06783af95a5a7e9080d2244a17fef86427d', 'var/t1227_root_runner.py': 'b035982c4d4d10ecce465aa0893a4aa239aa9f086ba374aa5bf99c4907235131', 'var/t1237/selected_save_matcher.py': 'aaf7112e24ef6b813740706e30b51c4fd322b12c182734cf3aae9c96137c3f2c', 'var/t1238/REVIEW.md': '73b68b0b5396e4bc43d61d43f27b69d9e65bebe030eef4a4815fe9f6e71ae1c2', 'docs/evidence/t1232-selected-save-design/query-design.json': '464bc95b5985c0271d618b0c16e271503ad131c70aa24d28f194708e0aacf724'}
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
 m=module('t1239_owned_attestation','var/t1227_root_runner.py');fixed=module('t1239_matcher','var/t1237/selected_save_matcher.py')
 assert sha(ROOT/'var/t1237/selected_save_matcher.py')=='aaf7112e24ef6b813740706e30b51c4fd322b12c182734cf3aae9c96137c3f2c'
 assert hashlib.sha256(fixed.QUERY.encode()).hexdigest()=='2a425d8d3609db2d34d01bf45a34e273e3a93d56eb34576da3dd141b2c9b8708'
 r=read(ROOT/'var/t1227-actual01/report.json');audit=read(ROOT/'var/t1227-actual01/root-audit.json');ind=read(ROOT/'docs/evidence/t1235-synergy-actual-review/audit.json')
 assert r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Unexpected economic/stat/effect packet in recovery entry')
 assert r['normal_close_verified'] is True and r['ended_offline'] is True and r['source_hashes_stable'] is True and not r['errors'] and r['root_action_required'] is False
 assert audit['status']=='root_synergy_upgrade_verified' and audit['outcome']=='upgraded' and audit['normal_close_verified'] is True
 for proof in (audit,ind):assert proof['report_sha256']==PINS['var/t1227-actual01/report.json'] and proof['raw_sha256']==PINS['var/t1227-actual01/packets.ndjson']
 assert len(ind['checks'])==81 and all(v is True for v in ind['checks'].values())
 assert audit['execution_source_archive_sha256']==PINS['docs/evidence/t1227-synergy-actual01/execution-sources.tar.gz']
 prior_lease=read(ROOT/'var/t1227-actual01-lease.json');assert prior_lease['status']=='released' and prior_lease['normal_close_verified'] is True
 current=m.sources()[1];changed={n:dict(executed=h,current=current[n])for n,h in r['source_sha256'].items()if current[n]!=h}
 assert changed==audit['reviewed_helper_changes'],'Only independently reviewed finite recovery-helper changes allowed'
 states=[q['state']for q in r['steps']if q['step']=='root_failed_current'];assert len(states)==1
 final=states[0];op=r['synergy_upgrade_receipts'][1]['receipt'];inventory=final['world']['inventory']
 expected=dict(final_gold=final['world']['player']['gold'],material=inventory['pocket'].get(str(op['material_slot'])),target=inventory['equipment']['6'])
 assert m.json_equal(expected['material'],op['expected_after']['material']) and m.json_equal(expected['target'],dict(op['expected_after']['target'],slot=6))
 assert expected['final_gold']==4164079835 and expected['material']['count']==93 and expected['target']['synergy_level']==25
 deployment=read(m.DEPLOY)
 def attest():
  s=m.attest(deployment)
  assert all(m.json_equal(s[k],r['terminal_state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert s['epoch']==816 and s['transport']['last_close']==dict(epoch=815,complete=True,roles=['login','manager','zone'])
  return s
 before=attest()
 names=set(current)|set(PINS)|{SELF,'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p)for p in sorted(names)}
 if sys.argv[1]=='--check':
  print(json.dumps(dict(status='fixed_selected_save_preflight_verified',source_count=len(hashes),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1239-selected-save01.json';active=ROOT/'var/t1239-selected-save01-lease-active.json';released=ROOT/'var/t1239-selected-save01-lease.json'
 assert not any(p.exists()for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1239 one fixed selected1018/9004 save SELECT',character='arlen1707',slot=0,game_actions=False,maximum_console_sessions=1,retries=0,before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same owned offline816')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,selected_save=True,query=fixed.QUERY,query_sha256=hashlib.sha256(fixed.QUERY.encode()).hexdigest(),columns=fixed.COLUMNS,expected=expected,proof_pins=PINS,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),original_actual_status=r['status'],original_actual_failure=r['failure'],accepted_actual_outcome='upgraded',complete=False,selected_fields_matched=False,console_logged_out=False,observed_start_utc=now(),limitations=['Only selected1018/9004 fields and GP after normal close.','Serial newly read without wire preimage; no global uniqueness claim.','No full-database, vitals, benefit, Windows or crash-durability claim.'])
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
 if after is not None:put(ROOT/'var/t1239-selected-save01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k]for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}))
 return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
