"""Root one fixed1027/9003/hero0 configuration SELECT; existing private transport."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SELF='var/t1243_current_configuration.py'
PINS={'var/t1227_root_runner.py': 'b035982c4d4d10ecce465aa0893a4aa239aa9f086ba374aa5bf99c4907235131', 'var/t1239-selected-save01.json': '0afa21be588867f779ef9fd4a614fd2b118b92c9ed3385e3b8fb447835b0abb0', 'var/t1239-selected-save01-lease.json': '24c27ae2d7ba4acf1d472d99ca0ee4c0c61ec072723503583ceab5c964335d44', 'var/t1239-selected-save01-offline-after.json': '1bc318e4f842370ffccf900368230c28596feff57b084dddae2654e6a6489eca', 'var/t1240/configuration-fields.json': '36251cdd2c102c1243d45e89933a4b61d038d6891a91cb0eb37a8e3ad16ba75a', 'var/t1240/evidence.json': 'e527d021337ade7457b92efcf8131b353b96247cb6de6696687e0c41c1551409', 'var/t1241/matcher_design.py': 'a3da257a43fe3af9179d875e765b3abcae22b232ef07f78b9c2a4e6671a1b00f', 'var/t1241/query-design.json': '3bffc769d2c5382376216e1552d92d7bd7e15ee17b563806c84c428f0ad20ba8', 'var/t1241/REVIEW.md': 'aebdb570d92c6dbb638d0935f36c33baf0d626695733300be5a4292a748ff421'}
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
 m=module('t1243_owned_attestation','var/t1227_root_runner.py');fixed=module('t1243_matcher','var/t1241/matcher_design.py')
 assert sha(ROOT/'var/t1241/matcher_design.py')=='a3da257a43fe3af9179d875e765b3abcae22b232ef07f78b9c2a4e6671a1b00f'
 assert hashlib.sha256(fixed.QUERY.encode()).hexdigest()=='888d173c7d1f79173f16e0ffae8f99d8494d500c81c2822a426cc1097f2a0d5e'
 design=read(ROOT/'var/t1241/query-design.json');original=read(ROOT/'var/t1240/configuration-fields.json')
 assert fixed.EXPECTED_ROWS[0][1:50]==tuple(original['item1027']['expected_numeric_fields'][k]for k in fixed.BRANCH_COLUMNS['12410'][1:50])
 assert fixed.EXPECTED_ROWS[0][50:]==(1,0)
 assert fixed.EXPECTED_ROWS[1][1:19]==tuple(original['item9003']['expected'][k]for k in original['item9003']['fields']) and fixed.EXPECTED_ROWS[1][19]==1
 assert fixed.EXPECTED_ROWS[2][1:4]==(original['hero0']['type'],original['hero0']['equip_able'],1)
 saved=read(ROOT/'var/t1239-selected-save01.json');lease_prior=read(ROOT/'var/t1239-selected-save01-lease.json');terminal=read(ROOT/'var/t1239-selected-save01-offline-after.json')
 assert all(saved[k] is True for k in ('complete','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')) and lease_prior['status']=='released'
 current=m.sources()[1];deployment=read(m.DEPLOY)
 def attest():
  state=m.attest(deployment)
  assert all(m.json_equal(state[k],terminal[k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
  assert state['epoch']==816 and state['transport']['last_close']==dict(epoch=815,complete=True,roles=['login','manager','zone'])
  return state
 before=attest()
 names=set(current)|set(PINS)|{SELF,'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py',str(m.DEPLOY.relative_to(ROOT))}
 hashes={p:sha(ROOT/p)for p in sorted(names)}
 if sys.argv[1]=='--check':
  print(json.dumps(dict(status='fixed_configuration_preflight_verified',source_count=len(hashes),SQLs=0,game_POSTs=0)));return 0
 out=ROOT/'var/t1243-current-configuration01.json';active=ROOT/'var/t1243-current-configuration01-lease-active.json';released=ROOT/'var/t1243-current-configuration01-lease.json'
 assert not any(p.exists()for p in (out,active,released))
 lease=dict(owner='root',status='active',purpose='T1243 one fixed1027/9003/hero0 configuration SELECT',character=None,game_actions=False,maximum_console_sessions=1,retries=0,before=before,gateway_pid=deployment['gateway_pid'],ssh_pid=deployment['ssh_pid'],source_sha256=hashes,issued_at_utc=now(),expected_end='console normal logout and same owned offline816')
 put(active,lease)
 result=dict(read_only=True,actual_game_server=False,configuration_only=True,query=fixed.QUERY,query_sha256=hashlib.sha256(fixed.QUERY.encode()).hexdigest(),branch_columns=fixed.BRANCH_COLUMNS,expected_original=fixed.EXPECTED_ROWS,proof_pins=PINS,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,lease_sha256=sha(active),complete=False,configuration_matched=False,console_logged_out=False,observed_start_utc=now(),limitations=['Only current1027 full numeric configuration,9003 equipment provider fields and hero0 mask.','No gameplay,random/upgrade outcome,assets or save acceptance.','No capability enabled merely by this query.'])
 after=None
 try:
  reply=run_fixed_query(load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),fixed.QUERY,allowed_queries=fixed.ALLOWED_QUERIES)
  result.update(rows=reply.get('tabular_rows'),console_logged_out=reply.get('console_logged_out'),configuration_matched=fixed.matches(reply.get('tabular_rows')))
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
 if after is not None:put(ROOT/'var/t1243-current-configuration01-offline-after.json',after)
 if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable'] and result['evidence_stable']:
  lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
 print(json.dumps({k:result[k]for k in ('complete','configuration_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')}))
 return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
