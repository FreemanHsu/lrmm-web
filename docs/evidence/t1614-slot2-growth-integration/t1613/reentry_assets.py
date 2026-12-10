"""T1613 fixed877 -> one fresh057 pure check. No authority, transport or writes.
Unknown timers (including unused8326) stay exact; no cross-entry vital exemption.
"""
from copy import deepcopy
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import single7_assets as a
from test_storage_expansion_recovery import utc_seconds
require,equal=a.require,a.equal
PINS = {'var/t1444-completed01/report.json': 'd5afd1720029d5f28a7688d481b77e5bba686c0feef7dfa8edaeed70a727b40c', 'var/t1444-completed01/packets.ndjson': 'bd17c6412329bef0c50c5720214e2f7023dbe61186830d13efab71c42355ad6c', 'var/t1444-completed01/root-audit.json': '5bd27930a004d8a4604986a53c86db5452483319870ebf2a7c00faa9274ec9be', 'var/t1444-lease01.json': '8559c1b4dfdc31c2507203a3eede7eb19951d46b74df23a8de00e68a3393f121', 'var/t1449-selected-save01.json': '7a7be64f57820af9e732e7881d701059e6c0913e90da833ff0e8f67a5cdbfc8e', 'var/t1449-selected-save01-lease.json': '81c245f41247839c0913ea39de27cd7b923445cb4573799c57db6ae77da3f1f4'}
EXTRA=(__file__,'tests/browser/single7_assets.py','tests/browser/counter_learning_assets.py',
       'tests/browser/test_area_stun_live.py','tests/browser/test_storage_expansion_recovery.py',
       'tests/browser/dye807_assets.py','gateway/storage_pet.py','gateway/pet_view.py')

def sha(data):return hashlib.sha256(data).hexdigest()
def fixed(path):
 data=(ROOT/path).read_bytes();require(sha(data)==PINS[path],'Fixed predecessor evidence SHA changed: '+path)
 return json.loads(data)
def no_business(state,rows):
 a.c.current(state)
 proof=a._replay(state,rows)
 require(not proof['allocated'] and not proof['cast'] and not proof['effects'] and not proof['owner_end_bc'],
         'Only complete zero-business fresh entry permitted')
 require(equal(a.command_writes(state),{'zone:send:100':1,'zone:send:105':1}), 'Only initial zone entry writes')
 a.heartbeat_count(state,7)
 return proof

def load_reference():
 """Fixed complete877, original full raw, root acceptance + seven selected rows.
 SQL evidence proves selected GP/SP/skills only, never inventory/pet persistence.
 """
 r=fixed('var/t1444-completed01/report.json');audit=fixed('var/t1444-completed01/root-audit.json')
 raw=(ROOT/'var/t1444-completed01/packets.ndjson').read_bytes()
 require(sha(raw)==PINS['var/t1444-completed01/packets.ndjson']==r['raw_sha256']==audit['raw_sha256'],'Bound old raw')
 require(audit['report_sha256']==PINS['var/t1444-completed01/report.json'] and audit['status']=='root_completed7_reentry_recovery_verified'
         and r['status']=='passed' and r['normal_close_verified'] is True and audit['normal_close_verified'] is True,'Actual877 acceptance required')
 lease=fixed('var/t1444-lease01.json')
 require(lease['status']=='released' and lease['report_sha256']==PINS['var/t1444-completed01/report.json'] and lease['offline_epoch']==878,'Released completed877 predecessor')
 selected=fixed('var/t1449-selected-save01.json');selectedlease=fixed('var/t1449-selected-save01-lease.json')
 require(selectedlease['status']=='released' and all(selected[k] is True for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')),'Completed read-only selected save evidence')
 for path in ('var/t1444-completed01/report.json','var/t1444-completed01/packets.ndjson','var/t1444-completed01/root-audit.json','var/t1444-lease01.json'):
  require(selected['proof_pins'][path]==PINS[path],'Selected save links wrong actual evidence')
 states=[q['state']for q in r['steps']if q['step']=='completed_before_close'];require(len(states)==1,'Unique old final')
 old=deepcopy(states[0]);require(old['epoch']==877,'Fixed actual877')
 rows=[json.loads(x)for x in raw.splitlines()if x.strip()];p=no_business(old,rows)
 require(not [x for x in rows if x['epoch']==877 and x['received_ms']>old['bridge_ms']],'Original877 tail must be empty')
 want=[[0,old['world']['player']['gold'],old['world']['skill_points'],0,1]]+[[1,v['skill'],v['level'],v['allocated_sp'],1]for v in old['world']['skills']]
 require(equal(selected['expected'],want) and equal(selected['rows'],want),'Seven actual selected rows differ')
 anchor=[x for x in a.c.prefix(old,rows)if x['data'].startswith('68')];require(len(anchor)==1,'Unique old full inventory sample')
 return dict(state=old,rows=rows,entry=p,raw68_received_ms=anchor[0]['received_ms'],
             online_interval={'start':r['observed_start_utc'],'end':r['observed_end_utc']},
             source_sha256=deepcopy(PINS),old_tail_count=0,selected_save_scope='GP/SP/six skill rows only')

def compare_fresh(fresh,rows,*,current_start,current_fresh):
 """Caller supplies real pre-login and fresh {utc,monotonic_ms} clocks.
 Root separately proves own auth, deployment/lease and all intervening operation
 history. This pure check neither acquires ownership nor authorizes gameplay.
 """
 ref=load_reference();old=ref['state']
 for v in (current_start,current_fresh):
  require(type(v)is dict and set(v)=={'utc','monotonic_ms'},'Exact real UTC/monotonic clocks')
  a.c.clock(v['monotonic_ms'])
 wall=utc_seconds(current_fresh['utc'])-utc_seconds(current_start['utc'])
 mono=(current_fresh['monotonic_ms']-current_start['monotonic_ms'])/1000
 require(0<=wall<=180 and 0<=mono<=180 and abs(wall-mono)<=1,'New fresh bounded180s/clock agreement')
 require(utc_seconds(current_start['utc'])>=utc_seconds(ref['online_interval']['end']),'Fresh precedes prior finished run')
 require(type(fresh.get('epoch'))is int and fresh['epoch']>877,'Forward fresh entry')
 a.c.clock(fresh['bridge_ms'])
 proof=no_business(fresh,rows);prefix=a.c.prefix(fresh,rows)
 require(current_start['monotonic_ms']<=min(x['received_ms']for x in prefix)<=fresh['bridge_ms']<=current_fresh['monotonic_ms'],'Original entry/snapshot outside current window')
 # Initial new66, not its later naturally regenerated snapshot, must match old
 # fully replayed endpoint. A later BD cannot hide a lower loaded HP/MP.
 left,right=deepcopy(ref['entry']['player']),deepcopy(proof['initial_player'])
 left.pop('entity_id');right.pop('entity_id')
 require(equal(left,right),'Fresh initial66 differs from actual877 endpoint (including HP/MP)')
 # Reuses full decoded assets plus all six raw120B comparisons; only packet-local
 # raw96..99 may differ. Current PetView/raw is independently decoded above.
 a._protect(old,fresh,cross=True)
 pets=[]
 for key,p in old['world']['pets'].items():
  q=fresh['world']['pets'][key];x,y=bytes.fromhex(p['record_hex']),bytes.fromhex(q['record_hex'])
  pets.append(dict(key=key,resource=p['resource'],before_stats=p['stats'],after_stats=q['stats'],
    before_raw_sha256=sha(x),after_raw_sha256=sha(y),changed_bytes=[i for i in range(120)if x[i]!=y[i]]))
 return dict(status='strict_slot2_fresh_assets_verified',prior_epoch=877,fresh_epoch=fresh['epoch'],
  prior_owner=deepcopy(ref['entry']['player']),initial_owner=proof['initial_player'],current_owner=proof['player'],
  full_assets=True,original_snapshots_modified=False,raw68_origin=ref['raw68_received_ms'],
  current_observed_seconds=mono,timer_policy='All inventory and pet equipment durations exact; no unknown timer decrement permitted',
  pet_comparisons=pets,old_tail_count=0,entry_proof=proof,
  persistence_verified=False,global_vital_rollback_resolved=False,authorization_granted=False)
