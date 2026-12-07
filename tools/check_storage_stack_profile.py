"""T494 root-only fixed 8115 stack/storage database configuration observation.

Import/help/digest/preflight never load credentials or access a network. Actual
execution needs explicit root exclusivity and fixed-SELECT authorization. No
gateway, account/asset query, gameplay, arbitrary SQL/ID, retry or process probe.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import check_storage_save as shared

ROOT = Path(__file__).resolve().parents[1]
configuration = shared.configuration
transport, prior = configuration.transport, configuration.prior
require, sha = prior.require, prior.sha
PROFILE = 'storage-ordinary-stack-8115-configuration-v1'
FIELDS = ('idx', 'type', 'maxCnt', 'duration', 'duration_type', 'restrict_type',
          'make_synergy_type', 'make_synergy_level')
ORDINALS = (1, 6, 7, 44, 47, 48, 49, 50)
BITS = (16, 8, 16, 16, 8, 16, 8, 8)
# T225: original loader parses numeric text too; DDL integer-only is incorrect.
TYPES = ('tinyint', 'smallint', 'mediumint', 'int', 'bigint', 'char', 'varchar',
         'tinytext', 'text', 'mediumtext', 'longtext')
STATIC_ROW = dict(zip(FIELDS, (8115, 4, 999, 0, 0, 262, 0, 0)))
TABLE_QUERY = ("SELECT 4941,BINARY TABLE_TYPE='BASE TABLE' FROM information_schema.TABLES "
               "WHERE BINARY TABLE_SCHEMA='S_Data' AND BINARY TABLE_NAME='s_item' LIMIT 2;")
METADATA_QUERY = ('SELECT CASE BINARY COLUMN_NAME ' + ' '.join(
    "WHEN '" + name + "' THEN " + str(i) for i, name in enumerate(FIELDS, 1))
    + ' ELSE 0 END,ORDINAL_POSITION,CASE DATA_TYPE ' + ' '.join(
        "WHEN '" + name + "' THEN " + str(i) for i, name in enumerate(TYPES, 1))
    + " ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') "
    "FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='S_Data' "
    "AND BINARY TABLE_NAME='s_item' AND BINARY COLUMN_NAME IN ("
    + ','.join("'" + name + "'" for name in FIELDS) + ') LIMIT 9;')
ITEM_QUERY = 'SELECT ' + ','.join(FIELDS) + ' FROM S_Data.s_item WHERE idx=8115 LIMIT 2;'
QUERY_PLAN = (('tables', TABLE_QUERY), ('schema', METADATA_QUERY), ('item', ITEM_QUERY))
QUERIES = tuple(sql for _, sql in QUERY_PLAN)
REMOTE = (shared.REMOTE_PREFIX + shared.REMOTE_RUNNER.replace('FIXED_PLAN', repr(QUERY_PLAN), 1)
          .replace('FRAME_BODY', configuration.NEW_ROWS, 1))
OWN = ('tools/check_storage_stack_profile.py', 'tests/unit/test_storage_stack_profile.py',
       'docs/tasks/T494-storage-stack-profile.md')
SOURCE_NAMES = tuple(sorted(set(configuration.SOURCE_NAMES) | set(shared.OWN) | set(OWN) | {
    'docs/tasks/T469-storage-item-eligibility.md', 'docs/tasks/T372-npc-sale-semantics.md',
    'docs/tasks/T225-starter-manifest-fields.md', 'docs/tasks/T378-npc-sale-configuration.md',
    'docs/tasks/T490-storage-stack-model.md', 'docs/evidence/t490-storage-stack-source.json',
    'docs/tasks/T460-storage-server-contract.md', 'docs/evidence/t460-storage-source.json'}))
LIMITS = [
    'Only S_Data.s_item base-table metadata, eight required column metadata rows and idx8115; at most three SELECTs.',
    'Database configuration only, not loaded process memory, item ownership, production eligibility or live transfer proof.',
    'Original static 8115 is type4/maxCnt999/restrict262; actual database values are retained, never replaced by static data.',
    'No HTTP gateway/offline sampling or asset baseline needed for these static configuration SELECTs.',
    'Root exclusivity and SQL permission are attestations, not acquired locks or process verification.',
    'One fresh console; every step checkpointed; no retries or unknown-shell takeover.',
    'Unknown logout retains provisional observations and requires root resolution before further console use.',
    'Later quantity UI/model integration still needs ordinary zero-attribute records and actual dual-domain server evidence.'
]


def rows(value, width, maximum):
    require(type(value) is list and len(value) <= maximum, 'Row bound')
    require(all(type(row) is list and len(row) == width and all(type(n) is int for n in row)
                for row in value), 'Strict integer rows required')
    return value


def validate_tables(value):
    rows(value, 2, 1)
    require(value == [[4941, 1]], 'Exactly one base table required')


def validate_metadata(value):
    rows(value, 5, 8)
    require(len(value) == 8, 'Complete metadata required')
    seen, result = set(), []
    for tag, ordinal, kind, unsigned, nullable in value:
        require(1 <= tag <= 8 and tag not in seen and ordinal == ORDINALS[tag-1]
                and 1 <= kind <= len(TYPES) and unsigned in (0, 1) and nullable in (0, 1),
                'Known original loader schema required')
        require(kind <= 5 or unsigned == 0, 'Text unsigned metadata invalid')
        seen.add(tag)
        result.append(dict(column=FIELDS[tag-1], ordinal=ordinal, type=TYPES[kind-1],
                           unsigned=bool(unsigned), nullable=bool(nullable)))
    return sorted(result, key=lambda row: row['ordinal'])


def parse_item(value):
    rows(value, 8, 1)
    require(len(value) == 1, 'Exactly one 8115 row required')
    require(all(0 <= n < 2**bits for n, bits in zip(value[0], BITS)) and value[0][0] == 8115,
            'Original loaded field bounds and fixed identity required')
    item = dict(zip(FIELDS, value[0]))
    checks = dict(stack_limit_999=item['maxCnt'] == 999,
        duration_zero=item['duration'] == 0, duration_type_zero=item['duration_type'] == 0,
        storage_restrict_bit_clear=(item['restrict_type'] & 8) == 0,
        not_special_type60=item['type'] != 60, original_8115_type4=item['type'] == STATIC_ROW['type'],
        synergy_type_zero=item['make_synergy_type'] == 0, synergy_level_zero=item['make_synergy_level'] == 0)
    return dict(profile=PROFILE, fields=list(FIELDS), observed_row=list(value[0]), item=item,
        original_static_item=dict(STATIC_ROW), matches_original_static_row=item == STATIC_ROW,
        qualification_checks=checks, configuration_eligible=all(checks.values()),
        production_enabled=False, runtime_loaded_verified=False, live_transfer_verified=False,
        persistence_verified=False)


def observation(step, frame, value):
    width, limit = dict(tables=(2, 2), schema=(5, 9), item=(8, 2))[step]
    result = dict(result_frame=frame, row_count=len(value) if type(value) is list else None, rows=None)
    if type(value) is list and len(value) <= limit and all(
        type(row) is list and len(row) == width and all(
            n is None or type(n) is int and -2**63 <= n < 2**64 for n in row) for row in value):
        result['rows'] = [list(row) for row in value]
    return result


def source_fingerprints():
    return {name: sha(prior.no_symlink(ROOT/name).read_bytes()) for name in SOURCE_NAMES}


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


def console_stream(credentials):
    return shared.ConsoleStream(credentials, remote=REMOTE)


def run_console(credentials, before_query, observe, result, checkpoint):
    return shared.run_console(credentials, before_query, observe, result, checkpoint,
                              query_plan=QUERY_PLAN, stream_factory=console_stream)


def inspect_profile(result, args, sources, checkpoint=lambda: None):
    credentials = {}
    def guard():
        require(source_fingerprints() == sources, 'Source drift')
        p = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, timeout=10)
        require(p.returncode == 0 and p.stdout.decode().strip() == args.source_commit, 'Source HEAD drift')
    def before_query(index, step):
        guard()
        result.update(query_step=step, queries_dispatched=index+1)
        checkpoint()
    def observe(index, step, frame, value):
        result.setdefault('step_observations', {})[step] = observation(step, frame, value)
        checkpoint()  # Persist SQL observation even if a later guard/validation/logout fails.
        guard()
        require(frame == 'complete', 'Complete result frame required')
        if step == 'tables': validate_tables(value)
        elif step == 'schema': result['metadata'] = validate_metadata(value)
        elif step == 'item': result['configuration'] = parse_item(value)
        checkpoint()
    try:
        verify_source_commit(args.source_commit, sources)
        guard(); checkpoint()
        credentials = prior.load_credentials(args.setup_doc)
        run_console(credentials, before_query, observe, result, checkpoint)
        guard()
        require(result.get('console_completed_steps') == 3 and result.get('console_logged_out') is True,
                'Complete normal console logout required')
        result.update(status='configuration_observed', inspection_complete=True,
            configuration_eligible=result['configuration']['configuration_eligible'],
            observations_provisional_until_normal_logout=False, source_sha256_end=sources)
        checkpoint()
    finally:
        credentials.clear()


def argument_parser():
    parser = prior.SafeParser(description=__doc__, allow_abbrev=False)
    for name in ('print-source-digest', 'read-only', 'exclusive-root-lease', 'execute-fixed-query', 'preflight-only'):
        parser.add_argument('--'+name, action='store_true')
    for name in ('source-commit', 'source-digest'):
        parser.add_argument('--'+name)
    for name in ('setup-doc', 'output'):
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
        require(re.fullmatch('[0-9a-f]{64}', args.source_digest), 'Source digest format')
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed source digest')
        verify_source_commit(args.source_commit, sources)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed', network_access=False, credentials_loaded=False)))
            return 0
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T494', schema_version=1, status='running', read_only=True,
        fixed_target=dict(schema='S_Data', table='s_item', idx=8115),
        exclusive_root_lease_attested=True, fixed_selects_authorized=True, lock_acquired=False,
        source_commit=args.source_commit, source_digest=args.source_digest, source_sha256_start=sources,
        configuration_eligible=False, inspection_complete=False, observations_provisional_until_normal_logout=True,
        console_logged_out=True, queries_dispatched=0, maximum_queries=3,
        query_sha256=[sha(q.encode()) for q in QUERIES], retries=0, game_actions=False,
        service_process_access=False, account_queries=False, gateway_access=False,
        production_enabled=False, runtime_loaded_verified=False, live_transfer_verified=False,
        persistence_verified=False, limits=LIMITS, maximum_console_sessions=1,
        console_sessions_started=0, console_completed_steps=0, root_action_required=False,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    writer = shared.ReportWriter(output)
    try:
        writer.write(result)
        with prior.total_deadline():
            inspect_profile(result, args, sources, lambda: writer.write(result))
    except Exception:
        result.update(status='failed', error='inspection_failed', configuration_eligible=False,
                      inspection_complete=False, observations_provisional_until_normal_logout=True)
    result['root_action_required'] = result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        writer.write(result)
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'configuration_eligible', 'console_logged_out', 'root_action_required')}))
    return 0 if result['inspection_complete'] and result['configuration_eligible'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
