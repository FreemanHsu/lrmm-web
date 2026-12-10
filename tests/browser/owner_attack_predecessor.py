"""T1599 pure post-attack position candidate. Root binds original evidence/source.
No sender, root wrapper import, fake snapshot, arrival or persistence claim.
attack_assets dependency is the frozen T1570 pure library, never an execution shell.
"""
from copy import deepcopy
from collections import Counter
from owner_attack_timeline import _safe,_attack_timeline,EVENTS,META
from member_move_assets import motions,integer,finite
from counter_learning_assets import prefix
from owner_pet_positive_assets import g,require,equal
from test_pet_target_live import full_assets,preparation_lifecycle,_rows
from npc300_recall_preparation import owner_packets
from player_growth import player_growth_notice
from protocol import decode_update
from entry import entity_motion,map_entry
from dye807_assets import command_writes


def attack_predecessor(before,last,bodies,replies,rows,events,*,end_ms):
    """Finite two sent attacks, raw automatic motion and verified end assets.
    No two-hit condition. All historical combat remains in original last.
    Only this exact post-combat one known monster78 tail is admitted.
    """
    g.scope(before);g.scope(last)
    require(all(equal(before[k],last[k])for k in('epoch','entry_generation','retry')),'Same original context')
    require(finite(end_ms)and before['bridge_ms']<last['bridge_ms']<=end_ms<=before['bridge_ms']+180000,'Bounded original interval')
    require(type(bodies)is list and len(bodies)==2 and [b.get('actor')for b in bodies]==[3,0],'Closed owner plus pet0 pair')
    require(set(bodies[0])=={'epoch','target','actor','expected_target'} and set(bodies[1])=={'epoch','target','actor','expected_target','generation'},'Exact existing attack request shapes')
    require(all(type(b['actor'])is int and type(b['epoch'])is int for b in bodies),'True integer attack identity')
    pet=before['world']['pets']['0:0'];require(integer(bodies[1]['generation']) and bodies[1]['generation']==pet['generation'] and pet['stats'][10]>0,'Actual selected live pet generation')
    require(before.get('delay_ms')==last.get('delay_ms')==0,'No artificial delay')
    known=[(c,v['item'])for c,rs in before['world']['inventory'].items()for v in rs.values()if(c,v['item'])in g.EXISTING_TIMERS]
    require(len(known)==9 and set(known)==g.EXISTING_TIMERS,'Exact nine inherited inventory timers')
    for b in bodies:
        require(b['epoch']==before['epoch']and b['target']==bodies[0]['target'],'Same actual attack target')
        target=before['world']['entities'][b['target']]
        require(equal(b['expected_target'],dict(resource=target['resource'],entry_generation=target['entry_generation'])),'Current original target identity')
    require(equal(replies,[{'sent':True},{'sent':True}]),'Two actual sent replies; no reconstructed HTTP result')
    preparation_lifecycle(before,rows)
    prior=prefix(before,rows);selected=prefix(last,rows)
    require(equal(selected[:len(prior)],prior),'Original before prefix')
    require(all(r['epoch']==last['epoch']and finite(r['received_ms'])and r['received_ms']<=end_ms for r in rows),'Complete current original prefix/close bound')
    rr=selected[len(prior):];require(all(r['received_ms']>before['bridge_ms']for r in rr),'Unambiguous before boundary')
    require(set(r['data'][:2]for r in rr)<={'6a','6c','6d','6e','70','75','76','77','78','7b','b6','bd'},'Closed actual907 observed opcode range')
    require(command_writes(before)=={'zone:send:100':1,'zone:send:105':1}and command_writes(last)==dict(command_writes(before),**{'zone:send:122':2}),'Exactly two7A, no manual72 or later command')
    by=_safe(events,before,last);states=[r for r in rr if r['data'].startswith('6e')]
    timeline=_attack_timeline(before,last,bodies,events,states,by)
    latest=deepcopy(motions(before));latest[0].update(position_valid=False,position_requires_resync=True)
    updates=[]
    for row in rr:
        if row['data'][:2]not in('75','76'):continue
        u=decode_update(bytes.fromhex(row['data']));require(u is not None and u['slot']in(0,1),'Only actual pair automatic motion')
        slot=u['slot'];old=latest[slot]
        require(integer(old['generation'])and integer(old.get('motion_revision',0)),'True motion generations')
        require(u['cell']==old['target'],'Actual new start equals preceding wire target; not cached cell')
        if slot==0:u['budget']=before['world']['player']['budget']
        u.update(generation=old['generation'],motion_revision=old.get('motion_revision',0)+1,position_valid=False if slot==0 else u['cell']==u['target'],position_requires_resync=slot==0,received_ms=row['received_ms'],delay_ms=0)
        if slot:u['position_source']='wire_76'
        latest[slot]=u;updates.append(dict(raw=deepcopy(row),projection=deepcopy(u)))
    require([u['projection']['slot']for u in updates]==[0,1,0],'Finite actual two owner75 and one pet76')
    require(equal(latest,motions(last)),'All four latest projections, including unselected pets')
    require(len(by['wire_update'])==len(updates),'Complete safe wire publications')
    for e,u in zip(by['wire_update'],updates):
        require(e['bridge_ms']>=u['raw']['received_ms']and equal({k:v for k,v in e.items()if k not in META},u['projection']),'Raw/SSE exact automatic motion')
    require(equal(last['world']['owner_motion_eligibility'],by['owner_motion_eligibility'][-1]['state']),'Final attack provenance unchanged')
    require(last['world']['owner_motion_eligibility']['kind']=='attack'and last['world']['owner_motion_eligibility']['confirmed']is False,'Never party72/local arrival authority')
    owner=deepcopy(before['world']['player']);xp=[]
    for row in rr:
        b=bytes.fromhex(row['data'])
        if b[0]in(0xbc,0xbd)and b[1]==3:owner=owner_packets(owner,[row],[])
        elif b[0]==0xb6:
            require(len(b)==10 and b[1]in(0,1,2,3),'Exact actor B6')
            actor=b[1];old=before['world']['player']if actor==3 else before['world']['pets']['0:'+str(actor)]
            value=int.from_bytes(b[2:],'little');require(value>=int(old['experience']),'No XP rollback in original interval')
            if actor==3:owner.update(player_growth_notice(b))
            xp.append(dict(actor=actor,before=old['experience'],after=str(value),raw=deepcopy(row)))
    life=preparation_lifecycle(last,rows)
    expected=full_assets(before['world']);actual=full_assets(last['world'])
    expected.update(player=owner,pets=_rows(life.snapshot()['records']));actual.update(player=deepcopy(last['world']['player']),pets=deepcopy(last['world']['pets']))
    require(equal(expected,actual),'Full self-assets including XP/GP/SP/skills/44/quests/inventory/timers')
    require(last['pending']is None and last['world']['combat']['target']is None,'No pending command or live combat target')
    require(type(last['world']['combat']['events'])is list and last['world']['combat']['events'],'Preserve actual nonempty historical combat')
    tail=rows[len(selected):]
    require(len(tail)==1 and last['bridge_ms']<tail[0]['received_ms']<=end_ms,'Exact actual one-row post-combat tail')
    raw=bytes.fromhex(tail[0]['data']);require(len(raw)==12 and raw[0]==0x78 and int.from_bytes(raw[1:3],'little')>>13==4,'Only exact remote monster78 tail')
    remote=entity_motion(raw);entity=last['world']['entities'].get(remote['key'])
    require(type(entity)is dict and type(entity.get('kind'))is int and entity['kind']==4 and integer(entity.get('entry_generation'),1),'Known current remote monster')
    return dict(kind='automatic_attack75',epoch=last['epoch'],entry_generation=last['entry_generation'],target=deepcopy(latest[0]['target']),cached_cell=deepcopy(last['world']['player']['cell']),last_wire_cell=deepcopy(latest[0]['cell']),timeline=timeline,updates=updates,xp=xp,
        full_assets=deepcopy(actual),tail=dict(raw=deepcopy(tail),remote_motion=remote,owner=deepcopy(owner),pets=_rows(life.snapshot()['records']),complete_public_snapshot_after_tail=False),
        combat_history=deepcopy(last['world']['combat']),server_arrival_verified=False,new66_position_verified=False,persistence_verified=False,all_receive_payloads_captured=False)


def check_new66_owner(proof,raw66,received_ms):
    """Only proposed new66 owner equality. Root still owes complete new entry,
    pet/timer/raw bridge, actual clock/auth/source and missing-RX scope gates.
    """
    require(proof['kind']=='automatic_attack75','Distinct evidence family')
    entry=map_entry(raw66,received_ms);owner=entry['player']
    require(entry['map']==proof['full_assets']['map'],'Same original map')
    expected=deepcopy(proof['tail']['owner']);expected['entity_id']=owner['entity_id'];expected['cell']=deepcopy(proof['target'])
    for key,index in [('hp',10),('mp',11),('max_hp',12),('max_mp',13)]:
        if key in expected:
            require(expected[key]==expected['stats'][index],'Old vital mirror')
            if key not in owner:expected.pop(key)
    require(equal(expected,owner),'Real new66 must equal exact original owner plus candidate target/new entity; no XP/MP tolerance')
    return dict(owner_position_reentry_verified=True,target=deepcopy(proof['target']),full_assets_verified=False,persistence_verified=False)
