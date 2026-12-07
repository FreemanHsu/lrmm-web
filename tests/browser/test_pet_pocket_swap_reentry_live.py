"""T308 PREPARED ONLY: one root-owned passive entry after the completed T304 swap.

No swap/move, restore, rewards, consumption, retry, fresh start, SQL, console,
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
HISTORY = {
    passive.PRIOR: ('f002a6ab63fdd096348f9d1b01b50c610f0ff525', 'tests/browser/test_pet_pocket_move_live.py'),
    swap.REENTRY: ('5cc6d9f19eb6b98d214b850eb608cb7f813b7878', 'tests/browser/test_pet_pocket_reentry_live.py'),
    PRIOR: ('367c3fd61a8b66cd96c7a884d841bc122fb644dd', 'tests/browser/test_pet_pocket_swap_live.py'),
}


def hashes():
    result = swap.hashes()
    for name in (*OWN, PRIOR):
        result[name] = hashlib.sha256(creation.read_regular(ROOT/name,128*1024*1024)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T304 bytes changed')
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


class Run(base.Run):
    # Reuse bounded read transport, real HTTP-body fingerprints, wait and close
    # identities. No T292/T266 normal or action guard is ever invoked.
    def __init__(self,*args,prior,**kwargs):
        require(not kwargs.get('fresh_start',False), 'T308 requires a normally closed session')
        super().__init__(*args,**kwargs)
        require(type(self.offline_epoch) is int and self.offline_epoch >= 20
                and self.close_epoch == self.offline_epoch-1 and self.prior_zones == 1,
                'Post-swap normal offline20/close19 or later required')
        self.prior = copy(prior)
        self.budget = reentry.Once()
        self.report.update(tool='T308', observation_only=True, read_only_service=False,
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

    def cleanup(self):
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
    for name in ('exclusive-root-lease','allow-passive-reentry','print-source-digest'):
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
            and type(args.expected_close_epoch) is int and args.expected_close_epoch > 0
            and args.expected_zone_connections == 1, 'Root lease/passive-only/normal prior close attestation required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest), 'Frozen source required')
    reward.close_identity(args.expected_close_epoch,args.expected_offline_epoch-1,args.expected_zone_connections)
    source,head = hashes(),selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    move.ui_sources(source)
    tracked = tool_tree_sources(source,head)
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
    prior = pinned_prior()
    historical = historical_sources(prior)
    old_hash = reentry.pinned_creation()
    require(old_hash == prior['protected_full_public_row_sha256'], 'Original full old lobby identity differs')
    out = fresh_output(args.output)
    out.mkdir(parents=True,exist_ok=False)
    run = Run(out,source,head,old_hash,args.expected_offline_epoch,args.expected_close_epoch,
              args.expected_zone_connections,args.loaded_gateway_commit,loaded,prior=prior)
    run.report['tool_tracked_tree_sha256'] = tracked
    run.report['historical_tracked_tree_sha256'] = historical
    return run.execute()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        raise SystemExit(1)
