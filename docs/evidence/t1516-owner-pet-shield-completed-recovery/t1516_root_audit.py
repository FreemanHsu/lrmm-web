"""Root replay and fresh close audit of the bounded 888-based completed7 recovery; no game writes."""
from pathlib import Path
import datetime as dt,hashlib,importlib.util,json,sys,tarfile
R=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('t1516_root_wrapper','var/t1516_completed.py');d=m.OUT;r=m.read(d/'report.json');l=m.read(m.LEASE);runtime=m.read(m.RUNTIME);require=m.require;eq=m.reference.equal
require(not(d/'root-audit.json').exists()and not m.cfg.released.exists(),'Exclusive audit/release')
require(r['status']=='observed_requires_root_review'and not r['errors']and not r.get('failure'),'Original successful observation required')
for k in ('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget','completed_refresh_zero_POST','completed_reentry_verified','completed_recovery_verified','zero_business'):require(r[k]is True,'Report boundary '+k)
require(r['effect_observed']is False and r['persistence_verified']is False,'No effect/save inference')
require(all(m.sha(R/name)==h for name,h in r['source_sha256'].items())and r['source_sha256']==runtime['driver_source_sha256'],'Frozen actual source map')
opaque={name:h for name,h in m.read(m.PINS).items() if name.endswith('.tar.gz')}
require(r['opaque_evidence_sha256']==opaque and all(m.sha(R/name)==h for name,h in opaque.items()),'Separate opaque historical evidence bytes')
require(all(r['source_sha256'].get(name)==h for name,h in m.reference.IMPORTED_TOOLS.items()),'Seven transitive tools frozen in current execution')
require(r['prior_execution_transitive_import_runtime_pin_verified']is False,'Prior runtime source limitation retained')
with tarfile.open(d/'execution-sources.tar.gz','r:gz')as tf:
 mm=tf.getmembers();require(len(mm)==len({v.name for v in mm})==len(r['source_sha256'])and {v.name for v in mm}==set(r['source_sha256']),'Exact archived sources')
 for v in mm:require(v.isfile()and not Path(v.name).is_absolute()and '..'not in Path(v.name).parts and hashlib.sha256(tf.extractfile(v).read()).hexdigest()==r['source_sha256'][v.name],'Original source bytes')
raw=(d/'packets.ndjson').read_bytes();require(raw.endswith(b'\n')and hashlib.sha256(raw).hexdigest()==r['raw_sha256'],'Original raw binding');rows=[json.loads(v)for v in raw.splitlines()]
require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']and all(q['http_status']==200 for q in r['requests']),'Four zero-business POSTs')
states={q['step']:q['state']for q in r['steps']};fresh=states['fresh_entry'];new=states['recovered'];last=states['completed_before_close'];old_epoch=fresh['epoch'];new_epoch=new['epoch'];require(old_epoch>888 and new_epoch==old_epoch+1 and last['epoch']==new_epoch,'Forward two-entry phase')
require(all(v['epoch']in(old_epoch,new_epoch)and r['clock_start']['monotonic_ms']<=v['received_ms']<=r['clock_end']['monotonic_ms']for v in rows),'Original bounded two-entry raw')
a=load('t1516_root_assets',m.ASSET);ref=m.reference.load_reference();require(eq(r['retained_owner_mp_gap'],ref['retained_owner_mp_gap'])and eq(r['current_predecessor_reference'],ref['reference_sha256']),'Retained original gap/reference')
g=a.CompletedOwnerPetAssets(**ref['constructor']);first=g.bridge(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);require(eq(first,r['completed_predecessor_mapping']),'Replayed predecessor bridge')
proofs=[];recovered=False;boundary=r['recovery_close_boundary'];bs=boundary['state'];bc=boundary['clock'];origin=dict(epoch=old_epoch,complete=True,roles=['login','manager','zone'])
require(bs['transport']['last_close']==origin and ((bs['epoch']==old_epoch and bs['phase']=='reconnecting')or(bs['epoch']>old_epoch and bs['world']is None and bs['packet_counts'].get('zone:receive:102',0)==0)),'Observed exact oldclose before new66')
require(bc['monotonic_ms']==bs['bridge_ms']and boundary['source']=='first_observed_complete_old_close_before_new66_not_exact_socket_close','Actual conservative boundary')
require(abs((dt.datetime.fromisoformat(bc['utc'])-dt.datetime.fromisoformat(r['clock_start']['utc'])).total_seconds()-(bc['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000)<0.001,'Boundary same real clock mapping')
old_rows=[v for v in rows if v['epoch']==old_epoch];new_rows=[v for v in rows if v['epoch']==new_epoch]
for q in r['steps']:
 s=q['state']
 if not s.get('world')or s['epoch']not in(old_epoch,new_epoch)or s['bridge_ms']<fresh['bridge_ms']:continue
 if s['epoch']==new_epoch and not recovered:
  second=g.recover(new,new_rows,old_rows=old_rows,old_end=bc,current_start=bc,current_fresh=r['recovered_clock'],requests=r['requests'][:3]);require(eq(second,r['completed_recovery_mapping']),'Replayed recovery bridge');recovered=True
 proof=g.observe(s,rows,requests=r['requests'][:3 if recovered else 2]);proofs.append(dict(step=q['step'],proof=proof))
require(recovered and g.guard.previous['bridge_ms']==last['bridge_ms'],'Final exact complete snapshot replayed')
tail=g.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms'])
require(len(r['root_boundaries'])==1 and r['root_boundaries'][0]['stage']=='post_resync'and r['root_boundaries'][0]['origin_close']==origin and r['root_boundaries'][0]['proof']['accepted']is True,'Exactly one accepted owned auth recovery')
t=r['terminal_state'];require(t['epoch']==new_epoch+1 and t['phase']=='offline'and t['world']is None and t['latest']==[]and t['pending']is None and t['ready']is False and t['connected']is False and t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]and t['transport']['last_close']==dict(epoch=new_epoch,complete=True,roles=['login','manager','zone']),'Exact normal owned close')
s=m.old.loading.local(m.read(m.DEPLOY),expected_purpose='T1507 reviewed owner7 level5 to own active pet; own loopback only');require(all(eq(s[k],t[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Fresh terminal observation')
require(l['status']=='active'and l['owner']=='root'and l['runtime_sha256']==m.sha(m.RUNTIME)and r['root_lease_sha256']==m.sha(m.LEASE),'Exact original root lease')
out=dict(status='root_owner7_pet_completed_reentry_recovery_verified_old_gap_retained',report_sha256=m.sha(d/'report.json'),raw_sha256=r['raw_sha256'],archive_sha256=m.sha(d/'execution-sources.tar.gz'),source_count=len(r['source_sha256']),raw_count=len(rows),fresh_epoch=old_epoch,recovered_epoch=new_epoch,offline_epoch=t['epoch'],full_current_assets_verified=True,proof_count=len(proofs),zero_business=True,original888_cast_replayed=False,original880_cast_replayed=False,hard_refresh_zero_POST=True,completed_reentry_verified=True,completed_recovery_verified=True,normal_close_verified=True,tail=tail,retained_owner_mp_gap=ref['retained_owner_mp_gap'],effect_verified=False,persistence_verified=False,global_pet_vital_rollback_resolved=False,verified_utc=dt.datetime.now(dt.timezone.utc).isoformat())
require(m.sources()[1]==r['source_sha256'] and all(m.sha(R/name)==h for name,h in opaque.items()),'Source/evidence stable before release')
out.update(skill=7,level=5,opaque_evidence_sha256=opaque,seven_transitive_tools_in_current_execution=True,prior_execution_transitive_import_runtime_pin_verified=False,audit_script_sha256=m.sha(R/'var/t1516_root_audit.py'))
m.put(d/'root-replayed-assets.json',dict(proofs=proofs,predecessor=first,recovery=second,tail=tail));m.put(d/'offline-after.json',s);m.put(d/'root-audit.json',out);m.put(m.cfg.released,dict(l,status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),report_sha256=out['report_sha256'],raw_sha256=out['raw_sha256'],audit_sha256=m.sha(d/'root-audit.json'),offline_epoch=t['epoch'],normal_close_verified=True,completed_recovery_verified=True,persistence_verified=False,old_owner_mp_gap_retained=True))
print(json.dumps({k:out[k]for k in('status','source_count','raw_count','fresh_epoch','recovered_epoch','offline_epoch','proof_count')}))
