"""T668 root-only normal UI, one ordinary A0, actual result and resync.
Import/help/digest/tests are offline. No random draw, retry, SQL or fabricated ACK.
Root supplies immutable T666 evidence and a prefix-bound non-auth raw journal.
"""
import argparse
from copy import copy, deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_core_revive_return_live as prior
paid, q, t, old, route, core, leaf = prior.paid, prior.q, prior.t, prior.old, prior.route, prior.core, prior.leaf
ROOT, FIELDS, ORIGIN = prior.ROOT, prior.FIELDS, prior.ORIGIN
sys.path.insert(0, str(ROOT/'gateway'))
from entry import map_entry
from gameplay import inventory_entry
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from pet_synthesis_execution import PetSynthesisIntent
from pet_synthesis_recipes import synthesis_profile
from pet_synthesis_price import quote
from pet_synthesis_technique import parse_synthesis_techniques, validate_synthesis_technique_growth
require, digest, sha, read, head, safe_error = prior.require, prior.digest, prior.sha, prior.read, prior.head, prior.safe_error
adapted, offline = prior.adapted, prior.offline
LOGIN, SELECT, MOVE, RESYNC, LOGOUT = prior.LOGIN, prior.SELECT, prior.MOVE, prior.RESYNC, prior.LOGOUT
OPEN, QUERY, CLOSE = prior.OPEN, prior.QUERY, prior.CLOSE
EXECUTE = '/api/pets/synthesis/execute'
POSTS = {LOGIN, SELECT, MOVE, OPEN, QUERY, EXECUTE, CLOSE, RESYNC, LOGOUT}
MAX_MOVES, GATES, MAPS = 8, {}, ('057',)
OWN = ('tests/browser/test_pet_synthesis_execute_live.py', 'tests/unit/test_pet_synthesis_execute_live_driver.py', 'docs/tasks/T668-synthesis-execute-live.md')
collision = adapted(prior.collision, MAPS=MAPS)
npc = adapted(prior.npc, collision=collision)
service = adapted(prior.service, npc=npc)
query_result = adapted(prior.query_result, service=service)
navigation = adapted(prior.navigation, collision=collision, GATES=GATES)
saved_path = adapted(prior.saved_path, collision=collision)
# Root's capture is already non-auth; only these bodies are copied into artifacts.
RAW_ALLOW = {0x43,0x44,0x66,0x67,0x68,0x75,0x91,0x9c,0xa3,0xbe,0xc2}


def raw_rows(data):
    require(not data or data.endswith(b'\n'), 'Raw capture must end at a flushed record')
    rows = []
    for line in data.splitlines():
        r=json.loads(line); b=bytes.fromhex(r['data'])
        require(set(r)=={'epoch','received_ms','data'} and type(r['epoch']) is int
            and type(r['received_ms']) in (int,float) and b, 'Non-auth raw schema required')
        if b[0] in RAW_ALLOW: rows.append(r)
    return rows


def current_raw(a):
    p=Path(a.raw_capture).resolve(); data=p.read_bytes(); n=a.raw_prefix_bytes
    require(type(n) is int and 0<=n<=len(data) and hashlib.sha256(data[:n]).hexdigest()==a.raw_prefix_sha256
        and (n==0 or data[n-1:n]==b'\n'), 'Root raw prefix changed/truncated')
    return raw_rows(data[n:])


def entry_raw(s, rows):
    rows=[r for r in rows if r['epoch']==s['epoch']]
    entries=[r for r in rows if r['data'].startswith('66')]
    require(len(entries)==1, 'Unique actual new66')
    r=entries[0]; parsed=map_entry(bytes.fromhex(r['data']),r['received_ms']); w=s['world']
    require(parsed['map']==w['map'] and all(parsed['player'][k]==w['player'][k]
        for k in ('name','type','cell','level','gold','free_points','entity_id')), 'Actual66 owner/map/cell/assets mismatch')
    techniques=[parse_synthesis_techniques(bytes.fromhex(r['data'])) for r in rows if r['data'].startswith('44')]
    require(techniques==[core.techniques(s)], 'Unique actual44 full techniques')
    pets=[r for r in rows if r['data'].startswith('67')]
    require(len(pets)==len(w['pets']) and sorted(r['data'][2:] for r in pets)==sorted(p['record_hex'] for p in w['pets'].values()), 'Actual complete entry67 set')
    inventories=[inventory_entry(bytes.fromhex(r['data'])) for r in rows if r['data'].startswith('68')]
    require(inventories==[w['inventory']], 'Actual complete68 inventory and equipment')
    return dict(epoch=s['epoch'],cell=deepcopy(parsed['player']['cell']),actual66=entries[0],pet_count=len(pets),actual44=techniques[0])


def baseline(a):
    rp,pp=Path(a.baseline_report).resolve(),Path(a.baseline_proof).resolve()
    require(sha(rp)==a.baseline_report_sha256 and sha(pp)==a.baseline_proof_sha256,'Frozen T666 files changed')
    r,p=read(rp),read(pp)
    require(r['tool']=='T666' and r['status']=='passed' and r['continuation_mode']=='after_t664_actual01'
        and r['actual_game_server'] is True and r['real_browser'] is True and r['synthetic_events'] is False
        and all(r.get(k) is True for k in ('query_verified','recovery_verified','cancel_zero_POST','cancel_zero_A0','normal_close_verified','ended_offline','protected_assets_verified'))
        and not r.get('root_action_required') and not r.get('errors') and not r.get('actual_A0_verified'), 'Actual passed T666 only; partial cannot authorize A0')
    require(p['status']=='verified_effective_synthesis_query_and_recovery' and p['report_sha256']==a.baseline_report_sha256
        and p['source_commit']==r['source_commit'] and all(p.get(k) is True for k in ('full_assets_recovered','effective_query_verified','cancel_zero_A0','normal_close')), 'Independent root T666 proof required')
    raw=rp.with_name('transition-packets.ndjson');require(sha(raw)==p['raw_sha256'],'Frozen T666 raw changed')
    requests=r['requests']; paths=[x['path'] for x in requests]
    require(set(paths)<= {LOGIN,SELECT,MOVE,OPEN,QUERY,CLOSE,RESYNC,LOGOUT}
        and all(paths.count(x)==1 for x in (LOGIN,SELECT,OPEN,QUERY,CLOSE,RESYNC,LOGOUT))
        and next(x['body'] for x in requests if x['path']==SELECT)['slot']==2
        and next(x['body'] for x in requests if x['path']==SELECT)['name']=='1707120702', 'T666 exact slot2 non-execution path')
    qr=r['query']; require(query_result(qr['after'],qr['body'])['eligible'] and qr['eligible'] is True,'Actual effective bound C2')
    prior.assets(qr['before']['world'],qr['after'])
    raw_evidence=raw_rows(raw.read_bytes()); actual_c2=[x for x in raw_evidence if x['epoch']==qr['after']['epoch'] and x['data'].startswith('c2')]
    expected_c2=bytes((0xc2,*(qr['after']['pet_synthesis_service']['result'][k] for k in prior.RAW_FIELDS))).hex()
    require(len(actual_c2)==1 and actual_c2[0]['data']==expected_c2 and any(e['type']=='pet_synthesis_service'
        and e.get('state',{}).get('result')==qr['after']['pet_synthesis_service']['result']
        for e in prior.rows_since(qr['after'],r['events'],qr['before']['last_event_id'])), 'T666 actual current raw C2 and bound SSE')
    for code in (0x9b,0x9c,0xc1,0xc2):
        require(qr['after']['packet_counts'].get('zone:'+('send:' if code in (0x9b,0xc1) else 'receive:')+str(code),0)==1, 'T666 unique open/query packet counts')
    states=[x['state'] for x in r['steps'] if x['step']=='before_normal_close'];require(len(states)==1,'Unique last recovered T666 state')
    s=states[0]; w=s['world']; identity=r['close_identity']
    offline(r['terminal_state'],s['epoch']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
    require(identity==dict(attempt=s['epoch'],public=s['epoch'],zones=1,retry=s['retry']) and s['ready'] is True
        and s['phase']=='online' and w['map']=='057' and w['player']['name']=='1707120702' and w['player']['type']==0
        and w['player']['level']==15 and w['player']['gold']==2827812 and not w['inventory']['equipment']
        and set(w['pets'])=={'1:'+str(i) for i in range(7)} and len(s['latest'])==1
        and w['inventory']['pocket']['2']['item']==8115 and w['inventory']['pocket']['2']['count']==8, 'Exact recovered seven-pocket slot2 asset baseline')
    for key, expected in (('1:0',(208,17,0,0)),('1:1',(21,9,1,0))):
        pet=w['pets'][key]; require(tuple(pet[k] for k in ('resource','level','sex','variant'))==expected,'Exact directed source pair')
    for pet in w['pets'].values():
        leaf.packet_row(pet);require(pet['equipment_slots']==0 and not any(pet['equipment_items']) and not any(pet['equipment_durations']),'Ordinary pets without equipment')
    prior.assets(qr['after']['world'],s,cross_entry=True)
    require(core.techniques(s)==core.techniques(qr['before']), 'T666 full44 unchanged')
    f=s['pet_synthesis_service'];require(all(f.get(k) is None for k in ('service','pending','result','candidate')) and not f['uncertain'] and s.get('pet_synthesis_operation') is None,'T666 isolated old query')
    q.entry_events(s,r['events']); core.technique_entry(s,r['events']); entry_raw(s,raw_evidence)
    require(s['packet_counts'].get('zone:send:160',0)==0 and r['recovery']['no_old_POST_replay'] is True
        and r['recovery']['full_assets_verified'] is True and r['recovery']['old_query_isolated'] is True,'Recovered assets and no replay')
    return deepcopy(s)


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS,'Forbidden business POST')
    if path!=EXECUTE:
        return adapted(prior.expected_post,POSTS=POSTS,npc=npc,service=service)(path,s,epoch,body,plan,choice,level)
    require(s['epoch']==epoch and s['ready'] is True and s['phase']=='online' and s['pending'] is None,'Owned ready execute entry')
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']),'Normal UI UUID')
    f=s['pet_synthesis_service']; v=service(s); r=f['result']; a,b=s['world']['pets']['1:0'],s['world']['pets']['1:1']
    qb=dict(epoch=epoch,request_id=r['request_id'],expected_service=v,expected_main=a,expected_sub=b)
    require(query_result(s,qb)['eligible'] and s.get('pet_synthesis_operation') is None,'New effective query and no old execution')
    require(tuple(a[k] for k in ('resource','level','sex','variant'))==(208,17,0,0)
        and tuple(b[k] for k in ('resource','level','sex','variant'))==(21,9,1,0)
        and s['world']['player']['gold']==2827812 and not s['world']['inventory']['equipment'],'Exact ordinary directed pair/gold')
    for pet in (a,b):leaf.packet_row(pet)
    price=quote(a['level'],b['level'],v['tax_ratio_raw'])
    require(price and f['candidate']['price_profile']==price['price_profile'] and price['fee']==2600,'Verified original price profile')
    profile=synthesis_profile(a,b,r); require(profile and f['candidate']['profile_id']==profile['profile_id']
        and 1<=r['skill_level']<=10 and core.techniques(s)[r['skill_level']-1]<=9999,'Verified recipe and actual44')
    return dict(epoch=epoch,request_id=body['request_id'],expected_service=deepcopy(v),expected_query=deepcopy(r),main_slot=0,sub_slot=1,
        expected_main=deepcopy(a),expected_sub=deepcopy(b),expected_fee=2600,expected_gold=2827812,expected_profile=profile['profile_id'])


class Budget:
    def __init__(self):self.counts={};self.ids=set();self.poisoned=False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(LOGOUT),'Unarmed/changed/closed POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only owned login may close')
            elif path==RESYNC:
                require(self.counts.get(SELECT)==1 and n==0,'One safe production resync')
            else:
                require(not self.poisoned and not self.counts.get(RESYNC),'Unknown dispatch or recovered intent cannot replay')
                if path==LOGIN:require(not self.counts,'One login')
                elif path==SELECT:require(self.counts=={LOGIN:1},'One slot2 selection')
                else:
                    require(self.counts.get(SELECT)==1 and n<(MAX_MOVES if path==MOVE else 1),'Finite single-action budget')
                    need={MOVE:SELECT,OPEN:SELECT,QUERY:OPEN,EXECUTE:QUERY,CLOSE:QUERY}[path]
                    require(self.counts.get(need)==1,'Prior stage required')
                    if path==MOVE:require(not self.counts.get(OPEN),'No move after open')
                    if path==EXECUTE:require(not self.counts.get(CLOSE),'No execute after close')
                if 'request_id' in body and path!=CLOSE:
                    require(body['request_id'] not in self.ids,'No reused UUID');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def operation_result(before,after,body,events,raw):
    """Replay received raw bodies through the pure model, independently of receipt."""
    require(before['epoch']==after['epoch']==body['epoch'] and body==expected_post(EXECUTE,before,before['epoch'],body),'Frozen current execution intent')
    epoch=before['epoch']; rr=[r for r in raw if r['epoch']==epoch]
    c2=[i for i,r in enumerate(rr) if r['data'].startswith('c2')];require(len(c2)==1,'One actual current C2')
    cut=c2[0]; query=body['expected_query']
    require(rr[cut]['data']==bytes((0xc2,*(query[k] for k in prior.RAW_FIELDS))).hex(),'Actual C2 bytes match frozen query')
    require(before['packet_counts'].get('zone:receive:156',0)==1 and any(e.get('epoch')==epoch and e.get('id',0)<=before['last_event_id']
        and e['type']=='pet_synthesis_service' and e.get('state',{}).get('service')==body['expected_service'] for e in events),'Actual current9C count and tax100 service SSE')
    life=PetLifecycle(epoch)
    for i,r in enumerate(rr[:cut],1):
        if r['data'].startswith('67'):life.apply(bytes.fromhex(r['data']),epoch,i)
    require(_rows(life.snapshot()['records'])==before['world']['pets'] and life.snapshot()['revision']==before['world']['pet_roster_revision'],'Raw seven67 exact execution preimage')
    techs=[parse_synthesis_techniques(bytes.fromhex(r['data'])) for r in rr[:cut] if r['data'].startswith('44')]
    require(techs==[core.techniques(before)],'Actual initial44 preimage')
    profile=synthesis_profile(body['expected_main'],body['expected_sub'],query);profile.pop('profile_id');profile.update({k:query[k] for k in ('min_loss','loss_span')})
    snap=life.snapshot(); model=PetSynthesisIntent(body['request_id'],0,1,life,expected_main=snap['records']['1:0'],expected_sub=snap['records']['1:1'],
        service=body['expected_service'],expected_service=body['expected_service'],profile=profile,fee=2600,gold=body['expected_gold'],sequence=cut+1)
    rows=[e for e in prior.rows_since(after,events,before['last_event_id']) if e['id']<=after['last_event_id']]
    require(all(rows[i]['id']<rows[i+1]['id'] for i in range(len(rows)-1)), 'Strict actual event order')
    owner_sequence=0;last_asset_id=before['last_event_id']
    owner_events=[e for e in rows if e['type']=='owner_pets']; gold_events=[e for e in rows if e['type']=='gold']; consumed=[];gold=body['expected_gold']; result=None; actual_a3=None
    for i,r in enumerate(rr[cut+1:],cut+2):
        b=bytes.fromhex(r['data']);op=b[0]
        if op not in (0x91,0x67,0xbe,0xa3):
            require(op not in (0x44,0x66,0x68,0x43,0xc2,0x9c),'No fresh entry/asset snapshot may repair intent');continue
        require(result is None,'No late economic packet may extend terminal evidence')
        pre=copy(life);old_gold=gold
        if op in (0x91,0x67):
            life.apply(b,epoch,i);require(owner_events,'Missing actual owner SSE');e=owner_events.pop(0)
            require(type(e.get('sequence')) is int and e['sequence']>owner_sequence and e['id']>last_asset_id,'Contiguous owner receive order')
            owner_sequence=e['sequence'];last_asset_id=e['id']
            require(e['opcode']==op and e['received_ms']==r['received_ms'] and e['revision']==life.snapshot()['revision']
                and e['pets']==_rows(life.snapshot()['records']),'Raw owner transition must equal actual continuous SSE')
        elif op==0xbe:
            require(len(b)==5 and gold_events,'Actual BE/gold SSE');gold=int.from_bytes(b[1:],'little');e=gold_events.pop(0)
            require(e['id']>last_asset_id and e['gold']==gold and e['received_ms']==r['received_ms'],'Raw BE matches actual ordered gold SSE');last_asset_id=e['id']
        result=model.observe(b,pre,life,epoch,i,gold_before=old_gold,gold_after=gold);consumed.append(deepcopy(r))
        if op==0xa3:actual_a3=b
    require(result=='confirmed' and actual_a3 is not None and len(actual_a3)==7 and not owner_events and not gold_events,'Complete actual result only; unknown remains unconfirmed')
    techniques=validate_synthesis_technique_growth(core.techniques(before),actual_a3,expected_skill=query['skill_level'])
    require(core.techniques(after)==techniques and any(e['type']=='synthesis_techniques' and e.get('complete') is True and e.get('values')==techniques for e in rows),'Actual A3 technique projection')
    expected={k:deepcopy(before['world'][k]) for k in FIELDS};expected['pets']=_rows(life.snapshot()['records']);expected['player']['gold']=gold
    prior.assets(expected,after)
    require(not any(e['type'] in ('inventory_delta','inventory_operation','player_growth','skills_state','quests_state') for e in rows),'No non-target asset event during execution')
    op=after['pet_synthesis_operation']; outcome='failure' if model.evidence()['result']['outcome']=='random_failure' else 'success'
    wanted={**model.public(),'status':'confirmed','evidence':model.evidence(),'outcome':outcome,'synthesis_techniques_before':core.techniques(before),'synthesis_techniques_after':techniques,'technique_growth_verified':True}
    require(op==wanted and any(e['type']=='pet_synthesis_operation' and e.get('operation')==op and e['id']>last_asset_id for e in rows),'Actual current receipt must equal independent result')
    for code,n in ((160,1),(163,1),(190,1),(145,sum(r['data'].startswith('91') for r in consumed)),(103,sum(r['data'].startswith('67') for r in consumed))):
        key='zone:'+('send:' if code==160 else 'receive:')+str(code)
        require(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)==n,'Exact current economic packet delta')
    return dict(receipt=deepcopy(op),raw=consumed,independent_model_verified=True,techniques=techniques)


def hashes():
    source=prior.hashes();source.update({p:sha(ROOT/p) for p in OWN});return dict(sorted(source.items()))


def preflight(a):
    require(30<=a.max_seconds<=600,'Maximum600 seconds');source=hashes();current=head();s=baseline(a)
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit and digest(source)==a.source_digest,'Frozen loaded source differs')
    require(type(a.before_epoch) is int and a.before_epoch>s['epoch'] and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease,'Fresh epoch/PID/root lease')
    for name in ('offline_state','root_lease'):require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Frozen root attestation changed')
    offline(read(Path(a.offline_state).resolve()),a.before_epoch);lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',source_commit=current,loaded_gateway_commit=current,
        source_digest=a.source_digest,gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',baseline_report_sha256=a.baseline_report_sha256,baseline_proof_sha256=a.baseline_proof_sha256,
        raw_capture=str(Path(a.raw_capture).resolve()),raw_prefix_bytes=a.raw_prefix_bytes,raw_prefix_sha256=a.raw_prefix_sha256)
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T668' in lease.get('purpose','') and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact active root lease')
    require(current_raw(a)==[],'Fresh raw boundary must precede this login')
    return source,s


class Run(prior.Run):
    def __init__(self,a,source,baseline_state,out):
        q.Run.__init__(self,a,source,{k:deepcopy(baseline_state['world'][k]) for k in FIELDS},out)
        self.baseline_state=deepcopy(baseline_state);self.reference_state=deepcopy(baseline_state);self.first_techniques=core.techniques(baseline_state)
        self.budget=Budget();self.current_map='057';self.gates=0;self.cross_pending=False;self.gate_before=None;self.auth_cleanup_proof=None
        self.entry_pending=True;self.stage='preflight';self.end=time.monotonic()+a.max_seconds;self.continuation=True
        self.report.update(tool='T668',query_verified=False,execution_verified=False,recovery_verified=False,raw_replay_verified=False,actual_A0_verified=False,
            baseline_report_sha256=a.baseline_report_sha256,baseline_proof_sha256=a.baseline_proof_sha256,
            limits=['One normal UI A0; at most eight owner canvas movements to current NPC28; no query or execution retry.',
                'Only actual91/67/BE/fullA3 and actual44/A3 growth may confirm; success or random failure accepted.',
                'Unknown stays unconfirmed; only owned safe recovery/close. No SQL, serial or crash-durability claim.'])
    def frozen(self):
        adapted(old.Run.frozen,hashes=hashes)(self)
        require(sha(Path(self.args.baseline_report).resolve())==self.args.baseline_report_sha256
            and sha(Path(self.args.baseline_proof).resolve())==self.args.baseline_proof_sha256,'Frozen baseline changed')
        current_raw(self.args)
    guard=adapted(old.Run.guard,POSTS=POSTS,expected_post=expected_post)
    response=adapted(core.baseline.Run.response,POSTS=POSTS)
    view=adapted(route.Run.view,collision=collision)
    pace=adapted(old.Run.pace,navigation=navigation)
    navigation_plan=adapted(prior.Run.navigation_plan,navigation=navigation)
    def walk(self,goal=None):
        require(goal is not None,'T668 only approaches the current NPC; no map gate')
        return adapted(old.Run.walk,MAX_MOVES=MAX_MOVES,GATES=GATES,navigation=self.navigation_plan,collision=collision)(self,goal)
    cleanup=adapted(paid.Run.cleanup,offline=offline,transport=paid.transport,GATES=GATES)
    def unresolved(self):return bool(self.budget.counts.get(EXECUTE) and not self.report['execution_verified'])
    def audit(self,s):
        tr=paid.transport(s);c=s['packet_counts'];recovered=self.report.get('resync_started',False)
        require(tr['zone_connections']==1 and not tr['handoffs'],'One current057 zone only')
        count=lambda p:0 if recovered else self.budget.counts.get(p,0)
        expected={'login:send:10':1,'login:send:21':1,'login:send:27':1,'manager:send:0':1,'manager:send:2':1,'manager:send:6':1,
            'zone:send:100':1,'zone:send:105':1,'zone:send:114':count(MOVE),'zone:send:155':count(OPEN),'zone:send:193':count(QUERY),'zone:send:160':count(EXECUTE)}
        for k,n in c.items():
            if ':send:' not in k or not n:continue
            if k=='zone:send:None':require(type(n) is int and 0<=n<=40,'Finite heartbeats')
            else:require(k in expected and n==expected[k],'Unexpected transport write')
        for op in (0x66,0x68,0x43,0x44):require(c.get('zone:receive:'+str(op),0)==1,'One complete entry66/68/43/44')
        if recovered or not count(EXECUTE):require(c.get('zone:receive:103',0)==len(self.reference['pets']) and c.get('zone:receive:163',0)==0,'No stale result/new pet replay')
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Error/deadline: safe close only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and s['ready'] is True
            and s['phase']=='online' and s['connected'] is True and s['pending'] is None and s['world']['map']=='057','Exact owned ready entry')
        w=s['world'];require(w['player']['name']=='1707120702' and w['player']['type']==0 and w['player']['level']==15
            and all(w[k] is True for k in FIELDS[-3:]) and len(s['latest'])==1 and not w['pickup_pending'] and not w['combat']['target']
            and s['quest_action']==dict(operation=None,candidate=None) and not s['npc_session']['dialog'] and not s['npc_session']['pending'] and not s['npc_session'].get('uncertain'),'Peaceful full owner assets')
        prior.assets(self.reference,s);require(core.techniques(s)==self.first_techniques,'Complete expected techniques');collision(s);self.audit(s);return s
    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch,'Expected new entry only');prior.assets(self.reference,s,cross_entry=True)
        require(core.techniques(s)==self.first_techniques,'New44 must match actual previous result')
        m=prior.owner(s);require(m['cell']==m['target']==s['world']['player']['cell'] and m['position_valid'] is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Actual fresh66 owner position')
        # The fresh server66 establishes position; a prior saved cell is evidence, not a guessed target.
        if initial:require(s['world']['map']=='057','Fresh actual057 required')
        self.sync_events(s);ev=q.entry_events(s,self.report['events']);ev['actual44']=core.technique_entry(s,self.report['events']);ev['raw']=entry_raw(s,current_raw(self.args))
        rows=[e for e in self.report['events'] if e.get('epoch')==s['epoch'] and e['type']=='owner_pets' and e.get('opcode')==0x67]
        require(len(rows)==len(s['world']['pets']) and rows[-1]['pets']==s['world']['pets'],'Complete actual new67 event set')
        for pet in s['world']['pets'].values():leaf.packet_row(pet)
        self.report.setdefault('entries',[]).append(ev);self.remember(s);self.entry_pending=False;self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))
    def approach(self):
        for _ in range(MAX_MOVES+1):
            s=self.inspect(self.state());n=npc(s,near=False)
            try:npc(s)
            except AssertionError:
                require(self.budget.counts.get(MOVE,0)<MAX_MOVES,'Bounded approach exhausted');self.walk(n['cell'])
            else:return
    def query(self):
        self.stage='current_open_query';s=self.inspect(self.state());n=npc(s);self.panel('pet-synthesis-panel')
        self.page.locator('#pet-synthesis-list').select_option(n['key']);self.click('#pet-synthesis-open',OPEN,s)
        s=self.wait(lambda v:bool(v['pet_synthesis_service']['service']));self.inspect(s);service(s)
        for key,slot in (('main','0'),('sub','1')):self.page.locator('#pet-synthesis-'+key).select_option(slot)
        self.page.wait_for_function('()=>!document.getElementById("pet-synthesis-query").disabled')
        before=self.inspect(self.state());self.click('#pet-synthesis-query',QUERY,before)
        body=next(r['body'] for r in self.report['requests'] if r['path']==QUERY)
        after=self.wait(lambda v:v['pet_synthesis_service']['result'] is not None,timeout=12);self.sync_events(after);result=query_result(after,body);self.inspect(after)
        require(any(e['type']=='pet_synthesis_service' and e.get('state',{}).get('result')==result['result'] for e in prior.rows_since(after,self.report['events'],before['last_event_id'])),'Current C2 SSE')
        for code in (0x9b,0x9c,0xc1,0xc2):require(after['packet_counts'].get('zone:'+('send:' if code in (0x9b,0xc1) else 'receive:')+str(code),0)==1,'One current open/query packet')
        self.report['query']=dict(before=before,after=after,body=body,**result);self.report['query_verified']=True;self.snapshot('query_result',after);self.shot('query-result')
        if not result['eligible']:
            self.report['partial_reason']='actual_C2_unavailable';return False
        return True
    def synthesize(self):
        self.stage='normal_execution_preview';self.page.locator('#pet-synthesis-execute').click()
        self.page.wait_for_function('()=>!document.getElementById("pet-synthesis-confirm").disabled')
        text=self.page.locator('#pet-synthesis-execution-preview').inner_text()
        require(all(x in text for x in ('主宠槽 0','副宠槽 1','2600 GP','2827812 GP','本次不使用辅助物品。','成功后两只原宠被新宠替换','随机失败仍扣费','降级、死亡或消失')),'Normal material-free dual-outcome preview')
        before=self.inspect(self.state());self.snapshot('before_execution',before);self.shot('execution-preview');self.stage='single_A0'
        self.report['execution']=dict(before=before,status='unconfirmed');self.save()
        self.click('#pet-synthesis-confirm',EXECUTE,before)
        body=next(r['body'] for r in self.report['requests'] if r['path']==EXECUTE);self.report['execution']['body']=body;self.save()
        after=self.wait(lambda v:(v.get('pet_synthesis_operation') or {}).get('status') in ('confirmed','rejected','conflict','unconfirmed'),timeout=12)
        self.sync_events(after);self.report['execution']['after']=after;self.report['execution']['observed_receipt']=deepcopy(after.get('pet_synthesis_operation'));self.save()
        evidence=operation_result(before,after,body,self.report['events'],current_raw(self.args))
        self.report['execution'].update(evidence,status='confirmed');self.report.update(execution_verified=True,raw_replay_verified=True,actual_A0_verified=True)
        self.first_techniques=evidence['techniques'];self.remember(after);self.inspect(after)
        self.page.wait_for_function('()=>document.getElementById("pet-synthesis-execution-status").textContent.includes("服务器已完整确认")')
        self.snapshot('execution_confirmed',after);self.shot('execution-confirmed')
    def recover(self):
        self.stage='production_resync';before=self.inspect(self.state());self.sync_events(before);self.snapshot('before_resync',before)
        prior_op=deepcopy(before.get('pet_synthesis_operation'));previous=dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;count=len(self.report['requests'])
        result=self.page.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown owned resync')
        self.report['resync_started']=True;s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require([r['path'] for r in self.report['requests'][count:]]==[RESYNC] and s['world']['map']=='057' and s['world']['player']['cell'] in saved_path(before),'New66 saved position, no POST replay')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.gates=0;self.recover_pending=False;self.entry_pending=True;self.entry(s)
        f=s['pet_synthesis_service'];require(all(f.get(k) is None for k in ('service','pending','result','candidate')) and not f['uncertain'],'Old service/query/choice isolated')
        require(s.get('pet_synthesis_operation')==(dict(prior_op,prior_session=True) if prior_op else None)
            and s.get('pet_synthesis_operations')==[], 'Old receipt unchanged, no new intent or ACK')
        self.panel('pet-synthesis-panel');self.page.wait_for_function('()=>document.getElementById("pet-synthesis-main").value===""&&document.getElementById("pet-synthesis-sub").value===""&&document.getElementById("pet-synthesis-confirm").disabled')
        self.report['recovery']=dict(authentication=auth,prior_close=previous,no_old_POST_replay=True,full_assets_verified=True,actual44_verified=True,old_receipt_not_upgraded=True,selected_sql_save_verified=False)
        self.report['recovery_verified']=True;self.snapshot('recovered',s);self.shot('execution-recovered')
    def normal(self):
        self.stage='fresh_gateway_authentication';self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.characterSelectionUI&&!!window.petSynthesisUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.report['raw_capture_boundary']=dict(path=str(Path(self.args.raw_capture).resolve()),prefix_bytes=self.args.raw_prefix_bytes,prefix_sha256=self.args.raw_prefix_sha256,before_epoch=s['epoch'],first_event_id=s['last_event_id'])
        self.click('#character-login',LOGIN,s);s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s);expected_post(SELECT,s,self.epoch,{},level=15)
        self.page.locator('#character-selection input[type="radio"][value="2"]').check();self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True);self.approach()
        if self.query():self.synthesize()
        self.stage='close_service';self.click('#pet-synthesis-close',CLOSE,self.inspect(self.state()))
        self.inspect(self.wait(lambda v:v['pet_synthesis_service']['service'] is None and v['pet_synthesis_service']['pending'] is None));self.recover()
        self.stage='normal_owned_logout';before=self.inspect(self.state());self.sync_events(before);self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=1,retry=self.retry);self.report['close_identity']=identity
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=1,retry=self.retry);self.owned=False;self.frozen()
        rows=current_raw(self.args);(self.out/'transition-packets.ndjson').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        self.report.update(status='passed' if self.report['execution_verified'] else 'partial',ended_offline=True,normal_close_verified=True,terminal_state=final,
            protected_assets_verified=True,source_hashes_stable=True,selected_sql_save_verified=False,raw_sha256=sha(self.out/'transition-packets.ndjson'))


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[x.split('=',1)[0] for x in argv if x.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate options refused');p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-synthesis-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256',
        'baseline-report','baseline-report-sha256','baseline-proof','baseline-proof-sha256','raw-capture','raw-prefix-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in ('before-epoch','gateway-pid','raw-prefix-bytes'):p.add_argument('--'+n,type=int)
    p.add_argument('--max-seconds',type=int,default=600);a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'],'Digest cannot execute');print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'before-epoch','gateway-pid','raw-prefix-bytes')),'Complete root attestations required');source,s=preflight(a)
    if a.preflight_only:
        require(not a.execute_synthesis_live,'Preflight cannot execute');print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_synthesis_live and a.output,'Explicit execution/fresh output required');raw=ROOT/a.output
    require(not any(x.is_symlink() for x in (raw,*raw.parents)),'No output symlinks');out=raw.resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t668-') and not out.exists(),'Fresh var/t668-* only');out.mkdir(parents=True,exist_ok=False)
    run=Run(a,source,s,out);run.save();run.execute();print(json.dumps({k:run.report.get(k) for k in ('status','partial_reason','ended_offline','root_action_required','error')}))
    return 0 if run.report['status'] in ('passed','partial') else 1


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as e:print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e))));raise SystemExit(1)
