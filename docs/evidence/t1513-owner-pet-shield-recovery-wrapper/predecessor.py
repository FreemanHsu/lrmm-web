"""Pinned actual888 completed7 predecessor, data/reducers only; no wrapper import."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime,timedelta
import hashlib,importlib.util,json,sys,math
ROOT=Path(__file__).resolve().parents[2]
EVIDENCE_SHA={'var/t1512/audit.json': 'd453b7296c5d1e7c029c239b760630b298793e326d665d52d3c37bd6165be27d'} | {'var/t1509-cast01/report.json': 'fcda4d40cc539e2a71d4c80b225d63247e84cbf63989c26ee391b99e39f2002e', 'var/t1509-cast01/packets.ndjson': '64d64cdfd9abab98f1776d3a93fef5d7bf2baa67845c44aeee27302aee09e1a4', 'var/t1509-cast01/root-audit.json': '8460642d74a49acbf62478f4b0753005eb0daae20fb707333ab665a9bbfdc785', 'var/t1509-cast01/execution-sources.tar.gz': '5ef383a12181e71d58fb7d640ee30a86786a6df58ef826ec5eaddfc07f142ebe', 'var/t1509-cast01/offline-after.json': 'eadb87995b1592b995c131bf45a983a897c368ef3322d00bbe366073ab4f2e9e', 'var/t1509-lease01.json': 'f78b63e05df22f79c800c866f31dfc8bc3ae8f0b8ef8dfb753177d5edbe5ac9b'}
CODE_SHA={'tools/check_growth_reentry.py': 'fc9dc1927e4ba4ea1efb9eaa3a228ebbd15a4f73704d948329a6dde580640645', 'tools/check_beginner_reward.py': '631160f332b76236bee81d6561a9d00b40fae3da32e79943c4010b4b00c1aa28', 'tools/check_first_skill_live.py': '12188bda61a7f3894c0c00deb1d89d3adaad5be31519d1934408a61433538887', 'tools/check_self_evasion_live.py': '3bc59cf02883d9cf8248037414e40df82cf21914b1a43f9470d81d9934708fbd', 'tools/check_storage_live.py': '82b6265debcb959a150d326710e39927f733d14722ce2dd988d828a05d3d0161', 'tools/check_storage_reentry.py': 'c5392eb8662c516c51a9b3086a2425815238f231c5e0f4125a3d2281e82b8d54', 'tools/check_storage_expansion_live.py': '8acd3c64a1219bfedc733545e89275307ed15b9c13f2fe382aff4686be71d189'} | {'var/t1513/completed_assets.py': '1b1d387e9f62156a57fd40cce57a7e674111eefa7eeddd03e471dbff86205b4d', 'var/t1482/completed_assets.py': '38713403ba07662f7d4a879b10941c1d0ef6baa897412d5c357d1199bef0df56', 'var/t1475/owner_pet_positive_assets.py': '2c4dcfbe3d0f4d6021240b3a5d8a7384b2947ce5c7657ac9d7dcb776e7cc3d30', 'var/t1417/partial_assets_budget_bridge.py': '852b21a814868c4d070970719b0bf2e2c0963ac547b749079d8e9312977a3102', 'var/t1413/asset_guard.py': '2ba23e0c46e150508ac3d730f265ead7b8d212376009610d55abc5428ac474dc', 'tests/browser/owner_pet_positive_assets.py': '636b058d3f5d0e847e50927b974d5d6e01775bf332b705ecf9c407b0cbd315db', 'tests/browser/test_self_effect_family_live.py': '6c0cf2e22dcb52dd6588fe4dd3c2b463e3c818a5c700eb4129f58f64c57bee67'}
IMPORTED_TOOLS={'tools/check_growth_reentry.py': 'fc9dc1927e4ba4ea1efb9eaa3a228ebbd15a4f73704d948329a6dde580640645', 'tools/check_beginner_reward.py': '631160f332b76236bee81d6561a9d00b40fae3da32e79943c4010b4b00c1aa28', 'tools/check_first_skill_live.py': '12188bda61a7f3894c0c00deb1d89d3adaad5be31519d1934408a61433538887', 'tools/check_self_evasion_live.py': '3bc59cf02883d9cf8248037414e40df82cf21914b1a43f9470d81d9934708fbd', 'tools/check_storage_live.py': '82b6265debcb959a150d326710e39927f733d14722ce2dd988d828a05d3d0161', 'tools/check_storage_reentry.py': 'c5392eb8662c516c51a9b3086a2425815238f231c5e0f4125a3d2281e82b8d54', 'tools/check_storage_expansion_live.py': '8acd3c64a1219bfedc733545e89275307ed15b9c13f2fe382aff4686be71d189'}
ASSET='var/t1513/completed_assets.py'
def require(v,m):
 if not v:raise AssertionError(m)
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  while data:=f.read(1024*1024):h.update(data)
 return h.hexdigest()
def read(p):return json.loads((ROOT/p).read_text())
def load_reference():
 for p,h in {**EVIDENCE_SHA,**CODE_SHA}.items():require((ROOT/p).is_file()and sha(ROOT/p)==h,'Fixed actual888 source/evidence changed: '+p)
 sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
 spec=importlib.util.spec_from_file_location('t1513_adapted_assets',ROOT/ASSET);assets=importlib.util.module_from_spec(spec);spec.loader.exec_module(assets)
 from owner_pet_positive_assets import OwnerPetPositiveAssets
 from test_self_effect_family_live import owner_pet_positive_proof,owner_pet_positive_http_budget
 independent=read('var/t1512/audit.json')
 require(independent['status']=='independent_owner7_pet_first_cast_verified'and independent['complete_transitive_import_runtime_pin_verified']is False,'Actual independent acceptance with original closure limitation')
 require({p:v['sha256']for p,v in independent['imported_tools_outside_execution_archive'].items()}==IMPORTED_TOOLS,'Exact seven identified transitive tools')
 d='var/t1509-cast01/';r=read(d+'report.json');a=read(d+'root-audit.json');lease=read('var/t1509-lease01.json');offline=read(d+'offline-after.json')
 require(r['status']=='observed_requires_root_review'and r['errors']==[]and 'failure'not in r,'Completed real7 only')
 for k in ('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget','actual_one_cast','hard_refresh_zero_POST','owner_pet_positive_cancel_zero_POST'):require(r[k]is True,'Required actual flag: '+k)
 require(a['status']=='root_owner7_pet_first_cast_verified'and a['actual_epoch']==888 and a['offline_epoch']==889 and a['skill']==7 and a['level']==5 and a['mp_cost']==50,'Root accepted actual7')
 require(lease['status']=='released'and lease['owner']=='root'and type(lease['slot'])is int and lease['slot']==0 and lease['character']=='arlen1707'
         and lease['offline_epoch']==889 and lease['normal_close_verified']is True and lease['skill']==7 and lease['level']==5,'Released actual7 only')
 for k,p in (('report_sha256',d+'report.json'),('raw_sha256',d+'packets.ndjson')):require(a[k]==lease[k]==independent[k]==EVIDENCE_SHA[p],'Actual report/raw independent binding')
 require(lease['audit_sha256']==EVIDENCE_SHA[d+'root-audit.json']and a['archive_sha256']==EVIDENCE_SHA[d+'execution-sources.tar.gz']
         and independent['archive_sha256']==a['archive_sha256'] and independent['source_count']==a['source_count']==len(r['source_sha256'])==603 and a['source_archive_verified']is True,'Fixed603 original source archive accepted')
 raw=(ROOT/(d+'packets.ndjson')).read_bytes();require(raw.endswith(b'\n')and sha(ROOT/(d+'packets.ndjson'))==r['raw_sha256'],'Full original RX')
 rows=[json.loads(v)for v in raw.splitlines()];require(len(rows)==a['original_raw_count']==75,'All75 actual RX')
 def unique(label):
  values=[v['state']for v in r['steps']if v['step']==label];require(len(values)==1,'Unique actual snapshot');return values[0]
 fresh,last=unique('fresh_complete'),unique('before_normal_close');proof=r['owner_pet_positive_receipt']
 require(fresh['epoch']==last['epoch']==888 and fresh['world']['player']['stats'][11]==915 and last['world']['player']['stats'][11]==887,'Actual888 complete owner915 then887')
 owner_pet_positive_http_budget(r['requests'],final=True)
 require(equal(owner_pet_positive_proof(proof['before'],proof['after'],proof['body'],rows,skill=7,level=5),proof),'Actual7 independent raw double proof')
 require(equal(proof['receipt'],a['receipt']) and proof['receipt']['skill']==7 and proof['receipt']['level']==5 and proof['receipt']['epoch']==888
         and proof['receipt']['expected']['cost']==50 and 'prior_session'not in proof['receipt'],'Exact current7 public receipt; not old2')
 guard=OwnerPetPositiveAssets(fresh,rows,skill=7,level=5)
 observed=[v['state']for v in r['steps']if v['step']!='login_roster'and v['state'].get('world')and v['state'].get('phase')=='online']
 observed.append(r['actual_dispatch_before']);observed.sort(key=lambda s:s['bridge_ms'])
 for state in observed:
  if state['bridge_ms']>=proof['after']['bridge_ms']:guard.cast=proof
  guard.observe(state,rows,requests=r['requests'][:3 if guard.cast else 2])
 require(equal(guard.previous,last),'Original last complete snapshot')
 start,end=r['clock_start'],r['clock_end']
 for c in (start,end):require(type(c)is dict and set(c)=={'utc','monotonic_ms'}and type(c['monotonic_ms'])in(int,float)and math.isfinite(c['monotonic_ms'])and datetime.fromisoformat(c['utc']).utcoffset()==timedelta(0),'Actual finite UTC/monotonic')
 wall=(datetime.fromisoformat(end['utc'])-datetime.fromisoformat(start['utc'])).total_seconds();mono=(end['monotonic_ms']-start['monotonic_ms'])/1000
 require(0<=wall<=180 and 0<=mono<=180 and abs(wall-mono)<=1 and start['utc']==r['observed_start_utc']and end['utc']==r['observed_end_utc'],'Actual888 online envelope')
 require(all(v['epoch']==888 and start['monotonic_ms']<=v['received_ms']<=end['monotonic_ms']for v in rows),'Actual original time interval')
 tail=guard.tail_proof(last,rows,end_ms=end['monotonic_ms'])
 require(equal(tail,a['tail'])and tail['raw']==[] and tail['owner']['stats'][11]==887 and tail['complete_public_snapshot_after_tail']is False,'Real empty tail/MP887; no inferred regeneration')
 require([last['world']['pets']['0:'+str(i)]['stats'][11]for i in range(3)]==[295,747,747] and last['world']['pets']['0:0']['stats'][10]==13276,'Actual final active vitals, not annotations')
 terminal=r['terminal_state'];require(terminal['epoch']==889 and terminal['phase']=='offline'and terminal['world']is None and equal(terminal['transport']['last_close'],dict(epoch=888,complete=True,roles=['login','manager','zone'])),'Complete actual close888/offline889')
 keys=('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')
 require(all(equal(terminal[k],offline[k])for k in keys),'Saved fresh offline bound to exact terminal')
 debt=a['retained_owner_mp_gap'];require(debt['before_tail']==877 and debt['new66']==899 and debt['delta']==22 and debt['natural_cause_verified']is False,'Original unresolved+22 retained')
 for k in ('effect_verified','completed_recovery_verified','persistence_verified','global_pet_vital_rollback_resolved'):require(a[k]is False,'No old effect/recovery/save/globalfix claim')
 return dict(report=deepcopy(r),constructor=dict(previous=deepcopy(last),previous_rows=deepcopy(rows),tail_end_ms=end['monotonic_ms'],
   previous_interval=dict(start=start['utc'],end=end['utc'],source='T1509_actual888_one_completed7_normal_close'),receipt=deepcopy(proof['receipt'])),
   tail=tail,retained_owner_mp_gap=deepcopy(debt),reference_sha256=deepcopy(EVIDENCE_SHA),complete_transitive_import_runtime_pin_verified=False)
