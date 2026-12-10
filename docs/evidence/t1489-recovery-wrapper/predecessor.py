"""Pinned actual882 predecessor only. No network, clock acquisition or execution entry."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime
import hashlib,importlib.util,json,math,sys
ROOT=Path('/Users/jun/Repos/lrmm-web')
ASSET='var/t1482/completed_assets.py'
# Filled from independently checked original artifacts when this candidate is built.
EVIDENCE_SHA={'var/t1477-cast01/report.json': 'c7648ed99e3377ba94d476f6efbf7261f9bdea5fbdd01afdc039822226f495df', 'var/t1477-cast01/packets.ndjson': '298c35dca1d235c28d496a2fd87e568cb5a225b36da33fd5b36ed40673027235', 'var/t1477-cast01/root-audit.json': '6a38a5217c27d04e8e8fb5ddff59cde1f8a0ac9f091a0cf88d772684619f488f', 'var/t1477-cast01/execution-sources.tar.gz': '758608be2428f93c39f54233cebb6dc61f22d178f3cc9f3576768f2db425eb18', 'var/t1477-lease01.json': 'b80633689d8ef5d7caa6214386024eb5915b52ef1250fa072051052844847c4d', 'var/t1481/audit.json': '250b429e1d8936f514ca3977d9680ae498dea6350dd6a8c10516e0935d6a455c', 'var/t1484-completed01/report.json': '9b0a1e83938e1d66676422db19b72d88a7d117af2bc7428a44662332bc9b8e2f', 'var/t1484-completed01/packets.ndjson': '401263dfa3db909589429b1c43954778f5a75429905da5ed9d08309706511cc9', 'var/t1484-completed01/root-audit.json': 'a2e2ab2e087a93449ab2a4736b15079abc5890773d2a5b9aa7c3cbd1fed6cb48', 'var/t1484-completed01/execution-sources.tar.gz': '0f8d324842f5ffadecff8a7881eb3c351b7326a9c084ce9e0b2f02c5abbd4f7c', 'var/t1484-completed01/offline-after.json': '9b61c455fdd9f8492bfc13056ee0a6998136d1a81fef1606172a97be64306db0', 'var/t1484-lease01.json': '35e235ac52eebe3c4b647e3ae28f9336f0db49ee2def01fe6f779a2eedfddcec', 'var/t1486/audit.json': 'a8220f12ae5d92567b67a2d3e92e92e56d4f903b83ba725930ec53706b2e51bc'}
CODE_SHA={'var/t1482/completed_assets.py': '38713403ba07662f7d4a879b10941c1d0ef6baa897412d5c357d1199bef0df56', 'var/t1475/owner_pet_positive_assets.py': '2c4dcfbe3d0f4d6021240b3a5d8a7384b2947ce5c7657ac9d7dcb776e7cc3d30'}

def require(v,m):
 if not v:raise AssertionError(m)
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(path):return json.loads((ROOT/path).read_text())
def load_reference():
 for path,digest in {**EVIDENCE_SHA,**CODE_SHA}.items():
  p=ROOT/path;require(p.is_file()and not p.is_symlink()and sha(p)==digest,'Fixed completed predecessor source/evidence changed')
 sys.dont_write_bytecode=True
 spec=importlib.util.spec_from_file_location('t1489_fixed_completed_assets',ROOT/ASSET);assets=importlib.util.module_from_spec(spec);spec.loader.exec_module(assets)
 original=assets.load_completed_reference();receipt=original['receipt']
 oldaudit=read('var/t1481/audit.json')
 require(oldaudit['status']=='independent_owner_pet_positive_first_cast_verified'and oldaudit['report_sha256']==EVIDENCE_SHA['var/t1477-cast01/report.json']and oldaudit['raw_sha256']==EVIDENCE_SHA['var/t1477-cast01/packets.ndjson']and oldaudit['archive_sha256']==EVIDENCE_SHA['var/t1477-cast01/execution-sources.tar.gz'],'Original880 independent binding')
 d='var/t1484-completed01/';r=read(d+'report.json');audit=read(d+'root-audit.json');lease=read('var/t1484-lease01.json');ind=read('var/t1486/audit.json');offline=read(d+'offline-after.json')
 require(r['status']=='failed'and r['failure']==dict(type='AssertionError',message='New66 owner differs from proven old tail; no guessed MP reset/regeneration')and not r['errors']and r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True,'Retain exact original882 failure and normal close')
 require(audit['status']=='root_zero_business882_closed_owner_mp_gap_retained'and ind['status']=='independent_zero_business882_verified_owner_mp_gap_retained','Exact dual current882 review')
 require(lease['status']=='released'and lease['offline_epoch']==883 and lease['normal_close_verified']is True and lease['audit_sha256']==EVIDENCE_SHA[d+'root-audit.json'],'Exact released882 predecessor')
 for k,path in [('report_sha256',d+'report.json'),('raw_sha256',d+'packets.ndjson')]:require(audit[k]==ind[k]==lease[k]==EVIDENCE_SHA[path],'Actual882 report/raw binding')
 require(audit['archive_sha256']==ind['archive_sha256']==EVIDENCE_SHA[d+'execution-sources.tar.gz']and audit['source_count']==ind['source_count']==len(r['source_sha256'])==597,'Original597 archive binding')
 debt=dict(before_tail=877,new66=899,delta=22,natural_cause_verified=False)
 for v in(audit,ind):
  require(v['original_run_status']=='failed'and v['same_entry_complete_assets_verified']is True and v['full_cross_entry_assets_verified']is False and v['business_POSTs']==v['resync_POSTs']==0 and v['completed_recovery_verified']is False and v['effect_verified']is False and v['persistence_verified']is False,'No rewritten failure, cross-entry or persistence claim')
  require(all(equal(v['owner_cross_entry_mp'][k],x)for k,x in debt.items()),'Exact retained880-to882 ownerMP gap')
 require(ind['other_cross_entry_protected_assets_verified']is True and ind['current_baseline_usable_with_explicit_debt']is True,'Independent protected-asset diagnosis required')
 require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']and all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests']),'No prior cast/resync/repeated business')
 def unique(label):
  found=[v['state']for v in r['steps']if v['step']==label];require(len(found)==1,'Unique actual complete state');return found[0]
 fresh,last=unique('fresh_entry_candidate_unvalidated'),unique('root_failed_current')
 require(fresh['epoch']==last['epoch']==882 and last['world']['player']['stats'][11]==915,'Exact current882 last complete MP915')
 raw=(ROOT/(d+'packets.ndjson')).read_bytes();require(raw.endswith(b'\n')and hashlib.sha256(raw).hexdigest()==r['raw_sha256'],'Complete original raw binding');rows=[json.loads(v)for v in raw.splitlines()]
 require(len(rows)==70 and all(v['epoch']==882 and type(v['received_ms'])in(int,float)and math.isfinite(v['received_ms'])and r['clock_start']['monotonic_ms']<=v['received_ms']<=r['clock_end']['monotonic_ms']for v in rows),'Exact70 raw in original interval')
 start,end=r['observed_start_utc'],r['observed_end_utc'];wall=(datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds();mono=(r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000
 require(start==r['clock_start']['utc']and end==r['clock_end']['utc']and 0<=wall<=180 and abs(wall-mono)<=1,'Actual old online interval only')
 assets._history(fresh,receipt);assets._history(last,receipt)
 guard=assets.same.OwnerPetPositiveAssets(fresh,rows)
 for state in(fresh,last):guard.observe(state,rows,requests=r['requests'][:2])
 tail=guard.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms'])
 require(equal(tail,audit['tail'])and len(tail['raw'])==ind['tail_raw_count']==3 and tail['owner']['stats'][11]==ind['tail_owner_mp']==915,'Exact separately proved three-row tail; no synthetic complete state')
 require([x['data']for x in tail['raw']]==['bd000a9633','bd010b7402','bd020b7402'],'Only actual three natural pet deltas')
 terminal=r['terminal_state'];require(terminal['epoch']==883 and terminal['phase']=='offline'and terminal['world']is None and terminal['latest']==[]and terminal['pending']is None and terminal['ready']is False and terminal['connected']is False and terminal['transport']['zone_connections']==0 and terminal['transport']['handoffs']==[]and equal(terminal['transport']['last_close'],dict(epoch=882,complete=True,roles=['login','manager','zone'])),'Exact normal883 after882')
 require(all(equal(terminal[k],offline[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Stored fresh offline matches terminal')
 return dict(report=deepcopy(r),constructor=dict(previous=deepcopy(last),previous_rows=deepcopy(rows),tail_end_ms=r['clock_end']['monotonic_ms'],previous_interval=dict(start=start,end=end,source='T1484_actual882_failed_zero_business_normal_close'),receipt=deepcopy(receipt)),tail=deepcopy(tail),retained_owner_mp_gap=dict(debt,full_cross_entry_assets_verified=False,persistence_verified=False,original880_cast_replay_permitted=False),reference_sha256=deepcopy(EVIDENCE_SHA))
