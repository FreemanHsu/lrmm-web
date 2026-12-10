"""T1511 candidate root audit for T1509. Explicit root invocation only.
This module is not an execution driver. Network/local-process attestation exists
only in main, for root after independent review; pure checks never invoke main.
"""
from pathlib import Path
from copy import deepcopy
import datetime as dt
import hashlib, importlib.util, json, math, sys, tarfile
R=Path('/Users/jun/Repos/lrmm-web')
WRAPPER='var/t1509_cast.py'
OUT='var/t1509-cast01'
MP3_SHA='85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62'
# Filled from the reviewed installed candidate/public sources, not future actual data.
REVIEW_SOURCE_PINS={'var/t1509_cast.py': 'cc37959417186fe29b20569b48c664f75483034380b9f0488f212eed0e04248a', 'var/t1505/predecessor.py': '86165fae78ba7ad47bb013a182d279c75f509cc23e033f3fff266dc0c85de613', 'var/t1482/completed_assets.py': '38713403ba07662f7d4a879b10941c1d0ef6baa897412d5c357d1199bef0df56', 'tests/browser/owner_pet_positive_assets.py': '636b058d3f5d0e847e50927b974d5d6e01775bf332b705ecf9c407b0cbd315db', 'tests/browser/test_self_effect_family_live.py': '6c0cf2e22dcb52dd6588fe4dd3c2b463e3c818a5c700eb4129f58f64c57bee67', 'docs/tasks/T1499-owner-pet-shield-contract.md': '90621f9d4789af769d0d0614afc2423479d313e8ec083603e30d30520d651b0d'}

def require(v,message):
 if not v:raise AssertionError(message)
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def finite(v):return type(v)in(int,float)and math.isfinite(v)
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def audit_music(record,fresh,*,file_sha256,manifest):
 """Music is independent. Never upgrade not_verified or fail an actual cast."""
 result=dict(status='not_verified',reported=deepcopy(record),cast_result_affected=False,
             full_track_or_windows_verified=False)
 if type(record)is not dict:return dict(result,reason='missing_or_invalid_music_report')
 if record.get('status')=='not_verified':return dict(result,reason='original_not_verified_preserved')
 try:
  require(set(record)=={'status','original_sha256','observation','full_track_or_windows_verified'}
          and record['status']=='actual_current_entry_playback_observed'
          and record['full_track_or_windows_verified']is False,'Exact bounded music report')
  require(record['original_sha256']==file_sha256==MP3_SHA,'Original actual media hash')
  require(manifest['maps']=={'057':101} and manifest['audio_transcoded']is False
          and manifest['source_sha256']['data/bgm/101.mp3']==manifest['output_sha256']['101.mp3']==MP3_SHA,'Actual original057 mapping')
  o=record['observation'];require(type(o)is dict and set(o)=={'mode','currentTime','duration','paused','readyState','src','loop','playbackRate','epoch','entry_generation','generation'},'Exact observed audio shape')
  require(fresh['world']['map']=='057' and type(o['epoch'])is int and type(o['entry_generation'])is int
          and o['epoch']==fresh['epoch'] and o['entry_generation']==fresh['entry_generation'],'Actual current entry media binding')
  require(type(o['generation'])is int and 0<=o['generation']<=2**53-1,'Observed UI generation')
  require(o['mode']=='playing' and o['src']=='map-bgm/101.mp3' and o['paused']is False and o['loop']is False
          and finite(o['playbackRate'])and o['playbackRate']==1 and type(o['readyState'])is int and 2<=o['readyState']<=4,'Actual playing original single-pass media')
  require(finite(o['duration'])and 79<o['duration']<81 and finite(o['currentTime'])and .2<o['currentTime']<o['duration'],'Finite actual advanced playback position/duration')
 except (AssertionError,KeyError,TypeError,ValueError)as exc:
  return dict(result,reason='observed_music_evidence_rejected',validation_error=str(exc)[:240])
 return dict(result,status='actual_current_entry_playback_observed',file_sha256=file_sha256,
             limited_playback_evidence_verified=True,wall_timestamp_available=False)

def verify_archive(path,sources):
 with tarfile.open(path,'r:gz')as tf:
  members=tf.getmembers()
  require(len(members)==len(sources)and len({v.name for v in members})==len(members)
          and {v.name for v in members}==set(sources),'Exact original execution archive members')
  require(sum(v.size for v in members)<256*1024*1024,'Bounded original source archive')
  for v in members:
   require(v.isfile()and not Path(v.name).is_absolute()and '..'not in Path(v.name).parts,'Ordinary relative source member')
   require(hashlib.sha256(tf.extractfile(v).read()).hexdigest()==sources[v.name],'Original execution member mismatch')
 return len(members)

def main():
 require(sys.argv[1:]==['--audit-root-actual'],'Explicit reviewed root actual audit required')
 sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
 d=R/OUT;r=read(d/'report.json')
 # Check actual frozen source bytes BEFORE importing any execution wrapper.
 require(type(r['source_sha256'])is dict and REVIEW_SOURCE_PINS and set(REVIEW_SOURCE_PINS)<=set(r['source_sha256']),'Reviewed actual source closure')
 for p,h in REVIEW_SOURCE_PINS.items():require(r['source_sha256'][p]==h==sha(R/p),'Reviewed source changed: '+p)
 for p,h in r['source_sha256'].items():
  require(type(p)is str and not Path(p).is_absolute()and '..'not in Path(p).parts and type(h)is str and len(h)==64,'Safe fixed actual source path')
  require(sha(R/p)==h,'Actual execution source drift: '+p)
 archive_count=verify_archive(d/'execution-sources.tar.gz',r['source_sha256'])
 m=load('t1511_reviewed_T1509',WRAPPER)
 require(m.cfg.out==d and m.SELF==WRAPPER,'Exact installed T1509 output')
 lease=read(m.cfg.lease);runtime=read(m.cfg.runtime)
 require(not(d/'root-audit.json').exists()and not m.cfg.released.exists(),'Exclusive root audit/release')
 require(r['status']=='observed_requires_root_review'and r['actual_game_server']is True and r['synthetic_events']is False
         and r['errors']==[] and 'failure'not in r,'Only actual successful observed run')
 for key in ('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget','actual_one_cast','hard_refresh_zero_POST','owner_pet_positive_cancel_zero_POST'):
  require(r[key]is True,'Actual completion flag: '+key)
 for key in ('effect_observed','completed_recovery_verified','persistence_verified','vital_rollback_resolved'):
  require(r[key]is False,'No unproved effect/recovery/save/vital claim')
 require(r['old_owner_mp_gap_retained']is True,'Old ownerMP debt must remain')
 require(m.sources()[1]==r['source_sha256']==runtime['driver_source_sha256'],'Current complete source closure')
 evidence_paths=[d/'report.json',d/'packets.ndjson',d/'execution-sources.tar.gz',m.cfg.lease,m.cfg.runtime,m.PINS,m.DEPLOY]
 evidence_before={str(p.relative_to(R)):sha(p)for p in evidence_paths}
 raw=(d/'packets.ndjson').read_bytes();require(0<len(raw)<=32*1024*1024 and raw.endswith(b'\n')and hashlib.sha256(raw).hexdigest()==r['raw_sha256'],'Full bounded original RX/hash')
 rows=[json.loads(line)for line in raw.splitlines()]
 states={v['step']:v['state']for v in r['steps']};require(len(states)==len(r['steps']),'Unique actual snapshot labels')
 fresh=states['fresh_complete'];last=states['before_normal_close'];proof=r['owner_pet_positive_receipt']
 start,end=r['clock_start'],r['clock_end']
 helper=load('t1511_pure885',m.HELPER);bridge=load('t1511_original_completed_bridge',m.BRIDGE)
 sw,sm=helper.clock(start);ew,em=helper.clock(end)
 require(0<=em-sm<=180000 and 0<=(ew-sw).total_seconds()<=180 and abs((ew-sw).total_seconds()-(em-sm)/1000)<=1,'Actual bounded root180s interval')
 require(rows and all(type(v['epoch'])is int and v['epoch']==fresh['epoch'] and finite(v['received_ms'])and sm<=v['received_ms']<=em for v in rows),'All original RX in actual same entry/time')
 require(all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:])),'Original RX chronology; no sorting/dedup')
 m.flow.owner_pet_positive_http_budget(r['requests'],final=True)
 reference=m.predecessor()
 history=helper.bridge_fresh(reference,fresh,rows,current_start=start,current_fresh=r['fresh_clock'],bridge=bridge)
 require(equal(history,r['accepted885_fresh_mapping']),'Actual885 fresh mapping differs')
 require(equal(r['owner_pet_positive_profile'],m.flow.owner_pet_positive_driver_profile(7,5)),'Exact selected7/5 profile')
 require(equal(m.flow.owner_pet_positive_proof(proof['before'],proof['after'],proof['body'],rows,skill=7,level=5),proof),'Exact actual7 MP/99 double receipt')
 request=next(q['body']for q in r['requests']if q['path']=='/api/skill/owner-pet-positive')
 require(equal(request,proof['body']),'Actual sole HTTP request and receipt body')
 require(equal(m.flow.owner_pet_positive_proof(r['actual_dispatch_before'],states['owner_pet_positive_before_root_close'],request,rows,skill=7,level=5),r['root_dispatch_receipt']),'Actual dispatch double receipt differs')
 asset=load('t1511_actual_same_entry',m.ASSET);guard=asset.OwnerPetPositiveAssets(fresh,rows,skill=7,level=5);checks=[]
 observed=[v['state']for v in r['steps']if v['step']!='login_roster'and v['state'].get('world')and v['state'].get('phase')=='online']
 observed.append(r['actual_dispatch_before']);observed.sort(key=lambda s:s['bridge_ms'])
 for state in observed:
  if state['bridge_ms']>=proof['after']['bridge_ms']:guard.cast=proof
  checks.append(guard.observe(state,rows,requests=r['requests'][:3 if guard.cast else 2]))
 require(equal(guard.previous,last),'Last original complete snapshot retained')
 for label in ('owner_pet_positive_reloaded','before_normal_close'):
  require(equal(states[label]['world']['skill_operation'],proof['receipt']),'Actual refreshed/current receipt retained, not prior')
 tail=guard.tail_proof(last,rows,end_ms=em)
 require(tail['complete_public_snapshot_after_tail']is False,'Tail remains derived; never full snapshot')
 terminal=r['terminal_state'];require(terminal['epoch']==fresh['epoch']+1 and terminal['transport']['last_close']==dict(epoch=fresh['epoch'],complete=True,roles=['login','manager','zone']),'Complete exact normal close')
 require(lease['status']=='active'and lease['owner']=='root'and type(lease['slot'])is int and lease['slot']==0 and lease['character']=='arlen1707'
         and lease['purpose']==m.PURPOSE and lease['mode']==m.cfg.mode and lease['phase']=='owner_pet_positive','Exact active owned lease')
 require(all(type(lease[k])is int and lease[k]==v for k,v in m.BUDGET.items())and lease['runtime_sha256']==sha(m.cfg.runtime)
         and r['root_lease_sha256']==sha(m.cfg.lease)and lease['wrapper_sha256']==sha(R/WRAPPER),'Exact budget/runtime/actual lease')
 require(r['source_commit']==lease['source_commit']==runtime['execution_source_commit'],'Actual execution commit binding')
 music=audit_music(r.get('map057_bgm'),fresh,file_sha256=sha(R/'web/map-bgm/101.mp3'),manifest=read(R/'web/map-bgm/manifest.json'))
 # ROOT-ONLY live read: normal post-close attestation, NOT startup-only m.attest.
 offline=m.base.loading.local(read(m.DEPLOY),expected_purpose=m.DEPLOY_PURPOSE)
 require(all(equal(offline[k],terminal[k])for k in helper.OFFLINE_KEYS),'Fresh offline differs from actual terminal')
 require(m.sources()[1]==r['source_sha256']and all(sha(R/p)==h for p,h in evidence_before.items()),'Sources/evidence changed before release')
 report_sha=sha(d/'report.json')
 audit=dict(status='root_owner7_pet_first_cast_verified',actual_epoch=fresh['epoch'],offline_epoch=offline['epoch'],
  report_sha256=report_sha,raw_sha256=r['raw_sha256'],archive_sha256=sha(d/'execution-sources.tar.gz'),source_count=archive_count,
  source_archive_verified=True,original_raw_count=len(rows),historical_bridge_verified=True,reference_sha256=reference['reference_sha256'],
  full_same_entry_asset_checks=len(checks),actual_one_cast=True,skill=7,level=5,mp_cost=50,
  owner_mp_before=proof['before']['world']['player']['stats'][11],owner_mp_after=proof['after']['world']['player']['stats'][11],
  receipt=proof['receipt'],hard_refresh_zero_POST=True,cancel_zero_POST=True,normal_close_verified=True,tail=tail,
  complete_public_snapshot_after_tail=False,map057_bgm=music,retained_owner_mp_gap=reference['retained_owner_mp_gap'],
  effect_verified=False,completed_recovery_verified=False,persistence_verified=False,global_pet_vital_rollback_resolved=False,
  audit_candidate_sha256=sha(__file__),verified_utc=dt.datetime.now(dt.timezone.utc).isoformat())
 m.put(d/'root-replayed-assets.json',dict(checks=checks,history=history,tail=tail));m.put(d/'offline-after.json',offline);m.put(d/'root-audit.json',audit)
 released=dict(lease,status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),report_sha256=report_sha,
  raw_sha256=r['raw_sha256'],audit_sha256=sha(d/'root-audit.json'),offline_epoch=offline['epoch'],normal_close_verified=True,
  first_cast_completed=True,skill=7,level=5,effect_verified=False,completed_recovery_verified=False,persistence_verified=False,
  old_owner_mp_gap_retained=True,global_pet_vital_rollback_resolved=False)
 m.put(m.cfg.released,released)
 print(json.dumps({k:audit[k]for k in('status','actual_epoch','offline_epoch','source_count','original_raw_count','full_same_entry_asset_checks','owner_mp_before','owner_mp_after','normal_close_verified','effect_verified','persistence_verified')}))

if __name__=='__main__':main()
