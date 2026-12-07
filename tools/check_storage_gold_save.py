"""T520 root-only fixed post-T517 selected save observation, one fresh console.

Help/digest/preflight are offline: no credentials or registry access. Execution
uses pinned historical offline134 plus stopped-gateway/root attestations and a
read-only registry guard, NOT live HTTP or an acquired lock. No game actions,
arbitrary SQL/target parameters, mutation, retry or unknown-console takeover.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import check_storage_save as shared
import storage_gold_save_model as model

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from starter_reward_registry import _validate_registry, MAX_BYTES as REGISTRY_MAX_BYTES

configuration = shared.configuration
transport, prior = configuration.transport, configuration.prior
require, sha = prior.require, prior.sha
QUERY_PLAN, QUERIES = model.QUERY_PLAN, model.QUERIES
REMOTE = (shared.REMOTE_PREFIX + shared.REMOTE_RUNNER.replace('FIXED_PLAN', repr(QUERY_PLAN), 1)
          .replace('FRAME_BODY', configuration.NEW_ROWS, 1))
REPORT = 'docs/evidence/t517-gold-recovery-01/report.json'
REPORT_SHA = '5b8cc272bc8fea3d57e457589ce2ee821cbab7d72c0ccca5799d238e31e00a89'
ROOT_PROOF = 'docs/evidence/t517-root-verification.json'
ROOT_PROOF_SHA = 'a4559a432ce6fee1a8cf77ff72a245c81c54b5948565e00b51e3bcf3551a2eef'
BASELINE_COMMIT = 'bd05fd5edf7aed3ab0e48108e1144098423a3c94'
OFFLINE_EPOCH, CLOSE_EPOCH = 134, 133
NORMAL_CLOSE = dict(epoch=133, complete=True, roles=['login', 'manager', 'zone'])
REGISTRY = 'var/starter-reward-characters/registry.json'
OWN = ('tools/check_storage_gold_save.py', 'tests/unit/test_storage_gold_save_driver.py',
       'docs/tasks/T520-storage-gold-save-driver.md')
SOURCE_NAMES = tuple(sorted(set(configuration.SOURCE_NAMES) | set(shared.OWN) | set(OWN) | {
    'tools/storage_stack_save_model.py', 'tests/unit/test_storage_stack_save_model.py',
    'tools/storage_gold_save_model.py', 'tests/unit/test_storage_gold_save_model.py',
    'docs/tasks/T518-storage-gold-save-model.md',
    'docs/tasks/T505-stack-save-model.md', REPORT, ROOT_PROOF,
    'gateway/starter_reward_registry.py', 'gateway/starter_reward_journal.py',
    'gateway/durable_json_store.py', 'gateway/settings.py', 'gateway/standalone.py',
    'gateway/starter_reward_session.py'}))
LIMITS = [
    'Fixed name1707120702/slot2/type0 resolves account only inside SQL; no account key output.',
    'Only T505 eleven bounded SELECTs; shared-account warehouse is not character-private.',
    'Pinned T517 completed one withdraw100/recovery; P9100/S4199999900, bag2x10, empty warehouse.',
    'Root exclusivity, stopped owned gateway and unchanged assets are attestations, not locks or process checks.',
    'Offline134/close133 file is pinned historical T517 terminal state, NOT a live HTTP offline sample.',
    'Read-only registry134/ready and unchanged bytes cannot prove no external login or writer.',
    'Root must check owned gateway PID and five ports before execution; this tool never starts a gateway.',
    'One fresh console, each dispatch checkpointed and numeric result saved before validation; no retry.',
    'Provisional until all eleven steps and normal console logout; unknown logout requires root action.',
    'Only selected fields observed; no full inventory/pet save, atomic snapshot, queue barrier or crash durability.',
    'Timestamps are real observations, not exact comparisons; unsigned serials are decimal strings.',
    'Ordinary item serial0 or repeats are valid; container addresses and positive character identity stay checked.'
]
observation, ReportWriter = shared.observation, shared.ReportWriter


def exact(left, right):
    """Type-sensitive JSON equality; True cannot impersonate 1."""
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def read_json(path, maximum, digest=None):
    with prior.no_symlink(path).open('rb') as source:
        raw = source.read(maximum + 1)
    require(len(raw) <= maximum and (digest is None or sha(raw) == digest), 'Bounded pinned bytes required')
    def reject(value):
        raise ValueError('Non-finite JSON refused')
    return json.loads(raw, object_pairs_hook=transport.unique_pairs, parse_constant=reject), sha(raw)


def ordinary(slot, count):
    return dict(slot=slot, item=8115, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def validate_offline(state):
    require(type(state) is dict and state.get('mode') == 'standalone'
        and state.get('phase') == 'offline' and state.get('ready') is False
        and state.get('connected') is False and exact(state.get('epoch'), OFFLINE_EPOCH)
        and exact(state.get('retry'), 1)
        and all(key in state and state[key] is None for key in ('world', 'pending', 'character_selection')),
        'Actual T517 offline134/retry1 required')
    require(exact(state['transport'], dict(last_close=NORMAL_CLOSE, manager_login_result=None,
        zone_port=None, zone_connections=0, handoffs=[])), 'Complete normal close133 transport required')
    return state


def baseline(report, proof):
    """Pinned actual recovery is the baseline, never a new SQL or ACK claim."""
    require(report['tool'] == 'T517' and report['status'] == 'passed'
        and report['actual_game_server'] is True and report['synthetic_events'] is False
        and all(report[k] is True for k in ('ended_offline', 'normal_close_verified',
            'source_hashes_stable', 'attempted', 'final_budget_verified'))
        and report['root_action_required'] is False and report['boundary_failure'] is None
        and report['commit_start'] == report['commit_end'] == BASELINE_COMMIT
        and report['source_sha256_start'] == report['source_sha256_end'], 'Actual passed T517 required')
    balances = dict(carried=9100, stored=4199999900, total=4200009000)
    require(proof['status'] == 'verified_single_gold_withdraw_recovery'
        and proof['files_sha256']['report.json'] == REPORT_SHA
        and proof['source_commit'] == BASELINE_COMMIT
        and all(proof[k] is True for k in ('source_git_verified', 'source_current_verified',
            'full_public_only_gold_changed', 'pet_raw_exact', 'five_ports_free', 'owned_forward_wrapper_exited'))
        and proof['gateway_started'] is False
        and exact(proof['entry_epochs'], [132, 133]) and exact(proof['normal_close'], NORMAL_CLOSE)
        and exact(proof['balances'], balances)
        and all(exact(proof[k], v) for k, v in dict(offline_epoch=134, registry_epoch=134,
            registry_state='ready', wrapper_exit_code=0, old_receipt='unconfirmed/prior_session',
            gold_observed=True, stored_gold_observed=False).items()), 'Root proof differs')
    require(exact(report['f7_writes'], dict(open=2, withdraw=1))
        and exact(report['f7_completed_sends'], report['f7_writes'])
        and exact(report['read_attempts'], dict(open=2))
        and exact(report['zone_sends'], {'105': 2, '247': 3})
        and exact(report['send_epochs'], [132]) and exact(report['withdraw_retry'], 0)
        and exact(report['final_balances'], balances)
        and exact(report['close'], NORMAL_CLOSE), 'Single intent and complete normal close required')
    intent, cut = report['intent'], report['cut']
    request_id = proof['request_id']
    require(intent['request_id'] == request_id == '4790068c-ef5f-4eda-8a56-5186f0368686'
        and request_id not in report['prior_t514_request_ids'] and exact(intent['epoch'], 132)
        and intent['direction'] == 'withdraw' and exact(intent['amount'], 100)
        and exact(intent['expected_gold'], 9000) and exact(intent['expected_stored_gold'], 4200000000),
        'Fixed single withdraw100 intent required')
    pending = cut['operation']
    require(all(exact(pending[k], v) for k, v in dict(kind='storage_gold', request_id=request_id,
        direction='withdraw', amount=100, gold_before=9000, stored_gold_before=4200000000,
        expected_gold_after=9100, expected_stored_gold_after=4199999900, transfer_possible=True,
        gold_observed=True, stored_gold_observed=False, raw_result=None, status='pending', reason=None).items())
        and all(exact(pending[k], intent[k]) for k in ('epoch', 'session_id', 'generation', 'revision')),
        'Actual BE-only pending receipt required')
    old = dict(pending, status='unconfirmed', reason='incomplete_evidence', prior_session=True)
    require(exact(cut['epoch'], 132) and exact(cut['gold'], 9100) and cut['body_hex'] == 'be8c230000'
        and exact(cut['receive_sequence'], 19) and exact(cut['receive_sequence_before'], 18)
        and exact(cut['write_barrier'], 18)
        and cut['boundary'] == 'post_production_apply_before_next_buffered_frame'
        and exact(cut['storage']['state']['catalog']['stored_gold'], 4200000000),
        'Real BE-only cut required')
    require(exact(report['selections'], [dict(epoch=e, automatic=e == 133,
        protected_full_rows_unchanged=True, selected=dict(slot=2, name=model.NAME)) for e in (132, 133)]),
        'Exactly one same-role recovery required')
    steps = report['steps']
    names = ['complete_entry', 'before_withdraw', 'complete_recovery68_before_catalog',
             'current_two_balances_old_receipt_unconfirmed', 'late_timers_inert',
             'before_normal_close', 'final_offline']
    require([s['step'] for s in steps] == names, 'Complete T517 step sequence required')
    before = steps[1]['public']
    after = dict(before, player=dict(before['player'], gold=9100))
    require(exact(cut['public'], after) and exact(cut['inventory'], before['inventory']),
            'Only public gold may change')
    catalog = dict(unowned=0, pet_capacity=60, pets={}, item_capacity=60, items={}, stored_gold=4199999900)
    for index, step in enumerate(steps[:-1]):
        public = step['public']
        require(step['complete'] is True and step['ready'] is True and step['phase'] == 'online'
            and exact(step['epoch'], 132 if index < 2 else 133)
            and public['player']['name'] == model.NAME and exact(public['player']['gold'], 9000 if index < 2 else 9100)
            and exact(public['inventory']['pocket']['2'], ordinary(2, 10))
            and exact(public, before if index < 2 else after), 'Exact public assets before/after required')
        if index >= 2:
            require(exact(step['operation'], old) and exact(step['operations'], []), 'Old receipt must stay unconfirmed')
        if index >= 3:
            state = step['storage']['state']
            require(state['complete'] is True and exact(state['catalog'], catalog)
                and exact(state['item_details'], {}), 'Complete empty shared warehouse required')
    require(exact(steps[1]['storage']['state']['catalog'], dict(catalog, stored_gold=4200000000)),
            'Exact pre-withdraw catalog required')
    terminal = validate_offline(report['terminal_state'])
    require(terminal['storage_gold_operation'] is None and exact(terminal['storage_gold_operations'], [])
        and steps[-1]['operation'] is None and exact(steps[-1]['operations'], [])
        and exact(steps[-1]['last_connection_close'], NORMAL_CLOSE) and exact(steps[-1]['epoch'], 134)
        and steps[-1]['phase'] == 'offline' and steps[-1]['ready'] is False,
        'Complete final offline required; normal close clears old receipt')
    return dict(source_commit=BASELINE_COMMIT, request_id=request_id, old_receipt='unconfirmed/prior_session',
        entry_epochs=[132, 133], offline_epoch=134, normal_close=NORMAL_CLOSE,
        selected_bag=ordinary(2, 10), shared_items=[], gold=9100, stored_gold=4199999900,
        total_gold=4200009000, wire_capacity=60, sql_store_state=5)


def read_baseline():
    report, _ = read_json(ROOT/REPORT, transport.MAX_REPORT_BYTES, REPORT_SHA)
    proof, _ = read_json(ROOT/ROOT_PROOF, transport.MAX_REPORT_BYTES, ROOT_PROOF_SHA)
    return baseline(report, proof), report['terminal_state']


def read_offline(args, terminal):
    state, digest = read_json(args.offline_state, transport.MAX_REPORT_BYTES, args.offline_state_sha256)
    validate_offline(state)
    require(exact(state, terminal), 'Offline file must equal pinned full T517 terminal state')
    return digest


def persistent_epoch():
    """Same pure validator/epoch gate as T477 base.persistent_epoch; no store object."""
    value, digest = read_json(ROOT/REGISTRY, REGISTRY_MAX_BYTES)
    value = _validate_registry(value)
    require(value['epoch_state'] == 'ready' and value['epoch_high_water'] == OFFLINE_EPOCH,
            'Persistent registry must remain134/ready')
    return dict(epoch_high_water=OFFLINE_EPOCH, epoch_state='ready', sha256=digest)


def console_stream(credentials):
    return shared.ConsoleStream(credentials, remote=REMOTE)


def run_console(credentials, before_query, observe, result, checkpoint):
    return shared.run_console(credentials, before_query, observe, result, checkpoint,
                              query_plan=QUERY_PLAN, stream_factory=console_stream)


def source_fingerprints():
    result = {p: sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(result[REPORT] == REPORT_SHA and result[ROOT_PROOF] == ROOT_PROOF_SHA, 'Pinned evidence differs')
    return result


def verify_source_commit(commit, sources):
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}', commit), 'Full source commit required')
    def git(*args):
        result = subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, timeout=10)
        require(result.returncode == 0, 'Source Git check')
        return result.stdout
    require(git('rev-parse', 'HEAD').decode().strip() == commit, 'Source HEAD differs')
    require(set(sources) == set(SOURCE_NAMES), 'Source inventory differs')
    tracked = set(git('ls-files', '-z', '--', *SOURCE_NAMES).decode().split('\0'))
    require(set(sources) <= tracked, 'Tracked sources required')
    for name, digest in sources.items():
        require(sha(git('show', commit+':'+name)) == digest, 'Committed bytes differ')



def inspect_save(result, args, sources, terminal, checkpoint=lambda:None):
    credentials = {};data={};metadata=[]
    def guard():
        require(source_fingerprints() == sources, 'Source drift')
        p = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],capture_output=True, timeout=10)
        require(p.returncode == 0 and p.stdout.decode().strip() == args.source_commit, 'Source HEAD drift')
    def sample():
        guard()
        read_offline(args, terminal)
        registry = persistent_epoch()
        if 'registry_before' in result:
            require(registry == result['registry_before'], 'Persistent registry bytes drift')
        else:
            result['registry_before'] = registry
        guard()
        result.setdefault('local_guard_samples', []).append(dict(registry,
            checked_utc=datetime.now(timezone.utc).isoformat(), offline_file_sha256=args.offline_state_sha256))
    def before_query(index,step):
        sample()
        result.update(query_step=step,queries_dispatched=index+1)
        checkpoint()  # Consume and persist BEFORE permitting actual dispatch.
    def observe(index,step,frame,value):
        result.setdefault('step_observations',{})[step]=observation(step,frame,value)
        checkpoint()  # Preserve successful SQL before any local gate or logout.
        sample()
        require(frame=='complete','Complete result frame required')
        data[step]=value
        if step=='tables':model.validate_tables(value)
        elif step in ('storage_schema','role_schema'):
            tables=('u_store','u_store_item') if step=='storage_schema' else ('u_hero','u_item')
            metadata.extend(model.validate_metadata(value,tables))
            result['metadata']=metadata
        elif step=='identity_before':model.identity(value)
        elif step=='counts_before':model.counts(value)
        elif step=='identity_after':
            result['comparison']=model.compare(data)
            result['comparison_provisional_until_normal_logout']=True
        checkpoint()
    try:
        verify_source_commit(args.source_commit, sources)
        sample();checkpoint()
        credentials=prior.load_credentials(args.setup_doc)
        run_console(credentials,before_query,observe,result,checkpoint)
        sample()
        require(result.get('console_completed_steps')==len(QUERY_PLAN) and result['console_logged_out'] is True,
                'One complete normal console session')
        result.update(status='selected_fields_observed',
            selected_fields_match=result['comparison']['state']=='compared_fields_match',
            comparison_provisional_until_normal_logout=False,inspection_complete=True,source_sha256_end=sources)
        checkpoint()
    finally:credentials.clear()



def argument_parser():
    parser = prior.SafeParser(description=__doc__, allow_abbrev=False)
    for name in ('print-source-digest', 'read-only', 'exclusive-root-lease', 'gateway-stopped',
                 'baseline-unchanged-attested', 'execute-fixed-query', 'preflight-only'):
        parser.add_argument('--'+name, action='store_true')
    for name in ('source-commit', 'source-digest', 'offline-state-sha256'):
        parser.add_argument('--'+name)
    for name in ('setup-doc', 'output', 'offline-state'):
        parser.add_argument('--'+name, type=Path)
    return parser


def main(argv=None):
    try:
        raw = list(sys.argv[1:] if argv is None else argv)
        flags = [v.split('=', 1)[0] for v in raw if v.startswith('--')]
        require(len(flags) == len(set(flags)), 'Duplicate options')
        args = argument_parser().parse_args(raw)
        if args.print_source_digest:
            require(not any(v for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed digest mode')
            print(prior.source_digest(source_fingerprints()))
            return 0
        require(all(v for k, v in vars(args).items() if k not in ('print_source_digest', 'preflight_only')),
                'All root opt-ins required')
        require(all(re.fullmatch('[0-9a-f]{64}', v) for v in (args.source_digest, args.offline_state_sha256)),
                'Source and offline SHA format')
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)  # Path check only, never read credentials in preflight.
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed source digest')
        verify_source_commit(args.source_commit, sources)
        selected_baseline, terminal = read_baseline()
        read_offline(args, terminal)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed', network_access=False,
                credentials_loaded=False, registry_access=False, output_created=False)))
            return 0
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T520', schema_version=1, status='running', read_only=True,
        fixed_target=dict(name=model.NAME, slot=model.SLOT, type=0), baseline=selected_baseline,
        baseline_report_sha256=REPORT_SHA, baseline_root_proof_sha256=ROOT_PROOF_SHA,
        baseline_unchanged_attested=True, exclusive_root_lease_attested=True, gateway_stopped_attested=True,
        fixed_selects_authorized=True, lock_acquired=False, source_commit=args.source_commit,
        source_digest=args.source_digest, source_sha256_start=sources,
        offline_evidence=dict(kind='pinned_historical_T517_terminal', epoch=134, close_epoch=133,
                             retry=1, sha256=args.offline_state_sha256, live_http_sample=False),
        selected_fields_match=False, inspection_complete=False,
        comparison_provisional_until_normal_logout=True, console_logged_out=True,
        queries_dispatched=0, maximum_queries=len(QUERY_PLAN), query_sha256=[sha(q.encode()) for q in QUERIES],
        retries=0, game_actions=False, service_process_access=False, gateway_access=False,
        persistence='partial_field_observation', limits=LIMITS, maximum_console_sessions=1,
        console_sessions_started=0, console_completed_steps=0, root_action_required=False,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    writer = ReportWriter(output)
    try:
        writer.write(result)
        with prior.total_deadline():
            inspect_save(result, args, sources, terminal, lambda:writer.write(result))
    except Exception:
        result.update(status='failed', error='inspection_failed', selected_fields_match=False,
                      inspection_complete=False, comparison_provisional_until_normal_logout=True)
    result['root_action_required'] = result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        writer.write(result)
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'selected_fields_match', 'console_logged_out', 'root_action_required')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
