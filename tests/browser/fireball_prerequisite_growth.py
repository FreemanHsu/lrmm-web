"""T1612 pure bounded growth components; no session, transport, or main.

This is NOT a full assets/reentry proof.
Root must supply a full-assets callback and current product target/path guards.
Old T1019 code is unchanged; settlement_batch is its source-derived pure port.
"""
from copy import deepcopy
import math
import re
from player_growth import player_growth_notice
from counter_learning_assets import prefix, logical_rows, raw_equal

MODE = 'slot2/fireball-prerequisite'


def require(ok, message):
    if not ok: raise AssertionError(message)


def integer(value, low=0, high=0xffffffffffffffff):
    require(type(value) is int and low <= value <= high, 'Strict integer required')
    return value


def clock(value):
    require(type(value) in (int,float) and math.isfinite(value) and value >= 0, 'Finite actual clock required')
    return value


def xp(value):
    require(type(value) is str and re.fullmatch('0|[1-9][0-9]*',value), 'Canonical decimal XP required')
    return integer(int(value))


def current_events(s, events):
    epoch=integer(s['epoch'],1); floor=integer(s['last_event_id']); previous=-1; result=[]
    for e in events:
        require(type(e) is dict and type(e.get('epoch')) is int and type(e.get('id')) is int,
                'Original safe event identity required')
        if e['epoch'] != epoch or e['id'] > floor: continue
        require(e['id'] > previous, 'Safe event IDs must be strictly ordered'); previous=e['id']
        clock(e.get('bridge_ms')); result.append(e)
    return result


def growth_map(map_id):
    require(type(map_id) is str and map_id in ('003','023'), 'Explicit growth map003 or023 required')
    return map_id


def current_target(s, key, previous=None, *, alive=True, map_id='003'):
    """Identity only: current product eligibility/path authorization is external."""
    require(s['world']['map']==growth_map(map_id), 'Growth target map differs from selected profile')
    e=s['world']['entities'].get(key)
    require(type(e) is dict and type(e.get('kind')) is int and e['kind']==4
            and key==e.get('key')=='4:'+str(integer(e.get('id'),0,1023)), 'Current monster identity required')
    for field,low,high in (('resource',1,65535),('level',1,65535),('entry_generation',1,2**53-1),
                           ('hp',0,65535),('max_hp',1,65535)):
        integer(e.get(field),low,high)
    require(e['hp']<=e['max_hp'], 'Current target HP invalid')
    if map_id=='023': require(e['resource']==197, 'Map023 requires current resource197')
    if alive: require(e['hp']>0 and e.get('status')!=1, 'Current target must be living')
    result=dict(entity=deepcopy(e),epoch=integer(s['epoch'],1),entry_generation=e['entry_generation'])
    if previous is not None:
        require(type(previous.get('epoch')) is int and type(previous.get('entry_generation')) is int
                and previous['epoch']==s['epoch'] and previous['entry_generation']==e['entry_generation']
                and all(raw_equal(e.get(k),previous['entity'].get(k)) for k in
                        ('key','kind','id','resource','level','max_hp')), 'Target identity/generation replaced')
    return result


def settlement_batch(s,events,*,binding=None,floor=0,initial_gold=None,initial_sp=None,map_id='003'):
    """Observe one requested pet target without reordering its server events."""
    require(s['world']['map']==growth_map(map_id), 'Settlement map differs from selected profile')
    if map_id=='023' and binding is not None:
        require(type(binding['entity'].get('resource')) is int and binding['entity']['resource']==197, 'Map023 settlement requires original resource197')
    rows=[e for e in current_events(s,events) if e.get('id',0)>floor]
    rewards=[e for e in rows if e['type']=='player_growth' and e.get('actor_kind')==3
        or e['type']=='owner_pets' and e.get('opcode') in (0xb6,0xb8)
        or e['type']=='gold' and e.get('gold')!=initial_gold
        or e['type']=='skills_state' and e.get('complete') is True and e.get('skill_points')!=initial_sp]
    requests=[e for e in rows if e['type']=='attack_requested']
    if binding is None:
        require(not rewards and not requests,'Battle rewards/requests need the original generation-bound intent')
        return None
    require(binding['epoch']==s['epoch'],'Settlement epoch changed')
    key=binding['entity']['key'];pet='0:'+str(s['world']['player']['entity_id'])
    current=s['world']['entities'].get(key)
    require(len(requests)<=1 and all(e.get('actor')==0 and e.get('target')==key for e in requests),
        'Exactly one current actor0 target request required')
    deaths=[e for e in rows if e['type']=='entity_state' and e.get('status')==1]
    require(len(deaths)<=1 and all(e.get('key')==key for e in deaths),'Other/duplicate death makes settlement ambiguous')
    hits=[e for e in rows if e['type']=='combat' and e.get('target')==key and e.get('damage',0)>0]
    require(all(e.get('source')==pet for e in hits),'Competing positive damage makes settlement ambiguous')
    trigger=bool(deaths or rewards or current and current.get('hp')==0)
    if not requests:
        require(not trigger and not hits,'Settlement arrived before the unique actor0 request')
        return None
    request=requests[0]
    require(all(e['id']>request['id'] for e in (*deaths,*rewards,*hits)),'Settlement must follow the original request')
    if not trigger:
        current_target(s,key,binding,alive=False,map_id=map_id)
        require(not any(e['type']=='entity_removed' and e.get('key')==key for e in rows),'Requested target disappeared before settlement')
        return None
    require(all(type(e.get('bridge_ms')) in (int,float) for e in (request,*deaths,*rewards,*hits)),
        'Actual settlement receive times required')
    death=deaths[0] if deaths else None
    close_hits=[e for e in hits if death and abs(e['bridge_ms']-death['bridge_ms'])<=2000]
    anchors=[e['bridge_ms'] for e in (*deaths,*rewards)]
    if not anchors:
        zero_rows=[e for e in rows if e['type']=='entity' and e.get('entity',{}).get('key')==key and e['entity'].get('hp')==0]
        require(zero_rows,'Missing zero-HP transition before death notice')
        anchors=[zero_rows[0]['bridge_ms']]
    # Death/reward anchors do not move when a later damage body arrives.
    start=min(anchors);deadline=start+2000
    evidence_times=anchors+[e['bridge_ms'] for e in close_hits]
    require(max(evidence_times)-min(evidence_times)<=2000 and request['bridge_ms']<=min(evidence_times),
        'Settlement exceeds its two-second batch')
    complete=bool(death and close_hits)
    closure_id=max([death['id'],min(e['id'] for e in close_hits),*[e['id'] for e in rewards]]) if complete else None
    removed_after=[]
    for event in rows:
        in_batch=closure_id is None or event['id']<=closure_id
        if event['type']=='entity' and event.get('entity',{}).get('key')==key and in_batch:
            require(event['entity'].get('entry_generation')==binding['entry_generation'],'Settlement target reentered inside batch')
        if event['type']=='entity_removed' and event.get('key')==key:
            require(not in_batch,'Settlement target disappeared inside batch')
            removed_after.append(event)
    if removed_after:
        require(complete,'Only a closed settlement can outlive its target')
        if current is not None:
            require(current.get('entry_generation')!=binding['entry_generation'] and any(e['type']=='entity'
                and e.get('entity',{}).get('key')==key and e['entity'].get('entry_generation')==current.get('entry_generation')
                and e['id']>removed_after[0]['id'] for e in rows),'Reused key must have a new actual post-batch entry')
    else:
        observed=current_target(s,key,binding,alive=False,map_id=map_id)
        if death:require(observed['entity']['status']==1 or observed['entity']['hp']==0,'Current target must reflect its actual death')
    if death and hits and not close_hits:
        require(s['bridge_ms']<deadline,'No positive owned hit inside settlement batch')
    result=dict(epoch=s['epoch'],target=key,entry_generation=binding['entry_generation'],
        request=deepcopy(request),death=deepcopy(death),own_hits=deepcopy(hits),finishing_hits=deepcopy(close_hits),
        reward_event_ids=[e['id'] for e in rewards],start_ms=start,deadline_ms=deadline,complete=complete,
        closure_event_id=closure_id,post_batch_removal_ids=[e['id'] for e in removed_after])
    if not complete:require(s['bridge_ms']<deadline,'Incomplete settlement exceeded two-second deadline')
    return result


def threshold_proof(before, after, raw_rows, *, map_id='003'):
    """Check actual owner B8 ->46 progression, never infer the next threshold."""
    require(type(before['epoch']) is int and before['epoch']==after['epoch']
            and clock(before['bridge_ms']) < clock(after['bridge_ms']), 'One actual growth interval required')
    a,b=before['world'],after['world']; p,q=a['player'],b['player']
    for w in (a,b):
        require(w['map']==growth_map(map_id) and w['player']['name']=='1707120702'
                and type(w['player']['type']) is int and w['player']['type']==0, 'Only current slot2 growth')
    require(raw_equal(a['skills'],b['skills']), 'Growth cannot learn/allocate skills')
    level=integer(p['level'],20,21); points=integer(a['skill_points'],3,4)
    require(points==level-17, 'Exact initial level/SP relation required')
    base=xp(p['base_experience']); next_xp=xp(p['next_experience']); old_xp=xp(p['experience'])
    require(base <= old_xp < next_xp and next_xp=={20:81751,21:102368}[level], 'Current threshold prerequisite differs')
    free=integer(p['free_points'],0,65535); final_xp=old_xp; pending=False; levels=[]; sp=[]
    rows=logical_rows([r for r in prefix(after,raw_rows) if r['received_ms']>before['bridge_ms']])
    for r in rows:
        body=bytes.fromhex(r['data'])
        if body[0] in (0xb6,0xb8):
            value=player_growth_notice(body)
            if value is None: continue
            if body[0]==0xb8:
                require(not pending and level<22 and value['level']==level+1
                        and value['free_points']==free+5 and xp(value['base_experience'])==next_xp,
                        'Exact adjacent owner level/free points/base required')
                level+=1; free+=5; base=next_xp; next_xp=xp(value['next_experience'])
                require(next_xp>base and (level!=21 or next_xp==102368), 'Actual level21 next must be102368; stop')
                levels.append(dict(received_ms=r['received_ms'],data=r['data'],value=value)); pending=True
            else:
                require(not pending and xp(value['experience'])>final_xp, 'Owner positive B6 must follow complete B8/46')
                final_xp=xp(value['experience'])
        elif body[0]==0x46:
            from skills import skill_points
            value=skill_points(body)
            require(pending and value==points+1, 'One actual +1SP after each owner B8 required')
            points=value; pending=False; sp.append(dict(received_ms=r['received_ms'],data=r['data'],value=value))
    require(not pending and final_xp>old_xp and base<=final_xp<next_xp, 'Stable positive owner XP and completed level/SP sequence required')
    require(type(q['level']) is int and type(b['skill_points']) is int and type(q['free_points']) is int
            and q['level']==level and b['skill_points']==points and q['free_points']==free
            and xp(q['experience'])==final_xp and xp(q['base_experience'])==base and xp(q['next_experience'])==next_xp,
            'Final level/SP/XP/free fields differ from actual packets')
    return dict(mode=MODE,levels=levels,skill_points=sp,level=level,available_sp=points,
                reached=level==22 and points==5,full_assets_verified=False)


class GrowthBudget:
    """Root reserves once at arm; dispatch revalidates without reserving again.

    Unknown/failed settlement permanently poisons this instance. Its callback
    must independently prove full raw/SSE/assets; this class does not supply it.
    """
    def __init__(self, started_ms, *, map_id='003'):
        self.map_id=growth_map(map_id)
        self.started_ms=clock(started_ms); self.last_ms=self.started_ms
        self.moves=0; self.attacks=0; self.settled=0; self.pending=None
        self.targets=set(); self.poisoned=False; self.reached=False

    def _check(self, now_ms):
        now=clock(now_ms)
        require(not self.poisoned and not self.reached and self.last_ms<=now
                and now-self.started_ms<600000, 'Stopped/expired growth budget')
        self.last_ms=now

    def reserve_move(self, now_ms):
        try:
            self._check(now_ms)
            require(self.pending is None and self.moves<32, 'At most32 total navigation segments; no pending combat')
            self.moves+=1
        except Exception:
            self.poisoned=True; raise

    def reserve_attack(self, before, binding, now_ms):
        try:
            self._check(now_ms)
            require(self.pending is None and self.attacks==self.settled and self.attacks<3, 'At most3 attacks, settled one at a time')
            binding=current_target(before,binding['entity']['key'],binding,map_id=self.map_id)
            p=before['world']['player']; pet=before['world']['pets'].get('0:0')
            require(p['name']=='1707120702' and type(p['type']) is int and p['type']==0
                    and type(p['level']) is int and p['level'] in (20,21)
                    and type(before['world']['skill_points']) is int and before['world']['skill_points']==p['level']-17,
                    'Exact slot2 level/SP before attack')
            require(type(pet) is dict and type(pet.get('resource')) is int and pet['resource']==208
                    and type(pet.get('generation')) is int and pet['generation']>0
                    and pet.get('variant')==0 and pet.get('stats_current') is True,
                    'Current live208 active0 generation required')
            require(p.get('status')!=1 and p['hp']==p['max_hp']>0 and pet['hp']>pet['max_hp']/2,
                    'Owner full HP and active0 above half HP required')
            token=(binding['epoch'],binding['entity']['key'],binding['entry_generation'])
            require(token not in self.targets, 'No retry against a reserved target')
            self.targets.add(token); self.attacks+=1
            self.pending=dict(before=deepcopy(before),binding=deepcopy(binding))
        except Exception:
            self.poisoned=True; raise

    def accept_settlement(self, after, raw_rows, safe_events, *, now_ms, full_assets_check):
        try:
            self._check(now_ms); require(self.pending is not None and callable(full_assets_check), 'Pending attack and full-assets callback required')
            before=self.pending['before']; binding=self.pending['binding']
            require(after['epoch']==before['epoch'] and after['world']['pets']['0:0']['generation']==before['world']['pets']['0:0']['generation'],
                    'Pending owner/pet entry replaced')
            require(integer(after['packet_counts'].get('zone:send:122',0))==integer(before['packet_counts'].get('zone:send:122',0))+1,
                    'Exactly one original7A count required, not a fabricated TX body')
            batch=settlement_batch(after,safe_events,binding=binding,floor=before['last_event_id'],
                initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points'],map_id=self.map_id)
            require(batch is not None and batch['complete'], 'One complete same-target settlement required')
            updates=[e for e in current_events(after,safe_events) if e['id']>before['last_event_id']]
            require(any(e['type']=='player_growth' and 'experience' in e for e in updates)
                    and any(e['type']=='owner_pets' and e.get('opcode')==0xb6 for e in updates)
                    and xp(after['world']['pets']['0:0']['experience'])>xp(before['world']['pets']['0:0']['experience']),
                    'Both owner and active0 actual positive B6 required')
            progression=threshold_proof(before,after,raw_rows,map_id=self.map_id)
            # Receipt fields are not a substitute for this mandatory independent
            # full raw/SSE/pet/owner/economic proof, including health history.
            assets=full_assets_check(deepcopy(before),deepcopy(after),deepcopy(raw_rows),deepcopy(safe_events))
            require(type(assets) is dict, 'Full-assets callback must return its evidence dictionary')
            self.settled+=1; self.pending=None; self.reached=progression['reached']
            return dict(settlement=batch,progression=progression,assets=assets,attacks=self.attacks,settled=self.settled)
        except Exception:
            self.poisoned=True; raise
