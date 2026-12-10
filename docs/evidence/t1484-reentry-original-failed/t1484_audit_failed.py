"""Preserve failed reentry boundary; verify current zero-business entry and exact owned close."""
from pathlib import Path
import hashlib,importlib.util,json,sys,tarfile,datetime as dt
R=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('t1484_root_zero_audit','var/t1484_completed.py');d=m.OUT;r=m.read(d/'report.json');l=m.read(m.LEASE);runtime=m.read(m.RUNTIME);require=m.require
require(not (d/'root-audit.json').exists()and not m.cfg.released.exists(),'Exclusive failed-run audit/release')
require(r['status']=='failed'and r['failure']==dict(type='AssertionError',message='New66 owner differs from proven old tail; no guessed MP reset/regeneration')and not r['errors']and r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True and r['within_root_budget']is True,'Exact original failed boundary retained')
require(m.sources()[1]==r['source_sha256']==runtime['driver_source_sha256'],'Actual frozen source map')
with tarfile.open(d/'execution-sources.tar.gz','r:gz')as tf:
 members=tf.getmembers();require(len(members)==len({v.name for v in members})==len(r['source_sha256'])and {v.name for v in members}==set(r['source_sha256']),'Exact original archive members')
 require(sum(v.size for v in members)<256*1024*1024,'Bounded archive')
 for v in members:require(v.isfile()and not Path(v.name).is_absolute()and '..'not in Path(v.name).parts and hashlib.sha256(tf.extractfile(v).read()).hexdigest()==r['source_sha256'][v.name],'Original source member mismatch')
raw=(d/'packets.ndjson').read_bytes();require(raw.endswith(b'\n')and hashlib.sha256(raw).hexdigest()==r['raw_sha256'],'Actual bounded raw binding');rows=[json.loads(v)for v in raw.splitlines()]
require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']and all(q['http_status']==200 for q in r['requests']),'Only three zero-business POSTs; no resync or replay')
states={q['step']:q['state']for q in r['steps']};fresh=states['fresh_entry_candidate_unvalidated'];last=states['root_failed_current']
asset=load('t1484_same_entry_zero','var/t1475/owner_pet_positive_assets.py');guard=asset.OwnerPetPositiveAssets(fresh,rows);checks=[guard.observe(s,rows,requests=r['requests'][:2])for s in(fresh,last)];tail=guard.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms'])
from entry import map_entry
rr=next(q for q in rows if q['data'].startswith('66'));owner=map_entry(bytes.fromhex(rr['data']),rr['received_ms'])['player'];old=m.read(R/'var/t1477-cast01/root-audit.json')['tail']['owner'];require(owner['stats'][11]==899 and old['stats'][11]==877 and all(owner['stats'][i]==old['stats'][i]for i in range(14)if i!=11),'Exact observed owner MP difference')
terminal=r['terminal_state'];require(terminal['epoch']==883 and fresh['epoch']==last['epoch']==882 and terminal['transport']['last_close']==dict(epoch=882,complete=True,roles=['login','manager','zone']),'Actual complete zero-business close')
s=m.old.loading.local(m.read(m.DEPLOY),expected_purpose='T1478 reviewed owner2 level7 to own active pet; own loopback only')
require(all(m.strict_equal(s[k],terminal[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Fresh offline differs')
require(l['status']=='active'and l['owner']=='root'and l['runtime_sha256']==m.sha(m.RUNTIME)and r['root_lease_sha256']==m.sha(m.LEASE),'Exact original lease')
a=dict(status='root_zero_business882_closed_owner_mp_gap_retained',original_run_status='failed',original_failure=r['failure'],report_sha256=m.sha(d/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),archive_sha256=m.sha(d/'execution-sources.tar.gz'),source_archive_verified=True,raw_count=len(rows),actual_epoch=882,offline_epoch=883,business_POSTs=0,resync_POSTs=0,original880_cast_replayed=False,same_entry_complete_assets_verified=True,full_cross_entry_assets_verified=False,owner_cross_entry_mp=dict(before_tail=877,new66=899,delta=22,natural_cause_verified=False),last_complete_step='root_failed_current',last_complete_owner_mp=last['world']['player']['stats'][11],tail=tail,normal_close_verified=True,completed_recovery_verified=False,effect_verified=False,persistence_verified=False,global_pet_vital_rollback_resolved=False,verified_utc=dt.datetime.now(dt.timezone.utc).isoformat())
m.put(d/'root-replayed-current-entry.json',dict(checks=checks,tail=tail));m.put(d/'offline-after.json',s);m.put(d/'root-audit.json',a)
m.put(m.cfg.released,dict(l,status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),report_sha256=a['report_sha256'],raw_sha256=a['raw_sha256'],audit_sha256=m.sha(d/'root-audit.json'),offline_epoch=883,normal_close_verified=True,original_run_status='failed',completed_recovery_verified=False,persistence_verified=False))
print(json.dumps({k:a[k]for k in('status','source_count','raw_count','actual_epoch','offline_epoch','business_POSTs','resync_POSTs','last_complete_owner_mp','normal_close_verified','full_cross_entry_assets_verified')}))
