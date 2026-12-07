"""T308 PREPARED ONLY: one root-owned passive entry after the completed T304 swap.

No swap/move, restore, rewards, consumption, automatic reentry, SQL, console,
process control or synthetic events. Import/help/digest do not execute a session.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t308_swap_helpers', Path(__file__).with_name('test_pet_pocket_swap_live.py'))
swap = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(swap)
passive, move, base = swap.passive, swap.move, swap.base
observe, reward, menu, reentry = swap.observe, swap.reward, swap.menu, swap.reentry
selection, creation, helper = swap.selection, swap.creation, swap.helper
require, digest, copy, safe_error, ORIGIN = swap.require, swap.digest, swap.copy, swap.safe_error, swap.ORIGIN
PRIOR = 'docs/evidence/t304-pet-pocket-swap-live-01/report.json'
PRIOR_SHA = '6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1'
OPERATION_SHA = passive.OPERATION_SHA
REQUIRED_STATIC, NORMALIZED_FIELDS = passive.REQUIRED_STATIC, passive.NORMALIZED_FIELDS
OWN = ('tests/browser/test_pet_pocket_swap_reentry_live.py',
       'tests/unit/test_pet_pocket_swap_reentry_driver.py')
FAILURE = 'docs/evidence/t308-pet-pocket-swap-reentry-live-01/report.json'
CANCEL = 'docs/evidence/t312-retry-lobby-close/cancel-report-failed-validator.json'
CLOSURE = 'docs/evidence/t312-retry-lobby-close/closure-observed.json'
BRIDGE_PINS = {
    FAILURE: '2fcbacb9a8501b2fa2188c22fa07de279fcff067c03330594b3dfaa110df8776',
    CANCEL: '8faf63db14a69e25b7340351a9b68297a62537341cd91f8845bea39fa869dfd7',
    CLOSURE: '1d5e0113a1cf304c622fe14d9ffe97ef9893402733f491821cd50d69ca32d685',
}
FAILURE_COMMIT = 'cb128af42f9782cfb3342bbd5e36dae5d8fb1088'
BRIDGE_COMMIT = '185d7fd6899af93e6298f64832d208e310de8d76'
RETRY_NEW_ROW = dict(slot=1,name='1707120701',type=0,level=1,stats=[8569,0,0],
                     status=0,status_time=604800,pets=[])
HISTORY = {
    passive.PRIOR: ('f002a6ab63fdd096348f9d1b01b50c610f0ff525', 'tests/browser/test_pet_pocket_move_live.py'),
    swap.REENTRY: ('5cc6d9f19eb6b98d214b850eb608cb7f813b7878', 'tests/browser/test_pet_pocket_reentry_live.py'),
    PRIOR: ('367c3fd61a8b66cd96c7a884d841bc122fb644dd', 'tests/browser/test_pet_pocket_swap_live.py'),
}


def hashes():
    result = swap.hashes()
    for name in (*OWN, PRIOR, *BRIDGE_PINS):
        result[name] = hashlib.sha256(creation.read_regular(ROOT/name,128*1024*1024)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T304 bytes changed')
    require(all(result[k] == v for k,v in BRIDGE_PINS.items()), 'Pinned retry bridge bytes changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def tool_tree_sources(source, commit):
    result = swap.tool_tree_sources(source,commit)
    require(set(OWN)|{PRIOR} <= result.keys(), 'Frozen tree lacks T308 or T304 evidence')
    return result


def historical_sources(prior):
    """Read historical Git blobs, never compare historical docs to current disk."""
    history = swap.pinned_history()
    reports = {passive.PRIOR:history['prior'], swap.REENTRY:history['reentry'], PRIOR:prior}
    result = {swap.SAVE:swap.historical_save_sources(history['save'])}
    for name, (commit, required) in HISTORY.items():
        report = reports[name]
        source = report['source_sha256_start']
        require(source and source == report['source_sha256_end']
                and report['commit_start'] == report['commit_end'] == commit
                and digest(source) == report['source_digest'], 'Historical source envelope differs')
        names = observe.subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines()
        tracked = {}
        for path in sorted(set(names)&set(source)):
            raw = observe.subprocess.check_output(['git','show',commit+':'+path],cwd=ROOT)
            require(hashlib.sha256(raw).hexdigest() == source[path], 'Historical Git blob differs')
            tracked[path] = source[path]
        require(required in tracked and tracked == report['tool_tracked_tree_sha256'],
                'Historical tracked source coverage differs')
        result[name] = tracked
    return result


def stable_public(public):
    value = passive.stable_public(public)
    require(value['pets']['1:3']['resource'] == 208 and value['pets']['1:19']['resource'] == 341,
            'Completed T304 addresses required')
    return value


def compare_reentry(prior, current):
    require(current['epoch'] > prior['epoch'], 'New entry must follow historical swap')
    require(digest(stable_public(prior)) == digest(stable_public(current)), 'Post-swap full public differs')
    return dict(matches=True, normalized_fields=NORMALIZED_FIELDS, full_pet_bytes_per_record=120,
                non_address_bytes_per_record=118, pet_slots=[1,2,3,4,5,19], slot0_empty=True,
                database_persistence_verified=False, permanent_pet_identity_inferred=False)


def audit_packets(state, *, selected=False, complete=True):
    counts = reentry.audit_packets(state,selected=selected,complete=complete)
    require(counts.get('zone:receive:145',0) == 0, 'No pet deletion permitted')
    for opcode, maximum in ((102,1),(103,6),(104,1)):
        count = counts.get(f'zone:receive:{opcode}',0)
        require(count <= maximum and (not complete or not selected or count == maximum),
                'Exactly one full six-pet entry required')
    return counts


def pinned_prior(raw=None):
    raw = creation.read_regular(ROOT/PRIOR,4*1024*1024) if raw is None else raw
    require(type(raw) is bytes and len(raw) <= 4*1024*1024
            and hashlib.sha256(raw).hexdigest() == PRIOR_SHA, 'Pinned T304 report SHA differs')
    report = json.loads(raw,object_pairs_hook=creation.unique_pairs)
    history = swap.pinned_history()
    require(report['tool'] == 'T304' and report['status'] == 'observed' and report['errors'] == []
            and all(report[k] is True for k in ('actual_game_server','ended_offline','bounded_swap_confirmed',
                'other_assets_unchanged','original_reward_unchanged','source_hashes_stable','assets_stable','cancel_zero_post'))
            and report['synthetic_events'] is False and report['fresh_start_attested'] is False
            and report['closes'] == [dict(epoch=19,complete=True,roles=['login','manager','zone'])]
            and report['original_reward_operation_sha256'] == report['original_reward_operation_sha256_after'] == OPERATION_SHA,
            'Actual closed T304 swap required')
    require([r['path'] for r in report['requests'] if r['method'] == 'POST'] ==
            ['/api/login','/api/characters/select','/api/pets/move','/api/logout'], 'T304 paths differ')
    before, after = report['before_public'], report['after_public']
    passive.compare_reentry(history['reentry']['reentry_public'],before)
    require(before['epoch'] == after['epoch'] == 19 and digest(before) == digest(report['before_move_public'])
            and digest(after) == digest(report['last_public']), 'T304 full before/after differ')
    swap.compare_assets(before,after,moved=True)
    stable_public(after)
    intent = swap.intent(report['move_intent'],19,before)
    proof = report['confirmation_evidence']
    expected = dict(kind='pet_pocket_move',request_id=intent['request_id'],source_slot=19,target_slot=3,
                    source_generation=before['pets']['1:19']['generation'],target_generation=before['pets']['1:3']['generation'],
                    epoch=19,status='confirmed')
    require(proof['receipt'] == expected and proof['source_record'] == after['pets']['1:19']
            and proof['target_record'] == after['pets']['1:3']
            and proof['non_address_bytes_preserved_per_record'] == 118
            and proof['raw_wire_capture'] is False and proof['permanent_pet_identity_inferred'] is False,
            'T304 actual receipt/full records differ')
    context = report['swap_context']
    require(context['epoch'] == 19 and context['phase'] == 'online' and context['ready'] is True
            and context['connected'] is True and context['retry'] == 0 and context['pending'] is None,
            'Actual public swap context differs')
    # Use the archived public context directly. No assembled world/private snapshot.
    counts = swap.audit(context,True,complete=True)
    require(counts == proof['packet_counts_after'] and report['counts_before'] == proof['packet_counts_before'],
            'T304 counter evidence differs')
    swap.receive_deltas(counts,report['counts_before'])
    require(digest(report['original_receipt_before']) == digest(report['original_receipt_last'])
            == digest(history['reentry']['original_receipt_before'])
            and report['protected_full_public_row_sha256'] == history['reentry']['protected_full_public_row_sha256'],
            'Original receipt or protected lobby row differs')
    return report


def retry_chain(state, initial_epoch, old_hash, *, closed=False):
    """Pure, narrow proof. Never edit retry/epoch to satisfy a legacy validator."""
    retry = state.get('retry')
    require(type(initial_epoch) is int and initial_epoch > 0 and type(retry) is int
            and 1 <= retry <= 5, 'Finite positive owned retry required')
    epoch = initial_epoch+retry
    require(type(state.get('epoch')) is int and state['epoch'] == epoch+int(closed)
            and state.get('mode') == 'standalone' and state.get('ready') is False,
            'Retry chain epoch differs')
    for k,v in dict(world=None,map=None,latest=[],pending=None,transition=None,transitions=[],
                    dialog=None,creation_operation=None,creation_previous=None,creation_unavailable=False).items():
        require(k in state and type(state[k]) is type(v) and state[k] == v, 'Retry game/creation activity')
    require(reentry.exact_fields(state.get('creation_last_result'),reentry.CREATION_WATERMARK),
            'Retry creation watermark differs')
    base.unselected_receipts(state)
    rows = state.get('characters')
    require(type(rows) is list and len(rows) == 2 and digest(rows[0]) == old_hash
            and digest(rows[1]) == digest(RETRY_NEW_ROW), 'Retry full fixed character rows differ')
    counts = selection.counters(state)
    allowed = {f'login:{d}:{op}' for d,ops in [('send',(10,21,27)),('receive',(11,22,28))] for op in ops}
    allowed |= {f'manager:{d}:{op}' for d,ops in [('send',(0,2)),('receive',(0,2,7,9))] for op in ops}
    require(set(counts) <= allowed and all(0 < n <= (64 if k == 'manager:receive:9' else 1)
            for k,n in counts.items()) and counts.get('manager:receive:7') == 1
            and counts.get('manager:send:2') == counts.get('manager:receive:2') == 1,
            'Retry contains unknown/select/create/Zone packets')
    close = dict(epoch=epoch if closed else epoch-1,complete=True,roles=['login','manager'])
    tr = state.get('transport')
    require(type(tr) is dict and set(tr) == {'last_close','zone_connections','zone_port','handoffs','manager_login_result'}
            and reentry.exact_fields(tr.get('last_close'),close)
            and type(tr.get('zone_connections')) is int and tr['zone_connections'] == 0
            and tr.get('zone_port') is None and tr.get('handoffs') == [], 'Retry prior close/Zone differs')
    if closed:
        require(helper.is_offline(state) and state.get('character_selection') is None
                and tr.get('manager_login_result') is None, 'Retry chain not completely closed')
        return dict(initial_attempt_epoch=initial_epoch,retry=retry,close=copy(close),offline_epoch=state['epoch'])
    require(state.get('phase') == 'selecting' and state.get('connected') is True
            and type(tr.get('manager_login_result')) is int and tr['manager_login_result'] in (1,2),
            'Only authenticated retry lobby can be cancelled')
    lobby = state.get('character_selection')
    require(type(lobby) is dict and type(lobby.get('epoch')) is int and lobby['epoch'] == epoch
            and type(lobby.get('selection_id')) is int and lobby['selection_id'] > 0
            and lobby.get('status') == 'waiting' and digest(lobby.get('characters')) == digest(rows)
            and lobby.get('creation_previous') is None and lobby.get('creation_unavailable') is False
            and lobby.get('creation_operation') is None and lobby.get('creation_templates') is None
            and reentry.exact_fields(lobby.get('creation_last_result'),reentry.CREATION_WATERMARK),
            'Retry waiting selection identity differs')
    return dict(epoch=epoch,selection_id=lobby['selection_id'])


def pinned_retry_bridge(raws=None):
    reports = {}
    for name,sha in BRIDGE_PINS.items():
        raw = creation.read_regular(ROOT/name,4*1024*1024) if raws is None else raws[name]
        require(type(raw) is bytes and len(raw) <= 4*1024*1024 and hashlib.sha256(raw).hexdigest() == sha,
                'Pinned retry bridge differs')
        reports[name] = json.loads(raw,object_pairs_hook=creation.unique_pairs)
    failed,cancel,closure = (reports[k] for k in (FAILURE,CANCEL,CLOSURE))
    require(failed['tool'] == 'T308' and failed['status'] == 'failed' and failed['failed_stage'] == 'login'
            and failed['expected_offline_epoch'] == 20 and failed['ended_offline'] is False
            and failed['closes'] == [] and failed['original_reward_operation_sha256'] == OPERATION_SHA
            and failed['prior_report_sha256'] == PRIOR_SHA
            and [r['path'] for r in failed['requests'] if r['method'] == 'POST'] == ['/api/login'],
            'Only fixed unsuccessful login may bridge to fresh startup')
    require(cancel['tool'] == 'T312' and cancel['status'] == 'failed' and cancel['post_dispatched'] is True
            and cancel['root_exclusive_lease'] is True and cancel['failure_sha256'] == BRIDGE_PINS[FAILURE]
            and cancel['identity'] == dict(epoch=24,selection_id=7)
            and cancel['journal_before']['operation_sha256'] == OPERATION_SHA,
            'Actual one-shot T312 cancel evidence differs')
    old_hash = failed['protected_full_public_row_sha256']
    for key in ('before','before_dispatch'):
        require(retry_chain(cancel[key],21,old_hash) == cancel['identity'], 'Archived retry identity differs')
    require(cancel['before']['character_selection'] == cancel['before_dispatch']['character_selection'],
            'Archived selection drifted')
    for state in (cancel['after'],closure['state']):
        require(retry_chain(state,21,old_hash,closed=True) == dict(initial_attempt_epoch=21,retry=3,
                close=dict(epoch=24,complete=True,roles=['login','manager']),offline_epoch=25), 'Actual T312 close differs')
    require(closure['status'] == 'owned_lobby_closed' and closure['post_count'] == 0
            and closure['original_close_report_sha256'] == BRIDGE_PINS[CANCEL]
            and closure['original_operation_sha256'] == OPERATION_SHA, 'Independent closure bridge differs')
    return reports


def historical_retry_sources(reports):
    failed = reports[FAILURE]
    source = failed['source_sha256_start']
    require(source == failed['source_sha256_end'] and digest(source) == failed['source_digest']
            and failed['commit_start'] == failed['commit_end'] == FAILURE_COMMIT, 'Frozen T308 envelope differs')
    names = observe.subprocess.check_output(['git','ls-tree','-r','--name-only',FAILURE_COMMIT],cwd=ROOT,text=True).splitlines()
    tracked = {}
    for name in sorted(set(source)&set(names)):
        raw = observe.subprocess.check_output(['git','show',FAILURE_COMMIT+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == source[name], 'Frozen failed T308 blob differs')
        tracked[name] = source[name]
    require(set(OWN) <= tracked.keys() and tracked == failed['tool_tracked_tree_sha256'], 'Failed T308 source coverage differs')
    result = {FAILURE:tracked}
    for name,path in ((CANCEL,'tools/close_swap_reentry_retry_lobby.py'),(CLOSURE,'tools/verify_swap_retry_close.py')):
        raw = observe.subprocess.check_output(['git','show',BRIDGE_COMMIT+':'+path],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == reports[name]['source_sha256'], 'Frozen T312 helper differs')
        result[name] = {path:reports[name]['source_sha256']}
    return result


class Run(base.Run):
    # Reuse bounded read transport, real HTTP-body fingerprints, wait and close
    # identities. No T292/T266 normal or action guard is ever invoked.
    def __init__(self,*args,prior,fresh_after_retry_close=False,root_fresh_process_attested=False,**kwargs):
        require('fresh_start' not in kwargs, 'Generic fresh start is not an entry mode')
        require(type(fresh_after_retry_close) is bool and type(root_fresh_process_attested) is bool
                and root_fresh_process_attested == fresh_after_retry_close, 'Explicit root fresh process attestation required')
        super().__init__(*args,fresh_start=fresh_after_retry_close,**kwargs)
        if fresh_after_retry_close:
            self.retry_bridge = pinned_retry_bridge()
            require(type(self.offline_epoch) is int and self.offline_epoch > 25
                    and self.close_epoch is None and type(self.prior_zones) is int and self.prior_zones == 0,
                    'Fresh current watermark after closed T312 required')
            require(self.old_hash == self.retry_bridge[FAILURE]['protected_full_public_row_sha256']
                    and digest(prior['after_public']) == digest(self.retry_bridge[FAILURE]['prior_after_public'])
                    and prior['original_reward_operation_sha256'] == OPERATION_SHA,
                    'Fresh bridge differs from fixed swap/identity/reward')
        else:
            require(type(self.offline_epoch) is int and self.offline_epoch >= 20
                    and self.close_epoch == self.offline_epoch-1 and self.prior_zones == 1,
                    'Post-swap normal offline20/close19 or later required')
        self.prior = copy(prior)
        self.budget = reentry.Once()
        self.report.update(tool='T308', recovery_revision='T314',
            start_mode='fresh_after_retry_close' if self.fresh_start else 'normal_closed',
            root_fresh_process_attested=root_fresh_process_attested,
            retry_close_bridge_sha256=copy(BRIDGE_PINS) if self.fresh_start else None, observation_only=True, read_only_service=False,
            first_grant=False, moved=False, revived=False, summoned=False, expected_uid=1,
            uid_is_root_attestation=True, persistence_verified=False,
            prior_report=PRIOR, prior_report_sha256=PRIOR_SHA,
            prior_after_public=copy(prior['after_public']), normalized_fields=NORMALIZED_FIELDS,
            actual_loaded_static_sha256=self.report['assets'],
            limits=['One ordinary login/select, passive complete entry comparison and normal logout; three POSTs.',
                    'On failure only, an owned lobby cancel shares the single close budget with logout; every read revalidates ownership.',
                    'No move83/restore/reward/consumption/summon/revive/SQL/console/restart or automatic retry.',
                    'Only epoch, player.entity_id and pet generation normalize across entries; full 120B stays exact.',
                    'Loaded process provenance is root attestation; HTTP-body hashes are independently observed.',
                    'Matching reentry is visible post-swap retention, not SQL, atomic persistence or permanent pet identity.'])
        for k in ('target_resource','mode','walks','npc_observations','exact_target_fee_verified'):
            self.report.pop(k,None)

    def journal(self,epoch):
        operation, raw_hash = super().journal(epoch)
        require(digest(operation) == OPERATION_SHA, 'Fixed original reward operation changed')
        return operation, raw_hash

    def inspect(self,s):
        base.owner(s,self.epoch)
        audit_packets(s,selected=self.stage != 'login',complete=False)
        if s.get('phase') == 'online' and s.get('ready') is True:
            require(self.epoch > 19, 'Fresh post-swap entry required')
            current = reward.public_snapshot(s)
            self.report['last_public'] = current
            self.save()  # Preserve changed full own records even when comparison fails.
            base.public_assets(s,self.epoch)
            move.idle(s)
            self.report['comparison'] = compare_reentry(self.prior['after_public'],current)
            if self.baseline is not None:
                require(digest(current) == digest(self.baseline), 'Same-entry full public changed')
            receipt = base.original_receipt(s)
            self.report['original_receipt_last'] = receipt
            require(digest(receipt) == digest(self.prior['original_receipt_before']), 'Original reward receipt changed')
        return s

    def guard(self,route):
        req = route.request
        try:
            self.check_time()
            self.http_count += 1
            require(self.http_count <= 1200, 'Browser request budget exhausted')
            body = req.post_data_json if req.method == 'POST' else None
            path = urlsplit(req.url).path
            require(reentry.permitted_request(req.method,req.url,self.static,self.stage,self.owned,body,self.identity),
                    'Request outside passive allowlist')
            if req.method == 'POST':
                require(not self.report['errors'], 'Previous browser error')
                unchanged(self.source,self.head)
                s = self.state()
                if path == '/api/login':
                    self.offline_preflight(s)
                    op,_ = self.journal(self.offline_epoch)
                    require(digest(op) == digest(self.initial_operation), 'Reward changed before login')
                else:
                    self.inspect(s)
                if path == '/api/characters/select':
                    require(reentry.lobby(s,self.epoch,self.old_hash) == self.identity, 'Lobby changed')
                if path == '/api/logout':
                    self.capture_close(s)
                self.budget.claim(path)
                if path == '/api/login':
                    self.owned,self.report['ended_offline'],self.closed_epoch = True,False,None
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)))
                self.save()
            elif path in reentry.READ_API:
                self.report['requests'].append(dict(method='GET',path=path,stage=self.stage))
            route.continue_()
        except Exception as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)))
            self.save()
            route.abort()

    def cleanup_retry(self, current):
        # A retry chain is never eligible for gameplay or the generic logout helper.
        require(self.owned and self.budget.used <= {'/api/login','close'}
                and '/api/login' in self.budget.used and self.baseline is None
                and self.identity is None and self.close_observation is None
                and [r['path'] for r in self.report['requests'] if r['method'] == 'POST'] in
                    (['/api/login'],['/api/login','/api/characters/cancel']),
                'Retry cleanup requires only the initial login attempt')
        self.report['status'] = 'failed'
        if helper.is_offline(current):
            proof = retry_chain(current,self.epoch,self.old_hash,closed=True)
        else:
            require(self.budget.used == {'/api/login'} and
                    [r['path'] for r in self.report['requests'] if r['method'] == 'POST'] == ['/api/login'],
                    'Unknown prior close dispatch; never resend')
            identity = retry_chain(current,self.epoch,self.old_hash)
            self.report['retry_cleanup_before'] = copy(current)
            self.save()
            with self.opener.open(ORIGIN+'/api/config',timeout=5) as reply:
                require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/config','Cleanup config differs')
                raw = reply.read(65537)
            require(len(raw) <= 65536,'Cleanup config too large')
            token = json.loads(raw,object_pairs_hook=creation.unique_pairs).get('token')
            require(type(token) is str and bool(token),'Cleanup token missing')
            latest = self.state()
            if helper.is_offline(latest):
                proof = retry_chain(latest,self.epoch,self.old_hash,closed=True)
                require(proof['retry'] == current['retry'],'Retry changed after config')
            else:
                require(retry_chain(latest,self.epoch,self.old_hash) == identity
                        and latest['retry'] == current['retry']
                        and digest(latest['character_selection']) == digest(current['character_selection'])
                        and digest(latest['characters']) == digest(current['characters']), 'Retry lobby changed after config')
                unchanged(self.source,self.head)
                self.budget.claim('/api/characters/cancel')
                self.report['requests'].append(dict(method='POST',path='/api/characters/cancel',stage='cleanup',body=copy(identity)))
                self.report['retry_cleanup_before_dispatch'] = copy(latest)
                self.save()  # Budget/identity persist before uncertain dispatch.
                req = menu.urllib.request.Request(ORIGIN+'/api/characters/cancel',data=json.dumps(identity).encode(),
                    method='POST',headers={'Content-Type':'application/json','X-Bridge-Token':token})
                with self.opener.open(req,timeout=15) as reply:
                    require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/characters/cancel','Retry cancel HTTP failed')
                    reply.read(4096)
                after = self.state()
                self.report['retry_cleanup_after'] = copy(after)
                proof = retry_chain(after,self.epoch,self.old_hash,closed=True)
                require(proof['retry'] == current['retry'],'Retry changed during cancel')
        self.report['retry_cleanup_close'] = proof
        self.report['closes'].append(copy(proof['close']))
        self.owned,self.report['ended_offline'],self.closed_epoch = False,True,proof['offline_epoch']

    def cleanup(self):
        self.opener.end,self.opener.remaining = time.monotonic()+35,8
        current = self.state()
        if current.get('retry') != 0:
            return self.cleanup_retry(current)
        # T292 single owned-close path plus owner validation on EVERY helper read,
        # including its read after config. Never validate assets to permit closure.
        original_state = self.state
        def owned_read():
            s = original_state()
            if not helper.is_offline(s):
                base.owner(s,self.epoch)
                if s.get('character_selection') is not None and self.identity is not None:
                    require(all(s['character_selection'].get(k) == v for k,v in self.identity.items()), 'Cleanup selection changed')
            return s
        self.state = owned_read
        try:
            move.Run.cleanup(self)
        finally:
            self.state = original_state

    def normal(self):
        before = self.state()
        self.report['offline_preflight'],self.report['prior_close'] = self.offline_preflight(before)
        self.epoch = self.offline_epoch+1
        self.report['ended_offline'],self.closed_epoch = True,self.offline_epoch
        self.initial_operation,raw_hash = self.journal(self.offline_epoch)
        base.unselected_receipts(before)
        self.report.update(original_reward_operation_sha256=digest(self.initial_operation),journal_sha256_before=raw_hash)
        self.record('offline_before',before)
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context = self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.report['browser'] = dict(version=self.browser.version)
        self.page = context.new_page()
        self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',**safe_error(e))))
        self.page.on('response',self.response)
        self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.petUI&&!!window.characterSelectionUI&&!!window.worldPreview&&!!window.gameplay')
        self.stage = 'login'
        self.click('#character-login','/api/login')
        waiting = self.wait(lambda s:s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        base.unselected_receipts(waiting)
        self.identity = reentry.lobby(waiting,self.epoch,self.old_hash)
        self.capture_close(waiting)
        self.record('protected_lobby_identity',waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage = 'select'
        self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        with self.page.expect_response(lambda r:urlsplit(r.url).path == '/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status == 200,'Selection HTTP failed')
        s = self.wait(lambda s:s.get('phase') == 'online' and s.get('ready') is True)
        self.capture_close(s)
        self.baseline = base.public_assets(s,self.epoch)
        self.report['reentry_public'] = copy(self.baseline)
        # Actual public context only; never synthesize private owner/barriers.
        self.report['reentry_context'] = {k:copy(s[k]) for k in
            ('mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending') if k in s}
        if 'clock' in s['world']:
            self.report['reentry_context']['world_clock'] = copy(s['world']['clock'])
        self.report['current_starter_snapshot_available'] = False
        self.report['original_receipt_before'] = base.original_receipt(s)
        self.save()
        self.stage = 'observe'
        self.page.wait_for_function('v=>worldPreview.live.epoch===v.epoch&&worldPreview.live.ready&&petUI.world===gameplay.world&&!petUI.busy&&JSON.stringify(petUI.world.pets)===JSON.stringify(v.pets)',arg=dict(epoch=self.epoch,pets=self.baseline['pets']))
        self.inspect(self.state())
        audit_packets(s,selected=True,complete=True)
        require(REQUIRED_STATIC <= self.report['assets'].keys(), 'Actual required static response bodies absent')
        self.report['packet_counts_before_logout'] = selection.counters(s)
        self.stage = 'logout'
        self.click('#live-disconnect','/api/logout')
        ended = self.state()
        self.report['closes'].append(reward.validate_closed(ended,*self.close_observation))
        self.owned,self.report['ended_offline'],self.closed_epoch = False,True,ended['epoch']
        audit_packets(ended,selected=True,complete=True)
        base.unselected_receipts(ended)
        self.record('normally_closed',ended)
        final,raw_hash = self.journal(ended['epoch'])
        require(digest(final) == digest(self.initial_operation), 'Original reward changed')
        self.report.update(original_reward_operation_sha256_after=digest(final),journal_sha256_after=raw_hash)
        require([r['path'] for r in self.report['requests'] if r['method'] == 'POST'] ==
                ['/api/login','/api/characters/select','/api/logout'], 'Three POST sequence differs')
        require(any(r['path'] == '/api/events' and r['status'] == 200 for r in self.report['responses']), 'Actual SSE absent')
        self.report.update(status='observed',passive_reentry_matches=True,original_reward_unchanged=True)

    def execute(self):
        try:
            self.normal()
        except BaseException as error:
            self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage = 'cleanup'
                try:
                    self.cleanup()
                except BaseException as error:
                    self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:
                        getattr(obj,method)()
                    except BaseException as error:
                        self.report['errors'].append(dict(source='browser_cleanup',**safe_error(error)))
            if self.closed_epoch is not None and hasattr(self,'initial_operation'):
                try:
                    final,raw_hash = self.journal(self.closed_epoch)
                    require(digest(final) == digest(self.initial_operation), 'Original reward changed')
                    self.report.update(original_reward_operation_sha256_after=digest(final),journal_sha256_after=raw_hash,
                                       original_reward_unchanged=True)
                except BaseException as error:
                    self.report.update(status='failed',reward_integrity_error=safe_error(error))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(creation.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')),128*1024*1024)).hexdigest() == h
                            for p,h in self.report['assets'].items()), 'Loaded static bytes changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error:
                self.report.update(status='failed',source_hashes_stable=False,source_error=safe_error(error))
            if not self.report['ended_offline'] or self.report['errors']:
                self.report['status'] = 'failed'
            self.report['finished_utc'] = datetime.now(timezone.utc).isoformat()
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path = ROOT/value
    require(not any(p.is_symlink() for p in (path,*path.parents)), 'Output symlink refused')
    out = path.resolve()
    require(out.parent == ROOT/'var'/'t308' and re.fullmatch(r'pet-pocket-swap-reentry-[A-Za-z0-9_-]+',out.name)
            and not out.exists(), 'Fresh dedicated var/t308 output required')
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','allow-passive-reentry','print-source-digest',
                 'fresh-after-retry-close','root-fresh-process-attested'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','output'):
        p.add_argument('--'+name)
    for name in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections'):
        p.add_argument('--'+name,type=int)
    return p


def main(argv=None):
    import sys
    argv = list(sys.argv[1:] if argv is None else argv)
    flags = [s.split('=',1)[0] for s in argv if s.startswith('--')]
    require(len(flags) == len(set(flags)), 'Duplicate option refused')
    args = parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k != 'print_source_digest'), 'Digest cannot execute')
        print(digest(hashes()))
        return 0
    require(args.exclusive_root_lease and args.allow_passive_reentry and args.output
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch >= 20
            and ((args.fresh_after_retry_close and args.root_fresh_process_attested
                  and args.expected_offline_epoch > 25 and args.expected_close_epoch is None
                  and args.expected_zone_connections == 0)
                 or (not args.fresh_after_retry_close and not args.root_fresh_process_attested
                     and type(args.expected_close_epoch) is int and args.expected_close_epoch > 0
                     and args.expected_zone_connections == 1)), 'Root lease and exact start-mode attestation required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest), 'Frozen source required')
    if not args.fresh_after_retry_close:
        reward.close_identity(args.expected_close_epoch,args.expected_offline_epoch-1,args.expected_zone_connections)
    source,head = hashes(),selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    move.ui_sources(source)
    tracked = tool_tree_sources(source,head)
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
    prior = pinned_prior()
    historical = historical_sources(prior)
    bridge = pinned_retry_bridge() if args.fresh_after_retry_close else None
    if bridge is not None:
        require(set(BRIDGE_PINS) <= tracked.keys(), 'Frozen current tree lacks closure bridge')
        historical.update(historical_retry_sources(bridge))
    old_hash = reentry.pinned_creation()
    require(old_hash == prior['protected_full_public_row_sha256'], 'Original full old lobby identity differs')
    out = fresh_output(args.output)
    out.mkdir(parents=True,exist_ok=False)
    run = Run(out,source,head,old_hash,args.expected_offline_epoch,args.expected_close_epoch,
              args.expected_zone_connections,args.loaded_gateway_commit,loaded,prior=prior,
              fresh_after_retry_close=args.fresh_after_retry_close,
              root_fresh_process_attested=args.root_fresh_process_attested)
    run.report['tool_tracked_tree_sha256'] = tracked
    run.report['historical_tracked_tree_sha256'] = historical
    return run.execute()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        raise SystemExit(1)
