"""T644 one production9F, applied BE-only cut, automatic recovery and GET-only UI.
Import/help/digest are offline. Root alone executes; never retries or compensates.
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
import test_pet_revive_payment_live as live
import test_inventory_transfer_recovery as old
import transfer_history_view as view

ROOT, require, sha, digest, read = live.ROOT, live.require, live.sha, live.digest, live.read
import test_inventory_swap_recovery as swap
t = swap.t
LOGIN, SELECT, OPEN, PAY, LOGOUT = live.LOGIN, live.SELECT, live.OPEN, live.PAY, live.LOGOUT
INPUTS = ('offline_state',)
BASE_COMMIT = 'a1829e47eca65490ea322bed7124f133f6539ef6'
REPORT = 'docs/evidence/t641-paid-revive-actual01/report.json'
PROOF = 'docs/evidence/t641-root-verification-01.json'
TERMINAL = 'docs/evidence/t641-offline-final-state-01.json'
SAVE_PROOF = 'docs/evidence/t643-root-verification-01.json'
PINS = {
 REPORT:'1c239cac5d4f6fcc3db68143392f592877cc38b1996bb7ea34cdc811db07c01f',
 PROOF:'7bfc6f2a1fe065a366251c87ed21f0283d5001cfdaab43c8e534e8067f62524f',
 TERMINAL:'f547261ccbb6bc17e944982e90fa47039ffcb2405bdcda5ba1c609c2ecc8511d',
 SAVE_PROOF:'02116c9027de5b6c735813305d39055f56b727509ea9d113b25a8a79b2ec9cbc'}


def hashes():
    result = live.hashes()
    for name in (*PINS, 'tools/run_pet_revive_payment_recovery.py',
                 'tests/unit/test_pet_revive_payment_recovery_driver.py', 'docs/tasks/T644-paid-revive-recovery.md'):
        result[name] = sha(ROOT/name)
    return dict(sorted(result.items()))


def historical():
    require(all(sha(ROOT/p) == h for p,h in PINS.items()), 'Pinned T641/T643 evidence changed')
    r,p,terminal,saved = (read(ROOT/n) for n in (REPORT,PROOF,TERMINAL,SAVE_PROOF))
    require(r['status'] == 'passed' and r['actual_game_server'] is True and r['real_browser'] is True
        and r['synthetic_events'] is False and r['errors'] == [] and r['source_commit'] == BASE_COMMIT
        and p['report_sha256'] == PINS[REPORT] and p['terminal_sha256'] == PINS[TERMINAL]
        and p['source_commit'] == BASE_COMMIT and p['source_digest'] == r['source_digest']
        and all(p[k] is True for k in ('paid_revive_confirmed','authoritative_BE_then_A4_verified',
            'recovered_new_entry_verified','normal_offline_verified','complete_protected_assets_verified',
            'complete_final_public_snapshot_verified','no_unresolved_economic_result')),
        'Accepted actual T641 and independent full-asset proof required')
    require(saved['status'] == 'verified_selected_paid_revive_saved_fields'
        and saved['live_report_sha256'] == PINS[REPORT] and saved['live_source_commit'] == BASE_COMMIT
        and saved['console_logged_out'] is True and saved['six_pets_selected_fields_match'] is True
        and saved['gold'] == 1718891 and saved['offline_epoch'] == 264, 'Accepted selected save proof required')
    require({k:v for k,v in terminal.items() if k != 'bridge_ms'} ==
        {k:v for k,v in r['terminal_state'].items() if k != 'bridge_ms'}, 'Historical terminal mismatch')
    live.offline(terminal,264,attempt=263,zones=1,retry=1)
    rows = [x['state'] for x in r['steps'] if x['step'] == 'before_normal_close']
    require(len(rows) == 1, 'Unique accepted final state required')
    s=rows[0]; w=s['world']; reference={k:deepcopy(w[k]) for k in live.FIELDS}
    require(s['epoch'] == 263 and w['player']['gold'] == 1718891 and w['player']['name'] == '1707120702'
        and w['player']['type'] == 0 and w['player']['cell'] == [130,97]
        and set(w['pets']) == {'1:'+str(i) for i in range(6)}
        and [w['pets']['1:'+str(i)]['variant'] for i in range(6)] == [0,0,1,1,1,1]
        and w['pets']['1:2']['resource'] == 208 and w['pets']['1:2']['level'] == 16
        and w['pets']['1:2']['hp'] == 121, 'Exact accepted current slot2 target required')
    assets(reference,s)
    return reference, dict(bindings=PINS,source_commit=BASE_COMMIT,baseline_state_sha256=digest(s),
        terminal_epoch=264,terminal_retry=1)


def saved_pets(before,after):
    # T641 full fresh67 comparison, with only the new slot2 projection normalized.
    a=deepcopy(before); target=a['1:2']
    if target.get('provenance') == 'revive':
        require(target['variant'] == 0 and target['stats'][10:12] == target['stats'][12:14], 'Full paid projection required')
        raw=bytearray.fromhex(target['record_hex']); require(raw[30] == 1, 'Original dead record required'); raw[30]=0
        from owner_pet_session import _rows
        from pet_view import PetView
        a['1:2']=_rows({'1:2':dict(generation=target['generation'],projection=PetView.from_packet(b'\x67'+raw).public())})['1:2']
    # Offline comparison only; never installed in live world or sent.
    return live.q.cross_entry_pets(a,after)


_asset_compare = live.adapted(live.assets,saved_pets=saved_pets)
def assets(reference,s,*,cross_entry=False):
    require(s['world']['map'] == '057' and s['world']['player']['cell'] == reference['player']['cell'] == [130,97],
        'Stationary057 only; no movement or map transition')
    return _asset_compare(reference,s,cross_entry=cross_entry)


def payment_body(s,request_id):
    require(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',request_id),
        'Fresh UUID required')
    flow=s['pet_revive_service']; service=flow['service']; n=live.npc(s,near=True)
    require(service and service['service'] == 'pet_revive' and service['npc'] == n['id']
        and service['resource'] == 28 and service['mode'] == 0 and service['revision'] > 0
        and flow['pending'] is None and not flow['uncertain'], 'Current9C service required')
    tax=service['tax_ratio_raw']; require(type(tax) is int and 0 <= tax <= 255,'Current u8 tax required')
    expected=[]
    for slot in range(2,6):
        row=s['world']['pets']['1:'+str(slot)]
        require(row['variant'] == 1 and row['stats_current'] is True and row['level'] in live.BASES,'Current dead source required')
        fee=(live.BASES[row['level']]*tax+50)//100
        expected.append(dict(pocket_slot=slot,source_generation=row['generation'],level=row['level'],fee=fee,
            price_profile=live.QUOTE_PROFILE,affordable=s['world']['player']['gold']>=fee))
    require([s['world']['pets']['1:'+str(i)]['variant'] for i in (0,1)] == [0,0]
        and digest(flow['quotes']) == digest(expected) and expected[0]['fee'] > 0 and expected[0]['affordable'],
        'Exact four quotes and positive affordable slot2 fee required')
    return dict(epoch=s['epoch'],request_id=request_id,pocket_slot=2,expected_source=deepcopy(s['world']['pets']['1:2']),
        expected_service=deepcopy(service),expected_fee=expected[0]['fee'],expected_gold=s['world']['player']['gold'])


def frozen_inputs(a, source):
    require(t.head() == a.source_commit and hashes() == source, 'Frozen source changed')
    for name in (*INPUTS,'root_lease'):
        require(sha(Path(getattr(a,name)).resolve()) == getattr(a,name+'_sha256'), 'Frozen input changed: '+name)


def preflight(a):
    source=hashes(); current=t.head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and current == a.source_commit
        == a.loaded_gateway_commit and digest(source) == a.source_digest,'Exact frozen loaded source required')
    frozen_inputs(a,source); reference,history=historical()
    require(type(a.before_epoch) is int and a.before_epoch == 264 and type(a.probe_pid) is int
        and a.probe_pid > 1 and a.exclusive_root_lease,'Root exclusive fresh264/PID required')
    live.offline(read(Path(a.offline_state).resolve()),264)
    expected=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
        source_commit=current,loaded_gateway_commit=current,probe_pid=a.probe_pid,before_offline_epoch=264,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
        baseline_source_commit=BASE_COMMIT,baseline_bindings=PINS)
    lease=read(Path(a.root_lease).resolve())
    require(all(lease.get(k) == v for k,v in expected.items()) and 'T644' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact current root lease required')
    a.historical_baseline=history
    return source,reference


class Budget:
    def __init__(self): self.counts={}; self.poisoned=False
    def claim(self,path,body,expected):
        try:
            require(path in (LOGIN,SELECT,OPEN,PAY,LOGOUT) and digest(body) == digest(expected)
                and not self.counts.get(LOGOUT),'Unarmed or changed API call')
            if path == LOGOUT: require(self.counts.get(LOGIN) == 1 and body == {},'Only owned login closes')
            else:
                require(not self.poisoned,'Unknown outcome; cleanup only')
                order=(LOGIN,SELECT,OPEN,PAY)
                require(self.counts == {p:1 for p in order[:order.index(path)]},'One login/select/query/payment; no replay')
            self.counts[path]=1
        except Exception: self.poisoned=True; raise


class Probe(old.Probe):
    """Production dispatcher plus T118 captured ownership; no public fault API."""
    def __init__(self,output=None,checkpoint=None):
        self.audit_events=[]; self.raw=[]; self.plan=None; self.check_frozen=lambda:None
        self.payment_sends=0; self.payment_attempted=False
        self.guard_approved=0; self.write_evidence=None; self.send_trace_timing=[]
        super().__init__(output,checkpoint)
    def emit(self,kind,**data):
        self.serial+=1
        e=dict(id=self.serial,type=kind,epoch=self.epoch,bridge_ms=old.now(),**deepcopy(data))
        self.events.append(e); self.events=self.events[-2000:]; self.audit_events.append(e)
        require(len(self.audit_events)<=16000,'Finite event budget exceeded')
        if getattr(self,'output',None):
            with (self.output/'events.ndjson').open('a') as f: f.write(json.dumps(e)+'\n')
        for q in list(self.listeners):
            if q.full():
                self.listeners.discard(q)
                while not q.empty(): q.get_nowait()
                q.put_nowait(None)
            else: q.put_nowait(e)
        if kind == 'pet_revive_operation' and self.intent and data['operation']['request_id'] == self.intent['request_id']:
            if data['operation']['status'] == 'pending':
                require(self.bound_operation is None,'Only one bound production payment')
                self.bound_operation=self.pet_revive_payment_pending
            if self.cut:
                require(data['operation']['status'] == 'unconfirmed'
                    and self.bound_operation['pure']._state == 'unconfirmed','Old cut cannot become confirmed')
                self.prior_intent_evidence=deepcopy(data['operation'])
        return e
    raw_record=swap.Probe.raw_record
    def arm(self,intent):
        require(self.intent is None and not self.payment_attempted and self.payment_sends == 0,'Only one armed payment')
        s=deepcopy(self.state()); require(digest(intent) == digest(payment_body(s,intent['request_id']))
            and s['pet_revive_operation'] is None and not s['pet_revive_operations'],'Exact fresh slot2 body required')
        self.check_frozen(); self.intent=deepcopy(intent); self.plan=s
        self.arm_context=(self.epoch,self.client,self.world,self.client.zone); self.armed=True
    async def revive_one_pet(self,obj):
        require(self.armed and self.current() and not self.payment_attempted and digest(obj) == digest(self.intent),
            'Only one current owned payment invocation')
        assets({k:deepcopy(self.plan['world'][k]) for k in live.FIELDS},self.state())
        require(digest(obj) == digest(payment_body(self.state(),obj['request_id'])),'Full current payment preimage required')
        self.check_frozen(); self.payment_attempted=True
        owned_client=self.client; original=owned_client.send_guarded
        async def guarded_send(payload,guard):
            # Preserve GameClient -> Connection lock -> production guard -> writer.write.
            # The marker is guard approval, NOT a raw write/drain completion capture.
            def approved():
                require(self.guard_approved == 0 and self.current(),'No second or stale payment write guard')
                accepted=guard()
                if accepted:
                    require(self.bound_operation['write_started'] is True
                        and bytes(payload) == self.bound_operation['pure'].payload,'Actual production payload/guard required')
                    self.guard_approved=1
                    self.write_evidence=dict(epoch=self.epoch,payload_hex=bytes(payload).hex(),
                        evidence='actual send_guarded payload plus production guard approval; not raw wire capture',
                        rx_sequence=self.skill_rx_seq)
                return accepted
            return await original(payload,approved)
        owned_client.send_guarded=guarded_send
        try: return await old.StandaloneBridge.revive_one_pet(self,obj)
        finally:
            if owned_client.send_guarded is guarded_send: owned_client.send_guarded=original
    def trace(self,direction,role,opcode,size):
        if direction == 'send' and role == 'zone' and opcode not in (None,0x64):
            require(opcode in (0x69,0x9b,0x9f),'Forbidden gameplay send')
            self.zone_sends[str(opcode)]=self.zone_sends.get(str(opcode),0)+1
            if opcode == 0x9f:
                require(self.guard_approved == 1 and self.write_evidence and self.payment_sends == 0,
                    'Exactly one drain-completed production9F trace')
                self.payment_sends+=1; self.send_epochs.append(self.write_evidence['epoch'])
                self.send_trace_timing.append(dict(write_epoch=self.write_evidence['epoch'],observed_epoch=self.epoch,
                    after_cut=self.cut is not None))
        old.StandaloneBridge.trace(self,direction,role,opcode,size)
    def fail_boundary(self,reason,received):
        self.armed=self.desired=False
        self.boundary_failure=dict(reason=reason,epoch=self.epoch,received_ms=received,payment_sends=self.payment_sends)
        try: self.checkpoint()
        finally: self.abort_owned()
        raise old.BoundaryError(reason)
    async def on_packet(self,body,received):
        if body[0] in (0x66,0x67,0x68,0x43,0x9c,0xbe,0xa4): self.raw_record('receive',body,received)
        if self.cut and self.epoch == self.cut['epoch'] and body[0] == 0xa4:
            self.fail_boundary('Buffered old A4 after cut must not be applied',received)
        watching=self.armed; op=self.bound_operation
        if watching and (not self.current() or op is None or self.pet_revive_payment_pending is not op
            or op['receipt']['result']['status'] != 'pending'):
            self.fail_boundary('Changed context/nonpending before BE cut',received)
        await old.StandaloneBridge.on_packet(self,body,received)
        if not watching: return
        if (not self.current() or self.pet_revive_payment_pending is not op
            or op['receipt']['result']['status'] != 'pending' or body[0] in (0x66,0x67,0x68,0xa4)):
            self.fail_boundary('Cut missed: changed context/receipt/owner before first debit BE',received)
        if body[0] != 0xbe: return
        expected={k:deepcopy(self.plan['world'][k]) for k in live.FIELDS}
        expected['player']['gold']-=self.intent['expected_fee']
        try:
            assets(expected,self.state())
            require(op['write_started'] is True and op['pure']._gold_observed is True and op['pure']._state is None
                and op['observed_gold'] == expected['player']['gold'] and self.guard_approved == 1
                and self.write_evidence['epoch'] == self.epoch and self.payment_sends in (0,1) and self.packet_counts.get('zone:receive:164',0) == 0,
                'Applied expected first BE must leave pending with no A4')
        except AssertionError: self.fail_boundary('First BE is not exact debit-only cut',received)
        self.armed=False
        self.cut=dict(epoch=self.epoch,received_ms=received,opcode=0xbe,raw=body.hex(),
            gold_observed=True,a4_observed=False,operation=deepcopy(op['receipt']['result']),
            payment_sends=self.payment_sends,guard_approved=self.guard_approved,
            write_evidence=deepcopy(self.write_evidence),write_started=True,state=deepcopy(self.state()))
        try:
            if self.output: old.save_json(self.output/'cut.json',self.cut)
            self.checkpoint()
        finally: self.abort_owned()
        raise ConnectionResetError('Controlled cut after applied BE before A4')


def verify_recovered(b,reference):
    require(b.cut and b.prior_intent_evidence and b.epoch > b.cut['epoch'],'Actual cut and new recovery required')
    require(old.complete(b) and b.client is not None and b.pending is None,'Complete owned recovered state required')
    s=deepcopy(b.state()); expected=deepcopy(reference)
    expected['player']['gold']-=b.intent['expected_fee']
    expected['pets']['1:2']=live.scroll.revived_row(expected['pets']['1:2'])
    assets(expected,s,cross_entry=True)
    require(s['pet_revive_operation'] == dict(b.prior_intent_evidence,prior_session=True)
        and b.prior_intent_evidence['epoch'] == b.cut['epoch'] == b.intent['epoch']
        and b.prior_intent_evidence['status'] == 'unconfirmed'
        and b.prior_intent_evidence['request_id'] == b.intent['request_id']
        and b.bound_operation['pure']._state == 'unconfirmed' and b.bound_operation['pure']._gold_observed is True
        and b.pet_revive_payment_pending is None and s['pet_revive_operations'] == []
        and b.intent['request_id'] not in b.pet_revive_payment_requests
        and b.guard_approved == 1 and b.write_evidence['epoch'] == b.cut['epoch']
        and b.payment_sends in (0,1) and b.send_epochs == [b.cut['epoch']]*b.payment_sends, 'Immutable old history; no new-entry ACK/replay')
    require(live.collision(s)['entry_generation'] > live.collision(b.plan)['entry_generation'], 'New entry generation required')
    return s


def audit_entry(b):
    s=b.state(); rows=[x for x in b.raw if x['epoch'] == b.epoch and x['direction'] == 'receive']
    require({op:sum(x['opcode'] == op for x in rows) for op in (0x66,0x67,0x68,0x43)} ==
        {0x66:1,0x67:6,0x68:1,0x43:1},'New actual66/six67/68/43 required')
    require(set(b.zone_sends) <= {'105','155','159'} and b.zone_sends.get('155',0) <= 1
        and b.zone_sends.get('159',0) <= 1,'No other zone writes')
    return t.entry_events(s,b.audit_events)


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
            await page.wait_for_function('!!window.worldPreview && !!window.petReviveUI')
            await page.evaluate('worldPreview.live.refresh()')
            await page.wait_for_function('worldPreview.live.ready && !!petReviveUI.previousOperation')
            row = await page.evaluate("""() => { const u=petReviveUI,w=worldPreview;
              return {epoch:w.live.epoch,history:u.previousOperation,pets:w.liveWorld.pets,
                gold:w.liveWorld.player.gold,operation:u.operation,flight:u.paymentFlight,
                request:u.paymentRequest,choice:u.choice,status:document.getElementById('pet-revive-status').textContent,
                disabled:document.getElementById('pet-revive-confirm').disabled}; }""")
            current = verify_recovered(b,reference)
            require(current['epoch'] == initial['epoch'] == row['epoch']
                and row['history'] == current['pet_revive_operation']
                and row['pets'] == current['world']['pets'] and row['gold'] == current['world']['player']['gold']
                and all(row[k] is None for k in ('operation','flight','request','choice')) and row['disabled']
                and '上次操作记录' in row['status'] and '未确认' in row['status']
                and '不会自动重发' in row['status'] and '此记录不确认当前操作' in row['status'],
                'Real read-only UI must separate prior unknown from current recovered assets')
            if await page.locator('#pet-revive-panel').is_hidden():
                await page.locator('[data-panel-target="pet-revive-panel"]').click()
            await page.locator('#pet-revive-panel').screenshot(path=str(out/('history-'+label+'.png')))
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
    report = dict(tool='T644',status='running',actual_game_server=True,synthetic_events=False,
        normal_ui_initiated=False,initiation='production api_post in owned Probe; normal UI covered by T641',
        real_browser=False,source_commit=a.source_commit,source_digest=digest(source),source_sha256=source,
        probe_pid=os.getpid(),historical_baseline=a.historical_baseline,requests=[],steps=[],authentication_boundaries=[],
        ended_offline=False,normal_close_verified=False,root_action_required=False,selected_sql_save_verified=False,
        input_bindings={n:getattr(a,n+'_sha256') for n in (*INPUTS,'root_lease')},
        limits=['One9F/appliedBE cut/automatic recovery; no replay, refund or compensation.',
                'Current assets and prior unconfirmed receipt are separate; no SQL or crash durability claim.',
                '9F is actual send_guarded payload/guard-approved plus BE evidence; trace counter only proves completed drain, may be zero. No raw outgoing9F.',
                'GET-only observer is not normal gateway login.'])
    b = None; budget = Budget(); end = time.monotonic()+210; extra_used = False
    def save():
        if b: report.update(cut=b.cut,boundary_failure=b.boundary_failure,prior_intent_evidence=b.prior_intent_evidence,
            payment_sends=b.payment_sends,send_epochs=b.send_epochs,zone_sends=b.zone_sends,events=b.audit_events,
            guard_approved=b.guard_approved,write_evidence=b.write_evidence,send_trace_timing=b.send_trace_timing)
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
                origin_close=origin,extra_available=not extra_used,goal=goal,expected_map='057')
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
        live.offline(b.state(),264); record('independent_actual_fresh264')
        await post(LOGIN,dict(select_character=True),dict(select_character=True))
        s = await auth(265,0,'selecting'); record('actual_roster')
        body = t.expected_post(SELECT,s,s['epoch'],{},level=reference['player']['level'])
        await post(SELECT,body,body)
        until = min(end,time.monotonic()+45)
        while not old.complete(b):
            require(time.monotonic()<until and b.epoch == s['epoch'] and b.retry == s['retry'],'Initial complete entry failed')
            await asyncio.sleep(.025)
        current = deepcopy(b.state()); assets(reference,current,cross_entry=True)
        report['initial_entry'] = audit_entry(b)
        require(current['pet_revive_operation'] is None and current['pet_revive_operations'] == [],'Fresh payment receipts absent')
        reference = {k:deepcopy(current['world'][k]) for k in live.FIELDS}
        record('initial_saved_assets')
        # No walk: fail if the currently visible NPC is absent/outside real reported range.
        until=min(end,time.monotonic()+5)
        while live.npc(current,allow_missing=True) is None:
            require(time.monotonic()<until and b.epoch == current['epoch'],'Current resource28 not visible')
            await asyncio.sleep(.025); current=deepcopy(b.state()); assets(reference,current)
        opened=live.expected_post(OPEN,current,b.epoch,dict(request_id=str(uuid.uuid4())))
        report['open_response']=await post(OPEN,opened,opened)
        until=min(end,time.monotonic()+5)
        while b.state()['pet_revive_service']['service'] is None:
            require(time.monotonic()<until and b.epoch == current['epoch'],'Current9C query timed out')
            await asyncio.sleep(.01)
        current=deepcopy(b.state()); assets(reference,current)
        require(sum(x['opcode'] == 0x9c and x['epoch'] == b.epoch for x in b.raw) == 1,'One real9C required')
        record('before_payment')
        body=payment_body(current,str(uuid.uuid4())); report['payment_body']=deepcopy(body)
        b.arm(body)
        try: report['payment_response'] = await post(PAY,body,body)
        except ValueError:
            require(b.cut is not None,'Payment rejected without actual cut'); report['payment_response'] = dict(session_changed_after_cut=True)
        until = min(end,time.monotonic()+5)
        while not b.cut:
            require(not b.boundary_failure and b.epoch == body['epoch'] and time.monotonic()<until,'Missing exact appliedBE cut')
            await asyncio.sleep(.01)
        origin = dict(epoch=body['epoch'],complete=True,roles=['login','manager','zone'])
        await auth(body['epoch']+1,current['retry']+1,'online',origin)
        record('automatic_recovery_observed')
        report['recovered_entry'] = audit_entry(b); verify_recovered(b,reference)
        record('automatic_recovery_current_assets_and_prior_history')
        report.update(recovery_verified=True,protected_assets_verified=True,old_receipt_not_upgraded=True)
        report['recovery_ui'] = await asyncio.wait_for(history_view(b,reference,out),65)
        report['real_browser'] = report['recovery_ui']['real_browser']; verify_recovered(b,reference)
        frozen_inputs(a,source); record('before_normal_close')
        identity = dict(attempt=b.epoch,public=b.epoch,zones=1,retry=b.retry); report['close_identity'] = identity
        await post(LOGOUT,{},{}); t.offline(b.state(),identity['public']+1,attempt=identity['attempt'],zones=1,retry=identity['retry'])
        report.update(ended_offline=True,normal_close_verified=True,terminal_state=deepcopy(b.state()))
        require(budget.counts == {LOGIN:1,SELECT:1,OPEN:1,PAY:1,LOGOUT:1} and not budget.poisoned
            and b.guard_approved == 1 and b.payment_sends in (0,1) and set(b.zone_sends) <= {'105','155','159'},'Exact one payment lifecycle required')
        frozen_inputs(a,source); report.update(status='passed',source_hashes_stable=True)
    except BaseException as error:
        budget.poisoned = True
        report.update(status='partial' if b and b.guard_approved else 'failed',error=dict(type=type(error).__name__,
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
        report['unresolved_result'] = bool(b and b.guard_approved and not report.get('recovery_verified'))
        if report['unresolved_result']: report['root_action_required'] = True
        report['raw_packets_sha256'] = sha(out/'raw-packets.ndjson') if (out/'raw-packets.ndjson').exists() else None
        save()
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('print-source-digest','preflight-only','execute-pet-revive-payment-recovery','exclusive-root-lease'):
        p.add_argument('--'+name,action='store_true')
    names = ('source_commit','source_digest','loaded_gateway_commit',*INPUTS,
        *(n+'_sha256' for n in INPUTS),'root_lease','root_lease_sha256')
    for name in (*names,'output'): p.add_argument('--'+name.replace('_','-'))
    p.add_argument('--before-epoch',type=int); p.add_argument('--probe-pid',type=int); a = p.parse_args(argv)
    if a.print_source_digest: print(digest(hashes())); return 0
    require(all(getattr(a,n) is not None for n in (*names,'before_epoch','probe_pid')),'Complete root attestations required')
    source,reference = preflight(a)
    if a.preflight_only: print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source)))); return 0
    require(a.execute_pet_revive_payment_recovery and a.output,'Explicit execution and output required')
    out = (ROOT/a.output).resolve()
    require(out.is_relative_to((ROOT/'var').resolve()) and out != (ROOT/'var').resolve()
        and out.relative_to((ROOT/'var').resolve()).parts[0].startswith('t644-') and not out.exists(),'Fresh var/t644-* output required')
    out.mkdir(parents=True,exist_ok=False)
    report = asyncio.run(execute(a,source,reference,out))
    print(json.dumps({k:report.get(k) for k in ('status','guard_approved','payment_sends','ended_offline','root_action_required')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__': raise SystemExit(main())
