"""T300 root opt-in fixed post-T292/T296 selected-field SQL observation.

Import/help/digest are offline. No arbitrary SQL/target, game action, retry,
private snapshot fabrication, journal access or persistence-verification claim.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import sys
import urllib.request

import check_starter_reward_save as transport
import pet_pocket_save_model as model

ROOT = Path(__file__).resolve().parents[1]
prior = transport.prior
require, sha = prior.require, prior.sha
QUERY_PLAN, QUERIES = transport.QUERY_PLAN, transport.QUERIES
run_console = transport.run_console
load_credentials = transport.load_credentials
strict_offline, expected_offline = transport.strict_offline, transport.expected_offline
total_deadline = transport.total_deadline
MAX_REPORT_AGE_SECONDS = transport.MAX_REPORT_AGE_SECONDS
OLD_SQL = 'docs/evidence/t250-starter-reward-save-04.json'
MOVE = 'docs/evidence/t292-pet-pocket-move-live-01/report.json'
REENTRY = 'docs/evidence/t296-pet-pocket-reentry-live-01/report.json'
REENTRY_SHA = '72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e'
MOVE_COMMIT = 'f002a6ab63fdd096348f9d1b01b50c610f0ff525'
REENTRY_COMMIT = '5cc6d9f19eb6b98d214b850eb608cb7f813b7878'
PINS = {OLD_SQL: model.OLD_SQL_SHA256, MOVE: model.MOVE_SHA256, REENTRY: REENTRY_SHA}
OWN_SOURCES = ('tools/check_pet_pocket_save.py', 'tools/pet_pocket_save_model.py',
    'tools/check_starter_reward_save.py', 'tests/unit/test_pet_pocket_save_driver.py',
    'tests/unit/test_pet_pocket_save_model.py', 'docs/tasks/T300-pet-pocket-save-driver.md',
    'gateway/pet_view.py')


def offline_state():
    # Retain the old fixed GET bounds but check the actual world BEFORE the old
    # helper strips it. Missing world cannot stand in for observed world=null.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), prior.NoRedirect())
    request = urllib.request.Request(prior.STATE_URL, method='GET')
    with opener.open(request, timeout=5) as response:
        require(response.status == 200 and response.geturl() == prior.STATE_URL,
                'Unexpected state response')
        raw = response.read(transport.MAX_REPORT_BYTES + 1)
    require(len(raw) <= transport.MAX_REPORT_BYTES, 'State response too large')
    value = json.loads(raw, object_pairs_hook=transport.unique_pairs)
    require(type(value) is dict and 'world' in value and value['world'] is None,
            'Actual empty offline world required')
    return prior.require_offline(value)


def reentry_helpers():
    spec = importlib.util.spec_from_file_location('t300_reentry_helpers',
        ROOT / 'tests/browser/test_pet_pocket_reentry_live.py')
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def source_fingerprints():
    # Fingerprint the CURRENT helper closure separately from historical reports.
    result = transport.source_fingerprints()
    result.update(reentry_helpers().hashes())
    for name in (*OWN_SOURCES, *PINS):
        result[name] = sha(prior.no_symlink(ROOT / name).read_bytes())
    require(all(result[name] == wanted for name, wanted in PINS.items()), 'Fixed evidence changed')
    return result


def read_evidence():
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


def freshness(report, now):
    _, end = transport.report_times(report)
    require(now.utcoffset() is not None and 0 <= (now - end).total_seconds() <= MAX_REPORT_AGE_SECONDS,
            'Fresh completed passive observation required')


def historical_sources(report, commit, sources):
    archived = report['source_sha256_start']
    require(type(archived) is dict and archived and archived == report['source_sha256_end']
            and report['source_digest'] == prior.source_digest(archived)
            and report['commit_start'] == report['commit_end'] == commit,
            'Historical source envelope differs')
    tracked = transport.git_fingerprints(commit, archived)
    require(report['tool_tracked_tree_sha256'] == tracked
            and all(archived[p] == h for p, h in tracked.items()), 'Historical Git blobs differ')
    # Changed non-runtime tools are verified against their historical commit,
    # not spuriously required to equal today's independently frozen driver.
    require(all(archived[p] == sources.get(p) for p in archived if p not in tracked),
            'Untracked historical generated assets differ')
    loaded = report['loaded_gateway_sha256']
    expected_loaded = transport.t251().loaded_gateway_sources(MOVE_COMMIT)
    require(report['loaded_gateway_commit'] == MOVE_COMMIT
            and report['loaded_gateway_is_root_attestation'] is True
            and loaded == expected_loaded and loaded
            and all(sources.get(p) == h for p, h in loaded.items()), 'Root-attested loaded gateway differs')
    assets = report['assets']
    require(type(assets) is dict and assets and report['actual_loaded_static_sha256'] == assets
            and reentry_helpers().REQUIRED_STATIC <= assets.keys(), 'Actual static body evidence absent')
    for url, value in assets.items():
        name = 'web/index.html' if url == '/' else 'web/' + url.lstrip('/')
        require(archived.get(name) == value == sources.get(name), 'Actual static source differs')


def validate_evidence(evidence, sources, commit, expected, loaded_commit, now):
    require(set(evidence) == set(PINS) and all(type(evidence[p]) is bytes
        and sha(evidence[p]) == h for p, h in PINS.items()), 'Pinned evidence required')
    live = reentry_helpers()
    move = live.pinned_prior(evidence[MOVE])
    report = json.loads(evidence[REENTRY], object_pairs_hook=transport.unique_pairs)
    old = json.loads(evidence[OLD_SQL], object_pairs_hook=transport.unique_pairs)
    require(loaded_commit == MOVE_COMMIT, 'Explicit reviewed loaded gateway required')
    frozen = transport.git_fingerprints(commit, sources)
    require(all(sources[p] == h for p, h in frozen.items())
            and set(OWN_SOURCES) | set(PINS) <= frozen.keys(), 'Current source freeze differs')
    for value, head in ((move, MOVE_COMMIT), (report, REENTRY_COMMIT)):
        require(value['actual_game_server'] is True and value['synthetic_events'] is False
            and value['errors'] == [] and value['status'] == 'observed'
            and all(value[k] is True for k in ('ended_offline', 'source_hashes_stable',
                'assets_stable', 'exclusive_root_lease_attested', 'loaded_source_attested_by_root'))
            and value['fixed_target'] == prior.FIXED_TARGET
            and not any(value.get(k) for k in ('error', 'failed_stage', 'cleanup_error',
                                              'root_action_required', 'reward_integrity_error')),
            'Actual normal fixed-role reports required')
        historical_sources(value, head, sources)
    require(report['tool'] == 'T296' and report['observation_only'] is True
        and report['passive_reentry_matches'] is True and report['original_reward_unchanged'] is True
        and all(report[k] is False for k in ('moved', 'revived', 'summoned', 'first_grant',
            'first_entry', 'sql_reexecuted', 'persistence_verified', 'current_starter_snapshot_available'))
        and type(report['expected_uid']) is int and report['expected_uid'] == 1
        and report['uid_is_root_attestation'] is True
        and report['prior_report'] == MOVE and report['prior_report_sha256'] == PINS[MOVE],
        'Fixed passive observation profile required')
    move_start, move_end = transport.report_times(move)
    start, end = transport.report_times(report)
    old_end = datetime.fromisoformat(old['observed_end_utc'])
    require(old_end.utcoffset() is not None and old_end <= move_start <= move_end <= start <= end <= now,
            'Historical SQL, move and passive chronology differ')
    freshness(report, now)
    transport.request_trace(report, ['/api/login', '/api/characters/select', '/api/logout'],
                            ['login', 'select', 'logout'])
    before, after = expected_offline(16, 15), expected_offline(18, 17)
    require(expected == after and report['closes'] == [after['transport']['last_close']]
        and report['expected_offline_epoch'] == 16
        and report['offline_preflight'] == dict(kind='offline_prior_close', epoch=16)
        and report['prior_close'] == before['transport']['last_close'], 'Normal prior/final close differs')
    steps = report['steps']
    require([s['step'] for s in steps] == ['offline_before', 'protected_lobby_identity', 'normally_closed'],
            'One normal passive cycle required')
    for step, wanted in ((steps[0], before), (steps[-1], after)):
        require(step['world_empty'] is True and step['selection_id'] is None
                and step['characters'] == [] and step['latest_count'] == 0, 'Closed public state differs')
        strict_offline(dict(step, transport=wanted['transport']), wanted)
    lobby = steps[1]
    require(lobby['mode'] == 'standalone' and lobby['phase'] == 'selecting'
        and lobby['connected'] is True and lobby['ready'] is False and lobby['world_empty'] is True
        and type(lobby['epoch']) is int and lobby['epoch'] == 17
        and type(lobby['retry']) is int and lobby['retry'] == 0
        and type(lobby['selection_id']) is int and lobby['selection_id'] > 0
        and lobby['characters'] == [dict(slot=0, name='arlen1707', type=0, level=200), prior.FIXED_TARGET]
        and report['protected_full_public_row_sha256'] == move['protected_full_public_row_sha256'],
        'Exact protected lobby identity required')
    bodies = [r['body'] for r in report['requests'] if r['method'] == 'POST']
    require(bodies == [dict(select_character=True), dict(epoch=17,
        selection_id=lobby['selection_id'], slot=1, name='1707120701'), {}], 'Exact passive POST bodies required')
    current, context = report['reentry_public'], report['reentry_context']
    require(report['prior_after_public'] == move['after_public'] and report['last_public'] == current
        and current['epoch'] == 17 and report['normalized_fields'] == live.NORMALIZED_FIELDS
        and report['comparison'] == live.compare_reentry(move['after_public'], current),
        'Complete new public observation differs')
    require(set(context) in ({'mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending'},
        {'mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending','world_clock'})
        and context['mode'] == 'standalone' and context['phase'] == 'online'
        and context['connected'] is True and context['ready'] is True
        and type(context['epoch']) is int and context['epoch'] == 17
        and type(context['retry']) is int and context['retry'] == 0 and context['pending'] is None
        and context['transport']['zone_connections'] == 1
        and context['transport']['handoffs'] == []
        and context['transport']['last_close'] == before['transport']['last_close'],
        'Actual same-entry public context required')
    for state in (context, steps[-1]):
        live.reentry.audit_packets(state, selected=True, complete=True)
    require(context['packet_counts'] == report['packet_counts_before_logout'] == steps[-1]['packet_counts'],
            'Passive packet counts changed')
    for value in (move, report):
        require(value['original_reward_operation_sha256'] == value['original_reward_operation_sha256_after']
            == live.OPERATION_SHA, 'Original reward operation changed')
        for key in ('journal_sha256_before', 'journal_sha256_after'):
            require(type(value[key]) is str and re.fullmatch('[0-9a-f]{64}', value[key]), 'Journal hash attestation absent')
    require(report['journal_sha256_before'] == move['journal_sha256_after']
        and all(report[k] == move['original_receipt_before'] for k in
                ('original_receipt_before', 'original_receipt_last'))
        and move['original_receipt_before'] == move['original_receipt_last'], 'Original reward receipt changed')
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
        comparison = model.compare_pocket_save(current, old_sql_report_bytes=evidence[OLD_SQL],
            move_report_bytes=evidence[MOVE], table_rows=tables, metadata=metadata,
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
    result = dict(tool='T300', status='running', read_only=True, uid=1, slot=1,
        serial=str(transport.model.SERIAL), selected_fields_match=False, inspection_complete=False,
        persistence='partial_field_observation', game_actions=False, retries=0,
        exclusive_root_lease_attested=True, loaded_source_attested_by_root=True, lock_acquired=False,
        source_sha256_start=sources, source_digest=args.source_digest, source_commit_attested=args.source_commit,
        evidence_sha256=dict(PINS), move_commit=MOVE_COMMIT, observation_commit=REENTRY_COMMIT,
        loaded_gateway_commit=args.loaded_gateway_commit, loaded_gateway_sha256=report['loaded_gateway_sha256'],
        loaded_gateway_provenance='root_attestation_and_local_git_byte_comparison_not_process_self_proof',
        original_reward_operation_sha256=report['original_reward_operation_sha256'],
        journal_sha256_attested=report['journal_sha256_after'], current_public=current,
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
