"""Fixed accepted885 reference. Offline data/reducers only; no wrapper imports.
The historical880 receipt is display-only. Never synthesize a tail snapshot.
"""
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
import hashlib, json, math

REPORT='var/t1489-completed01/report.json'
RAW='var/t1489-completed01/packets.ndjson'
AUDIT='var/t1489-completed01/root-audit.json'
ARCHIVE='var/t1489-completed01/execution-sources.tar.gz'
INDEPENDENT='var/t1494/audit.json'
RELEASE='var/t1489-lease01.json'
OLD_RECEIPT='var/t1477-cast01/report.json'
EVIDENCE_PINS={
 REPORT:'a5432f37da570bf0ec3bf03df968c9ec7471e20454684a8cc80fc75792359abe',
 RAW:'844292a8cd72c1c5e43e808f916fd7fea21e1b7e8641ce09a1e1e19df47f9e33',
 AUDIT:'aff240b45080e630d895b9831a142a5bba93b443131834992ba14cdded20ce81',
 ARCHIVE:'47aeacb5f32ffadd81e64045d8e02be0de85b08edc9482fcabe603215baf025c',
 INDEPENDENT:'5ec3e36b679e489a787bb48b118fdd1847b1594de148052864a08f3da69e81cc',
 RELEASE:'9b77398471a3fe9d73556073c89f3c6308bf4fe24a454da7d36e02b2b74cf29c',
 OLD_RECEIPT:'c7648ed99e3377ba94d476f6efbf7261f9bdea5fbdd01afdc039822226f495df',
}
TAIL_HEX=['bd000abe33','bd010bb802','bd020bb802']

def require(v,message):
 if not v:raise AssertionError(message)
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def clock(value):
 require(type(value)is dict and set(value)=={'utc','monotonic_ms'},'Exact actual clock pair')
 mono=value['monotonic_ms'];require(type(mono)in(int,float)and math.isfinite(mono)and mono>=0,'Finite actual monotonic')
 require(type(value['utc'])is str,'Actual UTC string')
 wall=datetime.fromisoformat(value['utc']);require(wall.utcoffset()==timedelta(0),'Explicit UTC')
 return wall,mono

def validate_reference(report,rows,audit,independent,release,old_receipt,bridge):
 """Validate pinned inputs plus replay the real885 complete entry and threeBD tail."""
 require(report['status']=='observed_requires_root_review' and report['errors']==[],'Accepted original run only')
 for key in ('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget','zero_business','completed_reentry_verified','completed_recovery_verified'):
  require(report[key]is True,'Original completion flag: '+key)
 require(audit['status']=='root_owner_pet_completed_reentry_recovery_verified_old_gap_retained'
         and independent['status']=='independent_owner_pet_completed_reentry_recovery_verified_old_gap_retained','Root and independent acceptance')
 require(release['status']=='released' and release['owner']=='root' and type(release['slot'])is int and release['slot']==0
         and release['character']=='arlen1707' and release['normal_close_verified']is True and release['offline_epoch']==886,'Exact released slot0 operation')
 for value in (audit,independent,release):
  require(value['report_sha256']==EVIDENCE_PINS[REPORT] and value['raw_sha256']==EVIDENCE_PINS[RAW],'Report/raw audit binding')
 require(release['audit_sha256']==EVIDENCE_PINS[AUDIT],'Release audit binding')
 for value in (audit,independent):
  require(value['archive_sha256']==EVIDENCE_PINS[ARCHIVE] and value['raw_count']==138
          and value['source_count']==len(report['source_sha256'])==607 and value['full_current_assets_verified']is True,'Complete accepted archive/raw/assets')
  require(value['recovered_epoch']==885 and value['offline_epoch']==886 and value['completed_recovery_verified']is True,'Accepted885 recovery/close')
 require(type(rows)is list and len(rows)==138,'All actual138 rows; no truncated epoch-only capture')
 require([q['path']for q in report['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout'],'Prior zero business only')
 states=[s['state']for s in report['steps']if s['step']=='completed_before_close']
 require(len(states)==1,'Unique original last complete snapshot');last=deepcopy(states[0])
 require(type(last['epoch'])is int and last['epoch']==885 and last['ready']is True,'Actual complete885')
 require(not any(s['state'].get('ready')is True and s['state']['bridge_ms']>last['bridge_ms']for s in report['steps']),'Use actual last complete state')
 boundary=report['recovery_close_boundary'];start=boundary['clock'];end=report['clock_end']
 sw,sm=clock(start);ew,em=clock(end)
 require(boundary['source']=='first_observed_complete_old_close_before_new66_not_exact_socket_close','Actual pre66 close observation, not guessed close time')
 state=boundary['state'];require(state['bridge_ms']==sm and state['transport']['last_close']==dict(epoch=884,complete=True,roles=['login','manager','zone']),'Exact old close observation')
 require(state['phase']=='reconnecting' and state['connected']is False,'Pre66 recovery boundary')
 require(0<=(ew-sw).total_seconds()<=180 and 0<=em-sm<=180000 and abs((ew-sw).total_seconds()-(em-sm)/1000)<=1,'Actual885 online envelope')
 oldrows=[r for r in rows if r['epoch']==884];newrows=[r for r in rows if r['epoch']==885]
 require(oldrows and newrows and max(r['received_ms']for r in oldrows)<sm<=min(r['received_ms']for r in newrows)
         and sm<=last['bridge_ms']<=em and max(r['received_ms']for r in newrows)<=em,'Boundary separates884/885; all actual885 tail inside end')
 terminal=report['terminal_state'];require(terminal['epoch']==886 and terminal['transport']['last_close']==dict(epoch=885,complete=True,roles=['login','manager','zone']),'Normal complete885 close')
 require(old_receipt['kind']=='owner_pet_positive' and old_receipt['skill']==2 and old_receipt['level']==7
         and old_receipt['epoch']==880 and old_receipt['status']=='result_observed' and old_receipt['effect_observed']is False and 'prior_session'not in old_receipt,'Original880 public receipt only')
 require(equal(last['world']['skill_operation'],dict(old_receipt,prior_session=True)),'Exact prior_session history; no new success')
 bridge.g.entry_proof(last,rows);bridge.p.preparation_lifecycle(last,rows)
 tail=bridge._tail(last,rows,em)
 require(equal(tail,audit['tail']) and tail['complete_public_snapshot_after_tail']is False,'Actual derived tail equals accepted proof; never a snapshot')
 require([r['data']for r in tail['raw']]==TAIL_HEX and all(r['epoch']==885 for r in tail['raw']),'Exactly actual threeBD tail')
 require(last['world']['player']['stats'][11]==tail['owner']['stats'][11]==915,'Strict complete885 and tail ownerMP915')
 require(independent['owner_mp']['final_tail']==915 and independent['retained_owner_mp_gap']==audit['retained_owner_mp_gap'],'Prior unresolved MP debt retained')
 require(audit['retained_owner_mp_gap']['before_tail']==877 and audit['retained_owner_mp_gap']['new66']==899
         and audit['retained_owner_mp_gap']['natural_cause_verified']is False,'No retroactive ownerMP explanation')
 require(len(last['world']['pets'])==8 and all(last['world']['pets']['0:'+str(i)]['resource']==resource
         and type(last['world']['pets']['0:'+str(i)]['budget'])is int and last['world']['pets']['0:'+str(i)]['budget']==0
         for i,resource in enumerate((543,2035,2034))),'Eight pets; three actual active budget0')
 return dict(previous=last,previous_rows=deepcopy(rows),tail_end_ms=em,
   previous_interval=dict(start=start['utc'],end=end['utc'],source='T1489_actual885_only_pre66_close_observation_to_clock_end'),
   receipt=deepcopy(old_receipt),actual_tail=tail,reference_sha256=deepcopy(EVIDENCE_PINS),
   retained_owner_mp_gap=deepcopy(audit['retained_owner_mp_gap']),previous_terminal=deepcopy(terminal))

def load_reference(root,bridge):
 root=Path(root);values={}
 for path,digest in EVIDENCE_PINS.items():
  file=root/path;require(file.is_file(),'Fixed accepted evidence missing: '+path)
  h=hashlib.sha256()
  with file.open('rb')as source:
   while chunk:=source.read(1024*1024):h.update(chunk)
  require(h.hexdigest()==digest,'Fixed accepted evidence changed: '+path)
  if path!=ARCHIVE:values[path]=file.read_bytes()
 return validate_reference(json.loads(values[REPORT]),[json.loads(r)for r in values[RAW].splitlines()],
   json.loads(values[AUDIT]),json.loads(values[INDEPENDENT]),json.loads(values[RELEASE]),
   json.loads(values[OLD_RECEIPT])['owner_pet_positive_receipt']['receipt'],bridge)

def bridge_fresh(reference,fresh,rows,*,current_start,current_fresh,bridge):
 """Unchanged T1482 compare; only its actual885 inputs are selected here."""
 intervals=[reference['previous_interval'],dict(start=current_start['utc'],end=current_fresh['utc'],source='T1509_actual_fresh')]
 proof=bridge.compare(reference['previous'],reference['previous_rows'],fresh,rows,
     tail_end_ms=reference['tail_end_ms'],intervals=intervals,current_start=current_start,current_fresh=current_fresh,receipt=reference['receipt'])
 require(fresh['world']['player']['stats'][11]==915,'First7 fresh ownerMP must remain915')
 proof['reference_sha256']=deepcopy(reference['reference_sha256'])
 proof['retained_owner_mp_gap']=deepcopy(reference['retained_owner_mp_gap'])
 proof['historical880_receipt_only']=True
 return proof


OFFLINE_KEYS=('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')
def deployment_boundary(deployment,before,after,*,before_sha256,after_sha256,reference):
 """Actual root-owned restart proof; supplied files do not exist during preparation."""
 require(deployment['purpose']=='T1507 reviewed owner7 level5 to own active pet; own loopback only','Exact new deployment purpose')
 require(deployment['predecessor_stop_sha256']==after_sha256 and after['before_sha256']==before_sha256,'Actual deployment -> stop-after -> stop-before SHA chain')
 require(before['status']=='verified_own_idle_runtime_no_users' and after['status']=='own_runtime_closed_and_ports_free','Reviewed own idle shutdown only')
 require(equal(before['processes'],after['processes']) and after['ports']==[18800,34005,33286,33167,33168],'Same proven own processes/five freed ports')
 require(before['game_POSTs']==0 and type(before['game_POSTs'])is int,'Zero-game old runtime stop')
 old=before['offline_state'];terminal=reference['previous_terminal']
 require(all(equal(old[k],terminal[k])for k in OFFLINE_KEYS),'Actual old offline context must match accepted886 terminal including complete close885')
 new=deployment['offline_state']
 require(new['mode']=='standalone' and new['phase']=='offline' and new['world']is None and new['pending']is None
         and new['ready']is False and new['connected']is False and new['latest']==[]
         and new['transport']['zone_connections']==0 and new['transport']['handoffs']==[]
         and new['transport']['last_close']is None and type(new['epoch'])is int and new['epoch']>885,'Actual startup offline context, not old886 close')
 return dict(previous_offline_epoch=886,previous_complete_close_epoch=885,startup_offline_epoch=new['epoch'],
             predecessor_stop_sha256=after_sha256,stop_before_sha256=before_sha256,game_POSTs=0)
