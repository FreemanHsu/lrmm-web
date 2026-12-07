"""T475 root-only fixed slot2 empty-item-warehouse selected-field save check.

Import/help/digest are offline. Execution uses bounded fixed SELECTs, actual
strict offline samples, root exclusivity attestation and normal console logout.
No gameplay, arbitrary SQL, process access, automatic retry or full-save claim.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.request

import check_storage_configuration as configuration
import storage_save_model as model

ROOT = Path(__file__).resolve().parents[1]
transport, prior = configuration.transport, configuration.prior
require, sha = prior.require, prior.sha
# Exactly the reviewed T461 framing patch over T250's bounded console transport.
# No legacy run_console (which can reuse a shell) is called.
REMOTE = configuration.REMOTE
QUERY_PLAN, QUERIES = model.QUERY_PLAN, model.QUERIES
REPORT = 'docs/evidence/t471-storage-01/report.json'
REPORT_SHA = '14cdc98b439c76a7de4145050e544a585012318374a1682b593b06bf7b5d8e88'
OWN = ('tools/check_storage_save.py', 'tools/storage_save_model.py',
       'tests/unit/test_storage_save.py', 'docs/tasks/T475-storage-save.md')
SOURCE_NAMES = tuple(sorted(set(configuration.SOURCE_NAMES) | set(OWN) | {
    REPORT, 'docs/tasks/T472-storage-save-ownership.md', 'docs/evidence/t472-storage-ownership-source.json',
    'docs/tasks/T460-storage-server-contract.md', 'docs/evidence/t460-storage-source.json'}))
LIMITS = [
    'Only fixed name1707120702/slot2/type0 resolves the account; no account key is output.',
    'Shared-account u_store/u_store_item; not character-exclusive storage or a cross-character test.',
    'Pinned T471 failed/refresh remains failed; only its dual-confirmed roundtrip and selected final fields are reused.',
    'Comparison expects an empty item warehouse, state3/capacity40, stored gold4200000000, bag3 ordinary5904x1 and GP9000.',
    'No u_store_hench/pet SQL, other inventory, full-save, atomic snapshot, queue barrier or crash durability claim.',
    'Nonempty warehouse rows are observed and mismatch the fixed baseline; no full-detail wire comparison is inferred.',
    'Serials are decimal strings; wire has no permanent serial/time identity. NULL timestamps remain explicit.',
    'Root lease and unchanged selected baseline are attestations, not an acquired lock or process verification.',
    'No automatic retry. Unknown console logout requires root resolution before further console use.'
]


def source_fingerprints():
    result = {p: sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(result[REPORT] == REPORT_SHA, 'Pinned evidence differs')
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


def read_baseline():
    raw = prior.no_symlink(ROOT/REPORT).read_bytes()
    require(len(raw) <= transport.MAX_REPORT_BYTES and sha(raw) == REPORT_SHA, 'Pinned baseline bytes')
    return model.baseline(json.loads(raw, object_pairs_hook=transport.unique_pairs))


def strict_offline(state, expected):
    clean = prior.require_offline(state)
    require(clean == expected and 'world' in state and state['world'] is None
        and state.get('character_selection') is None and state.get('pending') is None,
        'Actual strict offline identity required')
    t = state['transport']
    require(type(t.get('zone_connections')) is int and t['zone_connections'] == 0
        and t.get('handoffs') == [] and t.get('manager_login_result') is None
        and t.get('zone_port') is None, 'Actual closed transport required')
    return dict(clean, world=None, character_selection=None, pending=None,
                transport=dict(clean['transport'], zone_connections=0, handoffs=[],
                               manager_login_result=None, zone_port=None))


def offline_state():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), prior.NoRedirect())
    request = urllib.request.Request(prior.STATE_URL, method='GET')
    with opener.open(request, timeout=5) as response:
        require(response.status == 200 and response.geturl() == prior.STATE_URL, 'State response')
        raw = response.read(transport.MAX_REPORT_BYTES+1)
    require(len(raw) <= transport.MAX_REPORT_BYTES, 'State byte bound')
    return json.loads(raw, object_pairs_hook=transport.unique_pairs)


def run_console(credentials, query):
    keys = {'system_user', 'system_password', 'db_user', 'db_password'}
    require(type(query) is str and query in QUERIES, 'Fixed SELECT allowlist')
    require(type(credentials) is dict and set(credentials) == keys and all(
        type(v) is str and 0 < len(v) <= 1024 and not any(c in v for c in '\r\n\0')
        for v in credentials.values()), 'Credential shape')
    payload = dict(credentials, query=query)
    try:
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'],
            input=REMOTE.replace('PAYLOAD', repr(payload), 1), text=True, capture_output=True, timeout=50)
    except subprocess.TimeoutExpired:
        raise transport.transport_failure('ssh_timeout') from None
    except Exception:
        raise transport.transport_failure('transport_error') from None
    finally:
        payload.clear()
    if process.returncode != 0:
        raise transport.transport_failure('ssh_failed')
    try:
        require(len(process.stdout.encode()) <= 32768, 'Reply byte bound')
        reply = json.loads(process.stdout, object_pairs_hook=transport.unique_pairs)
        require(type(reply) is dict and reply.get('read_only') is True, 'Read-only reply')
        if 'diagnostic' in reply:
            require(set(reply) == {'read_only', 'console_logged_out', 'diagnostic'}, 'Failure envelope')
            diagnostic = transport.checked_diagnostic(reply['diagnostic'])
            require(type(reply['console_logged_out']) is bool
                and reply['console_logged_out'] == diagnostic['console_logged_out'], 'Logout mismatch')
        else:
            require(set(reply) == {'read_only', 'console_logged_out', 'npc_columns', 'tabular_rows', 'result_frame'}
                and reply['console_logged_out'] is True and reply['npc_columns'] == [], 'Complete envelope')
            require(type(reply['result_frame']) is str and reply['result_frame'] in configuration.FRAME_REASONS,
                    'Frame enum')
            diagnostic = None
    except Exception:
        raise transport.transport_failure('invalid_reply') from None
    if diagnostic is not None:
        raise transport.ConsoleFailure(diagnostic)
    # Normal logout is already proven even when framing or data later fails.
    if reply['result_frame'] != 'complete':
        raise configuration.ConfigurationFailure(reply['result_frame'])
    return reply['tabular_rows']


def inspect_save(result, args, sources, expected):
    credentials = {}
    data = {}
    index = 0

    def guard():
        require(source_fingerprints() == sources, 'Source drift')
        # Hashes cover every imported helper and pinned evidence, HEAD cannot switch unnoticed.
        p = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                           capture_output=True, timeout=10)
        require(p.returncode == 0 and p.stdout.decode().strip() == args.source_commit, 'Source HEAD drift')

    def sample():
        guard()
        sample_value = strict_offline(offline_state(), expected)
        guard()
        result.setdefault('offline_samples', []).append(sample_value)

    def query(step):
        nonlocal index
        require(index < len(QUERY_PLAN) and QUERY_PLAN[index][0] == step, 'Fixed query order')
        sample()
        _, sql = QUERY_PLAN[index]
        index += 1  # Consume before transport can send any bytes; no retries.
        result.update(query_step=step, queries_dispatched=index, console_logged_out=False)
        try:
            value = run_console(credentials, sql)
            result['console_logged_out'] = True
        except configuration.ConfigurationFailure as error:
            result.update(console_logged_out=True, diagnostic=error.diagnostic)
            raise
        except transport.ConsoleFailure as error:
            result.update(console_logged_out=error.diagnostic['console_logged_out'], console_diagnostic=error.diagnostic)
            raise
        finally:
            sample()
        return value

    try:
        verify_source_commit(args.source_commit, sources)
        sample()  # No credentials/console before all source and actual offline checks.
        credentials = prior.load_credentials(args.setup_doc)
        model.validate_tables(query('tables'))
        metadata = []
        for step, tables in (('storage_schema', ('u_store', 'u_store_item')),
                             ('role_schema', ('u_hero', 'u_item'))):
            observed = query(step)
            maximum = sum(len(model.COLUMNS[t]) for t in tables) + 1
            # Fixed numeric metadata tags only: preserve unsupported-type (0)
            # evidence for root review without exposing arbitrary SQL output.
            if (type(observed) is list and len(observed) <= maximum
                and all(type(row) is list and len(row) == 5 and all(
                    n is None or type(n) is int and 0 <= n <= 65535 for n in row) for row in observed)):
                result.setdefault('metadata_observations', {})[step] = observed
            metadata += model.validate_metadata(observed, tables)
        data['identity_before'] = query('identity_before')
        model.identity(data['identity_before'])  # Unique account resolution before account SELECTs.
        data['counts_before'] = query('counts_before')
        model.counts(data['counts_before'])
        for step in ('store', 'items', 'hero', 'bag', 'counts_after', 'identity_after'):
            data[step] = query(step)
        comparison = model.compare(data)
        sample()
        require(index == len(QUERY_PLAN), 'Complete query plan')
        result.update(status='selected_fields_observed', comparison=comparison,
            selected_fields_match=comparison['state'] == 'compared_fields_match',
            inspection_complete=True, metadata=metadata, source_sha256_end=sources)
    finally:
        credentials.clear()


def argument_parser():
    parser = prior.SafeParser(description=__doc__, allow_abbrev=False)
    for name in ('print-source-digest', 'read-only', 'exclusive-root-lease', 'baseline-unchanged-attested'):
        parser.add_argument('--'+name, action='store_true')
    for name in ('source-commit', 'source-digest'):
        parser.add_argument('--'+name)
    for name in ('setup-doc', 'output'):
        parser.add_argument('--'+name, type=Path)
    for name in ('expected-offline-epoch', 'expected-close-epoch'):
        parser.add_argument('--'+name, type=int)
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
        require(all(v for k, v in vars(args).items() if k != 'print_source_digest'), 'All root opt-ins required')
        require(re.fullmatch('[0-9a-f]{64}', args.source_digest), 'Source digest format')
        expected = transport.expected_offline(args.expected_offline_epoch, args.expected_close_epoch)
        require(args.expected_offline_epoch >= 102, 'Baseline must precede inspection')
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed source digest')
        verify_source_commit(args.source_commit, sources)
        baseline = read_baseline()
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T475', schema_version=1, status='running', read_only=True,
        fixed_target=dict(name=model.NAME, slot=model.SLOT, type=0), baseline=baseline,
        baseline_report_sha256=REPORT_SHA, baseline_unchanged_attested=True,
        exclusive_root_lease_attested=True, lock_acquired=False, source_commit=args.source_commit,
        source_digest=args.source_digest, source_sha256_start=sources,
        expected_offline=expected, selected_fields_match=False, inspection_complete=False,
        console_logged_out=True, queries_dispatched=0, maximum_queries=len(QUERY_PLAN),
        query_sha256=[sha(q.encode()) for q in QUERIES], retries=0, game_actions=False,
        service_process_access=False, persistence='partial_field_observation', limits=LIMITS,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with prior.total_deadline():
            inspect_save(result, args, sources, expected)
    except Exception:
        result.update(status='failed', error='inspection_failed', selected_fields_match=False,
                      inspection_complete=False)
    result['root_action_required'] = result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        output = prior.validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, allow_nan=False, indent=2)+'\n')
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'selected_fields_match', 'console_logged_out')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
