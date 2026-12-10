"""Reviewed member movement assets: one explicit all-four73/74 batch; no sender/auth/arrival claim.
Root must first verify the historical completed bridge and safe <=4-step plan.
"""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import math,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import owner_pet_positive_assets as base
from counter_learning_assets import prefix
from dye807_assets import command_writes,heartbeat_progress
from test_pet_target_live import preparation_lifecycle,full_assets,_rows
from npc300_recall_preparation import owner_packets
from test_self_effect_family_live import owner_pet_positive_http_budget
from protocol import decode_update
from subset_move_plan import build_subset_move_plan
require,equal,g=base.require,base.equal,base.g
PATH='/api/move-members'
EVENTS={'request','wire_update','members_move_sent'}
EXTRA=('tests/browser/member_move_assets.py',*base.EXTRA,'gateway/protocol.py','gateway/subset_move_plan.py','gateway/selected_move_plan.py','gateway/owner_move_plan.py')
def integer(v,lo=0):return type(v)is int and lo<=v<=2**53-1
def finite(v):return type(v)in(int,float) and math.isfinite(v) and v>=0
def motions(s):
    values=s['latest'];require(type(values)is list and len(values)==4,'Four current motions')
    require(all(type(v)is dict and integer(v.get('slot')) for v in values),'Motion slots')
    result={v['slot']:v for v in values};require(set(result)=={0,1,2,3},'Unique full motion roster');return result

def move_proof(before,after,body,reply,rows,events):
    """events: SAFE full SSE request/wire_update/members_move_sent only, in order.
    Root selects exact current interval from its bounded journal, no snapshots,
    authentication payloads, other event types or private fields are accepted.
    """
    require(all(equal(before[k],after[k])for k in('epoch','entry_generation','retry')),'Same entry move only')
    require(g.clock(before)<g.clock(after)<=g.clock(before)+180000,'Bounded move interval')
    require(type(body)is dict and set(body)=={'epoch','actors'} and integer(body['epoch'],1) and body['epoch']==before['epoch'],'Exact move-members body')
    old,new=motions(before),motions(after)
    records={k:{'generation':p['generation'],'projection':{'view':deepcopy(p)}} for k,p in before['world']['pets'].items()}
    plan=build_subset_move_plan(records,old,body['actors'])
    require([v['slot']for v in plan.public()['actors']]==[0,1,2,3],'Only explicit all-four, once')
    require(all(v['target']!=old[v['slot']]['target'] for v in body['actors']),'Every target must change; no missing-ACK inference')
    require(type(reply)is dict and set(reply)=={'request_id','epoch','written_slots','waiting_slots','atomic'}
            and integer(reply['request_id'],1) and type(reply['epoch'])is int and reply['epoch']==before['epoch']
            and reply['atomic']is False and equal(reply['written_slots'],[0,1,2,3])
            and type(reply['waiting_slots'])is list and all(integer(i)and i in range(4)for i in reply['waiting_slots'])
            and reply['waiting_slots']==sorted(set(reply['waiting_slots'])),'Complete non-atomic HTTP reply')
    require(type(events)is list and events,'Actual safe SSE events required');last_id=before['last_event_id'];last_time=before['bridge_ms']
    for e in events:
        require(type(e)is dict and e.get('type')in EVENTS and integer(e.get('id'),1) and last_id<e['id']<=after['last_event_id']
                and type(e.get('epoch'))is int and e['epoch']==before['epoch'] and finite(e.get('bridge_ms'))
                and last_time<=e['bridge_ms']<=after['bridge_ms'],'Ordered current safe events')
        last_id=e['id'];last_time=e['bridge_ms']
    requests=[e for e in events if e['type']=='request'];sent=[e for e in events if e['type']=='members_move_sent'];wire=[e for e in events if e['type']=='wire_update']
    require(len(requests)==len(sent)==1 and len(wire)==4,'One request/sent and four actual wire updates')
    request=requests[0];rid=reply['request_id']
    require(set(request)=={'id','type','epoch','bridge_ms','source','slots','targets'} and request['id']==rid
            and request['source']=='selected_members' and equal(request['slots'],[0,1,2,3])
            and equal(request['targets'],[a['target']for a in body['actors']]),'Exact dispatched request event')
    require(set(sent[0])=={'id','type','epoch','bridge_ms','request_id','attempted_slots','written_slots','atomic'}
            and type(sent[0]['request_id'])is int and sent[0]['request_id']==rid and sent[0]['id']>rid
            and equal(sent[0]['attempted_slots'],[0,1,2,3]) and equal(sent[0]['written_slots'],[0,1,2,3])
            and sent[0]['atomic']is False,'Complete original write event')
    selected=prefix(after,rows);interval=[r for r in selected if r['received_ms']>before['bridge_ms']]
    updates=[r for r in interval if int(r['data'][:2],16)in(0x75,0x76)]
    require(len(updates)==4 and all(r['received_ms']>=request['bridge_ms'] for r in updates),'Four post-request original updates')
    require(before.get('delay_ms')==after.get('delay_ms')==0,'No artificial response delay')
    seen=set()
    for row in updates:
        decoded=decode_update(bytes.fromhex(row['data']));require(decoded is not None,'Malformed75/76')
        slot=decoded['slot'];require(slot not in seen and slot in range(4),'Unique own movement slot');seen.add(slot)
        actor=body['actors'][slot];previous=old[slot]
        require(decoded['target']==actor['target'] and decoded['cell']==previous['cell'],'Exact requested target/current start; no unexplained extra motion')
        require(previous['cell']==previous['target'] and previous.get('position_valid')is True and not previous.get('position_requires_resync'),'Stationary initial authority')
        expected=deepcopy(decoded)
        if slot==0:expected['budget']=before['world']['player']['budget']
        # budget0 in a successful movement76 is retained by product. This narrow
        # acceptance demands positive observed budget; otherwise stop, no retry.
        require(integer(expected['budget'],1) and expected['budget']<=(31 if slot else 32),'Positive actual movement budget required')
        require(integer(previous.get('generation')) and previous['generation']==actor['generation'],'Current generation')
        revision=previous.get('motion_revision',0);require(integer(revision),'True revision')
        expected.update(generation=actor['generation'],motion_revision=revision+1,position_valid=(slot==0 or decoded['cell']==decoded['target']),position_requires_resync=False,
                        received_ms=row['received_ms'],delay_ms=0,request_id=rid,rtt_ms=row['received_ms']-request['bridge_ms'])
        if slot:expected['position_source']='wire_76'
        require(equal(new[slot],expected),'Exact real75/76 latest projection; no blanket motion normalization')
        matching=[e for e in wire if e.get('slot')==slot]
        require(len(matching)==1,'Unique wire SSE slot');event=matching[0]
        require(event['id']>rid and event['bridge_ms']>=row['received_ms']
                and equal({k:v for k,v in event.items()if k not in('id','type','epoch','bridge_ms')},expected),'Wire event/raw/current projection mismatch')
    prior=before['world']['owner_motion_eligibility'];require(prior['kind']=='entry' and prior['confirmed']is False and integer(prior['generation']),'Only first entry motion')
    owner_proof=dict(epoch=before['epoch'],entry_generation=before['entry_generation'],generation=prior['generation']+1,kind='move',confirmed=True,target=deepcopy(body['actors'][0]['target']),motion_revision=new[0]['motion_revision'])
    require(equal(after['world']['owner_motion_eligibility'],owner_proof),'Exact original owner motion provenance')
    require(after['pending']is None,'All movement acknowledgements required')
    return dict(before=deepcopy(before),after=deepcopy(after),body=deepcopy(body),reply=deepcopy(reply),events=deepcopy(events),raw=deepcopy(updates),transport_confirmed=True,server_arrival_verified=False)

class MemberMoveAssets:
    """Root calls observe(before,...) BEFORE write; assign validated .move after.
    In-flight candidate snapshots stay in root report, never claimed verified.
    """
    move_proof=staticmethod(move_proof)
    tail_proof=base.OwnerPetPositiveAssets.tail_proof
    def __init__(self,fresh,rows):
        self.initial=deepcopy(fresh);self.previous=deepcopy(fresh);self.move=None;self._sealed=None;self._requests=None;self._verified=[]
        self.entry=g.entry_proof(fresh,rows);self._initial_prefix=deepcopy(prefix(fresh,rows));self._prefix=deepcopy(self._initial_prefix)
        self._scope(fresh)
        known=[(c,v['item'])for c,rs in fresh['world']['inventory'].items()for v in rs.values()if(c,v['item'])in g.EXISTING_TIMERS]
        require(len(known)==9 and set(known)==g.EXISTING_TIMERS,'Nine current inventory timers')
    def _scope(self,s):
        g.scope(s);require(all(equal(s[k],self.initial[k])for k in('epoch','entry_generation','retry')),'No cross-entry in movement guard')
        require(g.clock(self.initial)<=g.clock(s)<=g.clock(self.initial)+180000,'180s guard')
        require([s['world']['pets'].get('0:'+str(i),{}).get('resource')for i in range(3)]==[543,2035,2034],'Same three active identities')
        require(all(p['stats_current']is True for p in s['world']['pets'].values()),'Eight current projections')
        for key in set(self.initial['world'])|set(s['world']):
            if key.endswith(('_operation','_previous')) or key in('combat','skill_effects'):
                require(equal(s['world'].get(key),self.initial['world'].get(key)),'Unowned operation/combat/effect changed')
    def _assets(self,s,rows,move):
        selected=prefix(s,rows);require(equal(selected[:len(self._initial_prefix)],self._initial_prefix),'Original prefix replaced')
        interval=selected[len(self._initial_prefix):]
        require(all(r['received_ms']>self.initial['bridge_ms'] for r in interval),'Ambiguous initial clock cutoff')
        require(all(r['epoch']==s['epoch']for r in rows if self.initial['bridge_ms']<r['received_ms']<=s['bridge_ms']),'Foreign current interval')
        life=preparation_lifecycle(self.initial,rows);owner=deepcopy(self.initial['world']['player']);natural=[];used=[]
        for row in interval:
            b=bytes.fromhex(row['data'])
            if b[0]in(0xbc,0xbd):
                require(len(b)>1 and b[1]<=3,'Unknown stat actor')
                if b[1]==3:owner=owner_packets(owner,[row],natural)
                else:natural.append(base._pet_update(life,row))
            elif b[0]in(0x75,0x76):
                require(move is not None and any(equal(row,r)for r in move['raw']),'Unowned movement');used.append(row)
            else:require(b[0]in(base.REMOTE-{0x76}),'Unknown business/lifecycle/asset packet')
        require(equal(used,[]if move is None else move['raw']),'All movement raw exactly once')
        current=_rows(life.snapshot()['records'])
        require(not life.snapshot()['retired'] and equal(current,s['world']['pets']) and life.snapshot()['revision']==s['world']['pet_roster_revision'],'Complete eight-pet replay')
        a=full_assets(self.initial['world']);b=full_assets(s['world']);a['player']=owner;b['player']=deepcopy(s['world']['player']);a['pets']=current;b['pets']=deepcopy(s['world']['pets'])
        require(equal(a,b),'Full assets differ; no motion/HPMP mask')
        expected_motion=self.initial if move is None else move['after']
        require(equal(s['latest'],expected_motion['latest']) and equal(s['world']['owner_motion_eligibility'],expected_motion['world']['owner_motion_eligibility']),'Unproved latest/owner motion')
        writes={'zone:send:100':1,'zone:send:105':1}
        if move is not None:writes.update({'zone:send:115':1,'zone:send:116':3})
        require(command_writes(s)==writes,'Exact one73/three74 or zero business')
        heartbeat_progress(self.initial,s,limit=7)
        counts=Counter(int(r['data'][:2],16)for r in interval)
        for key in set(self.initial['packet_counts'])|set(s['packet_counts']):
            if not key.startswith('zone:receive:'):continue
            op=key.split(':')[-1];require(op.isascii()and op.isdecimal()and str(int(op))==op and 0<=int(op)<=255,'Known RX counter')
            old=self.initial['packet_counts'].get(key,0);new=s['packet_counts'].get(key,0)
            require(type(old)is int and type(new)is int and 0<=old<=new<=4294967295 and new-old==counts[int(op)],'Original RX counts')
        require(all('zone:receive:'+str(op)in s['packet_counts']for op in counts),'Missing RX counter')
        return selected,natural
    def observe(self,s,rows,requests=()):
        self._scope(s);require(g.clock(self.previous)<=g.clock(s),'Snapshot regression')
        require(type(requests)is list and len(requests)==2+int(self.move is not None),'Exact owned request count')
        owner_pet_positive_http_budget(requests[:2])
        if self._requests is None:require(equal(s,self.initial),'First observe is actual fresh')
        else:require(equal(requests[:len(self._requests)],self._requests),'HTTP prefix mutation')
        move=self.move
        if move is not None:
            require(type(move)is dict and any(equal(move.get('before'),v)for v in self._verified),'Before must be a previously verified full snapshot')
            require(equal(move,move_proof(move['before'],move['after'],move['body'],move['reply'],rows,move['events'])),'Stored motion proof must reproduce')
            require(g.clock(move['after'])<=g.clock(s) and (self._sealed is None or equal(move,self._sealed)),'Move proof replacement/future')
            self._scope(move['before']);self._scope(move['after']);self._assets(move['before'],rows,None);self._assets(move['after'],rows,move)
            req=requests[2];require(req['path']==PATH and type(req.get('http_status'))is int and req['http_status']==200 and equal(req['body'],move['body']),'Actual successful HTTP body')
        else:require(self._sealed is None,'Move proof removed')
        selected,natural=self._assets(s,rows,move)
        require(equal(selected[:len(self._prefix)],self._prefix) and all(r['received_ms']>self.previous['bridge_ms']for r in selected[len(self._prefix):]),'Strict original later prefix')
        heartbeat_progress(self.previous,s,limit=7)
        self.previous=deepcopy(s);self._prefix=deepcopy(selected);self._requests=deepcopy(requests);self._sealed=deepcopy(move);self._verified.append(deepcopy(s))
        return dict(epoch=s['epoch'],full_assets_verified=True,entry=deepcopy(self.entry),natural=natural,move_confirmed=move is not None,server_arrival_verified=False,persistence_verified=False)
