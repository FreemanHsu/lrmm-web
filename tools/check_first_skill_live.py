"""T436 root-only first skill run OR independent passive saved-state reentry.

Import/help/digest/tests are offline. One ordinary NPC267 learning confirmation
and one subsequent 3-SP allocation at most; unknown results never authorize
another action. No creation/reward/movement/combat/SQL/private journal/raw wire.
"""
from datetime import datetime, timezone
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import check_beginner_reward as reward
sys.path.pop(0)
growth = reward.growth
base, entry, selection, helper = reward.base, reward.entry, reward.selection, reward.helper
require, copy, digest, safe_error, ORIGIN = reward.require, reward.copy, reward.digest, reward.safe_error, reward.ORIGIN
sys.path.insert(0, str(ROOT/'gateway'))
from movement_guard import reported_near
sys.path.pop(0)
LOGIN, SELECT, LOGOUT = reward.LOGIN, reward.SELECT, reward.LOGOUT
OPEN, CHOOSE, LEARN, ALLOCATE = '/api/npc/open', '/api/npc/select', '/api/skills/learn', '/api/skills/allocate'
CHOICES = (53, 72, 82, 121)
POSTS = (LOGIN, SELECT, OPEN, CHOOSE, LEARN, ALLOCATE, LOGOUT)
PRIOR = 'docs/evidence/t429-reentry-01/report.json'
PRIOR_SHA = '20d144acec4855fd41e181d268d2449c639afc8aed342bd76accccd45bef13ad'
OWN = ('tools/check_first_skill_live.py', 'tests/unit/test_first_skill_live_driver.py', 'docs/tasks/T436-first-skill-live.md')
STATIC = {'/', '/skill-learning-ui.js', '/skill-allocation-ui.js', '/npc-ui.js', '/play-shell.js', '/live-connection.js', '/gameplay-ui.js'}
LEARNED = dict(skill=1, level=0, allocated_sp=0)
ALLOCATED = dict(skill=1, level=1, allocated_sp=3)


def hashes():
    result = reward.hashes()
    for name in (*OWN, PRIOR, 'docs/evidence/t420-first-skill-configuration-01.json', 'docs/evidence/t412-skill-allocation-configuration-01.json'):
        result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T429 reentry evidence changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def public(state, epoch, actor=None):
    require(entry.owner(state, epoch) == 1 and state.get('connected') is True and state.get('phase') == 'online'
        and state.get('ready') is True and state.get('character_selection') is None, 'Complete owned online entry required')
    w = state['world']; p = w['player']; base.stats(p)
    require(type(p.get('type')) is int and p['type'] == 0 and p.get('name') == reward.IDENTITY['name']
        and type(p.get('level')) is int and p['level'] == 6 and type(p.get('free_points')) is int
        and p['free_points'] == 24 and (actor is None or p.get('entity_id') == actor), 'Dedicated current slot2 hero required')
    require(w.get('map') == state.get('map') == '057' and all(w.get(k) is True for k in base.FIELDS[-3:]), 'Map057/full asset barriers required')
    require(type(p.get('gold')) is int and p['gold'] in (12000, 9000) and type(w.get('skill_points')) is int
        and w['skill_points'] in (5, 2) and digest(w.get('skills')) in {digest([]), digest([LEARNED]), digest([ALLOCATED])}, 'Unexpected skill or balance state')
    require(reward.walk.healthy(dict(player=p)) and state.get('pending') is None and w.get('combat', {}).get('target') is None
        and not w.get('pickup_pending'), 'Healthy stationary idle role required')
    reward._inventory(w['inventory']); reward._pets(w['pets']); reward._quests(w['quests'])
    return dict({k:copy(w[k]) for k in base.FIELDS}, epoch=epoch)


def endpoint(value, reference, phase, *, saved=False):
    require(phase in ('before', 'learned', 'allocated'), 'Unknown endpoint')
    expected = copy(reference)
    expected['player']['gold'] = 12000 if phase == 'before' else 9000
    expected['skill_points'] = 2 if phase == 'allocated' else 5
    expected['skills'] = [] if phase == 'before' else [copy(ALLOCATED if phase == 'allocated' else LEARNED)]
    if saved: reward.saved_reward(expected, value)
    else: require(digest(value) == digest(expected), 'Exact authoritative endpoint/other assets differ')


def continuous(before, current, phase):
    """Permit only partial server receipts while the single business is in flight."""
    a, b = copy(before), copy(current)
    if phase == 'learn':
        require(current['skill_points'] == 5 and current['skills'] in ([], [LEARNED]), 'Unexpected learning transition')
        for v in (a, b): v['player'].pop('gold'); v.pop('skills')
    elif phase == 'allocate':
        require(current['player']['gold'] == 9000 and current['skills'] in ([LEARNED], [ALLOCATED]), 'Unexpected allocation transition')
        for v in (a, b): v.pop('skill_points'); v.pop('skills')
    require(digest(a) == digest(b), 'Unrelated public state changed; close without further action')


def npc_target(state):
    rows = [e for e in state['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == 267]
    require(len(rows) == 1, 'One actual visible NPC267 required; no movement fallback')
    e = rows[0]; cell = e.get('cell')
    require(type(e.get('id')) is int and 0 <= e['id'] < 64 and e.get('key') == f"5:{e['id']}" and e.get('status') != 1
        and type(cell) is list and len(cell) == 2 and all(type(n) is int and 0 <= n <= 255 for n in cell), 'Actual NPC identity invalid')
    motions = [m for m in state['latest'] if m.get('slot') == 0]
    require(len(motions) == 1, 'One current self motion required')
    m = motions[0]; collision = state['world'].get('map_collision') or {}
    require(collision.get('status') == 'active' and collision.get('epoch') == state['epoch'] and collision.get('map') == '057'
        and collision.get('width') == collision.get('height') == 256, 'Current collision projection required')
    flags = base64.b64decode(collision.get('flags_b64', ''), validate=True)
    require(len(flags) == 65536 and m.get('position_valid') is True and not m.get('position_requires_resync')
        and m.get('cell') == m.get('target') == state['world']['player']['cell'] and state.get('pending') is None
        and reported_near(m, cell, 16, flags, 256, 256), 'Stationary current reported_near16 required; stop without movement')
    require(state.get('npc_capabilities', {}).get('267') == dict(open=True, choices=[53,72,82,121,202]), 'NPC policy differs')
    return {k:copy(e[k]) for k in ('key','id','kind','resource','cell')}


def menu(state, npc, request_id, *, after_revision=0, next_choice=None):
    require(npc_target(state) == npc, 'NPC changed')
    flow = state.get('npc_session') or {}; d = flow.get('dialog')
    require(flow.get('pending') is None and flow.get('uncertain') is False and type(d) is dict
        and d.get('npc') == npc['id'] and d.get('resource') == 267 and d.get('request_id') == request_id
        and type(d.get('revision')) is int and d['revision'] > after_revision and d.get('text_encoding_valid') is True
        and type(d.get('items')) is list and type(d.get('options')) is list, 'Current matching complete original A7 required')
    if next_choice is not None:
        require(len([o for o in d['options'] if type(o) is dict and type(o.get('id')) is int and o['id'] == next_choice]) == 1,
            'Unique current original A7 choice missing')
    return copy(d)


def candidate(state, npc, dialog):
    expected = dict(epoch=state['epoch'], npc_key=npc['key'], expected_resource=267, revision=dialog['revision'], skill=1,
        expected=dict(gold=12000, skill_points=5, skills=[]), cost=dict(gold=3000, skill_points=0))
    require(digest((state.get('skill_learning') or {}).get('candidate')) == digest(expected), 'Exact current trusted learning candidate required')
    return expected


class Budget:
    def __init__(self, mode='run'):
        require(mode in ('run','reentry'), 'Invalid mode')
        self.mode=mode; self.used=set(); self.counts={}; self.choices=[]; self.learn_confirmed=False
    def claim(self, path, choice=None):
        require(path in POSTS or path == entry.CANCEL, 'Forbidden POST')
        key = 'close' if path in (LOGOUT,entry.CANCEL) else path
        require('close' not in self.used, 'Close already attempted')
        if key != 'close':
            if path == LOGIN: require(not self.used, 'Login attempt spent')
            elif path == SELECT: require(self.used == {LOGIN}, 'Select attempt spent/order')
            else:
                require(self.mode == 'run' and SELECT in self.used, 'Passive mode forbids business')
                if path == OPEN: require(self.used == {LOGIN,SELECT}, 'Open attempt spent/order')
                elif path == CHOOSE:
                    require(OPEN in self.used and LEARN not in self.used and len(self.choices) < 4
                        and type(choice) is int and choice == CHOICES[len(self.choices)], 'Only one ordered original choice each')
                    self.choices.append(choice)
                elif path == LEARN: require(tuple(self.choices) == CHOICES and LEARN not in self.used, 'Learning attempt spent/order')
                elif path == ALLOCATE: require(LEARN in self.used and self.learn_confirmed and ALLOCATE not in self.used, 'Confirmed learning required; allocation never retries')
        self.used.add(key); self.counts[key]=self.counts.get(key,0)+1


def audit(state, budget, ready=False):
    counts=selection.counters(state)
    caps={100:1,105:1,166:sum(budget.counts.get(p,0) for p in (OPEN,CHOOSE,LEARN)),72:budget.counts.get(ALLOCATE,0)}
    for key,n in counts.items():
        if key.startswith('zone:send:') and n:
            op=key.rsplit(':',1)[1]
            require(op == 'None' or op.isdecimal() and int(op) in caps and n <= caps[int(op)], 'Forbidden/excess Zone send')
        if key.startswith('manager:send:') and n:
            require(key in {'manager:send:0','manager:send:2','manager:send:6'} and n == 1, 'Forbidden Manager send')
    if ready:
        require(all(counts.get(f'zone:{d}:{op}',0) >= 1 for d,op in
            (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))), 'Actual complete entry packets required')
    return counts


def permitted(method, url, static, stage, owned, body=None):
    u=urlsplit(url)
    if u.scheme != 'http' or u.netloc != '127.0.0.1:18800' or '?' in url or '#' in url: return False
    if method == 'GET': return u.path in helper.READ_API or u.path in static and not u.path.startswith('/api')
    if method != 'POST' or type(body) is not dict: return False
    if u.path == LOGIN: return not owned and stage == 'login' and digest(body) == digest({'select_character':True})
    return owned and u.path in POSTS and stage == {SELECT:'select',OPEN:'open',CHOOSE:'choose',LEARN:'learn',ALLOCATE:'allocate',LOGOUT:'logout'}.get(u.path)


def business_counts(state):
    # Passive world receives/transport ticks are unrelated to local cancellation.
    return {k:v for k,v in selection.counters(state).items() if ':send:' in k and k != 'zone:send:None' and v}


def request_id(body):
    require(type(body.get('request_id')) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id']), 'Request ID required')
    return body['request_id']


def learning_confirmation(state, intent, before, counts, npc):
    endpoint(public(state,intent['epoch']), before, 'learned')
    expected=dict(kind='learn_skill',request_id=intent['request_id'],skill=1,expected=copy(intent['expected']),status='confirmed',
        observed=dict(gold=9000,skill_points=5,skill=copy(LEARNED)),epoch=intent['epoch'],npc_key=intent['npc_key'],revision=intent['revision'])
    require(digest((state.get('skill_learning') or {}).get('operation')) == digest(expected), 'Current complete confirmed learning receipt required')
    d=menu(state,npc,intent['request_id'],after_revision=intent['revision'])
    c=selection.counters(state)
    require(c.get('zone:send:166',0)-counts.get('zone:send:166',0) == 1
        and all(c.get(f'zone:receive:{op}',0)-counts.get(f'zone:receive:{op}',0) == 1 for op in (70,190,73,167)),
        'Unique A6/46/BE/49/matching A7 evidence required')
    return expected,d


def allocation_confirmation(state, intent, before, counts):
    endpoint(public(state,intent['epoch']),before,'allocated')
    expected=dict(intent,kind='allocate_skill_sp',status='confirmed',observed=dict(skill_points=2,result=dict(status=0,success=[copy(ALLOCATED)],failure=[])))
    require(digest(state.get('skill_allocation_operation')) == digest(expected)
        and digest(state.get('skill_allocation_operations')) == digest([expected]), 'Unique current allocation receipt required')
    c=selection.counters(state)
    require(c.get('zone:send:72',0)-counts.get('zone:send:72',0) == 1
        and all(c.get(f'zone:receive:{op}',0)-counts.get(f'zone:receive:{op}',0) == 1 for op in (71,70)), 'Unique48/47/46 evidence required')
    return expected


def prior_run(r, prior):
    require(r.get('tool') == 'T436' and r.get('mode') == 'run' and r.get('status') == 'observed'
        and r.get('actual_game_server') is True and r.get('synthetic_events') is False and r.get('errors') == []
        and all(r.get(k) is True for k in ('ended_offline','source_hashes_stable','assets_stable','learn_cancel_zero_post','allocation_cancel_zero_post'))
        and r.get('protected_full_rows') == prior['protected_full_rows'] and r.get('prior_report_sha256') == PRIOR_SHA,
        'Only completed real pinned T436 run permits passive reentry')
    before,learned,after=(r[k] for k in ('entry_public','learned_public','after_public'))
    endpoint(before,prior['after_public'],'before',saved=True);endpoint(learned,before,'learned');endpoint(after,learned,'allocated')
    ep=before['epoch']
    require(r['closes'] == [dict(epoch=ep,complete=True,roles=['login','manager','zone'])], 'Completed owned single-zone close required')
    requests=r['requests']
    require([q['path'] for q in requests] == [LOGIN,SELECT,OPEN,*([CHOOSE]*4),LEARN,ALLOCATE,LOGOUT]
        and [q['body'].get('choice') for q in requests if q['path'] == CHOOSE] == list(CHOICES), 'Prior exact business budget differs')
    learn,alloc=r['learning_intent'],r['allocation_intent']
    require(learn == dict(epoch=ep,request_id=request_id(learn),npc_key=r['npc']['key'],expected_resource=267,revision=r['learning_dialog']['revision'],skill=1,
        expected=dict(gold=12000,skill_points=5,skills=[])) and alloc == dict(epoch=ep,request_id=request_id(alloc),skill=1,points=3,expected=dict(level=0,allocated_sp=0,skill_points=5))
        and learn['request_id'] != alloc['request_id'] and requests[7]['body'] == learn and requests[8]['body'] == alloc, 'Prior intent differs')
    require(r['learning_counts_before'].get('zone:send:166') == 5 and r['learning_packet_counts'].get('zone:send:166') == 6
        and r['packet_counts'].get('zone:send:166') == 6 and r['packet_counts'].get('zone:send:72') == 1, 'Prior packet budgets differ')
    state=copy(r['learning_evidence']);state['world']={**state['world'],**copy(learned)}
    learning_confirmation(state,learn,before,r['learning_counts_before'],r['npc'])
    require(state['skill_learning']['operation'] == r['learning_receipt'], 'Prior learning receipt differs')
    state['world'].update(copy(after));state['packet_counts']=r['packet_counts']
    state.update(skill_allocation_operation=r['allocation_receipt'],skill_allocation_operations=[r['allocation_receipt']])
    allocation_confirmation(state,alloc,learned,r['allocation_counts_before'])
    return after


def read_run(path, sha, prior):
    raw=base.read_regular(path)
    require(type(sha) is str and re.fullmatch('[0-9a-f]{64}',sha) and hashlib.sha256(raw).hexdigest() == sha, 'Pinned successful run SHA differs')
    r=json.loads(raw,object_pairs_hook=entry.creation.unique_pairs);prior_run(r,prior);return r


class Run(base.Run):
    def __init__(self,*args,prior,reference=None,run_file=None):
        super().__init__(*args);self.prior=prior;self.reference=reference;self.run_file=run_file
        self.budget=Budget(self.args.mode);self.actor=None;self.settled=None;self.inflight=None;self.entry_counts=None
        self.npc=None;self.dialog=None;self.last_id=None;self.remaining=1800;self.end=time.monotonic()+180
        self.report.update(tool='T436',mode=self.args.mode,prior_report=PRIOR,prior_report_sha256=PRIOR_SHA,
            run_report=self.args.run_report,run_report_sha256=self.args.run_report_sha256,menus=[],
            limits=['One root-owned slot2 session; no reward/create/delete/move/combat/pickup/SQL/private journal.',
            'Run: original267 open1/53/72/82/121, local201 cancel, one learn; only confirmed learn permits one3SP allocation.',
            'Reentry: pinned successful run only, login/select/logout. Compare selected public assets/growth/skills; not crash durability.',
            'No raw49/47 or undefined tail capture. Counters/public receipts do not establish raw packet order.',
            'Unknown results stop without retry; normal same-owner cleanup has independent35second/eight-check budget.'])

    preflight=reward.Run.preflight

    def inspect(self,state):
        entry.owner(state,self.epoch);require(state.get('connected') is True and state.get('phase') not in ('failed','reconnecting'), 'Recovery/owner changed; close only')
        self.report['packet_counts']=audit(state,self.budget,ready=state.get('ready') is True)
        self.report['latest_learning']=copy(state.get('skill_learning'));self.report['latest_allocation']=copy(state.get('skill_allocation_operation'))
        if state.get('world'):
            self.report['latest_partial_public']=dict({k:copy(state['world'].get(k)) for k in base.FIELDS},epoch=self.epoch)
        self.save()
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch,self.actor);self.report['last_public']=value
            if self.baseline is not None:
                continuous(self.settled or self.baseline,value,self.inflight)
                counts=selection.counters(state)
                require(all(counts.get(k,0) == self.entry_counts.get(k,0) for k in ('zone:receive:182','zone:receive:184','zone:receive:188')), 'Independent growth/stat event; close only')
        self.save();return state

    def guard(self,route):
        req=route.request
        try:
            self.bounded();path=urlsplit(req.url).path;body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body),'Outside first skill allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error');unchanged(self.source,self.head)
                if self.run_file:require(hashlib.sha256(base.read_regular(self.run_file)).hexdigest()==self.args.run_report_sha256,'Pinned run changed')
                state=self.state()
                if path==LOGIN:self.preflight(state)
                else:self.inspect(state)
                if path==SELECT:require(digest(body)==digest(growth.lobby(state,self.epoch,self.prior['protected_full_rows'])),'Fresh slot2 selection differs')
                if path in (OPEN,CHOOSE,LEARN):
                    endpoint(public(state,self.epoch,self.actor),self.baseline,'before');require(npc_target(state)==self.npc,'Actual NPC changed')
                    rid=request_id(body);require(rid not in {q.get('body',{}).get('request_id') for q in self.report['requests']},'Request ID reused')
                    common=dict(epoch=self.epoch,request_id=rid,npc_key=self.npc['key'],expected_resource=267)
                    if path==OPEN:expected=common
                    else:
                        d=menu(state,self.npc,self.last_id,next_choice=201 if path==LEARN else self.next_choice);require(d==self.dialog,'Current menu/revision changed')
                        if path==CHOOSE:expected=dict(common,revision=d['revision'],choice=self.next_choice)
                        else:
                            c=candidate(state,self.npc,d);require(c==self.frozen_candidate and self.report.get('learn_cancel_zero_post') is True,'Cancelled unchanged learning preview required')
                            expected=dict({k:v for k,v in c.items() if k!='cost'},request_id=rid)
                    require(digest(body)==digest(expected),'Exact current normal NPC intent required')
                    if path==LEARN:
                        self.report.update(learning_intent=copy(body),learning_counts_before=selection.counters(state),learning_dialog=copy(self.dialog));self.inflight='learn'
                    self.last_id=rid
                if path==ALLOCATE:
                    require(self.budget.learn_confirmed and self.report.get('allocation_cancel_zero_post') is True,'Confirmed learning and cancel required')
                    endpoint(public(state,self.epoch,self.actor),self.settled,'learned')
                    expected=dict(epoch=self.epoch,request_id=request_id(body),skill=1,points=3,expected=dict(level=0,allocated_sp=0,skill_points=5))
                    require(digest(body)==digest(expected) and body['request_id'] != self.report['learning_intent']['request_id'],'Exact single3SP intent required')
                    self.report.update(allocation_intent=copy(body),allocation_counts_before=selection.counters(state));self.inflight='allocate'
                if path==LOGOUT:require(body=={},'Normal logout body required')
                self.budget.claim(path,body.get('choice'))
                if path==LOGIN:self.owned=True;self.report['ended_offline']=False
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)));self.save()
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path in (OPEN,CHOOSE,LEARN,ALLOCATE):self.report['responses'].append(dict(path=urlsplit(reply.url).path,status=reply.status,stage=self.stage))

    def next_menu(self,next_choice):
        old=self.dialog['revision'] if self.dialog else 0
        s=self.wait(lambda s:((s.get('npc_session') or {}).get('dialog') or {}).get('request_id')==self.last_id and (s.get('npc_session') or {}).get('pending') is None)
        self.dialog=menu(s,self.npc,self.last_id,after_revision=old,next_choice=next_choice)
        counts=selection.counters(s);n=1+len(self.budget.choices)
        require(counts.get('zone:send:166')==counts.get('zone:receive:167')==n,'Exactly one A6/A7 per menu stage required')
        self.report['menus'].append(copy(self.dialog));self.save()
        self.page.wait_for_function('c=>!npcUI.busy&&npcUI.flow.dialog?.request_id===c.id&&!!document.querySelector(`#npc-options button[data-choice="${c.choice}"]`)&&!document.querySelector(`#npc-options button[data-choice="${c.choice}"]`).disabled',arg=dict(id=self.last_id,choice=next_choice))
        return s

    def learning(self):
        self.npc=npc_target(self.inspect(self.state()));self.report['npc']=copy(self.npc)
        self.page.wait_for_function('()=>!worldPreview.sim.player.route.length&&!worldPreview.sim.player.action&&!worldPreview.live.pending.size')
        if not self.page.locator('#npc-panel').is_visible():self.page.locator('[data-panel-target="npc-panel"]').click()
        self.page.locator('#npc-list').select_option(self.npc['key']);self.stage='open';self.click('#npc-open',OPEN);self.next_menu(53)
        for i,choice in enumerate(CHOICES):
            self.next_choice=choice;self.stage='choose';self.click(f'#npc-options button[data-choice="{choice}"]',CHOOSE)
            self.next_menu(CHOICES[i+1] if i+1<len(CHOICES) else 201)
        self.frozen_candidate=candidate(self.state(),self.npc,self.dialog)
        self.stage='preview';self.page.locator('#npc-options button[data-choice="201"]').click()
        self.page.wait_for_function('()=>!!skillLearningUI.draft&&!document.getElementById("skill-learning-confirm").disabled')
        require(self.page.evaluate('()=>structuredClone(skillLearningUI.draft.candidate)')==self.frozen_candidate,'Normal learning preview differs')
        entry.Run.shot_panel(self,'#skill-learning-panel','02-learning-preview.png')
        count=len(self.report['requests']);counts=business_counts(self.state());self.page.locator('#skill-learning-cancel').click()
        require(len(self.report['requests'])==count and business_counts(self.inspect(self.state()))==counts
            and self.page.evaluate('()=>!skillLearningUI.draft&&!skillLearningUI.flight&&!skillLearningUI.busy') and LEARN not in self.budget.used,'Learning cancel must emit zero POST/packets')
        self.report['learn_cancel_zero_post']=True
        if not self.page.locator('#npc-panel').is_visible():self.page.locator('[data-panel-target="npc-panel"]').click()
        self.page.locator('#npc-options button[data-choice="201"]').click()
        self.page.wait_for_function('()=>!!skillLearningUI.draft&&!document.getElementById("skill-learning-confirm").disabled')
        self.stage='learn';self.click('#skill-learning-confirm',LEARN)
        s=self.wait(lambda s:((s.get('skill_learning') or {}).get('operation') or {}).get('status') in ('confirmed','unconfirmed','conflict'))
        op,d=learning_confirmation(s,self.report['learning_intent'],self.baseline,self.report['learning_counts_before'],self.npc)
        self.settled=public(s,self.epoch,self.actor);self.inflight=None
        self.report.update(learning_receipt=op,learning_result_dialog=d,learned_public=copy(self.settled),learning_packet_counts=selection.counters(s))
        evidence={k:copy(s[k]) for k in ('mode','epoch','retry','connected','ready','phase','map','transport','character_selection','packet_counts','pending','latest','npc_capabilities','npc_session','skill_learning')}
        evidence['world']={**copy(self.settled),'combat':{'target':None},'entities':{self.npc['key']:copy(s['world']['entities'][self.npc['key']])},'map_collision':copy(s['world']['map_collision'])}
        self.report['learning_evidence']=evidence
        self.page.wait_for_function('id=>skillLearningUI.operation?.request_id===id&&skillLearningUI.operation.status==="confirmed"&&!skillLearningUI.busy',arg=op['request_id'])
        require(self.page.evaluate('()=>structuredClone(skillLearningUI.operation)')==op,'Normal learning UI receipt differs')
        entry.Run.shot_panel(self,'#skill-learning-panel','03-learning-confirmed.png')
        self.budget.learn_confirmed=True;self.save()

    def allocation_preview(self):
        self.page.locator('#skill-allocation-select').select_option('1');self.page.locator('#skill-allocation-points').fill('3')
        self.page.wait_for_function('()=>!!skillAllocationUI.choice&&!document.getElementById("skill-allocation-confirm").disabled')
        view=self.page.evaluate('()=>({skill:skillAllocationUI.choice.skill,points:skillAllocationUI.choice.points,expected:structuredClone(skillAllocationUI.choice.expected),preview:structuredClone(skillAllocationUI.choice.preview)})')
        require(view==dict(skill=1,points=3,expected=dict(level=0,allocated_sp=0,skill_points=5),preview=dict(level=1,allocated_sp=3,spent=3,remaining=2)),'Normal3SP preview differs')
        return view

    def allocation(self):
        self.stage='skills'
        self.page.locator('#skill-learning-status').click();self.page.keyboard.press('i')
        require(self.page.locator('#skills-panel').is_visible(),'Normal I skill panel required')
        self.report['allocation_preview']=self.allocation_preview();entry.Run.shot_panel(self,'#skills-panel','04-allocation-preview.png')
        count=len(self.report['requests']);counts=business_counts(self.state());self.page.locator('#skill-allocation-cancel').click()
        require(len(self.report['requests'])==count and business_counts(self.inspect(self.state()))==counts
            and self.page.evaluate('()=>!skillAllocationUI.choice&&!skillAllocationUI.flight&&!skillAllocationUI.busy') and ALLOCATE not in self.budget.used,'Allocation cancel must emit zero POST/packets')
        self.report['allocation_cancel_zero_post']=True;self.allocation_preview();self.stage='allocate';self.click('#skill-allocation-confirm',ALLOCATE)
        s=self.wait(lambda s:(s.get('skill_allocation_operation') or {}).get('status') in ('confirmed','rejected','unconfirmed','conflict'))
        op=allocation_confirmation(s,self.report['allocation_intent'],self.settled,self.report['allocation_counts_before'])
        self.settled=public(s,self.epoch,self.actor);self.inflight=None;self.report['allocation_receipt']=op
        self.page.wait_for_function('id=>skillAllocationUI.operation?.request_id===id&&skillAllocationUI.operation.status==="confirmed"&&!skillAllocationUI.busy',arg=op['request_id'])
        require(self.page.evaluate('()=>structuredClone(skillAllocationUI.operation)')==op,'Normal allocation UI receipt differs')
        entry.Run.shot_panel(self,'#skills-panel','05-allocation-confirmed.png');self.save()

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
        self.page.wait_for_function('()=>!!window.skillLearningUI&&!!window.skillAllocationUI&&!!window.worldPreview&&!!window.characterSelectionUI')
        self.stage='login';self.click('#character-login',LOGIN);s=self.wait(lambda s:s.get('phase')=='selecting')
        self.identity=growth.lobby(s,self.epoch,self.prior['protected_full_rows'])
        self.report.update(protected_full_rows=copy(s['character_selection']['characters'][:2]),listed_full_rows=copy(s['character_selection']['characters']))
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select';self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+SELECT) as reply:self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Select unknown; never retry')
        s=self.wait(lambda s:s.get('ready') is True and all(s.get('world',{}).get(k) is True for k in base.FIELDS[-3:]))
        self.baseline=public(s,self.epoch);self.actor=self.baseline['player']['entity_id'];self.entry_counts=selection.counters(s)
        self.report.update(entry_public=copy(self.baseline),entry_visible_entities=entry.visible_entities(s))
        endpoint(self.baseline,self.prior['after_public'] if self.args.mode=='run' else self.reference,'before' if self.args.mode=='run' else 'allocated',saved=True)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&skillLearningUI.world===gameplay.world&&skillAllocationUI.world===gameplay.world',arg=self.epoch)
        entry.Run.shot_panel(self,'#world','01-normal-map.png')
        if self.args.mode=='run':self.learning();self.allocation()
        else:self.report['selected_assets_saved']=True
        s=self.inspect(self.state());self.report.update(after_public=public(s,self.epoch,self.actor),final_visible_entities=entry.visible_entities(s))
        require(STATIC<=self.report['assets'].keys(),'Actual static HTTP response hashes missing')
        self.stage='logout';self.click('#live-disconnect',LOGOUT);ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1));self.owned=False;self.report['ended_offline']=True
        audit(ended,self.budget,ready=True)
        expected=[LOGIN,SELECT]+([OPEN,*([CHOOSE]*4),LEARN,ALLOCATE] if self.args.mode=='run' else [])+[LOGOUT]
        require([q['path'] for q in self.report['requests']]==expected,'Exact normal POST sequence differs')
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE missing')
        self.report['status']='observed'

    def execute(self):
        try:self.normal()
        except BaseException as error:self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage='cleanup';self.end=time.monotonic()+35;self.remaining=8
                try:
                    self.report['closes'].append(entry.cleanup_owned(self.opener,self.state,self.epoch,self.budget,self.post_record));self.owned=False;self.report['ended_offline']=True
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
    parser.add_argument('--mode',choices=('run','reentry'));parser.add_argument('--run-report');parser.add_argument('--run-report-sha256');args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute');print(digest(hashes()));return 0
    require(args.mode and args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0 and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
        and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0) or
             (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch in (args.expected_offline_epoch-1,args.expected_offline_epoch-2)
              and args.expected_zone_connections in (0,1,2))), 'Root lease/fresh runtime/offline attestations required')
    source,head=hashes(),selection.commit();require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head);require(set(OWN)|{PRIOR}<=tracked.keys(),'Committed driver/evidence required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    path=ROOT/args.output;require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused');out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t436-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    prior=json.loads(base.read_regular(ROOT/PRIOR));reference=run_file=None
    if args.mode=='reentry':
        require(args.run_report and args.run_report_sha256,'Pinned successful run required');run_file=ROOT/args.run_report
        reference=read_run(run_file,args.run_report_sha256,prior)['after_public']
    else:require(args.run_report is None and args.run_report_sha256 is None,'Run uses pinned T429 only')
    out.mkdir();run=Run(args,source,head,loaded,out,prior=prior,reference=reference,run_file=run_file)
    run.report['tool_tracked_tree_sha256']=tracked;return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))));raise SystemExit(1)
