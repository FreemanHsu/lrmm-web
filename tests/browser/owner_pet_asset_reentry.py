"""T1417 pinned pure partial continuation. No action, clock or network capability.
Original T1413 stays untouched; compare_entries differs only by exact active set.
"""
from copy import deepcopy
import owner_pet_asset_scope as base
scope,require,equal,clock=base.scope,base.require,base.equal,base.clock
preparation_lifecycle,entry_proof=base.preparation_lifecycle,base.entry_proof
interval_budget,snapshot_rx_prefix,inventory_entry=base.interval_budget,base.snapshot_rx_prefix,base.inventory_entry
EXISTING_TIMERS,compare_inventory,origin_bytes=base.EXISTING_TIMERS,base.compare_inventory,base.origin_bytes
_immutable,_duration,full_assets=base._immutable,base._duration,base.full_assets

def _partial_time(after,intervals,budget,current_start,current_fresh):
    from datetime import datetime,timedelta
    require(type(intervals)is list and len(intervals)==2,'Two root-reviewed actual online intervals; caller binds previous report')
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
