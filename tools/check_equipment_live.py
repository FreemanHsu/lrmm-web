"""T392 root-only normal bag UI: one 9004 unequip, then one equip.

Import/help/digest/tests are offline. The root independently attests PID/cwd and
loaded commit. No credentials/files, SQL, process control, raw capture, movement,
faults or retries. An uncertain first result NEVER authorizes the second intent.
"""
import argparse
from copy import deepcopy as copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('t392_selection', ROOT/'tests/browser/test_character_selection_live.py')
selection = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(selection)
helper = selection.helper
require, digest, safe_error, ORIGIN = helper.require, helper.digest, helper.safe_error, helper.ORIGIN
UNEQUIP, EQUIP = '/api/equipment/unequip', '/api/equipment/equip'
POSTS = ['/api/login', '/api/characters/select', UNEQUIP, EQUIP, '/api/logout']
OWN = ('tools/check_equipment_live.py', 'tests/unit/test_equipment_live_driver.py', 'docs/tasks/T392-equipment-live.md')
FIELDS = ('map', 'player', 'inventory', 'pets', 'skills', 'skill_points', 'quests',
          'pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete')
ITEM_FIELDS = set(helper.ITEM_FIELDS)
REQUIRED = {'gateway/equipment_intent.py', 'gateway/equipment_session.py', 'gateway/equipment_profiles.py',
            'gateway/standalone.py', 'web/equipment-ui.js', 'web/index.html', 'web/live-connection.js'}
REQUIRED_STATIC = {'/', '/equipment-ui.js', '/live-connection.js', '/gameplay-ui.js'}


def read_regular(path):
    require(not any(p.is_symlink() for p in (path, *path.parents)) and path.is_file(), 'Regular source required')
    data = path.read_bytes()
    require(len(data) <= 128*1024*1024, 'Source size exceeded')
    return data


def hashes():
    paths = set(ROOT.glob('gateway/*.py')) | set(ROOT.glob('web/*.js')) | {ROOT/'web/index.html'}
    paths |= {ROOT/n for n in (*OWN, 'tests/browser/test_character_selection_live.py', 'tests/browser/test_owner_pet_live.py')}
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(read_regular(p)).hexdigest() for p in sorted(paths)}


def tree_sources(source, commit, *, gateway_only=False):
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}', commit), 'Full source commit required')
    names = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', commit], cwd=ROOT, text=True).splitlines()
    required = {n for n in REQUIRED if not gateway_only or n.startswith('gateway/')} | (set() if gateway_only else set(OWN))
    selected = {n for n in source if not gateway_only or n.startswith('gateway/')}
    require(required <= selected and required <= set(names), 'Committed source tree incomplete')
    # Generated catalog/map JS is intentionally ignored; retain its source SHA
    # and actual browser response SHA, without claiming it belongs to Git.
    if gateway_only: require(selected <= set(names), 'Untracked loaded gateway source')
    selected &= set(names)
    for name in sorted(selected):
        raw = subprocess.check_output(['git', 'show', commit+':'+name], cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == source[name], 'Committed bytes differ')
    return {n:source[n] for n in sorted(selected)}


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def owner(state, epoch):
    require(selection.owned_context(state, epoch, 0) and state.get('connected') is True, 'Owned connection changed')
    world = state.get('world')
    if world:
        require(world.get('player', {}).get('name') == 'arlen1707' and world['player'].get('type') == 0,
                'Owned character changed')
    zones = state.get('transport', {}).get('zone_connections')
    require(type(zones) is int and zones in (0, 1), 'Unexpected Zone connection count')
    return zones


def lobby(state, epoch):
    owner(state, epoch)
    row = state.get('character_selection')
    require(state.get('phase') == 'selecting' and state.get('world') is None and state.get('ready') is False
            and type(row) is dict and row.get('epoch') == epoch and row.get('status') == 'waiting'
            and type(row.get('selection_id')) is int and row['selection_id'] > 0, 'Current lobby required')
    candidates = [r for r in row.get('characters', []) if r.get('slot') == 0]
    require(len(candidates) == 1 and all(candidates[0].get(k) == v for k,v in selection.TARGET.items()),
            'needs_current_candidate')
    return dict(epoch=epoch, selection_id=row['selection_id'], slot=0, name='arlen1707')


def stats(row):
    values = row.get('stats')
    require(type(values) is list and len(values) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in values)
            and row.get('hp') == values[10] and row.get('max_hp') == values[12], 'Invalid public stats projection')


def public_assets(state, epoch):
    require(owner(state, epoch) == 1 and state.get('phase') == 'online' and state.get('ready') is True,
            'Complete owned entry required')
    world = state['world']
    require(all(world.get(k) is True for k in FIELDS[-3:]), 'Complete entry sections required')
    value = {k:copy(world[k]) for k in FIELDS}
    value['epoch'] = epoch
    stats(value['player'])
    require(type(value['inventory']) is dict and set(value['inventory']) == {'pocket','equipment'}, 'Complete inventory required')
    for container,limit in (('pocket',79),('equipment',14)):
        rows=value['inventory'][container]
        require(type(rows) is dict and len(rows)<=limit+1, 'Invalid inventory container')
        for key,row in rows.items():
            require(type(row) is dict and set(row)==ITEM_FIELDS and all(type(row[k]) is int for k in ITEM_FIELDS)
                    and 0<=row['slot']<=limit and key==str(row['slot']) and 0<row['item']<=65535
                    and 0<row['count']<=65535 and 0<=row['duration']<=0xffffffff
                    and all(0<=row[k]<=255 for k in ('option','option_level','synergy','synergy_level')), 'Invalid complete inventory record')
    generations=set()
    for key, pet in value['pets'].items():
        stats(pet)
        require(key == f"{pet['storage']}:{pet['slot']}" and type(pet.get('generation')) is int
                and pet['generation'] > 0 and pet['generation'] not in generations, 'Pet address/generation required')
        generations.add(pet['generation'])
        origin = pet.get('origin', {})
        raw = bytes.fromhex(origin.get('record_hex', ''))
        require(len(raw) == 120 and hashlib.sha256(raw).hexdigest() == origin.get('raw_hash')
                and list(raw[:2]) == [origin.get('storage'), origin.get('slot')]
                and (origin.get('storage'),origin.get('slot')) == (pet['storage'],pet['slot'])
                and int.from_bytes(raw[2:4], 'little') == pet['resource'], 'Original pet record evidence differs')
    return value


def candidate(state, before):
    item = before['inventory']['equipment'].get('6')
    cap = state.get('equipment_capabilities', {}).get('items', {}).get('9004')
    require(before['player']['level'] == 200 and type(item) is dict and set(item) == ITEM_FIELDS
            and all(type(item.get(k)) is int for k in ITEM_FIELDS)
            and all(item[k] == v for k,v in dict(slot=6,item=9004,count=1,duration=0).items())
            and all(0 <= item[k] <= 255 for k in ('option','option_level','synergy','synergy_level'))
            and cap == dict(item=9004,required_level=140,allowed_slots=[6],ordinary=True,can_equip_type=True)
            and any(str(i) not in before['inventory']['pocket'] for i in range(80)), 'needs_current_candidate')
    return copy(item)


def stable_assets(before, after):
    """Preserve all identities/origins. Permit only real stats/appearance projections.

    Pocket pets remain exact. Active BC may change stats/synergy and derived view
    revision, while original record/source, generation, level and equipment stay.
    No HP-full or all-pets-refreshed claim follows from equipment confirmation.
    """
    a, b = copy(before), copy(after)
    a.pop('inventory'); b.pop('inventory')
    for value in (a, b):
        for k in ('stats','hp','max_hp','free_points','budget','appearance'):
            value['player'].pop(k, None)
        for pet in value['pets'].values():
            if pet['storage'] == 0:
                for k in ('stats','hp','max_hp','synergy','projection_revision','provenance','stats_current'):
                    pet.pop(k, None)
    require(a == b, 'Unrelated asset/identity/original pet source changed')
    for key, old in before['pets'].items():
        new = after['pets'][key]
        if new != old and old['storage'] == 0:
            require(type(new.get('projection_revision')) is int and new['projection_revision'] > old['projection_revision']
                    and new.get('provenance') in ('stats','stat_delta') and type(new.get('stats_current')) is bool,
                    'Changed active pet lacks stats provenance')


def inventory_after(before, kind, pocket):
    result = copy(before['inventory'])
    if kind == 'unequip':
        row = result['equipment'].pop('6'); row['slot'] = pocket; result['pocket'][str(pocket)] = row
    else:
        row = result['pocket'].pop(str(pocket)); row['slot'] = 6; result['equipment']['6'] = row
    return result


def intent(path, body, before):
    require(path in (UNEQUIP, EQUIP) and type(body) is dict and type(body.get('request_id')) is str
            and re.fullmatch('[A-Za-z0-9_-]{1,80}', body['request_id']), 'Fresh equipment request ID required')
    kind = 'unequip' if path == UNEQUIP else 'equip'
    expected = dict(epoch=before['epoch'], request_id=body['request_id'], equipment_slot=6)
    if kind == 'unequip':
        expected['expected_item'] = before['inventory']['equipment']['6']
    else:
        slot = body.get('pocket_slot')
        require(type(slot) is int and 0 <= slot < 80, 'Actual source slot required')
        expected.update(pocket_slot=slot, expected_item=before['inventory']['pocket'].get(str(slot)))
    require(expected['expected_item'] is not None and expected['expected_item']['item'] == 9004
            and digest(body) == digest(expected), 'Complete current source intent differs')
    return copy(expected)


def confirmation(state, before, body, kind, counts_before):
    """A matching fresh current receipt is mandatory; HTTP/counters are insufficient."""
    pocket = next(i for i in range(80) if str(i) not in before['inventory']['pocket']) if kind == 'unequip' else body['pocket_slot']
    expected = dict(kind=kind,request_id=body['request_id'],epoch=before['epoch'],actor=before['player']['entity_id'],
        pocket_slot=pocket,equipment_slot=6,item=body['expected_item'],status='confirmed',assets_status='assets_confirmed',
        inventory_observed=True,equipment_observed=True,assets_confirmed=True,stats_observed=True)
    require(digest(state.get('equipment_operation')) == digest(expected), 'Fresh matching asset and BC03 receipt required')
    rows = state.get('equipment_operations', [])
    require(len([r for r in rows if r.get('request_id') == body['request_id']]) == 1 and any(digest(r) == digest(expected) for r in rows),
            'Unique current receipt history required')
    current = public_assets(state, before['epoch']); stable_assets(before, current)
    require(current['inventory'] == inventory_after(before, kind, pocket), 'Complete authoritative inventory differs')
    counts = selection.counters(state)
    for op, direction in ((137 if kind=='unequip' else 136,'send'), (133,'receive'), (139 if kind=='unequip' else 138,'receive')):
        key = f'zone:{direction}:{op}'
        require(counts.get(key,0)-counts_before.get(key,0) >= 1, 'Actual equipment packet observation absent')
    require(counts.get('zone:receive:188',0) > counts_before.get('zone:receive:188',0), 'Actual BC observation absent')
    return dict(receipt=copy(expected),public=current,packet_counts=counts)


class Budget:
    def __init__(self): self.used = set(); self.confirmed_unequip = False
    def claim(self, path):
        require(path in POSTS and path not in self.used, 'Already attempted or forbidden; never resend')
        if path == EQUIP: require(UNEQUIP in self.used and self.confirmed_unequip, 'Unknown unequip forbids equip')
        self.used.add(path)


def permitted(method, url, static, stage, owned, body=None, identity=None, before=None):
    try:
        parsed = urlsplit(url)
        if parsed.scheme != 'http' or parsed.netloc != '127.0.0.1:18800' or parsed.query or parsed.fragment:
            return False
        path = parsed.path
        if method == 'GET': return path in helper.READ_API or path in static and not path.startswith('/api')
        if method != 'POST' or type(body) is not dict: return False
        if path == '/api/login': return stage == 'login' and not owned and body == {'select_character':True}
        if not owned: return False
        if path == '/api/logout': return stage in ('logout','cleanup') and body == {}
        if path == '/api/characters/select': return stage == 'select' and selection.selection_body(body) and body == identity
        if path in (UNEQUIP,EQUIP) and stage == path.rsplit('/',1)[1]:
            intent(path,body,before); return True
    except (AssertionError, KeyError, TypeError, ValueError): pass
    return False


def audit(state, used):
    counts = selection.counters(state)
    for key, count in counts.items():
        if not count: continue
        if key.startswith('zone:send:'):
            require(key in {'zone:send:None','zone:send:100','zone:send:105'} |
                    ({'zone:send:137'} if UNEQUIP in used else set()) |
                    ({'zone:send:136'} if EQUIP in used else set()), 'Unexpected game send')
        if key.startswith('manager:send:'): require(key in {'manager:send:0','manager:send:2','manager:send:6'}, 'Unexpected Manager send')
    for key in ('zone:send:100','zone:send:105','manager:send:0','manager:send:2','manager:send:6'):
        require(counts.get(key,0) <= 1, 'Login/entry packet budget exceeded')
    for op,path in ((137,UNEQUIP),(136,EQUIP)):
        require(counts.get(f'zone:send:{op}',0) <= int(path in used), 'Single equipment wire budget exceeded')
    return counts


def validate_closed(state, epoch, zones):
    require(helper.is_offline(state) and state.get('epoch') == epoch+1 and state.get('retry') == 0
            and state.get('world') is None and state.get('transport',{}).get('zone_connections') == 0,
            'Complete owned offline state required')
    expected = dict(epoch=epoch,complete=True,roles=['login','manager']+['zone']*zones)
    require(state['transport'].get('last_close') == expected, 'Owned close evidence differs')
    return expected


def cleanup_logout(opener, read_state, epoch, budget, record):
    current = read_state()
    zones = owner(current, epoch)  # Never adopt a replacement connection.
    identity = copy(current.get('character_selection'))
    with opener.open(ORIGIN+'/api/config',timeout=5) as reply:
        require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/config', 'Cleanup config response differs')
        raw = reply.read(4*1024*1024+1)
    require(len(raw)<=4*1024*1024, 'Cleanup config too large')
    token = json.loads(raw).get('token')
    require(type(token) is str and token, 'Cleanup authentication unavailable')
    latest = read_state()
    require(owner(latest,epoch) == zones and latest.get('character_selection') == identity, 'Cleanup ownership changed before dispatch')
    budget.claim('/api/logout'); record('/api/logout')
    request = urllib.request.Request(ORIGIN+'/api/logout',data=b'{}',method='POST',headers={'Content-Type':'application/json','X-Bridge-Token':token})
    with opener.open(request,timeout=15) as reply:
        require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/logout', 'Cleanup HTTP failed')
        reply.read(4096)
    return validate_closed(read_state(),epoch,zones)


UI_VIEW = """()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,busy:equipmentUI.busy,
 same_world:equipmentUI.world===gameplay.world,operation:equipmentUI.operation,
 preview:document.getElementById('equipment-preview').textContent,status:document.getElementById('equipment-status').textContent,
 confirm_disabled:document.getElementById('equipment-confirm').disabled,cancel_disabled:document.getElementById('equipment-cancel').disabled,
 choice:equipmentUI.choice?{kind:equipmentUI.choice.kind,item:equipmentUI.choice.item}:null,
 inventory:equipmentUI.world.inventory,player:equipmentUI.world.player})"""


class Run:
    def __init__(self,args,source,head,loaded,out):
        self.args,self.source,self.head,self.out = args,source,head,out
        self.epoch=args.expected_offline_epoch+1; self.budget=Budget(); self.owned=False
        self.stage='preflight'; self.identity=None; self.baseline=None; self.before=None; self.intents={}
        self.page=self.browser=self.playwright=None; self.static=helper.static_paths(); self.remaining=900; self.end=time.monotonic()+240
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),helper.NoRedirect())
        self.report=dict(tool='T392',status='running',started_utc=datetime.now(timezone.utc).isoformat(),
            actual_game_server=True,synthetic_events=False,source_sha256_start=source,source_digest=digest(source),commit_start=head,
            loaded_gateway_commit=args.loaded_gateway_commit,loaded_gateway_sha256=loaded,
            gateway_owner_pid=args.gateway_owner_pid,gateway_owner_cwd=args.gateway_owner_cwd,process_identity_is_root_attestation=True,
            steps=[],requests=[],responses=[],screenshots=[],assets={},errors=[],closes=[],ended_offline=False,
            raw_wire_capture=False,persistence_verified=False,
            limits=['Only own slot0 arlen1707/type0/level200 fresh candidate, cancel, one unequip then independently confirmed equip, reload/read/logout.',
                    'Snapshots and opcode counters do not preserve raw actual packets or establish packet order; no secret/raw capture is opened.',
                    'BC03 confirmation covers equipment assets and player synchronization, not completion of all pet effects, SQL save or later login.',
                    'PID/cwd/loaded provenance independently attested by root; file fingerprints alone cannot prove runtime identity.'])

    def save(self): (self.out/'report.json').write_text(json.dumps(self.report,ensure_ascii=False,indent=2)+'\n')
    def bounded(self):
        require(self.remaining>0 and time.monotonic()<self.end, 'Bounded run exhausted'); self.remaining-=1
    def state(self):
        self.bounded()
        with self.opener.open(ORIGIN+'/api/state',timeout=5) as reply:
            require(reply.status==200 and reply.geturl()==ORIGIN+'/api/state','State response differs')
            raw=reply.read(4*1024*1024+1)
        require(len(raw)<=4*1024*1024,'State too large')
        state=json.loads(raw)
        if self.owned and selection.owned_context(state,self.epoch,0):
            self.report['last_observation']={k:copy(state.get(k)) for k in ('epoch','phase','ready','transport','equipment_operation','equipment_operations','packet_counts')}
            if state.get('ready') and state.get('world',{}).get('player',{}).get('name')=='arlen1707':
                self.report['last_public']={k:copy(state['world'].get(k)) for k in FIELDS}
        if helper.is_offline(state):
            self.report['last_terminal_state']={k:copy(state.get(k)) for k in ('mode','phase','epoch','retry','connected','ready','world','transport')}
        self.save(); return state
    def preflight(self,state):
        require(helper.is_offline(state) and state.get('epoch')==self.args.expected_offline_epoch
                and state.get('retry')==0 and state.get('world') is None and state.get('character_selection') is None
                and state.get('pending') is None and state.get('transport',{}).get('zone_connections')==0,'Fresh offline preflight differs')
        if not self.args.fresh_start: validate_closed(state,self.args.expected_close_epoch,self.args.expected_zone_connections)
        else: require(state.get('transport',{}).get('last_close') is None,'Fresh process already has close history')
    def inspect(self,state):
        owner(state,self.epoch); audit(state,self.budget.used)
        require(state.get('phase') not in ('failed','reconnecting'), 'Recovery outside normal acceptance; stop actions')
        if state.get('ready'):
            value=public_assets(state,self.epoch)
            if self.baseline is not None: stable_assets(self.baseline,value)
        return state
    def wait(self,predicate):
        end=time.monotonic()+25
        while time.monotonic()<end:
            require(not self.report['errors'],'Earlier browser error')
            state=self.inspect(self.state())
            if predicate(state): return state
            self.page.wait_for_timeout(100)
        require(False,'Result timeout; never resend or continue')
    def post_record(self,path,body=None):
        row=dict(method='POST',path=path,stage=self.stage)
        if path in (UNEQUIP,EQUIP): row['body']=copy(body)
        self.report['requests'].append(row); self.save()
    def guard(self,route):
        req=route.request
        try:
            self.bounded(); path=urlsplit(req.url).path; body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body,self.identity,self.before),'Request outside allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error'); unchanged(self.source,self.head)
                state=self.state()
                if path=='/api/login': self.preflight(state)
                else: self.inspect(state)
                if path=='/api/characters/select': require(lobby(state,self.epoch)==self.identity,'Current lobby changed')
                if path in (UNEQUIP,EQUIP):
                    require(self.report.get('cancel_zero_post') is True,'Cancel evidence required')
                    current=public_assets(state,self.epoch)
                    require(current==self.before,'Preview preimage changed; stop without sending')
                    if path==EQUIP:
                        require(self.budget.confirmed_unequip and body['pocket_slot']==self.report['unequip']['receipt']['pocket_slot'], 'Only actual returned source allowed')
                        require(body['request_id']!=self.intents[UNEQUIP]['request_id'],'Separate intents required')
                    self.intents[path]=intent(path,body,self.before); self.counts_before=selection.counters(state)
                    self.report['intents']=copy(self.intents)
                    self.report.setdefault('preimages',{})[path]=copy(self.before)
                    self.report.setdefault('packet_counts_before',{})[path]=copy(self.counts_before)
                self.budget.claim(path)
                if path=='/api/login': self.owned=True; self.report['ended_offline']=False
                self.post_record(path,body)
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error))); self.save(); route.abort()
    def response(self,reply):
        path=urlsplit(reply.url).path
        if path in helper.READ_API or path in POSTS:
            self.report['responses'].append(dict(path=path,status=reply.status,stage=self.stage))
        if path in self.static and reply.status==200 and path!='/favicon.ico':
            try:
                actual=reply.body(); local=read_regular(ROOT/('web/index.html' if path=='/' else 'web/'+path.lstrip('/')))
                require(actual==local,'Actual browser static body differs')
                sha=hashlib.sha256(actual).hexdigest()
                require(path not in self.report['assets'] or self.report['assets'][path]==sha,'Browser resource changed across reload')
                self.report['assets'][path]=sha
            except BaseException as error: self.report['errors'].append(dict(source='static',error=safe_error(error)))
        if reply.status>=400 and path!='/favicon.ico': self.report['errors'].append(dict(source='http',path=path,status=reply.status))
    def click(self,selector,path):
        with self.page.expect_response(lambda r:r.url==ORIGIN+path) as response: self.page.locator(selector).click()
        require(response.value.status==200,'HTTP failed; never resend')
    def shot(self,name):
        path=self.out/name; self.page.locator('#bag-panel').screenshot(path=str(path),timeout=5000)
        self.report['screenshots'].append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest())); self.save()
    def preview(self,kind,slot):
        self.page.locator('#equipment-'+('worn' if kind=='unequip' else 'source')).select_option(str(slot))
        view=self.page.evaluate(UI_VIEW)
        require(view['epoch']==self.epoch and view['ready'] and view['same_world'] and not view['busy']
                and not view['confirm_disabled'] and view['choice']==dict(kind=kind,item=self.before['inventory']['equipment' if kind=='unequip' else 'pocket'][str(slot)])
                and ('脱下' if kind=='unequip' else '穿上') in view['preview'],'Normal single-step preview differs')
        return view
    def check_ui(self,receipt):
        self.page.wait_for_function('op=>equipmentUI.operation?.request_id===op.request_id&&equipmentUI.operation?.status===op.status&&!equipmentUI.busy',arg=receipt)
        view=self.page.evaluate(UI_VIEW)
        require('服务器已确认装备资产与角色状态同步' in view['status'] and view['operation']==receipt,'Normal authoritative result absent')
        return view
    def normal(self):
        state=self.state(); self.preflight(state); self.report['ended_offline']=True
        self.report['offline_preflight']=copy(self.report['last_terminal_state'])
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.report['browser']=dict(version=self.browser.version,executable='Google Chrome')
        self.page=context.new_page(); self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response); self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.equipmentUI&&!!window.characterSelectionUI&&!!window.worldPreview')
        self.stage='login'; self.click('#character-login','/api/login')
        state=self.wait(lambda s:s.get('phase')=='selecting'); self.identity=lobby(state,self.epoch)
        self.report['selected_identity']=copy(self.identity)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'; self.page.locator('#character-selection input[type="radio"][value="0"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+'/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Selection HTTP failed')
        state=self.wait(lambda s:s.get('ready') is True)
        self.baseline=public_assets(state,self.epoch); self.before=copy(self.baseline)
        self.report['before_public']=copy(self.baseline); self.save(); candidate(state,self.baseline)
        require(state.get('equipment_operations')==[] and (state.get('equipment_operation') is None or state['equipment_operation'].get('prior_session') is True),'Existing current equipment intent')
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&equipmentUI.world===gameplay.world',arg=self.epoch)
        self.page.locator('[data-panel-target="bag-panel"]').click()
        self.stage='cancel'; count=len(self.report['requests']); self.report['cancel_preview']=self.preview('unequip',6)
        self.page.locator('#equipment-cancel').click(); view=self.page.evaluate(UI_VIEW)
        require(view['choice'] is None and view['confirm_disabled'] and '未发送装备请求' in view['status'],'Cancel did not remain local')
        require(len(self.report['requests'])==count and UNEQUIP not in self.budget.used,'Cancel submitted POST')
        self.report['cancel_zero_post']=True; self.shot('01-cancel.png')
        for kind,path in (('unequip',UNEQUIP),('equip',EQUIP)):
            # Fresh full projection for each separate player intent, including late legitimate BCs.
            state=self.inspect(self.state()); self.before=public_assets(state,self.epoch)
            if kind=='unequip': require(self.before['inventory']==self.baseline['inventory'],'Initial inventory changed')
            else:
                require(self.budget.confirmed_unequip,'Unknown first result forbids next action')
                require(self.before['inventory']==self.report['unequip']['public']['inventory'],'Returned inventory changed')
            slot=6 if kind=='unequip' else self.report['unequip']['receipt']['pocket_slot']
            self.stage='preview'; self.report[kind+'_preview']=self.preview(kind,slot); self.shot(kind+'-preview.png')
            self.stage=kind; self.click('#equipment-confirm',path)
            request_id=self.intents[path]['request_id']
            state=self.wait(lambda s:(s.get('equipment_operation') or {}).get('request_id')==request_id and (s.get('equipment_operation') or {}).get('status') in ('confirmed','unconfirmed','conflict'))
            result=confirmation(state,self.before,self.intents[path],kind,self.counts_before)
            self.report[kind]=result; self.report[kind+'_view']=self.check_ui(result['receipt']); self.save(); self.shot(kind+'-confirmed.png')
            if kind=='unequip': self.budget.confirmed_unequip=True
        require(self.report['equip']['public']['inventory']==self.baseline['inventory'],'Final original layout not restored')
        self.stage='refresh'; old=audit(state,self.budget.used)
        self.page.reload(wait_until='domcontentloaded'); self.page.wait_for_function('()=>!!window.equipmentUI&&!!window.worldPreview')
        self.page.locator('#live-refresh').click(); self.page.wait_for_function('()=>worldPreview.live.ready&&equipmentUI.world===gameplay.world')
        self.page.locator('[data-panel-target="bag-panel"]').click()
        state=self.inspect(self.state()); current=public_assets(state,self.epoch)
        require(current['inventory']==self.baseline['inventory'] and state.get('equipment_operation')==self.report['equip']['receipt']
                and state.get('equipment_operations')==[self.report[k]['receipt'] for k in ('unequip','equip')],'Reload receipt or original inventory differs')
        after=audit(state,self.budget.used)
        require(all(after.get(k,0)==v for k,v in old.items() if k.startswith('zone:send:') and k!='zone:send:None'),'Reload resent action')
        self.report.update(after_public=current,refresh_view=self.check_ui(self.report['equip']['receipt']),refresh_zero_action=True)
        self.shot('06-refreshed.png'); require(REQUIRED_STATIC<=self.report['assets'].keys(),'Actual required static responses absent')
        self.stage='logout'; self.click('#live-disconnect','/api/logout'); ended=self.state()
        self.report['closes'].append(validate_closed(ended,self.epoch,1)); self.owned=False; self.report['ended_offline']=True
        audit(ended,self.budget.used)
        require([r['path'] for r in self.report['requests']]==POSTS,'Exact independent POST sequence differs')
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE absent')
        self.report['status']='observed'
    def execute(self):
        try: self.normal()
        except BaseException as error:
            self.report.update(status='needs_current_candidate' if type(error) is helper.HarnessFailure and str(error)=='needs_current_candidate' else 'failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage='cleanup'; self.end=time.monotonic()+35; self.remaining=8
                try:
                    state=self.state()
                    if helper.is_offline(state):
                        close=state.get('transport',{}).get('last_close',{})
                        zones=close.get('roles',[]).count('zone'); require(zones in (0,1),'Unknown owned close')
                        result=validate_closed(state,self.epoch,zones)
                    else: result=cleanup_logout(self.opener,self.state,self.epoch,self.budget,self.post_record)
                    self.report['closes'].append(result); self.owned=False; self.report['ended_offline']=True
                except BaseException as error: self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try: getattr(obj,method)()
                    except BaseException as error: self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(read_regular(ROOT/('web/index.html' if p=='/' else 'web/'+p.lstrip('/')))).hexdigest()==sha
                            for p,sha in self.report.get('assets',{}).items()), 'Observed browser resources changed')
                self.report.update(assets_stable=True,source_sha256_end=self.source,commit_end=self.head,source_hashes_stable=True)
            except BaseException as error: self.report.update(status='failed',source_error=safe_error(error))
            if self.report['errors'] or self.owned: self.report['status']='failed'
            self.report['finished_utc']=datetime.now(timezone.utc).isoformat(); self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status']=='observed' else 1


def fresh_output(value):
    path=ROOT/value
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t392-equipment-live-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    return out


def parser():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','print-source-digest','fresh-start'): p.add_argument('--'+name,action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','output','gateway-owner-cwd'): p.add_argument('--'+name)
    for name in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections','gateway-owner-pid'): p.add_argument('--'+name,type=int)
    return p


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv); flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused'); args=parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes())); return 0
    require(args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
            and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
            and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0)
                 or (not args.fresh_start and type(args.expected_close_epoch) is int
                     and args.expected_close_epoch==args.expected_offline_epoch-1 and args.expected_zone_connections==1)),
            'Root lease and fresh offline/runtime attestations required')
    source,head=hashes(),selection.commit()
    require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=tree_sources(source,head); loaded=tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    out=fresh_output(args.output); out.mkdir(exist_ok=False)
    run=Run(args,source,head,loaded,out); run.report['tool_tracked_tree_sha256']=tracked
    return run.execute()


if __name__=='__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error)))); raise SystemExit(1)
