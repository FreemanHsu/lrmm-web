"""T557 root-only real Chrome NPC84/90 view: login/select/logout only.
Import/help/digest/preflight are offline; no config, registry, SQL or process access.
Standalone finite driver; no import of historical economic driver/helper chains.
"""
import argparse
import base64
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = 'http://127.0.0.1:18800'
LOGIN, SELECT, LOGOUT = '/api/login', '/api/characters/select', '/api/logout'
POSTS = {LOGIN, SELECT, LOGOUT}
REPORT = 'docs/evidence/t553-stack-purchase-recovery-01/report.json'
OFFLINE = 'docs/evidence/t553-offline-final-state.json'
PROOF = 'docs/evidence/t553-root-verification.json'
ART = 'docs/evidence/t555-service-npc-source.json'
PINS = {REPORT: '06c825de34753242a10d0dd511820318ac0460f55663221fef54c02c549945db',
        OFFLINE: 'd4f6921d834cefd6ee42240f0d2ef6c799383d2c1086d2472ebb23ccf17c5ecb',
        ART: '5fa3da6053e7f0d4a17b497c9288d1305c2834cf38451a8a5ff6679918e7be6b'}
FIELDS = ('map', 'player', 'inventory', 'pets', 'skills', 'skill_points', 'quests',
          'pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete')


def require(ok, message):
    if not ok: raise AssertionError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def sha(path):
    require(path.is_file() and not path.is_symlink(), 'Regular non-symlink file required')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    sha(path)
    return json.loads(path.read_text())


def head():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


def hashes():
    paths = set((ROOT/'gateway').glob('*.py')) | set((ROOT/'web').rglob('*.js'))
    paths |= {ROOT/p for p in (*PINS, PROOF, 'web/index.html', 'gateway/cipher-table.json',
        'tests/browser/test_service_npc_live.py', 'tests/unit/test_service_npc_live_driver.py', 'docs/tasks/T557-service-npc-live.md')}
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


def offline(s, epoch, *, close=None, retry=0):
    require(s['mode'] == 'standalone' and s['phase'] == 'offline' and s['epoch'] == epoch
        and s['retry'] == retry and s['ready'] is False and s['connected'] is False
        and s['world'] is None and s['pending'] is None and s['character_selection'] is None
        and s['transport']['zone_connections'] == 0 and not s['transport']['handoffs']
        and s['transport']['last_close'] == (None if close is None else
            dict(epoch=close, complete=True, roles=['login', 'manager', 'zone'])), 'Exact offline/normal-close state required')


def historical():
    require(all(sha(ROOT/p) == value for p, value in PINS.items()), 'Pinned T553/T555 evidence changed')
    r, p, terminal = [read(ROOT/x) for x in (REPORT, PROOF, OFFLINE)]
    require(r['status'] == 'passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['source_hashes_stable'] is True and r['normal_close_verified'] is True
        and r['terminal_state'] == terminal and p['report_sha256'] == PINS[REPORT]
        and p['terminal_sha256'] == PINS[OFFLINE] and p['all_non_target_public_assets_unchanged'] is True,
        'Verified actual T553 terminal/assets required')
    offline(terminal, 156, close=155, retry=1)
    rows = [v['state'] for v in r['steps'] if v['step'] == 'before_normal_close']
    require(len(rows) == 1 and rows[0]['epoch'] == 155, 'Unique actual recovered T553 baseline required')
    w = {k: deepcopy(rows[0]['world'][k]) for k in FIELDS}
    require(w['map'] == '057' and w['player']['name'] == '1707120702' and w['player']['type'] == 0
        and w['player']['gold'] == 4100 and set(w['inventory']['pocket']) == {str(i) for i in range(13)}
        and w['inventory']['pocket']['12'] == dict(slot=12, item=3704, count=3, option=0,
            option_level=0, duration=0, synergy=0, synergy_level=0)
        and not w['inventory']['equipment'] and set(w['pets']) == {'1:'+str(i) for i in range(6)}, 'Exact current assets required')
    return w


def assets(reference, s, epoch, *, initial=False):
    require(s['mode'] == 'standalone' and s['epoch'] == epoch and s['phase'] == 'online'
        and s['ready'] is True and s['connected'] is True and s['retry'] == 0
        and s['pending'] is None and s['transport']['zone_connections'] == 1 and not s['transport']['handoffs'], 'Single current session required')
    w = s['world']; a = deepcopy(reference); b = {k: deepcopy(w[k]) for k in FIELDS}
    require(all(w[k] is True for k in FIELDS[-3:]) and not w['pickup_pending'] and not w['combat']['target'], 'Complete peaceful assets required')
    for key in ('inventory_operation', 'skill_operation', 'pet_operation', 'shop_operation'):
        require(not w.get(key) or w[key].get('status') != 'pending', 'Unexpected pending operation')
    if initial:
        # New66 supplies actual saved cell and entity ID; freeze both for this session.
        for v in (a, b): v['player'].pop('entity_id'); v['player'].pop('cell')
    require(digest(a) == digest(b), 'Protected full public assets/position changed')
    require(len(s['latest']) == 1 and s['latest'][0]['slot'] == 0, 'No active pets permitted')
    m = s['latest'][0]
    require(m['cell'] == m['target'] == w['player']['cell'] and m['position_valid'] is True
        and not m.get('position_requires_resync'), 'Current66 stationary position required')
    return {k: deepcopy(w[k]) for k in FIELDS}


def npc(s, resource):
    rows = [e for e in s['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == resource]
    require(len(rows) == 1, 'Unique current service NPC required')
    e = rows[0]
    require(type(e['id']) is int and 0 <= e['id'] < 64 and e['key'] == '5:'+str(e['id'])
        and e['cell'] == {84: [72, 82], 90: [100, 104]}[resource] and e.get('status') != 1, 'Current NPC identity/placement differs')
    return deepcopy(e)


def audit(s, *, complete=False):
    for key, value in s['packet_counts'].items():
        if key.startswith('zone:send:') and value:
            require(key == 'zone:send:None' or key in ('zone:send:100', 'zone:send:105') and value == 1, 'Unexpected Zone action/re-entry')
        if key.startswith('manager:send:') and value:
            require(key in ('manager:send:0', 'manager:send:2', 'manager:send:6') and value == 1, 'Unexpected Manager send')
    if complete:
        require(all(s['packet_counts'].get(k) == v for k, v in {'zone:send:100': 1, 'zone:send:105': 1,
            'zone:receive:102': 1, 'zone:receive:103': 6, 'zone:receive:104': 1}.items()), 'Exactly one actual66/six67/68 entry required')


def business_counts(s):
    return {k: v for k, v in s['packet_counts'].items() if (k.startswith('zone:send:') and k != 'zone:send:None')
            or k in ('zone:receive:102', 'zone:receive:103', 'zone:receive:104')}


def expected_post(path, s, epoch):
    if path == LOGIN: return dict(select_character=True)
    if path == LOGOUT: return {}
    require(path == SELECT and s['epoch'] == epoch and s['phase'] == 'selecting', 'Actual current selection required')
    c = s['character_selection']; rows = [r for r in c['characters'] if r['slot'] == 2]
    require(c['epoch'] == epoch and len(rows) == 1 and rows[0]['name'] == '1707120702'
        and rows[0]['type'] == 0, 'Exact actual slot2 identity required')
    return dict(epoch=epoch, selection_id=c['selection_id'], slot=2, name='1707120702')


class Budget:
    def __init__(self): self.counts = {}; self.poisoned = False

    def claim(self, path, body, expected):
        try:
            require(path in POSTS and digest(body) == digest(expected), 'Unexpected POST intent')
            require(not self.counts.get(LOGOUT), 'Logout reserved; no further POST')
            if path == LOGOUT:
                require(self.counts.get(LOGIN) == 1 and body == {}, 'Only own connection may close')
            else:
                require(not self.poisoned and not self.counts.get(path), 'No retry after dispatch/failure')
                require(not self.counts if path == LOGIN else self.counts == {LOGIN: 1}, 'Login/select order required')
            self.counts[path] = 1
        except Exception:
            self.poisoned = True
            raise


def drag_plan(v):
    """Bounded mouse drag from real CSS/canvas geometry; never an intended click."""
    r, c, p = v['rect'], v['canvas'], v['screen']
    values = [r[k] for k in ('x', 'y', 'width', 'height')] + [c['width'], c['height'], p['x'], p['y']]
    require(all(type(x) in (int, float) and math.isfinite(x) for x in values)
        and min(r['width'], r['height'], c['width'], c['height']) > 100, 'Visible finite canvas required')
    dx, dy = c['width']/2-p['x'], c['height']/2-p['y']
    if math.hypot(dx, dy) < 12: return None
    scale = min(1, c['width']*.35/max(abs(dx), 1), c['height']*.35/max(abs(dy), 1)); dx *= scale; dy *= scale
    require(math.hypot(dx, dy) > 6, 'Drag must exceed real click threshold')
    sx, sy = r['width']/c['width'], r['height']/c['height']
    start = [r['x']+r['width']/2-dx*sx/2, r['y']+r['height']/2-dy*sy/2]
    end = [start[0]+dx*sx, start[1]+dy*sy]
    require(all(r['x']+8 < p[0] < r['x']+r['width']-8 and r['y']+8 < p[1] < r['y']+r['height']-8
                for p in (start, end)), 'Drag endpoints must remain inside canvas')
    return dict(start=start, end=end, canvas_delta=[dx, dy])


# Pure inspection: no render invocation, interception, world/clock writes or fake entities.
VIEW = r'''resource => {
 const v=worldPreview,g=gameplay,canvas=document.getElementById('world');
 const rows=Object.values(g.world?.entities||{}).filter(e=>e.kind===5&&e.resource===resource);
 if(rows.length!==1)throw Error('Unique live NPC required');
 const e=rows[0],key=g.actorResourceKey(resource,5),pack=g.actorAssets[key],im=g.images[key];
 const p=v.screen({x:e.cell[0],y:e.cell[1]}),r=canvas.getBoundingClientRect();
 return {entity:e,key,pack,image:{complete:!!im?.complete,width:im?.naturalWidth||0,src:im?.src},
   screen:p,rect:{x:r.x,y:r.y,width:r.width,height:r.height},canvas:{width:canvas.width,height:canvas.height},
   camera:{...v.camera},drawn:v.drawOrder.some(q=>q.id===e.key),live:v.liveMode&&v.live.ready,
   map:v.data.map,epoch:v.live.epoch,worldMatches:g.world===v.liveWorld,
   npcSelected:npcUI.selected??null,selected:g.selected,selectedDrop:g.selectedDrop};
}'''
PIXELS = r'''resource => {
 const g=gameplay,v=worldPreview,e=Object.values(g.world.entities).find(e=>e.kind===5&&e.resource===resource);
 const pack=g.actorAssets[g.actorResourceKey(resource,5)],p=g.pos(e.key),a=v.remoteActors.get(e.key)?.player;
 const clip=pack.clips[`0:${a?.direction||e.direction||0}`]||pack.clips['0:0'];
 let t=(Number.isFinite(a?.elapsed)?a.elapsed:performance.now())%clip.duration,frame=clip.steps.at(-1);
 for(const f of clip.steps){if(t<f.ms){frame=f;break}t-=f.ms}
 const x=Math.round(p.x-v.camera.x)-50,y=Math.round(p.y-v.camera.y)-110,w=100,h=130;
 if(x<0||y<0||x+w>g.ctx.canvas.width||y+h>g.ctx.canvas.height)throw Error('NPC crop outside canvas');
 return {at:performance.now(),texture:frame.texture,x,y,w,h,rgba:btoa(String.fromCharCode(...g.ctx.getImageData(x,y,w,h).data))};
}'''


def safe_error(e):
    return dict(type=type(e).__name__, **({'message': str(e)[:220]} if type(e) is AssertionError else {}))


def preflight(a):
    source = hashes(); current = head(); reference = historical()
    require(re.fullmatch('[0-9a-f]{40}', a.source_commit or '') and a.source_commit == current
        and a.loaded_gateway_commit == current and a.source_digest == digest(source), 'Frozen/loaded source attestation differs')
    require(type(a.before_epoch) is int and a.before_epoch >= 156 and type(a.gateway_pid) is int
        and a.gateway_pid > 1 and a.exclusive_root_lease, 'Explicit current epoch/PID/root lease required')
    require(sha(Path(a.offline_state).resolve()) == a.offline_state_sha256, 'Current archived offline SHA differs')
    offline(read(Path(a.offline_state).resolve()), a.before_epoch, close=a.before_epoch-1, retry=1 if a.before_epoch == 156 else 0)
    require(sha(Path(a.root_lease).resolve()) == a.root_lease_sha256, 'Root lease SHA differs')
    lease = read(Path(a.root_lease).resolve())
    expected = dict(owner='root', status='active', character='1707120702', slot=2, source_commit=current,
        loaded_gateway_commit=current, gateway_pid=a.gateway_pid, before_offline_epoch=a.before_epoch,
        offline_state_sha256=a.offline_state_sha256, account_ref='configured test account (not emitted)')
    require(all(lease.get(k) == v for k, v in expected.items()) and 'T557' in lease.get('purpose', '')
        and isinstance(lease.get('expected_end'), str) and bool(lease['expected_end']), 'Current exclusive root lease required')
    return source, reference


class Run:
    def __init__(self, a, source, reference, out):
        self.args, self.source, self.reference, self.out = a, source, reference, out
        self.epoch = a.before_epoch+1; self.budget = Budget(); self.armed = None
        self.page = self.before = self.baseline = None; self.owned = False; self.end = time.monotonic()+240
        self.report = dict(tool='T557', status='running', actual_game_server=True, real_browser=True, synthetic_events=False,
            before_epoch=a.before_epoch, entry_epoch=self.epoch, final_epoch=self.epoch+1,
            source_commit=a.source_commit, source_digest=digest(source), source_sha256=source,
            loaded_gateway_commit_attested=a.loaded_gateway_commit, gateway_pid_attested=a.gateway_pid,
            root_lease_sha256=a.root_lease_sha256, offline_state_sha256=a.offline_state_sha256,
            requests=[], responses=[], reads={}, static_sha256={}, steps=[], views=[], drags=[], errors=[], screenshots=[],
            ended_offline=False, normal_close_verified=False, root_action_required=False,
            limits=['NPC84/90 normal-map view and same-session refresh only; reuse T552/T553 movement/economy/recovery.',
                'No Windows pixel/timing equivalence, service/menu/movement/SQL or disconnect injection.',
                'PID/loaded source/exclusivity attested by root; no process/config/registry inspection.',
                'Canvas crop changes plus normal loaded drawing path require root screenshot review; no pixel-equivalence claim.'])

    def save(self):
        self.report['budget'] = dict(counts=self.budget.counts, poisoned=self.budget.poisoned)
        (self.out/'report.json').write_text(json.dumps(self.report, ensure_ascii=False, indent=2)+'\n')

    def safe_save(self):
        try: self.save()
        except Exception as e: self.report['persistence_error'] = safe_error(e)

    def frozen(self):
        require(head() == self.args.source_commit and hashes() == self.source, 'Frozen source changed')
        require(sha(Path(self.args.root_lease).resolve()) == self.args.root_lease_sha256
            and sha(Path(self.args.offline_state).resolve()) == self.args.offline_state_sha256, 'Lease/offline evidence changed')
        require(all(sha(ROOT/'web'/p) == value for p, value in self.report['static_sha256'].items()), 'Loaded static asset changed')

    def state(self): return self.page.evaluate("() => worldPreview.live.get('/api/state')")

    def snapshot(self, name, s):
        self.report['steps'].append(dict(step=name, state=deepcopy(s))); self.save()

    def inspect(self, s):
        require(not self.report['errors'] and time.monotonic() < self.end, 'Browser error/deadline; cleanup only')
        audit(s, complete=True); assets(self.baseline, s, self.epoch)
        return s

    def wait(self, predicate, timeout=20, *, cleanup=False):
        end = time.monotonic()+timeout
        while time.monotonic() < end:
            s = self.state()
            if predicate(s): return s
            if not cleanup: require(not self.report['errors'] and time.monotonic() < self.end, 'Browser error/deadline while waiting')
            self.page.wait_for_timeout(100)
        raise AssertionError('Timed out; no retry')

    def guard(self, route):
        req = route.request; u = urlsplit(req.url); path = u.path
        try:
            require(u.scheme+'://'+u.netloc == ORIGIN and not u.query and not u.fragment, 'Only exact loopback origin permitted')
            if req.method == 'GET':
                if path.startswith('/api/'):
                    require(path in ('/api/config', '/api/state', '/api/events'), 'Unexpected GET API')
                elif path != '/favicon.ico':
                    relative = unquote(path).lstrip('/') or 'index.html'; local = ROOT/'web'/relative
                    require(local.resolve().is_relative_to((ROOT/'web').resolve()) and not local.is_symlink(), 'Only normal static assets')
                    value = sha(local); old = self.report['static_sha256'].setdefault(relative, value)
                    require(value == old, 'Served static bytes changed')
                self.report['reads'][path] = self.report['reads'].get(path, 0)+1
            else:
                require(req.method == 'POST' and path in POSTS and path == self.armed, 'Unarmed/forbidden POST blocked')
                if path != LOGOUT: self.frozen()
                body = req.post_data_json; self.budget.claim(path, body, expected_post(path, self.before, self.epoch)); self.armed = None
                if path == LOGIN: self.owned = True
                self.report['requests'].append(dict(path=path, body=deepcopy(body), dispatch_may_have_executed=True))
                self.safe_save() if path == LOGOUT else self.save()
            route.continue_()
        except Exception as e:
            self.budget.poisoned = True; self.report['errors'].append(dict(source='guard', method=req.method, path=path, error=safe_error(e)))
            self.safe_save(); route.abort()

    def response(self, response):
        path = urlsplit(response.url).path
        if path in POSTS:
            self.report['responses'].append(dict(path=path, status=response.status)); self.safe_save()
        if response.status >= 400 and path != '/favicon.ico':
            self.budget.poisoned = True; self.report['errors'].append(dict(source='HTTP', path=path, status=response.status))

    def click(self, selector, path, s=None):
        self.before = s if s is not None else self.state(); self.armed = path
        with self.page.expect_response(lambda r: r.url == ORIGIN+path, timeout=15000) as result:
            self.page.locator(selector).click()
        require(result.value.status == 200 and self.armed is None, 'POST response unknown; no retry')

    def shot(self, name):
        path = self.out/(name+'.png'); self.page.screenshot(path=str(path), full_page=True)
        self.report['screenshots'].append(dict(file=path.name, sha256=sha(path))); self.save()

    def view(self, resource):
        v = self.page.evaluate(VIEW, resource)
        require(v['live'] and v['worldMatches'] and v['epoch'] == self.epoch and v['map'] == '057'
            and v['key'] == 'npc:'+str(resource) and v['drawn'], 'Normal live GameplayUI drawing path required')
        require(v['entity'] == npc(self.inspect(self.state()), resource), 'UI NPC differs from authoritative entity')
        pack = v['pack']; source = read(ROOT/ART)
        require(pack['key'] == v['key'] and pack['resource'] == resource and pack['source'] == {84: 'np004', 90: 'np044'}[resource]
            and pack['atlas'] == 'npc/'+str(resource)+'.png' and v['image']['complete'] and v['image']['width'] > 0
            and v['image']['src'] == ORIGIN+'/'+pack['atlas'], 'Normal loaded namespaced atlas required')
        require(sha(ROOT/'web'/pack['atlas']) == source['output_files'][pack['atlas']]['sha256']
            and sha(ROOT/'web/npc-assets.js') == source['output_files']['npc-assets.js']['sha256'], 'Pinned normal T555 export required')
        require(not v['npcSelected'] and not v['selected'] and not v['selectedDrop'], 'Drag unexpectedly selected an entity')
        return v

    def frame(self, resource, label):
        self.page.locator('#world').scroll_into_view_if_needed()
        for _ in range(12):
            v = self.view(resource); plan = drag_plan(v)
            if plan is None: break
            before = self.inspect(self.state()); count = len(self.report['requests'])
            self.page.mouse.move(*plan['start']); self.page.mouse.down(); self.page.mouse.move(*plan['end'], steps=12)
            during = self.page.evaluate(VIEW, resource)
            delta = [v['camera'][axis]-during['camera'][axis] for axis in ('x', 'y')]
            require(all(abs(x-y) < 2 for x, y in zip(delta, plan['canvas_delta']))
                and math.hypot(*delta) > 6, 'Actual drag not established; do not release as click')
            # On any pre-release error, execute finally closes the owned connection/page.
            self.page.mouse.up(); self.page.wait_for_timeout(80); after = self.inspect(self.state())
            require(len(self.report['requests']) == count and business_counts(before) == business_counts(after), 'Drag sent action')
            self.report['drags'].append(dict(resource=resource, label=label, plan=plan, actual_camera_delta=delta)); self.save()
        else: raise AssertionError('Bounded camera drags exhausted')
        row = dict(label=label, **v, natural_animation_samples=[]); self.report['views'].append(row)
        self.shot(label+'-npc'+str(resource)); distinct = set(); until = time.monotonic()+5.2
        while time.monotonic() < until:
            sample = self.page.evaluate(PIXELS, resource); raw = base64.b64decode(sample.pop('rgba'), validate=True)
            require(len(raw) == sample['w']*sample['h']*4, 'Complete actual canvas pixels required')
            sample['canvas_rgba_sha256'] = hashlib.sha256(raw).hexdigest(); row['natural_animation_samples'].append(sample)
            if sample['texture'] not in distinct and len(distinct) < 2: self.shot(label+'-npc'+str(resource)+'-texture'+str(sample['texture']))
            distinct.add(sample['texture']); self.page.wait_for_timeout(80)
        self.save()
        require(len(distinct) >= 2 and len({x['canvas_rgba_sha256'] for x in row['natural_animation_samples']}) >= 2,
            'Natural normal-canvas animation change not observed')
        self.inspect(self.state())

    def normal(self):
        self.page.goto(ORIGIN+'/', wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s = self.state(); offline(s, self.args.before_epoch); self.snapshot('fresh_gateway', s); self.click('#character-login', LOGIN, s)
        s = self.wait(lambda v: v['phase'] == 'selecting', timeout=45); expected_post(SELECT, s, self.epoch); self.snapshot('actual_roster', s)
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.before = s; self.armed = SELECT
        with self.page.expect_response(lambda r: r.url == ORIGIN+SELECT, timeout=15000) as result:
            self.page.locator('#character-selection').get_by_role('button', name='进入游戏', exact=True).click()
        require(result.value.status == 200 and self.armed is None, 'Selection unknown; no retry')
        s = self.wait(lambda v: v['ready'] is True and all((v.get('world') or {}).get(k) is True for k in FIELDS[-3:]), timeout=45)
        self.baseline = assets(self.reference, s, self.epoch, initial=True); self.inspect(s)
        self.report['actual_new66_cell'] = deepcopy(s['world']['player']['cell']); self.snapshot('complete_actual_entry', s)
        self.wait(lambda v: all(any(e.get('kind') == 5 and e.get('resource') == resource
            for e in (v.get('world') or {}).get('entities', {}).values()) for resource in (84, 90)))
        self.page.wait_for_function('() => worldPreview.live.ready && gameplay.world===worldPreview.liveWorld && [84,90].every(r=>gameplay.images[`npc:${r}`]?.naturalWidth>0)')
        for resource in (84, 90): self.frame(resource, 'entry')
        before = self.inspect(self.state()); count = len(self.report['requests']); self.snapshot('before_refresh', before)
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('() => window.worldPreview?.live.ready && window.gameplay?.world===worldPreview.liveWorld && [84,90].every(r=>gameplay.images[`npc:${r}`]?.naturalWidth>0)', timeout=20000)
        after = self.inspect(self.state())
        require(len(self.report['requests']) == count and after['transport'] == before['transport']
            and business_counts(after) == business_counts(before), 'Refresh must retain same session and zero POST')
        for resource in (84, 90): self.frame(resource, 'refresh')
        after = self.inspect(self.state())
        require(len(self.report['requests']) == count and business_counts(after) == business_counts(before), 'Refresh inspection sent action')
        self.report['same_session_refresh_zero_POST'] = True; self.snapshot('before_normal_close', after)
        self.click('#live-disconnect', LOGOUT, after); final = self.wait(lambda v: v['phase'] == 'offline')
        offline(final, self.epoch+1, close=self.epoch); audit(final, complete=True)
        self.owned = False; self.report.update(ended_offline=True, normal_close_verified=True, terminal_state=final)
        require(self.budget.counts == {LOGIN: 1, SELECT: 1, LOGOUT: 1} and not self.report['errors'], 'Exact three POST/no error required')
        self.frozen(); self.report.update(status='passed', source_hashes_stable=True, assets_unchanged=True)

    def cleanup(self):
        if not self.owned: return
        s = None
        try: s = self.state(); self.snapshot('before_owned_cleanup', s)
        except Exception as e: self.report['cleanup_observation_error'] = safe_error(e)
        # Read/persistence errors must not prevent the one owned logout after failed login.
        if s is not None:
            require(s['epoch'] in (self.args.before_epoch, self.epoch, self.epoch+1)
                and (s['world'] is None or s['world']['player']['name'] == '1707120702'), 'Unexpected session; root ownership review needed')
        if s is None or s['phase'] != 'offline' or s['connected'] or s['transport']['zone_connections']:
            if not self.budget.counts.get(LOGOUT):
                self.before = s; self.armed = LOGOUT
                try: self.page.evaluate('() => worldPreview.live.disconnect()')
                except Exception as e: self.report['cleanup_logout_error'] = safe_error(e)
            s = self.wait(lambda v: v['phase'] == 'offline', cleanup=True)
        self.report['terminal_state'] = deepcopy(s)
        self.report['ended_offline'] = s['phase'] == 'offline' and not s['connected'] and s['transport']['zone_connections'] == 0
        self.owned = not self.report['ended_offline']; self.report['root_action_required'] = self.owned; self.safe_save()

    def execute(self):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                    headless=True, timeout=15000, args=['--disable-background-networking'])
                try:
                    self.report['browser'] = dict(name='Google Chrome', version=browser.version)
                    context = browser.new_context(viewport=dict(width=1440, height=1100), service_workers='block'); context.route('**/*', self.guard)
                    context.route_web_socket('**/*', lambda ws: (self.report['errors'].append(dict(source='blocked_websocket')), ws.close()))
                    self.page = context.new_page(); self.page.set_default_timeout(10000); self.page.on('response', self.response)
                    self.page.on('pageerror', lambda e: self.report['errors'].append(dict(source='pageerror', error=safe_error(e))))
                    try: self.normal()
                    except BaseException as e:
                        self.budget.poisoned = True; self.report.update(status='failed', error=safe_error(e)); self.safe_save()
                        try: self.shot('failure')
                        except Exception: pass
                    finally:
                        try: self.cleanup()
                        except Exception as e: self.report.update(cleanup_error=safe_error(e), root_action_required=self.owned)
                finally: browser.close()
        except BaseException as e: self.report.update(status='failed', error=safe_error(e), root_action_required=self.owned)
        finally:
            if not self.report['ended_offline']: self.report.update(status='failed', root_action_required=self.owned)
            self.safe_save()
        return 0 if self.report['status'] == 'passed' else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('print-source-digest', 'preflight-only', 'execute-service-npc-view', 'exclusive-root-lease'):
        p.add_argument('--'+name, action='store_true')
    for name in ('source-commit', 'source-digest', 'loaded-gateway-commit', 'offline-state', 'offline-state-sha256', 'root-lease', 'root-lease-sha256', 'output'):
        p.add_argument('--'+name)
    p.add_argument('--before-epoch', type=int, default=156); p.add_argument('--gateway-pid', type=int); a = p.parse_args(argv)
    if a.print_source_digest: print(digest(hashes())); return 0
    require(all(getattr(a, name.replace('-', '_')) is not None for name in ('source-commit', 'source-digest',
        'loaded-gateway-commit', 'offline-state', 'offline-state-sha256', 'root-lease', 'root-lease-sha256', 'gateway-pid')), 'Complete root attestations required')
    source, reference = preflight(a)
    if a.preflight_only:
        print(json.dumps(dict(status='offline_preflight_passed', source_digest=digest(source), before_epoch=a.before_epoch))); return 0
    require(a.execute_service_npc_view and a.output, 'Explicit execution/fresh output required')
    out = (ROOT/a.output).resolve()
    require(out.is_relative_to((ROOT/'var').resolve()) and out != (ROOT/'var').resolve() and not out.exists(), 'Fresh var output required')
    out.mkdir(parents=True, exist_ok=False); run = Run(a, source, reference, out); run.save(); result = run.execute()
    print(json.dumps({k: run.report.get(k) for k in ('status', 'ended_offline', 'root_action_required', 'error')})); return result


if __name__ == '__main__': raise SystemExit(main())
