"""T1417 pinned pure partial continuation. No action, clock or network capability.
Original T1413 stays untouched; compare_entries differs only by exact active set.
"""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
BASE_SHA='2ba23e0c46e150508ac3d730f265ead7b8d212376009610d55abc5428ac474dc'
p=ROOT/'var/t1413/asset_guard.py'
if hashlib.sha256(p.read_bytes()).hexdigest()!=BASE_SHA:raise AssertionError('Frozen T1413 source changed')
spec=importlib.util.spec_from_file_location('t1417_pinned_assets',p);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
scope,require,equal,clock=base.scope,base.require,base.equal,base.clock
preparation_lifecycle,entry_proof=base.preparation_lifecycle,base.entry_proof
interval_budget,snapshot_rx_prefix,inventory_entry=base.interval_budget,base.snapshot_rx_prefix,base.inventory_entry
EXISTING_TIMERS,compare_inventory,origin_bytes=base.EXISTING_TIMERS,base.compare_inventory,base.origin_bytes
_immutable,_duration,full_assets=base._immutable,base._duration,base.full_assets
REPORT_SHA='0ef626a5f59a58b40d184649debe70509381fdcaa753ccf3f6670109ecbcb55d'
RAW_SHA='ff54cf1a6163791b7ec15660455c9a77a874b9d314b1521e3abc250511b3dea3'

def _partial_time(after,intervals,budget,current_start,current_fresh):
    from datetime import datetime,timedelta
    require(type(intervals)is list and len(intervals)==2 and intervals[0]['start']=='2026-12-10T12:30:34.725786+00:00' and intervals[0]['end']=='2026-12-10T12:30:42.766003+00:00','Fixed old completed online interval')
    stamps=[]
    for value in (current_start,current_fresh):
        require(type(value)is dict and set(value)=={'utc','monotonic_ms'} and type(value['utc'])is str,'Exact current UTC/monotonic pair')
        mono=value['monotonic_ms'];require(type(mono)in(int,float) and base.math.isfinite(mono) and mono>=0,'Finite current monotonic')
        wall=datetime.fromisoformat(value['utc']);require(wall.utcoffset()==timedelta(0),'Explicit UTC current clock')
        stamps.append((wall,mono))
    seconds=(stamps[1][0]-stamps[0][0]).total_seconds();elapsed=(stamps[1][1]-stamps[0][1])/1000
    require(0<=seconds<=180 and 0<=elapsed<=180 and abs(seconds-elapsed)<=1,'New fresh <=180 seconds with UTC/mono agreement')
    require(stamps[0][1]<=clock(after)<=stamps[1][1],'Actual fresh snapshot inside current clock window')
    require(intervals[1]['start']==current_start['utc'] and intervals[1]['end']==current_fresh['utc'],'New interval bound to actual current clock pair')
    old_seconds=(datetime.fromisoformat(intervals[0]['end'])-datetime.fromisoformat(intervals[0]['start'])).total_seconds()
    require(budget['online_seconds']<=base.math.ceil(old_seconds)+1+181 and budget['wall_seconds']>0,'Only old8-second plus current<=180 online budget')
    # No legacy900 wall cap here: old failed run is closed. Exact actual wall
    # distance governs only type2; type1 gets the two observed online intervals.


def inherited_budget_bridge(old,new):
    """Only T616/T622 pocket-inherited3 -> real active67 zero. Never motion ACK.
    Caller already replayed old lifecycle and complete new entry; no view edits.
    """
    if equal(old['budget'],new['budget']):return None
    a,b=origin_bytes(old),origin_bytes(new)
    require(all(type(p['storage'])is int and p['storage']==0 and type(p['slot'])is int and 0<=p['slot']<=2 for p in (old,new)) and old['slot']==new['slot'],'Same current active address for inherited-budget bridge')
    require(old['resource']==new['resource']==(543,2035,2034)[old['slot']],'Fixed prepared source resource for budget bridge')
    require(old['origin']['storage']==a[0]==1 and new['origin']['storage']==b[0]==0
            and new['origin']['slot']==b[1]==new['slot'] and old['origin']['slot']==a[1],'Only inherited pocket origin to actual active67')
    require(type(old['budget'])is int and type(new['budget'])is int and old['budget']==a[61]==3 and new['budget']==b[61]==0,'Only exact original3 -> active67 zero')
    _immutable(old,new,source=True)
    return dict(classification='T616_T622_pocket_base_to_active67_budget_not_persistence',
                active_slot=old['slot'],resource=old['resource'],before=3,after=0,record_offset=61,
                before_origin=deepcopy(old['origin']),after_origin=deepcopy(new['origin']),
                movement_verified=False,persistence_verified=False)


def compare_entries(before,after,before_rows,after_rows,*,intervals,expected_active_slots=(0,1,2),current_start=None,current_fresh=None):
    """Read-only W1->W2: real complete new entry; HPMP difference is unresolved.
    intervals are root-reviewed UTC online envelopes, from original W1 entry68,
    across native A/B, to W2 snapshot. No inferred/synthetic timing or action grant.
    """
    w,z=scope(before),scope(after);require(after['epoch']>before['epoch'],'Forward distinct entry')
    preparation_lifecycle(before,before_rows);proof=entry_proof(after,after_rows)
    require(type(expected_active_slots)is tuple and all(type(v)is int for v in expected_active_slots)
            and expected_active_slots in ((0,), (0,1,2)), 'Only explicit one-active partial or original three-active mode')
    expected={'0:'+str(v) for v in expected_active_slots}
    require(w['pets'].keys()==z['pets'].keys() and all({k for k,p in view['pets'].items() if p['storage']==0}==expected for view in (w,z)), 'Exact declared active/eight roster')
    require(type(intervals)is list and 2<=len(intervals)<=4 and all(type(i)is dict and set(i)=={'start','end','source'} and type(i['source'])is str and i['source'] for i in intervals),'Reviewed bounded online windows')
    budget=interval_budget(intervals)
    if expected_active_slots==(0,):_partial_time(after,intervals,budget,current_start,current_fresh)
    else:require(0<budget['wall_seconds']<=901 and budget['online_seconds']<=904,'T1411 total900 second budget')
    old68=[r for r in snapshot_rx_prefix(before,before_rows) if r['data'].startswith('68')]
    require(len(old68)==1 and equal(inventory_entry(bytes.fromhex(old68[0]['data'])),w['inventory']),'W1 original cached68 anchor')
    known=[(g,r['item']) for g,rs in w['inventory'].items() for r in rs.values() if (g,r['item'])in EXISTING_TIMERS]
    require(len(known)==9 and set(known)==EXISTING_TIMERS,'All nine known timers')
    timers=compare_inventory(w['inventory'],z['inventory'],fresh_entry=True,budget=budget)
    evidence=dict(entry=proof,duration_budget=budget,timers=timers,pet_vitals=[],pet_equipment_timers=[],raw_changes=[],budget_bridges=[],vital_rollback_resolved=False)
    for key,p in w['pets'].items():
        q=z['pets'][key];oldraw=origin_bytes(p);newraw=origin_bytes(q)
        if p['storage']==1:
            require(equal({k:v for k,v in p.items() if k not in('origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current')},
                          {k:v for k,v in q.items() if k not in('origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current')}),'Non-active pet changed')
            allowed=set(range(96,100))
        else:
            _immutable(p,q,source=True)
            bridge=inherited_budget_bridge(p,q)
            if bridge:evidence['budget_bridges'].append(bridge)
            ignored={'origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current','stats','hp','equipment_durations'}
            if bridge:ignored.add('budget')
            require(equal({k:v for k,v in p.items() if k not in ignored},{k:v for k,v in q.items() if k not in ignored}),'Active nonvital field changed')
            require(all(p['stats'][i]==q['stats'][i] for i in range(14) if i not in(10,11)),'Cross-entry nonvital stats changed')
            _duration(p,q,budget['online_seconds'],evidence['pet_equipment_timers'])
            # Full new67 + lifecycle proves bytes; current stats compare above,
            # old origin may be pre-summon pocket with earlier full stats/address.
            allowed={0,1}|set(range(62,90))|set(range(96,100))|set(range(104,108))|set(range(110,114))|set(range(116,120))|{100}
            if bridge:allowed.add(61)
            evidence['pet_vitals'].append(dict(key=key,before=deepcopy(p['stats']),after=deepcopy(q['stats']),before_origin=deepcopy(p['origin']),after_origin=deepcopy(q['origin']),persistence_verified=False))
        changes=[i for i in range(120) if oldraw[i]!=newraw[i]]
        require(set(changes)<=allowed,'Unclassified full120B cross-entry change')
        evidence['raw_changes'].append(dict(key=key,offsets=changes))
    a,b=full_assets(w),full_assets(z)
    a['player']=deepcopy(w['player']);b['player']=deepcopy(z['player']);a['player'].pop('entity_id');b['player'].pop('entity_id')
    # Owner natural HP/MP only if new current equals monotonic bounded values;
    # no cross-entry owner change authorized without tail evidence: strict here.
    a['pets']=deepcopy(z['pets']);b['pets']=deepcopy(z['pets']);b['inventory']=deepcopy(w['inventory'])
    require(equal(a,b),'Cross-entry nonpet protected asset/owner changed')
    require(w['player']['effects']==z['player']['effects']==[],'No effect exception')
    return evidence

def reference_bytes(report_bytes,raw_bytes):
    """Only the fixed original failure; full original SHA is not caller supplied."""
    require(type(report_bytes)is bytes and len(report_bytes)<=128*1024*1024 and type(raw_bytes)is bytes and len(raw_bytes)<=8*1024*1024,'Bounded original bytes')
    require(hashlib.sha256(report_bytes).hexdigest()==REPORT_SHA and hashlib.sha256(raw_bytes).hexdigest()==RAW_SHA,'Original partial artifact SHA changed')
    require(raw_bytes.endswith(b'\n'),'Complete raw line boundary')
    r=json.loads(report_bytes);rows=[json.loads(v) for v in raw_bytes.splitlines()]
    require(r['status']=='failed' and r['failure']=={'type':'AssertionError','message':'Complete native party motion fields required'},'Only original motion guard failure')
    require(r['actual_game_server']is True and r['synthetic_events']is False and r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True and not r['errors'],'Complete original close/source report')
    require(r['raw_sha256']==RAW_SHA and r['source_sha256']['var/t1413/asset_guard.py']==BASE_SHA,'Original source/raw binding')
    requests=r['requests'];require([x['path'] for x in requests]==['/api/login','/api/characters/select','/api/pets/summon','/api/logout'] and all(type(x['http_status'])is int and x['http_status']==200 for x in requests),'Only original unique summon and auth/close')
    def one(name):
        found=[x['state'] for x in r['steps'] if x['step']==name];require(len(found)==1,'One original snapshot');return found[0]
    fresh,before,after,last=(one(n) for n in ('fresh_complete','pet0_before','pet0_candidate','root_failed_current'))
    body=requests[2]['body'];require(body['active_slot']==0 and body['pocket_slot']==0 and body['expected_source']['resource']==543,'Original source0 only')
    base.entry_proof(fresh,rows)
    base.validate_step(fresh,before,rows,baseline=fresh)
    proof=base.validate_step(before,after,rows,body=body,baseline=fresh)
    require(equal(proof['receipt'],r['lifecycle_proofs'][0]) and len(r['lifecycle_proofs'])==1,'Original confirmed lifecycle proof differs')
    base.validate_step(after,last,rows,baseline=fresh)
    require(last['epoch']==862 and {k for k,p in last['world']['pets'].items() if p['storage']==0}=={'0:0'},'Original one-active final')
    tail=[row for row in rows if row['received_ms']>last['bridge_ms']]
    require(not tail,'Unexpected actual tail requires separate root review; no invented after')
    t=r['terminal_state'];require(t['phase']=='offline' and t['epoch']==863 and t['ready']is False and t['connected']is False and t['world']is None and t['pending']is None and t['latest']==[] and t['transport']['last_close']==dict(epoch=862,complete=True,roles=['login','manager','zone']),'Original complete863 close862')
    original68=[x for x in rows if x['epoch']==862 and x['data'].startswith('68')];require(len(original68)==1 and equal(inventory_entry(bytes.fromhex(original68[0]['data'])),last['world']['inventory']),'Actual86268 anchor')
    return dict(before=deepcopy(last),rows=deepcopy(rows),evidence=dict(report_sha256=REPORT_SHA,raw_sha256=RAW_SHA,original_status='failed',confirmed_active_slots=[0],remaining_active_slots=[1,2],raw68=deepcopy(original68[0]),tail=[],clock_start=deepcopy(r['clock_start']),observed_start_utc=r['observed_start_utc'],observed_end_utc=r['observed_end_utc'],normal_offline_epoch=863,replay_active0_permitted=False,vital_rollback_resolved=False))

def frozen_support(report):
    """Bind completed root audit/release and original archive, not mutable live paths."""
    import tarfile
    directory=ROOT/'docs/evidence/t1411-prepare-partial01'
    pins={'root-partial-audit.json':'f9d4d35c2a2cdc709ae11c3b49d32b6477053fb9776cd083e11b1c90c271b00b',
          't1411-prepare_pets01-lease.json':'0bff6ead07ed0117546a73ff73a53e193fa7db2b71ce49a7ccaedd4a95182c24',
          'source-sha256.json':'41b07bd75bdf56bdf35a9b4985e39d5c7d26d09a948a897ed91e2bf0d9801602',
          'execution-sources.tar.gz':'4fa76a16f8e1f415fdab842a2ea57f2ab780630f787099b119a1a2636a60dfc9'}
    for name,digest in pins.items():
        path=directory/name;require(path.is_file() and not path.is_symlink() and path.stat().st_size<=32*1024*1024,'Regular bounded archived proof')
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'Frozen support SHA changed')
    audit=json.loads((directory/'root-partial-audit.json').read_text());lease=json.loads((directory/'t1411-prepare_pets01-lease.json').read_text());sources=json.loads((directory/'source-sha256.json').read_text())
    require(audit['status']=='root_partial_summon_verified_original_run_failed' and lease['status']=='released' and audit['source_count']==570,'Audited released original partial only')
    for item in (audit,lease):require(item['report_sha256']==REPORT_SHA and item['raw_sha256']==RAW_SHA and item['offline_epoch']==863 and item['normal_close_verified']is True and item['native_started']is False,'Support original binding')
    require(lease['audit_sha256']==pins['root-partial-audit.json'] and lease['completed_summons']==1 and lease['remaining_summons']==2,'No replay original summon')
    require(audit['remaining_summons']==[dict(pocket_slot=6,active_slot=1,resource=2035),dict(pocket_slot=7,active_slot=2,resource=2034)],'Exact two remaining original sources')
    require(equal(sources,report['source_sha256']) and len(sources)==570,'Original full source map')
    with tarfile.open(directory/'execution-sources.tar.gz','r:gz') as tf:
        members=tf.getmembers();require(len(members)==570 and len({m.name for m in members})==570 and {m.name for m in members}==set(sources) and sum(m.size for m in members)<=128*1024*1024,'Complete bounded original570 source archive')
        for m in members:
            require(m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts,'Regular original source member')
            require(hashlib.sha256(tf.extractfile(m).read()).hexdigest()==sources[m.name],'Original source member SHA changed')
    return dict(pins=pins,source_count=570,lease_released=True,archive_members_verified=True)


def load_reference():
    """Read only the fixed completed originals; no execution wrapper imported."""
    d=ROOT/'var/t1411-prepare_pets01'
    for name,limit in (('report.json',128*1024*1024),('packets.ndjson',8*1024*1024)):
        p=d/name;require(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Regular bounded original artifact')
    data=(d/'report.json').read_bytes();result=reference_bytes(data,(d/'packets.ndjson').read_bytes())
    result['evidence']['frozen_support']=frozen_support(json.loads(data))
    return result

def compare_partial_fresh(fresh,rows,*,intervals,current_start,current_fresh):
    ref=load_reference()
    require(type(intervals)is list and len(intervals)==2 and intervals[0]['start']==ref['evidence']['observed_start_utc'] and intervals[0]['end']==ref['evidence']['observed_end_utc'],'Actual original online envelope then one new fresh interval')
    result=compare_entries(ref['before'],fresh,ref['rows'],rows,intervals=intervals,expected_active_slots=(0,),current_start=current_start,current_fresh=current_fresh)
    return dict(reference=ref['evidence'],comparison=result,remaining_active_slots=[1,2],replay_active0_permitted=False,vital_rollback_resolved=False)
