from pathlib import Path
import hashlib
OUT=Path(__file__).resolve().parent
p=OUT/'partial_assets_next.py';s=p.read_text();assert hashlib.sha256(p.read_bytes()).hexdigest()=='238190dd10e935c691b825cdc338aa93259eeb9d0404755d66e5d8510b4aa716'
helper='''def inherited_budget_bridge(old,new):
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


'''
s=s.replace('def compare_entries(',helper+'def compare_entries(',1)
s=s.replace("require(type(intervals)is list and len(intervals)==2 and intervals[0]['start']=='2026-12-10T12:30:34.725786+00:00' and intervals[0]['end']=='2026-12-10T12:30:42.766003+00:00','Fixed old completed online interval')", "require(type(intervals)is list and len(intervals)==2,'Two root-reviewed actual online intervals; caller binds previous report')")
s=s.replace("evidence=dict(entry=proof,duration_budget=budget,timers=timers,pet_vitals=[],pet_equipment_timers=[],raw_changes=[],vital_rollback_resolved=False)","evidence=dict(entry=proof,duration_budget=budget,timers=timers,pet_vitals=[],pet_equipment_timers=[],raw_changes=[],budget_bridges=[],vital_rollback_resolved=False)")
s=s.replace("            _immutable(p,q,source=True)\n            ignored=", "            _immutable(p,q,source=True)\n            bridge=inherited_budget_bridge(p,q)\n            if bridge:evidence['budget_bridges'].append(bridge)\n            ignored=")
s=s.replace("'stats','hp','equipment_durations'}\n            require(equal", "'stats','hp','equipment_durations'}\n            if bridge:ignored.add('budget')\n            require(equal")
s=s.replace("|{100}\n            evidence['pet_vitals']", "|{100}\n            if bridge:allowed.add(61)\n            evidence['pet_vitals']")
assert s.count('if bridge:allowed.add(61)')==1 and s.count("if bridge:ignored.add('budget')")==1
(OUT/'partial_assets_budget_bridge.py').write_text(s)
