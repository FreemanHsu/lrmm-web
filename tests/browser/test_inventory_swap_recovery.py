"""T636 root-only production api_post swap with source85 cut and read-only Chrome.

Import/tests are offline. One83; no synthetic live packets or public fault API.
"""
import argparse
import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import sys
import time
import uuid
from urllib.parse import urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_inventory_swap_live as live
import test_inventory_transfer_recovery as old
import transfer_history_view as view

ROOT, require, sha, digest, read = live.ROOT, live.require, live.sha, live.digest, live.read
t = live.t
LOGIN, SELECT, TRANSFER, LOGOUT = live.LOGIN, live.SELECT, live.TRANSFER, live.LOGOUT
INPUTS = live.INPUTS
REPORT_SHA = 'e249014046c1db7d0b38dc01e17ea21c678a5c4f68f91821d7a55e623b435090'
BASE_COMMIT = '57aaeb1ad337da8a682ccd6f1f218af8de6145a0'


def hashes():
    result = live.hashes()
    for name in ('tests/browser/test_inventory_transfer_recovery.py', 'tests/browser/transfer_history_view.py',
                 'tests/browser/test_inventory_swap_recovery.py', 'tests/unit/test_inventory_swap_recovery_driver.py',
                 'docs/tasks/T636-inventory-swap-recovery.md'):
        result[name] = sha(ROOT/name)
    return result


def baseline_reference(r, terminal, proof, *, report_sha, terminal_sha, source_commit):
    require(report_sha == REPORT_SHA and source_commit == BASE_COMMIT, 'Exact accepted T634 actual01 required')
    require(r.get('tool') == 'T634' and r.get('status') == 'passed' and r.get('source_commit') == source_commit
        and r.get('actual_game_server') is True and r.get('real_browser') is True and r.get('synthetic_events') is False
        and r.get('root_action_required') is False and r.get('errors') == []
        and all(r.get(k) is True for k in ('source_hashes_stable','protected_assets_verified',
            'swap_roundtrip_confirmed','recovery_verified','ended_offline','normal_close_verified')),
        'Accepted real complete T634 lifecycle required')
    require(proof.get('status') == 'verified_actual_swap_roundtrip_and_recovery'
        and proof.get('report_sha256') == report_sha and proof.get('terminal_sha256') == terminal_sha
        and proof.get('source_commit') == source_commit and proof.get('actual_swaps') == 2
        and proof.get('actual85') == 4 and proof.get('source_files_verified') == len(r['source_sha256'])
        and all(proof.get(k) is True for k in ('first_swap_restored_by_new68','final_inventory_equals_original',
            'full_other_assets_verified','normal_close')), 'SHA-bound independent root proof required')
    require({k:v for k,v in terminal.items() if k != 'bridge_ms'} ==
        {k:v for k,v in r['terminal_state'].items() if k != 'bridge_ms'}, 'Historical terminal mismatch')
    t.offline(terminal,249,attempt=248,zones=1,retry=1)
    require(r['close_identity'] == dict(attempt=248,public=248,zones=1,retry=1)
        and proof.get('offline_epoch') == 249 and proof.get('retry') == 1
        and [x['path'] for x in r['requests']] == [LOGIN,SELECT,TRANSFER,live.RESYNC,TRANSFER,LOGOUT],
        'Exact historical two swaps/recovery/close required')
    def step(label):
        rows = [x['state'] for x in r['steps'] if x['step'] == label]
        require(len(rows) == 1, 'Unique actual baseline required'); return rows[0]
    s = step('before_normal_close'); w = s['world']
    require(s['epoch'] == 248 and s['retry'] == 1 and s['phase'] == 'online' and s['ready'] is True
        and s['connected'] is True and s['pending'] is None and w['player']['name'] == '1707120702'
        and w['player']['type'] == 0 and w['player']['gold'] == proof['gold'] == 1719915
        and w['player']['cell'] == proof['final_position'] == [136,79] and w['quests'] == {'1':2,'2':2}
        and set(w['inventory']['pocket']) == {str(i) for i in range(12)} and not w['inventory']['equipment']
        and set(w['pets']) == {'1:'+str(i) for i in range(6)}, 'Full actual final character/assets required')
    reference = {k:deepcopy(w[k]) for k in t.FIELDS}; live.assets(reference,s)
    require(w['inventory']['pocket']['3']['item'] == 5904
        and w['inventory'] == step('before_swap1')['world']['inventory'], 'Actual final original layout required')
    for n in (1,2):
        before,after = step('before_swap'+str(n)),step('swap'+str(n)+'_confirmed')
        body = [x['body'] for x in r['requests'] if x['path'] == TRANSFER][n-1]
        live.swap_events(before,after,body,r['events'])
    for key,pet in w['pets'].items(): t.validate_pet(key,pet)
    return reference,dict(report_sha256=report_sha,terminal_sha256=terminal_sha,source_commit=source_commit,
        baseline_state_sha256=digest(s),terminal_epoch=249,terminal_retry=1)


def frozen_inputs(a, source):
    require(t.head() == a.source_commit and hashes() == source, 'Frozen source changed')
    for name in (*INPUTS,'root_lease'):
        require(sha(Path(getattr(a,name)).resolve()) == getattr(a,name+'_sha256'), 'Frozen input changed: '+name)


def preflight(a):
    source = hashes(); current = t.head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and current == a.source_commit
        == a.loaded_gateway_commit and digest(source) == a.source_digest, 'Exact frozen loaded source required')
    frozen_inputs(a,source)
    r,terminal,proof = (read(Path(getattr(a,n)).resolve()) for n in INPUTS[:3])
    reference,history = baseline_reference(r,terminal,proof,report_sha=a.baseline_report_sha256,
        terminal_sha=a.baseline_terminal_sha256,source_commit=a.baseline_source_commit)
    require(type(a.before_epoch) is int and a.before_epoch == 249 and type(a.probe_pid) is int
        and a.probe_pid > 1 and a.exclusive_root_lease, 'Root exclusive fresh249/PID required')
    t.offline(read(Path(a.offline_state).resolve()),249)
    expected = dict(owner='root',status='active',character='1707120702',slot=2,
        source_commit=current,loaded_gateway_commit=current,probe_pid=a.probe_pid,before_offline_epoch=249,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
        baseline_source_commit=a.baseline_source_commit)
    expected.update({n+'_sha256':getattr(a,n+'_sha256') for n in INPUTS[:3]})
    lease = read(Path(a.root_lease).resolve())
    require(all(lease.get(k) == v for k,v in expected.items()) and 'T636' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']), 'Exact current root lease required')
    a.historical_baseline = history
    return source,reference


class Budget:
    def __init__(self): self.counts = {}; self.poisoned = False
    def claim(self,path,body,expected):
        try:
            require(path in (LOGIN,SELECT,TRANSFER,LOGOUT) and digest(body) == digest(expected)
                and not self.counts.get(LOGOUT), 'Unarmed or changed API call')
            if path == LOGOUT: require(self.counts.get(LOGIN) == 1, 'Only owned login closes')
            else:
                require(not self.poisoned, 'Unknown outcome; cleanup only')
                require(self.counts == {LOGIN:{},SELECT:{LOGIN:1},TRANSFER:{LOGIN:1,SELECT:1}}[path],
                    'Exactly one login/select/transfer; no manual recovery/replay')
            self.counts[path] = 1
        except Exception: self.poisoned = True; raise


class Probe(old.Probe):
    """Reuse T118 ownership and abort; production packet processing is unchanged."""
    def __init__(self,output=None,checkpoint=None):
        self.audit_events = []; self.raw = []; self.plan = None; self.check_frozen = lambda: None
        super().__init__(output,checkpoint)
    def emit(self,kind,**data):
        # Actual public event data/epoch, no authentication frames or generic logs.
        self.serial += 1
        e = dict(id=self.serial,type=kind,epoch=self.epoch,bridge_ms=old.now(),**deepcopy(data))
        self.events.append(e); self.events = self.events[-2000:]
        self.audit_events.append(e)
        require(len(self.audit_events) <= 16000,'Finite event budget exceeded')
        if getattr(self,'output',None):
            with (self.output/'events.ndjson').open('a') as f: f.write(json.dumps(e)+'\n')
        for q in list(self.listeners):
            if q.full():
                self.listeners.discard(q)
                while not q.empty(): q.get_nowait()
                q.put_nowait(None)
            else: q.put_nowait(e)
        if kind == 'inventory_operation' and getattr(self,'cut',None) and data['operation']['request_id'] == self.intent['request_id']:
            require(data['operation']['status'] in ('unconfirmed','conflict')
                and self.bound_operation._state == data['operation']['status'], 'Old receipt cannot become confirmed')
            self.prior_intent_evidence = dict(operation=deepcopy(data['operation']),source_observed=True,
                target_observed=False,original_epoch=self.cut['epoch'],prior_session=True)
        return e
    def raw_record(self,direction,body,received=None):
        row = dict(epoch=self.epoch,direction=direction,opcode=body[0],data=body.hex(),received_ms=received)
        self.raw.append(row)
        if self.output:
            with (self.output/'raw-packets.ndjson').open('a') as f: f.write(json.dumps(row)+'\n')
    def arm(self,intent):
        require(self.intent is None and not self.transfer_attempted and self.transfer_sends == 0, 'Only one armed swap')
        s = deepcopy(self.state())
        expected = live.expected_post(TRANSFER,s,s['epoch'],intent,plan=s)
        require(digest(intent) == digest(expected) and s['world']['inventory']['pocket']['3']['item'] == 5904
            and s['world']['inventory_operation'] is None and s['world']['inventory_previous'] is None,
            'Only exact fresh original3/4 seven-field swap')
        self.check_frozen(); self.intent = deepcopy(intent); self.plan = s
        self.arm_context = (self.epoch,self.client,self.world,self.client.zone); self.armed = True
    async def transfer_inventory(self,obj):
        require(self.current() and self.plan is not None, 'Current owned preimage required')
        expected = live.expected_post(TRANSFER,self.state(),self.epoch,obj,plan=self.plan)
        require(digest(obj) == digest(expected), 'Exact request required'); self.check_frozen()
        return await super().transfer_inventory(obj)
    async def submit_economic(self,operation,payload):
        require(self.armed and self.current() and self.bound_operation is None
            and isinstance(operation,old.InventoryTransfer) and operation.public()['mode'] == 'swap'
            and operation.request_id == self.intent['request_id'] and payload == bytes.fromhex('830003040100'),
            'Only one production ordinary single swap')
        self.bound_operation = operation
        # Capture the exact production payload only when trace proves its real write.
        self.pending_payload = bytes(payload)
        return await old.StandaloneBridge.submit_economic(self,operation,payload)
    def trace(self,direction,role,opcode,size):
        super().trace(direction,role,opcode,size)
        if direction == 'send' and role == 'zone' and opcode == 0x83:
            self.raw_record('send',self.pending_payload)
    async def on_packet(self,body,received):
        if body[0] in (0x66,0x67,0x68,0x43,0x85): self.raw_record('receive',body,received)
        watching = self.armed; op = self.bound_operation
        if watching:
            if (not self.current() or op is None or self.inventory_intent is not op
                or self.inventory_requests.get(self.intent['request_id'],{}).get('status') != 'pending'):
                self.fail_boundary('Changed context/nonpending operation before cut',received)
            before = deepcopy(self.world['inventory']['pocket'])
        try: await old.StandaloneBridge.on_packet(self,body,received)
        except (ValueError,IndexError):
            if watching: self.fail_boundary('Malformed packet before cut',received)
            raise
        if not watching: return
        receipt = self.inventory_requests.get(op.request_id,{})
        if body[0] == 0x68 or not self.current() or self.inventory_intent is not op or receipt.get('status') != 'pending':
            self.fail_boundary('Full68/changed context/ended operation is not source85 cut',received)
        if body[0] != 0x85: return
        slot,row = old.inventory_delta(body)
        wanted = live.swap_inventory(self.plan['world']['inventory'])['pocket']['3']
        if not (slot == 3 and row == wanted and before == self.plan['world']['inventory']['pocket']
            and self.world['inventory']['pocket'] == dict(before,**{'3':wanted})
            and op._observed == {3} and op._changed == {'3'} and op._state is None
            and getattr(op,'_gateway_write_gate_passed',False) is True
            and self.transfer_sends == 1 and self.send_epochs == [self.epoch]):
            self.fail_boundary('85 is not applied source3-only5904-to5905 after write gate',received)
        try: live.assets({k:deepcopy(self.plan['world'][k]) for k in t.FIELDS},self.state(),stage='pending')
        except AssertionError: self.fail_boundary('Protected assets drift at source85',received)
        self.armed = False
        self.cut = dict(epoch=self.epoch,received_ms=received,opcode=0x85,slot=3,before=before['3'],
            item=deepcopy(row),target=deepcopy(self.world['inventory']['pocket']['4']),
            source_observed=True,target_observed=False,operation=deepcopy(receipt),transfer_sends=1,
            write_gate_passed=True,state=deepcopy(self.state()))
        try:
            if self.output: old.save_json(self.output/'cut.json',self.cut)
            self.checkpoint()
        finally: self.abort_owned()
        raise ConnectionResetError('Controlled cut after applied source85 before target85')


def verify_recovered(b,reference):
    require(b.cut and b.prior_intent_evidence and b.epoch > b.cut['epoch'], 'Actual cut and recovery required')
    require(old.complete(b) and b.client is not None and b.pending is None, 'Complete owned recovered state required')
    s = deepcopy(b.state()); expected = deepcopy(reference); expected['inventory'] = live.swap_inventory(reference['inventory'])
    live.assets(expected,s,cross_entry=True)
    h = s['world']['inventory_previous']; archived = b.prior_intent_evidence
    require(h == {k:deepcopy(archived[k]) for k in ('original_epoch','prior_session','operation')}
        and h['original_epoch'] == b.intent['epoch'] and h['operation']['request_id'] == b.intent['request_id']
        and h['operation']['status'] in ('unconfirmed','conflict') and h['operation']['mode'] == 'swap'
        and b.bound_operation._state == h['operation']['status'] and b.bound_operation._observed == {3}
        and b.bound_operation._changed == {'3'} and b.inventory_intent is None
        and s['world']['inventory_operation'] is None and b.intent['request_id'] not in b.inventory_requests
        and b.transfer_sends == 1 and b.send_epochs == [b.cut['epoch']], 'Immutable partial history; no ACK backfill/replay')
    return s


def audit_entry(b):
    holder = type('Audit',(),{'session_swaps':0})()
    live.Run.audit(holder,b.state())
    return t.entry_events(b.state(),b.audit_events)


async def history_view(b,reference,out):
    """T128 GET-only ephemeral loopback observer; no browser game commands."""
    surface = view._ReadOnlyHTTP(b)
    result = dict(real_browser=False,browser_read_only=True,steps=[],static_sha256={})
    browser = context = pw = None; errors = []; denied = []
    try:
        initial = verify_recovered(b,reference); origin = await surface.start()
        result['loopback_port'] = surface.port
        from playwright.async_api import async_playwright
        pw = await async_playwright().start()
        browser = await pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME',
            '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True,
            args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        context = await browser.new_context(viewport={'width':1440,'height':1100},service_workers='block',accept_downloads=False)
        async def route(r):
            u = urlsplit(r.request.url); p = u.path; static = view._static_file(p)
            if r.request.method != 'GET' or u.scheme+'://'+u.netloc != origin or u.query or u.fragment or not (
                p in ('/api/state','/api/events','/favicon.ico') or static):
                denied.append('request'); await r.abort(); return
            if static:
                name = str(static.relative_to(ROOT/'web')); value = sha(static)
                require(result['static_sha256'].setdefault(name,value) == value,'Static changed')
            await r.continue_()
        async def websocket(ws): denied.append('websocket'); await ws.close()
        await context.route('**/*',route); await context.route_web_socket('**/*',websocket)
        page = await context.new_page(); page.set_default_timeout(15000)
        page.on('pageerror',lambda e:errors.append(type(e).__name__))
        page.on('response',lambda r:errors.append('HTTP'+str(r.status)) if r.status >= 400 else None)
        result.update(real_browser=True,browser_version=browser.version)
        await page.goto(origin+'/',wait_until='load')
        for label in ('initial','refresh','reload'):
            if label == 'reload': await page.reload(wait_until='load')
            await page.wait_for_function('!!window.worldPreview && !!window.inventoryTransferUI')
            await page.evaluate('worldPreview.live.refresh()')
            await page.wait_for_function('worldPreview.live.ready && inventoryTransferUI.ready()')
            row = await page.evaluate("""() => { const u=inventoryTransferUI,w=worldPreview;
              return {epoch:w.live.epoch,history:u.previous,world_history:w.liveWorld.inventory_previous,
                inventory:w.liveWorld.inventory,pocket:u.pocket,operation:u.operation,flight:u.flight,
                source:u.source,target:u.target,choice:u.choice,status:document.getElementById('inventory-transfer-status').textContent,
                disabled:document.getElementById('inventory-transfer-confirm').disabled}; }""")
            current = verify_recovered(b,reference)
            require(current['epoch'] == initial['epoch'] == row['epoch']
                and row['history'] == row['world_history'] == current['world']['inventory_previous']
                and row['inventory'] == current['world']['inventory'] and row['pocket'] == row['inventory']['pocket']
                and all(row[k] is None for k in ('operation','flight','source','target','choice')) and row['disabled']
                and view.HISTORY_TEXT in row['status'] and '不会自动重发，也不表示操作成功' in row['status'],
                'Real UI must show old unknown and current full swapped inventory')
            if await page.locator('#bag-panel').is_hidden(): await page.locator('[data-panel-target="bag-panel"]').click()
            await page.locator('#inventory-transfer-panel').screenshot(path=str(out/('history-'+label+'.png')))
            result['steps'].append(dict(step=label,**row))
        require(not errors and not denied and not surface.audit['posts'] and not surface.audit['denied']
            and not surface.audit['errors'],'Read-only Chrome errors/writes')
        result['status'] = 'passed'
    finally:
        if context: await context.close()
        if browser: await browser.close()
        if pw: await pw.stop()
        await surface.close()
        result.update(http_audit=deepcopy(surface.audit),errors=errors,denied=denied,
            cleanup_complete=not surface.tasks and not surface.writers and not surface.queues)
        old.save_json(out/'history-view.json',result)
    require(result['cleanup_complete'],'Read-only observer cleanup incomplete')
    return result


async def execute(a,source,reference,out):
    report = dict(tool='T636',status='running',actual_game_server=True,synthetic_events=False,
        normal_ui_initiated=False,initiation='production api_post in owned Probe; normal UI covered by T634',
        real_browser=False,source_commit=a.source_commit,source_digest=digest(source),source_sha256=source,
        probe_pid=os.getpid(),historical_baseline=a.historical_baseline,requests=[],steps=[],authentication_boundaries=[],
        ended_offline=False,normal_close_verified=False,root_action_required=False,selected_sql_save_verified=False,
        input_bindings={n:getattr(a,n+'_sha256') for n in (*INPUTS,'root_lease')},
        limits=['One83/source85 cut/automatic recovery; no replay or automatic swap back.',
                'Current assets and prior unknown receipt are separate; no serial SQL or final save claim.'])
    b = None; budget = Budget(); end = time.monotonic()+210; extra_used = False
    def save():
        if b: report.update(cut=b.cut,boundary_failure=b.boundary_failure,prior_intent_evidence=b.prior_intent_evidence,
            transfer_sends=b.transfer_sends,send_epochs=b.send_epochs,zone_sends=b.zone_sends,events=b.audit_events)
        report['budget'] = dict(counts=budget.counts,poisoned=budget.poisoned)
        old.save_json(out/'report.json',report)
    def record(label): report['steps'].append(dict(step=label,state=deepcopy(b.state()))); save()
    async def post(path,body,expected):
        if path != LOGOUT: frozen_inputs(a,source)
        budget.claim(path,body,expected)
        report['requests'].append(dict(path=path,body=deepcopy(body),dispatch_may_have_executed=True)); save()
        return await b.api_post(path,body)
    async def auth(start_epoch,start_retry,goal,origin=None):
        nonlocal extra_used
        closes = {}; boundary = dict(start_epoch=start_epoch,start_retry=start_retry,goal=goal,snapshots=[])
        report['authentication_boundaries'].append(boundary)
        await asyncio.sleep(0)
        until = min(end,time.monotonic()+55)
        while time.monotonic() < until:
            require(not b.boundary_failure,'Cut boundary failed')
            s = deepcopy(b.state())
            proof = t.auth_progress(s,b.audit_events,closes,start_epoch=start_epoch,start_retry=start_retry,
                origin_close=origin,extra_available=not extra_used,goal=goal,expected_map='017')
            snap = {k:s[k] for k in ('epoch','retry','phase','ready','connected','transport','packet_counts')}
            if not boundary['snapshots'] or boundary['snapshots'][-1] != snap: boundary['snapshots'].append(snap)
            save()
            if proof['accepted']:
                boundary.update(proof); extra_used |= proof['extra_used']; return s
            await asyncio.sleep(.025)
        raise AssertionError('Bounded authentication timeout')
    try:
        require(os.getpid() == a.probe_pid,'Lease must bind current exec PID')
        b = Probe(out,save); b.check_frozen = lambda:frozen_inputs(a,source)
        t.offline(b.state(),249); record('independent_actual_fresh249')
        await post(LOGIN,dict(select_character=True),dict(select_character=True))
        s = await auth(250,0,'selecting'); record('actual_roster')
        body = t.expected_post(SELECT,s,s['epoch'],{},level=reference['player']['level'])
        await post(SELECT,body,body)
        until = min(end,time.monotonic()+45)
        while not old.complete(b):
            require(time.monotonic()<until and b.epoch == s['epoch'] and b.retry == s['retry'],'Initial complete entry failed')
            await asyncio.sleep(.025)
        current = deepcopy(b.state()); live.assets(reference,current,cross_entry=True)
        report['initial_entry'] = audit_entry(b)
        require(current['world']['inventory_operation'] is None and current['world']['inventory_previous'] is None,'Fresh receipts absent')
        reference = {k:deepcopy(current['world'][k]) for k in t.FIELDS}
        report['t634_final_layout_saved_by_new_entry'] = True; record('before_swap')
        body = live.expected_post(TRANSFER,current,b.epoch,dict(request_id=str(uuid.uuid4())),plan=current)
        b.arm(body)
        try: report['transfer_response'] = await post(TRANSFER,body,body)
        except ValueError:
            require(b.cut is not None,'Swap rejected without actual cut'); report['transfer_response'] = dict(session_changed_after_cut=True)
        until = min(end,time.monotonic()+5)
        while not b.cut:
            require(not b.boundary_failure and b.epoch == body['epoch'] and time.monotonic()<until,'Missing exact source85 cut')
            await asyncio.sleep(.01)
        origin = dict(epoch=body['epoch'],complete=True,roles=['login','manager','zone'])
        await auth(body['epoch']+1,current['retry']+1,'online',origin)
        verify_recovered(b,reference); report['recovered_entry'] = audit_entry(b)
        record('automatic_recovery_current_assets_and_prior_history')
        report.update(recovery_verified=True,protected_assets_verified=True,old_receipt_not_upgraded=True)
        report['recovery_ui'] = await asyncio.wait_for(history_view(b,reference,out),65)
        report['real_browser'] = report['recovery_ui']['real_browser']; verify_recovered(b,reference)
        frozen_inputs(a,source); record('before_normal_close')
        identity = dict(attempt=b.epoch,public=b.epoch,zones=1,retry=b.retry); report['close_identity'] = identity
        await post(LOGOUT,{},{}); t.offline(b.state(),identity['public']+1,attempt=identity['attempt'],zones=1,retry=identity['retry'])
        report.update(ended_offline=True,normal_close_verified=True,terminal_state=deepcopy(b.state()))
        require(budget.counts == {LOGIN:1,SELECT:1,TRANSFER:1,LOGOUT:1} and not budget.poisoned
            and b.transfer_sends == 1 and set(b.zone_sends) <= {'105','131'},'Exact one swap lifecycle required')
        frozen_inputs(a,source); report.update(status='passed',source_hashes_stable=True)
    except BaseException as error:
        budget.poisoned = True
        report.update(status='failed',error=dict(type=type(error).__name__,
            message=str(error) if isinstance(error,AssertionError) else 'Transport/browser failure; inspect safe evidence'))
    finally:
        if b and not report['ended_offline']:
            b.armed = False; b.desired = False
            try:
                record('before_owned_cleanup')
                if not budget.counts.get(LOGOUT) and budget.counts.get(LOGIN): await asyncio.wait_for(post(LOGOUT,{},{}),10)
                report['ended_offline'] = b.phase == 'offline' and b.client is None
                report['terminal_state'] = deepcopy(b.state())
            except BaseException as error:
                report.update(cleanup_error=type(error).__name__,root_action_required=True)
        if b:
            tasks = list(b.tasks)
            for task in tasks: task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
        try: frozen_inputs(a,source)
        except Exception: report.update(status='failed',source_hashes_stable=False)
        if not report['ended_offline']: report.update(status='failed',root_action_required=True)
        report['unresolved_result'] = bool(b and b.transfer_sends and not report.get('recovery_verified'))
        if report['unresolved_result']: report['root_action_required'] = True
        report['raw_packets_sha256'] = sha(out/'raw-packets.ndjson') if (out/'raw-packets.ndjson').exists() else None
        save()
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('print-source-digest','preflight-only','execute-inventory-swap-recovery','exclusive-root-lease'):
        p.add_argument('--'+name,action='store_true')
    names = ('source_commit','source_digest','loaded_gateway_commit','baseline_source_commit',*INPUTS,
        *(n+'_sha256' for n in INPUTS),'root_lease','root_lease_sha256')
    for name in (*names,'output'): p.add_argument('--'+name.replace('_','-'))
    p.add_argument('--before-epoch',type=int); p.add_argument('--probe-pid',type=int); a = p.parse_args(argv)
    if a.print_source_digest: print(digest(hashes())); return 0
    require(all(getattr(a,n) is not None for n in (*names,'before_epoch','probe_pid')),'Complete root attestations required')
    source,reference = preflight(a)
    if a.preflight_only: print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source)))); return 0
    require(a.execute_inventory_swap_recovery and a.output,'Explicit execution and output required')
    out = (ROOT/a.output).resolve()
    require(out.is_relative_to((ROOT/'var').resolve()) and out != (ROOT/'var').resolve()
        and out.relative_to((ROOT/'var').resolve()).parts[0].startswith('t636-') and not out.exists(),'Fresh var/t636-* output required')
    out.mkdir(parents=True,exist_ok=False)
    report = asyncio.run(execute(a,source,reference,out))
    print(json.dumps({k:report.get(k) for k in ('status','transfer_sends','ended_offline','root_action_required')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__': raise SystemExit(main())

