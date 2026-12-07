"""T451 root-only single normal self evasion; import/help/digest/tests are offline.

No movement, other asset operation, fault, process control, credential file or
raw wire. Unknown results never authorize retry. Refresh is not disconnect.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import check_first_skill_live as first
sys.path.pop(0)
base,entry,selection,helper,reward=first.base,first.entry,first.selection,first.helper,first.reward
require,copy,digest,safe_error,ORIGIN=first.require,first.copy,first.digest,first.safe_error,first.ORIGIN
LOGIN,SELECT,LOGOUT=first.LOGIN,first.SELECT,first.LOGOUT
CAST='/api/skill/self-evasion'
POSTS=(LOGIN,SELECT,CAST,LOGOUT)
PRIOR='docs/evidence/t439-recovery-02/report.json'
PRIOR_SHA='c85470eaff0971ac92d4c115bb80f7659cc181ac0d1fd206a710725d6e2fd325'
VERIFIED='docs/evidence/t439-root-verification.json'
ROSTER='docs/evidence/t436-reentry-01/report.json'
ROSTER_SHA='aebe9fac5da091999be2efc606ce5831af5b3c40c56dd9a821d50e2c8a55d6b4'
OWN=('tools/check_self_evasion_live.py','tests/unit/test_self_evasion_live_driver.py','docs/tasks/T451-self-evasion-live.md')
STATIC={'/','/self-evasion-ui.js','/play-shell.js','/live-connection.js','/gameplay-ui.js','/world-player.js'}


def hashes():
    value=first.hashes()
    for asset in sorted((ROOT/'web/evasion').glob('*')):
        if asset.is_file():value[asset.relative_to(ROOT).as_posix()]=hashlib.sha256(base.read_regular(asset)).hexdigest()
    for name in (*OWN,PRIOR,VERIFIED,ROSTER):value[name]=hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(value[PRIOR]==PRIOR_SHA and value[ROSTER]==ROSTER_SHA,'Pinned final assets/roster changed')
    return value


def unchanged(source,head):
    require(hashes()==source and selection.commit()==head,'Frozen sources changed')


def prior():
    r=json.loads(base.read_regular(ROOT/PRIOR));v=json.loads(base.read_regular(ROOT/VERIFIED))
    require(hashlib.sha256(base.read_regular(ROOT/PRIOR)).hexdigest()==PRIOR_SHA
        and hashlib.sha256(base.read_regular(ROOT/ROSTER)).hexdigest()==ROSTER_SHA
        and r['status']=='passed' and r['ended_offline'] is True and r['source_hashes_stable'] is True
        and r['actual_game_server'] is True and r['synthetic_events'] is False
        and v['files']['report.json']==PRIOR_SHA and v['other_selected_assets_unchanged'] is True,'Verified real T439 final required')
    rows=[s for s in r['steps'] if s['step']=='before_normal_close']
    require(len(rows)==1 and rows[0]['complete'] is True and rows[0]['epoch']==v['recovery_epoch'],'Unique final T439 state required')
    return copy(rows[0]['selected_public']),json.loads(base.read_regular(ROOT/ROSTER))['protected_full_rows']


def selected(world):
    # Exact T439 durable projection; session provenance remains in public().
    omit={'generation','projection_revision','provenance','origin','record_hex','raw_hash'}
    return dict(map=world['map'],player={k:copy(world['player'][k]) for k in (*first.growth.SAVED_PLAYER,'nickname')},
        inventory=copy(world['inventory']),skills=copy(world['skills']),skill_points=world['skill_points'],quests=copy(world['quests']),
        pets={k:{f:copy(v) for f,v in p.items() if f not in omit} for k,p in world['pets'].items()})


def stable(a,b):
    a,b=copy(a),copy(b);a['player']['stats'][11]=b['player']['stats'][11]=0
    for value in (a,b):value['player'].pop('effects',None)
    require(digest(a)==digest(b),'Non-MP assets/stats/identity changed')


def public(state,epoch,actor=None):
    require(entry.owner(state,epoch)==1 and state.get('connected') is True and state.get('ready') is True
        and state.get('phase')=='online' and state.get('character_selection') is None,'Owned complete entry required')
    w=state['world'];p=w['player'];base.stats(p)
    require(p.get('name')=='1707120702' and type(p.get('type')) is int and p['type']==0
        and p.get('level')==6 and p.get('free_points')==24 and p.get('gold')==9000
        and p.get('cell')==[92,112] and (actor is None or p.get('entity_id')==actor)
        and state.get('map')==w.get('map')=='057' and p['stats'][10]==22 and 0<=p['stats'][11]<=p['stats'][13]
        and w.get('skill_points')==1 and w.get('skills')==[dict(skill=1,level=1,allocated_sp=4)],'Dedicated T439 role/skills required')
    require(all(w.get(k) is True for k in base.FIELDS[-3:]) and reward.walk.healthy(dict(player=p))
        and state.get('pending') is None and not w.get('pickup_pending') and w.get('combat',{}).get('target') is None,'Complete idle assets required')
    require(p.get('effects') in ([],[dict(kind=1,slot=1)]),'Unrelated player effects changed')
    reward._inventory(w['inventory']);reward._pets(w['pets']);reward._quests(w['quests'])
    require(not w['inventory']['equipment'] and len(w['inventory']['pocket'])==12 and len(w['pets'])==6
        and all(p['storage']==1 for p in w['pets'].values()),'No equipped/active assets allowed')
    return dict({k:copy(w[k]) for k in base.FIELDS},epoch=epoch)


def baseline(value,reference):
    stable(selected(value),reference);require(value['player']['stats'][11]>=7,'At least seven actual MP required')


def effect(state,epoch,actor,active):
    e=state['world'].get('skill_effects')
    require(type(e) is dict and e.get('epoch')==epoch and e.get('kind')==3 and e.get('entity')==actor
        and e.get('complete') is True,'Current complete own effects required')
    require(e.get('effects')==([dict(skill=1,effect=1)] if active else []),'Unexpected current effects')
    return copy(e)


class Budget:
    def __init__(self):self.used=set();self.counts={}
    def claim(self,path):
        require(path in POSTS or path==entry.CANCEL,'Forbidden POST')
        key='close' if path in (LOGOUT,entry.CANCEL) else path
        require('close' not in self.used and key not in self.used,'Attempt spent; never retry')
        if key!='close':require(self.used==set(POSTS[:POSTS.index(path)]),'POST order differs')
        self.used.add(key);self.counts[key]=1


def audit(state,budget,ready=False):
    counts=selection.counters(state);caps={100:int(SELECT in budget.used),105:int(SELECT in budget.used),152:int(CAST in budget.used)}
    for key,n in counts.items():
        if key.startswith('zone:send:') and n:
            op=key.rsplit(':',1)[1]
            require(op=='None' or op.isdecimal() and int(op) in caps and n<=caps[int(op)],'Forbidden/excess Zone send')
        if key.startswith('manager:send:') and n:
            require(key in {'manager:send:0','manager:send:2','manager:send:6'} and n==1
                and LOGIN in budget.used and (key!='manager:send:6' or SELECT in budget.used),'Forbidden Manager send')
    require(counts.get('zone:receive:153',0)<=int(CAST in budget.used),'Excess own skill replies')
    if ready:require(all(counts.get(f'zone:{d}:{op}',0)>=1 for d,op in
        (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))),'Complete entry packets required')
    return counts


def permitted(method,url,static,stage,owned,body=None):
    u=urlsplit(url)
    if u.scheme!='http' or u.netloc!='127.0.0.1:18800' or '?' in url or '#' in url:return False
    if method=='GET':return u.path in helper.READ_API or u.path in static and not u.path.startswith('/api')
    if method!='POST' or type(body) is not dict:return False
    if u.path==LOGIN:return not owned and stage=='login' and digest(body)==digest(dict(select_character=True))
    return owned and u.path in (SELECT,CAST,LOGOUT) and stage=={SELECT:'select',CAST:'cast',LOGOUT:'logout'}[u.path]


def confirmation(state,intent,counts):
    op=state['world'].get('skill_operation');started=(op or {}).get('started_ms')
    require(type(started) in (int,float) and math.isfinite(started) and started>=0,'Actual send timestamp required')
    expected=dict(kind='self_evasion',request_id=intent['request_id'],skill=1,level=1,target='self',status='confirmed',
        expected=dict(mp=intent['expected']['mp'],cost=7,effect=1),mp_observed=True,success_observed=True,effect_observed=True,
        raw_result=1,epoch=intent['epoch'],started_ms=started)
    require(digest(op)==digest(expected),'Matching current three-evidence receipt required');c=selection.counters(state)
    require(c.get('zone:send:152',0)-counts.get('zone:send:152',0)==1
        and c.get('zone:receive:153',0)-counts.get('zone:receive:153',0)==1
        and c.get('zone:receive:69',0)-counts.get('zone:receive:69',0)>=1
        and sum(c.get(f'zone:receive:{n}',0)-counts.get(f'zone:receive:{n}',0) for n in (188,189))>=1,
        'Actual single98/99 and MP/45 counters required')
    return copy(op)


# Passive listener on the page's ORIGINAL EventSource. No added connection,
# dispatch, fabricated event, monkeypatched clock or private/raw packet capture.
OBSERVE="""()=>{window.t451Events=[];window.t451Overflow=false;
 const source=worldPreview.live.source;if(!source)throw Error('Original SSE missing');
 source.addEventListener('message',message=>{const e=JSON.parse(message.data);
 if(!['vitals','player_stats','skill_result','skill_effects','skill_operation','self_evasion_visual'].includes(e.type))return;
 const row={};for(const k of ['id','bridge_ms','type','epoch','actor_kind','index','value','stats','caster_kind','target_kind','target_id','skill','raw_result','state','delta','operation','request_id','level','zero_value'])if(e[k]!==undefined)row[k]=structuredClone(e[k]);
 if(t451Events.length>=512){t451Overflow=true;return}t451Events.push(row);
 if(e.type==='skill_operation'&&e.operation?.kind==='self_evasion'&&e.operation.status==='confirmed'&&!window.t451PresentationScheduled){
 window.t451PresentationScheduled=true;setTimeout(()=>{const p=window.selfEvasionPresentation;
 window.t451PresentationObservation={request_id:e.operation.request_id,event_id:e.id,observed_page_ms:performance.now(),
 current:p?.current?structuredClone(p.current):null,pose:p?.pose?.()||null,seen:p?[...p.seen]:[],
 audio_playing:p?[...p.soundStates.values()].some(s=>s.playing===true):false};},100);}
 });}"""


def evidence(events,intent,actor,barrier):
    require(type(events) is list and len(events)<=512,'Bounded original SSE required')
    rows=[e for e in events if type(e.get('id')) is int and e['id']>barrier and e.get('epoch')==intent['epoch']]
    require(len({e['id'] for e in rows})==len(rows) and [e['id'] for e in rows]==sorted(e['id'] for e in rows),'SSE order/identity differs')
    mp=intent['expected']['mp']-7
    require(any(e.get('type')=='vitals' and e.get('actor_kind')==3 and e.get('index')==11 and e.get('value')==mp
        or e.get('type')=='player_stats' and e.get('actor_kind')==3 and type(e.get('stats')) is list and len(e['stats'])==14 and e['stats'][11]==mp for e in rows),'Original actual MP SSE missing')
    results=[e for e in rows if e.get('type')=='skill_result' and all(e.get(k)==v for k,v in dict(caster_kind=3,target_kind=3,target_id=actor,skill=1,raw_result=1).items())]
    require(len(results)==1,'Unique original matching99 SSE required')
    effects=[e for e in rows if e.get('type')=='skill_effects' and e.get('delta',{}).get('kind')==3 and e['delta'].get('entity')==actor]
    starts=[e for e in effects if e['delta'].get('action')==0 and e['delta'].get('effects')==[dict(skill=1,effect=1)]]
    ends=[e for e in effects if e['delta'].get('action')==1 and any(r.get('effect')==1 for r in e['delta'].get('effects',[]))]
    require(len(starts)==len(ends)==1 and starts[0]['id']<ends[0]['id'],'Original start then natural end45 required')
    start,end=starts[0],ends[0]
    for e,active in ((start,True),(end,False)):
        effect(dict(world={'skill_effects':e.get('state')}),intent['epoch'],actor,active)
        require(type(e.get('bridge_ms')) in (int,float) and math.isfinite(e['bridge_ms']),'Gateway observation time required')
    require(end['bridge_ms']>=start['bridge_ms'],'Gateway observation clock regressed')
    receipts=[e['operation'] for e in rows if e.get('type')=='skill_operation' and e.get('operation',{}).get('request_id')==intent['request_id'] and e['operation'].get('status')=='confirmed']
    require(len(receipts)==1,'Original confirmed receipt SSE required')
    visual=[e for e in rows if e.get('type')=='self_evasion_visual' and e.get('request_id')==intent['request_id']]
    require(len(visual)==1 and visual[0].get('skill')==1 and visual[0].get('level')==1 and visual[0].get('zero_value') is True,'Unique zero-value visual diagnostic required; not an ACK')
    return dict(visual=copy(visual[0]),start=copy(start),end=copy(end),observed_elapsed_ms=end['bridge_ms']-start['bridge_ms'],receipt=copy(receipts[0]))


class Run(base.Run):
    def __init__(self,*args,reference,protected):
        super().__init__(*args);self.static|={'/'+n[4:] for n in self.source if n.startswith('web/evasion/') and n.endswith('.wav')};self.reference=reference;self.protected=protected;self.budget=Budget();self.actor=None
        self.report.update(tool='T451',prior_report=PRIOR,prior_report_sha256=PRIOR_SHA,raw_wire_capture=False,
            limits=['One slot2 normal toolbar skill-panel cast only; cancel and read refresh send zero business.',
            'Original structured SSE and counters; no raw98/auth/undefined99 tail.',
            'Natural end and read refresh are not disconnect/reentry/crash persistence verification.',
            'Unknown result stops business; optional presentation capture failure is recorded without recast. Root owns separate recovery experiment.'])
    preflight=reward.Run.preflight

    def inspect(self,state):
        entry.owner(state,self.epoch);require(state.get('connected') is True and state.get('phase') not in ('failed','reconnecting'),'Ownership/recovery changed; close only')
        self.report['packet_counts']=audit(state,self.budget,ready=state.get('ready') is True)
        if state.get('world'):self.report['latest_operation']=copy(state['world'].get('skill_operation'))
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch,self.actor);self.report['last_public']=value
            if self.baseline is not None:stable(self.baseline,value)
        self.save();return state

    def guard(self,route):
        req=route.request
        try:
            self.bounded();path=urlsplit(req.url).path;body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body),'Outside evasion allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error');unchanged(self.source,self.head);state=self.state()
                if path==LOGIN:self.preflight(state)
                else:self.inspect(state)
                if path==SELECT:require(digest(body)==digest(first.growth.lobby(state,self.epoch,self.protected)),'Fresh unique slot2 selection required')
                if path==CAST:
                    require(self.report.get('cancel_zero_post') is True,'Cancel evidence required')
                    value=public(state,self.epoch,self.actor);baseline(value,self.reference);effect(state,self.epoch,self.actor,False)
                    rid=first.request_id(body);expected=dict(epoch=self.epoch,request_id=rid,expected=dict(skill=1,level=1,mp=value['player']['stats'][11]))
                    require(digest(body)==digest(expected),'Exact current normal self cast required')
                    self.report.update(intent=copy(body),cast_public=copy(value),counts_before=selection.counters(state),event_barrier=state['last_event_id'])
                if path==LOGOUT:require(body=={},'Normal logout body required')
                self.budget.claim(path)
                if path==LOGIN:self.owned=True;self.report['ended_offline']=False
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)));self.save()
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path==CAST:self.report['responses'].append(dict(path=CAST,status=reply.status,stage=self.stage))

    def events(self):
        require(not self.page.evaluate('()=>window.t451Overflow===true'),'Original SSE overflow')
        rows=self.page.evaluate('()=>structuredClone(window.t451Events||[])');self.report['observed_events']=rows;self.save();return rows

    def normal(self):
        self.preflight(self.state());self.report['ended_offline']=True
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block');context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page=context.new_page();self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response);self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.selfEvasionUI&&!!window.worldPreview&&!!window.characterSelectionUI')
        self.stage='login';self.click('#character-login',LOGIN);s=self.wait(lambda s:s.get('phase')=='selecting')
        self.identity=first.growth.lobby(s,self.epoch,self.protected)
        self.report.update(protected_full_rows=copy(s['character_selection']['characters'][:2]),listed_full_rows=copy(s['character_selection']['characters']))
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select';self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+SELECT) as reply:self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Select unknown; never retry')
        s=self.wait(lambda s:s.get('ready') is True and all(s.get('world',{}).get(k) is True for k in base.FIELDS[-3:]))
        self.baseline=public(s,self.epoch);baseline(self.baseline,self.reference);self.actor=self.baseline['player']['entity_id'];effect(s,self.epoch,self.actor,False)
        self.report['entry_public']=copy(self.baseline)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&selfEvasionUI.world===gameplay.world',arg=self.epoch)
        self.page.evaluate(OBSERVE)
        if self.page.locator('#sound-enabled').count():self.page.locator('#sound-enabled').check()
        # Sound checkbox retains input focus; original hotkey guard correctly
        # ignores I there. Use the normal toolbar instead of synthesizing focus.
        self.stage='preview';self.page.locator('#skills-toggle').click()
        require(self.page.locator('#skills-panel').is_visible(),'Normal I panel required')
        self.page.locator('#self-evasion-select').click();self.page.wait_for_function('()=>selfEvasionUI.previewValid()&&!document.getElementById("self-evasion-cast").disabled')
        entry.Run.shot_panel(self,'#skills-panel','01-evasion-preview.png')
        n=len(self.report['requests']);counts=first.business_counts(self.state());self.page.locator('#self-evasion-cancel').click()
        require(len(self.report['requests'])==n and first.business_counts(self.inspect(self.state()))==counts
            and self.page.evaluate('()=>!selfEvasionUI.preview&&!selfEvasionUI.flight&&!selfEvasionUI.busy') and CAST not in self.budget.used,'Cancel must emit zero POST/game sends')
        self.report['cancel_zero_post']=True;self.page.locator('#self-evasion-select').click()
        self.page.wait_for_function('()=>selfEvasionUI.previewValid()&&!document.getElementById("self-evasion-cast").disabled')
        self.stage='cast';self.click('#self-evasion-cast',CAST)
        s=self.wait(lambda s:(s.get('world',{}).get('skill_operation') or {}).get('status') in ('confirmed','unconfirmed','conflict'))
        receipt=confirmation(s,self.report['intent'],self.report['counts_before']);self.report['receipt']=receipt
        self.page.wait_for_function('id=>selfEvasionUI.operation?.request_id===id&&selfEvasionUI.operation.status==="confirmed"&&!selfEvasionUI.busy',arg=receipt['request_id'])
        # A single timed read of actual presentation, no replay/frozen clock.
        try:
            self.page.wait_for_function('()=>!!window.t451PresentationObservation',timeout=1500)
            self.report['presentation']=self.page.evaluate('()=>structuredClone(window.t451PresentationObservation)')
            self.report['map_capture_started_page_ms']=self.page.evaluate('()=>performance.now()')
            entry.Run.shot_panel(self,'#world','02-evasion-map.png')
            self.report['map_capture_finished_page_ms']=self.page.evaluate('()=>performance.now()')
        except BaseException as error:self.report['presentation_missing']=safe_error(error)
        self.save()
        # Screenshot latency is never used to infer effect duration.
        self.wait(lambda s:any(e.get('type')=='skill_effects' and e.get('epoch')==self.epoch and e.get('delta',{}).get('entity')==self.actor
            and e['delta'].get('action')==1 and any(r.get('effect')==1 for r in e['delta'].get('effects',[])) for e in self.events()))
        self.report['effect_evidence']=evidence(self.events(),self.report['intent'],self.actor,self.report['event_barrier'])
        require(self.report['effect_evidence']['receipt']==receipt,'Original SSE receipt differs');effect(self.inspect(self.state()),self.epoch,self.actor,False)
        entry.Run.shot_panel(self,'#skills-panel','02-evasion-ended.png')
        self.stage='refresh';n=len(self.report['requests']);counts=first.business_counts(self.state())
        generation=self.page.evaluate('()=>worldPreview.live.generation');self.page.locator('#live-refresh').click()
        self.page.wait_for_function('g=>worldPreview.live.generation>g&&worldPreview.live.ready&&selfEvasionUI.world===gameplay.world',arg=generation)
        s=self.inspect(self.state());effect(s,self.epoch,self.actor,False)
        require(len(self.report['requests'])==n and first.business_counts(s)==counts
            and confirmation(s,self.report['intent'],self.report['counts_before'])==receipt
            and self.page.evaluate('()=>structuredClone(selfEvasionUI.operation)')==receipt,'Read refresh changed intent/receipt/sends')
        self.report.update(refresh_zero_action=True,refresh_same_epoch=True,after_public=public(s,self.epoch,self.actor))
        entry.Run.shot_panel(self,'#skills-panel','03-evasion-refreshed.png')
        require(STATIC<=self.report['assets'].keys(),'Actual static load hashes missing')
        require(any(r['path']=='/api/events' and r['status']==200 and r['stage']=='refresh' for r in self.report['responses']),'Actual refreshed SSE missing')
        self.stage='logout';self.click('#live-disconnect',LOGOUT);ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1));self.owned=False;self.report['ended_offline']=True;audit(ended,self.budget,ready=True)
        require([q['path'] for q in self.report['requests']]==list(POSTS),'Exact normal POST sequence required');self.report['status']='observed'

    def execute(self):
        try:self.normal()
        except BaseException as error:self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.page:
                try:self.events()
                except BaseException as error:self.report['errors'].append(dict(source='events',error=safe_error(error)))
            self.end=time.monotonic()+35;self.remaining=8
            if self.owned:
                self.stage='cleanup'
                try:
                    self.report['closes'].append(entry.cleanup_owned(self.opener,self.state,self.epoch,self.budget,self.post_record));self.owned=False;self.report['ended_offline']=True
                except BaseException as error:self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            try:self.report['final_packet_counts']=audit(self.state(),self.budget)
            except BaseException as error:self.report.update(status='failed',final_budget_error=safe_error(error))
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:getattr(obj,method)()
                    except BaseException as error:self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p=='/' else 'web/'+p.lstrip('/')))).hexdigest()==sha for p,sha in self.report['assets'].items()),'Observed static changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error:self.report.update(status='failed',source_error=safe_error(error))
            if self.report['errors'] or self.owned:self.report['status']='failed'
            self.report.update(post_counts=self.budget.counts,finished_utc=datetime.now(timezone.utc).isoformat());self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','ended_offline','root_action_required')}))
        return 0 if self.report['status']=='observed' else 1


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused');parser=base.parser();parser.description=__doc__
    parser.add_argument('--execute',action='store_true');args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute');print(digest(hashes()));return 0
    require(args.execute and args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0 and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
        and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0) or
             (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch in (args.expected_offline_epoch-1,args.expected_offline_epoch-2)
              and args.expected_zone_connections in (0,1,2))),'Explicit execute/root lease/offline owner attestations required')
    source,head=hashes(),selection.commit();require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head);require(set(OWN)|{PRIOR,VERIFIED,ROSTER}<=tracked.keys(),'Committed driver/evidence required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    path=ROOT/args.output;require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused');out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t451-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required; retain failures')
    reference,protected=prior();out.mkdir();run=Run(args,source,head,loaded,out,reference=reference,protected=protected)
    run.report['tool_tracked_tree_sha256']=tracked;return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))));raise SystemExit(1)
