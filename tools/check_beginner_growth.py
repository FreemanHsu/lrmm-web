"""T415 root-only bounded NORMAL slot2 walk, natural combat and one growth point.

Import/help/digest are inert. No creation, SQL, credentials, raw capture, resync,
teleport, rewards, pickup, pets, equipment or skill allocation. Missing XP/level
is a partial observation, never a successful allocation or persistence claim.
"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('t415_entry', ROOT/'tools/check_growth_hero_creation.py')
entry = importlib.util.module_from_spec(spec); spec.loader.exec_module(entry)
base, selection, helper = entry.base, entry.selection, entry.helper
require, copy, digest, safe_error, ORIGIN = entry.require, entry.copy, entry.digest, entry.safe_error, entry.ORIGIN
OWN = ('tools/check_beginner_growth.py', 'tests/unit/test_beginner_growth_driver.py', 'docs/tasks/T415-beginner-growth.md')
PRIOR = 'docs/evidence/t410-growth-hero-creation-01/report.json'
PRIOR_SHA = '8a887f5a5f379011f03e4902a84d8534c914ef9cb933bb8c30e400c8d5263c15'
LOGIN, SELECT, MOVE, ATTACK, STOP, ALLOCATE, LOGOUT = (
    '/api/login', '/api/characters/select', '/api/move', '/api/attack', '/api/stop', '/api/player/allocate', '/api/logout')
POSTS = (LOGIN, SELECT, MOVE, ATTACK, STOP, ALLOCATE, LOGOUT)
STATIC = {'/', '/world-player.js', '/navigation.js', '/gameplay-ui.js', '/growth-ui.js', '/live-connection.js'}
MAX_MOVES, MAX_ATTACKS, MAX_STOPS = 80, 5, 6


def hashes():
    result = entry.hashes()
    for name in (*OWN, PRIOR): result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T410 evidence changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def lobby(state, epoch, old_rows):
    require(entry.owner(state, epoch) == 0 and state.get('connected') is True
        and state.get('phase') == 'selecting' and state.get('ready') is False and state.get('world') is None,
        'Fresh authenticated Manager lobby required')
    row = state.get('character_selection') or {}
    require(row.get('epoch') == epoch and row.get('status') == 'waiting'
        and type(row.get('selection_id')) is int and row['selection_id'] > 0, 'Selection context missing')
    require(row.get('characters') == old_rows and len(old_rows) == 3
        and all(all(r.get(k) == v for k, v in wanted.items()) for r, wanted in zip(old_rows, entry.OLD+[entry.NEW])),
        'Complete T410 roster differs; never create or select an old hero')
    require(row.get('creation_operation') is None and row.get('creation_previous') is None,
        'Unknown creation context; close only')
    counts = selection.counters(state)
    require(all(counts.get(f'manager:{d}:{op}') == 1 for d in ('send', 'receive') for op in (0, 2))
        and counts.get('manager:receive:7') == 1, 'Current authenticated02 missing')
    return dict(epoch=epoch, selection_id=row['selection_id'], slot=2, name=entry.NEW['name'])


def public(state, epoch, actor=None):
    require(entry.owner(state, epoch) == 1 and state.get('connected') is True
        and state.get('phase') == 'online' and state.get('ready') is True, 'Owned ready world required')
    world = state['world']; player = world['player']
    require(world.get('map') == '130' and state.get('map') == '130', 'Map130 only')
    require(type(player.get('entity_id')) is int and (actor is None or player['entity_id'] == actor), 'Owned actor changed')
    require(all(world.get(k) is True for k in base.FIELDS[-3:]), 'Complete assets/skills/quests required')
    base.stats(player)
    require(type(player.get('free_points')) is int and player['free_points'] >= 0, 'Unknown free points')
    return dict({k:copy(world[k]) for k in base.FIELDS}, epoch=epoch)


def healthy(value):
    p = value['player']
    return p.get('status') != 1 and p['hp'] > p['max_hp']/2 and p['max_hp'] > 0


def target(state, key, previous=None, alive=True):
    e = state['world'].get('entities', {}).get(key)
    require(type(e) is dict and e.get('key') == key and e.get('kind') == 4
        and type(e.get('id')) is int and key == f"4:{e['id']}" and type(e.get('resource')) is int and e['resource'] in (1, 2)
        and type(e.get('level')) is int and 1 <= e['level'] <= 3
        and type(e.get('hp')) is int and type(e.get('max_hp')) is int and 0 <= e['hp'] <= e['max_hp']
        and type(e.get('received_ms')) in (int, float) and e['received_ms'] <= state['bridge_ms']
        and type(e.get('cell')) is list and len(e['cell']) == 2, 'Unknown/stale/unsafe target')
    if alive: require(e['hp'] > 0 and e.get('status') != 1, 'Target already dead')
    if previous:
        require(all(e.get(k) == previous[k] for k in ('key', 'kind', 'id', 'resource', 'level'))
            and e['received_ms'] >= previous['received_ms'], 'Target identity changed')
    return copy(e)


class Budget:
    def __init__(self): self.used = set(); self.counts = {}; self.targets = set()
    def claim(self, path, target_key=None):
        require(path in POSTS or path == entry.CANCEL, 'Forbidden POST')
        key = 'close' if path in (LOGOUT, entry.CANCEL) else path
        require('close' not in self.used, 'Already closed or close uncertain')
        cap = {MOVE:MAX_MOVES, ATTACK:MAX_ATTACKS, STOP:MAX_STOPS}.get(path, 1)
        require(self.counts.get(key, 0) < cap, 'Bounded POST count exhausted; never retry')
        if path == ATTACK:
            require(target_key and target_key not in self.targets, 'One normal attack click per target; never retry')
            self.targets.add(target_key)
        self.counts[key] = self.counts.get(key, 0)+1; self.used.add(key)


def audit(state, budget, ready=False):
    counts = selection.counters(state)
    caps = {100:1, 105:1, 114:budget.counts.get(MOVE, 0)+budget.counts.get(STOP, 0),
        122:budget.counts.get(ATTACK, 0), 187:budget.counts.get(ALLOCATE, 0)}
    for key, n in counts.items():
        if key.startswith('zone:send:') and n:
            op = key.rsplit(':', 1)[1]
            require(op == 'None' or op.isdecimal() and int(op) in caps and n <= caps[int(op)], 'Forbidden/excess Zone send')
        if key.startswith('manager:send:') and n:
            require(key in {'manager:send:0', 'manager:send:2', 'manager:send:6'} and n == 1, 'Forbidden Manager send')
    if ready:
        require(all(counts.get(f'zone:{direction}:{op}', 0) >= 1 for direction, op in
            (('send',100), ('send',105), ('receive',102), ('receive',104), ('receive',74), ('receive',70))),
            'Actual complete entry, including 4A/46, required')
    return counts


def permitted(method, url, static, stage, owned, body=None):
    parsed = urlsplit(url)
    if parsed.scheme != 'http' or parsed.netloc != '127.0.0.1:18800' or '?' in url or '#' in url: return False
    if method == 'GET': return parsed.path in helper.READ_API or parsed.path in static and not parsed.path.startswith('/api')
    if method != 'POST' or type(body) is not dict: return False
    if parsed.path == LOGIN: return stage == 'login' and not owned and body == {'select_character':True} and body['select_character'] is True
    return owned and parsed.path in POSTS and stage == {SELECT:'select', MOVE:'move', ATTACK:'combat', STOP:'stop', ALLOCATE:'allocate', LOGOUT:'logout'}.get(parsed.path)


def allocation(state, epoch, body):
    value = public(state, epoch); p = value['player']
    require(healthy(value) and state.get('pending') is None and state['world']['combat']['target'] is None
        and p['free_points'] > 0 and state.get('growth_operation') is None and state.get('growth_operations') == [],
        'Allocation requires healthy idle fresh positive points')
    require(type(body) is dict and type(body.get('request_id')) is str
        and re.fullmatch('[A-Za-z0-9_-]{1,80}', body['request_id']), 'Fresh allocation identity required')
    expected = dict(epoch=epoch, request_id=body['request_id'], attribute='power',
        expected={k:copy(p[k]) for k in ('level', 'free_points', 'stats')})
    require(digest(body) == digest(expected), 'Exact current single power intent required')
    return copy(expected)


def confirmation(state, epoch, body, before_counts):
    current = public(state, epoch); p = current['player']; op = state.get('growth_operation') or {}
    require(all(op.get(k) == v for k,v in dict(body, kind='allocate_stat', status='confirmed').items())
        and not op.get('prior_session') and op.get('observed') == {k:copy(p[k]) for k in ('stats','free_points','budget')}
        and p['free_points'] == body['expected']['free_points']-1 and p['level'] == body['expected']['level'],
        'Matching real BC P-1 and current receipt required')
    require([r for r in state.get('growth_operations', []) if r.get('request_id') == body['request_id']] == [op], 'Unique receipt required')
    counts = selection.counters(state)
    require(counts.get('zone:send:187',0)-before_counts.get('zone:send:187',0) == 1
        and counts.get('zone:receive:188',0) > before_counts.get('zone:receive:188',0), 'Unique BB and actual BC required')
    return copy(op)


# Read current navigation and geometry only; no command(), post(), simulation tick or state writes.
PLAN = """goal=>{const v=worldPreview,p=v.sim.player,c=document.getElementById('world');
 if(!v.live.ready||v.liveWorld.map!=='130'||v.live.collision?.status!=='active')throw Error('Unsynced current collision');
 if((v.live.pending.size&&!(goal.inFlight===true&&v.live.pending.size===1&&v.live.pending.has(0)))||p.route.length||p.action)return null;
 const route=v.nav.find(p.cell,goal);if(route.status!=='ok')throw Error('No current walkable route');
 if(route.path.length<=1)return {arrived:true};
 for(let i=Math.min(6,route.path.length-1);i>0;i--){const next=route.path[i],r=v.nav.findNative(p.cell,next);
  if(r.status!=='ok'||r.path.length>7)continue;const s=v.screen(next),b=c.getBoundingClientRect();
  if(s.x<4||s.y<4||s.x>c.width-4||s.y>c.height-4)continue;
  return {epoch:v.live.epoch,map:v.liveWorld.map,actor:v.liveWorld.player.entity_id,origin:{...p.cell},next,
    native:r.path,click:{x:b.left+s.x*b.width/c.width,y:b.top+s.y*b.height/c.height},
    actors:[{slot:0,generation:v.live.motion.get(0).generation,target:[next.x,next.y]}]};}
 throw Error('No visible bounded native step');}"""
EVENTS = """()=>{window.t415Events=[];const prior=worldPreview.live.onEvent;
 worldPreview.live.onEvent=e=>{if(['player_growth','player_stats','growth_operation','combat','entity_state','entity_removed','update','attack_stopped'].includes(e.type)){
  t415Events.push(structuredClone(e));if(t415Events.length>2000)t415Events.shift();}return prior(e)};}"""


class Run(base.Run):
    def __init__(self, *args, prior):
        super().__init__(*args); self.prior=prior; self.budget=Budget(); self.actor=None; self.plan=None; self.enemy=None
        self.remaining=4000
        self.combat_end=None; self.events=[]; self.body=None; self.move_receipt=None
        self.report.update(tool='T415', fixed_target=entry.NEW, prior_report=PRIOR, prior_report_sha256=PRIOR_SHA,
            kills=[], movement=[], growth_events=[], outcome='not_started', limits=[
                'Map130 only; <=80 normal canvas movement segments, <=5 distinct target clicks, <=6 stops, <=120s combat, <=240s run.',
                'Normal DOM only. No assumed XP formula, no promised level, no replay or generated outcomes.',
                'Death after own hits is bounded observation, not exclusive kill/XP attribution. No new SQL/save proof.',
                'T410 selected entry fields compared on this necessary login; later allocation persistence remains unverified.',
                'Runtime PID/cwd/loaded source independently attested by root; raw actual capture is root-only.'])

    def inspect(self, state):
        entry.owner(state,self.epoch); audit(state,self.budget,ready=state.get('ready') is True)
        require(state.get('phase') not in ('failed','reconnecting'), 'Unexpected recovery; no cross-context actions')
        if state.get('ready'):
            self.report['last_public']={k:copy(state['world'].get(k)) for k in base.FIELDS}
            self.report['latest_visible_entities']=entry.visible_entities(state)
            self.report['packet_counts']=selection.counters(state); self.report['latest_motion']=copy(state['latest']); self.save()
            value=public(state,self.epoch,self.actor); self.report['latest_public']=value
            self.save()
        return state

    def event_read(self):
        self.events=self.page.evaluate('()=>structuredClone(window.t415Events||[])')
        self.report['growth_events']=[e for e in self.events if e.get('epoch')==self.epoch]
        self.save(); return self.events

    def guard(self, route):
        req=route.request
        try:
            self.bounded(); path=urlsplit(req.url).path; body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body), 'Outside normal growth allowlist')
            if req.method=='POST':
                require(not self.report['errors'], 'Earlier browser error'); unchanged(self.source,self.head); state=self.state()
                if path==LOGIN:self.preflight(state)
                else:self.inspect(state)
                if path==SELECT: require(digest(body)==digest(lobby(state,self.epoch,self.prior['listed_full_rows'])), 'Fresh slot2 selection changed')
                if path in (MOVE,ATTACK,ALLOCATE):
                    require(healthy(public(state,self.epoch,self.actor)), 'Death/half-health threshold; close only')
                if path==MOVE:
                    require(self.plan and digest(body)==digest(dict(epoch=self.epoch,actors=self.plan['actors'])) and state.get('pending') is None, 'Exact current DOM movement intent required')
                    live=self.page.evaluate(PLAN,dict(self.plan['next'],inFlight=True))
                    require(live and all(live.get(k)==self.plan[k] for k in ('epoch','map','actor','origin','next','actors'))
                        and 1<len(live['native'])<=7, 'Navigation/collision context changed')
                if path==ATTACK:
                    require(self.combat_end and time.monotonic()<self.combat_end and self.enemy is not None, 'Combat budget unavailable')
                    target(state,self.enemy['key'],self.enemy)
                    require(digest(body)==digest(dict(epoch=self.epoch,target=self.enemy['key'],actor=3)), 'Only own ordinary attack')
                    require(not self.page.locator('#pets-attack').is_checked(), 'Pets must remain unchecked')
                if path==STOP: require(digest(body)==digest(dict(epoch=self.epoch)) and state.get('pending') is None, 'Normal idle stop only')
                if path==ALLOCATE:
                    require(any(e.get('type')=='player_growth' and e.get('epoch')==self.epoch and e.get('actor_kind')==3
                        and e.get('free_points',0)>0 for e in self.event_read()), 'Own actual B8 missing')
                    self.body=allocation(state,self.epoch,body); self.before_counts=selection.counters(state)
                    self.report['allocation_before']=public(state,self.epoch,self.actor); self.report['allocation_intent']=self.body
                    self.report['allocation_counts_before']=self.before_counts
                if path==LOGOUT: require(body=={}, 'Normal logout body differs')
                self.budget.claim(path,self.enemy['key'] if path==ATTACK else None)
                if path==LOGIN:self.owned=True; self.report['ended_offline']=False
                self.report['requests'].append(dict(path=path,method='POST',stage=self.stage,body=body)); self.save()
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self, reply):
        super().response(reply)
        path=urlsplit(reply.url).path
        if path in (MOVE,ATTACK,STOP,ALLOCATE):self.report['responses'].append(dict(path=path,status=reply.status,stage=self.stage))

    def stop(self):
        self.stage='stop';self.click('#battle-stop',STOP)
        self.wait(lambda s:s.get('pending') is None and s['world']['combat']['target'] is None)

    def walk(self):
        self.stage='move'
        while True:
            state=self.inspect(self.state())
            if not healthy(public(state,self.epoch,self.actor)):return 'half_health_or_death'
            if self.budget.counts.get(MOVE,0)>=MAX_MOVES or time.monotonic()>self.end-20:return 'movement_budget_exhausted'
            for key in state['world']['entities']:
                try: target(state,key)
                except helper.HarnessFailure: continue
                return None
            self.plan=self.page.evaluate(PLAN,dict(x=70,y=129))
            if self.plan and self.plan.get('arrived'):return 'no_live_low_level_target'
            if not self.plan:self.page.wait_for_timeout(100);continue
            before=selection.counters(state); self.report['movement'].append(dict(plan=copy(self.plan)))
            with self.page.expect_response(lambda r:r.url==ORIGIN+MOVE) as reply:
                self.page.mouse.click(**self.plan['click'])
            require(reply.value.status==200,'Movement unknown; never retry')
            requested=self.plan['actors'][0]['target']
            result=self.wait(lambda s:s.get('pending') is None and any(u.get('slot')==0 and u.get('target')==requested
                and u.get('position_valid') is not False for u in s['latest'])
                and selection.counters(s).get('zone:receive:117',0)>before.get('zone:receive:117',0))
            self.report['movement'][-1].update(authoritative_latest=copy(result['latest']),counts=selection.counters(result))
            self.save()

    def fight(self):
        self.combat_end=min(self.end-20,time.monotonic()+120)
        while len(self.budget.targets)<MAX_ATTACKS and time.monotonic()<self.combat_end:
            state=self.inspect(self.state()); self.event_read(); p=public(state,self.epoch,self.actor)
            if not healthy(p):return 'half_health_or_death'
            if p['player']['free_points']>0:return 'level_with_points'
            candidates=[]
            for key in state['world']['entities']:
                if key in self.budget.targets:continue
                try:candidates.append(target(state,key))
                except helper.HarnessFailure:pass
            if not candidates:return 'no_live_low_level_target'
            self.enemy=min(candidates,key=lambda e:sum(abs(e['cell'][i]-state['latest'][0]['cell'][i]) for i in (0,1)))
            key=self.enemy['key']; floor=state['last_event_id']; self.stage='combat'
            self.page.locator('#monster-list').select_option(key); self.click('#battle-attack',ATTACK)
            deadline=min(self.combat_end,time.monotonic()+30); dead=None
            while time.monotonic()<deadline:
                state=self.inspect(self.state()); events=self.event_read(); p=public(state,self.epoch,self.actor)
                if not healthy(p):return 'half_health_or_death'
                if any(e.get('id',0)>floor and e.get('type')=='entity_removed' and e.get('key')==key for e in events):return 'target_removed_unknown'
                try: current=target(state,key,self.enemy,alive=False)
                except helper.HarnessFailure:return 'target_changed_unknown'
                if current['hp']==0 or current.get('status')==1:
                    hits=[e for e in events if e.get('id',0)>floor and e.get('type')=='combat'
                        and e.get('source')==f'3:{self.actor}' and e.get('target')==key]
                    if not any(e.get('damage',0)>0 for e in hits):return 'death_without_own_hit_evidence'
                    dead=dict(before=self.enemy,after=current,own_hits=hits);self.report['kills'].append(dead)
                if dead or p['player']['free_points']>0:break
                self.page.wait_for_timeout(100)
            self.stop(); self.enemy=None
            state=self.inspect(self.state());self.event_read()
            if state['world']['player']['free_points']>0:return 'level_with_points'
            if not dead:return 'no_bounded_kill'
        return 'combat_budget_exhausted'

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
        self.page.wait_for_function('()=>!!window.growthUI&&!!window.worldPreview&&!!window.characterSelectionUI')
        self.page.evaluate(EVENTS);self.stage='login';self.click('#character-login',LOGIN)
        state=self.wait(lambda s:s.get('phase')=='selecting');self.identity=lobby(state,self.epoch,self.prior['listed_full_rows'])
        self.report['protected_full_rows']=copy(state['character_selection']['characters'][:2])
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select';self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+SELECT) as reply:self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Selection failed');state=self.wait(lambda s:s.get('ready') is True)
        self.baseline=public(state,self.epoch);self.actor=self.baseline['player']['entity_id'];self.report['entry_public']=copy(self.baseline)
        prior=self.prior['entry_public']
        require(all(self.baseline[k]==prior[k] for k in base.FIELDS if k!='player')
            and all(self.baseline['player'][k]==prior['player'][k] for k in ('name','type','level','cell','gold','free_points','stats')), 'T410 selected entry persistence differs')
        self.report['t410_selected_reentry_verified']=True;self.report['entry_visible_entities']=entry.visible_entities(state)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&growthUI.world===gameplay.world',arg=self.epoch)
        self.page.locator('#pets-attack').uncheck()
        outcome=self.walk()
        entry.Run.shot_panel(self,'#world','01-normal-map.png')
        if outcome is None:outcome=self.fight()
        state=self.inspect(self.state())
        if state['world']['combat']['target'] is not None:self.stop()
        self.event_read();self.report['outcome']=outcome
        if outcome=='level_with_points':
            self.page.locator('[data-panel-target="role-panel"]').click();self.stage='allocate'
            self.page.locator('#growth-power').click();self.click('#growth-confirm',ALLOCATE)
            state=self.wait(lambda s:(s.get('growth_operation') or {}).get('status') in ('confirmed','conflict','unconfirmed'))
            receipt=confirmation(state,self.epoch,self.body,self.before_counts)
            after=public(state,self.epoch,self.actor); before=self.report['allocation_before']
            require(all(after[k]==before[k] for k in base.FIELDS if k!='player')
                and after['player']['gold']==before['player']['gold'],'Unrelated allocation assets changed')
            self.page.wait_for_function('id=>growthUI.operation?.request_id===id&&growthUI.operation.status==="confirmed"&&!growthUI.busy',arg=self.body['request_id'])
            view=self.page.evaluate('()=>({receipt:structuredClone(growthUI.operation),player:structuredClone(growthUI.world.player),status:document.getElementById("growth-status").textContent})')
            require(view['receipt']==receipt and view['player']==state['world']['player'] and '服务器已确认' in view['status'],'Real UI receipt differs')
            self.report['allocation_receipt']=receipt;self.report['role_view']=view
            entry.Run.shot_panel(self,'#role-panel','02-real-growth-receipt.png')
        state=self.inspect(self.state());self.event_read();self.report['after_public']=public(state,self.epoch,self.actor)
        self.report['final_visible_entities']=entry.visible_entities(state)
        xp=any(e.get('type')=='player_growth' and e.get('epoch')==self.epoch and e.get('actor_kind')==3 and 'experience' in e for e in self.events)
        self.report['natural_sample']='level_and_allocation' if self.body else 'xp_without_level' if xp else 'kill_without_xp' if self.report['kills'] else 'no_kill'
        require(STATIC<=self.report['assets'].keys(),'Actual static responses missing')
        self.stage='logout';self.click('#live-disconnect',LOGOUT);ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1));self.owned=False;self.report['ended_offline']=True
        audit(ended,self.budget,ready=True);self.report['status']='observed' if self.body else 'partial'

    def execute(self):
        try:self.normal()
        except BaseException as error:self.report.update(status='partial' if self.report.get('entry_public') else 'failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.page:
                try:self.event_read()
                except BaseException:pass
            if self.owned:
                self.stage='cleanup';self.end=time.monotonic()+35;self.remaining=8
                try:
                    self.report['closes'].append(entry.cleanup_owned(self.opener,self.state,self.epoch,self.budget,self.post_record))
                    self.owned=False;self.report['ended_offline']=True
                except BaseException as error:self.report.update(cleanup_error=safe_error(error),root_action_required=True)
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
            self.report['post_counts']=self.budget.counts;self.report['finished_utc']=datetime.now(timezone.utc).isoformat();self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','outcome','natural_sample','ended_offline','root_action_required')}))
        return 0 if self.report['status']=='observed' else 2 if self.report['status']=='partial' else 1


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused');parser=base.parser();parser.description=__doc__;args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes()));return 0
    require(args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0 and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
        and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0) or
             (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch==args.expected_offline_epoch-1 and args.expected_zone_connections in (0,1))),
        'Root lease and fresh runtime/offline attestations required')
    source,head=hashes(),selection.commit();require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head);require(set(OWN)|{PRIOR}<=tracked.keys(),'Committed driver/evidence required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    path=ROOT/args.output;require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused');out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t415-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    prior=json.loads(base.read_regular(ROOT/PRIOR));require(prior['status']=='observed','Prior T410 sample missing')
    out.mkdir();run=Run(args,source,head,loaded,out,prior=prior);run.report['tool_tracked_tree_sha256']=tracked
    return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))));raise SystemExit(1)
