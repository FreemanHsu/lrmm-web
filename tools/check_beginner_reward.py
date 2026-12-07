"""T429 root-only slot2 first reward OR independent passive reentry.

Import/help/digest/tests are offline. Execution requires a frozen reviewed root
runtime/checkout and exclusive lease. Public receipts are not independent
journal-byte proof: root validates and archives the private bytes separately.
Never retries, creates heroes, reads credentials, uses SQL or controls processes.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import check_growth_reentry as growth
sys.path.pop(0)
base, entry, selection, helper = growth.base, growth.entry, growth.selection, growth.helper
require, copy, digest, safe_error, ORIGIN = growth.require, growth.copy, growth.digest, growth.safe_error, growth.ORIGIN
reward = entry.module('t429_reward', 'tests/browser/test_starter_reward_live.py')
sys.path.insert(0, str(ROOT/'gateway'))
from starter_reward_configuration import load_starter_configuration
from starter_reward_snapshot import _inventory, _pets, _quests, PROFILE
sys.path.pop(0)
walk = growth.previous
LOGIN, SELECT, MOVE, LOGOUT = walk.LOGIN, walk.SELECT, walk.MOVE, walk.LOGOUT
OPEN, REWARD = '/api/npc/open', reward.REWARD
POSTS = (LOGIN, SELECT, MOVE, OPEN, REWARD, LOGOUT)
IDENTITY = dict(slot=2, name='1707120702', type=0)
PRIOR = 'docs/evidence/t419-reentry-02/report.json'
PRIOR_SHA = '9c48923366ae598a9cf2f93977d96e61df1370e7dc97d761f1b46a8e64b51c9d'
OWN = ('tools/check_beginner_reward.py', 'tests/unit/test_beginner_reward_driver.py', 'docs/tasks/T429-beginner-reward-live.md')
MONSTERS = (1, 2, 3, 4, 5, 204, 205, 206)
MAX_MOVES = 32
STATIC = {'/', '/starter-reward-ui.js', '/npc-ui.js', '/gameplay-ui.js', '/gameplay-assets.js', '/world-player.js', '/navigation.js', '/live-connection.js'}


def hashes():
    result = growth.hashes()
    paths = [*OWN, PRIOR, 'tests/browser/test_starter_reward_live.py', 'tests/browser/test_starter_menu_live.py',
        'tools/verify_starter_source_archive.py', 'tools/research_item_duration.py',
        'docs/evidence/t228-starter-manifest-01.json', 'docs/evidence/t229-starter-derived-manifest-01.json',
        reward.menu.archive.ARCHIVE.relative_to(ROOT).as_posix()]
    paths += [p.relative_to(ROOT).as_posix() for p in (ROOT/'web/gameplay').glob('*.png')]
    paths += [name for name in ('assets-manifest.json', 'web/assets-manifest.json') if (ROOT/name).is_file()]
    for name in paths: result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T419 reentry evidence changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def owner(state, connection_epoch, last_epoch, rewarded):
    epoch = state.get('epoch')
    require(type(epoch) is int and connection_epoch <= last_epoch <= epoch <= connection_epoch+int(rewarded)
        and selection.owned_context(state, epoch, 0) and state.get('connected') is True,
        'Owned connection epoch/retry changed')
    zones = state.get('transport', {}).get('zone_connections')
    reward.close_identity(connection_epoch, epoch, zones)
    if state.get('world'):
        p = state['world']['player']
        require(p.get('name') == IDENTITY['name'] and type(p.get('type')) is int and p['type'] == 0, 'Wrong owned hero')
    return epoch, zones


def public(state, epoch):
    require(selection.owned_context(state, epoch, 0) and state.get('connected') is True
        and state.get('phase') == 'online' and state.get('ready') is True, 'Complete owned online world required')
    world = state['world']; p = world['player']; base.stats(p)
    require(p.get('name') == IDENTITY['name'] and type(p.get('type')) is int and p['type'] == 0
        and p.get('level') == 6 and p.get('free_points') == 24, 'Dedicated saved level6/free24 required')
    require(all(world.get(k) is True for k in base.FIELDS[-3:]), 'Full current asset barriers required')
    require(world['map'] == state['map'] and world['map'] in ('130', '057'), 'Unexpected map')
    require(type(p.get('gold')) is int and p['gold'] == 12000 and type(world.get('skill_points')) is int
        and world['skill_points'] == 5 and world['skills'] == [], 'Saved GP12000/SP5/skills changed')
    require(walk.healthy(dict(player=p)) and world.get('combat', {}).get('target') is None
        and not world.get('pickup_pending'), 'Healthy idle role required')
    _inventory(world['inventory']); _pets(world['pets']); _quests(world['quests'])
    return dict({k:copy(world[k]) for k in base.FIELDS}, epoch=epoch)


def before_reward(value, reference):
    growth.saved(value, reference)
    require(value['map'] == '130' and value['player'].get('nickname') == 0, 'Empty original map130 baseline required')


def npc_target(state, near=False):
    rows = [e for e in state['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == 383]
    require(len(rows) == 1, 'One actual visible kind5 resource383 required')
    e = rows[0]
    require(type(e.get('id')) is int and 0 <= e['id'] < 64 and e.get('key') == f"5:{e['id']}"
        and e.get('status') != 1 and type(e.get('cell')) is list and len(e['cell']) == 2
        and all(type(n) is int and 0 <= n <= 255 for n in e['cell']), 'Invalid actual NPC identity')
    if near:
        motion = [m for m in state['latest'] if m.get('slot') == 0]
        require(len(motion) == 1 and motion[0].get('position_valid') is True
            and not motion[0].get('position_requires_resync')
            and all(max(abs(a-b) for a,b in zip(motion[0][field],e['cell'])) <= 16 for field in ('cell','target'))
            and state.get('pending') is None,
            'Stationary confirmed near-NPC position required')
        require(state.get('npc_capabilities', {}).get('383') == dict(open=True, choices=[]), 'NPC policy differs')
    return {k:copy(e[k]) for k in ('key','kind','id','resource','cell')}


def menu(state, npc, request_id, items):
    require(npc_target(state, True) == npc, 'NPC changed')
    flow = state.get('npc_session') or {}; d = flow.get('dialog')
    require(flow.get('pending') is None and flow.get('uncertain') is False and type(d) is dict
        and d.get('npc') == npc['id'] and d.get('resource') == 383 and d.get('request_id') == request_id
        and type(d.get('revision')) is int and d['revision'] > 0 and d.get('items') == items
        and d.get('text') == items[0]['text'] and d.get('text_encoding_valid') is True
        and d.get('options') == items[1:], 'Actual current original A7 differs')
    counts = selection.counters(state)
    require(counts.get('zone:send:166') == counts.get('zone:receive:167') == 1, 'Unique normal open/A7 required')
    return copy(d)


def candidate(state, npc, dialog):
    summary = state.get('starter_reward') or {}; c = summary.get('candidate')
    require(summary.get('available') is True and summary.get('storage_fault') is False
        and summary.get('operations') == [] and type(c) is dict
        and type(c.get('baseline_digest')) is str and re.fullmatch('[0-9a-f]{64}', c['baseline_digest']), 'Fresh current reward candidate required')
    expected = dict(epoch=state['epoch'], profile=PROFILE, npc_key=npc['key'], expected_resource=383,
        revision=dialog['revision'], baseline_digest=c['baseline_digest'])
    require(digest(c) == digest(expected), 'Candidate envelope differs')
    return copy(c)


class Budget:
    def __init__(self, mode='grant'): self.mode=mode; self.used=set(); self.counts={}
    def claim(self, path):
        require(path in POSTS or path == entry.CANCEL, 'Forbidden POST')
        key = 'close' if path in (LOGOUT, entry.CANCEL) else path
        require('close' not in self.used and self.counts.get(key, 0) < (MAX_MOVES if path == MOVE else 1), 'Attempt spent; never retry')
        if key != 'close':
            require((path == LOGIN and not self.used) or (path == SELECT and self.used == {LOGIN})
                or (self.mode == 'grant' and SELECT in self.used and REWARD not in self.used
                    and ((path == MOVE and OPEN not in self.used) or path == OPEN or path == REWARD and OPEN in self.used)), 'Wrong mode/order')
        self.used.add(key); self.counts[key] = self.counts.get(key, 0)+1


def audit(state, budget, ready=False):
    counts = selection.counters(state); rewarded = REWARD in budget.used
    caps = {100:1+int(rewarded), 105:1+int(rewarded), 114:budget.counts.get(MOVE,0),
        166:budget.counts.get(OPEN,0)+budget.counts.get(REWARD,0)}
    for key,n in counts.items():
        if key.startswith('zone:send:') and n:
            op = key.rsplit(':',1)[1]
            require(op == 'None' or op.isdecimal() and int(op) in caps and n <= caps[int(op)], 'Forbidden/excess Zone send')
        if key.startswith('manager:send:') and n:
            require(key in {'manager:send:0','manager:send:2','manager:send:6'} and n == 1, 'Forbidden Manager send')
    if ready:
        require(all(counts.get(f'zone:{d}:{op}',0) >= 1 for d,op in
            (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))), 'Actual full entry packets required')
    return counts


def permitted(method, url, static, stage, owned, body=None):
    u = urlsplit(url)
    if u.scheme != 'http' or u.netloc != '127.0.0.1:18800' or '?' in url or '#' in url: return False
    if method == 'GET': return u.path in helper.READ_API or u.path in static and not u.path.startswith('/api')
    if method != 'POST' or type(body) is not dict: return False
    if u.path == LOGIN: return not owned and stage == 'login' and digest(body) == digest({'select_character':True})
    return owned and u.path in POSTS and stage == {SELECT:'select', MOVE:'move', OPEN:'open', REWARD:'submit', LOGOUT:'logout'}.get(u.path)


def result_receipt(state, intent, stage, manifest):
    row = reward.receipt(state, intent['request_id']); value = public(state, state['epoch'])
    require(digest(row.get('intent')) == digest(intent) and digest(row.get('identity')) == digest(IDENTITY) and row.get('original_epoch') == intent['epoch']
        and row.get('stored_delivery') == {'state':'may_have_sent','reason':None} and row.get('storage_fault') is False
        and row.get('blocks_actions') is False and row.get('expected_manifest') == dict(state='configuration_derived',digest=manifest['digest'],provenance='external_loader_responsibility'), 'Exact current marked receipt differs')
    post = row['postcondition'][stage]
    require(type(post) is dict and post.get('stage') == stage and post.get('state') == 'visible_targets_match'
        and post.get('epoch') == state['epoch'] and post.get('differences') == []
        and type(post.get('digest')) is str and re.fullmatch('[0-9a-f]{64}', post['digest'])
        and post.get('persistence') == 'unverified' and post.get('revive') == 'unknown', 'Current public postcondition missing/different')
    require(value['map'] == '057' and value['player'].get('nickname') == 1 and value['inventory']['equipment'] == {}
        and value['quests'] == {}, 'Destination full assets/title differ')
    items = Counter()
    for item in value['inventory']['pocket'].values(): items[item['item']] += item['count']
    require(items == Counter({r['resource']:r['expected_quantity'] for r in manifest['item_totals']})
        and len(value['inventory']['pocket']) == 12, 'Actual reward quantities/slots differ')
    ordered = sorted(value['pets'].values(), key=lambda p:p['slot'])
    require([p['resource'] for p in ordered] == [p['resource'] for p in manifest['pet_calls']]
        and [p['slot'] for p in ordered] == list(range(6)) and all(p['storage'] == 1 and p['variant'] == 1 for p in ordered), 'Actual pet slots/resources differ')
    require(all(item['duration'] == 10800 for item in value['inventory']['pocket'].values() if item['item'] == 8326), 'Untouched pocket8326 duration differs')
    checks = post.get('checks'); require(type(checks) is list and checks and all(c.get('matches') is True for c in checks), 'Postcondition checks incomplete')
    needed = dict(identity=IDENTITY,map='057',**{'player.gold':12000,'player.nickname':1,'skill_points':5,'skills':[],'inventory.equipment':{},'pets.pocket_slots':list(range(6))})
    for path,target in needed.items():
        require(digest([c for c in checks if c.get('path') == path]) == digest([dict(path=path,expected=target,actual=target,matches=True)]), 'Critical public receipt check differs')
    return copy(row), value


def saved_reward(before, after):
    require(after['epoch'] > before['epoch'], 'Independent later entry required')
    require(all(after['player'].get(k) == before['player'].get(k) for k in (*growth.SAVED_PLAYER,'nickname'))
        and all(after[k] == before[k] for k in ('map','inventory','skills','skill_points','quests')), 'Selected saved assets/stats/GP/SP differ')
    omit = {'generation','projection_revision','provenance','origin','record_hex','raw_hash'}
    project = lambda v:{k:{f:copy(x) for f,x in p.items() if f not in omit} for k,p in v['pets'].items()}
    require(project(before) == project(after), 'Selected actual pet records differ')


def read_grant(path, sha, manifest):
    raw = base.read_regular(path)
    require(type(sha) is str and re.fullmatch('[0-9a-f]{64}',sha) and hashlib.sha256(raw).hexdigest() == sha, 'Pinned grant report SHA differs')
    r = json.loads(raw, object_pairs_hook=entry.creation.unique_pairs)
    require(r.get('tool') == 'T429' and r.get('mode') == 'grant' and r.get('status') == 'observed'
        and r.get('actual_game_server') is True and r.get('synthetic_events') is False and r.get('errors') == []
        and all(r.get(k) is True for k in ('ended_offline','source_hashes_stable','assets_stable','cancel_zero_post')),
        'Completed actual grant report required')
    intent = r['reward_intent']; after = r['after_public']; ep = intent['epoch']
    reference=json.loads(base.read_regular(ROOT/PRIOR))['after_public'];before_reward(r['reward_before'],reference)
    require(all(after['player'][k]==reference['player'][k] for k in growth.SAVED_PLAYER),'Prior grant saved growth differs')
    require(r['reward_counts_before'].get('zone:send:166')==1 and r['packet_counts'].get('zone:send:166')==2,'Prior unique original open/reward packets missing')
    require(r['protected_full_rows'] == json.loads(base.read_regular(ROOT/PRIOR))['protected_full_rows']
        and r['closes'] == [dict(epoch=ep,complete=True,roles=['login','manager','zone','zone'])]
        and after['epoch'] == ep+1 and r['destination_receipt']['identity'] == IDENTITY, 'Prior grant owner/close differs')
    paths = [q['path'] for q in r['requests']]
    require(paths[:2] == [LOGIN,SELECT] and paths[-3:] == [OPEN,REWARD,LOGOUT]
        and all(p == MOVE for p in paths[2:-3]) and len(paths[2:-3]) <= MAX_MOVES, 'Prior business budget differs')
    state = dict(mode='standalone',retry=0,connected=True,ready=True,phase='online',epoch=after['epoch'],map='057',
        world={**copy(after),'combat':{'target':None}},starter_reward=dict(storage_fault=False,operations=[r['destination_receipt']]))
    result_receipt(state,intent,'destination_entry',manifest)
    require(r['destination_receipt']['postcondition'].get('reentry') is None, 'Prior report already contains a reentry')
    return r


EVENTS = """()=>{window.t429Events=[];const prior=worldPreview.live.onEvent;
 worldPreview.live.onEvent=e=>{if(['update','player_stats','player_growth','starter_reward','map','phase','entity_state'].includes(e.type)){
 const row={};for(const k of ['id','type','epoch','map','slot','cell','target','position_valid','stats','free_points','key','hp','max_hp'])if(e[k]!==undefined)row[k]=structuredClone(e[k]);
 t429Events.push(row);if(t429Events.length>3000)t429Events.shift();}return prior(e)};
 window.t429Clicks=[];document.getElementById('world').addEventListener('pointerup',e=>{
 const c=e.currentTarget,b=c.getBoundingClientRect(),v=worldPreview;
 t429Clicks.push({cell:WorldNavigation.worldToGrid((e.clientX-b.left)*c.width/b.width+v.camera.x,(e.clientY-b.top)*c.height/b.height+v.camera.y),
 selectedMonster:gameplay.selected,selectedNpc:npcUI.selected,status:document.getElementById('status').textContent});
 if(t429Clicks.length>64)t429Clicks.shift();});}"""

PLAN = walk.PLAN  # Existing own-HTTP-pending nuance, without another implementation.
# Current read-only hit tests mirror the actual pointerup selection regions.
# Keep PLAN as the independent navigation guard after a real DOM request exists.
CLICK_PLAN = """goal=>{const plan=("""+PLAN+""");const first=plan(goal);if(!first||first.arrived)return first;
 const v=worldPreview,c=document.getElementById('world'),b=c.getBoundingClientRect(),N=WorldNavigation;
 for(let i=first.native.length-1;i>0;i--){const candidate=plan({...first.native[i],inFlight:goal.inFlight});if(!candidate||candidate.arrived)continue;
 const center=N.gridToWorld(candidate.next.x,candidate.next.y);
 for(const [dx,dy] of [[0,0],[12,0],[-12,0],[0,6],[0,-6],[20,0],[-20,0],[0,10],[0,-10]]){
 const x=center.x+dx,y=center.y+dy,cell=N.worldToGrid(x,y),sx=x-v.camera.x,sy=y-v.camera.y;
 if(cell.x!==candidate.next.x||cell.y!==candidate.next.y||sx<4||sy<4||sx>c.width-4||sy>c.height-4)continue;
 const click={x:b.left+sx*b.width/c.width,y:b.top+sy*b.height/c.height};
 if(document.elementFromPoint(click.x,click.y)!==c)continue;
 if(Object.values(npcUI.world?.entities||{}).some(e=>{const p=N.gridToWorld(...e.cell);return e.kind===5&&Math.abs(p.x-x)<30&&y>p.y-70&&y<p.y+15}))continue;
 if(Object.values(gameplay.world?.entities||{}).some(e=>{const p=gameplay.pos(e.key);return e.kind===4&&p&&Math.abs(p.x-x)<32&&y>p.y-80&&y<p.y+12}))continue;
 if(Object.values(gameplay.world?.drops||{}).some(d=>{const p=N.gridToWorld(...d.cell);return Math.abs(p.x-x)<24&&Math.abs(p.y-y)<30}))continue;
 return {...candidate,click,hit_check:{cell,canvas:true,entity:false,drop:false}};}}
 throw Error('No visible unoccupied bounded canvas step');}"""
APPROACH = """cell=>{const v=worldPreview,p=v.sim.player.cell;let candidates=[];
 for(let x=cell[0]-10;x<=cell[0]+10;x++)for(let y=cell[1]-10;y<=cell[1]+10;y++){
  if(!v.nav.walkable({x,y}))continue;const r=v.nav.find(p,{x,y});if(r.status==='ok')candidates.push({x,y,n:r.path.length});}
 candidates.sort((a,b)=>a.n-b.n||a.x-b.x||a.y-b.y);if(!candidates.length)throw Error('No reachable NPC approach');
 return {x:candidates[0].x,y:candidates[0].y};}"""
ART = """ids=>ids.map(id=>{const a=gameplay.actorAssets[String(id)],im=gameplay.images[String(id)];
 return {resource:id,atlas:a?.atlas,loaded:!!im?.complete&&im.naturalWidth>0,width:im?.naturalWidth,height:im?.naturalHeight};})"""


class Run(base.Run):
    def __init__(self,*args,prior,grant=None,grant_file=None):
        super().__init__(*args); self.prior=prior; self.grant=grant; self.grant_file=grant_file
        self.budget=Budget(self.args.mode); self.connection_epoch=self.epoch; self.actor=None; self.plan=None; self.npc=None; self.intent=None
        self.manifest=load_starter_configuration()['manifest']; self.items=reward.menu.original_menu(); self.remaining=5000; self.end=time.monotonic()+400
        self.report.update(tool='T429',mode=self.args.mode,prior_report=PRIOR,prior_report_sha256=PRIOR_SHA,movement=[],
            grant_report=self.args.grant_report,grant_report_sha256=self.args.grant_report_sha256,
            durable_bytes_verified=False,limits=['One slot2 session. At most32 bounded normal canvas movements; no attack/pickup/other assets.',
            'Grant: original383 choice2 once; cancel zero sends; uncertain never retries. Reentry: login/select/logout only.',
            'Public stored_delivery/postconditions do not independently prove durable journal bytes; root audits and archives them separately.',
            'Actual random pet records retained; no permanent wire identity or SQL/crash/long-term timing claim.',
            'Only untouched pocket8326 uses T252 10800-second rule; other durations retained as raw observed values.',
            'PID/cwd/loaded commit are fresh root attestations; HTTP bodies/source hashes/real page screenshots recorded.'])

    def preflight(self,state):
        require(helper.is_offline(state) and state.get('epoch')==self.args.expected_offline_epoch
            and state.get('retry')==0 and state.get('world') is None and state.get('character_selection') is None
            and state.get('pending') is None and state.get('transport',{}).get('zone_connections')==0,'Fresh offline preflight differs')
        if self.args.fresh_start:require(state.get('transport',{}).get('last_close') is None,'Fresh process has close history')
        else:reward.validate_closed(state,self.args.expected_close_epoch,self.args.expected_offline_epoch-1,self.args.expected_zone_connections)

    def inspect(self,state):
        self.epoch,zones=owner(state,self.connection_epoch,self.epoch,REWARD in self.budget.used)
        require(state.get('phase') not in ('failed','reconnecting'), 'Unexpected recovery; close only')
        self.report['packet_counts']=audit(state,self.budget,ready=state.get('ready') is True)
        self.report['latest_reward_summary']=copy(state.get('starter_reward'))
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch); self.report['last_public']=value
            if self.args.mode == 'grant' and REWARD not in self.budget.used: before_reward(value,self.prior['after_public'])
            if self.actor is not None and self.epoch == self.connection_epoch: require(value['player']['entity_id'] == self.actor,'Actor changed')
        self.save(); return state

    def guard(self,route):
        req=route.request
        try:
            self.bounded(); path=urlsplit(req.url).path; body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body), 'Outside normal reward allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error'); unchanged(self.source,self.head)
                if self.grant_file: require(hashlib.sha256(base.read_regular(self.grant_file)).hexdigest()==self.args.grant_report_sha256,'Pinned grant changed')
                s=self.state()
                if path==LOGIN:self.preflight(s)
                else:self.inspect(s)
                if path==SELECT:require(digest(body)==digest(growth.lobby(s,self.epoch,self.prior['protected_full_rows'])),'Fresh slot2 selection differs')
                if path in (MOVE,OPEN,REWARD):before_reward(public(s,self.epoch),self.prior['after_public'])
                if path==MOVE:
                    require(self.plan and digest(body)==digest(dict(epoch=self.epoch,actors=self.plan['actors'])) and s.get('pending') is None,'Exact current canvas movement required')
                    current=self.page.evaluate(PLAN,dict(self.plan['next'],inFlight=True))
                    require(current and all(current.get(k)==self.plan[k] for k in ('epoch','map','actor','origin','next','actors')) and 1<len(current['native'])<=7,'Navigation/collision changed')
                if path==OPEN:
                    require(npc_target(s,True)==self.npc and type(body.get('request_id')) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id'])
                        and digest(body)==digest(dict(epoch=self.epoch,request_id=body['request_id'],npc_key=self.npc['key'],expected_resource=383)),'Exact actual NPC open required')
                    self.open_id=body['request_id']
                if path==REWARD:
                    d=menu(s,self.npc,self.open_id,self.items); c=candidate(s,self.npc,d)
                    require(self.report.get('cancel_zero_post') is True and c==self.frozen_candidate
                        and type(body.get('request_id')) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id'])
                        and digest(body)==digest(dict(c,request_id=body['request_id'])),'Exact unchanged normal confirmation required')
                    self.intent=copy(body);self.report.update(reward_intent=self.intent,reward_before=public(s,self.epoch),reward_counts_before=selection.counters(s))
                if path==LOGOUT: require(body=={},'Normal logout body required')
                self.budget.claim(path)
                if path==LOGIN:self.owned=True;self.report['ended_offline']=False
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=body));self.save()
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path in (MOVE,OPEN,REWARD): self.report['responses'].append(dict(path=urlsplit(reply.url).path,status=reply.status,stage=self.stage))

    def walk(self):
        self.stage='move'
        while True:
            s=self.inspect(self.state())
            visible=[e for e in s['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==383]
            if visible:
                current=npc_target(s)
                require(self.npc is None or current==self.npc,'Bound actual NPC changed; close only')
                self.npc=current
                try:npc_target(s,True);return
                except helper.HarnessFailure:pass
            elif self.npc is not None: require(False,'Bound actual NPC disappeared; close only')
            require(self.budget.counts.get(MOVE,0)<MAX_MOVES,'Movement budget exhausted')
            self.page.locator('#world').scroll_into_view_if_needed()
            goal=self.page.evaluate(APPROACH,self.npc['cell'] if self.npc else [134,151]);self.plan=self.page.evaluate(CLICK_PLAN,goal)
            if not self.plan:self.page.wait_for_timeout(100);continue
            require(not self.plan.get('arrived'),'No proven stationary in-range arrival')
            counts=selection.counters(s);self.report['movement'].append(dict(plan=copy(self.plan),npc=copy(self.npc)))
            try:
                with self.page.expect_response(lambda r:r.url==ORIGIN+MOVE) as reply:self.page.mouse.click(**self.plan['click'])
            finally:
                self.report['canvas_clicks']=self.page.evaluate('()=>structuredClone(window.t429Clicks||[])');self.save()
            require(reply.value.status==200,'Movement unknown; never retry')
            target=self.plan['actors'][0]['target']
            s=self.wait(lambda s:s.get('pending') is None and any(u.get('slot')==0 and u.get('target')==target and u.get('position_valid') is True for u in s['latest'])
                and selection.counters(s).get('zone:receive:117',0)>counts.get('zone:receive:117',0))
            self.report['movement'][-1].update(authoritative_latest=copy(s['latest']),counts=selection.counters(s));self.save()
            self.page.wait_for_function('()=>!worldPreview.sim.player.route.length&&!worldPreview.sim.player.action&&!worldPreview.live.pending.size')

    def show_result(self,state,stage):
        receipt,value=result_receipt(state,self.intent,stage,self.manifest)
        require(all(value['player'][k]==self.prior['after_public']['player'][k] for k in growth.SAVED_PLAYER),'Saved growth/stats changed during reward')
        self.page.wait_for_function('x=>worldPreview.live.ready&&worldPreview.live.epoch===x.epoch&&gameplay.world?.map==="057"&&starterRewardUI.world===gameplay.world&&starterRewardUI.state.operations.some(r=>r.request_id===x.id&&r.postcondition?.[x.stage]?.digest===x.digest)',arg=dict(epoch=self.epoch,id=self.intent['request_id'],stage=stage,digest=receipt['postcondition'][stage]['digest']))
        if not self.page.locator('#starter-reward-panel').is_visible():self.page.locator('[data-panel-target="starter-reward-panel"]').click()
        entry.Run.shot_panel(self,'#starter-reward-panel','03-'+stage+'.png')
        self.report.update(after_public=value,**{('destination_receipt' if stage=='destination_entry' else 'reentry_receipt'):receipt})
        self.report['asset_counts']=dict(items=len(value['inventory']['pocket']),equipment=len(value['inventory']['equipment']),pets=len(value['pets']))
        self.save()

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
        self.page.wait_for_function('()=>!!window.starterRewardUI&&!!window.worldPreview&&!!window.characterSelectionUI')
        self.page.evaluate(EVENTS);self.stage='login';self.click('#character-login',LOGIN)
        s=self.wait(lambda s:s.get('phase')=='selecting');self.identity=growth.lobby(s,self.epoch,self.prior['protected_full_rows'])
        self.report['protected_full_rows']=copy(s['character_selection']['characters'][:2]);self.report['listed_full_rows']=copy(s['character_selection']['characters'])
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select';self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+SELECT) as reply:self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Select unknown; never retry')
        s=self.wait(lambda s:s.get('ready') is True and all(s.get('world',{}).get(k) is True for k in base.FIELDS[-3:]))
        self.baseline=public(s,self.epoch);self.actor=self.baseline['player']['entity_id'];self.report['entry_public']=copy(self.baseline)
        self.report['entry_visible_entities']=entry.visible_entities(s)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&starterRewardUI.world===gameplay.world',arg=self.epoch)
        if self.args.mode=='grant':
            before_reward(self.baseline,self.prior['after_public'])
            self.page.wait_for_function('ids=>ids.every(id=>gameplay.images[String(id)]?.complete&&gameplay.images[String(id)]?.naturalWidth>0)',arg=list(MONSTERS))
            self.report['monster_atlases']=self.page.evaluate(ART,list(MONSTERS))
            require(all(r['loaded'] and '/'+r['atlas'].lstrip('/') in self.report['assets'] for r in self.report['monster_atlases']),'Eight actual original atlas responses required')
            entry.Run.shot_panel(self,'#world','01-normal-map.png');self.walk()
            if not self.page.locator('#npc-panel').is_visible():self.page.locator('[data-panel-target="npc-panel"]').click()
            self.page.locator('#npc-list').select_option(self.npc['key'])
            self.stage='open';self.click('#npc-open',OPEN)
            s=self.wait(lambda s:(s.get('npc_session') or {}).get('dialog') is not None)
            self.report['actual_a7']=menu(s,self.npc,self.open_id,self.items);self.frozen_candidate=candidate(s,self.npc,self.report['actual_a7'])
            self.page.wait_for_function('()=>!npcUI.busy&&!!starterRewardUI.state.candidate&&!document.querySelector("#npc-options button[data-choice=\\"2\\"]").disabled')
            self.stage='preview';self.page.locator('#npc-options button[data-choice="2"]').click();self.page.wait_for_function('()=>!!starterRewardUI.draft')
            entry.Run.shot_panel(self,'#starter-reward-panel','02-preview.png');count=len(self.report['requests']);counts=selection.counters(self.state())
            self.page.locator('#starter-reward-cancel').click()
            require(len(self.report['requests'])==count and selection.counters(self.inspect(self.state())).get('zone:send:166')==counts.get('zone:send:166')==1
                and self.page.evaluate('()=>!starterRewardUI.draft&&!starterRewardUI.flight') and REWARD not in self.budget.used,'Cancel must send zero business requests')
            self.report['cancel_zero_post']=True;self.page.locator('#npc-options button[data-choice="2"]').click()
            self.page.wait_for_function('()=>!!starterRewardUI.draft&&!document.getElementById("starter-reward-confirm").disabled')
            self.stage='submit';self.click('#starter-reward-confirm',REWARD);self.stage='destination'
            s=self.wait(lambda s:reward.stage_ready(s,self.intent['request_id'],'destination_entry'))
            require(self.epoch==self.connection_epoch+1 and s['transport']['zone_connections']==2
                and selection.counters(s).get('zone:send:166')==2,'Actual unique grant/destination transition missing')
            self.show_result(s,'destination_entry')
        else:
            self.intent=copy(self.grant['reward_intent'])
            s=self.wait(lambda s:reward.stage_ready(s,self.intent['request_id'],'reentry'))
            self.show_result(s,'reentry');saved_reward(self.grant['after_public'],self.report['after_public'])
            require(self.report['reentry_receipt']['postcondition']['destination_entry']==self.grant['destination_receipt']['postcondition']['destination_entry'],'Original destination evidence changed')
            self.report['selected_assets_saved']=True
        s=self.inspect(self.state());self.report['final_visible_entities']=entry.visible_entities(s)
        require(STATIC<=self.report['assets'].keys(),'Actual static response bodies missing')
        _,zones=owner(s,self.connection_epoch,self.epoch,REWARD in self.budget.used)
        self.stage='logout';self.click('#live-disconnect',LOGOUT);ended=self.state()
        require(ended.get('transport',{}).get('zone_connections')==0,'Closed transport retains zones')
        self.report['closes'].append(reward.validate_closed(ended,self.connection_epoch,self.epoch,zones));self.owned=False;self.report['ended_offline']=True
        audit(ended,self.budget,ready=True)
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE missing')
        paths=[r['path'] for r in self.report['requests']]
        require(paths==[LOGIN,SELECT,LOGOUT] if self.args.mode=='reentry' else paths==[LOGIN,SELECT]+[MOVE]*self.budget.counts.get(MOVE,0)+[OPEN,REWARD,LOGOUT],'Exact normal POST sequence differs')
        self.report['status']='observed'

    def cleanup(self):
        # Existing normal authenticated close algorithm; slot2 + original and
        # current map epochs. It never calls the old slot1 cleanup helper.
        s=self.state();rewarded=REWARD in self.budget.used
        if helper.is_offline(s):
            zones=(s.get('transport',{}).get('last_close') or {}).get('roles',[]).count('zone')
            return reward.validate_closed(s,self.connection_epoch,self.epoch,zones)
        self.epoch,zones=owner(s,self.connection_epoch,self.epoch,rewarded)
        selected=copy(s.get('character_selection'));identity={k:selected.get(k) for k in ('epoch','selection_id')} if type(selected) is dict else None
        cancel=selection.cancel_body(identity) and identity['epoch']==self.epoch and selected.get('status')=='waiting'
        path,body=(entry.CANCEL,identity) if cancel else (LOGOUT,{})
        require('close' not in self.budget.used,'Close already attempted; never retry')
        with self.opener.open(ORIGIN+'/api/config',timeout=5) as response:
            require(response.status==200 and response.geturl()==ORIGIN+'/api/config','Cleanup config differs');raw=response.read(4*1024*1024+1)
        require(len(raw)<=4*1024*1024,'Cleanup config too large');token=json.loads(raw,object_pairs_hook=entry.creation.unique_pairs).get('token')
        require(type(token) is str and token,'Cleanup authentication unavailable')
        latest=self.state();require(owner(latest,self.connection_epoch,self.epoch,rewarded)==(self.epoch,zones) and latest.get('character_selection')==selected,'Cleanup owner changed')
        self.budget.claim(path);self.post_record(path)
        request=urllib.request.Request(ORIGIN+path,data=json.dumps(body).encode(),method='POST',headers={'Content-Type':'application/json','X-Bridge-Token':token})
        with self.opener.open(request,timeout=15) as response:
            require(response.status==200 and response.geturl()==ORIGIN+path,'Cleanup HTTP failed');response.read(4096)
        return reward.validate_closed(self.state(),self.connection_epoch,self.epoch,zones)

    def execute(self):
        try:self.normal()
        except BaseException as error:self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.page:
                try:self.report['observed_events']=self.page.evaluate('()=>structuredClone(window.t429Events||[])')
                except BaseException:pass
            if self.owned:
                self.stage='cleanup';self.end=time.monotonic()+35;self.remaining=8
                try:self.report['closes'].append(self.cleanup());self.owned=False;self.report['ended_offline']=True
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
            print(json.dumps({k:self.report.get(k) for k in ('status','mode','ended_offline','root_action_required')}))
        return 0 if self.report['status']=='observed' else 1


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused');parser=base.parser();parser.description=__doc__
    parser.add_argument('--mode',choices=('grant','reentry'));parser.add_argument('--grant-report');parser.add_argument('--grant-report-sha256');args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute');print(digest(hashes()));return 0
    require(args.mode and args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0 and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
        and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0) or
             (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch in (args.expected_offline_epoch-1,args.expected_offline_epoch-2) and args.expected_zone_connections in (0,1,2))), 'Root lease/fresh runtime/offline attestations required')
    source,head=hashes(),selection.commit();require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head);require(set(OWN)|{PRIOR}<=tracked.keys(),'Committed driver/evidence required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    require(any(name in source for name in ('assets-manifest.json','web/assets-manifest.json')),'Root-reviewed loaded asset manifest required')
    path=ROOT/args.output;require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused');out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t429-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    prior=json.loads(base.read_regular(ROOT/PRIOR));grant=grant_file=None
    if args.mode=='reentry':
        require(args.grant_report and args.grant_report_sha256,'Pinned actual grant required');grant_file=ROOT/args.grant_report
        grant=read_grant(grant_file,args.grant_report_sha256,load_starter_configuration()['manifest'])
    else:require(args.grant_report is None and args.grant_report_sha256 is None,'Grant uses pinned T419 only')
    out.mkdir();run=Run(args,source,head,loaded,out,prior=prior,grant=grant,grant_file=grant_file)
    run.report['tool_tracked_tree_sha256']=tracked;return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))));raise SystemExit(1)
