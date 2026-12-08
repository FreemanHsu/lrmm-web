"""T641 root-only single paid revive; import/help/digest/tests are offline.
Normal canvas023->059->017->003->057/resource28, cancel, one9F, refresh,
one owned resync and close. Actual evidence/raw capture is root's responsibility.
"""
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from types import FunctionType
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_map023_npc_live as old
import test_pet_revive_scroll_live as scroll
q,t,route=old.q,old.t,old.route
ROOT=old.ROOT
require,digest,sha,read,head,safe_error=q.require,q.digest,q.sha,q.read,q.head,q.safe_error
FIELDS=q.FIELDS
PROFILE=q.PROFILE
LOGIN,SELECT,MOVE,RESYNC,LOGOUT=q.LOGIN,q.SELECT,q.MOVE,q.RESYNC,q.LOGOUT
ORIGIN=q.ORIGIN
OPEN,CLOSE,PAY='/api/pets/revive/open','/api/pets/revive/close','/api/pets/revive/one'
POSTS={LOGIN,SELECT,MOVE,RESYNC,LOGOUT,OPEN,CLOSE,PAY}
MAX_MOVES=240
GATES={'023':(101,[228,233,63,70],'059'),'059':(102,[71,78,232,233],'017'),
       '017':(102,[26,30,132,143],'003'),'003':(103,[19,21,179,187],'057')}
MAPS=(*GATES,'057')
REPORT='docs/evidence/t639-map023-npc-actual01/report.json'
PROOF='docs/evidence/t639-root-verification-01.json'
TERMINAL='docs/evidence/t639-offline-final-state-01.json'
PINS={REPORT:'65324162a425de6ec5aa7fc36740a70bab525b30a6dac84f6018de9acce44cc1',
 PROOF:'0e984248f89690f82b1ccbd0bca6ffc9cab713c14f7cc3df9c24a620b38afa76',
 TERMINAL:'928bb286a50b7745befc961888f0cdcfa99ba8219f48b0b11f6958b7001dad6c'}
QUOTE_PROFILE='t343-original-libm-levels-16-35-38-tax-u8-v1'
BASES={16:1024,35:7247,38:8901}


def adapted(fn, **bindings):
    """Reuse audited code with explicit isolated globals, never patch old modules."""
    namespace=dict(fn.__globals__);namespace.update(bindings)
    result=FunctionType(fn.__code__,namespace,fn.__name__,fn.__defaults__,fn.__closure__)
    result.__kwdefaults__=fn.__kwdefaults__
    return result

def offline(s, epoch, *, attempt=None, zones=0, retry=0):
    require(type(epoch) is int and type(retry) is int and s['mode'] == 'standalone'
        and type(s['epoch']) is int and s['epoch'] == epoch and s['phase'] == 'offline'
        and type(s['retry']) is int and s['retry'] == retry and s['ready'] is False and s['connected'] is False
        and s['world'] is None and s['pending'] is None and s['character_selection'] is None
        and s['transport']['zone_connections'] == 0 and not s['transport']['handoffs'], 'Exact offline state required')
    if attempt is None:
        require(s['transport']['last_close'] is None, 'Fresh gateway must not inherit previous connection close')
    else:
        require(type(attempt) is int and 0 < attempt < epoch and type(zones) is int and 0 <= zones <= 5
            and s['transport']['last_close'] == dict(epoch=attempt, complete=True, roles=['login','manager']+['zone']*zones),
            'Close must match actual connection attempt and ordered Zone connections')

def collision(s):
    c = s['world']['map_collision']
    require(c['schema'] == 1 and c['status'] == 'active' and c['map'] == s['world']['map']
        and c['map'] in MAPS and c['epoch'] == s['epoch'] and c['profile'] == PROFILE
        and c['complete'] is False and c['scope'] == 'static_regions_and_observed_npc_primary'
        and c['width'] == c['height'] == 256, 'Current entry collision required')
    require(len(base64.b64decode(c['flags_b64'],validate=True)) == 65536
        and len(base64.b64decode(c['metadata_b64'],validate=True)) == 131072, 'Complete collision arrays required')
    return c

def transport(s):
    t=s['transport'];h=t['handoffs'];require(type(t['zone_connections']) is int
        and 1<=t['zone_connections']<=5 and len(h)==t['zone_connections']-1
        and t['zone_port'] in (20167,20168),'Bounded configured Zone chain required')
    for i,row in enumerate(h):
        require(set(row)=={'from_port','to_port','received_ms','authenticated_ms'}
            and {row['from_port'],row['to_port']}=={20167,20168}
            and type(row['received_ms']) in (int,float) and type(row['authenticated_ms']) in (int,float)
            and 0<row['received_ms']<=row['authenticated_ms']
            and (i==0 or row['from_port']==h[i-1]['to_port'] and row['received_ms']>=h[i-1]['authenticated_ms']),
            'Authenticated ordered configured handoff required')
    require(not h or h[-1]['to_port']==t['zone_port'],'Current port must match handoff')
    return t

transition=adapted(t.transition,GATES=GATES,collision=collision,transport=transport)
saved_path=adapted(t.saved_path,collision=collision)
def navigation(s, goal, *, gate=None, pacing=False):
    c = collision(s); m = s['latest'][0]; elapsed=s['bridge_ms']-m['received_ms']
    require(gate is None or c['map'] in GATES and gate==GATES[c['map']][0],'Only declared current gate allowed')
    require(s['pending'] is None and m.get('position_valid') is True and not m.get('position_requires_resync')
        and 0 <= elapsed <= 600000 and type(m['budget']) is int and 1 <= m['budget'] <= 32, 'Current motion required')
    data=dict(flags=c['flags_b64'],metadata=c['metadata_b64'],motion=m,elapsed_ms=elapsed,pacing=pacing,
        goal=goal,map=c['map'],gate=gate,approach=gate is None and c['map']=='057',gate_bounds=GATES[c['map']][1] if gate else None)
    result=json.loads(subprocess.check_output(['node','-e',t.NAV],input=json.dumps(data),cwd=ROOT,text=True,stderr=subprocess.PIPE,timeout=5))
    require(0 <= result['remaining_ms'] <= 12000, 'Bounded pacing required')
    if not pacing:
        require(2 <= len(result['path']) <= 17 and result['path'][0] == result['planning_cell']
            and result['path'][-1] == result['target'] and result['target'] not in result['reported_path'], 'New finite path required')
    return result

def historical():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Pinned T639 evidence changed')
    r,p=read(ROOT/REPORT),read(ROOT/PROOF)
    require(r['status']=='passed' and r['tool']=='T639' and r['actual_game_server'] is True
        and r['real_browser'] is True and r['synthetic_events'] is False and not r['errors']
        and r['normal_close_verified'] and p['report_sha256']==PINS[REPORT], 'Verified T639 actual baseline required')
    offline(read(ROOT/TERMINAL),257,attempt=256,zones=1,retry=1)
    rows=[v['state'] for v in r['steps'] if v['step']=='before_normal_close'];require(len(rows)==1,'Unique historical final state')
    s=rows[0];w=s['world']
    require(s['epoch']==256 and w['map']=='023' and w['player']['cell']==[173,69]
        and w['player']['name']=='1707120702' and w['player']['gold']==1719915 and w['player']['level']==14
        and w['pets']['1:1']['variant']==1 and w['pets']['1:1']['level']==16,'Exact saved T639 target required')
    ref={k:deepcopy(w[k]) for k in FIELDS};assets(ref,s);return ref


def saved_pets(before,after):
    """All fresh67 bytes: only paid state byte and T373 timer may differ."""
    a=deepcopy(before);target=a['1:1']
    if target.get('provenance')=='revive':
        require(target['variant']==0 and target['stats'][10:12]==target['stats'][12:14],'Full paid projection required')
        raw=bytearray.fromhex(target['record_hex']);require(raw[30]==1,'Original dead packet required');raw[30]=0
        from owner_pet_session import _rows
        from pet_view import PetView
        a['1:1']=_rows({'1:1':dict(generation=target['generation'],projection=PetView.from_packet(b'\x67'+raw).public())})['1:1']
        # Offline comparison only; never installed in gateway/world or sent.
    return q.cross_entry_pets(a,after)


def assets(reference,s,*,cross_entry=False):
    w=s['world'];a={k:deepcopy(reference[k]) for k in FIELDS};b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map'] in MAPS and all(w[k] is True for k in FIELDS[-3:]) and len(s['latest'])==1
        and s['latest'][0]['slot']==0 and not w['pickup_pending'] and not w['combat']['target']
        and w['quests']=={'1':2,'2':2},'Complete peaceful assets required')
    own='3:'+str(w['player']['entity_id'])
    require(not any(own in (e.get('source'),e.get('target')) for e in w['combat'].get('events',[])),'Owner attack even zero damage stops run')
    require(s['quest_action']==dict(operation=None,candidate=None) and not s['npc_session']['dialog']
        and not s['npc_session']['pending'] and not s['npc_session'].get('uncertain'),'No NPC251/task operations')
    require(all(w.get(k) is None for k in ('skill_operation','shop_operation','pet_operation','inventory_operation')),'No unrelated operations')
    prior=w.get('inventory_previous');require(prior is None or prior['operation']['status']=='unconfirmed','Old swap cannot gain ACK')
    if cross_entry:saved_pets(a['pets'],b['pets']);a['pets']=deepcopy(b['pets'])
    for v in (a,b):v.pop('map');v['player'].pop('cell');v['player'].pop('entity_id')
    candidates=[a]
    if '_payment' in reference:
        require(not cross_entry,'Pending payment cannot cross entry as success')
        debit=deepcopy(a);debit['player']['gold']-=reference['_payment'];candidates.append(debit)
        full=deepcopy(debit);full['pets']['1:1']=scroll.revived_row(a['pets']['1:1']);candidates.append(full)
    require(any(digest(v)==digest(b) for v in candidates),'Protected full assets changed');return w


def npc(s,*,near=False,allow_missing=False):
    require(s['world']['map']=='057','Current057 resource28 only')
    cap=s['pet_revive_capabilities'].get('28',{})
    require(all(cap.get(k)==v for k,v in dict(map='057',open=True,read_only=False,single_revive=True).items()),'Paid service capability required')
    rows=[e for e in s['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==28]
    require(len(rows)<=1,'Ambiguous resource28')
    if not rows and allow_missing:return None
    require(len(rows)==1,'Current resource28 absent');n=rows[0]
    require(type(n['id']) is int and 0<=n['id']<=63 and n['key']=='5:'+str(n['id'])
        and type(n['entry_generation']) is int and n['entry_generation']>0,'Fresh keyed resource28 required')
    if near:require(q.reported_near(s['latest'][0],n['cell'],16,base64.b64decode(collision(s)['flags_b64']),256,256),'Reported distance16 required')
    return deepcopy(n)


def quotes(s):
    flow=s['pet_revive_service'];service=flow['service'];n=npc(s,near=True)
    require(service and service['service']=='pet_revive' and service['npc']==n['id'] and service['resource']==28
        and service['mode']==0 and type(service['revision']) is int and service['revision']>0
        and flow['pending'] is None and not flow['uncertain'],'Current9C service required')
    tax=service['tax_ratio_raw'];require(type(tax) is int and 0<=tax<=255,'Actual u8 tax required')
    expected=[]
    for slot in range(1,6):
        row=s['world']['pets']['1:'+str(slot)]
        require(row['variant']==1 and row['stats_current'] is True and row['level'] in BASES,'Complete dead quote source required')
        fee=(BASES[row['level']]*tax+50)//100
        expected.append(dict(pocket_slot=slot,source_generation=row['generation'],level=row['level'],fee=fee,
            price_profile=QUOTE_PROFILE,affordable=s['world']['player']['gold']>=fee))
    require(s['world']['pets']['1:0']['variant']==0 and digest(flow['quotes'])==digest(expected)
        and all(x['affordable'] for x in expected),'Exactly five affordable quotes, living slot0 excluded')
    return expected


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS,'Forbidden business POST')
    if path in (LOGIN,SELECT,MOVE,RESYNC,LOGOUT):return t.expected_post(path,s,epoch,body,plan,level=level)
    require(s['epoch']==epoch and s['ready'] and s['phase']=='online','Current ready entry required')
    if path==CLOSE:return dict(epoch=epoch,request_id=s['pet_revive_service']['service']['request_id'])
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']),'Normal UI UUID required')
    n=npc(s,near=True)
    if path==OPEN:
        require(not s['pet_revive_service']['service'] and not s['pet_revive_service']['pending']
            and not s['pet_revive_service']['uncertain'],'Single fresh service open required')
        return dict(epoch=epoch,request_id=body['request_id'],npc_key=n['key'],expected_resource=28)
    fee=quotes(s)[0]['fee'];require(fee>0,'Zero tax is not a paid sample')
    return dict(epoch=epoch,request_id=body['request_id'],pocket_slot=1,expected_source=deepcopy(s['world']['pets']['1:1']),
        expected_service=deepcopy(s['pet_revive_service']['service']),expected_fee=fee,expected_gold=s['world']['player']['gold'])


class Budget:
    def __init__(self):self.counts={};self.poisoned=False;self.ids=set()
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(LOGOUT),'Changed/unarmed/closed POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only owned close')
            else:
                require(not self.poisoned,'Unknown delivery: cleanup only')
                if path==LOGIN:require(not self.counts,'Only one login')
                elif path==SELECT:require(self.counts=={LOGIN:1},'Only one slot selection')
                else:
                    require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC),'No replay after recovery')
                    require(n<(MAX_MOVES if path==MOVE else 1),'Finite move/single operation budget')
                    if path==MOVE:require(not self.counts.get(OPEN),'No moves after service query')
                    if path==PAY:require(self.counts.get(OPEN)==1 and not self.counts.get(CLOSE),'Only current open payment')
                    if path==CLOSE:require(self.counts.get(PAY)==1,'Close after unique payment only')
                    if path==RESYNC:require(self.counts.get(CLOSE)==1,'One postpayment recovery')
                if path in (OPEN,PAY):
                    require(body['request_id'] not in self.ids,'UUID reuse forbidden');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def payment_receipt(s,body):
    v=body['expected_service']
    expected=dict(kind='pet_revive',request_id=body['request_id'],pocket_slot=1,
        source_generation=body['expected_source']['generation'],epoch=body['epoch'],npc=v['npc'],resource=28,
        tax_ratio_raw=v['tax_ratio_raw'],service_request_id=v['request_id'],service_revision=v['revision'],
        fee=body['expected_fee'],gold_before=body['expected_gold'],status='confirmed')
    rows=[x for x in s.get('pet_revive_operations',[]) if x.get('request_id')==body['request_id']]
    require(s['pet_revive_operation']==expected and rows==[expected],'Current authoritative full confirmed receipt required')
    return expected


def payment_events(before,after,body,events):
    op=payment_receipt(after,body)
    rows=[e for e in events if e.get('epoch')==body['epoch'] and e.get('id',0)>before['last_event_id']]
    gold=[e for e in rows if e['type']=='gold' and e.get('gold')==body['expected_gold']-body['expected_fee']]
    owner=[e for e in rows if e['type']=='owner_pets' and e.get('opcode')==164]
    receipts=[e for e in rows if e['type']=='pet_revive_operation' and e.get('operation')==op]
    require(gold and len(owner)==1 and receipts and gold[0]['id']<owner[0]['id']<receipts[-1]['id'],
        'Actual ordered BE gold, owner A4, confirmed SSE required')
    return dict(gold=gold,owner_a4=owner[0],confirmed=receipts[-1])


def hashes():
    result=old.hashes()
    # Freeze full browser import closure, including scroll decoder legacy imports.
    for p in (ROOT/'tests/browser').glob('*.py'):result[p.relative_to(ROOT).as_posix()]=sha(p)
    for name in (*PINS,'tests/unit/test_pet_revive_payment_live_driver.py','docs/tasks/T641-paid-revive-live.md'):result[name]=sha(ROOT/name)
    return dict(sorted(result.items()))


def preflight(a):
    source=hashes();current=head();reference=historical()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit
        and digest(source)==a.source_digest,'Frozen loaded source differs')
    require(a.before_epoch==257 and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease,'Fresh257/PID/root lease required')
    for name in ('offline_state','root_lease'):require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Frozen root input differs')
    offline(read(Path(a.offline_state).resolve()),257);lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=257,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
        baseline_report_sha256=PINS[REPORT],baseline_proof_sha256=PINS[PROOF])
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T641' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact active root lease required')
    return source,reference


class Run(old.Run):
    def __init__(self,a,source,reference,out):
        old.Run.__init__(self,a,source,reference,out)
        self.budget=Budget();self.current_map='023';self.end=time.monotonic()+1170
        self.service_counts={OPEN:0,PAY:0}
        self.report.update(tool='T641',historical_bindings=PINS,limits=[
            '240 normal canvas moves / 1200s including30s close reserve; four explicit gates.',
            'Only slot1 one positive-fee9F; cancel/refresh zero POST; no resend/refund.',
            'One normal resync; historical receipt never new ACK; SQL/raw replay separate root verification.'])
    def unresolved(self):return bool(self.budget.counts.get(PAY) and not self.report.get('payment_confirmed'))
    frozen=adapted(old.Run.frozen,hashes=hashes)
    response=adapted(q.Run.response,POSTS=POSTS)
    guard=adapted(old.Run.guard,POSTS=POSTS,expected_post=expected_post)
    wait=adapted(old.Run.wait,assets=assets,GATES=GATES)
    pace=adapted(old.Run.pace,navigation=navigation)
    walk=adapted(old.Run.walk,MAX_MOVES=MAX_MOVES,GATES=GATES,navigation=navigation,collision=collision,transition=transition)
    view=adapted(route.Run.view,collision=collision)
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Error/deadline: cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry
            and s['phase']=='online' and s['ready'] is True and s['connected'] is True
            and s['pending'] is None and s['world']['map']==self.current_map,'Exact owned ready entry required')
        assets(self.reference,s);collision(s);self.audit(s);return s
    def audit(self,s):
        c=deepcopy(s['packet_counts']);opened=self.service_counts[OPEN];paid=self.service_counts[PAY]
        expected={'zone:send:155':opened,'zone:receive:156':opened,'zone:send:159':paid,'zone:receive:164':paid}
        be=c.pop('zone:receive:190',0);require((1<=be<=4) if paid else be==0,'Bounded actual BE observations required')
        for k,v in expected.items():require(c.get(k,0)==v,'Exact9B/9C/9F/BE/A4 counts required');c.pop(k,None)
        heartbeat=c.get('zone:send:None',0);require(type(heartbeat) is int and 0<=heartbeat<=40,'1200s heartbeat budget exceeded')
        c['zone:send:None']=0
        adapted(route.audit,transport=transport)(dict(s,packet_counts=c),moves=self.moves,gates=self.gates)
    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch,'Expected new entry only')
        assets(self.reference,s,cross_entry=True);collision(s);self.audit(s);m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 actual position required')
        if initial:require(s['world']['map']=='023' and p['cell']==[173,69],'Fresh T639 saved023 required')
        self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
        self.report.setdefault('entries',[]).append(q.entry_events(s,self.report['events']))
        self.report['pet_packet_local_differences'].append(dict(epoch=s['epoch'],pets=saved_pets(self.reference['pets'],s['world']['pets'])))
        self.reference={k:deepcopy(s['world'][k]) for k in FIELDS};self.entry_pending=False
        self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))
    def observe(self):
        self.page.evaluate('''()=>{window.t609Events=[];window.t609Overflow=false;window.t609LastSeen=0;
          const source=new EventSource('/api/events');window.t609Observer=source;window.t609ObserverOpen=false;
          source.addEventListener('open',()=>{window.t609ObserverOpen=true});
          source.addEventListener('message',m=>{const e=JSON.parse(m.data);window.t609LastSeen=Math.max(t609LastSeen,e.id||0);
          if(t609Events.length>=16384){window.t609Overflow=true;return}t609Events.push(structuredClone(e));});}''')
        self.page.wait_for_function('()=>window.t609ObserverOpen===true',timeout=10000)
    def approach(self):
        while self.budget.counts.get(MOVE,0)<MAX_MOVES:
            s=self.inspect(self.state());n=npc(s,allow_missing=True)
            if n:
                try:npc(s,near=True)
                except AssertionError:pass
                else:return
            self.walk(n['cell'] if n else [119,108])
        raise AssertionError('Resource28 approach budget exhausted')
    def pay(self):
        s=self.inspect(self.state());self.panel('pet-revive-panel');n=npc(s,near=True)
        self.page.locator('#pet-revive-list').select_option(n['key']);self.click('#pet-revive-open',OPEN,s)
        s=self.wait(lambda v:bool(v['pet_revive_service']['service']));self.service_counts[OPEN]=1;self.inspect(s)
        rows=quotes(s);service=s['pet_revive_service']['service'];require(rows[0]['fee']>0,'Tax zero: paid sample unavailable')
        self.report['quotes']=deepcopy(rows);self.report['service']=deepcopy(service)
        self.page.wait_for_function('s=>!document.getElementById("pet-revive-window").hidden&&document.getElementById("pet-revive-tax").textContent===`服务费率：${s.tax_ratio_raw}%（100% 为基础费用）`',arg=service)
        self.page.wait_for_function('v=>{const el=id=>document.getElementById("pet-revive-"+id),options=[...el("source").options];return options.find(o=>o.value==="0")?.disabled===true&&v.quotes.every(q=>{const o=options.find(o=>o.value===String(q.pocket_slot));return o&&!o.disabled&&o.textContent.includes(`费用 ${q.fee} GP`)})&&el("balance").textContent.includes(`${v.gold} GP`)}',arg=dict(quotes=rows,gold=s['world']['player']['gold']))
        self.page.locator('#pet-revive-source').select_option('1')
        self.page.wait_for_function('()=>!document.getElementById("pet-revive-preview").hidden&&!document.getElementById("pet-revive-confirm").disabled')
        count=len(self.report['requests']);before=deepcopy(s);self.page.locator('#pet-revive-cancel').click()
        after=self.inspect(self.state());require(count==len(self.report['requests']) and q.relevant_counts(after)==q.relevant_counts(before),'Cancel zero POST/packet required')
        assets(self.reference,after);self.report['cancel_zero_POST']=True
        self.page.locator('#pet-revive-source').select_option('1');self.shot('paid-preview')
        s=self.inspect(self.state());self.snapshot('before_payment',s);self.click('#pet-revive-confirm',PAY,s)
        body=deepcopy(next(v['body'] for v in self.report['requests'] if v['path']==PAY))
        self.reference['_payment']=body['expected_fee']
        self.report['payment']=dict(before=deepcopy(s),body=body,after=None,receipt=None);self.save()
        after=self.wait(lambda v:(v.get('pet_revive_operation') or {}).get('request_id')==body['request_id']
            and v['pet_revive_operation']['status']!='pending',timeout=10)
        self.report['payment']['after']=deepcopy(after);self.save();op=payment_receipt(after,body)
        expected={k:deepcopy(s['world'][k]) for k in FIELDS};expected['player']['gold']-=body['expected_fee']
        expected['pets']['1:1']=scroll.revived_row(expected['pets']['1:1']);assets(expected,after)
        self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=after['last_event_id']);self.collect()
        evidence=payment_events(s,after,body,self.report['events'])
        self.reference=expected;self.service_counts[PAY]=1;self.inspect(after)
        self.report['payment'].update(receipt=op,ordered_events=evidence);self.report['payment_confirmed']=True;self.report['paid_revive_confirmed']=True;self.save()
        self.page.wait_for_function('()=>document.getElementById("pet-revive-payment-status").textContent.includes("已完整确认")')
        self.shot('paid-confirmed');self.click('#pet-revive-close',CLOSE,after)
        self.inspect(self.wait(lambda v:v['pet_revive_service']['service'] is None))
    def refresh(self):
        before=self.inspect(self.state());self.collect();count=len(self.report['requests']);self.snapshot('before_refresh',before)
        self.page.reload(wait_until='domcontentloaded');self.page.wait_for_function('()=>window.worldPreview?.live.ready',timeout=20000)
        self.observe();after=self.inspect(self.state());self.view(after)
        require(len(self.report['requests'])==count and before['transport']==after['transport']
            and q.relevant_counts(before)==q.relevant_counts(after)
            and before['pet_revive_operation']==after['pet_revive_operation']==self.report['payment']['receipt'],'Refresh zero POST/current receipt required')
        self.report['same_session_refresh_zero_POST']=True;self.snapshot('after_refresh',after);self.shot('paid-refreshed')
    def recover(self):
        before=self.inspect(self.state());self.collect();self.snapshot('before_resync',before)
        previous=dict(epoch=self.attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.recover_pending=True;count=len(self.report['requests']);self.before=before;self.armed=RESYNC
        result=self.page.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown owned resync outcome')
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require(s['world']['map']=='057' and s['world']['player']['cell'] in saved_path(before)
            and collision(s)['entry_generation']>collision(before)['entry_generation'],'Saved057 new66 required')
        require(s['pet_revive_operation']==dict(self.report['payment']['receipt'],prior_session=True)
            and s['pet_revive_operations']==[],'Old receipt history only, no new ACK')
        require([v['path'] for v in self.report['requests'][count:]]==[RESYNC],'No old POST replay')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.gates=0
        self.service_counts={OPEN:0,PAY:0};self.recover_pending=False;self.entry_pending=True;self.entry(s)
        self.report['recovery']=dict(prior_connection_close=previous,authentication=auth,new_attempt=self.attempt,
            public_epoch=self.epoch,fresh66_six67_68_43=True,prior_receipt_unchanged=True,no_old_POST_replay=True)
        self.snapshot('after_owned_recovery',s);self.shot('paid-recovered')
    def cleanup(self):
        if not self.owned:return
        s=self.state();self.report['terminal_state']=deepcopy(s);self.safe_save()
        if s['phase']=='offline':
            require(self.budget.counts.get(LOGOUT)==1 and 'close_identity' in self.report,'Unattributed offline closure')
            identity=self.report['close_identity']
        else:
            attempt=self.attempt;public=self.epoch;retry=self.retry;gates=self.gates
            if self.cross_pending and s['epoch']==self.epoch+1:
                transition(self.gate_before,s);public=s['epoch'];gates+=1
            if self.recover_pending:
                auth=self.authentication_cleanup_context(s)
                require(auth is not None,'Unknown recovery ownership; root required')
                attempt=auth['attempt'];public=auth['public'];retry=auth['retry'];gates=0
            require(s['mode']=='standalone' and s['epoch']==public and s['retry']==retry,'Cleanup withheld: ownership changed')
            if s.get('world'):
                require(s['world']['player']['name']=='1707120702' and s['world']['player']['type']==0
                    and s['world']['map']==('057' if self.recover_pending else GATES[self.current_map][2]
                        if self.cross_pending and public!=self.epoch else self.current_map),'Cleanup withheld: foreign character/map')
            t=s['transport'];zones=t['zone_connections']
            if zones:transport(s)
            else:require(s['phase'] in ('selecting','connecting','authenticating') and not t['handoffs'],'Unknown preentry transport')
            require(zones<=gates+1 and s['packet_counts'].get('zone:receive:176',0)==gates
                and s['packet_counts'].get('zone:receive:177',0)==len(t['handoffs'])
                and s['packet_counts'].get('zone:send:100',0)==zones
                and s['packet_counts'].get('zone:receive:101',0)==zones,'Cleanup withheld: unknown authentication')
            identity=dict(attempt=attempt,public=public,zones=zones,retry=retry)
            self.report['close_identity']=identity;self.snapshot('before_owned_cleanup',s)
            if not self.budget.counts.get(LOGOUT):
                self.before=s;self.armed=LOGOUT;self.page.evaluate('() => worldPreview.live.disconnect()')
            s=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        self.report['terminal_state']=deepcopy(s);self.safe_save()
        offline(s,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
        self.owned=False;self.report.update(ended_offline=True,root_action_required=self.unresolved());self.safe_save()
    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.gameplay&&!!window.characterSelectionUI&&!!window.petReviveUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=self.reference['player']['level'])
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        while self.current_map!='057':self.walk()
        self.approach();self.pay();self.refresh();self.recover()
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity']=identity;self.click('#live-disconnect',LOGOUT,before)
        final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry)
        self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts=={LOGIN:1,SELECT:1,MOVE:len(self.report['walks']),OPEN:1,PAY:1,CLOSE:1,RESYNC:1,LOGOUT:1}
            and 1<=len(self.report['walks'])<=MAX_MOVES and not self.report['errors'] and not self.budget.poisoned,'Exact finite successful request sequence')
        self.frozen();self.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
            route_verified=True,recovery_verified=True,selected_sql_save_verified=False,raw_replay_verified=False)


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate options refused')
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-paid-revive-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    p.add_argument('--before-epoch',type=int,default=257);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'],'Digest cannot execute');print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'gateway-pid')),'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:
        require(not a.execute_paid_revive_live,'Preflight cannot execute');print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_paid_revive_live and a.output,'Explicit execution and fresh output required')
    raw=ROOT/a.output;require(not any(p.is_symlink() for p in (raw,*raw.parents)),'Output symlink refused')
    out=raw.resolve();require(out.parent==ROOT/'var' and out.name.startswith('t641-') and not out.exists(),'Fresh var/t641-* output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','payment_confirmed','ended_offline','root_action_required','error')}));return result


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as e:print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e))));raise SystemExit(1)
