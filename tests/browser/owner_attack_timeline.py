"""T1602 exact extraction of the two frozen T1570 pure timeline functions."""
from copy import deepcopy
from member_move_assets import integer,finite
from owner_pet_positive_assets import require,equal
EVENTS={'owner_motion_eligibility','attack_requested','wire_update','combat','entity_state'}
META={'id','type','epoch','bridge_ms'}

def _safe(events,before,after):
    require(type(events)is list,'Safe full events must be a list')
    last=before['last_event_id'];time=before['bridge_ms']
    for e in events:
        require(type(e)is dict and e.get('type')in EVENTS and integer(e.get('id'),1)
                and last<e['id']<=after['last_event_id'] and type(e.get('epoch'))is int
                and e['epoch']==before['epoch'] and finite(e.get('bridge_ms'))
                and time<=e['bridge_ms']<=after['bridge_ms'],'Ordered current safe SSE only')
        last=e['id'];time=e['bridge_ms']
    return {kind:[e for e in events if e['type']==kind] for kind in EVENTS}

def _attack_timeline(before,after,bodies,events,states,by):
    """Infer only the closed successful-publication path of the pinned host.
    Public motion state has no written bit: wire75's adjacent publication must
    be accounted separately, never used as the send-completion publication.
    """
    initial=before['world']['owner_motion_eligibility']['generation']
    require(integer(initial),'Initial owner motion generation')
    target=bodies[0]['target'];monster=deepcopy(before['world']['entities'][target])
    generation=initial;stage=None;previous=None;combat_target=None;proof=[];last_boundary=None
    state_times={e['id']:r['received_ms'] for e,r in zip(by['entity_state'],states)}
    def alive():return type(monster.get('hp'))is int and monster['hp']>0 and monster.get('status')!=1
    def boundary(e,kind):
        nonlocal last_boundary
        require(alive(),'Target not alive at '+kind)
        last_boundary=e['bridge_ms']
        proof.append(dict(kind=kind,actor=bodies[generation-initial-1]['actor'],generation=generation,
                          event_id=e['id'],bridge_ms=e['bridge_ms']))
    for e in events:
        kind=e['type']
        # For a still-current owner context this call emits synchronously after75.
        if previous and previous['type']=='wire_update' and previous['slot']==0:
            require(kind=='owner_motion_eligibility' and e['id']==previous['id']+1,
                    'Missing exact wire75-derived motion publication')
        if kind=='owner_motion_eligibility':
            require(set(e)==META|{'state'} and type(e['state'])is dict,'Safe owner-motion shape')
            s=e['state'];new=s.get('generation')
            require(integer(new) and initial<new<=initial+2 and new in(generation,generation+1),
                    'Exactly two ordered reservations')
            require(equal(s,dict(epoch=before['epoch'],entry_generation=before['entry_generation'],generation=new,
                                kind='attack',confirmed=False,target=None,motion_revision=None)),
                    'Exact attack motion publication')
            wire=previous is not None and previous['type']=='wire_update' and previous['slot']==0 and e['id']==previous['id']+1
            if new==generation+1:
                require(not wire and (generation==initial or stage=='requested'),
                        'Next reservation before previous successful notification')
                generation=new;stage='reserved';boundary(e,'reservation')
            elif wire:
                require(stage in('reserved','sent','requested'),'Unowned wire publication')
                proof.append(dict(kind='wire75_projection',generation=generation,event_id=e['id'],wire_event_id=previous['id']))
            else:
                require(stage=='reserved','Missing/duplicate/reordered send-completion publication')
                boundary(e,'send_completion_publication');stage='sent'
        elif kind=='attack_requested':
            require(generation in(initial+1,initial+2) and stage=='sent','Notification lacks completed send publication')
            body=bodies[generation-initial-1]
            require(set(e)==META|{'target','actor'} and e['target']==target and type(e['actor'])is int
                    and e['actor']==body['actor'],'Exact per-reservation notification')
            boundary(e,'attack_requested');stage='requested';combat_target=target
        elif kind=='combat' and e['target']==target:
            was_alive=alive();monster['hp']=max(0,monster['hp']-e['damage'])
            if was_alive and not alive():
                require(last_boundary is not None and e['received_ms']>last_boundary,
                        'Lethal RX/dispatch boundary ambiguous or regressed')
        elif kind=='entity_state' and e['key']==target:
            was_alive=alive();monster['status']=e['status']
            if e['status']==1:monster['hp']=0;combat_target=None
            if was_alive and not alive():
                require(last_boundary is not None and state_times[e['id']]>last_boundary,
                        'Death RX/dispatch boundary ambiguous or regressed')
        previous=e
    require(not(previous and previous['type']=='wire_update'and previous['slot']==0),
            'Terminal wire75 lacks projection publication')
    require(generation==initial+2 and stage=='requested' and len(by['attack_requested'])==2,
            'Two complete successful notifications required; drain-death omission outside candidate')
    require(equal(after['world']['owner_motion_eligibility'],by['owner_motion_eligibility'][-1]['state']),
            'Final owner motion publication differs')
    require(equal(after['world']['combat']['target'],combat_target),'Combat target differs')
    return proof
