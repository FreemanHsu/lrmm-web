"""T310 root opt-in fixed post-T304/T308 selected-field SQL observation.

Import/help/digest are offline. No arbitrary SQL/target, game action, retry,
private snapshot fabrication, journal access or persistence-verification claim.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import sys
import check_pet_pocket_save as previous

import check_starter_reward_save as transport
import pet_pocket_swap_save_model as model

ROOT = Path(__file__).resolve().parents[1]
prior = transport.prior
require, sha = prior.require, prior.sha
QUERY_PLAN, QUERIES = transport.QUERY_PLAN, transport.QUERIES
run_console = transport.run_console
load_credentials = transport.load_credentials
strict_offline, expected_offline = transport.strict_offline, transport.expected_offline
total_deadline = transport.total_deadline
MAX_REPORT_AGE_SECONDS = transport.MAX_REPORT_AGE_SECONDS
PRIOR_SQL = 'docs/evidence/t300-pet-pocket-save-01.json'
SWAP = 'docs/evidence/t304-pet-pocket-swap-live-01/report.json'
# Actual root-frozen T308-02 and fresh-start evidence; never caller-selected.
REENTRY = 'docs/evidence/t308-pet-pocket-swap-reentry-live-02/report.json'
REENTRY_SHA = '2b4f27217198bd70da49a48ce7820a6bb0624fa95c5a45bd5b74ac5b3f1a6def'
REENTRY_COMMIT = 'ccb2f2c21d13cdfa33b93c6b254b965837dad84b'
REENTRY_OFFLINE_EPOCH = 28
REENTRY_CLOSE_EPOCH = 27
FRESH_BOOT = 'docs/evidence/t308-pet-pocket-swap-reentry-live-02/fresh-boot.json'
FRESH_BOOT_SHA = '933755c5afcaf8db65c767aef55da6a4c1935c4d8fc8e6d0b2a926e39e582249'
LOADED_COMMIT = 'ccb2f2c21d13cdfa33b93c6b254b965837dad84b'
OLD_LOADED_COMMIT = 'f002a6ab63fdd096348f9d1b01b50c610f0ff525'
SWAP_COMMIT = '367c3fd61a8b66cd96c7a884d841bc122fb644dd'
FAILURE = 'docs/evidence/t308-pet-pocket-swap-reentry-live-01/report.json'
CANCEL = 'docs/evidence/t312-retry-lobby-close/cancel-report-failed-validator.json'
CLOSURE = 'docs/evidence/t312-retry-lobby-close/closure-observed.json'
BRIDGE_PINS = {
    FAILURE: '2fcbacb9a8501b2fa2188c22fa07de279fcff067c03330594b3dfaa110df8776',
    CANCEL: '8faf63db14a69e25b7340351a9b68297a62537341cd91f8845bea39fa869dfd7',
    CLOSURE: '1d5e0113a1cf304c622fe14d9ffe97ef9893402733f491821cd50d69ca32d685',
}
PINS = {PRIOR_SQL: model.PRIOR_SQL_SHA256, SWAP: model.SWAP_SHA256, **BRIDGE_PINS,
        REENTRY: REENTRY_SHA, FRESH_BOOT: FRESH_BOOT_SHA}
OWN_SOURCES = ('tools/check_pet_pocket_swap_save.py', 'tools/pet_pocket_swap_save_model.py',
    'tools/check_pet_pocket_save.py', 'tests/unit/test_pet_pocket_swap_save_driver.py',
    'tests/unit/test_pet_pocket_swap_save_model.py', 'docs/tasks/T310-pet-pocket-swap-save-driver.md',
    'docs/tasks/T314-passive-reentry-fresh-recovery.md', 'tools/observe_pet_swap_fresh_boot.py')

# The exact T300 GET checks raw world=null before the legacy projection strips it.
offline_state = previous.offline_state
freshness = previous.freshness


def require_ready():
    require(type(REENTRY) is str and type(REENTRY_SHA) is str
            and re.fullmatch('[0-9a-f]{64}', REENTRY_SHA)
            and type(REENTRY_COMMIT) is str and re.fullmatch('[0-9a-f]{40}', REENTRY_COMMIT)
            and type(REENTRY_OFFLINE_EPOCH) is int and type(REENTRY_CLOSE_EPOCH) is int
            and REENTRY_OFFLINE_EPOCH == REENTRY_CLOSE_EPOCH + 1
            and REENTRY_CLOSE_EPOCH > 26 and PINS.get(REENTRY) == REENTRY_SHA
            and type(FRESH_BOOT) is str and type(FRESH_BOOT_SHA) is str
            and re.fullmatch('[0-9a-f]{64}', FRESH_BOOT_SHA) and PINS.get(FRESH_BOOT) == FRESH_BOOT_SHA
            and type(LOADED_COMMIT) is str and re.fullmatch('[0-9a-f]{40}', LOADED_COMMIT)
            and all(PINS.get(p) == h for p, h in BRIDGE_PINS.items()),
            'Actual successful root-frozen T308 evidence required')


def reentry_helpers():
    spec = importlib.util.spec_from_file_location('t310_reentry_helpers',
        ROOT / 'tests/browser/test_pet_pocket_swap_reentry_live.py')
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def source_fingerprints():
    # Fingerprint the CURRENT helper closure separately from historical reports.
    require_ready()
    result = previous.source_fingerprints()
    result.update(reentry_helpers().hashes())
    for name in (*OWN_SOURCES, *PINS):
        result[name] = sha(prior.no_symlink(ROOT / name).read_bytes())
    require(all(result[name] == wanted for name, wanted in PINS.items()), 'Fixed evidence changed')
    return result


def read_evidence():
    require_ready()
    values = {}
    for name, wanted in PINS.items():
        path = prior.no_symlink(ROOT / name)
        with path.open('rb') as stream:
            raw = stream.read(transport.MAX_REPORT_BYTES + 1)
        require(0 < len(raw) <= transport.MAX_REPORT_BYTES and sha(raw) == wanted,
                'Fixed bounded report bytes differ')
        json.loads(raw, object_pairs_hook=transport.unique_pairs)
        values[name] = raw
    return values


def gateway_fingerprints(commit):
    # Historical gateway proof never calls loaded_gateway_sources: that helper
    # deliberately requires the old commit to equal today's disk.
    names = transport.subprocess.run(['git', 'ls-tree', '-r', '--name-only', commit, '--', 'gateway/'],
        cwd=ROOT, check=True, capture_output=True, timeout=20).stdout.decode().splitlines()
    require(names and len(names) == len(set(names)) and all(p.startswith('gateway/') for p in names),
            'Complete historical gateway inventory required')
    return transport.git_fingerprints(commit, names)


def loaded_sources(report, sources, commit, *, current):
    loaded = report['loaded_gateway_sha256']
    require(report['loaded_gateway_commit'] == commit
        and report.get('loaded_gateway_is_root_attestation', report.get('loaded_source_attested_by_root')) is True
        and loaded == gateway_fingerprints(commit), 'Separately attested loaded gateway differs')
    if current:
        require(all(sources.get(p) == h for p, h in loaded.items()), 'Current loaded gateway bytes differ')


def historical_sources(report, commit, sources, *, loaded_commit, current=False):
    archived = report['source_sha256_start']
    require(type(archived) is dict and archived and archived == report['source_sha256_end']
        and report['source_digest'] == prior.source_digest(archived)
        and report['commit_start'] == report['commit_end'] == commit, 'Historical source envelope differs')
    tracked = transport.git_fingerprints(commit, archived)
    require(report['tool_tracked_tree_sha256'] == tracked
        and all(archived[p] == h for p, h in tracked.items()), 'Historical Git blobs differ')
    require(all(archived[p] == sources.get(p) for p in archived if p not in tracked),
            'Untracked historical generated assets differ')
    loaded_sources(report, sources, loaded_commit, current=current)
    assets = report['assets']
    require(type(assets) is dict and assets and report['actual_loaded_static_sha256'] == assets
        and reentry_helpers().REQUIRED_STATIC <= assets.keys(), 'Actual static body evidence absent')
    for url, value in assets.items():
        name = 'web/index.html' if url == '/' else 'web/' + url.lstrip('/')
        require(archived.get(name) == value, 'Historical actual static source differs')
        if current:
            require(sources.get(name) == value, 'Current actual static source differs')


def retry_bridge(evidence, live, swap):
    require(live.BRIDGE_PINS == BRIDGE_PINS, 'Fixed retry bridge contract differs')
    reports = live.pinned_retry_bridge({p:evidence[p] for p in BRIDGE_PINS})
    failed = reports[FAILURE]
    require(failed['protected_full_public_row_sha256'] == swap['protected_full_public_row_sha256']
        and failed['prior_after_public'] == swap['after_public']
        and failed['journal_sha256_before'] == swap['journal_sha256_after'],
        'Failure bridge does not follow original swap')
    _, swap_end = transport.report_times(swap)
    failed_start, failed_end = transport.report_times(failed)
    cancel_start, cancel_end = transport.report_times(reports[CANCEL])
    closed_at = datetime.fromisoformat(reports[CLOSURE]['observed_utc'])
    require(closed_at.utcoffset() is not None
        and swap_end <= failed_start <= failed_end <= cancel_start <= cancel_end <= closed_at,
        'Failed login and independent closure chronology differs')
    for value in (reports[CANCEL]['journal_before']['journal_sha256'], reports[CLOSURE]['journal_after_sha256']):
        require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'Bridge journal hash absent')
    return reports, live.historical_retry_sources(reports)


def fresh_preflight(report, boot, bridges, live):
    # Root's separate raw GET and digest-only journal attestation are fixed
    # evidence. Never fabricate a prior close or open the runtime journal here.
    epoch = report['expected_offline_epoch']
    require(type(epoch) is int and epoch > 25
        and report['recovery_revision'] == 'T314'
        and report['start_mode'] == 'fresh_after_retry_close'
        and report['fresh_start_attested'] is True and report['root_fresh_process_attested'] is True
        and report['retry_close_bridge_sha256'] == BRIDGE_PINS and report['prior_close'] is None,
        'Explicit fresh-after-retry-close profile required')
    require(boot['tool'] == 'T310 root fresh watermark' and boot['status'] == 'observed'
        and type(boot['post_count']) is int and boot['post_count'] == 0
        and boot['root_fresh_process_attested'] is True
        and boot['loaded_gateway_commit'] == report['loaded_gateway_commit']
        and boot['loaded_gateway_sha256'] == report['loaded_gateway_sha256'], 'Root fresh process bridge differs')
    proof = live.base.fresh_start_preflight(boot['state'], epoch)
    require(live.digest(report['offline_preflight']) == live.digest(proof)
        and live.digest(report['steps'][0]) == live.digest(dict(step='offline_before', **live.reentry.safe_state(boot['state']))),
        'Actual fresh raw state and recorded initial state differ')
    journal = boot['journal']
    require(set(journal) == {'journal_sha256','epoch_high_water','tombstone','operation_sha256'}
        and type(journal['epoch_high_water']) is int and journal['epoch_high_water'] == epoch
        and journal['tombstone'] == live.base.REWARD_ID and journal['operation_sha256'] == live.OPERATION_SHA
        and journal['journal_sha256'] == report['journal_sha256_before']
        and type(journal['journal_sha256']) is str and re.fullmatch('[0-9a-f]{64}', journal['journal_sha256']),
        'Actual fresh journal watermark/operation attestation differs')
    observed = datetime.fromisoformat(boot['observed_utc'])
    closed_at = datetime.fromisoformat(bridges[CLOSURE]['observed_utc'])
    started, _ = transport.report_times(report)
    require(observed.utcoffset() is not None and closed_at <= observed <= started,
            'Fresh watermark must follow closure and precede successful reentry')
    return epoch


def validate_evidence(evidence, sources, commit, expected, loaded_commit, now):
    require_ready()
    require(set(evidence) == set(PINS) and all(type(evidence[p]) is bytes
        and sha(evidence[p]) == h for p, h in PINS.items()), 'Pinned evidence required')
    live = reentry_helpers()
    swap = live.pinned_prior(evidence[SWAP])
    report = json.loads(evidence[REENTRY], object_pairs_hook=transport.unique_pairs)
    old = json.loads(evidence[PRIOR_SQL], object_pairs_hook=transport.unique_pairs)
    boot = json.loads(evidence[FRESH_BOOT], object_pairs_hook=transport.unique_pairs)
    require(loaded_commit == LOADED_COMMIT, 'Explicit reviewed loaded gateway required')
    frozen = transport.git_fingerprints(commit, sources)
    require(all(sources[p] == h for p, h in frozen.items())
            and set(OWN_SOURCES) | set(PINS) <= frozen.keys(), 'Current source freeze differs')
    for value, head in ((swap, SWAP_COMMIT), (report, REENTRY_COMMIT)):
        require(value['actual_game_server'] is True and value['synthetic_events'] is False
            and value['errors'] == [] and value['status'] == 'observed'
            and all(value[k] is True for k in ('ended_offline', 'source_hashes_stable',
                'assets_stable', 'exclusive_root_lease_attested', 'loaded_source_attested_by_root'))
            and value['fixed_target'] == prior.FIXED_TARGET
            and not any(value.get(k) for k in ('error', 'failed_stage', 'cleanup_error',
                                              'root_action_required', 'reward_integrity_error')),
            'Actual normal fixed-role reports required')
        historical_sources(value, head, sources, loaded_commit=
            OLD_LOADED_COMMIT if value is swap else LOADED_COMMIT, current=value is report)
    require(report['tool'] == 'T308' and report['observation_only'] is True
        and report['passive_reentry_matches'] is True and report['original_reward_unchanged'] is True
        and all(report[k] is False for k in ('moved', 'revived', 'summoned', 'first_grant',
            'first_entry', 'sql_reexecuted', 'persistence_verified', 'current_starter_snapshot_available'))
        and type(report['expected_uid']) is int and report['expected_uid'] == 1
        and report['uid_is_root_attestation'] is True
        and report['prior_report'] == SWAP and report['prior_report_sha256'] == PINS[SWAP],
        'Fixed passive observation profile required')
    bridge, bridge_sources = retry_bridge(evidence, live, swap)
    expected_history = dict(live.historical_sources(swap), **bridge_sources)
    require(report['historical_tracked_tree_sha256'] == expected_history, 'Complete historical bridge inventory differs')
    boot_tool = 'tools/observe_pet_swap_fresh_boot.py'
    require(transport.git_fingerprints(boot['loaded_gateway_commit'], [boot_tool])
        == {boot_tool:boot['source_sha256']}, 'Fresh observer historical tool blob differs')
    initial_epoch = fresh_preflight(report, boot, bridge, live)
    move_start, move_end = transport.report_times(swap)
    start, end = transport.report_times(report)
    old_end = datetime.fromisoformat(old['observed_end_utc'])
    require(old_end.utcoffset() is not None and old_end <= move_start <= move_end <= start <= end <= now,
            'Historical SQL, swap and passive chronology differ')
    freshness(report, now)
    transport.request_trace(report, ['/api/login', '/api/characters/select', '/api/logout'],
                            ['login', 'select', 'logout'])
    online = REENTRY_CLOSE_EPOCH
    after = expected_offline(REENTRY_OFFLINE_EPOCH, online)
    require(initial_epoch + 1 == online and expected == after
        and report['closes'] == [after['transport']['last_close']], 'Normal final close differs')
    steps = report['steps']
    require([s['step'] for s in steps] == ['offline_before', 'protected_lobby_identity', 'normally_closed'],
            'One normal passive cycle required')
    final = steps[-1]
    require(final['world_empty'] is True and final['selection_id'] is None
        and final['characters'] == [] and final['latest_count'] == 0, 'Closed public state differs')
    strict_offline(dict(final, transport=after['transport']), after)
    lobby = steps[1]
    require(lobby['mode'] == 'standalone' and lobby['phase'] == 'selecting'
        and lobby['connected'] is True and lobby['ready'] is False and lobby['world_empty'] is True
        and type(lobby['epoch']) is int and lobby['epoch'] == online
        and type(lobby['retry']) is int and lobby['retry'] == 0
        and type(lobby['selection_id']) is int and lobby['selection_id'] > 0
        and lobby['characters'] == [dict(slot=0, name='arlen1707', type=0, level=200), prior.FIXED_TARGET]
        and report['protected_full_public_row_sha256'] == swap['protected_full_public_row_sha256'],
        'Exact protected lobby identity required')
    bodies = [r['body'] for r in report['requests'] if r['method'] == 'POST']
    require(bodies == [dict(select_character=True), dict(epoch=online,
        selection_id=lobby['selection_id'], slot=1, name='1707120701'), {}], 'Exact passive POST bodies required')
    current, context = report['reentry_public'], report['reentry_context']
    require(report['prior_after_public'] == swap['after_public'] and report['last_public'] == current
        and type(current['epoch']) is int and current['epoch'] == online and report['normalized_fields'] == live.NORMALIZED_FIELDS
        and report['comparison'] == live.compare_reentry(swap['after_public'], current),
        'Complete new public observation differs')
    require(set(context) in ({'mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending'},
        {'mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending','world_clock'})
        and context['mode'] == 'standalone' and context['phase'] == 'online'
        and context['connected'] is True and context['ready'] is True
        and type(context['epoch']) is int and context['epoch'] == online
        and type(context['retry']) is int and context['retry'] == 0 and context['pending'] is None
        and context['transport']['zone_connections'] == 1
        and context['transport']['handoffs'] == []
        and context['transport']['last_close'] is None,
        'Actual same-entry public context required')
    for state in (context, steps[-1]):
        live.audit_packets(state, selected=True, complete=True)
    require(context['packet_counts'] == report['packet_counts_before_logout'] == steps[-1]['packet_counts'],
            'Passive packet counts changed')
    for value in (swap, report):
        require(value['original_reward_operation_sha256'] == value['original_reward_operation_sha256_after']
            == live.OPERATION_SHA, 'Original reward operation changed')
        for key in ('journal_sha256_before', 'journal_sha256_after'):
            require(type(value[key]) is str and re.fullmatch('[0-9a-f]{64}', value[key]), 'Journal hash attestation absent')
    require(all(report[k] == swap['original_receipt_before'] for k in
                ('original_receipt_before', 'original_receipt_last'))
        and swap['original_receipt_before'] == swap['original_receipt_last'], 'Original reward receipt changed')
    # T300 has a SQL-report envelope, unlike browser source envelopes.
    tracked = live.swap.historical_save_sources(old)
    archived = old['source_sha256_start']
    loaded_sources(old, sources, OLD_LOADED_COMMIT, current=False)
    require(all(archived[p] == sources.get(p) for p in archived if p not in tracked),
            'Historical SQL generated assets differ')
    # Recheck the pure historical/public chain without constructing a private snapshot.
    model._history(evidence[PRIOR_SQL], evidence[SWAP])
    return current, report


def inspect_save(result, sources, setup_doc, expected, current, evidence, evidence_guard):
    credentials, index = {}, 0

    def sample():
        require(source_fingerprints() == sources, 'Source drift')
        evidence_guard()
        state = strict_offline(offline_state(), expected)
        require(source_fingerprints() == sources, 'Source drift')
        result.setdefault('offline_samples', []).append(state)

    def query(step):
        nonlocal index
        require(index < len(QUERY_PLAN) and QUERY_PLAN[index][0] == step, 'Fixed query order required')
        _, sql, key = QUERY_PLAN[index]
        sample()
        result.update(query_step=step, console_logged_out=False)
        index += 1
        result['queries_dispatched'] = index  # Consume BEFORE dispatch, never retry.
        try:
            reply = run_console(dict(credentials, query=sql))
            require(type(reply) is dict and set(reply) == {'read_only', 'console_logged_out',
                'npc_columns', 'tabular_rows'} and reply['read_only'] is True
                and reply['console_logged_out'] is True, 'Read/logout not confirmed')
            result['console_logged_out'] = True
        except transport.ConsoleFailure as exc:
            result['console_diagnostic'] = exc.diagnostic
            result['console_logged_out'] = exc.diagnostic['console_logged_out']
            raise
        finally:
            sample()
        require(type(reply['npc_columns']) is list and len(reply['npc_columns']) <= 128
                and type(reply['tabular_rows']) is list and len(reply['tabular_rows']) <= 1866,
                'Unexpected transport capacity')
        return reply[key]

    try:
        sample()  # Source/evidence/strict offline gates precede any credential read.
        credentials = load_credentials(setup_doc)
        tables = query('tables')
        model.validate_tables(tables)
        metadata = model.split_metadata_group(query('schemas'))
        model.validate_metadata(metadata)
        before = query('counts_before')
        counts = transport.model.validate_counts(before)
        rows = {}
        for table in model.TABLES:
            value = query('data_' + table)
            width = len(transport.model.COLUMNS[table]) + (2 if table == 'u_hero' else 1)
            require(len(value) == counts[table] and all(type(row) is list and len(row) == width
                and all(type(n) is int and 0 <= n < 2**64 for n in row) for row in value),
                'Missing, NULL, invalid or truncated numeric row')
            rows[table] = value
        after = query('counts_after')
        comparison = model.compare_swap_save(current, prior_sql_report_bytes=evidence[PRIOR_SQL],
            swap_report_bytes=evidence[SWAP], table_rows=tables, metadata=metadata,
            rows=rows, counts_before=before, counts_after=after)
        sample()
        require(index == len(QUERY_PLAN) and comparison['persistence'] == 'partial_field_observation'
            and comparison['state'] in ('compared_fields_match', 'mismatch'), 'Incomplete or invalid comparison')
        result.update(status='selected_fields_observed', comparison=comparison,
            selected_fields_match=comparison['state'] == 'compared_fields_match',
            metadata=metadata, counts_before=before, counts_after=after,
            source_sha256_end=sources, inspection_complete=True)
    finally:
        credentials.clear()


def argument_parser():
    parser = prior.SafeParser(description=__doc__, allow_abbrev=False)
    for name in ('exclusive-root-lease', 'loaded-source-attested', 'read-only', 'print-source-digest'):
        parser.add_argument('--' + name, action='store_true')
    for name in ('source-digest', 'source-commit', 'loaded-gateway-commit'):
        parser.add_argument('--' + name)
    for name in ('setup-doc', 'output'):
        parser.add_argument('--' + name, type=Path)
    for name in ('expected-offline-epoch', 'expected-close-epoch'):
        parser.add_argument('--' + name, type=int)
    return parser


def main(argv=None):
    try:
        raw_args = list(sys.argv[1:] if argv is None else argv)
        flags = [v.split('=', 1)[0] for v in raw_args if v.startswith('--')]
        require(len(flags) == len(set(flags)), 'Duplicate options refused')
        args = argument_parser().parse_args(raw_args)
        options = vars(args).copy()
        options.pop('print_source_digest')
        if args.print_source_digest:
            require(not any(options.values()), 'Mixed digest mode refused')
            print(prior.source_digest(source_fingerprints()))
            return 0
        require(all(options.values()), 'All root execution opt-ins required')
        require(re.fullmatch('[0-9a-f]{64}', args.source_digest)
            and re.fullmatch('[0-9a-f]{40}', args.source_commit), 'Explicit frozen source required')
        expected = expected_offline(args.expected_offline_epoch, args.expected_close_epoch)
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed sources differ')
        evidence = read_evidence()
        current, report = validate_evidence(evidence, sources, args.source_commit, expected,
                                           args.loaded_gateway_commit, datetime.now(timezone.utc))
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T310', status='running', read_only=True, uid=1, slot=1,
        serial=str(transport.model.SERIAL), selected_fields_match=False, inspection_complete=False,
        persistence='partial_field_observation', game_actions=False, retries=0,
        exclusive_root_lease_attested=True, loaded_source_attested_by_root=True, lock_acquired=False,
        source_sha256_start=sources, source_digest=args.source_digest, source_commit_attested=args.source_commit,
        evidence_sha256=dict(PINS), swap_commit=SWAP_COMMIT, observation_commit=REENTRY_COMMIT,
        loaded_gateway_commit=args.loaded_gateway_commit, loaded_gateway_sha256=report['loaded_gateway_sha256'],
        loaded_gateway_provenance='root_attestation_and_local_git_byte_comparison_not_process_self_proof',
        original_reward_operation_sha256=report['original_reward_operation_sha256'],
        journal_sha256_attested=report['journal_sha256_after'], current_public=current,
        start_mode=report['start_mode'], retry_close_bridge_sha256=dict(BRIDGE_PINS),
        fresh_boot_report=FRESH_BOOT, fresh_boot_report_sha256=FRESH_BOOT_SHA,
        reentry_context=report['reentry_context'], current_starter_snapshot_available=False,
        console_logged_out=True, queries_dispatched=0, maximum_queries=len(QUERY_PLAN),
        query_sha256=[sha(sql.encode()) for sql in QUERIES],
        total_timeout_seconds=prior.TOTAL_TIMEOUT_SECONDS, maximum_console_bytes=transport.MAX_CONSOLE_BYTES,
        observed_start_utc=datetime.now(timezone.utc).isoformat(),
        limits=['Separate SELECTs are not an atomic snapshot, save queue barrier or crash durability proof.',
                'Full selected-field comparison remains partial_field_observation.',
                'Original journal hashes are report attestations; no runtime journal or private snapshot is read.',
                'Historical SQL serial/address evidence does not prove permanent wire identity.',
                'Loaded process provenance and exclusive root ownership require independent root attestation.'])
    try:
        def guard():
            require(read_evidence() == evidence, 'Evidence changed')
            freshness(report, datetime.now(timezone.utc))
        with total_deadline():
            inspect_save(result, sources, args.setup_doc, expected, current, evidence, guard)
    except Exception:
        result.update(status='failed', error='inspection_failed', selected_fields_match=False,
            inspection_complete=False, root_action_required=not result['console_logged_out'])
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        output = prior.validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + '\n')
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'read_only', 'selected_fields_match')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
