"""T552 root-only Chrome: ONE withdraw10000, then ONE buy3704 quantity2.
Import/help/digest/preflight are offline; no credentials/registry/SQL/process control.
Only root's already reviewed fresh gateway at --before-epoch (default149) is used. No economic retry.
"""
import argparse
import ast
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import unquote, urlsplit
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
from movement_guard import reported_near
sys.path.pop(0)
ORIGIN = 'http://127.0.0.1:18800'
LOGIN, SELECT, LOGOUT, MOVE = '/api/login', '/api/characters/select', '/api/logout', '/api/move'
OPEN, GOLD, CLOSE = '/api/storage/open', '/api/storage/gold', '/api/storage/close'
SHOP, BUY, SHUT = '/api/shop/open', '/api/shop/buy', '/api/shop/close'
POSTS = {LOGIN, SELECT, LOGOUT, MOVE, OPEN, GOLD, CLOSE, SHOP, BUY, SHUT}
REPORT = 'docs/evidence/t550-shop90-catalog-01/report.json'
PROOF = 'docs/evidence/t550-root-verification.json'
OFFLINE = 'docs/evidence/t550-offline-final-state.json'
PINS = {REPORT: '7df262e23c4dc4f7b8584f20602c4d483deac5994db5fc059d56c30cf6bf3c4d',
        OFFLINE: '02dba30b12a788a2d790ed7b710dbe22d4f030d9549dc31deed437cd354dfa20'}
FIELDS = ('map', 'player', 'inventory', 'pets', 'skills', 'skill_points', 'quests',
          'pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete')
NEW_ITEM = dict(slot=12, item=3704, count=2, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)
EXPECTED_BUY = dict(kind=2, resource=3704, base_price=5000, tax_ratio=100,
                    quantity=2, total=10000, profile_id='ordinary-3704-v1')
MAX_MOVES = 12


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


def same(a, b): return digest(a) == digest(b)


def commit():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


def hashes():
    paths = set((ROOT / 'gateway').glob('*.py')) | set((ROOT / 'web').rglob('*.js'))
    paths |= {ROOT / n for n in (*PINS, PROOF, 'web/index.html', 'gateway/cipher-table.json',
        'tests/browser/test_shop90_catalog_current.py', 'tests/browser/test_ordinary_purchase_live.py',
        'tests/unit/test_ordinary_purchase_live_driver.py', 'docs/tasks/T552-ordinary-purchase-live.md',
        'docs/evidence/t548-root-verification.json', 'docs/evidence/t548-ordinary-purchase-configuration-01.json')}
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


def offline(s, *, archived=False, final=False, before_epoch=149):
    require(type(before_epoch) is int and before_epoch >= 149, 'Valid explicit before epoch required')
    close = dict(epoch=before_epoch+1 if final else before_epoch-1, complete=True, roles=['login', 'manager', 'zone']) if archived or final else None
    require(s['mode'] == 'standalone' and s['phase'] == 'offline' and s['epoch'] == (before_epoch+2 if final else before_epoch)
        and s['ready'] is False and s['connected'] is False and s['world'] is None
        and s['pending'] is None and s['character_selection'] is None and s['retry'] == 0
        and s['transport']['zone_connections'] == 0 and s['transport']['handoffs'] == []
        and s['transport']['last_close'] == close, 'Exact offline epoch/normal close required')


def historical():
    require(all(sha(ROOT / p) == h for p, h in PINS.items()), 'T550 pinned evidence changed')
    r, p, s = [read(ROOT / n) for n in (REPORT, PROOF, OFFLINE)]
    require(r['status'] == 'passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['normal_close_verified'] is True and r['source_hashes_stable'] is True
        and p['files_sha256']['report.json'] == PINS[REPORT] and p['terminal_sha256'] == PINS[OFFLINE]
        and p['assets_unchanged'] is True and p['economic_operations'] == 0 and r['terminal_state'] == s,
        'Verified actual T550 required')
    offline(s, archived=True)
    rows = [v['state'] for v in r['steps'] if v['step'] == 'before_normal_close']
    require(len(rows) == 1, 'Unique latest complete T550 baseline required')
    w = {k: deepcopy(rows[0]['world'][k]) for k in FIELDS}
    require(w['map'] == '057' and w['player']['name'] == '1707120702' and w['player']['type'] == 0
        and w['player']['gold'] == 9100 and set(w['inventory']['pocket']) == {str(i) for i in range(12)}
        and not w['inventory']['equipment'] and set(w['pets']) == {'1:' + str(i) for i in range(6)},
        'Exact current six pets/twelve items required')
    return w


def assets(reference, s, *, withdrawn=False, purchased=False, initial=False, epoch=150):
    require(type(withdrawn) is bool and type(purchased) is bool and (not purchased or withdrawn), 'Explicit economic stage required')
    require(s['epoch'] == epoch and s['phase'] == 'online' and s['ready'] is True and s['retry'] == 0
        and s['connected'] is True and s['transport']['zone_connections'] == 1 and not s['transport']['handoffs'],
        'Single current selected entry required')
    w = s['world']; a = deepcopy(reference); b = {k: deepcopy(w[k]) for k in FIELDS}
    require(all(w[k] is True for k in FIELDS[-3:]) and w['map'] == '057'
        and not w['pickup_pending'] and not w['combat']['target']
        and not any((w.get(k) or {}).get('status') == 'pending' for k in ('inventory_operation', 'skill_operation', 'pet_operation')),
        'Complete peaceful assets required')
    a['player']['gold'] = 9100 if purchased or not withdrawn else 19100
    if purchased:
        require('12' not in a['inventory']['pocket'] and not any(x['item'] == 3704 for x in a['inventory']['pocket'].values()), 'Purchase must use first empty12')
        a['inventory']['pocket']['12'] = deepcopy(NEW_ITEM)
    for v in (a, b):
        v['player'].pop('cell')
        if initial: v['player'].pop('entity_id')
    require(same(a, b), 'Protected full inventory/pets/equipment/growth/skills/quests changed')
    require(len(s['latest']) == 1 and s['latest'][0]['slot'] == 0, 'No active pets permitted')
    return {k: deepcopy(w[k]) for k in FIELDS}


def npc(s, resource, *, near=False):
    rows = [n for n in s['world']['entities'].values() if n.get('kind') == 5 and n.get('resource') == resource]
    require(len(rows) == 1, 'Unique current NPC required')
    n = rows[0]
    require(type(n['id']) is int and 0 <= n['id'] < 64 and n['key'] == '5:' + str(n['id'])
        and n['cell'] == {84: [72, 82], 90: [100, 104]}[resource] and n.get('status') != 1, 'Current NPC differs')
    if near:
        c = s['world']['map_collision']; m = s['latest'][0]
        require(c['status'] == 'active' and c['epoch'] == s['epoch'] and c['map'] == '057' and c['width'] == c['height'] == 256,
                'Actual current collision required')
        flags = base64.b64decode(c['flags_b64'], validate=True)
        require(len(flags) == 65536 and s['pending'] is None and m.get('position_valid') is True
            and not m.get('position_requires_resync') and reported_near(m, n['cell'], 16, flags, 256, 256),
            'Actual whole-path near proof required')
    return {k: deepcopy(n[k]) for k in ('key', 'id', 'kind', 'resource', 'cell')}


def warehouse(s, stored):
    f = s['storage_session']; st = f['state']; n = npc(s, 84, near=True)
    require(f['resource'] == 84 and f['npc_key'] == n['key']
        and not f['closed'] and not f['pending'] and not f['uncertain'] and st['complete'] is True
        and st['epoch'] == s['epoch'] and st['generation'] == f['generation'] and st['npc_key'] == n['key']
        and st['catalog'] == dict(unowned=0, item_capacity=60, pet_capacity=60, items={}, pets={}, stored_gold=stored)
        and st['item_details'] == {} and st['pet_details'] == {}, 'Exact owned empty warehouse required')
    return f


def catalog(s):
    n = npc(s, 90, near=True); f = s['shop_session']; c = f['catalog']
    require(not f['pending'] and c['npc'] == n['id'] and c['resource'] == 90
        and c['mode'] == 0 and c['tax_ratio'] == 100 and type(c['revision']) is int
        and [r['slot'] for r in c['items']] == list(range(len(c['items']))), 'Fresh actual shop catalog required')
    rows = [r for r in c['items'] if r['kind'] == 2 and r['resource'] == 3704]
    require(len(rows) == 1 and type(rows[0]['base_price']) is int and rows[0]['base_price'] == 5000,
            'Current price must fit reviewed total10000; no budget change')
    require(s['shop_capabilities']['90']['purchase_profiles']['3704'] ==
        dict(profile_id='ordinary-3704-v1', item=3704, max_count=999, generation='ordinary-zero-v1'), 'Loaded ordinary3704 capability differs')
    require(len(s['world']['inventory']['pocket']) < 80, 'Original one-empty-slot gate required')
    return c, rows[0]


def fresh_id(value):
    require(type(value) is str and str(uuid.UUID(value)) == value, 'Fresh canonical UUID required')
    return value


class Budget:
    """Reserve before network; unknown/invalid result permanently poisons."""
    def __init__(self):
        self.counts = {}; self.ids = set(); self.completed = set(); self.poisoned = False

    def claim(self, path, body, expected):
        try:
            require(path in POSTS and same(body, expected), 'Unexpected exact POST intent')
            require(not self.counts.get(LOGOUT), 'No action after logout reservation')
            if path != LOGOUT:
                require(not self.poisoned, 'Unknown result; cleanup only')
                require(self.counts.get(path, 0) < (MAX_MOVES if path == MOVE else 1), 'Lifetime action budget exhausted')
                if path == LOGIN: require(not self.counts, 'Login cannot retry')
                elif path == SELECT: require(self.counts.get(LOGIN) == 1, 'Own login required')
                else: require(self.counts.get(SELECT) == 1, 'Own selected role required')
                if path == GOLD:
                    require(self.counts.get(OPEN) == 1 and body['direction'] == 'withdraw'
                        and type(body['amount']) is int and body['amount'] == 10000
                        and type(body['expected_gold']) is int and body['expected_gold'] == 9100
                        and type(body['expected_stored_gold']) is int and body['expected_stored_gold'] == 4199999900,
                        'Only reviewed withdrawal allowed')
                if path in (CLOSE, SHOP, BUY, SHUT): require(GOLD in self.completed, 'Verified gold receipt required')
                if path == BUY:
                    require(self.counts.get(SHOP) == 1 and same(body['expected'], EXPECTED_BUY), 'Only exact quantity2 buy')
                if path == SHUT: require(BUY in self.completed, 'Verified purchase required')
                if path == MOVE:
                    require(not self.counts.get(GOLD) or GOLD in self.completed, 'Unconfirmed withdrawal forbids movement')
                    require(not self.counts.get(BUY), 'No movement after purchase')
                if path in (OPEN, GOLD, SHOP, BUY):
                    rid = fresh_id(body['request_id']); require(rid not in self.ids, 'UUID reuse forbidden'); self.ids.add(rid)
            else:
                require(self.counts.get(LOGIN) == 1 and body == {}, 'Only own connection can close')
            self.counts[path] = self.counts.get(path, 0) + 1
        except Exception:
            self.poisoned = True
            raise

    def terminal(self, path, valid):
        if not valid: self.poisoned = True
        require(valid and self.counts.get(path) == 1 and path not in self.completed, 'Unknown receipt; never resend')
        self.completed.add(path)


def expected_post(path, s, body, plan=None, *, epoch=150):
    if path == LOGIN: return dict(select_character=True)
    if path == LOGOUT: return {}
    require(s['epoch'] == epoch, 'Current selected epoch required')
    if path == SELECT:
        c = s['character_selection']; rows = [r for r in c['characters'] if r['slot'] == 2]
        require(s['epoch'] == epoch and s['phase'] == 'selecting' and c['epoch'] == s['epoch']
            and len(rows) == 1 and rows[0]['name'] == '1707120702' and rows[0]['type'] == 0,
            'Actual selected slot2 identity required')
        return dict(epoch=epoch, selection_id=c['selection_id'], slot=2, name='1707120702')
    rid = fresh_id(body.get('request_id')) if path in (OPEN, GOLD, SHOP, BUY) else None
    if path == MOVE:
        require(plan is not None and s['pending'] is None, 'Current bounded move plan required')
        return dict(epoch=epoch, actors=[dict(slot=0, generation=s['latest'][0]['generation'], target=plan['target'])])
    if path in (OPEN, SHOP):
        n = npc(s, 84 if path == OPEN else 90, near=True)
        return dict(epoch=epoch, request_id=rid, npc_key=n['key'], expected_resource=n['resource'])
    if path in (GOLD, CLOSE):
        f = warehouse(s, 4199999900 if path == GOLD else 4199989900)
        if path == CLOSE: return dict(epoch=epoch, session_id=f['session_id'])
        return dict(epoch=epoch, request_id=rid, session_id=f['session_id'], generation=f['generation'],
            revision=f['state']['revision'], direction='withdraw', amount=10000, expected_gold=9100, expected_stored_gold=4199999900)
    c, row = catalog(s)
    if path == SHUT: return dict(epoch=epoch, request_id=c['request_id'])  # Close binds open ID, not a new economic action.
    require(path == BUY, 'Only reviewed POST path')
    return dict(epoch=epoch, request_id=rid, npc_key='5:' + str(c['npc']), expected_resource=90,
        revision=c['revision'], slot=row['slot'], expected=dict(EXPECTED_BUY, base_price=row['base_price'], total=2*row['base_price']))


def receipt(s, path, body, before):
    epoch = body['epoch']
    require(s['epoch'] == before['epoch'] == epoch, 'Receipt epoch changed')
    gold = path == GOLD; op = s['storage_gold_operation'] if gold else s['world']['shop_operation']
    e = dict(epoch=epoch, request_id=body['request_id'], status='confirmed', gold_observed=True)
    if gold:
        e.update({k: body[k] for k in ('session_id', 'generation', 'revision', 'direction', 'amount')})
        e.update(kind='storage_gold', npc_key=before['storage_session']['npc_key'], npc_resource=84,
            gold_before=9100, stored_gold_before=4199999900, expected_gold_after=19100,
            expected_stored_gold_after=4199989900, stored_gold_observed=True, transfer_possible=True, raw_result=None)
        warehouse(s, 4199989900)
        old = deepcopy(before['storage_session']); old['state']['revision'] += 1; old['state']['catalog']['stored_gold'] = 4199989900
        require(same(old, s['storage_session']), 'Unrelated warehouse state changed')
        require([r for r in s['storage_gold_operations'] if r.get('request_id') == body['request_id']] == [op], 'Canonical gold receipt required')
    else:
        e.update(kind='shop_purchase', item=3704, quantity=2, unit_price=5000, total_price=10000,
            profile_id='ordinary-3704-v1', slot=12, gold_before=19100, expected_gold_after=9100,
            inventory_observed=True, gold_received=True, npc_key=body['npc_key'], npc_resource=90,
            catalog_revision=body['revision'], catalog_slot=body['slot'])
    require(type(op) is dict and not op.get('prior_session') and all(k in op and same(op[k], v) for k, v in e.items()),
            'Exact current attributed dual-proof receipt required')
    delta = {k: s['packet_counts'].get(k, 0)-before['packet_counts'].get(k, 0) for k in
        ('zone:send:247', 'zone:send:157', 'zone:receive:248', 'zone:receive:190', 'zone:receive:133')}
    require(delta == {'zone:send:247': int(gold), 'zone:send:157': int(not gold), 'zone:receive:248': int(gold),
        'zone:receive:190': 1, 'zone:receive:133': int(not gold)}, 'Exact F7/F8/BE or 9D/85/BE required')
    return deepcopy(op)


def audit(s, budget, *, complete=False):
    c = s['packet_counts']; limits = {100: 1, 105: 1, 114: budget.counts.get(MOVE, 0),
        247: budget.counts.get(OPEN, 0)+budget.counts.get(GOLD, 0), 155: budget.counts.get(SHOP, 0), 157: budget.counts.get(BUY, 0)}
    for key, value in c.items():
        if key.startswith('zone:send:') and value:
            op = key.rsplit(':', 1)[1]
            require(op == 'None' or op.isdecimal() and int(op) in limits and value <= limits[int(op)], 'Unexpected/excess Zone send')
        if key.startswith('manager:send:') and value:
            require(key in ('manager:send:0', 'manager:send:2', 'manager:send:6') and value == 1, 'Unexpected Manager send')
    if complete:
        require(all(c.get(k) == v for k, v in {'zone:send:100': 1, 'zone:send:105': 1,
            'zone:receive:102': 1, 'zone:receive:103': 6, 'zone:receive:104': 1}.items()), 'Fresh66/six67/68 required')


def business_counts(s):
    # Ignore passive neighbors/heartbeat; these exact action/evidence counts must stay.
    return {k: v for k, v in s['packet_counts'].items() if
            k.startswith('zone:send:') and not k.endswith(':None') or
            k in ('zone:receive:102', 'zone:receive:103', 'zone:receive:104',
                  'zone:receive:117', 'zone:receive:133', 'zone:receive:156',
                  'zone:receive:190', 'zone:receive:248')}


def navigation(s, n, *, pacing=False):
    # Reuse reviewed NAV literal without importing the historical driver chain.
    tree = ast.parse((ROOT / 'tests/browser/test_shop90_catalog_current.py').read_text())
    nav = next(ast.literal_eval(v.value) for v in tree.body if isinstance(v, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'NAV' for t in v.targets))
    require(nav.count('for(let d=3;d<=6;d++)') == 1, 'Reviewed NAV candidate loop changed')
    nav = nav.replace('for(let d=3;d<=6;d++)', 'for(let d=3;d<=15;d++)')
    c = s['world']['map_collision']; m = s['latest'][0]
    require(c['status'] == 'active' and c['epoch'] == s['epoch'] and c['map'] == '057' and c['width'] == c['height'] == 256
        and m.get('position_valid') is True and not m.get('position_requires_resync') and s['pending'] is None,
        'Actual motion/collision required for planning')
    elapsed = s['bridge_ms']-m['received_ms']; require(0 <= elapsed <= 60000, 'Stale planning reference')
    data = dict(width=c['width'], height=c['height'], flags=c['flags_b64'], motion=m, elapsed_ms=elapsed, pacing=pacing, goal=n['cell'])
    result = json.loads(subprocess.check_output(['node', '-e', nav], input=json.dumps(data), cwd=ROOT, text=True, stderr=subprocess.PIPE, timeout=5))
    require(0 <= result['remaining_ms'] <= 12000, 'Bounded pacing required')
    if not pacing:
        require(2 <= len(result['path']) <= 17 and result['path'][0] == result['planning_cell']
            and result['path'][-1] == result['target'] and result['target'] not in result['reported_path'], 'Bounded new target required')
    return result


def safe_error(e):
    return dict(type=type(e).__name__, **({'message': str(e)[:240]} if type(e) is AssertionError else {}))


def preflight(a):
    source = hashes(); head = commit()
    require(re.fullmatch('[0-9a-f]{40}', a.source_commit or '') and a.source_commit == head
        and a.loaded_gateway_commit == head and a.source_digest == digest(source), 'Reviewed/loaded source attestation differs')
    require(type(a.gateway_pid) is int and a.gateway_pid > 1 and a.exclusive_root_lease, 'Root PID/exclusive lease required')
    require(sha(Path(a.offline_state).resolve()) == a.offline_state_sha256, 'Current archived offline SHA required')
    offline(read(Path(a.offline_state).resolve()), archived=True, before_epoch=a.before_epoch)
    require(sha(Path(a.root_lease).resolve()) == a.root_lease_sha256, 'Root lease SHA differs')
    lease = read(Path(a.root_lease).resolve())
    expected = dict(owner='root', status='active', character='1707120702', slot=2, source_commit=head,
        loaded_gateway_commit=head, gateway_pid=a.gateway_pid, before_offline_epoch=a.before_epoch,
        offline_state_sha256=a.offline_state_sha256, account_ref='configured test account (not emitted)')
    require(all(k in lease and same(lease[k], v) for k, v in expected.items()) and 'T552' in lease.get('purpose', '')
        and isinstance(lease.get('expected_end'), str) and bool(lease['expected_end']), 'Root lease ownership/source/PID differs')
    return source, historical()


class Run:
    def __init__(self, args, source, reference, out):
        self.args, self.source, self.reference, self.out = args, source, reference, out
        self.epoch = args.before_epoch+1
        self.budget = Budget(); self.page = None; self.armed = None; self.owned = False
        self.baseline = None; self.withdrawn = self.purchased = False; self.plan = self.before = None
        self.end = time.monotonic()+300
        self.report = dict(tool='T552', status='running', actual_game_server=True, real_browser=True, synthetic_events=False,
            before_epoch=args.before_epoch, entry_epoch=self.epoch, final_epoch=self.epoch+1,
            source_commit=args.source_commit, source_digest=digest(source), source_sha256=source,
            loaded_gateway_commit_attested=args.loaded_gateway_commit, gateway_pid_attested=args.gateway_pid,
            root_lease_sha256=args.root_lease_sha256, offline_state_sha256=args.offline_state_sha256,
            steps=[], requests=[], responses=[], events=[], walks=[], ui=[], errors=[], receipts={},
            ended_offline=False, normal_close_verified=False, root_action_required=False,
            limits=['Normal quantity2/one withdrawal only; no partial recovery or SQL save proof.',
                'PID/ports/exclusivity attested by root, not inspected by driver.',
                'Refresh only reattaches same gateway session; no disconnect experiment.',
                'No full-bag mutation, server refusal, use/sale/compensation/economic retry.',
                'Simulation only plans/paces; actual75 and conservative range required.',
                'All full public non-target assets strictly compared; drift stops.'])

    def save(self):
        self.report['budget'] = dict(counts=self.budget.counts, completed=sorted(self.budget.completed), poisoned=self.budget.poisoned)
        (self.out/'report.json').write_text(json.dumps(self.report, ensure_ascii=False, indent=2)+'\n')

    def frozen(self):
        require(hashes() == self.source and commit() == self.args.source_commit, 'Frozen source changed')
        require(sha(Path(self.args.root_lease).resolve()) == self.args.root_lease_sha256, 'Root lease changed')
        require(sha(Path(self.args.offline_state).resolve()) == self.args.offline_state_sha256, 'Current offline evidence changed')

    def state(self): return self.page.evaluate("() => worldPreview.live.get('/api/state')")

    def snapshot(self, label, s):
        self.report['steps'].append(dict(step=label, state=deepcopy(s))); self.save()

    def inspect(self, s):
        require(not self.report['errors'] and time.monotonic() < self.end, 'Browser boundary/deadline failure')
        audit(s, self.budget, complete=True)
        assets(self.baseline or self.reference, s, withdrawn=self.withdrawn, purchased=self.purchased, initial=self.baseline is None, epoch=self.epoch)
        return s

    def wait(self, predicate, *, online=False, timeout=15, cleanup=False):
        deadline = time.monotonic()+timeout
        while time.monotonic() < deadline:
            s = self.state()
            if online: require(s['epoch'] == self.epoch and s['phase'] == 'online' and s['ready'] and s['retry'] == 0, 'Session changed; stop')
            if predicate(s): return s
            if not cleanup: require(not self.report['errors'] and time.monotonic() < self.end, 'Browser error/deadline while waiting')
            self.page.wait_for_timeout(100)
        self.snapshot('timeout_current_state', s); raise AssertionError('Timed out; unknown; no retry')

    def guard(self, route):
        req = route.request; u = urlsplit(req.url); path = u.path
        try:
            require(u.scheme+'://'+u.netloc == ORIGIN and not u.query and not u.fragment, 'Only exact root loopback origin')
            if req.method == 'GET':
                if path.startswith('/api/'): require(path in ('/api/config', '/api/state', '/api/events'), 'Unexpected GET API')
                elif path != '/favicon.ico':
                    local = (ROOT/'web'/(unquote(path).lstrip('/') or 'index.html')).resolve()
                    require(local.is_relative_to(ROOT/'web') and local.is_file() and not local.is_symlink(), 'Only existing static asset')
            else:
                require(req.method == 'POST' and path == self.armed, 'Unarmed POST forbidden')
                if path != LOGOUT: self.frozen()
                body = req.post_data_json
                self.budget.claim(path, body, expected_post(path, self.before, body, self.plan, epoch=self.epoch))
                if path == LOGIN: self.owned = True  # Before dispatch, even ambiguous response owns cleanup.
                self.report['requests'].append(dict(path=path, body=deepcopy(body), dispatch_may_have_executed=True))
                self.armed = None
                if path == LOGOUT: self.safe_save()
                else: self.save()
            route.continue_()
        except Exception as e:
            self.budget.poisoned = True; self.report['errors'].append(dict(source='request_guard', error=safe_error(e)))
            self.save(); route.abort()

    def response(self, response):
        path = urlsplit(response.url).path
        if path in POSTS:
            self.report['responses'].append(dict(path=path, status=response.status))
            if path == LOGOUT: self.safe_save()
            else: self.save()
            if response.status != 200:
                self.budget.poisoned = True; self.report['errors'].append(dict(source='HTTP', path=path, status=response.status))
        elif response.status >= 400 and path != '/favicon.ico':
            self.report['errors'].append(dict(source='HTTP_asset_or_read', status=response.status))

    def click(self, selector, path, s=None):
        self.before = s if s is not None else self.state(); self.armed = path
        with self.page.expect_response(lambda r: r.url == ORIGIN+path, timeout=15000) as response:
            self.page.locator(selector).click()
        require(response.value.status == 200 and self.armed is None, 'POST response unknown; no retry')

    def panel(self, name):
        if self.page.locator('#'+name+'-panel').is_hidden(): self.page.locator('[data-panel-target="'+name+'-panel"]').click()

    def shot(self, name):
        self.page.screenshot(path=str(self.out/(name+'.png')), full_page=True)
        self.report['ui'].append(dict(step=name, view=self.page.evaluate('''() => ({
          status:document.getElementById('status').textContent, storage:document.getElementById('storage-operation-status').textContent,
          balances:document.getElementById('storage-gold-balance').textContent, shop:document.getElementById('shop-purchase-status').textContent,
          quantity:document.getElementById('shop-quantity-status').textContent, gold:gameplay.world?.player.gold,
          storageReceipt:storageUI.operation, shopReceipt:shopUI.purchase})'''))); self.save()

    def collect_events(self):
        rows = self.page.evaluate('() => window.t552Events || []'); require(len(rows) < 4096, 'Evidence overflow')
        self.report['events'].extend(rows); self.page.evaluate('() => {window.t552Events=[]}'); self.save()

    def observe(self):
        self.page.evaluate('''() => {window.t552Events=[];const source=worldPreview.live.source;if(!source)throw Error('SSE missing');
          source.addEventListener('message', m => {const e=JSON.parse(m.data);
          if(!['phase','wire_update','update','gold','inventory_delta','storage_session','storage_gold_operation','shop_operation','shop_session'].includes(e.type))return;
          if(t552Events.length>=4096)return;const r={};
          for(const k of ['type','id','epoch','bridge_ms','phase','operation','state','result','gold','slot','item','before','cell','target','request_id','position_valid','position_requires_resync','received_ms','generation','motion_revision'])
          if(e[k]!==undefined)r[k]=structuredClone(e[k]);t552Events.push(r);});}''')

    def approach(self, resource):
        for _ in range(MAX_MOVES+1):
            s = self.inspect(self.state()); n = npc(s, resource)
            try:
                npc(s, resource, near=True); self.snapshot('actual_reported_near_'+str(resource), s); return s
            except AssertionError: pass
            require(self.budget.counts.get(MOVE, 0) < MAX_MOVES, 'Bounded movement exhausted')
            pacing = navigation(s, n, pacing=True)
            if pacing['remaining_ms']:
                self.page.wait_for_timeout(pacing['remaining_ms']+250); s = self.inspect(self.state())
            self.plan = navigation(s, n); self.before = s; self.armed = MOVE
            before = deepcopy(s['latest'][0]); counts = deepcopy(s['packet_counts'])
            result = self.page.evaluate('target => worldPreview.live.move([target])', self.plan['target'])
            self.report['walks'].append(dict(before=before, plan=deepcopy(self.plan), response=result)); self.save()
            require(self.armed is None and type(result['request_id']) is int and result['epoch'] == self.epoch, 'Move response unknown')
            moved = self.wait(lambda v: v['pending'] is None and v['latest'][0].get('request_id') == result['request_id'], online=True, timeout=6)
            m = moved['latest'][0]
            require(m['target'] == self.plan['target'] and m['received_ms'] > before['received_ms']
                and m.get('position_valid') is True and not m.get('position_requires_resync')
                and moved['packet_counts'].get('zone:receive:117', 0) == counts.get('zone:receive:117', 0)+1,
                'Actual matching new75 required, not simulated arrival')
            self.report['walks'][-1]['after'] = deepcopy(m); self.inspect(moved); self.shot('move-'+str(len(self.report['walks'])))
        raise AssertionError('No current NPC range proof')

    def choose_shop(self):
        _, row = catalog(self.inspect(self.state()))
        self.page.locator('#shop-items > div').nth(row['slot']).get_by_role('button', name='选择购买', exact=True).click()
        self.page.wait_for_function('() => !!shopUI.choice')

    def cancel_checks(self, kind):
        before = self.inspect(self.state()); count = len(self.report['requests'])
        if kind == 'storage':
            self.page.locator('#storage-gold-withdraw').click()
            require(self.page.locator('#storage-gold-amount').input_value() == '' and self.page.locator('#storage-confirm').is_disabled(), 'Empty amount disables submit')
            self.page.locator('#storage-gold-amount').fill('10000'); require(self.page.locator('#storage-confirm').is_enabled(), 'Withdrawal preview required')
            self.shot('storage-preview-cancel'); self.page.locator('#storage-cancel').click()
        else:
            self.choose_shop(); self.page.locator('#shop-buy-quantity').fill('4')  # 20000 > actual19100; no asset mutation.
            require(self.page.locator('#shop-buy-confirm').is_disabled() and self.page.locator('#shop-quantity-status').inner_text(), 'Local budget rejection required')
            self.shot('shop-budget-rejection'); self.page.locator('#shop-buy-quantity').fill('2')
            require(self.page.locator('#shop-buy-confirm').is_enabled(), 'Quantity2 preview required')
            self.shot('shop-preview-cancel'); self.page.locator('#shop-buy-cancel').click()
        after = self.inspect(self.state())
        require(len(self.report['requests']) == count and business_counts(before) == business_counts(after), 'Preview/cancel zero POST/game action required')
        self.snapshot(kind+'_cancel_zero_POST', after)

    def transact(self, path):
        s = self.inspect(self.state()); self.snapshot('before_'+('withdraw' if path == GOLD else 'buy'), s)
        self.click('#storage-confirm' if path == GOLD else '#shop-buy-confirm', path, s)
        body = next(r['body'] for r in self.report['requests'] if r['path'] == path)
        def terminal(v):
            op = v.get('storage_gold_operation') if path == GOLD else (v.get('world') or {}).get('shop_operation')
            return op and op.get('request_id') == body['request_id'] and op.get('status') != 'pending'
        done = self.wait(terminal, online=True); self.snapshot('observed_'+('withdraw' if path == GOLD else 'buy'), done)
        try:
            op = receipt(done, path, body, s); assets(self.baseline, done, withdrawn=True, purchased=path == BUY, epoch=self.epoch)
        except Exception: self.budget.poisoned = True; raise
        self.budget.terminal(path, True); self.withdrawn = True
        if path == BUY: self.purchased = True
        self.report['receipts'][path] = op
        self.page.wait_for_function('v => (v.gold?storageUI.operation:shopUI.purchase)?.request_id===v.id && (v.gold?storageUI.operation:shopUI.purchase)?.status==="confirmed"', arg=dict(gold=path == GOLD, id=body['request_id']))
        require(same(self.page.evaluate('() => storageUI.operation' if path == GOLD else '() => shopUI.purchase'), op), 'Normal UI receipt must equal authority')
        self.inspect(done); self.shot('withdraw-confirmed' if path == GOLD else 'buy-confirmed'); return done

    def normal(self):
        self.page.goto(ORIGIN+'/', wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.shopUI && !!window.storageUI && !!window.characterSelectionUI')
        s = self.state(); offline(s, before_epoch=self.args.before_epoch); self.snapshot('fresh_gateway'+str(self.args.before_epoch), s); self.click('#character-login', LOGIN, s)
        s = self.wait(lambda v: v['phase'] == 'selecting', timeout=45); self.snapshot('actual_character_roster', s); expected_post(SELECT, s, {}, epoch=self.epoch)
        self.page.locator('#character-selection input[type="radio"][value="2"]').check(); self.before = s; self.armed = SELECT
        with self.page.expect_response(lambda r: r.url == ORIGIN+SELECT) as response:
            self.page.locator('#character-selection').get_by_role('button', name='进入游戏', exact=True).click()
        require(response.value.status == 200 and self.armed is None, 'Selection unknown; no retry')
        s = self.wait(lambda v: v['ready'] is True and all((v.get('world') or {}).get(k) is True for k in FIELDS[-3:]), timeout=45)
        self.baseline = assets(self.reference, s, initial=True, epoch=self.epoch); self.inspect(s)
        require(s['latest'][0]['cell'] == s['latest'][0]['target'] == s['world']['player']['cell'], 'Fresh66 entry position required')
        self.report['actual_new66_cell'] = deepcopy(s['world']['player']['cell']); self.snapshot('fresh'+str(self.epoch)+'_complete_assets', s)
        self.page.wait_for_function('() => worldPreview.live.ready && storageUI.world===gameplay.world')
        self.observe(); self.approach(84); self.panel('storage'); s = self.inspect(self.state())
        self.page.locator('#storage-list').select_option(npc(s, 84, near=True)['key']); self.click('#storage-open', OPEN, s)
        s = self.wait(lambda v: (v['storage_session'].get('state') or {}).get('complete'), online=True)
        warehouse(s, 4199999900); self.snapshot('actual_empty_warehouse', s)
        self.page.wait_for_function('() => storageUI.flow.state?.complete && !storageUI.busy'); self.cancel_checks('storage')
        self.page.locator('#storage-gold-withdraw').click(); self.page.locator('#storage-gold-amount').fill('10000')
        self.transact(GOLD); self.click('#storage-close', CLOSE); self.wait(lambda v: v['storage_session']['closed'], online=True)
        self.approach(90); self.panel('shop'); s = self.inspect(self.state())
        self.page.locator('#shop-list').select_option(npc(s, 90, near=True)['key']); self.click('#shop-open', SHOP, s)
        s = self.wait(lambda v: v['shop_session'].get('catalog') is not None, online=True)
        c, row = catalog(s); self.report['actual_catalog'] = deepcopy(c); self.report['actual_row'] = deepcopy(row)
        self.page.wait_for_function('() => !!shopUI.flow.catalog && !document.getElementById("shop-catalog").hidden')
        require(same(self.page.evaluate('() => shopUI.flow.catalog'), c), 'Normal UI catalog differs')
        self.cancel_checks('shop'); self.choose_shop(); self.page.locator('#shop-buy-quantity').fill('2'); done = self.transact(BUY)
        self.collect_events(); count = len(self.report['requests']); transport = deepcopy(done['transport']); counts = business_counts(done)
        self.page.reload(wait_until='domcontentloaded'); self.page.wait_for_function('() => window.worldPreview?.live.ready && !!shopUI.purchase', timeout=20000)
        refreshed = self.inspect(self.state())
        require(len(self.report['requests']) == count and refreshed['transport'] == transport and business_counts(refreshed) == counts
            and refreshed['world']['shop_operation'] == done['world']['shop_operation'] and refreshed['storage_gold_operation'] == done['storage_gold_operation'],
            'Refresh changed session/receipts/game actions')
        require(self.page.evaluate('() => shopUI.purchase.status') == 'confirmed', 'Refresh must render receipt')
        self.report['same_session_refresh_zero_POST'] = True; self.snapshot('same_session_refresh', refreshed)
        self.panel('shop'); self.shot('refreshed-receipts'); self.click('#shop-close', SHUT, refreshed)
        self.wait(lambda v: v['shop_session']['catalog'] is None, online=True); self.snapshot('before_normal_close', self.inspect(self.state()))
        self.click('#live-disconnect', LOGOUT); ended = self.wait(lambda v: v['phase'] == 'offline')
        self.snapshot('final_offline', ended); offline(ended, final=True, before_epoch=self.args.before_epoch); self.owned = False
        self.report.update(ended_offline=True, normal_close_verified=True, terminal_state=ended)
        audit(ended, self.budget, complete=True); self.verify_events(); self.frozen(); require(not self.report['errors'], 'Browser errors recorded')
        self.report.update(status='passed', source_hashes_stable=True, final_budget_verified=True)

    def verify_events(self):
        events = self.report['events']
        for path, kind in ((GOLD, 'storage_gold_operation'), (BUY, 'shop_operation')):
            body = next(r['body'] for r in self.report['requests'] if r['path'] == path)
            rows = [e for e in events if e['type'] == kind and e.get('epoch') == self.epoch and (e.get('operation') or {}).get('request_id') == body['request_id']]
            start = next(e for e in rows if e['operation']['status'] == 'pending'); end = next(e for e in rows if e['operation']['status'] == 'confirmed')
            require(same(end['operation'], self.report['receipts'][path]), 'Original SSE terminal differs')
            between = [e for e in events if e.get('epoch') == self.epoch and start['id'] < e['id'] < end['id']]
            require(any(e['type'] == 'gold' and e.get('gold') == (19100 if path == GOLD else 9100) for e in between), 'Original attributed BE required')
            if path == BUY:
                require(any(e['type'] == 'inventory_delta' and e.get('slot') == 12 and e.get('before') is None and e.get('item') == NEW_ITEM for e in between), 'Original new-empty12 85 required')
        for walk in self.report['walks']:
            require(any(e['type'] == 'wire_update' and e.get('epoch') == self.epoch and e.get('slot') == 0
                and e.get('request_id') == walk['response']['request_id'] and e.get('cell') == walk['after']['cell']
                and e.get('target') == walk['after']['target'] for e in events), 'Original matching75 wire event required')
        require(any(e['type'] == 'shop_session' and e.get('epoch') == self.epoch and (e.get('state') or {}).get('catalog') == self.report['actual_catalog']
            for e in events), 'Actual current catalog SSE required')
        require(self.budget.counts.get(GOLD) == self.budget.counts.get(BUY) == 1 and self.budget.completed == {GOLD, BUY}, 'Exactly one each economic intent')

    def safe_save(self):
        try: self.save()
        except Exception as e: self.report['persistence_error'] = safe_error(e)

    def cleanup(self):
        if not self.owned: return
        s = self.state()
        # Evidence failure must never prevent the one owned logout.
        try: self.snapshot('failure_before_owned_cleanup', s)
        except Exception as e: self.report['persistence_error'] = safe_error(e)
        if s['phase'] != 'offline':
            require(s['epoch'] in (self.epoch, self.epoch+1) and (s['world'] is None or s['world']['player']['name'] == '1707120702'), 'Cleanup ownership not provable')
            if not self.budget.counts.get(LOGOUT):
                self.before = s; self.armed = LOGOUT
                try: self.page.evaluate('() => worldPreview.live.disconnect()')
                except Exception as e: self.report['logout_error'] = safe_error(e)
            # An already reserved logout is observed only, never retransmitted.
            s = self.wait(lambda v: v['phase'] == 'offline', cleanup=True)
        self.report['terminal_state'] = deepcopy(s)
        self.report['ended_offline'] = not s['connected'] and s['transport']['zone_connections'] == 0
        self.owned = not self.report['ended_offline']
        self.report['root_action_required'] = self.owned
        self.safe_save()

    def execute(self):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True, timeout=15000, args=['--disable-background-networking'])
                try:
                    self.report['browser'] = dict(name='Google Chrome', version=browser.version)
                    context = browser.new_context(viewport=dict(width=1440, height=1100), service_workers='block'); context.route('**/*', self.guard)
                    context.route_web_socket('**/*', lambda ws: (self.report['errors'].append(dict(source='blocked_websocket')), ws.close()))
                    self.page = context.new_page(); self.page.set_default_timeout(10000); self.page.on('response', self.response)
                    self.page.on('pageerror', lambda e: self.report['errors'].append(dict(source='pageerror', error=safe_error(e))))
                    try: self.normal()
                    except BaseException as e:
                        self.budget.poisoned = True; self.report.update(status='failed', error=safe_error(e)); self.safe_save()
                        try: self.collect_events(); self.shot('failure')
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
    for name in ('print-source-digest', 'preflight-only', 'execute-one-withdrawal-and-purchase', 'exclusive-root-lease'):
        p.add_argument('--'+name, action='store_true')
    for name in ('source-commit', 'source-digest', 'loaded-gateway-commit', 'offline-state', 'offline-state-sha256', 'root-lease', 'root-lease-sha256', 'output'):
        p.add_argument('--'+name)
    p.add_argument('--before-epoch', type=int, default=149)
    p.add_argument('--gateway-pid', type=int); args = p.parse_args(argv)
    if args.print_source_digest: print(digest(hashes())); return 0
    require(all(getattr(args, n.replace('-', '_')) is not None for n in ('source-commit', 'source-digest', 'loaded-gateway-commit',
        'offline-state', 'offline-state-sha256', 'root-lease', 'root-lease-sha256', 'gateway-pid')), 'Complete root attestations required')
    source, reference = preflight(args)
    if args.preflight_only:
        print(json.dumps(dict(status='offline_preflight_passed', source_digest=digest(source), offline_epoch=args.before_epoch))); return 0
    require(args.execute_one_withdrawal_and_purchase and args.output, 'Explicit execution/fresh output required')
    out = (ROOT/args.output).resolve()
    require(out.is_relative_to(ROOT/'var') and out != ROOT/'var' and not out.exists(), 'Fresh var output required')
    out.mkdir(parents=True, exist_ok=False); run = Run(args, source, reference, out); run.save(); result = run.execute()
    print(json.dumps({k: run.report.get(k) for k in ('status', 'ended_offline', 'root_action_required', 'error')})); return result


if __name__ == '__main__': raise SystemExit(main())
