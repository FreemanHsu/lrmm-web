"""T553 root-only one ordinary3704 stack purchase and one actual recovery.
Import/help/preflight are offline. Execute only from the reviewed integration
checkout with its existing runtime and root-owned forwards. No HTTP/SSH here.
"""
import argparse
import ast
import asyncio
import base64
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
from standalone import StandaloneBridge, now
from client import ProtocolError
from shop_purchase import OrdinaryPurchase
from gameplay import inventory_delta
from movement_guard import reported_near

REPORT = 'docs/evidence/t552-ordinary-purchase-live-02/report.json'
PROOF = 'docs/evidence/t552-root-verification-02.json'
OFFLINE = 'docs/evidence/t552-offline-final-state-02.json'
REPORT_SHA = '832260de7c4239badd00117562d613f2bb8e81cffdf9b85242dffe3d2d7b3092'
FIELDS = ('map', 'player', 'inventory', 'pets', 'skills', 'skill_points', 'quests',
          'pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete')
EXPECTED = dict(kind=2, resource=3704, base_price=5000, tax_ratio=100,
                quantity=1, total=5000, profile_id='ordinary-3704-v1')
TARGET = dict(slot=12, item=3704, count=3, option=0, option_level=0,
              duration=0, synergy=0, synergy_level=0)
SAFE_RX = {0x66, 0x67, 0x68, 0x43, 0x44, 0x46, 0xce,
           0x6a, 0x6b, 0x75, 0x85, 0x9c, 0xbe, 0x52}

class BoundaryError(ConnectionResetError):
    """The requested partial boundary was not observed; no successful cut claim."""


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


class Probe(StandaloneBridge):
    def __init__(self, output=None, checkpoint=None):
        self.output, self.checkpoint = output, checkpoint or (lambda: None)
        self.armed = False
        self.arm_context = self.intent = self.cut = self.boundary_failure = None
        self.purchase_attempted = False
        self.purchase_sends = 0  # Lifetime count, never reset with per-epoch counters.
        self.send_epochs, self.zone_sends, self.epoch_sends = [], {}, {}
        self.receipt = self.old_model = None
        self.evidence_errors = []
        super().__init__(capture_packets=False)

    async def choose_character(self, client, rows):
        matches = [r for r in rows if r.get('slot') == 2]
        require(len(matches) == 1 and matches[0].get('name') == '1707120702'
                and matches[0].get('type') == 0, 'Selected identity changed')
        return await super().choose_character(client, rows)

    def write_event(self, name, value):
        if self.output:
            try:
                with (self.output/name).open('a') as stream:
                    stream.write(json.dumps(value, ensure_ascii=False)+'\n')
            except OSError as error:
                self.evidence_errors.append(type(error).__name__)
                self.desired = False

    def set_phase(self, phase, **data):
        # Production may recover only this one controlled cut, never other faults.
        if phase == 'reconnecting' and not (self.cut and self.epoch == 154
                and not self.boundary_failure and not self.evidence_errors):
            self.desired = False
        if phase == 'login' and (self.epoch not in (154, 155) or self.epoch == 155 and not self.cut):
            self.desired = False
            raise ProtocolError('Probe entry budget exhausted')
        super().set_phase(phase, **data)

    def emit(self, kind, **data):
        # Never serialize generic entry, snapshot, protocol identity or error payloads.
        self.serial += 1
        event = {'id': self.serial, 'type': kind, 'epoch': self.epoch, 'bridge_ms': now()}
        fields = {'phase': ('phase', 'retry', 'attempt'), 'gold': ('gold',),
                  'inventory_delta': ('slot', 'item', 'before'),
                  'shop_operation': ('operation',)}.get(kind)
        if fields:
            event.update({key: copy.deepcopy(data[key]) for key in fields if key in data})
            self.write_event('events.ndjson', event)
        return event

    def trace(self, direction, role, opcode, size):
        if direction == 'send' and role == 'zone' and opcode not in (None, 0x64):
            key = str(opcode)
            self.zone_sends[key] = self.zone_sends.get(key, 0) + 1
            counts = self.epoch_sends.setdefault(str(self.epoch), {})
            counts[key] = counts.get(key, 0) + 1
            if opcode == 0x9d:
                self.purchase_sends += 1
                self.send_epochs.append(self.epoch)
        super().trace(direction, role, opcode, size)

    async def buy_ordinary_shop_item(self, obj):
        require(not self.purchase_attempted and self.armed and obj == self.intent,
                'Probe permits only its one explicitly armed purchase invocation')
        self.purchase_attempted = True  # Consumed even if validation/send fails.
        self.checkpoint()  # Persist reservation before any send.
        return await super().buy_ordinary_shop_item(obj)

    def arm(self, intent):
        require(not self.armed and self.intent is None and not self.purchase_attempted
                and self.cut is None and self.purchase_sends == 0,
                'Probe can only arm once before its one purchase')
        require(intent['epoch'] == self.epoch == 154 and intent['expected'] == EXPECTED
                and str(uuid.UUID(intent['request_id'])) == intent['request_id'], 'Exact fresh one-unit intent required')
        self.intent = copy.deepcopy(intent)
        self.arm_context = (self.epoch, self.client, self.world, self.client.zone, self.shop_session)
        self.armed = True

    def abort_owned(self):
        c = self.arm_context
        if c and self.client is c[1] and getattr(self.client, 'zone', None) is c[3]:
            c[3].writer.transport.abort()

    def fail_boundary(self, reason, operation, received):
        self.armed = False
        self.desired = False
        self.boundary_failure = {'reason': reason, 'epoch': self.epoch, 'received_ms': received,
                                 'operation': operation.public(), 'purchase_sends': self.purchase_sends}
        try:
            self.checkpoint()
        finally:
            self.abort_owned()
        raise BoundaryError(reason)

    async def on_packet(self, body, received):
        if body[0] in SAFE_RX:
            self.write_event('packets.ndjson', dict(epoch=self.epoch, received_ms=received, data=body.hex()))
        op = self.shop_purchase_intent
        eligible = (self.armed and self.cut is None and self.intent is not None
                    and self.shop_purchase_current(self.arm_context)
                    and self.shop_purchase_current(self.shop_purchase_context)
                    and isinstance(op, (OrdinaryPurchase,)) and op.public()['status'] == 'pending'
                    and op.public()['request_id'] == self.intent['request_id'])
        before = copy.deepcopy(self.world['inventory']['pocket']) if eligible else None
        try:
            await super().on_packet(body, received)
        except (ValueError, IndexError):
            if eligible:
                self.fail_boundary('Invalid packet before requested purchase boundary', op, received)
            raise
        if not eligible:
            return
        if body[0] in (0xbe, 0x68):
            self.fail_boundary('BE/full68 arrived before requested stack3704-only cut', op, received)
        if body[0] != 0x85:
            if (op.public()['status'] != 'pending'
                    or not self.shop_purchase_current(self.arm_context)
                    or not self.shop_purchase_current(self.shop_purchase_context)):
                self.fail_boundary('Purchase context ended before requested stack3704-only cut', op, received)
            return
        slot, item = inventory_delta(body)
        observed = op.public()
        wanted = copy.deepcopy(before); wanted['12'] = copy.deepcopy(TARGET)
        valid = (self.shop_purchase_intent is op and self.shop_purchase_current(self.arm_context)
                 and self.shop_purchase_current(self.shop_purchase_context)
                 and slot == 12 and item == TARGET
                 and before.get('12') == {**TARGET, 'count': 2}
                 and set(before) == {str(i) for i in range(13)}
                 and self.world['inventory']['pocket'] == wanted
                 and self.world['inventory']['pocket'].get(str(slot)) == item
                 and observed['status'] == 'pending' and observed['inventory_observed']
                 and observed['slot'] == slot and not observed['gold_observed']
                 and not observed['gold_received'] and self.purchase_sends == 1
                 and self.world['player']['gold'] == observed['gold_before'] == 9100)
        if not valid:
            self.fail_boundary('85 is not the isolated applied stack3704-only boundary', op, received)
        self.armed = False
        self.old_model = op
        self.receipt = self.shop_purchase_requests[self.intent['request_id']]
        self.cut = {'epoch': self.epoch, 'received_ms': received, 'opcode': 0x85,
                    'slot': slot, 'item': copy.deepcopy(item), 'operation': observed,
                    'gold': self.world['player']['gold'], 'purchase_sends': self.purchase_sends}
        try:
            if self.output:
                save_json(self.output / 'cut.json', self.cut)
            self.checkpoint()
        except BaseException:
            self.desired = False
            raise
        finally:
            self.abort_owned()
        # Abort alone is insufficient: leave GameClient's buffered receive loop
        # before the subsequent BE frame can enter StandaloneBridge.on_packet.
        raise ConnectionResetError('Controlled cut after applied stack370485 before BE')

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

def read(path):
    sha(path)
    return json.loads(path.read_text())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def hashes():
    # Direct owner imports plus specific transport/reducer and NAV dependencies.
    # Never recurse into historical driver modules or their evidence pins.
    names = {'standalone', 'bridge', 'client', 'settings', 'protocol', 'shop_purchase',
             'shop_purchase_session', 'shop_purchase_profile', 'shop_catalog_session',
             'starter_reward_registry', 'starter_reward_journal', 'map_regions'}
    for node in ast.walk(ast.parse((ROOT/'gateway/standalone.py').read_text())):
        if isinstance(node, ast.ImportFrom) and node.module:
            if (ROOT/'gateway'/f'{node.module}.py').is_file(): names.add(node.module)
    paths = {f'gateway/{n}.py' for n in names}
    paths.update((REPORT, PROOF, OFFLINE, 'gateway/cipher-table.json', 'web/navigation.js',
                  'tests/browser/test_shop90_catalog_current.py',
                  'tests/browser/test_stack_purchase_recovery_live.py',
                  'tests/unit/test_stack_purchase_recovery_live_driver.py',
                  'docs/tasks/T553-stack-purchase-recovery.md',
                  'scripts/check_stack_purchase_recovery_live.sh'))
    return {p: sha(ROOT/p) for p in sorted(paths)}


def offline(s, *, epoch=153, close=152, retry=0):
    expected = dict(epoch=close, complete=True, roles=['login', 'manager', 'zone']) if close is not None else None
    require(s['mode'] == 'standalone' and s['phase'] == 'offline' and s['epoch'] == epoch
            and s['ready'] is False and s['connected'] is False and s['world'] is None
            and s['pending'] is None and s['character_selection'] is None and s['retry'] == retry
            and s['transport']['zone_connections'] == 0 and not s['transport']['handoffs']
            and s['transport']['last_close'] == expected, 'Exact offline owner/normal close required')


def baseline():
    require(sha(ROOT/REPORT) == REPORT_SHA, 'T552-02 actual report changed')
    r, p, terminal = (read(ROOT/n) for n in (REPORT, PROOF, OFFLINE))
    require(r['status'] == 'passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
            and r['normal_close_verified'] is True and r['source_hashes_stable'] is True
            and p['status'] == 'verified_actual_quantity2_purchase_and_budget_withdrawal'
            and p['report_sha256'] == REPORT_SHA and p['terminal_sha256'] == sha(ROOT/OFFLINE), 'Verified current T552-02 required')
    offline(terminal)
    offline(r['terminal_state'])
    states = [v['state'] for v in r['steps'] if v['step'] == 'before_normal_close']
    require(len(states) == 1 and states[0]['epoch'] == 152, 'Latest complete pre-close state required')
    w = {k: copy.deepcopy(states[0]['world'][k]) for k in FIELDS}
    require(w['player']['name'] == '1707120702' and w['player']['type'] == 0
            and w['player']['gold'] == 9100 and w['map'] == '057'
            and set(w['inventory']['pocket']) == {str(i) for i in range(13)}
            and w['inventory']['pocket']['12'] == {**TARGET, 'count': 2}
            and not w['inventory']['equipment'] and set(w['pets']) == {'1:'+str(i) for i in range(6)},
            'Exact ordinary3704 stack/current protected assets required')
    return w


def assets(reference, s, *, recovered=False, new_entry=True):
    epoch = 155 if recovered else 154
    require(s['epoch'] == epoch and s['phase'] == 'online' and s['ready'] is True
            and s['connected'] is True and s['retry'] == int(recovered)
            and s['transport']['zone_connections'] == 1 and not s['transport']['handoffs'],
            'One exact current entry required')
    w = s['world']; a = copy.deepcopy(reference); b = {k: copy.deepcopy(w[k]) for k in FIELDS}
    require(all(w[k] is True for k in FIELDS[-3:]) and not w['pickup_pending']
            and not w['combat']['target'] and s['pending'] is None
            and len(s['latest']) == 1 and s['latest'][0]['slot'] == 0, 'Complete peaceful snapshot required')
    if recovered:
        a['player']['gold'] = 4100
        a['inventory']['pocket']['12'] = copy.deepcopy(TARGET)
    for v in (a, b):
        v['player'].pop('cell')
        if new_entry: v['player'].pop('entity_id')
    require(a == b, 'Protected full inventory/pets/equipment/growth/skills/quests changed')
    for opcode, count in ((0x66, 1), (0x67, 6), (0x68, 1), (0x69, 1)):
        direction = 'send' if opcode == 0x69 else 'receive'
        require(s['packet_counts'].get(f'zone:{direction}:{opcode}') == count, 'Complete fresh66/six67/68/one69 required')
    return {k: copy.deepcopy(w[k]) for k in FIELDS}


def merchant(s, *, near=False):
    rows = [n for n in s['world']['entities'].values() if n.get('kind') == 5 and n.get('resource') == 90]
    require(len(rows) == 1, 'Unique current visible merchant90 required')
    n = rows[0]
    require(type(n['id']) is int and 0 <= n['id'] < 64 and n['key'] == '5:'+str(n['id'])
            and n.get('status') != 1 and len(n['cell']) == 2
            and all(type(v) is int and 0 <= v < 256 for v in n['cell']), 'Invalid current merchant identity')
    if near:
        c = s['world']['map_collision']; m = s['latest'][0]
        require(c['status'] == 'active' and c['epoch'] == s['epoch'] and c['map'] == '057'
                and c['width'] == c['height'] == 256, 'Actual current collision required')
        flags = base64.b64decode(c['flags_b64'], validate=True)
        require(len(flags) == 65536 and s['pending'] is None and m.get('position_valid') is True
                and not m.get('position_requires_resync') and reported_near(m, n['cell'], 16, flags, 256, 256),
                'Actual whole-path near proof required')
    return {k: copy.deepcopy(n[k]) for k in ('key', 'id', 'kind', 'resource', 'cell')}


def catalog(s, request_id):
    n = merchant(s, near=True); f = s['shop_session']; c = f['catalog']
    require(not f['pending'] and not f['uncertain'] and c and c['request_id'] == request_id
            and c['npc'] == n['id'] and c['resource'] == 90 and c['mode'] == 0 and c['tax_ratio'] == 100
            and type(c['revision']) is int and [r['slot'] for r in c['items']] == list(range(len(c['items']))),
            'Fresh owned actual9C required')
    rows = [r for r in c['items'] if r['kind'] == 2 and r['resource'] == 3704]
    require(len(rows) == 1 and type(rows[0]['base_price']) is int and rows[0]['base_price'] == 5000,
            'Actual ordinary3704 price must be5000; no budget change')
    require(s['shop_capabilities']['90']['purchase_profiles']['3704'] ==
            dict(profile_id='ordinary-3704-v1', item=3704, max_count=999, generation='ordinary-zero-v1'),
            'Actual loaded ordinary3704 capability differs')
    return c, rows[0], n


def complete(b):
    return (b.ready and b.phase == 'online' and b.world
            and all(b.world.get(k) is True for k in FIELDS[-3:]))


async def wait_for(b, predicate, timeout=45):
    async def loop():
        while True:
            require(not b.evidence_errors, 'Evidence write failed; stop')
            if b.boundary_failure: raise BoundaryError('Requested cut was not observed')
            if predicate(): return
            if b.phase == 'failed' or (b.runner and b.runner.done()):
                raise RuntimeError('Owned session stopped before expected state')
            await asyncio.sleep(.05)
    await asyncio.wait_for(loop(), timeout)


def verify_recovered(b, reference):
    require(b.cut and b.purchase_sends == 1 and b.send_epochs == [154], 'One actual cut/send required')
    assets(reference, b.state(), recovered=True)
    for op in (b.receipt['result'], b.old_model.public(), b.last_shop_operation, b.world.get('shop_operation')):
        require(op and op['request_id'] == b.intent['request_id'] and op['status'] == 'unconfirmed'
                and op['inventory_observed'] and not op['gold_observed'] and not op['gold_received'],
                'Old receipt/model must stay unconfirmed without backfill')
    require(b.world['shop_operation'].get('prior_session') is True and b.shop_purchase_intent is None,
            'Prior purchase must be inactive')


async def cleanup_owned(b, report, record):
    b.armed = False; b.desired = False
    try: record('before_owned_cleanup')
    except BaseException as e: report.update(status='failed', cleanup_checkpoint_error_type=type(e).__name__)
    client = b.client
    try: await asyncio.wait_for(b.logout(), 10)
    except BaseException as e:
        report.update(status='failed', cleanup_error_type=type(e).__name__)
        # logout may fail before cancelling runner: close/cancel owner anyway.
        if client and getattr(client, 'zone', None): client.zone.writer.transport.abort()
        if b.runner:
            b.runner.cancel(); await asyncio.gather(b.runner, return_exceptions=True)
    finally:
        tasks = list(b.tasks)
        for task in tasks: task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        report['ended_offline'] = b.phase == 'offline' and b.client is None
        report['cleanup_close_verified'] = (report['ended_offline'] and b.runner is None
                                           and bool(b.last_connection_close)
                                           and b.last_connection_close.get('complete') is True)
        report['root_action_required'] = not report['cleanup_close_verified']
        try: record('after_owned_cleanup')
        except BaseException as e: report.update(status='failed', final_checkpoint_error_type=type(e).__name__)

def preflight(a):
    source = hashes()
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    require(re.fullmatch('[0-9a-f]{40}', a.source_commit or '') and a.source_commit == head
            and a.source_digest == digest(source), 'Reviewed current source commit/digest required')
    require(a.exclusive_root_lease, 'Explicit root exclusive lease required')
    require(sha(a.offline_state) == a.offline_state_sha256 == sha(ROOT/OFFLINE), 'Current offline153 SHA required')
    offline(read(a.offline_state))
    require(sha(a.root_lease) == a.root_lease_sha256, 'Root lease SHA differs')
    lease = read(a.root_lease)
    expected = dict(owner='root', status='active', character='1707120702', slot=2,
                    source_commit=head, source_digest=a.source_digest, before_offline_epoch=153,
                    offline_state_sha256=a.offline_state_sha256,
                    account_ref='configured test account (not emitted)', execution_mode='direct-standalone')
    require(all(lease.get(k) == v for k, v in expected.items()) and 'T553' in lease.get('purpose', '')
            and isinstance(lease.get('expected_end'), str) and bool(lease['expected_end']), 'Root lease identity/source differs')
    return source, baseline()


def audit(b):
    require(set(b.epoch_sends) <= {'154', '155'} and b.purchase_sends <= 1
            and b.zone_sends.get('155', 0) <= 1 and b.zone_sends.get('114', 0) <= 12,
            'Lifetime entry/economy/directory/movement budget exceeded')
    for epoch, counts in b.epoch_sends.items():
        allowed = {'105', '114', '155', '157'} if epoch == '154' else {'105'}
        require(set(counts) <= allowed and counts.get('105', 0) <= 1, 'Unexpected zone action or extra69')


async def approach(b, reference, record):
    for index in range(13):
        s = b.state(); assets(reference, s, new_entry=False)
        n = merchant(s)
        try: merchant(s, near=True); return n
        except AssertionError: pass
        require(index < 12, 'Bounded movement budget exhausted')
        pace = navigation(s, n, pacing=True)
        if pace['remaining_ms']: await asyncio.sleep((pace['remaining_ms']+250)/1000)
        s = b.state(); assets(reference, s, new_entry=False); n = merchant(s)
        plan = navigation(s, n)
        previous = copy.deepcopy(s['latest'][0])
        before75 = s['packet_counts'].get('zone:receive:117', 0)
        result = await b.api_post('/api/move', dict(epoch=154, actors=[dict(slot=0,
            generation=previous.get('generation', 0), target=plan['target'])]))
        await wait_for(b, lambda: b.pending is None and b.latest[0].get('request_id') == result['request_id'], 5)
        s = b.state(); m = s['latest'][0]
        require(m['target'] == plan['target'] and m['received_ms'] > previous['received_ms']
                and m.get('position_valid') is True and not m.get('position_requires_resync')
                and s['packet_counts'].get('zone:receive:117', 0) == before75+1,
                'Actual matching new75 required')
        audit(b); record('move_'+str(index+1))


async def execute(a, source, reference):
    output = a.output.resolve()
    require(output.is_relative_to((ROOT/'var').resolve()) and output != (ROOT/'var').resolve(), 'New var child required')
    output.mkdir(parents=True, exist_ok=False)
    report = dict(tool='T553', status='running', actual_game_server=True, synthetic_events=False, real_browser=False,
                  source_commit=a.source_commit, source_digest=a.source_digest, source_sha256_start=source,
                  root_lease_sha256=a.root_lease_sha256, offline_state_sha256=a.offline_state_sha256,
                  before_epoch=153, entry_epoch=154, recovery_epoch=155, final_epoch=156,
                  steps=[], ended_offline=False, normal_close_verified=False, root_action_required=False,
                  limits=['Direct production API/session recovery evidence, not additional normal Chrome UI evidence.',
                          'No SQL or Windows visual verification. StoredGP baseline is T552 actual F8, not a new warehouse read.',
                          'One new3704 quantity1 total5000 intent; no replay, compensation or second purchase.',
                          'Root owns exclusive account/forwards; this script does not inspect other processes.'])
    b = None; owned = False; stage = 'construct_owned_probe'
    def checkpoint():
        if b:
            report.update(purchase_sends=b.purchase_sends, purchase_attempted=b.purchase_attempted,
                          send_epochs=b.send_epochs, zone_sends=b.zone_sends, epoch_sends=b.epoch_sends,
                          cut=b.cut, boundary_failure=b.boundary_failure,
                          old_receipt=copy.deepcopy(b.receipt), evidence_errors=b.evidence_errors)
        save_json(output/'report.json', report)
    def record(step):
        report['steps'].append(dict(step=step, state=copy.deepcopy(b.state())))
        checkpoint()
    checkpoint()
    try:
        # First constructor is EXECUTE only: production runtime journals/cache apply.
        b = Probe(output, checkpoint)
        offline(b.state(), close=None)
        stage = 'login_and_select'; owned = True
        await b.login(select_character=True)
        await wait_for(b, lambda: b.phase == 'selecting' and b.character_selection)
        choice = b.character_selection
        require(b.epoch == 154 and b.retry == 0, 'Only initial154 may select')
        rows = [r for r in choice['characters'] if r['slot'] == 2]
        require(len(rows) == 1 and rows[0]['name'] == '1707120702' and rows[0]['type'] == 0, 'Exact selected identity required')
        report['selection'] = dict(epoch=154, slot=2, name='1707120702', type=0)
        await b.select_character(dict(epoch=154, selection_id=choice['selection_id'], slot=2, name='1707120702'))
        await wait_for(b, lambda: complete(b))
        reference = assets(reference, b.state()); audit(b); record('initial_complete_entry')
        stage = 'approach_current_merchant'
        await wait_for(b, lambda: any(n.get('kind') == 5 and n.get('resource') == 90 for n in b.world['entities'].values()))
        n = await approach(b, reference, record)
        stage = 'current_directory'
        opening = str(uuid.uuid4())
        report['catalog_intent'] = dict(epoch=154, request_id=opening, npc_key=n['key'], expected_resource=90)
        checkpoint()
        await b.api_post('/api/shop/open', report['catalog_intent'])
        await wait_for(b, lambda: b.shop_session.catalog is not None, 5)
        assets(reference, b.state(), new_entry=False)
        c, row, n = catalog(b.state(), opening)
        report['catalog'] = copy.deepcopy(c); report['actual_row'] = copy.deepcopy(row)
        intent = dict(epoch=154, request_id=str(uuid.uuid4()), npc_key=n['key'], expected_resource=90,
                      revision=c['revision'], slot=row['slot'], expected=copy.deepcopy(EXPECTED))
        require(intent['request_id'] != opening, 'Fresh economic UUID required')
        require(hashes() == source, 'Sources changed before one purchase')
        report['intent'] = intent
        stage = 'one_purchase_and_actual85_cut'
        b.arm(intent); checkpoint()
        try: report['purchase_response'] = await b.api_post('/api/shop/buy', intent)
        except ValueError:
            if b.cut is None: raise
            report['purchase_response'] = {'session_changed_after_actual_cut': True}
        checkpoint()
        await wait_for(b, lambda: b.cut is not None and b.epoch == 155 and complete(b))
        stage = 'verify_recovered_assets_and_old_receipt'
        verify_recovered(b, reference); audit(b); record('automatic_recovery')
        counts = copy.deepcopy(b.zone_sends)
        await asyncio.sleep(3.2)
        verify_recovered(b, reference); audit(b)
        require(b.zone_sends == counts and b.zone_sends.get('157') == 1
                and b.epoch_sends.get('154', {}).get('105') == 1
                and b.epoch_sends.get('155') == {'105': 1}, 'No9D replay across observation window')
        report['no_replay_observation_seconds'] = 3.2
        record('before_normal_close')
        report['status'] = 'passed'
    except BaseException as e:
        report.update(status='failed', failed_stage=stage, error_type=type(e).__name__)
        if isinstance(e, (AssertionError, BoundaryError)): report['error'] = str(e)
    finally:
        # Cleanup precedes source hashing/report work and cannot be skipped by it.
        if b and owned: await cleanup_owned(b, report, record)
        if b:
            report['terminal_state'] = copy.deepcopy(b.state())
            if report['status'] == 'passed':
                try:
                    offline(b.state(), epoch=156, close=155, retry=1)
                    report['normal_close_verified'] = True
                except AssertionError:
                    report.update(status='failed', root_action_required=True)
        try:
            report['source_sha256_end'] = hashes()
            report['source_hashes_stable'] = report['source_sha256_end'] == source
            if not report['source_hashes_stable']: report['status'] = 'failed'
        except BaseException as e:
            report.update(status='failed', source_hashes_stable=False, final_hash_error_type=type(e).__name__)
        if not report['ended_offline'] or b and b.evidence_errors: report['status'] = 'failed'
        checkpoint()
    print(json.dumps({k: report.get(k) for k in ('status', 'purchase_sends', 'ended_offline', 'normal_close_verified', 'root_action_required')}))
    return 0 if report['status'] == 'passed' else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--print-source-digest', action='store_true')
    mode.add_argument('--preflight-only', action='store_true')
    mode.add_argument('--execute-one-stack-purchase-recovery', action='store_true')
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--source-commit')
    parser.add_argument('--source-digest')
    parser.add_argument('--offline-state', type=Path, default=ROOT/OFFLINE)
    parser.add_argument('--offline-state-sha256')
    parser.add_argument('--root-lease', type=Path)
    parser.add_argument('--root-lease-sha256')
    parser.add_argument('--output', type=Path)
    a = parser.parse_args(argv)
    if a.print_source_digest:
        print(digest(hashes())); return 0
    require(a.root_lease is not None, 'Root lease path required')
    source, reference = preflight(a)
    if a.preflight_only:
        print(json.dumps(dict(status='offline_preflight_passed', source_commit=a.source_commit,
                              source_digest=digest(source), source_file_count=len(source))))
        return 0
    require(a.output is not None, 'New output directory required for execution')
    return asyncio.run(execute(a, source, reference))


if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as error:
        # Never expose raw transport/config exceptions or secrets.
        print(json.dumps(dict(status='failed', error_type=type(error).__name__)))
        sys.exit(1)
