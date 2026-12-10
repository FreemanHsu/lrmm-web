"""T660 root-only bounded resource21 core hunt; import/help/digest are offline.
Reuse normal canvas route, authentication and owned close. No SQL, GM, quest251,
ordinary pickup, synthesis, probability changes, or retry of unknown results.
"""
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_pet_synthesis_query_live as baseline
import test_pet_leaf_collection_live as leaf
paid, q, t, old, route = baseline.paid, baseline.q, baseline.t, baseline.old, baseline.route
ROOT, FIELDS, ORIGIN = paid.ROOT, paid.FIELDS, paid.ORIGIN
require, digest, sha, read, head, safe_error = paid.require, paid.digest, paid.sha, paid.read, paid.head, paid.safe_error
adapted, offline = paid.adapted, paid.offline
LOGIN, SELECT, MOVE, RESYNC, LOGOUT = paid.LOGIN, paid.SELECT, paid.MOVE, paid.RESYNC, paid.LOGOUT
ATTACK, STOP, CORE, SUMMON = '/api/attack', '/api/stop', '/api/core/pickup', '/api/pets/summon'
POSTS = {LOGIN, SELECT, MOVE, RESYNC, LOGOUT, ATTACK, STOP, CORE, SUMMON}
MAX_MOVES = 300
SUMMON_SLOT = 1
GATES = {'057': (101,[179,181,83,86],'003'), '003': (101,[231,236,26,39],'017'),
         '017': (101,[193,204,24,27],'059'), '059': (101,[25,26,62,71],'023')}
MAPS = (*GATES, '023')
REPORT = 'docs/evidence/t649-pet-synthesis-query-actual01/report.json'
PROOF = 'docs/evidence/t649-root-verification-01.json'
PINS = {REPORT:'0a968da7c5c0c753f536d553efee0bc4caf009947ad0c7c47a158d2f973dd8f7'}
OWN = ('tests/browser/test_synthesis_core_live.py','tests/unit/test_synthesis_core_live_driver.py','docs/tasks/T660-synthesis-core-live.md','tests/fixtures/023-synthesis-spawn-regions.json')
PREP_REPORT='docs/evidence/t660-core-actual03/report.json'
PREP_PROOF='docs/evidence/t660-root-verification-03.json'
ROUTE_REPORT='docs/evidence/t660-core-actual05/report.json'
ROUTE_PROOF='docs/evidence/t660-root-verification-05.json'
FIRST_BATTLE_REPORT='docs/evidence/t660-core-actual06/report.json'
FIRST_BATTLE_PROOF='docs/evidence/t660-root-verification-06.json'
RESUME_REPORT='docs/evidence/t660-core-actual07/report.json'
RESUME_PROOF='docs/evidence/t660-root-verification-07.json'
collision = adapted(paid.collision, MAPS=MAPS)
transition = adapted(t.transition, GATES=GATES, collision=collision, transport=paid.transport)
# Keep both native paths and all gate/length guards. An adjacent detour may
# temporarily increase geometric distance when the older75 starts behind a bend.
NAV=t.NAV.replace('if(dist(target,goal)<=dist(reference,goal))adjacent.push(target);','adjacent.push(target);')
require(NAV!=t.NAV,'Known bounded navigation variant required')
navigation = adapted(paid.navigation, GATES=GATES, collision=collision,t=SimpleNamespace(NAV=NAV))
_target = adapted(leaf.q.target, BEAD_RESOURCES={21:21})


def target(s,key,events=(),previous=None,alive=True):
    require(s['world']['map']=='023', 'Combat only in023')
    return _target(s,key,events,previous,alive)


settlement_batch = adapted(leaf.settlement_batch, q=SimpleNamespace(current_events=leaf.q.current_events,target=target))
pet_q=SimpleNamespace(collision=collision,subprocess=subprocess,NAV=t.NAV,ROOT=ROOT,struct=struct,base64=base64)
pet_navigation=adapted(leaf.pet_navigation,q=pet_q)
pet_paths=adapted(leaf.pet_paths,q=pet_q,pet_navigation=pet_navigation)


def saved_owner_path(s):
    owner=[m for m in s['latest'] if m['slot']==0]
    require(len(owner)==1,'Unique authoritative owner position required')
    view={**s,'latest':owner}
    return adapted(paid.saved_path,collision=collision)(view)


def techniques(s):
    w=s['world'];v=w.get('synthesis_techniques')
    require(w.get('synthesis_techniques_complete') is True and type(v) is list and len(v)==10
        and all(type(x) is int and 0<=x<=65535 for x in v), 'Actual full44 ten-slot array required')
    return deepcopy(v)


def technique_entry(s,events):
    values=techniques(s)
    count=s.get('packet_counts',{}).get('zone:receive:68',0)
    # trace() counts every packet but deliberately omits generic protocol44 SSE.
    require(type(count) is int and count>=1 and any(e.get('epoch')==s['epoch']
        and e.get('type')=='synthesis_techniques' and e.get('complete') is True
        and e.get('values')==values for e in events),'Actual44 receive count and current full array SSE required')
    return dict(receive_count=count,values=values)


def undispatched_selection(before,after,request_count,new_count,prior,ui,errors):
    return (request_count==new_count and not errors and ui['pending']==0 and ui['liveReady'] is True
        and ui['selected'] is not None and ui['selected']!=prior
        and (after['world']['entities'].get(ui['selected']) or {}).get('kind')==4
        and ui.get('sameContext') is True
        and after['epoch']==before['epoch'] and after['retry']==before['retry']
        and after['latest']==before['latest'] and after['pending'] is None)


def historical():
    require(sha(ROOT/REPORT)==PINS[REPORT], 'Frozen T649 report changed')
    r,p=read(ROOT/REPORT),read(ROOT/PROOF)
    require(r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and p['report_sha256']==PINS[REPORT] and p['full_assets_unchanged'] is True and p['normal_close'] is True,
        'Verified T649 assets required')
    offline(r['terminal_state'],270,attempt=269,zones=1,retry=1)
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close'];require(len(rows)==1,'Unique baseline')
    w=rows[0]['world'];require(w['map']=='057' and w['player']['cell']==[130,97]
        and w['player']['name']=='1707120702' and w['player']['gold']==1717867
        and w['pets']['1:0']['level']==17 and w['pets']['1:0']['hp']==68, 'Latest saved Lv17 baseline required')
    return {k:deepcopy(w[k]) for k in FIELDS}


def saved_start():
    r,p=read(ROOT/PREP_REPORT),read(ROOT/PREP_PROOF)
    require(p['status']=='verified_route_and_summon_before_patrol_failure' and p['report_sha256']==sha(ROOT/PREP_REPORT)
        and p['other_assets_unchanged'] is True and p['summon_confirmed'] is True
        and r['ended_offline'] is True and not r['root_action_required'], 'Root-reviewed continuation required')
    offline(r['terminal_state'],280,attempt=276,zones=2,retry=0)
    require(all(x['path'] in {LOGIN,SELECT,MOVE,SUMMON,LOGOUT} for x in r['requests'])
        and sum(x['path']==SUMMON for x in r['requests'])==1 and r['summon']['receipt']['status']=='confirmed','Only confirmed prior summon')
    s=r['steps'][-1]['state'];peaceful(historical(),r['summon']['before'],cross_entry=True);peaceful(r['summon']['after']['world'],s)
    require(s['world']['map']=='023' and s['latest'][0]['target']==[222,65], 'Actual023 saved route required')
    r,p=read(ROOT/ROUTE_REPORT),read(ROOT/ROUTE_PROOF)
    require(p['status']=='verified_joint_movement_before_planner_failure' and p['report_sha256']==sha(ROOT/ROUTE_REPORT)
        and p['full_assets_unchanged'] is True and r['ended_offline'] is True and not r['root_action_required'], 'Reviewed current movement required')
    offline(r['terminal_state'],284,attempt=283,zones=1,retry=0)
    require(all(x['path'] in {LOGIN,SELECT,MOVE,LOGOUT} for x in r['requests']),'No unresolved asset changes')
    current=r['steps'][-1]['state'];peaceful(s['world'],current,cross_entry=True)
    require(current['world']['map']=='023' and current['latest'][0]['target']==[99,175],'Latest actual movement required')
    r,p=read(ROOT/FIRST_BATTLE_REPORT),read(ROOT/FIRST_BATTLE_PROOF)
    require(p['status']=='verified_natural_core_drop_before_approach_failure' and p['report_sha256']==sha(ROOT/FIRST_BATTLE_REPORT)
        and p['battle_assets_verified'] is True and p['core_pickups']==0
        and r['ended_offline'] is True and not r['root_action_required'],'Reviewed battle continuation required')
    offline(r['terminal_state'],286,attempt=285,zones=1,retry=0)
    require(len(r['fights'])==1 and not any(x['path'] in (CORE,SUMMON,RESYNC) for x in r['requests']),'One settled battle, no unresolved pickup')
    fight=r['fights'][0];peaceful(current['world'],fight['before'],cross_entry=True)
    battle_assets(fight['before'],fight['after'],r['events'],fight['settlement_batch'])
    s=r['steps'][-1]['state'];peaceful(fight['after']['world'],s)
    require(s['world']['map']=='023' and s['latest'][0]['target']==[106,184],'Latest actual battle position required')
    r,p=read(ROOT/RESUME_REPORT),read(ROOT/RESUME_PROOF)
    require(p['status']=='verified_battle_and_passive_pet_recovery' and p['report_sha256']==sha(ROOT/RESUME_REPORT)
        and p['battle_assets_verified'] is True and p['passive_pet_ledger_verified'] is True
        and r['ended_offline'] is True and not r['root_action_required'],'Reviewed second battle and passive stat update required')
    offline(r['terminal_state'],288,attempt=287,zones=1,retry=0)
    require(len(r['fights'])==1 and not any(x['path'] in (CORE,SUMMON,RESYNC) for x in r['requests']),'No unresolved economic action')
    fight=r['fights'][0];peaceful(s['world'],fight['before'],cross_entry=True)
    battle_assets(fight['before'],fight['after'],r['events'],fight['settlement_batch'])
    current=r['steps'][-1]['state'];passive_assets(fight['after']['world'],current,r['events'],floor=fight['after']['last_event_id'],revision=fight['after']['world']['pet_roster_revision'])
    return current


def cross_pets(a,b):
    require(set(a)==set(b), 'Full roster must survive entry')
    for key,oldpet in a.items():
        new=b[key];leaf.packet_row(new)
        if oldpet['storage']==1:
            require(leaf.q.matches_transfer_record(oldpet['record_hex'],new['record_hex']), 'Pocket bytes changed outside documented timer')
        else:
            # T616/T618 active fresh67 can replace converted pocket origin/budget.
            raw=bytes.fromhex(oldpet['origin']['record_hex']);fresh=bytes.fromhex(new['record_hex'])
            allowed={0,1,30,61,100,*range(35,61),*range(62,90),*range(96,100)}
            require(all(raw[i]==fresh[i] for i in range(120) if i not in allowed), 'Active raw identity changed')
        aa=leaf.projection(oldpet)['projection']['view'];bb=leaf.projection(new)['projection']['view']
        if oldpet['storage']==0:aa.pop('budget',None);bb.pop('budget',None)
        require(aa==bb, 'Full functional pet assets changed on entry')


def peaceful(reference,s,*,cross_entry=False):
    a={k:deepcopy(reference[k]) for k in FIELDS};b={k:deepcopy(s['world'][k]) for k in FIELDS}
    if cross_entry:
        cross_pets(a['pets'],b['pets']);a['pets']=deepcopy(b['pets'])
        # The original66 does not expose owner XP; never synthesize it on reentry.
        for k in ('experience','base_experience','next_experience'):
            if k not in b['player']:a['player'].pop(k,None)
    for v in (a,b):
        v.pop('map');v['player'].pop('cell');v['player'].pop('entity_id')
    require(a==b, 'Protected full assets changed outside authorized operation')


def passive_assets(reference,s,events,*,floor,revision):
    rows=[e for e in leaf.q.current_events(s,events) if e['id']>floor and e['type']=='owner_pets']
    require(rows and all(e.get('opcode') in (0xbc,0xbd) for e in rows),'Only actual passive BC/BD updates outside battle')
    a={k:deepcopy(reference[k]) for k in FIELDS}
    a['pets']=leaf.pet_ledger(a['pets'],s,events,floor=floor,initial_revision=revision)
    peaceful(a,s);return a


def core_expected(s,drop):
    require(drop and drop['kind']==1 and drop['resource']==21 and s['world']['map']=='023', 'Only newly attributed21 core')
    actual=s['world']['drops'].get(str(drop['id']))
    require(actual and {k:actual[k] for k in drop}==drop, 'Core disappeared/reused/changed generation')
    return deepcopy(drop)


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS, 'Forbidden business POST')
    if path in (LOGIN, SELECT, RESYNC, LOGOUT):return t.expected_post(path,s,epoch,body,plan,level=level)
    require(s['epoch']==epoch and s['phase']=='online' and s['ready'] and s['pending'] is None, 'Exact current epoch required')
    if path==MOVE:
        require(plan and plan.get('actors'), 'Current normal UI bounded motion plan required')
        return dict(epoch=epoch,actors=deepcopy(plan['actors']))
    if path==STOP:return dict(epoch=epoch)
    if path==ATTACK:
        require(plan and plan.get('enemy'), 'Generation-bound live21 required')
        enemy=target(s,plan['enemy']['entity']['key'],previous=plan['enemy']);pet=s['world']['pets']['0:0']
        require(pet['resource']==208 and pet['variant']==0 and pet['hp']>0, 'Live actual208 actor0 required')
        return dict(epoch=epoch,target=enemy['entity']['key'],expected_target=dict(resource=enemy['entity']['resource'],entry_generation=enemy['entry_generation']),actor=0,generation=pet['generation'])
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']), 'Normal UI UUID required')
    if path==SUMMON:
        require(s['world']['map']=='023' and set(s['world']['pets'])=={'1:'+str(i) for i in range(6)}, 'Summon once after route')
        source=s['world']['pets']['1:'+str(SUMMON_SLOT)];require(source['resource']==208 and source['variant']==0 and source['hp']>0,'Current live selected source')
        return dict(epoch=epoch,request_id=body['request_id'],pocket_slot=SUMMON_SLOT,active_slot=0,expected_source=deepcopy(source),expected_target=None)
    require(plan and plan.get('drop'), 'Own current kill drop binding required')
    return dict(epoch=epoch,request_id=body['request_id'],expected=core_expected(s,plan['drop']))


class Budget:
    def __init__(self,max_kills=30):self.counts={};self.ids=set();self.poisoned=False;self.max_kills=max_kills;self.prepared=False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and body==expected and not self.counts.get(LOGOUT), 'Unarmed/changed/closed POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={}, 'Only own login may close')
            else:
                require(not self.poisoned, 'Unknown result: no resend; owned cleanup only')
                if path==LOGIN:require(not self.counts, 'One login only')
                elif path==SELECT:require(self.counts=={LOGIN:1}, 'One slot2 selection')
                else:
                    require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC), 'No replay after recovery')
                    require(n < (MAX_MOVES if path==MOVE else self.max_kills if path in (ATTACK,STOP) else 1), 'Finite action budget')
                    if path in (MOVE,STOP):require(self.counts.get(MOVE,0)+self.counts.get(STOP,0)<MAX_MOVES,'Combined300 movement/stop packet budget')
                    if path==ATTACK:require(not self.counts.get(CORE) and (self.counts.get(SUMMON)==1 or self.prepared),'Only prepared pet before pickup')
                    if path==CORE:require(self.counts.get(ATTACK,0)>0 and not self.counts.get(CORE),'Only one natural pickup')
                if 'request_id' in body:
                    require(body['request_id'] not in self.ids, 'Never reuse action ID');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def attributed_core(before,after,binding,events):
    batch=settlement_batch(after,events,binding=binding,floor=before['last_event_id'],
        initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points'])
    require(batch and batch['complete'], 'Own positive damage and same-target death batch required')
    rows=[e for e in leaf.q.current_events(after,events) if e['id']>before['last_event_id']]
    result=[];death=batch['death']
    for e in rows:
        d=e.get('drop',{})
        if e['type']!='drop' or d.get('kind')!=1 or d.get('resource')!=21:continue
        require(e['id']>death['id'] and 0<=e['bridge_ms']-death['bridge_ms']<=2000
            and distance(d['cell'],death['cell'])<=2 and str(d['id']) not in before['world']['drops']
            and sum(x['type']=='drop' and x['drop']['id']==d['id'] for x in rows)==1, 'Drop must be new unique same-death batch')
        result.append({k:deepcopy(d[k]) for k in ('id','kind','resource','variant','cell','generation')})
    require(len(result)<=1,'Ambiguous21 cores')
    return result,batch


def core_receipt(before,after,body,events):
    op=after['world']['inventory_operation'];drop=body['expected']
    require(after['epoch']==before['epoch']==body['epoch'] and op and op.get('kind')=='pickup_core'
        and op.get('request_id')==body['request_id'] and op.get('drop')==drop and op.get('status')=='confirmed'
        and not op.get('prior_session'), 'Current confirmed core receipt required')
    added=set(after['world']['pets'])-set(before['world']['pets']);require(len(added)==1,'Exactly one new pet')
    key=next(iter(added));pet=after['world']['pets'][key];leaf.packet_row(pet)
    require(pet['storage']==1 and pet['resource']==21, 'Actual full new21 pocket67 required')
    rows=[e for e in events if e.get('epoch')==body['epoch'] and e.get('id',0)>before['last_event_id']]
    require(any(e['type']=='owner_pets' and e.get('opcode')==103 and e.get('pets',{}).get(key)==pet for e in rows)
        and any(e['type']=='pickup' and e.get('actor')=='3:'+str(before['world']['player']['entity_id']) and e.get('drop_id')==drop['id'] for e in rows)
        and any(e['type']=='inventory_operation' and e.get('operation')==op for e in rows), 'Actual67 + own87 + receipt SSE required')
    require(after['packet_counts'].get('zone:send:129',0)==before['packet_counts'].get('zone:send:129',0)+1,'Exactly one81 required')
    return dict(receipt=deepcopy(op),new_key=key,new_pet=deepcopy(pet),opposite_sex_pair=pet['sex']!=before['world']['pets']['1:0']['sex'])


def classify(acquisition,recovered):return 'passed' if acquisition and recovered else 'partial'


def hashes():
    paths=set((ROOT/'gateway').glob('*.py'))|set((ROOT/'web').rglob('*.js'))|set((ROOT/'web').glob('*.css'))
    paths|=set((ROOT/'web').glob('*.json'))|set((ROOT/'web').glob('maps/*/world.json'))|set((ROOT/'tests/browser').glob('*.py'))
    paths|={ROOT/p for p in (*OWN,REPORT,PROOF,PREP_REPORT,PREP_PROOF,ROUTE_REPORT,ROUTE_PROOF,FIRST_BATTLE_REPORT,FIRST_BATTLE_PROOF,RESUME_REPORT,RESUME_PROOF,'web/index.html','gateway/cipher-table.json','tools/map-registered-regions.json','scripts/start.sh')}
    if (ROOT/'assets-manifest.json').is_file():paths.add(ROOT/'assets-manifest.json')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}


def preflight(a):
    require(1<=a.max_kills<=30 and 30<=a.max_seconds<=900,'At most30 attacks/15minutes')
    source=hashes();current=head();reference={k:deepcopy(saved_start()['world'][k]) for k in FIELDS}
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit
        and digest(source)==a.source_digest,'Frozen loaded source differs')
    require(type(a.before_epoch) is int and a.before_epoch>=270 and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease,'Fresh root-attested epoch/PID/lease required')
    for name in ('offline_state','root_lease'):require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Frozen root input differs')
    offline(read(Path(a.offline_state).resolve()),a.before_epoch);lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',baseline_report_sha256=PINS[REPORT])
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T660' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact active root lease required')
    return source,reference


class Run(old.Run):
    def __init__(self,a,source,reference,out):
        super().__init__(a,source,reference,out)
        self.current_map=saved_start()['world']['map'];self.budget=Budget(a.max_kills);self.end=time.monotonic()+a.max_seconds
        self.stage='peaceful';self.active_ready=False
        self.report.update(tool='T660',historical_bindings=PINS,fights=[],acquisition=None,recovery_verified=False,
            limits=['30 attacks/300 moves/900 seconds maximum; no random core is partial.',
                    'Normal057->003->017->059->023; summon208 pocket1 and attack resource21 with pet0 only.',
                    'One newly attributed core only; actual67/own87/receipt; unknown results never resend.',
                    'Actual complete44 on every entry; one recovery; no synthesis or task251.'])
    frozen=adapted(old.Run.frozen,hashes=hashes)
    fresh_gateway=adapted(t.Run.fresh_gateway,offline=offline)
    response=adapted(baseline.Run.response,POSTS=POSTS)
    guard=adapted(old.Run.guard,POSTS=POSTS,expected_post=expected_post)
    observe=paid.Run.observe
    view=adapted(route.Run.view,collision=collision)
    _pace=adapted(old.Run.pace,navigation=navigation)
    _walk=adapted(old.Run.walk,MAX_MOVES=MAX_MOVES,GATES=GATES,navigation=navigation,collision=collision,transition=transition)
    cleanup=adapted(old.Run.cleanup,offline=offline,transport=paid.transport,GATES=GATES,transition=transition)
    def unresolved(self):
        return bool(self.budget.counts.get(CORE) and not self.report['acquisition']
            or self.budget.counts.get(SUMMON) and not self.report.get('summon_confirmed'))
    def audit(self,s):
        paid.transport(s)
        require(not any(s['packet_counts'].get('zone:send:'+str(x),0) for x in (131,152,155,159,160,166,193)),
            'No inventory transfer, skill, NPC, revive, synthesis, quest or query writes')
    def remember(self,s):
        self.reference={k:deepcopy(s['world'][k]) for k in FIELDS}
        self.reference_floor=s['last_event_id'];self.reference_revision=s['world']['pet_roster_revision']
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Error/deadline: cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and s['ready'] is True
            and s['phase']=='online' and s['connected'] is True and s['pending'] is None
            and s['world']['map']==self.current_map,'Exact owned ready entry required')
        w=s['world'];require(w['player']['name']=='1707120702' and w['player']['type']==0
            and w['quests']=={'1':2,'2':2} and all(w[k] is True for k in FIELDS[-3:]),'Full dedicated owner assets required')
        require(w['inventory']==self.reference['inventory'] and w['skills']==self.reference['skills'], 'Unrelated items/equipment/skills changed')
        require(techniques(s)==self.first_techniques,'No synthesis technique changes during hunt')
        if self.stage=='peaceful':
            if self.reference['pets']!=w['pets']:
                self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
                passive_assets(self.reference,s,self.report['events'],floor=self.reference_floor,revision=self.reference_revision)
                self.report.setdefault('passive_pet_updates',[]).append(dict(epoch=s['epoch'],from_id=self.reference_floor,to_id=s['last_event_id']))
                self.remember(s)
            peaceful(self.reference,s)
        collision(s);self.audit(s);return s
    def wait(self,predicate,timeout=20,*,cleanup=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            s=self.state()
            if not cleanup:
                require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline')
                require(s['retry']==self.retry,'Unexpected recovery; no resend')
                require(s['epoch'] in ({self.epoch,self.epoch+1} if self.cross_pending else {self.epoch}), 'Unexpected epoch')
            if predicate(s):return s
            self.page.wait_for_timeout(100)
        raise AssertionError('Bounded wait expired; no retry')
    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch,'Expected fresh entry only')
        peaceful(self.reference,s,cross_entry=True);v=techniques(s)
        if initial:self.first_techniques=v
        else:require(v==self.first_techniques,'44 differs without synthesis')
        m=s['latest'][0];require(m['cell']==m['target']==s['world']['player']['cell']
            and m.get('position_valid') is True and not m.get('position_requires_resync'),'Fresh66 position required')
        if initial:require(s['world']['map']==self.current_map and m['cell'] in saved_owner_path(saved_start()),'Actual saved continuation position')
        self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
        evidence=q.entry_events(s,self.report['events']);evidence['synthesis_techniques']=v
        evidence['actual44']=technique_entry(s,self.report['events'])
        self.report.setdefault('entries',[]).append(evidence);self.remember(s)
        self.entry_pending=False;self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))
    def pace(self,goal,gate=None):
        if not self.active_ready:return self._pace(goal,gate)
        require(gate is None,'Active movement only inside023');s=self.inspect(self.state())
        wait_ms=max(navigation(s,goal,pacing=True)['remaining_ms'],pet_navigation(s,goal)['remaining_ms'])
        until=time.monotonic()+wait_ms/1000+.30
        while time.monotonic()<until:self.inspect(self.state());self.page.wait_for_timeout(100)
        return self.inspect(self.state())
    def canvas_move(self,cell):
        # Read production command target layout; invoke only the normal pointer UI.
        actors=self.page.evaluate('''cell=>{const w=worldPreview,s=w.sim,p=s.player,c={x:cell[0],y:cell[1]},r=s.find(p.segment?p.route[0]:p.cell,c);
          if(r.status!=='ok')throw Error('UI route unavailable');const prior=[...p.history].reverse().concat(r.path.slice(0,-1)).reverse();
          const targets=[c,...s.pets.map(a=>prior[Math.min(a.serverSlot-1,prior.length-1)])];
          return targets.map((p,i)=>({slot:i,generation:w.live.motion.get(i).generation,target:[p.x,p.y]}));}''',cell)
        s=self.state();require([x['slot'] for x in actors]==[m['slot'] for m in s['latest']],'Exact current active motion slots')
        if len(actors)>1:
            require(s['world']['map']=='023' and len(actors)==2,'Joint move only owner/pet0 in023')
            self.plan['pet_path']=pet_paths(s,actors[1]['target'])
        self.plan['actors']=actors
        for attempt in range(3):
            count=len(self.report['requests']);before=self.inspect(self.state())
            prior=self.page.evaluate('()=>{window.t660ClickContext={world:worldPreview.liveWorld,generation:worldPreview.live.generation};return gameplay.selected}')
            try:return old.Run.canvas_move(self,cell)
            except Exception as error:
                ui=self.page.evaluate('''()=>({status:document.getElementById('status').textContent,
                  events:window.t660Pointers||[],selected:gameplay.selected,drop:gameplay.selectedDrop,
                  liveReady:worldPreview.live.ready,pending:worldPreview.live.pending.size,
                  sameContext:window.t660ClickContext.world===worldPreview.liveWorld&&window.t660ClickContext.generation===worldPreview.live.generation})''')
                evidence=dict(target=cell,geometry=self.canvas_geometry(cell),
                    frames=[dict(file=Path(f.filename).name,line=f.lineno,function=f.name) for f in traceback.extract_tb(sys.exc_info()[2])],ui=ui)
                if type(error).__name__=='TimeoutError' and attempt<2 and self.armed==MOVE and undispatched_selection(
                        before,self.state(),count,len(self.report['requests']),prior,ui,self.report['errors']):
                    # Moving monsters may enter the hit box between safe check and mouseup.
                    # This is another pointer selection, never a replayed network request.
                    self.report.setdefault('undispatched_monster_selections',[]).append(evidence);self.safe_save()
                    self.page.wait_for_timeout(250);continue
                self.report['pointer_failure']=evidence;self.safe_save();raise
    def walk(self,goal=None):
        self._walk(goal)
        if self.active_ready:
            row=self.report['walks'][-1];pet=row['plan']['actors'][1]
            self.wait(lambda s:any(m.get('slot')==1 and m.get('request_id')==row['response']['request_id'] for m in s['latest']),timeout=5)
            self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=self.state()['last_event_id'],timeout=3000);self.collect()
            matches=[e for e in self.report['events'] if e.get('type')=='wire_update' and e.get('epoch')==self.epoch
                and e.get('request_id')==row['response']['request_id'] and e.get('slot')==1 and e.get('generation')==pet['generation'] and e.get('target')==pet['target']]
            require(len(matches)==1,'Actual current76 required');row['actual_pet_wire_update']=matches[0];self.save()
    def summon(self):
        s=self.inspect(self.state());self.stage='summon'
        self.panel('pets-panel');self.page.locator('#pet-summon-source').select_option(str(SUMMON_SLOT));self.page.locator('#pet-summon-target').select_option('0')
        self.click('#pet-summon-confirm',SUMMON,s)
        after=self.wait(lambda v:v['world'] and (v['world'].get('pet_operation') or {}).get('status')=='confirmed')
        self.collect();op=after['world']['pet_operation'];body=[r['body'] for r in self.report['requests'] if r['path']==SUMMON][0]
        require(op['request_id']==body['request_id'] and op['kind']=='pet_summon' and op['source_generation']==body['expected_source']['generation'], 'Confirmed current summon receipt')
        unchanged=set(s['world']['pets'])-{'1:'+str(SUMMON_SLOT)}
        require(set(after['world']['pets'])=={'0:0',*unchanged},'Exact single source conversion')
        for key in unchanged:require(after['world']['pets'][key]==s['world']['pets'][key],'Other pocket changed')
        active=after['world']['pets']['0:0'];source=s['world']['pets']['1:'+str(SUMMON_SLOT)]
        require(all(active[k]==source[k] for k in ('resource','name','level','sex','experience','hp','max_hp','equipment_items')), 'Summon actual208 identity/assets')
        require(active['origin']==source['origin'] and active==leaf._rows({'x':leaf.projection(active)})['x'], 'Full actual summon origin/projection required')
        require(any(e['type']=='pet_operation' and e.get('operation')==op for e in self.report['events']),'Actual summon receipt SSE')
        a=deepcopy(s['world']);a['pets']=deepcopy(after['world']['pets']);peaceful(a,after)
        self.active_ready=True;self.report['summon_confirmed']=True;self.report['summon']=dict(before=s,after=after,receipt=op)
        self.remember(after);self.stage='peaceful';self.snapshot('summoned_current208',after)
    def stop(self):
        s=self.inspect(self.state());self.click('#battle-stop',STOP,s)
        self.wait(lambda v:v['world']['combat']['target'] is None)
    def fight(self,binding):
        s=self.inspect(self.state());target(s,binding['entity']['key'],previous=binding)
        proof=pet_paths(s,binding['entity']['cell']);self.plan=dict(enemy=binding);self.stage='battle'
        self.panel('battle-panel');self.page.locator('#owner-attack').uncheck();self.page.locator('#pets-attack').check()
        self.page.locator('#monster-list').select_option(binding['entity']['key'])
        self.snapshot('before_attack',s);self.click('#battle-attack',ATTACK,s)
        until=min(self.end-5,time.monotonic()+25);batch=None
        while time.monotonic()<until:
            after=self.inspect(self.state());self.collect()
            batch=settlement_batch(after,self.report['events'],binding=binding,floor=s['last_event_id'],initial_gold=s['world']['player']['gold'],initial_sp=s['world']['skill_points'])
            if batch and batch['complete'] and after['bridge_ms']>=batch['deadline_ms']:break
            pet=after['world']['pets']['0:0']
            if not batch and (pet['hp']<=0 or after['world']['player']['hp']<=0):break
            self.page.wait_for_timeout(100)
        self.stop();after=self.inspect(self.state());self.collect()
        require(batch and batch['complete'],'No bounded own kill; no second attack')
        cores,batch=attributed_core(s,after,binding,self.report['events']);battle_assets(s,after,self.report['events'],batch)
        self.report['fights'].append(dict(target=binding,before=s,after=after,settlement_batch=batch,kill_verified=True,approach=proof,cores=cores))
        self.remember(after);self.stage='peaceful';self.snapshot('after_kill',after)
        return cores[0] if cores else None
    def acquire(self,drop):
        # Real adjacent75 first: the pickup UI may then send only one81.
        for _ in range(50):
            s=self.inspect(self.state());core_expected(s,drop);m=s['latest'][0]
            if all(distance(p,drop['cell'])<=1 for p in (m['cell'],m['target'])) and distance(m['cell'],m['target'])<=1:break
            goal=adjacent_goal(s,drop['cell'])
            self.walk(goal)
        else:raise AssertionError('Bounded core approach exhausted')
        self.pace(drop['cell']);s=self.inspect(self.state());self.plan=dict(drop=drop);self.stage='core'
        self.panel('battle-panel');self.page.locator('#drop-list').select_option(str(drop['id']))
        self.click('#drop-pickup',CORE,s)
        after=self.wait(lambda v:v['world'] and (v['world'].get('inventory_operation') or {}).get('status') in ('confirmed','rejected','conflict','unconfirmed'))
        self.collect();body=[r['body'] for r in self.report['requests'] if r['path']==CORE][0]
        acquired=core_receipt(s,after,body,self.report['events']);a=deepcopy(s['world']);a['pets'][acquired['new_key']]=acquired['new_pet'];peaceful(a,after)
        self.report['acquisition']=acquired;self.remember(after);self.stage='peaceful'
        self.snapshot('core_acquired',after);self.shot('actual-new-core')
    def recover(self):
        before=self.inspect(self.state());self.collect();self.snapshot('before_resync',before)
        previous=dict(epoch=self.attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;count=len(self.report['requests'])
        result=self.page.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown resync result')
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require([x['path'] for x in self.report['requests'][count:]]==[RESYNC],'No old POST replay')
        require(s['world']['map']=='023' and s['world']['player']['cell'] in saved_owner_path(before),'Actual saved native position')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.gates=0;self.recover_pending=False;self.entry_pending=True;self.entry(s)
        require(s['packet_counts'].get('zone:send:129',0)==0 and s['packet_counts'].get('zone:send:141',0)==0,'No pickup/summon replay')
        require(s['world'].get('inventory_operation') is None
            and s['world'].get('inventory_previous')==before['world'].get('inventory_previous'), 'New snapshot cannot repair old receipts')
        self.report['recovery']=dict(authentication=auth,prior_close=previous,old_inventory_receipt=before['world'].get('inventory_operation'),
            new_inventory_history=s['world'].get('inventory_previous'),no_old_ACK_repair=True,
            unexposed_owner_growth_fields=[k for k in ('experience','base_experience','next_experience') if k in before['world']['player'] and k not in s['world']['player']],
            owner_experience_save_verified=False)
        self.report['recovery_verified']=True;self.snapshot('recovered',s)
    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.gameplay&&!!window.characterSelectionUI&&!!window.petUI')
        self.page.evaluate('''()=>{window.t660Pointers=[];for(const kind of ['pointerdown','pointerup','pointercancel'])
          document.getElementById('world').addEventListener(kind,e=>{window.t660Pointers.push({type:e.type,x:e.clientX,y:e.clientY,time:performance.now()});window.t660Pointers=window.t660Pointers.slice(-12)},true)}''')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.report['raw_capture_boundary']=dict(before_epoch=s['epoch'],first_event_id=s['last_event_id'],gateway_pid=self.args.gateway_pid,
            source_commit=self.args.source_commit,source_digest=digest(self.source),path='var/transition-packets.ndjson',root_archive_required=True)
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=self.reference['player']['level'])
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        while self.current_map!='023':self.walk()
        if '0:0' in self.reference['pets']:
            require(set(self.reference['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'},'Exact resumed active roster')
            self.active_ready=True;self.budget.prepared=True
            self.report['prior_summon_verified']=dict(report=RESUME_REPORT,sha256=sha(ROOT/RESUME_REPORT))
        else:self.summon()
        goals=layer1_goals(self.inspect(self.state()));require(goals,'No collision-reachable layer1 points')
        index=0;seen=set();reason='no_random_core'
        while self.budget.counts.get(ATTACK,0)<self.args.max_kills and time.monotonic()<self.end-90 and self.budget.counts.get(MOVE,0)+self.budget.counts.get(STOP,0)<MAX_MOVES-20:
            s=self.inspect(self.state());pet=s['world']['pets']['0:0']
            if pet['hp']<=pet['max_hp']/2 or s['world']['player']['hp']<=s['world']['player']['max_hp']/2:reason='health_threshold';break
            candidates=[e for e in s['world']['entities'].values() if e.get('kind')==4 and e.get('resource')==21 and e.get('hp',0)>0 and e.get('status')!=1
                and (s['epoch'],e['key'],e['entry_generation']) not in seen]
            candidates.sort(key=lambda e:distance(s['latest'][0]['target'],e['cell']));ready=None
            for e in candidates:
                try:pet_paths(s,e['cell'])
                except (AssertionError,subprocess.SubprocessError):continue
                ready=target(s,e['key']);break
            if ready:
                seen.add((s['epoch'],ready['entity']['key'],ready['entry_generation']));drop=self.fight(ready)
                if drop:self.acquire(drop);reason='core_acquired';break
            else:
                goal=goals[index%len(goals)]
                if distance(s['latest'][0]['target'],goal)<=2:index+=1;self.page.wait_for_timeout(500)
                else:self.walk(goal)
        self.report['stop_reason']=reason
        if self.report['acquisition']:self.recover()
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry);self.report['close_identity']=identity
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry)
        self.owned=False;self.frozen();self.report.update(status=classify(self.report['acquisition'],self.report['recovery_verified']),
            ended_offline=True,normal_close_verified=True,terminal_state=final,source_hashes_stable=True,
            actual_A0_verified=False,raw_replay_verified=False,selected_sql_save_verified=False)
        self.report['raw_capture_boundary'].update(terminal_epoch=final['epoch'],last_event_id=final['last_event_id'],entry_epochs=[e['epoch'] for e in self.report['entries']])


def distance(a,b):return max(abs(a[i]-b[i]) for i in (0,1))


def layer1_goals(s):
    c=collision(s);require(c['map']=='023','023 patrol only');meta=struct.unpack('<65536H',base64.b64decode(c['metadata_b64']));flags=base64.b64decode(c['flags_b64'])
    regions=read(ROOT/'web/maps/023/world.json')['region_metadata']
    require(regions['source_sha256']['map/023.xmp']=='e69a470e51a786ed31355cb2715cc2ef63bc08f2418eb1df0005a1fa0b402543','Original023 region source required')
    at=s['latest'][0]['target'];result=[]
    for region in (r for r in regions['ordered_regions'] if r['label']==1):
        box=[region[k] for k in ('xmin','xmax','ymin','ymax')]
        cells=[[x,y] for x in range(box[0],box[1]+1) for y in range(box[2],box[3]+1) if meta[x*256+y]<100 and not flags[x*256+y]&7]
        cells.sort(key=lambda p:(distance(at,p),p));count=0
        for cell in cells:
            if any(distance(cell,p)<10 for p in result):continue
            try:navigation(s,cell)
            except (AssertionError,subprocess.SubprocessError):continue
            result.append(cell);count+=1
            if count==2:break
    return result


def adjacent_goal(s,cell):
    flags=base64.b64decode(collision(s)['flags_b64'])
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        p=[cell[0]+dx,cell[1]+dy]
        if all(0<=v<256 for v in p) and not flags[p[0]*256+p[1]]&7:
            try:plan=navigation(s,p)
            except (AssertionError,subprocess.SubprocessError):continue
            # UI clicks on a drop select it instead of issuing movement. A
            # partial native segment can end on the drop even for another goal.
            if plan['target']==cell or plan['target']==s['latest'][0]['target']:continue
            return p
    raise AssertionError('No bounded new adjacent core target')


def battle_assets(before,after,events,batch):
    """Replay real ordered combat field families; preserve full unrelated assets."""
    a={k:deepcopy(before['world'][k]) for k in FIELDS};rows=[e for e in leaf.q.current_events(after,events) if e['id']>before['last_event_id']]
    a['pets']=leaf.pet_ledger(a['pets'],after,events,floor=before['last_event_id'],initial_revision=before['world']['pet_roster_revision'])
    rewards=set(batch['reward_event_ids'])
    for e in rows:
        kind=e['type'];p=a['player']
        if kind in ('player_growth','player_stats') and e.get('actor_kind')==3:
            if kind=='player_growth':require(e['id'] in rewards,'Growth outside own settlement')
            keys=('experience','level','free_points','base_experience','next_experience','stats','hp','max_hp') if kind=='player_growth' else ('stats','free_points','budget','hp','max_hp')
            for k in keys:
                if k in e:p[k]=deepcopy(e[k])
        elif kind=='vitals' and e.get('actor_kind')==3:
            require(type(e.get('index')) is int and 0<=e['index']<14,'Known owner stat');p['stats'][e['index']]=e['value']
            if e['index']==10:p['hp']=e['value']
            if e['index']==12:p['max_hp']=e['value']
        elif kind=='gold' and e['gold']!=p['gold']:
            require(e['id'] in rewards and e['gold']>p['gold'],'Only real owned battle gold');p['gold']=e['gold']
        elif kind=='skills_state' and e.get('complete'):
            require(e['skills']==a['skills'],'No changed skills')
            if e['skill_points']!=a['skill_points']:require(e['id'] in rewards and p['level']>before['world']['player']['level'],'Actual level gain forSP')
            a['skill_points']=e['skill_points']
    peaceful(a,after)


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[x.split('=',1)[0] for x in argv if x.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate options refused')
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-synthesis-core-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    p.add_argument('--before-epoch',type=int,default=270);p.add_argument('--gateway-pid',type=int)
    p.add_argument('--max-kills',type=int,default=30);p.add_argument('--max-seconds',type=int,default=900);a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'],'Digest cannot execute');print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'gateway-pid')),'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:
        require(not a.execute_synthesis_core_live,'Preflight cannot execute');print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_synthesis_core_live and a.output,'Explicit execution and fresh output required')
    raw=ROOT/a.output;require(not any(x.is_symlink() for x in (raw,*raw.parents)),'Output symlink refused')
    out=raw.resolve();require(out.parent==ROOT/'var' and out.name.startswith('t660-') and not out.exists(),'Fresh var/t660-* output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','stop_reason','ended_offline','root_action_required','error')}))
    return 0 if run.report['status'] in ('passed','partial') else 1


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as e:print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e))));raise SystemExit(1)
