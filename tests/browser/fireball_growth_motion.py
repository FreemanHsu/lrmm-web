"""T1620 pure same-entry motion evidence; no sender, authentication or arrival claim.
Caller supplies full entry RX and bounded safe SSE, plus actual HTTP body/reply.
Full inventory/vitals/XP/business acceptance remains GrowthAssets' obligation.
"""
from pathlib import Path
from copy import copy, deepcopy
from types import SimpleNamespace
import sys, json, math
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_pet_target_live import preparation_lifecycle, preparation_frames, snapshot_rx_prefix
from owner_pet_session import OwnerPetSession, _rows, _active
from owner_motion_commands import OwnerMotionCommands
from protocol import decode_update
from pet_summon import PetSummon
from pet_recall import PetRecall

EXTRA=('tests/browser/fireball_growth_motion.py','gateway/owner_pet_session.py','gateway/owner_motion_commands.py',
       'gateway/protocol.py','gateway/pet_lifecycle.py','gateway/pet_summon.py','gateway/pet_recall.py',
       'tests/browser/test_pet_target_live.py')
MOTION_EVENTS={'owner_pets','wire_update','owner_motion_eligibility','attack_requested'}
def require(v,message):
    if not v: raise AssertionError(message)
def equal(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False,separators=(',',':'))==json.dumps(b,sort_keys=True,allow_nan=False,separators=(',',':'))
def integer(v,minimum=0):return type(v)is int and minimum<=v<=2**53-1
def clock(v):return type(v)in(int,float) and math.isfinite(v) and v>=0

def motions(s):
    rows=s['latest'];require(type(rows)is list and all(type(r)is dict and integer(r.get('slot')) for r in rows),'Motion row types')
    result={r['slot']:deepcopy(r) for r in rows}
    active={p['slot']+1:p for p in s['world']['pets'].values() if p['storage']==0}
    require(len(result)==len(rows) and set(result)=={0,*active},'Exact current motion roster')
    for slot,p in active.items():require(integer(result[slot].get('generation'),1) and result[slot]['generation']==p['generation'],'Current motion pet generation')
    return result

def selected_events(before,after,events):
    require(type(events)is list,'Safe SSE list required')
    result=[];previous_id=0;previous_time=0
    for e in events:
        require(type(e)is dict and integer(e.get('id'),1) and e['id']>previous_id and clock(e.get('bridge_ms')) and e['bridge_ms']>=previous_time,'Ordered full safe SSE')
        previous_id=e['id'];previous_time=e['bridge_ms']
        if before['last_event_id']<e['id']<=after['last_event_id']:
            require(type(e.get('epoch'))is int and e['epoch']==before['epoch'] and before['bridge_ms']<=e['bridge_ms']<=after['bridge_ms'],'SSE actual entry/time interval')
            if e.get('type') in MOTION_EVENTS:result.append(e)
    return result

def payload(e):return {k:v for k,v in e.items() if k not in ('id','type','epoch','bridge_ms')}

def _core(before,after,rows,events,body,reply,phase):
    require(phase in ('idle','summon','attack','recall'),'Closed motion phase')
    require(all(equal(before[k],after[k]) for k in ('epoch','entry_generation','retry')),'Same actual entry/retry')
    require(integer(before['epoch'],1) and integer(before['entry_generation'],1),'True entry integers')
    # Keep the archived schema exact. A new snapshot requires both ends
    # and every roster / wire event to identify the same map entry.
    marker='pet_roster_entry_generation'
    binding={}
    if marker in before['world'] or marker in after['world']:
        require(all(equal(s['world'].get(marker),before['entry_generation']) for s in (before,after)),
                'Roster must refer to the observed entry')
        binding['entry_generation']=before['entry_generation']
    require(clock(before['bridge_ms']) and clock(after['bridge_ms']) and 0<=after['bridge_ms']-before['bridge_ms']<=600000,'Actual bounded motion clocks')
    require(before['pending'] is None and after['pending'] is None and before['delay_ms']==after['delay_ms']==0,'No pending explicit motion or artificial delay')
    old=motions(before);actual=motions(after);expected=deepcopy(old)
    before_rows=snapshot_rx_prefix(before,rows);after_rows=snapshot_rx_prefix(after,rows)
    require(after_rows[:len(before_rows)]==before_rows,'Frozen ordered raw prefix')
    interval=after_rows[len(before_rows):]
    require(all(r['received_ms']>before['bridge_ms'] for r in interval),'Unambiguous actual raw suffix')
    for op in (0x75,0x76):
        key='zone:receive:'+str(op)
        require(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)==sum(int(r['data'][:2],16)==op for r in interval),'Complete motion RX counters')
    ev=selected_events(before,after,events)
    pet_events=[e for e in ev if e['type']=='owner_pets'];wire=[e for e in ev if e['type']=='wire_update']
    commands=[e for e in ev if e['type']=='owner_motion_eligibility'];attacks=[e for e in ev if e['type']=='attack_requested']
    life=preparation_lifecycle(before,rows);preparation_lifecycle(after,rows)
    life_frames=preparation_frames(interval,before['epoch'],before['world']['player']['entity_id'])
    tracker=None;tracker_status=None
    if phase in ('summon','recall'):
        require(type(body)is dict and body.get('epoch')==before['epoch'] and type(body.get('epoch'))is int,'Current pet body')
        if phase=='summon':
            require(set(body)=={'epoch','pocket_slot','active_slot','expected_source','expected_target','request_id'} and type(body['pocket_slot'])is int and body['pocket_slot']==1 and type(body['active_slot'])is int and body['active_slot']==0 and body['expected_target']is None and equal(body['expected_source'],before['world']['pets']['1:1']),'Only current pocket1 to active0')
            tracker=PetSummon(body['request_id'],1,0,life)
        else:
            require(set(body)=={'epoch','active_slot','expected_source','request_id'} and type(body['active_slot'])is int and body['active_slot']==0 and equal(body['expected_source'],before['world']['pets']['0:0']),'Only current active0 recall')
            tracker=PetRecall(body['request_id'],0,life)
        require(type(reply)is dict and reply.get('status') in ('pending','confirmed') and equal(reply,{**tracker.public(),'status':reply['status']}),'Exact actual pet HTTP receipt')
    elif phase=='idle':require(body is None and reply is None,'Idle has no business intent')
    pet_index=wire_index=0;last_sequence=0;observations=[]
    for row in interval:
        raw=bytes.fromhex(row['data']);op=raw[0];t=row['received_ms']
        if op==0x75:raise AssertionError('Owner75 not authorized by this stationary pet-only segment')
        if op==0xbc and len(raw)>1 and raw[1]==3:
            require(len(raw)==33,'Complete owner BC only');expected[0]['budget']=raw[32]
        if row in life_frames:
            previous=copy(life);prev=life.snapshot();seq=prev['last_sequence']+1
            life.apply(raw,before['epoch'],seq);post=life.snapshot()
            if tracker:tracker_status=tracker.observe(raw,previous,life,before['epoch'],seq)
            oldactive,newactive=_active(prev['records']),_active(post['records'])
            removed=[dict(slot=k,generation=v['generation']) for k,v in sorted(oldactive.items()) if k not in newactive or newactive[k]['generation']!=v['generation']]
            added=[]
            for a in removed:expected.pop(a['slot'],None)
            for slot,record in sorted(newactive.items()):
                if slot not in oldactive or oldactive[slot]['generation']!=record['generation']:
                    require(phase=='summon' and slot==1 and op==0x8f,'Only expected summon seed')
                    owner=expected[0]
                    # A normally accepted75 may retain C!=T after local completion.
                    # Production seeds at the actual C with owner_projection/False;
                    # keep that uncertainty, never substitute T or assert arrival.
                    # Caller must already prove the full route prefix and local idle.
                    require(owner.get('position_valid')is True and not owner.get('position_requires_resync') and not before['world']['combat']['target'],'Original valid untainted owner seed prerequisite')
                    host=SimpleNamespace(latest=expected,pending=None,world=before['world'],motion_proof=True,motion_attack_tainted=False)
                    seed=OwnerPetSession._owner_pet_seed(host,slot,record,t,False)
                    expected[slot]=seed;added.append(deepcopy(seed))
            require(not removed or phase=='recall' and all(a['slot']==1 for a in removed),'Unexpected actor retirement/replacement')
            require(pet_index<len(pet_events),'Missing original owner_pets event')
            e=pet_events[pet_index];pet_index+=1
            require(integer(e.get('sequence'),1) and e['sequence']>last_sequence,'Actual increasing lifecycle SSE sequence');last_sequence=e['sequence']
            want=dict(revision=post['revision'],pets=_rows(post['records']),opcode=op,sequence=e['sequence'],received_ms=t,actors_added=added,actors_removed=removed,pending_cancelled_slots=[])
            require(e['bridge_ms']>=t and equal(payload(e),{**want,**binding}),'Exact lifecycle/seed/removal SSE projection')
            observations.append(dict(raw=deepcopy(row),actors_added=added,actors_removed=removed))
        if op==0x76:
            require(phase=='attack','Automatic76 requires same cumulative attack proof')
            u=decode_update(raw);require(u is not None and u['slot']==1 and 1 in expected,'Only complete current active0 automatic76')
            previous=expected[1];require(integer(previous.get('generation'),1) and integer(previous.get('motion_revision',0)),'Current automatic76 generation/revision')
            u.update(generation=previous['generation'],motion_revision=previous.get('motion_revision',0)+1,position_valid=u['cell']==u['target'],position_requires_resync=False,position_source='wire_76',received_ms=t,delay_ms=0)
            require(wire_index<len(wire) and wire[wire_index]['bridge_ms']>=t and equal(payload(wire[wire_index]),{**u,**binding}),'Exact automatic76 wire SSE');wire_index+=1;expected[1]=u
            observations.append(dict(raw=deepcopy(row),wire_update=deepcopy(u)))
    require(pet_index==len(pet_events) and wire_index==len(wire),'No extra motion/lifecycle SSE')
    require(equal(_rows(life.snapshot()['records']),after['world']['pets']),'Exact final lifecycle')
    require(equal(expected,actual),'Exact latest projection; no elapsed arrival inference')
    oldelig=before['world']['owner_motion_eligibility'];newelig=after['world']['owner_motion_eligibility']
    if phase=='attack':
        require(type(body)is dict and set(body)=={'epoch','target','expected_target','actor','generation'} and type(body['actor'])is int and body['actor']==0 and type(body['epoch'])is int and body['epoch']==before['epoch'] and type(body['generation'])is int and body['generation']==old[1]['generation'],'One exact current pet0 attack body')
        target=before['world']['entities'].get(body['target'])
        require(type(target)is dict and target['kind']==4 and target.get('hp',0)>0 and target.get('status')!=1 and equal(body['expected_target'],{k:target[k] for k in ('resource','entry_generation')}),'Exact current living target')
        require(type(reply)is dict and equal(reply,{'sent':True}),'Actual sent attack reply')
        require(type(oldelig)is dict and integer(oldelig.get('generation'),1),'Existing owner command generation')
        command=OwnerMotionCommands();command.epoch=before['epoch'];command.entry=before['entry_generation'];command.sequence=oldelig['generation']
        ticket=command.reserve('attack');reserve=command.view(old[0]);command.gate(ticket);command.sent(ticket);sent=command.view(expected[0])
        require(len(commands)==2 and equal(payload(commands[0]),{'state':reserve}) and equal(payload(commands[1]),{'state':sent}) and equal(newelig,sent),'Actual reserve/sent owner command provenance')
        requested={'actor':0,'target':body['target']}
        if binding:requested['target_entry_generation']=target['entry_generation']
        require(len(attacks)==1 and equal(payload(attacks[0]),requested) and commands[1]['id']<attacks[0]['id'],'Original attack_requested after sent; no inferred dead-target exception')
    else:
        require(not commands and not attacks and equal(oldelig,newelig),'No new owner command in nonattack phase')
    if tracker:
        require(tracker_status=='confirmed' and equal({**tracker.public(),'status':tracker_status},after['world']['pet_operation']),'Original complete pet transaction')
    return dict(epoch=before['epoch'],before_ms=before['bridge_ms'],after_ms=after['bridge_ms'],phase=phase,
        full_motion_verified=True,latest=deepcopy(after['latest']),owner_motion_eligibility=deepcopy(newelig),observations=observations,
        server_arrival_verified=False,persistence_verified=False,full_assets_verified=False)

def motion_proof(before,after,rows,events,body=None,reply=None,*,phase,map_id='003'):
    """Strict slot2 explicit003/023 six-pet entry. Attack polls retain the SAME before/body/reply.
    idle accepts no new command/75/76; actual ownerBC budget projection is kept.
    Does not replace caller's full asset, HTTP ledger, local-idle or raw closure gates.
    """
    require(type(map_id)is str and map_id in ('003','023'),'Explicit supported motion map')
    for s in (before,after):
        require(s['world']['map']==map_id and s['world']['player']['name']=='1707120702' and type(s['world']['player']['type'])is int and s['world']['player']['type']==0 and len(s['world']['pets'])==6,'Only slot2 selected-map six-pet segment')
        require(s['phase']=='online' and s['ready']is True and s['connected']is True and s['world']['pets_snapshot_complete']is True,'Complete current online entry')
        require(set(motions(s))<={0,1},'Only owner/current active0')
    return _core(before,after,rows,events,body,reply,phase)
