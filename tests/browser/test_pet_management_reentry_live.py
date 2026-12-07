"""T369: one root-owned normal UI entry after T359, complete read-only comparison.

Import/help/digest are offline. No management, scroll, reward, movement, battle,
fault injection, refresh, quiet-wait repetition, SQL or process control.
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
_spec = importlib.util.spec_from_file_location('t369_management', Path(__file__).with_name('test_pet_management_live.py'))
management = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(management)
base, observe, reward, reentry = management.base, management.observe, management.reward, management.reentry
selection, creation, helper = management.selection, management.creation, management.helper
require, digest, copy, safe_error, ORIGIN = management.require, management.digest, management.copy, management.safe_error, management.ORIGIN
PRIOR = 'docs/evidence/t359-pet-management-live-01/report.json'
PRIOR_SHA = '480b5ac73273481e78f6ce45c674a54db407b7d75c751ff3818c2441358bb3a0'
OWN = ('tests/browser/test_pet_management_reentry_live.py', 'tests/unit/test_pet_management_reentry_harness.py',
       'docs/tasks/T369-pet-management-reentry.md')
OPERATION_SHA = management.OPERATION_SHA
REQUIRED_STATIC = management.REQUIRED_STATIC
NORMALIZED_FIELDS = ['epoch', 'player.entity_id', 'pets.*.generation']


def hashes():
    result = management.hashes()
    for name in (*OWN, PRIOR):
        result[name] = hashlib.sha256(creation.read_regular(ROOT/name,128*1024*1024)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T359 bytes changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def tool_tree_sources(source, commit):
    result = management.tool_tree_sources(source,commit)
    require(set(OWN)|{PRIOR} <= result.keys(), 'Frozen tree lacks T369 and T359 evidence')
    return result


def stable_public(public):
    management.ordinary_public(public)
    result = copy(public)
    result.pop('epoch'); result['player'].pop('entity_id')
    require(set(result['pets']) == {f'1:{slot}' for slot in (0,2,3,4,5,19)}, 'Six post-recall pockets required')
    generations = set()
    for key,row in result['pets'].items():
        raw = management.packet_row(row)
        require(raw[:2] == bytes((1,row['slot'])) and key == f"1:{row['slot']}", 'Actual pocket address differs')
        require(row['generation'] not in generations, 'Duplicate pet generation')
        generations.add(row.pop('generation'))
    return result


def compare_reentry(prior, current):
    """Both sides must be new full 67 records, never 8E converted projections.

    T359 after_public already contains the new recalled slot0 packet. Unlike
    T215's A4 projection, no byte substitutions are justified. In particular,
    retain and compare all eight own-duration bytes92..99; an actual change is
    evidence of a failed comparison, not permission to normalize it away.
    """
    require(current['epoch'] > prior['epoch'], 'New entry must follow T359')
    require(digest(stable_public(prior)) == digest(stable_public(current)), 'Complete post-recall assets differ')
    return dict(matches=True, normalized_fields=NORMALIZED_FIELDS, full_pet_bytes_per_record=120,
                pet_slots=[0,2,3,4,5,19], slot1_empty=True, raw_byte_exclusions=[],
                database_persistence_verified=False, permanent_pet_identity_inferred=False)


def pinned_prior(raw=None):
    raw = creation.read_regular(ROOT/PRIOR,4*1024*1024) if raw is None else raw
    require(type(raw) is bytes and len(raw) <= 4*1024*1024
            and hashlib.sha256(raw).hexdigest() == PRIOR_SHA, 'Pinned T359 SHA differs')
    report = json.loads(raw,object_pairs_hook=creation.unique_pairs)
    require(report['tool'] == 'T359' and report['status'] == 'observed'
            and report['outcome'] == 'summoned_then_recalled' and report['synthetic_events'] is False
            and report['errors'] == [] and all(report[k] is True for k in
            ('actual_game_server','ended_offline','summoned','recalled','bounded_management_confirmed',
             'other_assets_unchanged','original_reward_unchanged','source_hashes_stable','assets_stable')),
            'Actual completed T359 required')
    require(report['closes'] == [dict(epoch=41,complete=True,roles=['login','manager','zone'])]
            and report['after_public']['epoch'] == 41
            and digest(report['after_public']) == digest(report['last_public'])
            and report['original_reward_operation_sha256'] == report['original_reward_operation_sha256_after'] == OPERATION_SHA,
            'Pinned prior final assets/closure/reward differ')
    stable_public(report['after_public'])
    return report


def audit_packets(state, *, selected=False, complete=False):
    return management.audit(state,False,False,selected=selected,complete=complete)


def validate_report(report):
    """Offline semantic validation; caller must separately pin actual file SHA.

    Does not read a journal, connect, claim SQL evidence or turn a failed run
    into an observed one. Useful to later root-owned save inspection tools.
    """
    require(report.get('tool') == 'T369' and report.get('status') == 'observed'
            and report.get('errors') == [] and report.get('synthetic_events') is False
            and report.get('root_action_required') is not True and 'cleanup_error' not in report
            and all(report.get(k) is True for k in ('actual_game_server','observation_only','ended_offline',
                'passive_reentry_matches','original_reward_unchanged','source_hashes_stable','assets_stable')),
            'Successful actual T369 required')
    prior = pinned_prior()
    require(report['prior_report'] == PRIOR and report['prior_report_sha256'] == PRIOR_SHA
            and digest(report['prior_after_public']) == digest(prior['after_public']), 'Fixed T359 predecessor differs')
    comparison = compare_reentry(prior['after_public'],report['reentry_public'])
    require(digest(report['comparison']) == digest(comparison)
            and digest(report['reentry_public']) == digest(report['last_public']), 'Final comparison changed')
    epoch = report['reentry_public']['epoch']
    require(report['closes'] == [dict(epoch=epoch,complete=True,roles=['login','manager','zone'])]
            and [r['path'] for r in report['requests'] if r['method']=='POST'] ==
                ['/api/login','/api/characters/select','/api/logout'], 'Normal three-POST sequence required')
    reward.validate_closed(report['last_terminal_state'],epoch,epoch,1)
    audit_packets(report['last_terminal_state'],selected=True,complete=True)
    require(report['original_reward_operation_sha256'] == report['original_reward_operation_sha256_after'] == OPERATION_SHA
            and digest(report['original_receipt_before']) == digest(report['original_receipt_last']) == digest(prior['original_receipt_before']),
            'Original reward changed')
    source = report['source_sha256_start']
    require(source == report['source_sha256_end'] and digest(source) == report['source_digest']
            and type(report['commit_start']) is str and re.fullmatch('[0-9a-f]{40}',report['commit_start'])
            and report['commit_start'] == report['commit_end'], 'Frozen source envelope differs')
    return comparison


class Run(base.Run):
    def __init__(self,*args,prior,**kwargs):
        super().__init__(*args,**kwargs)
        self.prior = copy(prior)
        self.budget = reentry.Once()
        self.report.update(tool='T369',observation_only=True,read_only_service=False,
            first_grant=False,moved=False,revived=False,summoned=False,recalled=False,
            expected_uid=1,uid_is_root_attestation=True,persistence_verified=False,
            prior_report=PRIOR,prior_report_sha256=PRIOR_SHA,prior_after_public=copy(prior['after_public']),
            normalized_fields=NORMALIZED_FIELDS,actual_loaded_static_sha256=self.report['assets'],
            limits=['One normal login/slot1/type0/name1707120701, complete passive entry and normal logout.',
                    'No asset action, movement, battle, reward, resync, refresh, quiet-wait repetition, SQL or automatic retry.',
                    'Failure cleanup uses the existing 4MiB helper, same-owner checks and a single shared close budget.',
                    'All six 120B records remain exact, including own-duration bytes92..99; no generated packets.',
                    'Root attests loaded process; actual static HTTP bodies are hashed independently.',
                    'Successful actual reentry observation is not SQL persistence or permanent pet identity.'])
        for key in ('target_resource','mode','walks','npc_observations','exact_target_fee_verified'):
            self.report.pop(key,None)

    capture_owned_observation = management.Run.capture_owned_observation
    cleanup = management.Run.cleanup

    def state(self):
        state = super().state()
        self.capture_owned_observation(state)
        # Preserve final public transport evidence before close validation, also
        # on failed/uncertain cleanup. No config/token or arbitrary world dump.
        if helper.is_offline(state):
            self.report['last_terminal_state'] = {k:copy(state.get(k)) for k in
                ('mode','epoch','retry','phase','connected','ready','world','character_selection',
                 'pending','transport','packet_counts')}
            self.save()
        return state

    def journal(self,epoch):
        operation, raw_hash = super().journal(epoch)
        require(digest(operation) == OPERATION_SHA, 'Original reward changed')
        return operation, raw_hash

    def inspect(self,state):
        self.capture_owned_observation(state)
        base.owner(state,self.epoch)
        audit_packets(state,selected=self.stage != 'login')
        if state.get('phase') == 'online' and state.get('ready') is True:
            current = management.current_assets(state,self.epoch)
            self.report['last_public'] = current
            self.save()  # Keep actual differences, never normalize stored state.
            management.idle(state)
            self.report['comparison'] = compare_reentry(self.prior['after_public'],current)
            if self.baseline is not None:
                require(digest(current) == digest(self.baseline), 'Same-entry assets changed')
            receipt = base.original_receipt(state)
            self.report['original_receipt_last'] = receipt
            require(digest(receipt) == digest(self.prior['original_receipt_before']), 'Original receipt changed')
        return state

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
        self.baseline = management.current_assets(s,self.epoch)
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
        self.page.locator('[data-panel-target="pets-panel"]').click()
        self.page.wait_for_function('()=>document.getElementById("pets-panel").hidden===false')
        shot = self.out/'01-reentry-pets.png'
        self.page.locator('#pets-panel').screenshot(path=str(shot),timeout=5000)
        self.report['screenshots'].append(dict(file=shot.name,sha256=hashlib.sha256(shot.read_bytes()).hexdigest(),kind='own_pet_panel'))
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
                pinned_prior()
                require(all(hashlib.sha256(creation.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')),128*1024*1024)).hexdigest() == h
                            for p,h in self.report['assets'].items()), 'Loaded static bytes changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error:
                self.report.update(status='failed',source_hashes_stable=False,source_error=safe_error(error))
            if not self.report['ended_offline'] or self.report['errors']:
                self.report['status'] = 'failed'
            if self.report['status'] == 'observed':
                try:
                    validate_report(self.report)
                except BaseException as error:
                    self.report.update(status='failed',final_validation_error=safe_error(error))
            self.report['finished_utc'] = datetime.now(timezone.utc).isoformat()
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path = ROOT/value
    require(not any(p.is_symlink() for p in (path,*path.parents)), 'Output symlink refused')
    out = path.resolve()
    require(out.parent == ROOT/'var' and re.fullmatch(r't369-pet-management-reentry-[A-Za-z0-9_-]+',out.name)
            and not out.exists(), 'Fresh dedicated T369 output required')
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
        print(digest(hashes())); return 0
    require(args.exclusive_root_lease and args.allow_passive_reentry and args.output
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch >= 42
            and type(args.expected_close_epoch) is int and args.expected_close_epoch == args.expected_offline_epoch-1
            and args.expected_zone_connections == 1, 'Root lease and normal complete close required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest), 'Frozen source required')
    source,head = hashes(),selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    tracked = tool_tree_sources(source,head)
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
    prior = pinned_prior()
    old_hash = reentry.pinned_creation()
    require(old_hash == prior['protected_full_public_row_sha256'], 'Protected full lobby identity differs')
    out = fresh_output(args.output); out.mkdir(exist_ok=False)
    run = Run(out,source,head,old_hash,args.expected_offline_epoch,args.expected_close_epoch,
              args.expected_zone_connections,args.loaded_gateway_commit,loaded,prior=prior)
    run.report['tool_tracked_tree_sha256'] = tracked
    return run.execute()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        raise SystemExit(1)
