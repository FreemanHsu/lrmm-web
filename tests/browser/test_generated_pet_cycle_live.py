"""T676 root-only newborn269 summon, passive healing, <=2 joint moves,
recall and one production resync. Offline import/help/digest/preflight/tests.
No combat, economy, revive, NPC service, pickup, SQL or result replay.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import time
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_synthesis_result_recovery_live as h
x=h.d
prior,core,leaf,paid,q,old=x.prior,x.core,x.leaf,x.paid,x.q,x.old
ROOT,FIELDS,ORIGIN=x.ROOT,x.FIELDS,x.ORIGIN
require,digest,sha,read,head,safe_error=x.require,x.digest,x.sha,x.read,x.head,x.safe_error
adapted,offline=x.adapted,x.offline
LOGIN,SELECT,MOVE,RESYNC,LOGOUT=x.LOGIN,x.SELECT,x.MOVE,x.RESYNC,x.LOGOUT
SUMMON,RECALL='/api/pets/summon','/api/pets/recall'
POSTS={LOGIN,SELECT,SUMMON,MOVE,RECALL,RESYNC,LOGOUT}
REPORT='docs/evidence/t670-result-recovery-actual01/report.json'
PROOF='docs/evidence/t670-root-verification-01.json'
RAW='docs/evidence/t670-result-recovery-actual01/transition-packets.ndjson'
PINS={REPORT:'17a2203ade4617578e355aa3248141a12671f456770a61ee061ba2ff146cdd57',
      PROOF:'bf6cf30d3d369d26a6310073b222599d31af34aad4f73289192d079773b0b22c',
      RAW:'f41f12ce4647af00c9da771280cb04d2233c7f0cc84e7883c221748aff4bde71'}
OWN=('tests/browser/test_generated_pet_cycle_live.py','tests/unit/test_generated_pet_cycle_live_driver.py','docs/tasks/T676-generated-pet-cycle.md')
raw_rows=adapted(x.raw_rows,RAW_ALLOW=x.RAW_ALLOW|{0x53,0x8e,0x8f,0xbc,0xbd,0x76})
current_raw=adapted(x.current_raw,raw_rows=raw_rows)
collision=x.collision
# Ordinary nearby movement must not use the NPC stand-off ring.
NAV=prior.NAV.replace('if(v.approach){','if(false){')
require(NAV!=prior.NAV,'Known native approach branch')
navigation=adapted(prior.navigation,collision=collision,GATES={},NAV=NAV)
pet_q=SimpleNamespace(**vars(core.pet_q));pet_q.collision=collision
pet_navigation=adapted(leaf.pet_navigation,q=pet_q)
pet_paths=adapted(leaf.pet_paths,q=pet_q,pet_navigation=pet_navigation)


def baseline():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Frozen T670 evidence changed')
    r,p=read(ROOT/REPORT),read(ROOT/PROOF);raw=raw_rows((ROOT/RAW).read_bytes())
    require(r['status']=='passed' and r['actual_game_server'] and r['real_browser'] and not r['synthetic_events']
        and r['recovery_verified'] and r['normal_close_verified'] and r['ended_offline']
        and p['status']=='verified_synthesis_result_display_and_recovery' and p['full_assets_recovered'] and p['normal_close']
        and p['report_sha256']==PINS[REPORT] and p['raw_sha256']==PINS[RAW] and r['raw_sha256']==PINS[RAW]
        and p['source_commit']==r['source_commit'] and digest(r['source_sha256'])==r['source_digest'],'Actual T670 root-verified full recovery')
    require([v['path'] for v in r['requests']]==[LOGIN,SELECT,RESYNC,LOGOUT],'T670 exact four POSTs')
    states=[v['state'] for v in r['steps'] if v['step'].startswith('entry_')]
    require([s['epoch'] for s in states]==[311,312],'Actual entry epochs, not assumed310')
    original=h.baseline()
    for s in states:
        x.entry_raw(s,raw);prior.assets(original['world'],s,cross_entry=True);h.isolated(s)
        require(core.techniques(s)==h.TECHNIQUES,'Complete historical44')
    offline(r['terminal_state'],313,attempt=312,zones=1,retry=2)
    require(p['normal_offline_epoch']==313 and p['close_attempt']==312 and p['retry']==2,'Actual normal313 close')
    return deepcopy(states[-1])


def hashes():
    result=h.hashes();result.update({p:sha(ROOT/p) for p in (*OWN,*PINS,'docs/evidence/t675-new-pet-summon-source.json')})
    return dict(sorted(result.items()))


def replay(s,events,raw):
    """Actual raw→lifecycle→owner SSE, with no manufactured packets or ACKs."""
    es=[e for e in events if e.get('epoch')==s['epoch'] and e['type']=='owner_pets' and e['id']<=s['last_event_id']]
    require(es,'Actual owner events required');life=x.PetLifecycle(s['epoch']);seq=last_id=0;used=[];phase=[]
    frames=[r for r in raw if r['epoch']==s['epoch']];cursor=-1
    for e in es:
        require(e['id']>last_id and type(e.get('sequence')) is int and e['sequence']>seq
            and e['revision']==life.snapshot()['revision']+1,'Contiguous owner revision/sequence/id')
        matches=[i for i,r in enumerate(frames) if r['received_ms']==e.get('received_ms') and int(r['data'][:2],16)==e.get('opcode')]
        require(len(matches)==1 and matches[0]>cursor,'Unique ordered raw body/time for owner event')
        cursor=matches[0];body=bytes.fromhex(frames[cursor]['data']);op=body[0];before=x._rows(life.snapshot()['records'])
        if len(used)<6:require(op==0x67 and body[1]==1 and body[2] in (0,2,3,4,5,6),'Six original pocket entry67')
        else:
            require(op in (0x8f,0xbc,0xbd,0x53,0x8e,0x67),'No growth/death/foreign lifecycle')
            if op==0x8f:require(not phase and len(body)==7 and body[1:3]==bytes((0,0)),'One capacity1 pocket0/active0 7B8F')
            elif op in (0xbc,0xbd):require(body[1]==0 and '0:0' in before,'Only actual target active0 stats')
            elif op==0x53:require(phase==[0x8f] and body==bytes((0x53,0)),'Single target removal')
            elif op==0x8e:require(phase==[0x8f,0x53] and body[1:3]==bytes((0,0)),'First-empty0 recall conversion')
            else:require(phase==[0x8f,0x53,0x8e] and body[1:3]==bytes((1,0)),'Recalled new pocket0 record only')
            if op not in (0xbc,0xbd):phase.append(op)
        life.apply(body,s['epoch'],e['sequence']);snap=life.snapshot();actual=x._rows(snap['records'])
        require(actual==e['pets'] and snap['revision']==e['revision'],'Raw lifecycle differs from owner SSE')
        if len(used)>=6:
            for key,p in before.items():
                if key not in ('0:0','1:0'):require(actual.get(key)==p,'Non-target pet must remain exact')
            if op==0x67:require(leaf._record_matches(leaf.projection(before['1:0']),leaf.projection(actual['1:0'])),'Recall new67 matches proven current projection')
        used.append(frames[cursor]);seq=e['sequence'];last_id=e['id']
    require(x._rows(life.snapshot()['records'])==s['world']['pets'] and life.snapshot()['revision']==s['world']['pet_roster_revision'],'Missing final owner evidence')
    return used


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS,'Forbidden business POST')
    if path in (LOGIN,SELECT,RESYNC,LOGOUT):return prior.t.expected_post(path,s,epoch,body,level=15)
    require(s['epoch']==epoch and s['phase']=='online' and s['ready'] and s['pending'] is None and s['world']['map']=='057','Owned ready057')
    pets=s['world']['pets'];pet=pets['1:0' if path==SUMMON else '0:0']
    require((pet['resource'],pet['level'],pet['variant'],pet['equipment_slots'])==(269,16,0,1)
        and type(pet['hp']) is int and 0<=pet['hp']<=65535 and pet['equipment_items']==[0,0,0],'Actual ordinary newborn269')
    if path==MOVE:
        require(pet['hp']>0 and plan and [a['slot'] for a in plan['actors']]==[0,1],'Healthy target/two actor plan')
        return dict(epoch=epoch,actors=deepcopy(plan['actors']))
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']),'Normal UI UUID')
    expected=dict(epoch=epoch,request_id=body['request_id'],expected_source=deepcopy(pet),active_slot=0)
    if path==SUMMON:
        require(set(pets)=={'1:'+str(i) for i in (0,2,3,4,5,6)},'All six pocket preimage')
        return dict(expected,pocket_slot=0,expected_target=None)
    require(set(pets)=={'0:0',*('1:'+str(i) for i in (2,3,4,5,6))},'First empty pocket0')
    return expected


class Budget:
    def __init__(self):self.counts={};self.ids=set();self.poisoned=False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and body==expected and not self.counts.get(LOGOUT),'Unarmed/changed/closed POST');n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only own login may close')
            else:
                require(not self.poisoned,'Unknown: owned close only')
                if path==LOGIN:require(not self.counts,'One login')
                elif path==SELECT:require(self.counts=={LOGIN:1},'One slot2 selection')
                else:
                    require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC) and n<(2 if path==MOVE else 1),'Single bounded action/no replay')
                    if path==SUMMON:require(not self.counts.get(RECALL) and not self.counts.get(MOVE),'Summon first')
                    if path in (MOVE,RECALL):require(self.counts.get(SUMMON)==1 and not self.counts.get(RECALL),'Summon before movement/recall')
                    if path==RESYNC:require(self.counts.get(RECALL)==1,'Recall before sole recovery')
                if 'request_id' in body:
                    require(body['request_id'] not in self.ids,'Never reuse action ID');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def operation_result(before,after,body,events,raw,path):
    require(path in (SUMMON,RECALL) and before['epoch']==after['epoch']==body['epoch'],'Current operation epoch')
    require(body==expected_post(path,before,before['epoch'],body),'Exact dispatched source binding')
    rows=prior.rows_since(after,[e for e in events if e['id']<=after['last_event_id']],before['last_event_id'])
    replay(after,events,raw);codes=[e['opcode'] for e in rows if e['type']=='owner_pets']
    if path==SUMMON:require(codes.count(0x8f)==1 and 0xbc in codes and codes.index(0x8f)<codes.index(0xbc)
        and all(v in (0x8f,0xbc,0xbd) for v in codes),'Actual8F then fullBC; BD cannot replace BC')
    else:require([v for v in codes if v not in (0xbc,0xbd)]==[0x53,0x8e,0x67],'Actual53/8E/new67')
    op=dict(kind='pet_summon' if path==SUMMON else 'pet_recall',request_id=body['request_id'],epoch=body['epoch'],
        pocket_slot=0,active_slot=0,source_generation=body['expected_source']['generation'],status='confirmed')
    require(after['world']['pet_operation']==op and any(e['type']=='pet_operation' and e.get('operation')==op for e in rows),'Actual same-request receipt SSE')
    wanted={0x8d:1,0x8f:1} if path==SUMMON else {0x8c:1,0x53:1,0x8e:1,0x67:1}
    for code,n in wanted.items():
        key='zone:'+('send:' if code in (0x8d,0x8c) else 'receive:')+str(code)
        require(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)==n,'Exactly one operation packet')
    require(core.techniques(before)==core.techniques(after)==h.TECHNIQUES,'Complete unchanged44 during operation')
    expected=deepcopy(before['world']);expected['pets']=deepcopy(after['world']['pets']);prior.assets(expected,after)
    return op


def preflight(a):
    require(30<=a.max_seconds<=600,'Maximum600 seconds');source=hashes();state=baseline();current=head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit
        and digest(source)==a.source_digest,'Frozen loaded source differs')
    require(type(a.before_epoch) is int and a.before_epoch>=313 and type(a.gateway_pid) is int and a.gateway_pid>1
        and a.exclusive_root_lease,'Fresh >=313 epoch/PID/root lease')
    for name in ('offline_state','root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Root attestation changed')
    fresh=read(Path(a.offline_state).resolve());offline(fresh,a.before_epoch)
    require(fresh.get('pet_synthesis_operation') is None and fresh.get('pet_synthesis_operations')==[],'Fresh gateway without imported receipt')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
        source_commit=current,loaded_gateway_commit=current,source_digest=a.source_digest,gateway_pid=a.gateway_pid,
        before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',historical_evidence_sha256=PINS,
        raw_capture=str(Path(a.raw_capture).resolve()),raw_prefix_bytes=a.raw_prefix_bytes,raw_prefix_sha256=a.raw_prefix_sha256)
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T676' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact current root lease')
    require(current_raw(a)==[],'Fresh raw boundary precedes login');return source,state


def movement_evidence(before,after,plan,response,events,raw):
    from protocol import decode_update
    require(after['epoch']==before['epoch']==response['epoch'] and after['retry']==before['retry'] and after['pending'] is None
        and [v['slot'] for v in plan['actors']]==[0,1] and len(after['latest'])==2,'Current two-actor movement')
    wire=[]
    for actor in plan['actors']:
        matches=[e for e in events if e['type']=='wire_update' and e['epoch']==after['epoch'] and e['id']>before['last_event_id']
            and e.get('request_id')==response['request_id'] and e.get('slot')==actor['slot']
            and e.get('generation')==actor['generation'] and e.get('target')==actor['target']]
        require(len(matches)==1 and not matches[0].get('position_requires_resync') and
            (matches[0].get('position_valid') is True if actor['slot']==0 else matches[0].get('motion_revision',0)>0),'Actual unique same-generation75/76')
        e=matches[0];m=next(v for v in after['latest'] if v['slot']==actor['slot'])
        require(m['generation']==actor['generation'] and m.get('request_id')==response['request_id'] and m['target']==actor['target'],'Current movement projection')
        bodies=[bytes.fromhex(r['data']) for r in raw if r['epoch']==after['epoch'] and r['received_ms']==e['received_ms']
            and int(r['data'][:2],16)==(0x75 if actor['slot']==0 else 0x76)]
        require(len(bodies)==1,'Actual movement raw body required');parsed=decode_update(bodies[0])
        require(parsed is not None and all(parsed[k]==e[k] for k in ('slot','cell','target','deadline'))
            and (parsed['budget'] is None or parsed['budget']==e['budget']),'Actual75/76 raw/SSE fields')
        wire.append(e)
    return wire


class Run(h.Run):
    def __init__(self,a,source,s,out):
        super().__init__(a,source,s,out);self.budget=Budget();self.active_ready=False
        self.report.update(tool='T676',historical_evidence_sha256=PINS,summon_confirmed=False,recall_confirmed=False,
            passive_hp_observed=False,joint_movement_verified=False,recovery_verified=False,
            limits=['One8D/7B8F/fullBC; bounded actualBD; <=2 normal057 joint moves; one8C and resync.',
                'No revive/economy/service/combat/pickup/SQL. HP0 is not a death diagnosis.',
                'Unknown never retries or gains an invented ACK; no SQL/crash durability claim.'])
    def frozen(self):
        adapted(old.Run.frozen,hashes=hashes)(self)
        require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Frozen history changed');current_raw(self.args)
    guard=adapted(old.Run.guard,POSTS=POSTS,expected_post=expected_post)
    response=adapted(core.baseline.Run.response,POSTS=POSTS)
    observe=prior.Run.observe
    def save(self):
        if getattr(self.args,'raw_capture',None):
            rows=current_raw(self.args)
            (self.out/'transition-packets.ndjson').write_text(''.join(json.dumps(r)+'\n' for r in rows))
            self.report['raw_sha256']=sha(self.out/'transition-packets.ndjson')
        prior.Run.save(self)
    def cleanup(self):
        if self.owned and self.recover_pending:
            state=self.state();proof=self.authentication_cleanup_context(state)
            require(proof is not None and (not state.get('world') or state['world']['map']=='057'),'Owned recovery close requires exact057 authentication proof')
            self.attempt=proof['attempt'];self.epoch=proof['public'];self.retry=proof['retry'];self.recover_pending=False
        super().cleanup()
    def unresolved(self):return any(self.budget.counts.get(p) and not self.report[k] for p,k in ((SUMMON,'summon_confirmed'),(RECALL,'recall_confirmed')))
    def audit(self,s):
        tr=paid.transport(s);require(tr['zone_connections']==1 and not tr['handoffs'],'One057 zone only')
        c=s['packet_counts'];count=lambda p:0 if self.report.get('resync_started') else self.budget.counts.get(p,0)
        expected={'login:send:10':1,'login:send:21':1,'login:send:27':1,'manager:send:0':1,'manager:send:2':1,'manager:send:6':1,
            'zone:send:100':1,'zone:send:105':1,'zone:send:114':count(MOVE),'zone:send:141':count(SUMMON),'zone:send:140':count(RECALL)}
        for k,n in c.items():
            if ':send:' not in k or not n:continue
            if k=='zone:send:None':require(type(n) is int and 0<=n<=40,'Finite heartbeat')
            else:require(k in expected and n==expected[k],'Forbidden/replayed write')
        for op in (0x66,0x68,0x43,0x44):require(c.get('zone:receive:'+str(op),0)==1,'Complete single entry')
        require(c.get('zone:receive:103',0)==6+count(RECALL),'Six entry67 plus recalled67 only')
        for op in (0xa3,0xa4,0xbe,0x85,0x91,0x9c,0xc2):require(c.get('zone:receive:'+str(op),0)==0,'No economy/service replay')
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Error/deadline: owned close only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and s['phase']=='online'
            and s['ready'] and s['connected'] and s['pending'] is None and s['world']['map']=='057','Exact owned ready057')
        w=s['world'];require(all(w[k] is True for k in FIELDS[-3:]) and not w['pickup_pending'] and not w['combat']['target']
            and s['quest_action']==dict(operation=None,candidate=None) and not s['npc_session']['dialog'] and not s['npc_session']['pending'],'Peaceful complete owner')
        h.isolated(s);require(core.techniques(s)==h.TECHNIQUES,'Complete unchanged44')
        if w['pets']!=self.reference['pets']:
            self.sync_events(s);used=replay(s,self.report['events'],current_raw(self.args))
            rows=prior.rows_since(s,self.report['events'],self.reference_state['last_event_id'])
            require(all(e.get('opcode') in (0xbc,0xbd) for e in rows if e['type']=='owner_pets'),'Only passive target stats outside explicit action')
            a=deepcopy(self.reference);a['pets']=deepcopy(w['pets']);prior.assets(a,s)
            self.report.setdefault('passive_pet_updates',[]).append(dict(before=self.reference_state,after=deepcopy(s),raw=used));self.remember(s)
        prior.assets(self.reference,s);collision(s);self.audit(s);return s
    def entry(self,s,*,initial=False):
        adapted(x.Run.entry,current_raw=current_raw)(self,s,initial=initial)
        replay(s,self.report['events'],current_raw(self.args))
    def operation(self,path):
        self.stage='summon' if path==SUMMON else 'recall';before=self.inspect(self.state());self.panel('pets-panel')
        prefix='pet-summon' if path==SUMMON else 'pet-recall'
        self.page.locator('#'+prefix+'-source').select_option('0')
        if path==SUMMON:self.page.locator('#pet-summon-target').select_option('0')
        self.page.wait_for_function('id=>!document.getElementById(id).disabled',arg=prefix+'-confirm')
        count=len(self.report['requests']);self.page.locator('#'+prefix+'-cancel').click()
        self.page.wait_for_function('id=>document.getElementById(id).disabled',arg=prefix+'-confirm')
        require(len(self.report['requests'])==count,'Cancel zero POST');self.report.setdefault('cancel_zero_POST',[]).append(path)
        self.page.locator('#'+prefix+'-source').select_option('0')
        if path==SUMMON:self.page.locator('#pet-summon-target').select_option('0')
        before=self.inspect(self.state());self.snapshot('before_'+self.stage,before);self.shot(self.stage+'-preview')
        self.click('#'+prefix+'-confirm',path,before)
        body=next(r['body'] for r in self.report['requests'] if r['path']==path)
        after=self.wait(lambda s:(s['world'].get('pet_operation') or {}).get('request_id')==body['request_id'] and
            (s['world'].get('pet_operation') or {}).get('status') in ('confirmed','rejected','conflict','unconfirmed'))
        self.sync_events(after)
        self.report[self.stage]=dict(before=before,after=after,body=body,status='unconfirmed')
        receipt=operation_result(before,after,body,self.report['events'],current_raw(self.args),path)
        self.report[self.stage].update(receipt=receipt,status='confirmed');self.report[self.stage+'_confirmed']=True
        self.active_ready=path==SUMMON;self.remember(after);self.inspect(after);self.snapshot(self.stage+'_confirmed',after);self.shot(self.stage+'-confirmed')
    def health_wait(self):
        self.stage='passive_health';before=self.inspect(self.state());deadline=min(self.end-90,time.monotonic()+60)
        while True:
            s=self.inspect(self.state());pet=s['world']['pets']['0:0']
            rows=prior.rows_since(s,self.report['events'],self.report['summon']['before']['last_event_id'])
            raw=current_raw(self.args)
            hp_events=[e for e in rows if e['type']=='owner_pets' and e.get('opcode')==0xbd and e['pets'].get('0:0',{}).get('hp',0)>0
                and any(r['epoch']==s['epoch'] and r['received_ms']==e['received_ms'] and r['data'].startswith('bd000a') for r in raw)]
            self.report['health_wait']=dict(before=before,after=deepcopy(s),seconds=60,actual_positive_hp=pet['hp']>0)
            self.report['passive_hp_observed']=bool(hp_events)
            if pet['hp']>0:return True
            if time.monotonic()>=deadline:self.report['partial_reason']='No positive HP in bounded passive wait';return False
            self.page.wait_for_timeout(100)
    navigation_plan=adapted(prior.Run.navigation_plan,navigation=navigation)
    def pace(self,goal,gate=None):
        require(gate is None,'Same057 only');s=self.inspect(self.state())
        until=time.monotonic()+max(navigation(s,goal,pacing=True)['remaining_ms'],pet_navigation(s,goal)['remaining_ms'])/1000+.3
        while time.monotonic()<until:self.inspect(self.state());self.page.wait_for_timeout(100)
        return self.inspect(self.state())
    def canvas_move(self,target):
        actors=self.page.evaluate('''cell=>{const w=worldPreview,s=w.sim,p=s.player,c={x:cell[0],y:cell[1]},r=s.find(p.segment?p.route[0]:p.cell,c);
          if(r.status!=='ok')throw Error('UI route unavailable');const prior=[...p.history].reverse().concat(r.path.slice(0,-1)).reverse();
          return [c,...s.pets.map(a=>prior[Math.min(a.serverSlot-1,prior.length-1)])].map((p,i)=>({slot:i,generation:w.live.motion.get(i).generation,target:[p.x,p.y]}));}''',target)
        s=self.inspect(self.state());require([a['slot'] for a in actors]==[0,1] and len(s['latest'])==2,'Exact owner/pet0 joint actors')
        self.plan['actors']=actors;self.plan['pet_path']=pet_paths(s,actors[1]['target'])
        return old.Run.canvas_move(self,target)  # One pointer; unknown never retried.
    def walk(self,goal):
        require(self.budget.counts.get(MOVE,0)<2,'Two movement maximum');s=self.pace(goal);self.plan=self.navigation_plan(s,goal)
        require(len(self.plan['path'])<=9,'Short ordinary native path only');self.before=s;self.armed=MOVE;result=self.canvas_move(self.plan['target'])
        require(self.armed is None and result.get('epoch')==self.epoch and type(result.get('request_id')) is int,'Unknown move dispatch; no retry')
        after=self.wait(lambda v:v['pending'] is None and all(m.get('request_id')==result['request_id'] for m in v['latest']))
        self.sync_events(after);wire=movement_evidence(s,after,self.plan,result,self.report['events'],current_raw(self.args))
        self.report['walks'].append(dict(before=s,after=after,plan=deepcopy(self.plan),response=result,wire=wire));self.moves+=1
        self.inspect(after);self.pace(goal);self.report['joint_movement_verified']=True;self.shot('joint-move-'+str(self.moves));self.save()
    def display(self,label):
        if label!='recovered':return
        op=self.state()['world'].get('pet_operation');original=self.report['recall']['receipt']
        require(op is None or op==dict(original,prior_session=True),'Old receipt cannot upgrade/rebind')
        self.page.wait_for_function('()=>!petUI.selection&&!petUI.flight')
        self.snapshot('recovered_pet_ui',self.inspect(self.state()));self.shot('recovered')
    def normal(self):
        self.stage='fresh_gateway_authentication';self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.characterSelectionUI&&!!window.petUI&&!!window.gameplay')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.report['raw_capture_boundary']=dict(path=str(Path(self.args.raw_capture).resolve()),prefix_bytes=self.args.raw_prefix_bytes,prefix_sha256=self.args.raw_prefix_sha256)
        self.click('#character-login',LOGIN,s);s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s);expected_post(SELECT,s,self.epoch,{})
        self.page.locator('#character-selection input[type="radio"][value="2"]').check();self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True);self.operation(SUMMON)
        if self.health_wait():
            start=prior.owner(self.inspect(self.state()))['target'];self.walk([start[0]+3,start[1]])
            current=prior.owner(self.inspect(self.state()))['target'];self.walk([current[0],current[1]+3])
        self.operation(RECALL);self.recover();self.stage='normal_owned_logout'
        before=self.inspect(self.state());self.sync_events(before);self.snapshot('before_normal_close',before)
        self.report['close_identity']=dict(attempt=self.attempt,public=self.epoch,zones=1,retry=self.retry)
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=1,retry=self.retry);self.owned=False;self.frozen()
        rows=current_raw(self.args);(self.out/'transition-packets.ndjson').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        self.report.update(status='passed' if self.report['joint_movement_verified'] else 'partial',ended_offline=True,normal_close_verified=True,
            terminal_state=final,protected_assets_verified=True,source_hashes_stable=True,raw_replay_verified=True,raw_sha256=sha(self.out/'transition-packets.ndjson'))


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'No duplicate flags');p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-generated-pet-cycle-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','raw-capture','raw-prefix-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in ('before-epoch','gateway-pid','raw-prefix-bytes'):p.add_argument('--'+n,type=int)
    p.add_argument('--max-seconds',type=int,default=600);a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'],'Digest cannot execute');print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'before-epoch','gateway-pid','raw-prefix-bytes')),'Full root attestations required')
    source,s=preflight(a)
    if a.preflight_only:
        require(not a.execute_generated_pet_cycle_live,'Preflight cannot execute');print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_generated_pet_cycle_live and a.output,'Explicit execute/fresh output required');raw=ROOT/a.output
    require(not any(v.is_symlink() for v in (raw,*raw.parents)),'No output symlinks');out=raw.resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t676-') and not out.exists(),'Fresh var/t676-* only');out.mkdir(parents=True,exist_ok=False)
    run=Run(a,source,s,out);run.save();run.execute();print(json.dumps({k:run.report.get(k) for k in ('status','ended_offline','root_action_required','error')}))
    return 0 if run.report['status']=='passed' else 1

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as e:print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e))));raise SystemExit(1)
