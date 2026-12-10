"""T1413 pure bounded057 lifecycle/asset checks. No sender or entry authorization.
Root owns source bindings, request budgets, clocks, authentication and cleanup.
"""
from copy import copy, deepcopy
import json, math, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_pet_target_live import (preparation_lifecycle,preparation_frames,snapshot_rx_prefix,
    positive_lifecycle,full_assets,origin_bytes,_rows)
from npc300_recall_preparation import owner_packets,TIMERS
from test_self_effect_family_live import EXISTING_TIMERS
from test_storage_expansion_recovery import compare_inventory,interval_budget
from dye807_assets import command_writes,heartbeat_count,heartbeat_progress
from pet_control import parse_pet_control
from entry import map_entry
from gameplay import inventory_entry
from quest_state import parse_quest_snapshot
from skills import skill_list,skill_points
from skill_effects import reset_skill_effect_state,apply_skill_effect_snapshot

def require(v,m):
    if not v:raise AssertionError(m)
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def integer(v,low=0,high=2**53-1):return type(v)is int and low<=v<=high
def clock(s):
    v=s['bridge_ms'];require(type(v)in(int,float) and math.isfinite(v) and v>=0,'Finite snapshot clock');return v

def scope(s):
    w=s['world'];p=w['player']
    require(s['phase']=='online' and s['ready']is True and s['connected']is True and s['pending']is None,'Current complete online state')
    require(integer(s['epoch'],1) and integer(s['entry_generation'],1) and integer(s['retry']),'Current context')
    require(w['map'] in ('057','003') and p['name']=='arlen1707' and p['type']==0 and type(p['type'])is int and p['level']==200,'Fixed slot0/057 or003 role')
    require(len(w['pets'])==8,'Eight complete pets')
    require(p['effects']==[] and w['skill_effects']['complete']is True and w['skill_effects']['effects']==[]
            and w['skill_effects']['epoch']==s['epoch'] and w['skill_effects']['entity']==p['entity_id'],'No unknown/active owner effects')
    clock(s)
    for row in w['pets'].values():
        origin_bytes(row)
        require(all(integer(v,0,65535) for v in row['stats']) and len(row['stats'])==14,'Fourteen true integer pet stats')
        require(0<=row['stats'][10]<=row['stats'][12] and 0<=row['stats'][11]<=row['stats'][13],'Bounded pet vitals')
    return w

def writes(s):
    heartbeat_count(s,limit=7)
    return command_writes(s)

def entry_proof(s,rows):
    """Complete real entry; retains pre66 BC as unattributed evidence, no fake67."""
    w=scope(s);prefix=snapshot_rx_prefix(s,rows);op=lambda n:[r for r in prefix if int(r['data'][:2],16)==n]
    require(all(int(r['data'][:2],16)in{0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x6a,0x6b,0x6c,0x6d,0x78,0x75,0x76,0x77,0xbc,0xbd} for r in prefix),'Unclassified complete-entry packet')
    for r in op(0xbc)+op(0xbd):
        b=bytes.fromhex(r['data'])
        if len(b)>=2 and b[1]<3:parse_pet_control(b)
    require(len(op(0x66))==len(op(0x68))==1 and len(op(0x67))==8,'Unique complete66/68/eight67')
    require(op(0x66)[0]['received_ms']<=op(0x68)[0]['received_ms'],'68 after66')
    require(equal(inventory_entry(bytes.fromhex(op(0x68)[0]['data'])),w['inventory']),'Complete68 differs')
    decoded=map_entry(bytes.fromhex(op(0x66)[0]['data']),op(0x66)[0]['received_ms'])
    require(decoded['map']==w['map'],'Original map')
    owner=owner_packets(decoded['player'],[r for r in prefix if r['received_ms']>=op(0x66)[0]['received_ms']],[])
    require(all(equal(w['player'].get(k),v) for k,v in owner.items()),'Original66/owner updates differ')
    for n,parse,key in ((0x43,parse_quest_snapshot,'quests'),(0x4a,skill_list,'skills'),(0x46,skill_points,'skill_points')):
        found=op(n)
        require(len(found)==1 or n==0x46 and len(found)==2 and found[0]['received_ms']==found[1]['received_ms'] and found[0]['data']==found[1]['data'] and sum('redactions'in r for r in found)==1,'Unique asset packet')
        require(all(equal(parse(bytes.fromhex(r['data'])),w[key]) for r in found),'Entry asset projection differs')
    require([dict(bytes=len(bytes.fromhex(r['data']))-1,payload_hex=r['data'][2:]) for r in op(0x44)]==[w['initial_sections']['0x44']],'Complete44 differs')
    require(not op(0x45),'Unreviewed entry effect delta')
    fx=apply_skill_effect_snapshot(reset_skill_effect_state(s['epoch'],owner['entity_id']),
       bytes.fromhex(op(0x66)[0]['data'])[-(1+2*len(decoded['player']['effects'])):],epoch=s['epoch'],entity=owner['entity_id']).public()
    require(equal(fx,w['skill_effects']),'Full effect state differs')
    life=preparation_lifecycle(s,rows)
    require(sorted(r['data'][2:] for r in op(0x67))==sorted(origin_bytes(p).hex() for p in w['pets'].values()),'Eight real origin67 records')
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Fresh entry zero business')
    require(heartbeat_count(s,limit=7)<=int((clock(s)-op(0x66)[0]['received_ms'])//30000)+1,'Fresh heartbeat time bound')
    return dict(epoch=s['epoch'],raw68_ms=op(0x68)[0]['received_ms'],raw_count=len(prefix),
       early_active_packets=[deepcopy(r) for r in prefix[:prefix.index(op(0x66)[0])] if r['data'][:2]in('bc','bd')],
       lifecycle_revision=life.snapshot()['revision'])

def _immutable(old,new,*,source=False):
    fields=('resource','name','level','sex','variant','record91','experience','base_experience','next_experience','equipment_slots','equipment_items')
    require(all(equal(old[f],new[f]) for f in fields),'Pet immutable identity/equipment/XP changed')
    if not source:
        require(old['origin']==new['origin'] and old['generation']==new['generation'],'Non-source origin/generation changed')
        require(all(old['stats'][i]==new['stats'][i] for i in range(14) if i not in(10,11)) and old['synergy']==new['synergy'],'Non-source nonvital/synergy change')

def _duration(old,new,seconds,evidence):
    require(type(seconds)in(int,float) and math.isfinite(seconds) and 0<=seconds<=905,'Bounded real duration allowance')
    if equal(old['equipment_durations'],new['equipment_durations']):return
    require(old['resource']==543 and old['equipment_slots']==3 and old['equipment_items']==[3709]*3,'Only known543 three3709 clocks')
    for slot,(a,b) in enumerate(zip(old['equipment_durations'],new['equipment_durations'])):
        require(integer(a,1,2**32-1) and integer(b,1,a) and a-b<=seconds,'Unbounded pet equipment clock')
        evidence.append(dict(slot=slot,item=3709,before=a,after=b,maximum_seconds=seconds))

def validate_step(before,after,rows,*,body=None,baseline=None):
    """rows is original whole current entry through after; never mutated.
    body is actual dispatched full request (including request_id), or None for read.
    baseline is this web phase's original complete fresh snapshot (required to widen
    source equipment clock bound beyond before); <=180 seconds. Root caps counts.
    """
    w,z=scope(before),scope(after);base=before if baseline is None else baseline;scope(base)
    require(all(equal(before[k],after[k]) and equal(before[k],base[k]) for k in ('epoch','entry_generation','retry')),'Same entry only')
    require(clock(base)<=clock(before)<=clock(after)<=clock(base)+180000,'Bounded web phase')
    require(w['player']['entity_id']==z['player']['entity_id']==base['world']['player']['entity_id'],'Owner entity changed')
    life=preparation_lifecycle(before,rows)
    interval=[r for r in snapshot_rx_prefix(after,rows) if r['received_ms']>before['bridge_ms']]
    allowed={0x53,0x8e,0x8f,0x90,0x67,0xbc,0xbd,0x6a,0x6b,0x6c,0x6d,0x78,0x75,0x76,0x77}
    require(all(int(r['data'][:2],16)in allowed for r in interval),'Unknown/asset/effect packet during step')
    evidence=dict(receipt=None,raw=deepcopy(interval),pet_vitals=[],owner_vitals=[],pet_equipment_timers=[],vital_rollback_resolved=False)
    source_key=None;target_key=None;source=None;summon=False
    expected_writes=writes(before)
    if body is not None:
        summon='pocket_slot'in body
        keys={'epoch','request_id','active_slot','expected_source'}|({'pocket_slot','expected_target'} if summon else set())
        require(type(body)is dict and set(body)==keys and equal(body['epoch'],before['epoch']) and integer(body['active_slot'],0,2),'Exact request shape/context')
        active=body['active_slot'];pocket=body['pocket_slot'] if summon else next((i for i in range(20) if '1:'+str(i)not in w['pets']),None)
        require(integer(pocket,0,19),'Actual pocket/first empty')
        source_key=('1:'+str(pocket)) if summon else '0:'+str(active);target_key=('0:'+str(active)) if summon else '1:'+str(pocket)
        source=w['pets'].get(source_key)
        require(source is not None and equal(body['expected_source'],source) and target_key not in w['pets'],'Frozen complete source/empty destination')
        require(not summon or body['expected_target'] is None,'Empty active only')
        require(source['resource']==(543,2035,2034)[active],'Fixed three-source resource binding')
        proof=positive_lifecycle(before,after,body,body['request_id'],copy(life),rows,summon=summon,pocket_slot=pocket,active_slot=active)
        evidence['receipt']=proof
        require(proof['receipt']['status']=='confirmed','Unconfirmed/rejected stops next action')
        key='zone:send:'+str(0x8d if summon else 0x8c);expected_writes[key]=expected_writes.get(key,0)+1
    heartbeat_progress(before,after,limit=7)
    heartbeat_progress(base,after,limit=7)
    evidence['heartbeat']=dict(before=heartbeat_count(before,7),after=heartbeat_count(after,7),maximum=7)
    require(equal(writes(after),expected_writes),'Extra/missing business send')
    frames=preparation_frames(interval,before['epoch'],w['player']['entity_id'])
    for row in frames:
        b=bytes.fromhex(row['data']);prior=life.snapshot();key='0:'+str(b[1]) if b[0]in(0xbc,0xbd) else None
        old=prior['records'].get(key) or prior['retired'].get(str(b[1])) if key else None
        life.apply(b,before['epoch'],life.snapshot()['last_sequence']+1)
        if key:
            now=life.snapshot()['records'].get(key) or life.snapshot()['retired'].get(str(b[1]));require(old is not None and now is not None,'Attributed active update')
            a,c=old['projection']['view'],now['projection']['view'];is_source=body is not None and b[1]==body['active_slot']
            require(a['stats'][10]<=c['stats'][10]<=c['stats'][12],'Pet damage/HP decrease')
            if c['stats'][11]<a['stats'][11]:
                require(is_source and not summon and b[0]==0xbc and key in prior['records'] and source['resource']in(543,2035,2034)
                    and source['equipment_items']==([3709]*3 if source['resource']==543 else [0]*3) and source['equipment_slots']==3
                    and old['generation']==now['generation']==source['generation'] and c['stats'][13]==c['stats'][4]+10<a['stats'][13]
                    and c['stats'][11]==min(a['stats'][11],c['stats'][13]),'Only exact source recall MP clamp')
            if not is_source:require(all(a['stats'][i]==c['stats'][i] for i in range(14) if i not in(10,11)) and a['synergy']==c['synergy'],'Non-source stats/synergy changed')
            evidence['pet_vitals'].append(dict(slot=b[1],before=deepcopy(a['stats']),after=deepcopy(c['stats']),raw=deepcopy(row),source=is_source))
    require(not life.snapshot()['retired'] and equal(_rows(life.snapshot()['records']),z['pets']) and life.snapshot()['revision']==z['pet_roster_revision'],'Whole real lifecycle matches after')
    if body is None:require(equal(w['pet_roster_revision'] if not frames else life.snapshot()['revision'],z['pet_roster_revision']),'Read lifecycle')
    for key,p in w['pets'].items():
        dest=z['pets'][target_key if key==source_key else key];_immutable(p,dest,source=key==source_key)
        if key==source_key:_duration(p,dest,(clock(after)-clock(base))/1000+5,evidence['pet_equipment_timers'])
        else:require(p['equipment_durations']==dest['equipment_durations'],'Non-source equipment clock changed')
    a,b=full_assets(w),full_assets(z);a['player']=owner_packets(w['player'],interval,evidence['owner_vitals']);b['player']=deepcopy(z['player'])
    # Pets are replaced ONLY by the already rederived full eight-row lifecycle.
    a['pets']=deepcopy(z['pets']);b['pets']=deepcopy(z['pets'])
    require(equal(w['skill_effects'],z['skill_effects']),'Effect state changed')
    require(equal(a,b),'Protected inventory/player budget/cell/XP/44/skills/quests/economy changed')
    return evidence

def compare_entries(before,after,before_rows,after_rows,*,intervals):
    """Read-only W1->W2: real complete new entry; HPMP difference is unresolved.
    intervals are root-reviewed UTC online envelopes, from original W1 entry68,
    across native A/B, to W2 snapshot. No inferred/synthetic timing or action grant.
    """
    w,z=scope(before),scope(after);require(after['epoch']>before['epoch'],'Forward distinct entry')
    preparation_lifecycle(before,before_rows);proof=entry_proof(after,after_rows)
    require(w['pets'].keys()==z['pets'].keys() and {k for k,p in w['pets'].items() if p['storage']==0}=={'0:0','0:1','0:2'},'Exact three-active/eight roster')
    require(type(intervals)is list and 2<=len(intervals)<=4 and all(type(i)is dict and set(i)=={'start','end','source'} and type(i['source'])is str and i['source'] for i in intervals),'Reviewed bounded online windows')
    budget=interval_budget(intervals);require(0<budget['wall_seconds']<=901 and budget['online_seconds']<=904,'T1411 total900 second budget')
    old68=[r for r in snapshot_rx_prefix(before,before_rows) if r['data'].startswith('68')]
    require(len(old68)==1 and equal(inventory_entry(bytes.fromhex(old68[0]['data'])),w['inventory']),'W1 original cached68 anchor')
    known=[(g,r['item']) for g,rs in w['inventory'].items() for r in rs.values() if (g,r['item'])in EXISTING_TIMERS]
    require(len(known)==9 and set(known)==EXISTING_TIMERS,'All nine known timers')
    timers=compare_inventory(w['inventory'],z['inventory'],fresh_entry=True,budget=budget)
    evidence=dict(entry=proof,duration_budget=budget,timers=timers,pet_vitals=[],pet_equipment_timers=[],raw_changes=[],vital_rollback_resolved=False)
    for key,p in w['pets'].items():
        q=z['pets'][key];oldraw=origin_bytes(p);newraw=origin_bytes(q)
        if p['storage']==1:
            require(equal({k:v for k,v in p.items() if k not in('origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current')},
                          {k:v for k,v in q.items() if k not in('origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current')}),'Non-active pet changed')
            allowed=set(range(96,100))
        else:
            _immutable(p,q,source=True)
            ignored={'origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current','stats','hp','equipment_durations'}
            require(equal({k:v for k,v in p.items() if k not in ignored},{k:v for k,v in q.items() if k not in ignored}),'Active nonvital field changed')
            require(all(p['stats'][i]==q['stats'][i] for i in range(14) if i not in(10,11)),'Cross-entry nonvital stats changed')
            _duration(p,q,budget['online_seconds'],evidence['pet_equipment_timers'])
            # Full new67 + lifecycle proves bytes; current stats compare above,
            # old origin may be pre-summon pocket with earlier full stats/address.
            allowed={0,1}|set(range(62,90))|set(range(96,100))|set(range(104,108))|set(range(110,114))|set(range(116,120))|{100}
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
