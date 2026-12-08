"""T634 root-only normal UI two-swap roundtrip with one owned recovery.

Import and unit tests are offline. Only root may run preflight or execution.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import time
from types import FunctionType
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_quest2_completed_recovery_live as completed

t = completed.t
ROOT, require, digest, sha, read = t.ROOT, t.require, t.digest, t.sha, t.read
LOGIN, SELECT, RESYNC, LOGOUT = t.LOGIN, t.SELECT, t.RESYNC, t.LOGOUT
TRANSFER = '/api/inventory/transfer'
POSTS = {LOGIN, SELECT, TRANSFER, RESYNC, LOGOUT}
INPUTS = ('baseline_report', 'baseline_terminal', 'baseline_proof', 'offline_state')
REPORT_SHA = '7d6e5bd27b01d2aa2ce3faeeace8952f6642606aabd3c92b3bf4ecdaa32af70d'
BASE_COMMIT = 'd9c14b14214512ba8817c983b51591b2deeaf587'
RECORD_FIELDS = {'slot','item','count','option','option_level','duration','synergy','synergy_level'}
ZERO = ('option','option_level','duration','synergy','synergy_level')


def hashes():
    result = completed.hashes()
    for name in ('tests/browser/test_inventory_swap_live.py',
                 'tests/unit/test_inventory_swap_live_driver.py', 'docs/tasks/T634-inventory-swap-live.md'):
        result[name] = sha(ROOT/name)
    return result


def swap_inventory(inventory):
    result = deepcopy(inventory); bag = result['pocket']
    for slot in (3, 4):
        row = bag[str(slot)]
        require(set(row) == RECORD_FIELDS and all(type(v) is int for v in row.values())
            and row['slot'] == slot and row['count'] == 1 and all(row[k] == 0 for k in ZERO),
            'Exact two ordinary single records required')
    require({bag['3']['item'], bag['4']['item']} == {5904, 5905}, 'Only fixed5904/5905 pair')
    bag['3'], bag['4'] = dict(bag['4'], slot=3), dict(bag['3'], slot=4)
    return result


def assets(reference, s, *, stage=False, cross_entry=False):
    """Direct full asset comparison; only the two in-flight slots may be partial."""
    w = s['world']; a = deepcopy(reference); b = {k:deepcopy(w[k]) for k in t.FIELDS}
    require(w['map'] == '017' and all(w[k] is True for k in t.FIELDS[-3:])
        and not w['pickup_pending'] and not w['combat']['target'] and len(s['latest']) == 1
        and s['latest'][0]['slot'] == 0 and w['player']['hp'] > 0
        and w['player']['cell'] == s['latest'][0]['cell'] == s['latest'][0]['target'] == [136,79]
        and s['latest'][0].get('position_valid') is True and not s['latest'][0].get('position_requires_resync'),
        'Complete stationary peaceful017 snapshot required')
    own = '3:'+str(w['player']['entity_id'])
    require(not any(own in (e.get('source'),e.get('target')) for e in w['combat'].get('events',[])),
        'Any owner combat stops the run, including zero damage')
    require(s['quest_action'] == dict(operation=None,candidate=None)
        and not s['npc_session']['dialog'] and not s['npc_session']['pending'], 'No quest/NPC activity')
    for key in ('skill_operation','shop_operation','pet_operation'):
        require(w.get(key) is None, 'Unrelated operation appeared')
    if stage == 'pending':
        after = swap_inventory(a['inventory'])
        require(set(b['inventory']) == set(a['inventory'])
            and set(b['inventory']['pocket']) == set(a['inventory']['pocket']), 'Full bag shape changed')
        for slot in ('3','4'):
            require(b['inventory']['pocket'][slot] in (a['inventory']['pocket'][slot],after['pocket'][slot]),
                'Unexpected target-slot partial state')
            a['inventory']['pocket'][slot] = deepcopy(b['inventory']['pocket'][slot])
    else: require(stage is False, 'Only stable or explicit pending asset stage')
    unexposed = {}
    if cross_entry:
        t.cross_entry_pets(a['pets'], b['pets']); a['pets'] = deepcopy(b['pets'])
        for k in ('experience','base_experience','next_experience'):
            if k in a['player'] and k not in b['player']: unexposed[k] = a['player'].pop(k)
        if a['player'].get('status') == 0 and 'status' not in b['player']: unexposed['status'] = a['player'].pop('status')
    # Entity IDs are connection-local. Position is fixed above; no other field is omitted.
    for v in (a,b): v['player'].pop('entity_id')
    require(digest(a) == digest(b), 'Full non-target inventory/gold/hero/skills/quests/pets changed')
    return unexposed


def baseline_reference(r, terminal, proof, *, report_sha, terminal_sha, source_commit):
    require(report_sha == REPORT_SHA and source_commit == BASE_COMMIT, 'Only accepted T630 actual01 baseline')
    require(r.get('tool') == 'T630' and r.get('status') == 'passed'
        and r.get('source_commit') == source_commit and r.get('actual_game_server') is True
        and r.get('real_browser') is True and r.get('synthetic_events') is False
        and all(r.get(k) is True for k in ('source_hashes_stable','protected_assets_verified',
            'completion_recovered','recovery_verified','ended_offline','normal_close_verified','same_session_refresh_zero_POST'))
        and r.get('root_action_required') is False and r.get('errors') == [], 'Actual accepted complete baseline required')
    require(proof.get('status') == 'verified_completed_quest_reentry_refresh_recovery'
        and proof.get('report_sha256') == report_sha and proof.get('terminal_sha256') == terminal_sha
        and proof.get('source_commit') == source_commit
        and proof.get('source_digest') == r.get('source_digest') == digest(r['source_sha256'])
        and proof.get('source_files_verified') == len(r['source_sha256'])
        and all(proof.get(k) is True for k in ('complete_final_public_snapshot_verified',
            'no_unresolved_economic_result','quest2_completion_confirmed','full_other_assets_verified',
            'normal_close','current_receipt_absent')), 'Independent SHA-bound root evidence required')
    require({k:v for k,v in terminal.items() if k != 'bridge_ms'} ==
        {k:v for k,v in r['terminal_state'].items() if k != 'bridge_ms'}, 'Historical terminal mismatch')
    t.offline(terminal,246,attempt=245,zones=1,retry=2)
    require(r['close_identity'] == dict(attempt=245,public=245,zones=1,retry=2)
        and proof['offline_epoch'] == 246
        and [x['path'] for x in r['requests']] == [LOGIN,SELECT,RESYNC,LOGOUT], 'Exact completed prior lifecycle')
    rows = [x['state'] for x in r['steps'] if x['step'] == 'before_normal_close']
    require(len(rows) == 1, 'Unique complete baseline required'); s = rows[0]; w = s['world']
    require(s['epoch'] == 245 and s['retry'] == 2 and s['phase'] == 'online' and s['ready'] is True
        and s['connected'] is True and s['pending'] is None and w['player']['name'] == '1707120702'
        and w['player']['type'] == 0 and w['player']['gold'] == proof['final_gold'] == 1719915
        and w['player']['cell'] == proof['final_position'] == [136,79]
        and w['quests'] == {'1':2,'2':2} and set(w['inventory']['pocket']) == {str(i) for i in range(12)}
        and not w['inventory']['equipment'] and set(w['pets']) == {'1:'+str(i) for i in range(6)}
        and w['inventory_operation'] is None and w['inventory_previous'] is None, 'Actual twelve-slot/six-pet baseline')
    reference = {k:deepcopy(w[k]) for k in t.FIELDS}
    assets(reference,s); swap_inventory(reference['inventory'])
    require(reference['inventory']['pocket']['3']['item'] == 5904, 'Original slot ordering required')
    for key,pet in w['pets'].items(): t.validate_pet(key,pet)
    return reference, dict(report_sha256=report_sha,terminal_sha256=terminal_sha,source_commit=source_commit,
        baseline_state_sha256=digest(s),terminal_epoch=246,terminal_retry=2)


def preflight(a):
    source = hashes(); current = t.head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit == current
        and a.loaded_gateway_commit == current and a.source_digest == digest(source), 'Frozen loaded source differs')
    for name in (*INPUTS,'root_lease'):
        require(sha(Path(getattr(a,name)).resolve()) == getattr(a,name+'_sha256'), 'Exact input SHA required: '+name)
    r,terminal,proof = (read(Path(getattr(a,n)).resolve()) for n in INPUTS[:3])
    reference,history = baseline_reference(r,terminal,proof,report_sha=a.baseline_report_sha256,
        terminal_sha=a.baseline_terminal_sha256,source_commit=a.baseline_source_commit)
    require(type(a.before_epoch) is int and a.before_epoch == 246 and type(a.gateway_pid) is int
        and a.gateway_pid > 1 and a.exclusive_root_lease, 'Fresh246 root gateway/PID lease required')
    t.offline(read(Path(a.offline_state).resolve()),246)  # fresh retry0, not historical retry2
    expected = dict(owner='root',status='active',character='1707120702',slot=2,
        source_commit=current,loaded_gateway_commit=current,gateway_pid=a.gateway_pid,
        before_offline_epoch=246,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',baseline_source_commit=a.baseline_source_commit)
    expected.update({n+'_sha256':getattr(a,n+'_sha256') for n in INPUTS[:3]})
    lease = read(Path(a.root_lease).resolve())
    require(all(lease.get(k) == v for k,v in expected.items()) and 'T634' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']), 'Current bound root lease required')
    a.saved_cells,a.start_map,a.historical_baseline = [[136,79]],'017',history
    return source,reference


class Budget:
    def __init__(self):
        self.counts = {}; self.ids = set(); self.poisoned = False; self.confirmed = 0; self.recovered = False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body) == digest(expected) and not self.counts.get(LOGOUT), 'Unarmed/changed POST')
            if path == LOGOUT:
                require(self.counts.get(LOGIN) == 1 and body == {}, 'Only owned login may close')
            else:
                require(not self.poisoned, 'Unknown outcome; close only')
                n = self.counts.get(TRANSFER,0)
                if path == LOGIN: require(not self.counts, 'One login')
                elif path == SELECT: require(self.counts == {LOGIN:1}, 'One normal selection')
                elif path == RESYNC:
                    require(self.counts == {LOGIN:1,SELECT:1,TRANSFER:1} and self.confirmed == 1,
                        'One recovery only after actual first confirmation')
                else:
                    require(n < 2 and self.counts.get(SELECT) == 1 and self.confirmed == n
                        and (n == 0 and not self.counts.get(RESYNC) or n == 1 and self.counts.get(RESYNC) == 1 and self.recovered),
                        'Only two sequential confirmed swaps with recovery between')
                    require(body['request_id'] not in self.ids, 'No replay/cache/retry request')
                    self.ids.add(body['request_id'])
            self.counts[path] = self.counts.get(path,0)+1
        except Exception: self.poisoned = True; raise


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS, 'Forbidden POST')
    if path != TRANSFER: return t.expected_post(path,s,epoch,body,level=level)
    require(plan is not None and s['epoch'] == epoch == plan['epoch'] and s['retry'] == plan['retry']
        and s['phase'] == 'online' and s['ready'] is True and s['pending'] is None, 'Current owned swap context')
    assets({k:deepcopy(plan['world'][k]) for k in t.FIELDS},s)
    require(s['latest'] == plan['latest'] and s['world']['map_collision'] == plan['world']['map_collision']
        and s['world']['inventory_operation'] == plan['world']['inventory_operation']
        and s['world']['inventory_previous'] == plan['world']['inventory_previous'], 'Complete dispatch preimage changed')
    require(type(body.get('request_id')) is str and re.fullmatch(
        r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']), 'Normal UI UUID required')
    bag = s['world']['inventory']['pocket']; swap_inventory(s['world']['inventory'])
    return dict(epoch=epoch,request_id=body['request_id'],source_slot=3,target_slot=4,count=1,
        expected_source=deepcopy(bag['3']),expected_target=deepcopy(bag['4']))


def receipt(s,body):
    expected = dict(kind='transfer',request_id=body['request_id'],source_slot=3,target_slot=4,count=1,
        item=body['expected_source'],target_item=body['expected_target'],mode='swap',status='confirmed')
    op = s['world']['inventory_operation']
    require(op == expected and s['epoch'] == body['epoch'], 'Current exact confirmed swap receipt required')
    return deepcopy(op)


def swap_events(before,after,body,events):
    op = receipt(after,body); epoch = body['epoch']; end = swap_inventory(before['world']['inventory'])
    require(after['world']['inventory'] == end, 'Exact full swapped inventory required')
    rows = [e for e in events if e.get('epoch') == epoch and e.get('id',0) > before['last_event_id']]
    own = [e for e in rows if e['type'] == 'inventory_operation' and (e.get('operation') or {}).get('request_id') == body['request_id']]
    require(len(own) == 2 and own[0]['operation'] == dict(op,status='pending') and own[1]['operation'] == op
        and own[0]['id'] < own[1]['id'], 'Actual unique pending/confirmed SSE chain required')
    deltas = [e for e in rows if e['type'] == 'inventory_delta']
    require(len(deltas) == 2 and {e['slot'] for e in deltas} == {3,4}, 'Exactly two actual85 typed events required')
    for e in deltas:
        slot = str(e['slot'])
        require(own[0]['id'] < e['id'] < own[1]['id'] and e['before'] == before['world']['inventory']['pocket'][slot]
            and e['item'] == end['pocket'][slot], 'Actual full85 before/after required')
    for key,delta in (('zone:send:131',1),('zone:receive:133',2)):
        require(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0) == delta, 'Actual unique83/double85 counter delta')
    require(after['packet_counts'].get('zone:receive:104',0) == before['packet_counts'].get('zone:receive:104',0),
        'Full68 is not a swap ACK')
    return dict(receipt=op,deltas=deepcopy(deltas),operation_events=deepcopy(own),actual83=1,actual85=2)


def bind(fn, **namespace):
    """Read-only local binding: never mutate helper globals or feed fake states."""
    result = FunctionType(fn.__code__,dict(fn.__globals__,**namespace),fn.__name__,fn.__defaults__)
    result.__kwdefaults__ = fn.__kwdefaults__
    return result


class Run(t.Run):
    guard = bind(t.Run.guard,POSTS=POSTS,expected_post=expected_post)
    response = bind(t.q.Run.response,POSTS=POSTS)
    entry = bind(t.Run.entry,assets=assets)
    wait = bind(t.Run.wait,assets=assets)
    def __init__(self,a,source,reference,out):
        t.q.Run.__init__(self,a,source,reference,out)
        self.budget = Budget(); self.gates = 0; self.cross_pending = False; self.gate_before = None
        self.auth_cleanup_proof = None; self.end = time.monotonic()+570; self.session_swaps = 0
        self.original_inventory = deepcopy(reference['inventory'])
        self.report.update(tool='T634',swaps=[],swap_roundtrip_confirmed=False,recovery_verified=False,
            historical_baseline=deepcopy(a.historical_baseline),
            input_bindings={k:dict(sha256=getattr(a,k+'_sha256')) for k in INPUTS},
            limits=['Two normal UI swaps3/4 count1; one login/select/resync/logout; 600 seconds including close.',
                'Cancel and hard refresh zero POST; no movement/NPC/battle/pickup/item use.',
                'Unknown stops; swap2 is a fresh explicit intent after confirmed swap1 and verified recovery.',
                'Actual83 and double85 per swap; new68 proves swap1 saved without filling an old ACK.',
                'No partial-packet interruption, serial SQL, final swap SQL/save or full-client completion claim.'])
    def frozen(self):
        require(t.head() == self.args.source_commit and hashes() == self.source, 'Frozen source changed')
        for name in (*INPUTS,'root_lease'):
            require(sha(Path(getattr(self.args,name)).resolve()) == getattr(self.args,name+'_sha256'), 'Frozen input changed')
        require(all(sha(ROOT/'web'/p) == v for p,v in self.report['static_sha256'].items()), 'Loaded static changed')
    def unresolved(self):
        return self.budget.counts.get(TRANSFER,0) != len(self.report['swaps'])
    def audit(self,s):
        transport = t.transport(s); c = s['packet_counts']
        require(transport['zone_connections'] == 1 and not transport['handoffs'], 'One Zone per entry')
        expected = {'login:send:10':1,'login:send:21':1,'login:send:27':1,'manager:send:0':1,
            'manager:send:2':1,'manager:send:6':1,'zone:send:100':1,'zone:send:105':1,'zone:send:131':self.session_swaps,
            'zone:receive:101':1,'zone:receive:102':1,'zone:receive:103':6,'zone:receive:104':1,'zone:receive:67':1,
            'zone:receive:117':0,'zone:receive:176':0,'zone:receive:177':0,'zone:receive:66':0,
            'zone:receive:133':2*self.session_swaps,'zone:receive:167':0}
        require(type(c.get('zone:send:None',0)) is int and 0 <= c.get('zone:send:None',0) <= 30, 'Heartbeat bound')
        for key,value in c.items():
            if ':send:' in key and value and key != 'zone:send:None': require(key in expected and expected[key] == value, 'Unexpected transport write')
        for key,value in expected.items(): require(c.get(key,0) == value, 'Exact auth/entry/swap/no-move counters required')
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic() < self.end, 'Browser error/deadline; close only')
        require(s['mode'] == 'standalone' and s['epoch'] == self.epoch and s['retry'] == self.retry
            and s['phase'] == 'online' and s['ready'] is True and s['connected'] is True and s['pending'] is None,
            'Exact owned current online context')
        assets(self.reference,s,stage=self.consumption); t.collision(s); self.audit(s)
        return s
    def preview(self, *, cancel=False):
        before = self.inspect(self.state()); count = len(self.report['requests'])
        self.panel('bag-panel')
        self.page.locator('#inventory-transfer-source').select_option('3')
        self.page.locator('#inventory-transfer-target').select_option('4')
        require(self.page.locator('#inventory-transfer-count').input_value() == '1'
            and '交换' in self.page.locator('#inventory-transfer-preview').inner_text()
            and self.page.locator('#inventory-transfer-confirm').is_enabled(), 'Normal UI swap preview required')
        self.shot('swap-cancel-preview' if cancel else 'swap'+str(len(self.report['swaps'])+1)+'-preview')
        if cancel:
            self.page.locator('#inventory-transfer-cancel').click()
            require(self.page.locator('#inventory-transfer-confirm').is_disabled(), 'Cancel clears selection')
        after = self.inspect(self.state())
        require(len(self.report['requests']) == count and before['world']['inventory'] == after['world']['inventory']
            and before['world']['inventory_operation'] == after['world']['inventory_operation']
            and t.q.relevant_counts(before) == t.q.relevant_counts(after), 'Preview/cancel sends zero POST or83')
        if cancel: self.report['cancel_zero_POST'] = True
    def swap(self):
        before = self.inspect(self.state()); self.plan = deepcopy(before); self.collect()
        self.snapshot('before_swap'+str(len(self.report['swaps'])+1),before)
        self.consumption = 'pending'; self.click('#inventory-transfer-confirm',TRANSFER,before)
        body = deepcopy(self.report['requests'][-1]['body'])
        after = self.wait(lambda s: (s['world'].get('inventory_operation') or {}).get('request_id') == body['request_id']
            and s['world']['inventory_operation']['status'] != 'pending')
        self.page.wait_for_function('id => (window.t609LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000)
        self.collect(); evidence = swap_events(before,after,body,self.report['events'])
        self.reference['inventory'] = swap_inventory(self.reference['inventory'])
        self.consumption = False; self.session_swaps += 1; self.inspect(after)
        self.page.wait_for_function('id => inventoryTransferUI.operation?.request_id===id && inventoryTransferUI.operation.status==="confirmed" && !inventoryTransferUI.operation.prior_session',arg=body['request_id'])
        self.report['swaps'].append(dict(before=deepcopy(before),after=deepcopy(after),body=body,**evidence))
        self.budget.confirmed += 1; self.snapshot('swap'+str(self.budget.confirmed)+'_confirmed',after)
        self.shot('swap'+str(self.budget.confirmed)+'-confirmed')
    def refresh(self):
        before = self.inspect(self.state()); self.collect(); count = len(self.report['requests'])
        self.snapshot('before_refresh',before); self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('() => window.worldPreview?.live.ready',timeout=20000)
        self.observe(); after = self.inspect(self.state()); self.view(after)
        require(len(self.report['requests']) == count and before['world']['inventory_operation'] == after['world']['inventory_operation']
            and before['world']['inventory'] == after['world']['inventory'] and before['transport'] == after['transport']
            and t.q.relevant_counts(before) == t.q.relevant_counts(after)
            and t.collision(before)['entry_generation'] == t.collision(after)['entry_generation'], 'Hard refresh zero POST/exact receipt')
        self.panel('bag-panel'); self.report['same_session_refresh_zero_POST'] = True
        self.snapshot('after_refresh',after); self.shot('swap-refreshed')
    def recover(self):
        before = self.inspect(self.state()); prior = deepcopy(self.report['swaps'][0]['receipt'])
        require(before['world']['inventory_operation'] == prior and self.budget.confirmed == 1, 'Confirmed first swap before recovery')
        self.snapshot('before_resync',before); self.collect(); count = len(self.report['requests'])
        previous = dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.before = before; self.armed = RESYNC; self.recover_pending = True
        result = self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result == dict(resyncing=True,epoch=self.epoch), 'Unknown own resync outcome')
        s,auth = self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require(s['world']['inventory_operation'] is None and s['world']['inventory_previous'] is None
            and self.report['swaps'][0]['receipt'] == prior
            and t.collision(s)['entry_generation'] > t.collision(before)['entry_generation'], 'Fresh entry cannot supplement old ACK')
        require([r['path'] for r in self.report['requests'][count:]] == [RESYNC], 'No old POST replay')
        self.epoch = self.attempt = s['epoch']; self.retry = s['retry']; self.session_swaps = 0
        self.recover_pending = False; self.entry_pending = True; self.entry(s)
        self.budget.recovered = True; self.panel('bag-panel')
        self.report['recovery'] = dict(prior_connection_close=previous,authentication=auth,
            fresh66_68_43=True,new68_preserves_swapped_full_inventory=True,prior_receipt_unchanged=True,
            current_receipt_absent=True,no_old_POST_replay=True,full_other_assets_verified=True)
        self.snapshot('after_owned_recovery',s); self.shot('swap-recovered')
    def normal(self):
        self.page.goto(t.ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI && !!window.inventoryTransferUI')
        s = self.state(); self.fresh_gateway(s); self.snapshot('fresh_gateway',s); self.observe()
        self.click('#character-login',LOGIN,s)
        s,auth = self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch = self.attempt = s['epoch']; self.retry = s['retry']; self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=self.reference['player']['level'])
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        s = self.wait(lambda v:v['ready'],timeout=45)
        require(s['world']['inventory_operation'] is None and s['world']['inventory_previous'] is None, 'Fresh current receipt absent')
        self.entry(s,initial=True)
        self.preview(cancel=True); self.preview(); self.swap(); self.refresh(); self.recover()
        self.preview(); self.swap()
        before = self.inspect(self.state()); self.collect(); self.snapshot('before_normal_close',before)
        require(before['world']['inventory'] == self.original_inventory, 'Second confirmed swap restores exact original positions')
        identity = dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity'] = identity; self.click('#live-disconnect',LOGOUT,before)
        final = self.wait(lambda v:v['phase'] == 'offline',cleanup=True)
        t.offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry)
        self.owned = False; self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts == {LOGIN:1,SELECT:1,TRANSFER:2,RESYNC:1,LOGOUT:1}
            and self.budget.confirmed == 2 and self.budget.recovered and not self.report['errors']
            and not self.budget.poisoned, 'Exact bounded roundtrip required')
        self.frozen(); self.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
            swap_roundtrip_confirmed=True,recovery_verified=True,selected_sql_save_verified=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('print-source-digest','preflight-only','execute-inventory-swap-live','exclusive-root-lease'):
        p.add_argument('--'+name,action='store_true')
    names = ('source_commit','source_digest','loaded_gateway_commit','baseline_source_commit',
        *INPUTS,*(n+'_sha256' for n in INPUTS),'root_lease','root_lease_sha256')
    for name in (*names,'output'): p.add_argument('--'+name.replace('_','-'))
    p.add_argument('--before-epoch',type=int); p.add_argument('--gateway-pid',type=int); a = p.parse_args(argv)
    if a.print_source_digest: print(digest(hashes())); return 0
    require(all(getattr(a,n) is not None for n in (*names,'before_epoch','gateway_pid')), 'Complete root attestations required')
    source,reference = preflight(a)
    if a.preflight_only:
        print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch))); return 0
    require(a.execute_inventory_swap_live and a.output, 'Explicit root execution and fresh output required')
    out = (ROOT/a.output).resolve()
    require(out.is_relative_to((ROOT/'var').resolve()) and out != (ROOT/'var').resolve()
        and out.relative_to((ROOT/'var').resolve()).parts[0].startswith('t634-') and not out.exists(), 'Fresh var/t634-* output required')
    out.mkdir(parents=True,exist_ok=False); run = Run(a,source,reference,out); run.save(); result = run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','swap_roundtrip_confirmed','ended_offline','root_action_required','error')}))
    return result


if __name__ == '__main__': raise SystemExit(main())
