"""Read original completed run; replay assets and attest offline before releasing own lease."""
from pathlib import Path
import datetime as dt,hashlib,importlib.util,json,sys,tarfile
R=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('t1477_reviewed_root','var/t1477_cast.py');d=m.cfg.out;r=m.read(d/'report.json');lease=m.read(m.cfg.lease);runtime=m.read(m.cfg.runtime);require=m.require
require(not (d/'root-audit.json').exists()and not m.cfg.released.exists(),'Exclusive actual root audit/release')
require(r['status']=='observed_requires_root_review'and r['actual_game_server']is True and r['synthetic_events']is False and not r['errors']and 'failure'not in r and r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True and r['within_root_budget']is True,'Original complete run required')
require(m.sources()[1]==r['source_sha256']==runtime['driver_source_sha256'],'Frozen actual execution sources')
with tarfile.open(d/'execution-sources.tar.gz','r:gz')as tf:
 members=tf.getmembers();require(len(members)==len(r['source_sha256'])and len({v.name for v in members})==len(members)and {v.name for v in members}==set(r['source_sha256']),'Exact execution source members')
 require(sum(v.size for v in members)<256*1024*1024,'Bounded archive')
 for v in members:require(v.isfile()and not Path(v.name).is_absolute()and '..'not in Path(v.name).parts and hashlib.sha256(tf.extractfile(v).read()).hexdigest()==r['source_sha256'][v.name],'Original execution member mismatch')
raw=(d/'packets.ndjson').read_bytes();require(raw.endswith(b'\n')and hashlib.sha256(raw).hexdigest()==r['raw_sha256'],'Original full raw hash')
rows=[json.loads(v)for v in raw.splitlines()];states={v['step']:v['state']for v in r['steps']};fresh=states['fresh_complete'];last=states['before_normal_close'];proof=r['owner_pet_positive_receipt'];m.flow.owner_pet_positive_http_budget(r['requests'],final=True)
require(all(v['epoch']==fresh['epoch']and r['clock_start']['monotonic_ms']<=v['received_ms']<=r['clock_end']['monotonic_ms']for v in rows),'All original RX in actual entry/time')
helper=load('t1477_root_history',m.HELPER)
history=helper.historical_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);require(m.base.equal(history,r['historical_three_active_mapping']),'Original historical866 mapping differs')
require(m.base.equal(m.flow.owner_pet_positive_proof(proof['before'],proof['after'],proof['body'],rows),proof),'Exact actual double receipt')
require(m.base.equal(m.flow.owner_pet_positive_proof(r['actual_dispatch_before'],states['owner_pet_positive_before_root_close'],proof['body'],rows),r['root_dispatch_receipt']),'Actual dispatch double receipt differs')
asset=load('t1477_root_asset_replay',m.ASSET);guard=asset.OwnerPetPositiveAssets(fresh,rows);checks=[]
observed=[v['state']for v in r['steps']if v['step']!='login_roster'and v['state'].get('world')and v['state'].get('phase')=='online'];observed.append(r['actual_dispatch_before']);observed.sort(key=lambda s:s['bridge_ms'])
for s in observed:
 if s['bridge_ms']>=proof['after']['bridge_ms']:guard.cast=proof
 checks.append(guard.observe(s,rows,requests=r['requests'][:3 if guard.cast else 2]))
require(m.base.equal(guard.previous,last),'Last actual complete snapshot retained')
tail=guard.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms'])
terminal=r['terminal_state'];require(terminal['epoch']==fresh['epoch']+1 and terminal['transport']['last_close']==dict(epoch=fresh['epoch'],complete=True,roles=['login','manager','zone']),'Complete exact normal close')
s=m.base.loading.local(m.read(m.DEPLOY),expected_purpose=m.DEPLOY_PURPOSE)
require(all(m.base.equal(s[k],terminal[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Fresh offline differs from actual close')
require(lease['status']=='active'and lease['owner']=='root'and lease['runtime_sha256']==m.sha(m.cfg.runtime)and r['root_lease_sha256']==m.sha(m.cfg.lease),'Exact active owned lease')
report_sha=m.sha(d/'report.json');audit=dict(status='root_owner2_pet_first_cast_verified',actual_epoch=fresh['epoch'],offline_epoch=s['epoch'],report_sha256=report_sha,raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),source_archive_verified=True,original_raw_count=len(rows),historical_bridge_verified=True,full_same_entry_asset_checks=len(checks),actual_one_cast=True,owner_mp_before=proof['before']['world']['player']['stats'][11],owner_mp_after=proof['after']['world']['player']['stats'][11],receipt=proof['receipt'],hard_refresh_zero_POST=r['hard_refresh_zero_POST'],normal_close_verified=True,tail=tail,complete_public_snapshot_after_tail=False,effect_verified=False,completed_recovery_verified=False,persistence_verified=False,global_pet_vital_rollback_resolved=False,verified_utc=dt.datetime.now(dt.timezone.utc).isoformat())
m.put(d/'root-replayed-assets.json',dict(checks=checks,history=history,tail=tail));m.put(d/'offline-after.json',s);m.put(d/'root-audit.json',audit)
released=dict(lease,status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),report_sha256=report_sha,raw_sha256=r['raw_sha256'],audit_sha256=m.sha(d/'root-audit.json'),offline_epoch=s['epoch'],normal_close_verified=True,first_cast_completed=True,effect_verified=False,persistence_verified=False)
m.put(m.cfg.released,released)
print(json.dumps({k:audit[k]for k in('status','actual_epoch','offline_epoch','source_count','original_raw_count','full_same_entry_asset_checks','owner_mp_before','owner_mp_after','normal_close_verified','effect_verified','persistence_verified')}))
