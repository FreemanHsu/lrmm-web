"""T248 root-only first grant through normal UI, then passive reentry.

Import/help/digest are offline. Never retries a grant, creates a character, runs
SQL, consumes reward items, revives pets, or opens any unrelated player action.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t248_menu', Path(__file__).with_name('test_starter_menu_live.py'))
menu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(menu)
reentry, selection, creation, helper = menu.reentry, menu.selection, menu.creation, menu.helper
require, digest, safe_error, ORIGIN = menu.require, menu.digest, menu.safe_error, menu.ORIGIN
REWARD = '/api/npc/starter-reward'
POSTS = {'/api/login','/api/characters/select','/api/npc/open',REWARD,'/api/logout','/api/characters/cancel'}
FIELDS = ('epoch','map','player','inventory','pets','skills','skill_points','quests',
          'pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete')


def hashes():
    result = menu.hashes()
    for path in (Path(__file__), ROOT/'tests/unit/test_starter_reward_live_harness.py',
                 ROOT/'tests/unit/test_starter_reward_cross_zone_close.py'):
        result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(creation.read_regular(path,128*1024*1024)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def public_snapshot(state):
    world = state.get('world')
    require(type(world) is dict and state.get('ready') is True
            and state.get('phase') == 'online' and state.get('retry') == 0,
            'Complete current online world required')
    require(world.get('player',{}).get('name') == '1707120701'
            and world['player'].get('type') == 0, 'Wrong fixed character')
    require(all(world.get(k) is True for k in FIELDS[-3:]), 'Full asset/quest barriers required')
    result = {k:world[k] for k in FIELDS if k != 'epoch'}
    result['epoch'] = state['epoch']
    return json.loads(json.dumps(result,allow_nan=False))


def receipt(state, identity):
    summary = state.get('starter_reward')
    require(type(summary) is dict and type(summary.get('operations')) is list
            and summary.get('storage_fault') is False, 'Reward state unavailable')
    rows = [r for r in summary['operations'] if r.get('request_id') == identity]
    require(len(rows) == 1 and rows[0].get('profile') == 'starter383-first-grant-v1', 'Fixed receipt missing')
    row = rows[0]
    require(row.get('delivery',{}).get('state') == 'may_have_sent'
            and row.get('prevents_profile_repeat') is True
            and row.get('persistence') == {'state':'unverified'}, 'Unexpected delivery axes')
    return row


def stage_ready(state,identity,stage):
    world=state.get('world')
    return (state.get('ready') is True and state.get('phase')=='online' and type(world) is dict
            and all(world.get(k) is True for k in FIELDS[-3:])
            and any(r.get('request_id')==identity and r.get('postcondition',{}).get(stage) is not None
                    for r in state.get('starter_reward',{}).get('operations',[])))


def journal_evidence(data, identity, expected_receipt, public, *, intent=None,
                     destination_receipt=None, destination_public=None):
    # Pure validation, never constructs a store or touches a lock file.
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from starter_reward_journal import _validate, _input_snapshot
        from starter_reward_snapshot import normalize_snapshot
    finally:
        sys.path.pop(0)
    checked=_validate(data)
    require(checked['tombstone']==identity,'Journal tombstone differs')
    rows=[r for r in checked['operations'] if r['request']['request_id']==identity]
    require(len(rows)==1,'Unique operation missing')
    operation=rows[0]
    request=operation['request']
    submitted=dict(epoch=request['epoch'],request_id=identity,profile='starter383-first-grant-v1',
        npc_key='5:'+str(request['npc']['id']),expected_resource=383,
        revision=request['menu_revision'],baseline_digest=operation['baseline']['digest'])
    if intent is not None:require(digest(intent)==digest(submitted),'Saved/submitted intent differs')
    source={k:operation['source'][k] for k in ('state','reason','write_sequence','last_sequence')}
    source['observation_count']=len(operation['source']['events'])
    def compare_receipt(value,last_stage):
        expected=dict(request_id=identity,profile=submitted['profile'],original_epoch=request['epoch'],
            intent=submitted,identity=operation['baseline']['snapshot']['identity'],
            delivery=operation['delivery'],stored_delivery=operation['delivery'],source=source,
            persistence={'state':'unverified'},prior_session=False,storage_fault=False,prevents_profile_repeat=True,
            expected_manifest=dict(state='configuration_derived',digest=operation['manifest']['digest'],
                                   provenance='external_loader_responsibility'))
        for key,wanted in expected.items():
            require(key in value and digest(value[key])==digest(wanted),'Journal/API '+key+' differs')
        for stage in ('destination_entry','reentry'):
            result=operation['postcondition'][stage]
            actual=value['postcondition'][stage]
            if stage=='reentry' and last_stage=='destination_entry':
                require(actual is None,'Early receipt contains later stage');continue
            require(result is not None and actual is not None,'Complete stage missing')
            projected={k:result[k] for k in ('stage','state','checks','differences','diagnostics','revive','persistence','digest')}
            projected.update(epoch=result['snapshot']['epoch'],entry_generation=result['snapshot']['entry_generation'])
            require(digest(actual)==digest(projected),'Journal/API postcondition differs')
        require(value['blocks_actions'] is (operation['postcondition'][last_stage]['state']!='visible_targets_match'),
                'Journal/API action gate differs')
    def compare_public(value,stage):
        snapshot=normalize_snapshot(_input_snapshot(operation['postcondition'][stage]['snapshot']))
        require(snapshot['complete'] is True and snapshot['epoch']==value['epoch'],'Complete '+stage+' snapshot differs')
        world=snapshot['world']
        require(world['map']==value['map'] and digest({k:value['player'].get(k) for k in world['player']})==digest(world['player']),
                'Journal/public own player differs')
        require(all(digest(world[k])==digest(value[k]) for k in ('inventory','pets','skills','skill_points','quests',
                    'pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete')),
                'Journal/public asset snapshot differs')
    compare_receipt(expected_receipt,'reentry');compare_public(public,'reentry')
    require((destination_receipt is None)==(destination_public is None),'Both destination observations required')
    if destination_receipt is not None:
        compare_receipt(destination_receipt,'destination_entry');compare_public(destination_public,'destination_entry')
    return json.loads(json.dumps(operation,allow_nan=False))


def permitted(method, url, static, stage, owned, body, identity, npc, intent, cycle):
    try:
        parsed = urlsplit(url)
        if parsed.scheme != 'http' or parsed.netloc != '127.0.0.1:18800' or '?' in url or '#' in url:
            return False
        path = parsed.path
        if method == 'GET':
            return path in reentry.READ_API or path in static and not path.startswith('/api')
        if method != 'POST' or type(body) is not dict or path not in POSTS or cycle not in (0,1):
            return False
        if path == '/api/login':
            return stage == 'login' and not owned and reentry.exact_fields(body,{'select_character':True})
        if not owned:
            return False
        if path == '/api/logout':
            return stage in ('logout','cleanup') and body == {}
        if path == '/api/characters/cancel':
            return stage == 'cleanup' and selection.cancel_body(identity) and reentry.exact_fields(body,identity)
        if not selection.cancel_body(identity):
            return False
        if path == '/api/characters/select':
            return stage == 'select' and reentry.exact_fields(body,dict(identity,slot=1,name='1707120701'))
        if cycle != 0:
            return False
        if path == '/api/npc/open':
            return (stage == 'open' and type(npc) is dict and type(body.get('request_id')) is str
                    and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',body['request_id']) is not None
                    and reentry.exact_fields(body,dict(epoch=identity['epoch'],request_id=body['request_id'],
                                                       npc_key=npc['key'],expected_resource=383)))
        return (path == REWARD and stage == 'submit' and type(intent) is dict
                and reentry.exact_fields(body,intent))
    except (ValueError,TypeError,KeyError):
        return False


class Budget:
    def __init__(self):
        self.used = set()
    def claim(self, cycle, path):
        require(cycle in (0,1) and path in POSTS, 'Invalid request budget')
        if path in (REWARD,'/api/npc/open'):
            require(cycle == 0, 'No reward or NPC on reentry')
        key = (cycle, 'close' if path in ('/api/logout','/api/characters/cancel') else path)
        require(key not in self.used, 'Request already attempted, never resend')
        self.used.add(key)


def close_identity(connection_epoch, last_public_epoch, zone_connections):
    """A connection attempt can survive one map epoch change, with 0..2 Zones."""
    require(type(connection_epoch) is int and connection_epoch > 0
            and type(last_public_epoch) is int
            and connection_epoch <= last_public_epoch <= connection_epoch+1
            and type(zone_connections) is int and 0 <= zone_connections <= 2,
            'Invalid bounded close identity')
    require((zone_connections != 2 or last_public_epoch == connection_epoch+1)
            and (zone_connections != 0 or last_public_epoch == connection_epoch),
            'Zone connections differ from map transition bounds')


def validate_closed(state, connection_epoch, last_public_epoch, zone_connections):
    """Pure close proof: attempt epoch, final public epoch and actual Zone count."""
    close_identity(connection_epoch, last_public_epoch, zone_connections)
    require(helper.is_offline(state) and type(state.get('epoch')) is int
            and state['epoch'] == last_public_epoch+1
            and type(state.get('retry')) is int and state['retry'] == 0
            and state.get('world') is None, 'Wrong current close epoch/retry/world')
    close = state.get('transport', {}).get('last_close')
    require(type(close) is dict and type(close.get('epoch')) is int
            and close['epoch'] == connection_epoch and close.get('complete') is True
            and type(close.get('roles')) is list
            and close['roles'] == ['login','manager']+['zone']*zone_connections,
            'Matching complete ordered connection close required')
    return {k:json.loads(json.dumps(close[k])) for k in ('epoch','complete','roles')}


def current_close_identity(state, connection_epoch, last_public_epoch):
    require(selection.owned_context(state, last_public_epoch, 0)
            and state.get('connected') is True and state.get('phase') != 'offline',
            'Cleanup withheld: ownership changed')
    world = state.get('world')
    if world:
        require(world.get('player',{}).get('name') == '1707120701', 'Fixed owner changed')
    zones = state.get('transport', {}).get('zone_connections')
    close_identity(connection_epoch, last_public_epoch, zones)
    return zones


def cleanup_owned(opener, read_state, connection_epoch, last_public_epoch,
                  zone_connections, budget, record):
    """Validate an already closed attempt, or authenticate one owned close only."""
    current = read_state()
    if helper.is_offline(current):
        return validate_closed(current, connection_epoch, last_public_epoch, zone_connections)
    require(current_close_identity(current, connection_epoch, last_public_epoch) == zone_connections,
            'Cleanup Zone count changed')
    selected = current.get('character_selection')
    identity = {k:selected.get(k) for k in ('epoch','selection_id')} if type(selected) is dict else None
    cancel = (selection.cancel_body(identity) and identity['epoch'] == last_public_epoch
              and selected.get('status') == 'waiting')
    if cancel:
        require(zone_connections == 0, 'Waiting selection already has a Zone')
    path, body = ('/api/characters/cancel', identity) if cancel else ('/api/logout', {})
    with opener.open(ORIGIN+'/api/config', timeout=5) as reply:
        require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/config', 'Config response differs')
        # /api/config includes the full public state as well as the token.
        # Match the bounded state reader, including its one-byte overflow probe.
        raw = reply.read(4*1024*1024+1)
    require(len(raw) <= 4*1024*1024, 'Config size bound exceeded')
    token = json.loads(raw, object_pairs_hook=creation.unique_pairs).get('token')
    require(type(token) is str and bool(token), 'Cleanup authentication unavailable')
    latest = read_state()
    if helper.is_offline(latest):
        return validate_closed(latest, connection_epoch, last_public_epoch, zone_connections)
    require(current_close_identity(latest, connection_epoch, last_public_epoch) == zone_connections,
            'Cleanup Zone count changed before dispatch')
    if cancel:
        require(all((latest.get('character_selection') or {}).get(k) == v for k,v in identity.items())
                and latest['character_selection'].get('status') == 'waiting', 'Cleanup lobby changed')
    budget.claim(path)  # Consume before dispatch, including uncertain delivery.
    request = urllib.request.Request(ORIGIN+path, data=json.dumps(body).encode(), method='POST',
                                    headers={'Content-Type':'application/json','X-Bridge-Token':token})
    record(path)
    with opener.open(request, timeout=15) as reply:
        require(reply.status == 200 and reply.geturl() == ORIGIN+path, 'Cleanup HTTP failed')
        reply.read(4096)
    return validate_closed(read_state(), connection_epoch, last_public_epoch, zone_connections)


def audit(state, cycle, rewarded, selected=True):
    counts = selection.counters(state)
    for key,count in counts.items():
        if not count: continue
        role,direction,op = key.split(':')
        if role == 'zone' and direction == 'send':
            require(selected and op in ('None','100','105','166'), 'Unrelated Zone action')
            maximum = 2 if cycle == 0 and rewarded else 1
            if op in ('100','105'): require(count <= maximum, 'Repeated Zone entry')
            if op == '166': require(cycle == 0 and count <= (2 if rewarded else 1), 'Repeated/unowned A6')
        if role == 'manager':
            allowed = {'0','2'} | ({'6'} if selected else set()) | ({'7','9'} if direction=='receive' else set())
            require(op in allowed and count <= (64 if op=='9' else 1), 'Unexpected Manager activity')
    return counts


class Run(menu.Run):
    def __init__(self,out,source,head,old_hash,items,offline_epoch):
        super().__init__(out,source,head,old_hash,items,offline_epoch)
        self.budget = Budget()
        self.cycle = 0
        self.intent = None
        self.source_epoch = None
        self.close_observation = None
        self.report.update(tool='T248',first_grant=True,steps=[],requests=[],responses=[],closes=[],
            limits=['One dedicated first grant, then one passive explicit reentry; no resend, random result invented, SQL, revive, or consumption.',
                    'Visible destination/reentry and durable delivery records are not database save or revive-point proof.',
                    'Loaded source/process identity and exclusive operation lease are attested by root before invocation.'])

    def owned_state(self,s):
        allowed = {self.source_epoch}
        if self.cycle == 0 and self.intent is not None and (0,REWARD) in self.budget.used:
            allowed.add(self.source_epoch+1)
        require(s.get('mode') == 'standalone' and type(s.get('epoch')) is int
                and s['epoch'] in allowed and type(s.get('retry')) is int and s['retry'] == 0
                and s['epoch'] >= getattr(self, 'epoch', self.source_epoch), 'Owned epoch/retry changed')
        world=s.get('world')
        if world: require(world.get('player',{}).get('name')=='1707120701','Fixed owner changed')
        self.epoch=s['epoch']
        return s

    def wait(self,predicate):
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            require(not self.report['errors'],'Browser error, never retry')
            s=self.state()
            if self.stage=='login' and s['epoch']==self.source_epoch-1:
                self.page.wait_for_timeout(100);continue
            self.owned_state(s)
            require(s.get('phase') not in ('failed','reconnecting'),'Unexpected recovery, no replay')
            audit(s,self.cycle,(0,REWARD) in self.budget.used,selected=self.stage!='login')
            if predicate(s):return s
            self.page.wait_for_timeout(100)
        raise helper.HarnessFailure('Timed out, outcome unknown, never resend')

    def guard(self,route):
        req=route.request
        try:
            path=urlsplit(req.url).path
            body=req.post_data_json if req.method=='POST' else None
            if path==REWARD and self.stage=='submit' and self.cycle==0 and type(self.intent) is dict and 'request_id' not in self.intent:
                require(type(body) is dict and type(body.get('request_id')) is str
                        and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',body['request_id']) is not None
                        and reentry.exact_fields(body,dict(self.intent,request_id=body['request_id'])),
                        'UI intent differs from frozen candidate')
                self.intent=dict(body)
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body,
                              self.identity,self.npc,self.intent,self.cycle),'Outside fixed allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Prior browser error blocks POST')
                unchanged(self.source,self.head)
                s=self.state()
                if path=='/api/login':reentry.offline_preflight(s,self.offline_epoch)
                else:self.owned_state(s)
                if path=='/api/characters/select':
                    require(reentry.lobby(s,self.source_epoch,self.old_hash)==self.identity,'Selection changed')
                if path=='/api/npc/open':
                    require(menu.target(s,self.source_epoch)==self.npc,'NPC changed')
                    self.request_id=body['request_id']
                if path==REWARD:
                    menu.validate_menu(s,self.source_epoch,self.npc,self.request_id,self.items)
                    summary=s.get('starter_reward',{})
                    require(summary.get('available') is True and summary.get('operations')==[]
                            and summary.get('storage_fault') is False
                            and reentry.exact_fields(body,dict(summary['candidate'],request_id=body['request_id'])),
                            'Reward candidate changed')
                    self.report['reward_intent']=body
                if path=='/api/logout':self.observe_close(s)
                self.budget.claim(self.cycle,path)  # Before forwarding, including uncertain delivery.
                if path=='/api/login':self.owned=True;self.report['ended_offline']=False
            if req.method=='POST' or path in reentry.READ_API:
                self.report['requests'].append(dict(method=req.method,path=path,stage=self.stage,cycle=self.cycle));self.save()
            route.continue_()
        except Exception:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage));route.abort()

    def response(self,reply):
        if urlsplit(reply.url).path==REWARD:
            self.report['responses'].append(dict(path=REWARD,status=reply.status,stage=self.stage))
        super().response(reply)

    def enter(self):
        before=self.state()
        reentry.offline_preflight(before,self.offline_epoch)
        self.source_epoch=self.epoch=before['epoch']+1
        self.close_observation=None
        self.identity=None
        self.stage='login'
        self.page.locator('#character-login').click()
        waiting=self.wait(lambda s:s.get('phase')=='selecting' and s.get('character_selection') is not None)
        self.identity=reentry.lobby(waiting,self.epoch,self.old_hash)
        self.record('actual02_cycle_'+str(self.cycle),waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'
        self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        with self.page.expect_response(lambda r:urlsplit(r.url).path=='/api/characters/select') as response:
            self.page.evaluate_handle('()=>characterSelectionUI.confirmButton').as_element().click()
        require(response.value.status==200,'Select failed')
        online=self.wait(lambda s:s.get('ready') is True and s.get('world',{}).get('quests_snapshot_complete') is True)
        self.page.wait_for_function('worldPreview.live.ready&&starterRewardUI.world===gameplay.world')
        return online

    def observe_close(self, state):
        self.owned_state(state)
        zones=current_close_identity(state,self.source_epoch,self.epoch)
        self.close_observation=dict(connection_epoch=self.source_epoch,
                                    last_public_epoch=self.epoch,zone_connections=zones)
        self.report['close_observation']=dict(self.close_observation)
        return self.close_observation

    def close_normal(self):
        self.observe_close(self.state())
        self.stage='logout'
        self.click('#live-disconnect','/api/logout')
        ended=self.state()
        self.report['closes'].append(validate_closed(ended,**self.close_observation))
        self.page.wait_for_function("document.getElementById('network-status').textContent.includes('已退出在线预览并释放独立游戏会话')")
        self.owned=False;self.report['ended_offline']=True;self.offline_epoch=ended['epoch']
        self.record('normal_closed_cycle_'+str(self.cycle),ended)

    def wait_view(self,state,stage):
        expected=receipt(state,self.intent['request_id'])['postcondition'][stage]
        self.page.wait_for_function("""({epoch,identity,stage,digest,map})=>worldPreview.live.ready&&
            worldPreview.live.epoch===epoch&&gameplay.world?.map===map&&starterRewardUI.world===gameplay.world&&
            starterRewardUI.state.operations.some(r=>r.request_id===identity&&r.postcondition?.[stage]?.digest===digest)""",
            arg=dict(epoch=state['epoch'],identity=self.intent['request_id'],stage=stage,
                     digest=expected['digest'],map=state['world']['map']))

    def capture(self,name):
        path=self.out/(name+'.png')
        self.page.locator('#starter-reward-panel').screenshot(path=str(path))
        self.report['screenshots'].append(dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind='own_reward_panel_only'))

    def normal(self):
        before=self.state()  # Existing sessions receive no POST and no Chrome.
        self.report['offline_preflight']=reentry.offline_preflight(before,self.offline_epoch)
        require(type(before.get('starter_reward')) is dict and before['starter_reward'].get('storage_fault') is False,
                'Current gateway lacks healthy reward capability')
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        self.report['browser']=dict(version=self.browser.version,channel='actual Chrome executable')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page=context.new_page();self.page.set_default_timeout(15000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',**safe_error(e))))
        self.page.on('response',self.response)
        self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('!!window.starterRewardUI&&!!window.characterSelectionUI&&!!window.npcUI')
        initial=self.enter()
        self.report['initial_public']=menu.snapshot(initial,self.epoch)
        self.npc=menu.target(initial,self.epoch)
        require(initial['starter_reward']['operations']==[],'Existing reward history prohibits new grant')
        self.page.locator('#npc-list').select_option(self.npc['key'])
        self.stage='open';self.click('#npc-open','/api/npc/open')
        opened=self.wait(lambda s:s.get('npc_session',{}).get('dialog') is not None)
        self.report['actual_a7']=menu.validate_menu(opened,self.epoch,self.npc,self.request_id,self.items)
        self.page.wait_for_function('!npcUI.busy&&!!starterRewardUI.state.candidate&&!document.getElementById("npc-options").querySelector("button").disabled')
        self.stage='preview'
        self.page.locator('#npc-options button[data-choice="2"]').click()
        self.page.wait_for_function('!!starterRewardUI.draft')
        self.capture('01-preview')
        count=len([r for r in self.report['requests'] if r['method']=='POST'])
        self.page.locator('#starter-reward-cancel').click()
        require(len([r for r in self.report['requests'] if r['method']=='POST'])==count,'Preview cancel sent a request')
        self.page.locator('#npc-options button[data-choice="2"]').click()
        self.page.wait_for_function('!!starterRewardUI.draft&&!document.getElementById("starter-reward-confirm").disabled')
        # UI owns UUID generation. The route guard binds it to the exact frozen
        # current candidate before forwarding; never replace UI confirm logic.
        current=self.state();candidate=current['starter_reward']['candidate']
        self.intent=dict(candidate)
        self.stage='submit'
        self.click('#starter-reward-confirm',REWARD)
        self.stage='destination'
        destination=self.wait(lambda s:stage_ready(s,self.intent['request_id'],'destination_entry'))
        self.report['destination_receipt']=receipt(destination,self.intent['request_id'])
        self.report['destination_public']=public_snapshot(destination)
        self.wait_view(destination,'destination_entry')
        self.capture('02-destination')
        self.save()
        require(self.report['destination_receipt']['postcondition']['destination_entry']['state']=='visible_targets_match','Destination differs; retain evidence, never retry')
        self.close_normal()
        self.cycle=1
        entered=self.enter()
        current=self.wait(lambda s:stage_ready(s,self.intent['request_id'],'reentry'))
        self.report['reentry_receipt']=receipt(current,self.intent['request_id'])
        self.report['reentry_public']=public_snapshot(current)
        self.wait_view(current,'reentry')
        self.capture('03-reentry');self.save()
        require(self.report['reentry_receipt']['postcondition']['reentry']['state']=='visible_targets_match','Reentry differs; retain evidence')
        self.close_normal()
        raw=creation.read_regular(ROOT/'var/starter-reward-journal.json',1024*1024)
        self.report['journal_evidence']=journal_evidence(json.loads(raw,object_pairs_hook=creation.unique_pairs),
            self.intent['request_id'],self.report['reentry_receipt'],self.report['reentry_public'],
            intent=self.intent,destination_receipt=self.report['destination_receipt'],
            destination_public=self.report['destination_public'])
        self.report['journal_sha256']=hashlib.sha256(raw).hexdigest()
        paths=[r['path'] for r in self.report['requests'] if r['method']=='POST']
        require(paths==['/api/login','/api/characters/select','/api/npc/open',REWARD,'/api/logout',
                        '/api/login','/api/characters/select','/api/logout'],'Unexpected POST sequence')
        self.report['status']='passed'

    def execute(self):
        try:self.normal()
        except BaseException as e:self.report.update(status='failed',failed_stage=self.stage,error=safe_error(e))
        finally:
            if self.owned:
                self.stage='cleanup'
                try:
                    current=self.state()
                    if not helper.is_offline(current):self.observe_close(current)
                    observation=getattr(self,'close_observation',None)
                    require(type(observation) is dict, 'No observed owned close identity')
                    owner=self
                    class CurrentBudget:
                        def claim(self,path):owner.budget.claim(owner.cycle,path)
                    def record(path):
                        self.report['requests'].append(dict(method='POST',path=path,stage='cleanup',cycle=self.cycle));self.save()
                    self.report['closes'].append(cleanup_owned(
                        self.opener,self.state,**observation,budget=CurrentBudget(),record=record))
                    self.report['ended_offline']=True;self.owned=False
                except BaseException as e:self.report.update(cleanup_error=safe_error(e),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:getattr(obj,method)()
                    except BaseException as e:self.report['errors'].append(dict(source='browser_cleanup',**safe_error(e)))
            try:
                unchanged(self.source,self.head)
                self.report['source_sha256_end']=hashes();self.report['commit_end']=selection.commit()
                require(all(hashlib.sha256(creation.read_regular(ROOT/'web'/p.lstrip('/'),128*1024*1024)).hexdigest()==h for p,h in self.report['assets'].items()),'Loaded assets changed')
                self.report['source_hashes_stable']=self.report['assets_stable']=True
            except BaseException as e:self.report.update(status='failed',source_hashes_stable=False,source_error=safe_error(e))
            if not self.report['ended_offline'] or self.report['errors']:self.report['status']='failed'
            self.report['finished_utc']=datetime.now(timezone.utc).isoformat();self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','error','ended_offline','source_hashes_stable')}))
        return 0 if self.report['status']=='passed' else 1


def parser():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for flag in ('exclusive-root-lease','allow-first-grant','print-source-digest'):p.add_argument('--'+flag,action='store_true')
    for flag in ('loaded-source-digest','source-commit','output'):p.add_argument('--'+flag)
    p.add_argument('--expected-offline-epoch',type=int)
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    optins=(args.exclusive_root_lease,args.allow_first_grant,args.loaded_source_digest,args.source_commit,args.output)
    if args.print_source_digest:
        if any(optins) or args.expected_offline_epoch is not None:parser().error('Digest-only cannot execute')
        print(digest(hashes()));return 0
    if not all(optins) or args.expected_offline_epoch is None or args.expected_offline_epoch<0:
        parser().error('Explicit root lease, first grant authorization, frozen source and offline epoch required')
    require(re.fullmatch('[0-9a-f]{40}',args.source_commit) is not None,'Full frozen commit required')
    source=hashes();head=selection.commit()
    require(digest(source)==args.loaded_source_digest and head==args.source_commit,'Frozen source differs')
    old_hash,historical,items=reentry.pinned_creation(),reentry.archive_preflight(),menu.original_menu()
    out=(ROOT/args.output).resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t248-starter-reward-live-') and not out.exists(),'Fresh dedicated output required')
    require(not any(p.is_symlink() for p in (ROOT/args.output,*(ROOT/args.output).parents)),'Output symlink refused')
    out.mkdir(exist_ok=False)
    run=Run(out,source,head,old_hash,items,args.expected_offline_epoch);run.report['archived_save']=historical
    return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        raise SystemExit(1)
