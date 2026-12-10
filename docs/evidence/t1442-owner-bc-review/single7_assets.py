"""T1434 offline candidate: one allocation7/5SP, one self7:1, actual45 end.
No transport or persistence claims. Only comparison copies are normalized.
"""
from copy import deepcopy
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as c
from test_area_stun_live import assets
from test_self_effect_family_live import haste_bc
from dye807_assets import command_writes, heartbeat_progress, heartbeat_count
from skill_allocation import SkillAllocationIntent, allocation_result
from skill_allocation_profiles import profile
from self_evasion_intent import SelfEffect
from skill_cast import skill_alarm
from skill_effects import SelfSkillEffects, skill_effects, reduce_skill_effects
require,equal=c.require,c.equal
EXTRA=(__file__, 'tests/browser/counter_learning_assets.py','tests/browser/dye807_assets.py',
       'tests/browser/test_area_stun_live.py','tests/browser/test_self_effect_family_live.py','docs/tasks/T1433-single7-allocation-self-cast.md')
BEFORE=dict(skill=7,level=0,allocated_sp=0)
AFTER=dict(skill=7,level=1,allocated_sp=5)
PROTECTED=(0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x47,0x49,0x45,0x99,0xbd,0xbc,0x85,0xbe,0x75)


def _single(skills):
    found=[r for r in skills if r['skill']==7]
    require(len(found)==1,'Exactly one learned7 row required');return found[0]


def _owner_bc_repeat(role,body):
    """Complete owner33B only; cannot independently explain any vital change.

    Production Standalone BC03 is14u16 + free_points:u16 + budget:u8.
    It has no pet synergy byte. Reuse the existing complete owner decoder.
    """
    decoded=haste_bc(body)
    require(decoded is not None and equal({k:decoded[k] for k in ('stats','free_points','budget')},
            {k:role[k] for k in ('stats','free_points','budget')}),
            'Owner end BC must exactly repeat all already replayed stats/points/budget')
    return decoded


def _replay(state,rows):
    """Reconstruct one full entry, then every permitted owner/skill delta."""
    require(type(state.get('entry_generation'))is int and state['entry_generation']>0,'Positive current entry generation required')
    selected=c.prefix(state,rows);logical=c.logical_rows(selected)
    bs=[bytes.fromhex(r['data']) for r in logical]
    require(bs,'Complete raw entry required')
    def one(op):
        found=[b for b in bs if b[0]==op];require(len(found)==1,'Unique entry packet '+hex(op));return found[0]
    for op in PROTECTED:
        actual=state['packet_counts'].get('zone:receive:'+str(op),0)
        require(type(actual)is int and equal(actual,sum(b[0]==op for b in bs)),'Protected RX capture/count differs '+hex(op))
    base=c.map_entry(one(0x66),0);role=deepcopy(base['player'])
    role.update(hp=role['stats'][10],max_hp=role['stats'][12])
    if 'mp' in state['world']['player']:role['mp']=role['stats'][11]
    require(role['effects']==[],'Entry must have empty original66 effects')
    initial_role=deepcopy(role);skills=c.skill_list(one(0x4a));initial_skills=deepcopy(skills)
    points=None;initial_points=None;allocated=False;debits=[];alarms=[];events=[];owner_bc=[];seen=False;previous_opcode=None
    fx=SelfSkillEffects(state['epoch'],role['entity_id'],complete=True)
    for row,b in zip(logical,bs):
        op=b[0]
        require(op in c.ENTRY|c.VISIBILITY|{0x47,0xbd,0x99,0x45,0xbc},'Unknown/forbidden transaction or movement RX')
        if op==0x66:seen=True
        elif op==0x46:
            value=c.skill_points(b)
            if initial_points is None:initial_points=value;points=value
            else:
                require(points==8 and value==3,'Only exact5SP debit allowed');points=value
        elif op==0x47:
            require(seen and not allocated and equal(_single(skills),BEFORE),'Only one current allocation7')
            result=allocation_result(b)
            require(equal(result,dict(status=0,success=[AFTER],failure=[])),'Exact successful single7 row required')
            skills=[deepcopy(AFTER) if r['skill']==7 else r for r in skills];allocated=True
        elif op==0xbd:
            require(seen and len(b)==5 and b[:2]==b'\xbd\x03' and b[2] in (10,11),'Only owner vital BD permitted')
            i=b[2];v=int.from_bytes(b[3:],'little');old=role['stats'][i]
            if v<old:
                require(i==11 and old-v==10 and not debits and equal(_single(skills),AFTER),'Unique adjacent10MP cast debit required')
                debits.append(dict(before=old,after=v,received_ms=row['received_ms']))
                role['stats'][11]=v
                if 'mp' in role:role['mp']=v
            else:c.natural(role,b)
        elif op==0xbc:
            require(len(events)==2 and previous_opcode==0x45 and not owner_bc,
                    'Only one owner BC immediately after original7 end45')
            decoded=_owner_bc_repeat(role,b)
            owner_bc.append(dict(received_ms=row['received_ms'],**decoded))
        elif op==0x99:
            alarm=skill_alarm(b)
            require(not alarms and equal({k:alarm[k] for k in ('caster_kind','target_kind','target_id','skill','raw_result')},
                dict(caster_kind=3,target_kind=3,target_id=role['entity_id'],skill=7,raw_result=1)), 'Unique matching successful owner99 required')
            alarms.append(dict(alarm=alarm,received_ms=row['received_ms']))
        elif op==0x45:
            e=skill_effects(b)
            require(equal(e,dict(kind=3,entity=role['entity_id'],action=len(events),effects=[dict(skill=7,effect=5)]))
                    and len(events)<2,'Only unique original45 start then end allowed')
            fx=reduce_skill_effects(fx,e,epoch=state['epoch']);events.append(dict(event=e,received_ms=row['received_ms']))
            role['effects']=[dict(kind=r['skill'],slot=r['effect'])for r in fx.public()['effects']]
        previous_opcode=op
    require(initial_points is not None and len([b for b in bs if b[0]==0x46])==1+int(allocated),'Complete initial46 and unique allocation46 required')
    if allocated:require(initial_points==8 and points==3,'Exact8→3SP required')
    if debits or alarms or events:
        require(len(debits)==len(alarms)==1 and len(events)in(1,2) and equal(_single(skills),AFTER),'Incomplete cast evidence cannot pass assets')
    w=state['world']
    require(equal(role,w['player']) and equal(skills,w['skills']) and equal(points,w['skill_points']),'Full owner/skills replay differs')
    require(equal(fx.public(),w['skill_effects']),'Original45 reducer/public differs')
    # Existing complete-entry validator retains every original static packet.
    # Only already replayed deltas are removed in this comparison copy.
    check=deepcopy(state);check['world']['player']=initial_role;check['world']['skills']=initial_skills
    check['world']['skill_points']=initial_points;check['world']['skill_effects']=SelfSkillEffects(state['epoch'],role['entity_id'],complete=True).public()
    kept=[];first46=None
    for row in selected:
        b=bytes.fromhex(row['data'])
        if b[0] in (0x47,0x45,0x99,0xbd,0xbc):continue
        if b[0]==0x46:
            if first46 is None:first46=row['received_ms']
            if row['received_ms']!=first46:continue
        kept.append(row)
    kb=[bytes.fromhex(r['data']) for r in c.logical_rows(kept)]
    for op in PROTECTED:check['packet_counts']['zone:receive:'+str(op)]=sum(b[0]==op for b in kb)
    proof=c.entry(check,kept)
    return dict(entry=proof,initial_player=initial_role,player=role,initial_skills=initial_skills,
                allocated=allocated,cast=bool(debits),ended=len(events)==2,debits=debits,alarms=alarms,effects=events,
                raw_count=len(selected),owner_end_bc=owner_bc)


def _protect(before,after,*,allocation=False,cross=False):
    """Known changes only; MP/HP/effects have separate exact raw replay."""
    b,a=before['world'],after['world']
    if not cross:
        require(equal(before['entry_generation'],after['entry_generation']) and equal(before['retry'],after['retry']), 'Same-entry generation/retry changed')
        require(equal(before['latest'][0]['generation'],after['latest'][0]['generation']), 'Owner motion generation changed')
    want=deepcopy(b['skills'])
    if allocation:
        require(equal(_single(want),BEFORE) and b['skill_points']==8,'Before allocation exact7/0 and8SP')
        want=[deepcopy(AFTER)if r['skill']==7 else r for r in want]
    require(equal(a['skills'],want) and equal(a['skill_points'],3 if allocation else b['skill_points']),'All old skills/SP preserved')
    require(set(b['pets'])==set(a['pets']),'Six pet keys preserved')
    for key,p in b['pets'].items():
        q=a['pets'][key]
        if cross:require(c.matches_transfer_record(p['record_hex'],q['record_hex']),'Recovery pet raw differs outside96..99')
        else:require(equal(p,q),'Same-entry full pet record changed')
    left,right=deepcopy(b['player']),deepcopy(a['player'])
    for p in(left,right):p['stats'][10:12]=[0,0];p['hp']=0;p['effects']=[];p.pop('mp',None)
    if cross:left.pop('entity_id');right.pop('entity_id')
    require(equal(left,right),'Protected owner identity/cell/budget/nonvitals changed')
    norm=deepcopy(a);norm['player']=deepcopy(b['player']);norm['skills']=deepcopy(b['skills']);norm['skill_points']=b['skill_points'];norm['pets']=deepcopy(b['pets'])
    require(equal(assets(b),assets(norm)),'Protected inventory/timers/44/quests/economy changed')


def _interval(before,after,rows):
    require(equal(before['epoch'],after['epoch']) and 0<c.clock(after['bridge_ms'])-c.clock(before['bridge_ms'])<=180000,'Current bounded transaction interval required')
    return [r for r in c.prefix(after,rows)if r['received_ms']>before['bridge_ms']]


def allocation_proof(before,after,body,rows):
    pre,post=_replay(before,rows),_replay(after,rows);interval=_interval(before,after,rows)
    require(not pre['allocated'] and not pre['cast'] and post['allocated'] and not post['cast'],'Allocation phase mismatch')
    expected=dict(level=0,allocated_sp=0,skill_points=8)
    require(equal(body,dict(epoch=before['epoch'],request_id=body.get('request_id'),skill=7,points=5,expected=expected)),'Exact allocation body required')
    model=SkillAllocationIntent(body['request_id'],7,5,expected,profile(7),sequence=0)
    business=[]
    for n,r in enumerate(c.logical_rows(interval),1):
        b=bytes.fromhex(r['data'])
        if b[0] in(0x46,0x47):business.append(b[0]);model.observe(b,sequence=n)
    require(sorted(business)==[0x46,0x47] and model.public()['status']=='confirmed','Actual allocation46/47 dual proof required')
    receipt=dict(model.public(),epoch=before['epoch'])
    require(equal(after['skill_allocation_operation'],receipt),'Complete actual allocation receipt differs')
    _protect(before,after,allocation=True)
    _write_delta(before,after,72)
    return dict(before=deepcopy(before),after=deepcopy(after),body=deepcopy(body),receipt=receipt,raw=deepcopy(interval))


def cast_proof(before,after,body,rows):
    pre,post=_replay(before,rows),_replay(after,rows);interval=_interval(before,after,rows)
    require(not pre['cast'] and post['cast'] and equal(_single(before['world']['skills']),AFTER),'Single allocated cast phase required')
    p=before['world']['player'];expected=dict(skill=7,level=1,mp=p['stats'][11])
    require(equal(body,dict(epoch=before['epoch'],request_id=body.get('request_id'),expected=expected)),'Exact self7:1 body required')
    model=SelfEffect(body['request_id'],p['entity_id'],0,mp=p['stats'][11],cost=10,effect=5,max_mp=p['stats'][13],skill=7,level=1)
    for n,r in enumerate(c.logical_rows(interval),1):
        b=bytes.fromhex(r['data'])
        if b[0]==0xbd:model.observe_stats({b[2]:int.from_bytes(b[3:],'little')},n)
        elif b[0]==0x99:model.observe_alarm(skill_alarm(b),n)
        elif b[0]==0x45:model.observe_effect(skill_effects(b),n)
    actual=after['world']['skill_operation'];started=c.clock(actual.get('started_ms'))
    require(before['bridge_ms']<=started<=after['bridge_ms'],'Cast receipt start outside observed interval')
    receipt=dict(model.public(),epoch=before['epoch'],started_ms=started)
    require(receipt['status']=='confirmed' and set(actual)==set(receipt) and equal({k:v for k,v in actual.items()if k!='started_ms'},model.public()|{'epoch':before['epoch']}),'Complete actual cast receipt differs')
    _protect(before,after);_write_delta(before,after,152)
    return dict(before=deepcopy(before),after=deepcopy(after),body=deepcopy(body),receipt=receipt,raw=deepcopy(interval))


def _write_delta(before,after,op):
    wanted=command_writes(before);wanted['zone:send:'+str(op)]=wanted.get('zone:send:'+str(op),0)+1
    require(equal(wanted,command_writes(after)),'Exactly one current transaction write required')
    heartbeat_progress(before,after,limit=7)


class SingleSevenAssets:
    def __init__(self,fresh,rows):
        self.initial=deepcopy(fresh);self.previous=deepcopy(fresh);self.allocation=None;self.cast=None
        self.requests=[];self.recovery_epoch=None
        self.fresh=_replay(fresh,rows)
        require(not self.fresh['allocated'] and not self.fresh['cast'] and equal(_single(fresh['world']['skills']),BEFORE)
                and equal(fresh['world']['skill_points'],8),'Fresh must be learned7lv0/0,8SP; no preexisting action')
        require(equal(command_writes(fresh),{'zone:send:100':1,'zone:send:105':1}),'Fresh no business writes')
        heartbeat_count(fresh,7)

    def observe(self,state,rows,requests=()):
        require(0<=c.clock(state['bridge_ms'])-c.clock(self.initial['bridge_ms'])<=180000
                and state['bridge_ms']>=self.previous['bridge_ms'],'Bounded monotonic180s observation required')
        proofs={}
        for name,fn in(('allocation',allocation_proof),('cast',cast_proof)):
            value=getattr(self,name)
            if value is not None:
                rebuilt=fn(value['before'],value['after'],value['body'],rows)
                require(c.raw_equal(value,rebuilt),'Stored '+name+' proof differs');proofs[name]=rebuilt
                require(value['before']['epoch']==self.initial['epoch'] and value['before']['bridge_ms']>=self.initial['bridge_ms']
                        and value['after']['bridge_ms']<=state['bridge_ms'],'Action outside current initial stage')
        if self.allocation and state['epoch']==self.initial['epoch']:
            require(equal(state['skill_allocation_operation'],self.allocation['receipt']), 'Current allocation receipt changed')
        if self.cast and state['epoch']==self.initial['epoch']:
            require(c.raw_equal(state['world']['skill_operation'],self.cast['receipt']), 'Current cast receipt changed')
        if self.cast:require(self.allocation is not None and self.cast['before']['bridge_ms']>=self.allocation['after']['bridge_ms'],'Allocation must precede cast')
        cross=state['epoch']!=self.initial['epoch'];now=_replay(state,rows)
        if cross:
            require(type(state['epoch'])is int and state['epoch']>self.initial['epoch'] and self.cast is not None,'Only completed cast recovery')
            require(self.recovery_epoch in(None,state['epoch']),'Only one recovery entry')
            first=min(r['received_ms'] for r in c.prefix(state,rows))
            tail=deepcopy(self.cast['after']);tail['bridge_ms']=first
            # All captured old-entry packets before new entry, including lateBD.
            old=c.prefix(tail,rows);logical=c.logical_rows(old)
            role=deepcopy(tail['world']['player']);fx=SelfSkillEffects(tail['epoch'],role['entity_id'],active=((5,7),),complete=True)
            cast_time=self.cast['after']['bridge_ms']
            # Reconstruct a full old endpoint from the last checked cast snapshot.
            if self.cast['after']['world']['skill_effects']['effects']==[]:
                fx=SelfSkillEffects(tail['epoch'],role['entity_id'],known_absent=(5,),complete=True)
            for r in logical:
                if r['received_ms']<=cast_time:continue
                b=bytes.fromhex(r['data'])
                require(b[0] in c.VISIBILITY|{0xbd,0x45,0xbc},'Unattributed old recovery tail packet')
                if b[0]==0xbd:c.natural(role,b)
                elif b[0]==0xbc:_owner_bc_repeat(role,b)
                elif b[0]==0x45:
                    e=skill_effects(b);require(equal(e,dict(kind=3,entity=role['entity_id'],action=1,effects=[dict(skill=7,effect=5)])),'Exact old end45 required')
                    fx=reduce_skill_effects(fx,e,epoch=tail['epoch']);role['effects']=[]
            tail['world']['player']=role;tail['world']['skill_effects']=fx.public()
            for op in PROTECTED:tail['packet_counts']['zone:receive:'+str(op)]=sum(bytes.fromhex(r['data'])[0]==op for r in logical)
            oldproof=_replay(tail,rows);require(oldproof['ended'],'Actual old45 end required before recovery')
            require(not now['allocated'] and not now['cast'],'Recovery cannot replace/replay business ACK')
            before_role=deepcopy(role);new_role=deepcopy(now['initial_player']);before_role.pop('entity_id');new_role.pop('entity_id')
            require(equal(before_role,new_role),'Recovery66 differs from fully replayed old tail')
            _protect(tail,state,cross=True)
            wanted={'zone:send:100':1,'zone:send:105':1}
        else:
            require(equal(now['allocated'],self.allocation is not None) and equal(now['cast'],self.cast is not None),'Raw action lacks assigned proof')
            _protect(self.initial,state,allocation=self.allocation is not None)
            wanted={'zone:send:100':1,'zone:send:105':1}
            if self.allocation:wanted['zone:send:72']=1
            if self.cast:wanted['zone:send:152']=1
        require(equal(command_writes(state),wanted),'Unapproved write/retry')
        heartbeat_progress(self.previous,state,limit=7,reset=state['epoch']!=self.previous['epoch'])
        req=list(requests);require(c.raw_equal(req[:len(self.requests)],self.requests),'Request history regressed')
        allowed={'/api/login':1,'/api/characters/select':1,'/api/skills/allocate':int(self.allocation is not None),
                 '/api/skill/self-effect':int(self.cast is not None),'/api/resync':int(cross)}
        for path,limit in allowed.items():require(sum(r.get('path')==path for r in req)<=limit,'Repeated/unproven request '+path)
        require(all(r.get('path')in allowed for r in req),'Unapproved HTTP action')
        for name,path in(('allocation','/api/skills/allocate'),('cast','/api/skill/self-effect')):
            for r in req:
                if r.get('path')==path:require(equal(r['body'],proofs[name]['body']),'Actual request differs from assigned proof')
        self.previous=deepcopy(state);self.requests=deepcopy(req)
        if cross:self.recovery_epoch=state['epoch']
        return dict(epoch=state['epoch'],full_assets=True,entry=now,allocation=self.allocation is not None,
                    cast=self.cast is not None,effect_ended=oldproof['ended'] if cross else now['ended'],
                    recovered=cross,heartbeat_count=heartbeat_count(state,7),persistence_observed=False)
