"""T370 root-only nine-SELECT adapter for fixed T359 + explained failed T369.

Import/help/digest are offline. No arbitrary SQL, target, game action or retry.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import sys
import check_pet_pocket_swap_save as previous
import check_starter_reward_save as transport
import pet_management_save_model as model

ROOT = Path(__file__).resolve().parents[1]
prior = transport.prior
require, sha = prior.require, prior.sha
QUERY_PLAN, QUERIES = transport.QUERY_PLAN, transport.QUERIES
run_console, load_credentials = transport.run_console, transport.load_credentials
strict_offline, expected_offline = transport.strict_offline, transport.expected_offline
offline_state, freshness = previous.offline_state, previous.freshness
total_deadline = transport.total_deadline
PRIOR_SQL = 'docs/evidence/t310-pet-pocket-swap-save-01.json'
MANAGEMENT = 'docs/evidence/t359-pet-management-live-01/report.json'
REENTRY = 'docs/evidence/t369-pet-management-reentry-live-01/report.json'
TIMER_NOTE = 'docs/tasks/T373-pet-reentry-timer.md'
TIMER_REVIEW = 'docs/evidence/t373-root-static.json'
PINS = {PRIOR_SQL: model.PRIOR_SQL_SHA256, MANAGEMENT: model.MANAGEMENT_SHA256,
        REENTRY: model.REENTRY_SHA256,
        TIMER_NOTE: 'e04017763f7bbb30ecb85a0a87e9f7d5bdc8f06140401de12b018dfefd55448f',
        TIMER_REVIEW: 'fbb796f7ba08afe9f607cbf98c67b4555941e0813a8ca7096abc0c4eb9c20a94'}
OWN = ('tools/check_pet_management_save.py', 'tools/pet_management_save_model.py',
       'tests/unit/test_pet_management_save_model.py', 'tests/unit/test_pet_management_save_driver.py',
       'docs/tasks/T370-pet-management-save.md')


def live_helpers():
    spec = importlib.util.spec_from_file_location('t370_reentry',
        ROOT / 'tests/browser/test_pet_management_reentry_live.py')
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def source_fingerprints():
    result = previous.source_fingerprints()
    result.update(live_helpers().hashes())
    for name in (*OWN, *PINS):
        result[name] = sha(prior.no_symlink(ROOT / name).read_bytes())
    require(all(result[p] == h for p,h in PINS.items()), 'Fixed history changed')
    return result


def read_report(path, wanted, *, is_json=True):
    require(type(wanted) is str and re.fullmatch('[0-9a-f]{64}',wanted), 'Actual SHA required')
    with prior.no_symlink(path).open('rb') as stream:
        raw = stream.read(transport.MAX_REPORT_BYTES + 1)
    require(0 < len(raw) <= transport.MAX_REPORT_BYTES and sha(raw) == wanted, 'Report bytes differ')
    if is_json:
        json.loads(raw, object_pairs_hook=transport.unique_pairs)
    return raw


def read_evidence(path, wanted):
    require(wanted == model.REENTRY_SHA256, 'Only fixed actual T369 failure bridge allowed')
    return dict({p:read_report(ROOT/p,h,is_json=p != TIMER_NOTE) for p,h in PINS.items()},
                reentry=read_report(path,wanted))


def validate_failure_bridge(evidence, live):
    require(evidence['reentry'] == evidence[REENTRY]
        and sha(evidence['reentry']) == model.REENTRY_SHA256, 'Fixed failed T369 bytes required')
    report = json.loads(evidence['reentry'],object_pairs_hook=transport.unique_pairs)
    management = live.pinned_prior(evidence[MANAGEMENT])
    require(report['tool'] == 'T369' and report['status'] == 'failed'
        and report['failed_stage'] == 'select'
        and report['error'] == dict(type='HarnessFailure',code='HARNESS_GATE_FAILED',
                                   source='test_pet_management_reentry_live.py',lineno=73)
        and report['errors'] == [] and report['synthetic_events'] is False
        and not any(report.get(k) for k in ('cleanup_error','root_action_required'))
        and all(report[k] is True for k in ('actual_game_server','observation_only','ended_offline',
            'original_reward_unchanged','source_hashes_stable','assets_stable',
            'uid_is_root_attestation','exclusive_root_lease_attested','loaded_source_attested_by_root'))
        and all(report[k] is False for k in ('first_grant','first_entry','moved','revived','summoned',
            'recalled','sql_reexecuted','persistence_verified','payment_attempted')),
        'Only original bounded comparison failure supported')
    require(report['fixed_target'] == prior.FIXED_TARGET and type(report['expected_uid']) is int
        and report['expected_uid'] == 1 and report['prior_report'] == MANAGEMENT
        and report['prior_report_sha256'] == PINS[MANAGEMENT]
        and report['protected_full_public_row_sha256'] == management['protected_full_public_row_sha256']
        and report['original_reward_operation_sha256'] == report['original_reward_operation_sha256_after']
            == live.OPERATION_SHA, 'Fixed identity/reward provenance differs')
    require(report['owned_close_identity'] == dict(connection_epoch=43,last_public_epoch=43,zone_connections=1)
        and report['expected_offline_epoch'] == 42
        and report['prior_close'] == dict(epoch=41,complete=True,roles=['login','manager','zone'])
        and report['offline_preflight'] == dict(kind='offline_prior_close',epoch=42),
        'Exact observed ownership chain differs')
    observed = report['last_owned_observation']
    require(set(observed) == {'epoch','phase','ready','public','operation','scroll_operation','packet_counts'}
        and type(observed['epoch']) is int and observed['epoch'] == 43
        and observed['phase'] == 'online' and observed['ready'] is True
        and observed['operation'] is None and observed['scroll_operation'] is None
        and model.pocket._equal(dict(observed['public'],epoch=observed['epoch']),report['last_public']), 'Ready own public differs')
    terminal = report['last_terminal_state']
    require(terminal['world'] is None and terminal['character_selection'] is None and terminal['pending'] is None
        and terminal['transport']['zone_connections'] == 0 and terminal['transport']['handoffs'] == []
        and terminal['packet_counts'] == observed['packet_counts']
        and report['closes'] == [dict(epoch=43,complete=True,roles=['login','manager','zone'])],
        'Normal own cleanup differs')
    strict_offline(terminal,expected_offline(44,43))
    live.audit_packets(observed,selected=True,complete=True)
    live.audit_packets(terminal,selected=True,complete=True)
    requests = report['requests']
    require(all(r['method'] in ('GET','POST') for r in requests)
        and all(r['path'] in ('/api/config','/api/events','/api/state') for r in requests if r['method']=='GET'),
        'Unrelated read request')
    posts = [r for r in requests if r['method']=='POST']
    require(posts == [dict(method='POST',path='/api/login',stage='login',body={'select_character':True}),
        dict(method='POST',path='/api/characters/select',stage='select',
             body=dict(epoch=43,selection_id=3,slot=1,name='1707120701')),
        dict(method='POST',path='/api/logout',stage='cleanup')], 'Exact three POSTs required')
    responses = [r for r in report['responses'] if r['path'] in [p['path'] for p in posts]]
    require(responses == [dict(path='/api/login',status=200,stage='login'),
                          dict(path='/api/characters/select',status=200,stage='select')],
            'Fixed observed responses differ')
    # Cleanup logout has no browser response record; full own close is the
    # existing confirmation. Never invent an HTTP 200 or normal UI completion.
    require(any(r['path']=='/api/events' and r['status']==200 for r in report['responses']),
            'Observed event stream required')
    current = model.public(report['last_public'])
    bridge = model.failure_bridge_public(management['after_public'],current,evidence['reentry'])
    return current,report,bridge


def validate_evidence(evidence, sources, commit, expected, loaded_commit, now):
    require(set(evidence) == {*PINS,'reentry'} and all(sha(evidence[p]) == h for p,h in PINS.items()),
            'Fixed history and T373 references required')
    frozen = transport.git_fingerprints(commit,sources)
    require(set(OWN)|set(PINS) <= frozen.keys() and all(sources[p] == h for p,h in frozen.items()),
            'Current source freeze differs')
    live = live_helpers()
    current,report,bridge = validate_failure_bridge(evidence,live)
    management = live.pinned_prior(evidence[MANAGEMENT])
    for value in (management,report):
        previous.historical_sources(value,value['commit_start'],sources,
            loaded_commit=value['loaded_gateway_commit'],current=False)
    previous.loaded_sources(report,sources,loaded_commit,current=True)
    freshness(report,now)
    _,prior_end = transport.report_times(management)
    start,end = transport.report_times(report)
    require(prior_end <= start <= end <= now and expected == expected_offline(44,43),
            'Chronology/current offline close differs')
    model.history(evidence[PRIOR_SQL],evidence[MANAGEMENT])
    return current,report


# T310 inspect_save copied verbatim except the pure comparison call and its pinned bridge input. Fixed
# transport/plan/schema gates, 20 samples, dispatch-before-send and finally
# credential clearing remain explicit and unchanged; no shared globals mutate.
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
        comparison = model.compare_management_save(current, prior_sql_report_bytes=evidence[PRIOR_SQL],
            management_report_bytes=evidence[MANAGEMENT], table_rows=tables, metadata=metadata,
            rows=rows, counts_before=before, counts_after=after,
            reentry_report_bytes=evidence.get('reentry'))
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
    parser = prior.SafeParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','loaded-source-attested','read-only','print-source-digest'):
        parser.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','loaded-gateway-commit','reentry-sha256'):
        parser.add_argument('--'+name)
    for name in ('setup-doc','output','reentry-report'):
        parser.add_argument('--'+name,type=Path)
    for name in ('expected-offline-epoch','expected-close-epoch'):
        parser.add_argument('--'+name,type=int)
    return parser


def main(argv=None):
    try:
        raw = list(sys.argv[1:] if argv is None else argv)
        flags = [v.split('=',1)[0] for v in raw if v.startswith('--')]
        require(len(flags) == len(set(flags)), 'Duplicate options refused')
        args = argument_parser().parse_args(raw)
        options = vars(args).copy(); options.pop('print_source_digest')
        if args.print_source_digest:
            require(not any(options.values()), 'Mixed digest mode refused')
            print(prior.source_digest(source_fingerprints()))
            return 0
        require(all(options.values()), 'All root execution opt-ins required')
        require(re.fullmatch('[0-9a-f]{64}',args.source_digest)
            and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and re.fullmatch('[0-9a-f]{40}',args.loaded_gateway_commit), 'Explicit source freeze required')
        expected = expected_offline(args.expected_offline_epoch,args.expected_close_epoch)
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        evidence = read_evidence(args.reentry_report,args.reentry_sha256)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed sources differ')
        current,report = validate_evidence(evidence,sources,args.source_commit,expected,
                                           args.loaded_gateway_commit,datetime.now(timezone.utc))
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')))
        return 1
    result = dict(tool='T370',status='running',read_only=True,uid=1,slot=1,
        serial=str(transport.model.SERIAL),selected_fields_match=False,inspection_complete=False,
        persistence='partial_field_observation',game_actions=False,retries=0,
        exclusive_root_lease_attested=True,loaded_source_attested_by_root=True,lock_acquired=False,
        source_sha256_start=sources,source_digest=args.source_digest,source_commit_attested=args.source_commit,
        evidence_sha256=dict(PINS,reentry=args.reentry_sha256),
        observation_commit=report['commit_start'],loaded_gateway_commit=args.loaded_gateway_commit,
        loaded_gateway_sha256=report['loaded_gateway_sha256'],
        loaded_gateway_provenance='root_attestation_and_local_git_byte_comparison_not_process_self_proof',
        original_reward_operation_sha256=report['original_reward_operation_sha256'],
        current_public=current,current_starter_snapshot_available=False,
        reentry_bridge=model.failure_bridge_public(
            json.loads(evidence[MANAGEMENT])['after_public'],current,evidence['reentry']),
        expected_offline=expected,console_logged_out=True,queries_dispatched=0,
        maximum_queries=len(QUERY_PLAN),query_sha256=[sha(sql.encode()) for sql in QUERIES],
        total_timeout_seconds=prior.TOTAL_TIMEOUT_SECONDS,maximum_console_bytes=transport.MAX_CONSOLE_BYTES,
        observed_start_utc=datetime.now(timezone.utc).isoformat(),
        limits=['Original T369 stays failed; server reentry observation is not browser completion or all-720-byte equality.',
                'Only fixed slot0 bytes96..99 20912e00 to 00000000 are explained by pinned T373; no SQL timer inference.',
                'Selected SQL fields only; no full-record database mapping or permanent wire identity.',
                'Separate SELECTs are not an atomic snapshot, save queue barrier or crash durability proof.',
                'Root must independently attest current loaded process and exclusive ownership.'])
    try:
        def guard():
            require(read_evidence(args.reentry_report,args.reentry_sha256) == evidence, 'Evidence changed')
            freshness(report,datetime.now(timezone.utc))
        with total_deadline():
            inspect_save(result,sources,args.setup_doc,expected,current,evidence,guard)
    except Exception:
        result.update(status='failed',error='inspection_failed',selected_fields_match=False,
            inspection_complete=False,root_action_required=not result['console_logged_out'])
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        output = prior.validate_output(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    except Exception:
        print(json.dumps(dict(status='failed',error='output_failed')))
        return 1
    print(json.dumps({k:result[k] for k in ('status','read_only','selected_fields_match')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
