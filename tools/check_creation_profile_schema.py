"""T185: opt-in fixed gamedata.s_hero metadata only, under root's existing lease.

Import/digest mode is offline. No game/account rows, dynamic SQL or retries.
The schema name is a bounded hypothesis, not a confirmed Manager database.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import signal
import urllib.request

from check_inventory_save import load_credentials, run_console

ROOT = Path(__file__).resolve().parents[1]
STATE_URL = 'http://127.0.0.1:18800/api/state'
MAX_COLUMNS = 64
TOTAL_TIMEOUT_SECONDS = 180
TABLE_QUERY = (
    "SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_SCHEMA,'__',TABLE_NAME) "
    "FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' "
    "AND BINARY TABLE_NAME='s_hero' LIMIT 2;"
)
COLUMN_COUNT_QUERY = (
    "SELECT 185,COUNT(*) FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' "
    "AND BINARY TABLE_NAME='s_hero';"
)
# One extra metadata row detects overflow; accepted reports contain at most 64.
SCHEMA_QUERY = (
    "SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',COLUMN_NAME,'__',DATA_TYPE) "
    "FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' "
    "AND BINARY TABLE_NAME='s_hero' ORDER BY ORDINAL_POSITION LIMIT 65;"
)
LIMITS = [
    'Only metadata for the exact gamedata.s_hero hypothesis is queried.',
    'not_found means no matching table in gamedata at this observation; no other schema is searched.',
    'No game/account/hero rows, initial values, SELECT *, dynamic data queries or SQL mutations.',
    'At most 64 columns are accepted; the 65th row is an overflow sentinel.',
    'Parsed column count must match the separate fixed metadata COUNT; unsupported tokens fail closed.',
    'No transaction, atomic metadata snapshot, creation authorization or operation lease acquisition.',
    'Source hashes describe disk files, not the running gateway; source commit is operator-attested.',
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_fingerprints():
    paths = [Path(__file__).resolve(), ROOT / 'tools/check_inventory_save.py']
    paths += sorted((ROOT / 'gateway').glob('*.py'))
    paths += sorted((ROOT / 'web').glob('*.js'))
    paths += [ROOT / 'web/index.html']
    return {str(path.relative_to(ROOT)): sha(path.read_bytes()) for path in paths}


def source_digest(fingerprints):
    return sha(json.dumps(fingerprints, sort_keys=True, separators=(',', ':')).encode())


def require_offline(state):
    require(isinstance(state, dict), 'Invalid state')
    require(state.get('mode') == 'standalone' and state.get('phase') == 'offline'
            and state.get('connected') is False and state.get('ready') is False,
            'Expected strict standalone offline')
    for key in ('epoch', 'retry'):
        require(type(state.get(key)) is int and 0 <= state[key] < 2 ** 32, 'Invalid state counter')
    transport = state.get('transport')
    require(isinstance(transport, dict) and isinstance(transport.get('last_close'), dict)
            and transport['last_close'].get('complete') is True, 'Complete close not confirmed')
    return {**{key: state[key] for key in ('mode', 'phase', 'connected', 'ready', 'epoch', 'retry')},
            'transport': {'last_close': {'complete': True}}}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('State redirect refused')


def offline_state():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(STATE_URL, method='GET')
    with opener.open(request, timeout=5) as response:
        require(response.status == 200 and response.geturl() == STATE_URL, 'Unexpected state response')
        data = response.read(4 * 1024 * 1024 + 1)
    require(len(data) <= 4 * 1024 * 1024, 'State response too large')
    return require_offline(json.loads(data))


def validate_table(rows):
    require(isinstance(rows, list) and len(rows) <= 1, 'Invalid table cardinality')
    if not rows:
        return False
    row = rows[0]
    require(isinstance(row, dict) and set(row) == {'ordinal', 'name'}
            and type(row['ordinal']) is int and row['ordinal'] == 1
            and row['name'] == 'gamedata__s_hero', 'Expected exact base table identity')
    return True


def validate_column_count(rows):
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], list)
            and len(rows[0]) == 2 and type(rows[0][0]) is int and rows[0][0] == 185
            and type(rows[0][1]) is int and 0 <= rows[0][1] <= MAX_COLUMNS,
            'Invalid fixed metadata count')
    return rows[0][1]


def validate_schema(rows, expected_count):
    require(type(expected_count) is int and 1 <= expected_count <= MAX_COLUMNS,
            'Invalid expected schema count')
    require(isinstance(rows, list) and 1 <= len(rows) <= MAX_COLUMNS, 'Invalid schema cardinality')
    require(len(rows) == expected_count, 'Metadata count mismatch')
    columns, names, ordinals = [], set(), set()
    for row in rows:
        require(isinstance(row, dict) and set(row) == {'ordinal', 'name'}
                and type(row['ordinal']) is int and 1 <= row['ordinal'] <= MAX_COLUMNS
                and isinstance(row['name'], str), 'Invalid column metadata')
        parts = row['name'].rsplit('__', 1)
        require(len(parts) == 2 and all(re.fullmatch(r'[A-Za-z0-9_]{1,64}', p) for p in parts),
                'Invalid column encoding')
        name, dtype = parts
        require(name not in names and row['ordinal'] not in ordinals, 'Duplicate metadata')
        names.add(name)
        ordinals.add(row['ordinal'])
        columns.append(dict(ordinal=row['ordinal'], column=name, type=dtype))
    require(ordinals == set(range(1, len(rows) + 1)), 'Noncontiguous metadata')
    return sorted(columns, key=lambda column: column['ordinal'])


def validate_output(path):
    absolute = path.absolute()
    require(not any(p.is_symlink() for p in (absolute, *absolute.parents)), 'Symlink output refused')
    resolved = absolute.resolve()
    require(resolved.is_relative_to((ROOT / 'var').resolve()) and resolved.suffix == '.json'
            and not resolved.exists(), 'Expected new var JSON')
    return resolved


@contextmanager
def total_deadline():
    # Main-thread Unix CLI only. Refuse to replace another caller's active timer.
    require(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0), 'Existing timer refused')
    previous = signal.getsignal(signal.SIGALRM)
    def expired(signum, frame):
        raise TimeoutError('Inspection total deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, TOTAL_TIMEOUT_SECONDS)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def inspect_schema(result, expected_sources, setup_doc):
    """Tests replace all external helpers. No retries or automatic recovery."""
    def guard():
        require(source_fingerprints() == expected_sources, 'Source drift')

    def sample(key):
        guard()
        result['inspection_stage'] = key
        state = require_offline(offline_state())
        guard()
        if 'offline_before' in result:
            require(state == result['offline_before'], 'Offline epoch/retry changed')
        result[key] = state

    def query(step, sql, key='npc_columns'):
        guard()
        result.update(inspection_stage='schema_read', schema_step=step, console_logged_out=False)
        metadata = run_console({**credentials, 'query': sql, 'logout_existing': True})
        require(isinstance(metadata, dict) and metadata.get('read_only') is True
                and metadata.get('console_logged_out') is True, 'Read/logout not confirmed')
        result['console_logged_out'] = True
        guard()
        result['inspection_stage'] = 'schema_validate'
        return metadata.get(key)

    sample('offline_before')
    result['inspection_stage'] = 'credentials_memory'
    credentials = load_credentials(setup_doc)
    try:
        guard()
        exists = validate_table(query('base_table', TABLE_QUERY))
        result['base_table_found'] = exists
        if exists:
            sample('offline_before_column_count')
            result['column_count'] = validate_column_count(
                query('column_count', COLUMN_COUNT_QUERY, 'tabular_rows'))
            sample('offline_before_columns')
            result['schema'] = validate_schema(query('columns', SCHEMA_QUERY), result['column_count'])
        sample('offline_after')
        guard()
        result['source_sha256_end'] = source_fingerprints()
        require(result['source_sha256_end'] == expected_sources, 'Source drift at completion')
        result.update(status='schema_observed' if exists else 'not_found', inspection_stage='complete')
    finally:
        credentials.clear()


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError('Invalid arguments')


def argument_parser():
    parser = SafeParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--print-source-digest', action='store_true')
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--read-only', action='store_true')
    parser.add_argument('--setup-doc', type=Path)
    parser.add_argument('--source-digest')
    parser.add_argument('--source-commit')
    parser.add_argument('--output', type=Path)
    return parser


def main(argv=None):
    try:
        args = argument_parser().parse_args(argv)
        if args.print_source_digest:
            require(not any((args.exclusive_root_lease, args.read_only, args.setup_doc,
                             args.source_digest, args.source_commit, args.output)), 'Mixed digest mode')
            print(source_digest(source_fingerprints()))
            return 0
        require(args.exclusive_root_lease and args.read_only and args.setup_doc is not None
                and args.output is not None and args.source_digest is not None
                and isinstance(args.source_commit, str)
                and re.fullmatch(r'[0-9a-f]{7,40}', args.source_commit), 'Execution opt-ins required')
        output = validate_output(args.output)
        fingerprints = source_fingerprints()
        require(source_digest(fingerprints) == args.source_digest, 'Reviewed source digest differs')
    except Exception:
        print(json.dumps({'status': 'refused', 'error': 'preflight_failed'}))
        return 1
    result = dict(tool='T185', status='running', read_only=True,
                  schema_hypothesis='gamedata', table='s_hero', schema=[], base_table_found=False,
                  creation_authorized=False, exclusive_root_lease_attested=True, lock_acquired=False,
                  source_sha256_start=fingerprints, source_digest=args.source_digest,
                  source_commit_attested=args.source_commit,
                  metadata_queries=[{'query': sql, 'sha256': sha(sql.encode())}
                                    for sql in (TABLE_QUERY, COLUMN_COUNT_QUERY, SCHEMA_QUERY)],
                  limits=LIMITS, console_logged_out=False, total_timeout_seconds=TOTAL_TIMEOUT_SECONDS,
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with total_deadline():
            inspect_schema(result, fingerprints, args.setup_doc)
    except Exception as error:
        result.update(status='failed', error='inspection_failed')
        result['error_type'] = type(error).__name__ if type(error).__name__ in {
            'ValueError', 'RuntimeError', 'TimeoutExpired', 'URLError', 'HTTPError',
            'TimeoutError', 'OSError', 'FileNotFoundError'} else 'other'
        # Only a fixed stage vocabulary, never exception text or raw console.
        if type(error) is RuntimeError:
            match = re.search(r'; stage=(query|password_prompt|login_or_shell|shell_prompt|unknown)(?:;|$)', str(error))
            if match:
                result['console_failure_stage'] = match[1]
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    except Exception:
        print(json.dumps({'status': 'failed', 'error': 'output_failed'}))
        return 1
    print(json.dumps({key: result[key] for key in ('status', 'read_only', 'creation_authorized')}))
    return 0 if result['status'] in ('schema_observed', 'not_found') else 1


if __name__ == '__main__':
    raise SystemExit(main())
