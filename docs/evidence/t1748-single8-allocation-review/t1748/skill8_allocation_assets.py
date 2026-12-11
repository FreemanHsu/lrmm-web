"""T1748 disabled pure single8 allocation guard. No sender/auth/UI/recovery.
Only root may enable after future actual22/SP>=5 and full fresh entry/bridge.
"""
from copy import deepcopy
from pathlib import Path
from collections import Counter
import sys,uuid
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as c
import slot2_exit_assets as entry_assets
from single7_assets import _protect, _owner_bc_repeat
from dye807_assets import command_writes,heartbeat_progress,heartbeat_count
from skill_allocation import SkillAllocationIntent,allocation_result
from skill_allocation_profiles import profile
from fireball_profiles import profile as fireball_profile
ROOT_REVIEWED=False
PATH='/api/skills/allocate'
BEFORE=dict(skill=8,level=0,allocated_sp=0)
AFTER=dict(skill=8,level=1,allocated_sp=5)
require,equal=c.require,c.raw_equal
EXTRA=(__file__,'tests/browser/counter_learning_assets.py','tests/browser/slot2_exit_assets.py',
       'tests/browser/single7_assets.py','tests/browser/dye807_assets.py',
       'gateway/skill_allocation.py','gateway/skill_allocation_profiles.py','gateway/fireball_profiles.py')

def single(skills):
    require(type(skills)is list and len(skills)==6 and all(type(r)is dict and set(r)=={'skill','level','allocated_sp'}
        and all(type(v)is int for v in r.values())for r in skills),'Complete six true-integer skills')
    require({r['skill']for r in skills}=={1,2,3,4,7,8},'Exact existing six skill identities')
    return next(r for r in skills if r['skill']==8)

def replay(state,rows):
    """Complete current entry + only exact single8 allocation/natural owner deltas.
    No partial world substitution: all normalized fields are first raw-proved.
    """
    selected=c.prefix(state,rows);logical=c.logical_rows(selected)
    bs=[bytes.fromhex(r['data'])for r in logical]
    require(bs,'Original complete entry required')
    counts=Counter(b[0]for b in bs)
    actual={}
    for k,v in state['packet_counts'].items():
        if k.startswith('zone:receive:'):
            op=k.removeprefix('zone:receive:')
            require(op.isdecimal() and str(int(op))==op and 0<=int(op)<=255 and type(v)is int and v>=0,'Exact RX count types')
            actual[int(op)]=v
    require(all(actual.get(op,0)==counts.get(op,0)for op in (set(actual)|set(counts))-{0x65,0xce}),'Every captured asset RX needs its actual body')
    # Original65/auth and CE are metadata-only in the existing capture.
    # The caller freezes their exact initial counts; no payload is synthesized.
    require(not counts.get(0x65) and counts.get(0xce,0)<=actual.get(0xce,0)<=1 and actual.get(0x65,0)<=1,'Bounded original entry metadata')
    def one(op):
        found=[b for b in bs if b[0]==op];require(len(found)==1,'Unique original entry '+hex(op));return found[0]
    role=deepcopy(c.map_entry(one(0x66),0)['player']);role.update(hp=role['stats'][10],max_hp=role['stats'][12])
    if 'mp'in state['world']['player']:role['mp']=role['stats'][11]
    initial_role=deepcopy(role);skills=c.skill_list(one(0x4a));single(skills);initial_skills=deepcopy(skills)
    points=None;initial_points=None;allocated=False;balance=False;projections=[];seen=False;removed=[]
    for row,b in zip(logical,bs):
        op=b[0]
        require(op in c.ENTRY|c.VISIBILITY|{0x78,0xbd,0xbc,0x47},'Unknown, combat, learning, movement or economic RX')
        if op==0x66:seen=True
        elif op==0x46:
            value=c.skill_points(b)
            if initial_points is None:points=initial_points=value
            else:
                require(seen and not balance and initial_points>=5 and value==initial_points-5,'Unique exact5SP raw debit')
                balance=True;points=value;removed.append((row['data'],row['received_ms']))
                projections.append(dict(raw=deepcopy(row),skills=deepcopy(skills),skill_points=points))
        elif op==0x47:
            require(seen and not allocated and equal(single(skills),BEFORE),'Only one current8/0 allocation')
            result=allocation_result(b)
            require(equal(result,dict(status=0,success=[AFTER],failure=[])),'Unknown/refused/wrong allocation result; stop without retry')
            skills=[deepcopy(AFTER)if r['skill']==8 else r for r in skills];allocated=True
            removed.append((row['data'],row['received_ms']));projections.append(dict(raw=deepcopy(row),skills=deepcopy(skills),skill_points=points))
        elif op==0xbd:
            require(seen,'BD before original66');c.natural(role,b);removed.append((row['data'],row['received_ms']))
        elif op==0xbc:
            require(seen,'BC before original66');_owner_bc_repeat(role,b);removed.append((row['data'],row['received_ms']))
    require(initial_points is not None and equal(role,state['world']['player']) and equal(skills,state['world']['skills'])
        and equal(points,state['world']['skill_points']),'Complete owner/skills/SP raw projection mismatch')
    # Only proved allocation and natural/repeat deltas are removed in this copy.
    kept=[r for r in selected if (r['data'],r['received_ms'])not in removed]
    normalized=deepcopy(state);normalized['world'].update(player=initial_role,skills=initial_skills,skill_points=initial_points)
    normalized['skill_allocation_operation']=None
    kept_counts=Counter(bytes.fromhex(r['data'])[0]for r in c.logical_rows(kept))
    for op in set(actual)|set(counts):normalized['packet_counts']['zone:receive:'+str(op)]=kept_counts.get(op,0)
    complete=entry_assets.entry(normalized,kept,map_id='023')
    return dict(entry=complete,initial_skills=initial_skills,initial_points=initial_points,
                allocated=allocated,balance=balance,projections=projections,raw=logical)

class SkillEightAllocationAssets:
    def __init__(self,fresh,rows,*,enabled=False):
        require(ROOT_REVIEWED is True and enabled is True,'Disabled candidate: root review and explicit future enable required')
        self.poisoned=False;self.failed_candidate=None;self.cancel_proof=None;self.armed=None;self.dispatch=None
        self.requests=[];self.skill_events=[];self.confirmed=False
        self.initial=deepcopy(fresh);self.previous=deepcopy(fresh);self.prefix=deepcopy(c.prefix(fresh,rows))
        require(fresh['world']['map']=='023','This future experiment only023; not a product rule')
        self.fresh=replay(fresh,rows)
        p=fresh['world']['player'];sp=fresh['world']['skill_points']
        require(type(p['level'])is int and p['level']==22 and type(sp)is int and 5<=sp<=65535,'Future actual owner22/SP>=5 prerequisite not met')
        require(equal(single(fresh['world']['skills']),BEFORE)and not self.fresh['allocated']and not self.fresh['balance'],'Fresh already-learned8lv0/0, no prior allocation')
        require(set(fresh['world']['pets'])=={f'1:{i}'for i in range(6)},'Fresh complete six pockets; no active')
        require(equal(command_writes(fresh),{'zone:send:100':1,'zone:send:105':1}),'Fresh authenticated entry with zero business')
        cap=fresh['skill_allocation_capabilities']['skills'].get('8')
        require(equal(cap,profile(8))and fresh.get('fireball_capability')is None,'Exact trusted8 allocation profile; no current fireball level')
        heartbeat_count(fresh,7)
        self.start_op=deepcopy(fresh.get('skill_allocation_operation'))
        self._expected=dict(level=0,allocated_sp=0,skill_points=sp)
    def _stop(self,error,state):
        self.poisoned=True;self.failed_candidate=deepcopy(state);raise error
    def intent(self,state):
        require(not self.poisoned and self.dispatch is None,'No retry/replay after attempted allocation')
        require(equal(single(state['world']['skills']),BEFORE)and equal(state['world']['skill_points'],self._expected['skill_points']),'Current full allocation source changed')
        return dict(epoch=self.initial['epoch'],skill=8,points=5,expected=deepcopy(self._expected))
    def observe(self,state,rows,*,requests=(),skill_events=()):
        try:return self._observe(state,rows,requests,skill_events)
        except Exception as error:self._stop(error,state)
    def _observe(self,s,rows,requests,skill_events):
        require(not self.poisoned,'Poisoned proof; cleanup only')
        require(all(type(s[k])is int and equal(s[k],self.initial[k])for k in('epoch','entry_generation','retry')),'Current exact entry context required')
        require(self.previous['bridge_ms']<=c.clock(s['bridge_ms'])<=self.initial['bridge_ms']+180000,'Bounded monotone180s observation')
        require(equal(c.prefix(self.previous,rows),self.prefix),'Previously proved raw prefix changed')
        require(equal(s['latest'],self.initial['latest'])and equal(s['transport'],self.initial['transport'])
            and equal(s['world'].get('owner_motion_eligibility'),self.initial['world'].get('owner_motion_eligibility')),'No movement/transport/generation change')
        require(all(equal(s['packet_counts'].get('zone:receive:'+str(op),0),self.initial['packet_counts'].get('zone:receive:'+str(op),0))for op in(0x65,0xce)),'Entry-only metadata cannot repeat')
        require(equal(s['skill_allocation_capabilities']['skills'].get('8'),profile(8)),'Current trusted allocation profile changed')
        p=replay(s,rows)
        for key in('initial_skills','initial_points'):
            require(equal(p[key],self.fresh[key]),'Initial entry proof changed')
        comparison=deepcopy(s);comparison['world']['skills']=deepcopy(self.initial['world']['skills']);comparison['world']['skill_points']=self.initial['world']['skill_points']
        _protect(self.initial,comparison)
        wanted=command_writes(self.initial);receipt=None
        if self.dispatch is None:
            require(not p['projections']and equal(s.get('skill_allocation_operation'),self.start_op),'Unattributed allocation evidence')
        else:
            body=self.dispatch['body'];before=self.dispatch['before']
            old=c.logical_rows(c.prefix(before,rows));require(equal(p['raw'][:len(old)],old),'Actual dispatch RX floor changed')
            model=SkillAllocationIntent(body['request_id'],8,5,body['expected'],profile(8),sequence=0)
            receipts=[dict(model.public(),epoch=s['epoch'])];receipt_times=[before['bridge_ms']]
            for i,r in enumerate(p['raw'][len(old):],1):
                b=bytes.fromhex(r['data'])
                if b[0]in(0x46,0x47):
                    model.observe(b,sequence=i);receipts.append(dict(model.public(),epoch=s['epoch']));receipt_times.append(r['received_ms'])
            receipt=dict(model.public(),epoch=s['epoch'])
            require(receipt['status']in('pending','confirmed')and equal(s.get('skill_allocation_operation'),receipt),'Full current receipt differs/unknown/historical; no retry')
            wanted['zone:send:72']=wanted.get('zone:send:72',0)+1
            events=list(skill_events)
            require(equal(events[:len(self.skill_events)],self.skill_events),'Safe skill event prefix regressed')
            lastid=before['last_event_id'];lasttime=before['bridge_ms']
            for e in events:
                require(type(e)is dict and type(e.get('id'))is int and lastid<e['id']<=s['last_event_id']and type(e.get('epoch'))is int and e['epoch']==s['epoch']
                    and lasttime<=c.clock(e.get('bridge_ms'))<=s['bridge_ms']and e.get('type')in('skills_state','skill_allocation_operation'),'Current ordered bounded skill SSE only')
                lastid=e['id'];lasttime=e['bridge_ms']
            states=[e for e in events if e['type']=='skills_state']
            require(len(states)==len(p['projections']),'Each actual46/47 needs its full skills_state')
            for e,q in zip(states,p['projections']):
                require(e.get('complete')is True and equal(e.get('skills'),q['skills'])and equal(e.get('skill_points'),q['skill_points'])
                    and e['bridge_ms']>=q['raw']['received_ms'],'Raw/current skills_state mismatch')
                level=single(q['skills'])['level'];require(equal(e.get('fireball_capability'),fireball_profile(level)),'Actual fireball ability projection differs')
            operation_events=[e for e in events if e['type']=='skill_allocation_operation'];ops=[e['operation']for e in operation_events]
            if receipt['status']=='confirmed':require(ops and equal(ops[-1],receipt),'Matching confirmed receipt event required')
            receipt_index=0
            for event in operation_events:
                op=event['operation']
                matches=[i for i,v in enumerate(receipts)if equal(v,op)and i>=receipt_index and event['bridge_ms']>=receipt_times[i]]
                require(matches,'Foreign/failed/regressed skill operation event');receipt_index=matches[0]
            require(equal(s.get('fireball_capability'),fireball_profile(single(s['world']['skills'])['level'])),'Final normal fireball capability differs')
        require(equal(command_writes(s),wanted),'Only one allocation48; no learning/cast/economy/move')
        heartbeat_progress(self.previous,s,limit=7)
        req=list(requests);require(len(req)>=len(self.requests),'Request prefix regressed')
        for old,new in zip(self.requests,req):
            # OwnedSession adds the HTTP status to its already recorded request.
            if 'http_status'not in old and 'http_status'in new:
                require(type(new['http_status'])is int and equal(old,{k:v for k,v in new.items()if k!='http_status'}),'Only actual HTTP status may complete an existing request')
            else:require(equal(old,new),'Request prefix changed')
        allowed={'/api/login':1,'/api/characters/select':1,PATH:int(self.dispatch is not None)}
        require(all(q.get('path')in allowed for q in req)and all(sum(q.get('path')==k for q in req)<=v for k,v in allowed.items()),'Unknown/repeated HTTP request')
        for q in req:
            if q['path']==PATH:require(equal(q.get('body'),self.dispatch['body']),'Actual request not bound to dispatch')
        self.previous=deepcopy(s);self.prefix=deepcopy(c.prefix(s,rows));self.requests=deepcopy(req);self.skill_events=deepcopy(list(skill_events))
        self.confirmed=bool(receipt and receipt['status']=='confirmed')
        return dict(epoch=s['epoch'],full_assets_verified=True,allocation_confirmed=self.confirmed,receipt=receipt,entry=p['entry'],persistence_verified=False,cast_performed=False)
    def cancelled(self,state,rows,*,requests=()):
        require(self.dispatch is None and self.armed is None,'Cancellation must precede unique attempt')
        proof=self.observe(state,rows,requests=requests)
        require(not any(q['path']==PATH for q in requests),'Preview/cancel must be zero POST')
        self.cancel_proof=deepcopy(proof);return proof
    def prewrite(self,state,body,rows,*,dispatch=False,requests=()):
        try:
            require(type(dispatch)is bool and self.cancel_proof is not None and self.dispatch is None,'Cancelled preview and unspent attempt required')
            self.observe(state,rows,requests=requests)
            wanted=self.intent(state)
            preview=dict(level=1,allocated_sp=5,spent=5,remaining=self._expected['skill_points']-5)
            if dispatch:
                require(type(body)is dict and set(body)==set(wanted)|{'request_id'} and equal({k:v for k,v in body.items()if k!='request_id'},wanted),'Exact current skill8/5SP dispatch body')
                require(type(body['request_id'])is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Actual canonical normal UI UUID required')
                require(self.armed is not None and equal(self.armed['body'],wanted),'Dispatch requires unchanged normal armed intent')
                model=SkillAllocationIntent(body['request_id'],8,5,body['expected'],profile(8),sequence=0)
                require(equal(model.preview,preview),'Exact production future allocation preview')
                self.dispatch=dict(before=deepcopy(state),body=deepcopy(body))
            else:
                require(type(body)is dict and equal(body,wanted),'Normal arm must precede UI UUID generation')
                require(self.armed is None,'Only one arm, no retry')
                require(profile(8)['thresholds'][0]==5 and profile(8)['thresholds'][1]>5,'Original single8 level1 threshold')
                self.armed=dict(before=deepcopy(state),body=deepcopy(body))
            return dict(body=deepcopy(body),preview=preview,dispatch=dispatch)
        except Exception as error:self._stop(error,state)
    def result(self,state,rows,*,requests,skill_events):
        try:
            proof=self.observe(state,rows,requests=requests,skill_events=skill_events)
            require(self.confirmed,'Only dual46/47 can finish; pending is not success')
            actual=[q for q in requests if q.get('path')==PATH]
            require(len(actual)==1 and type(actual[0].get('http_status'))is int and actual[0]['http_status']==200,'Unique actual normal HTTP200 request required')
            return dict(before=deepcopy(self.dispatch['before']),after=deepcopy(state),body=deepcopy(self.dispatch['body']),proof=proof,
                        raw=deepcopy(c.prefix(state,rows)),fireball_capability=deepcopy(state.get('fireball_capability')))
        except Exception as error:self._stop(error,state)
