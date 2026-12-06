"""T187: opt-in fixed S_Data.s_hero numeric profiles only, under root's existing lease.

Import/digest mode is offline. No game/account rows, dynamic SQL or retries.
Current database values do not prove the running Manager loaded those values.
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
TOTAL_TIMEOUT_SECONDS = 180
SCHEMA_REPORT = ROOT / 'docs/evidence/t185-creation-profile-schema-02.json'
SCHEMA_REPORT_SHA256 = 'b172a7e204bd498fa4131e1c70c6fa9b05a46d0674411cd1aa2ed240aa78bbd1'
SCHEMA_NAMES = (
    'type', 'name', 'sex', 'birth_zone_idx', 'birth_zone_layernum', 'speed_move',
    'speed_attack', 'speed_skill', 'base_str', 'base_dex', 'base_aim', 'base_luck',
    'base_ap', 'base_dp', 'base_hc', 'base_hd', 'base_hp', 'base_mp', 'res_fire',
    'res_water', 'res_earth', 'res_wind', 'res_devil', 'attr', 'make_freepoint',
    'make_bonus_item0', 'make_bonus_item1', 'make_bonus_item2', 'skill_able', 'equip_able',
)
GROUP_A = ('birth_zone_idx', 'birth_zone_layernum', 'speed_move', 'base_str', 'base_dex', 'base_aim')
GROUP_B = ('base_luck', 'make_freepoint', 'make_bonus_item0', 'make_bonus_item1', 'make_bonus_item2')
FIELD_BITS = dict(zip(GROUP_A + GROUP_B, (16, 8, 8, 16, 16, 16, 16, 16, 32, 32, 32)))
COUNT_QUERY = "SELECT 187,COUNT(*) FROM S_Data.s_hero WHERE BINARY type IN ('0','1','2','3');"
# CONCAT propagates every NULL. The final '=' sentinel makes a terminal newline
# invalid even on regexp engines where '$' can match before a final newline.
# Casts are provisional: no value is accepted or saved unless the whole flag is 1.
GROUP_A_QUERY = (
    "SELECT 1871,CAST(type AS UNSIGNED),COALESCE(CONCAT(birth_zone_idx,':',birth_zone_layernum,':',"
    "speed_move,':',base_str,':',base_dex,':',base_aim,'=') REGEXP BINARY "
    "'^[0-9]{1,10}(:[0-9]{1,10}){5}=$',0),CAST(birth_zone_idx AS UNSIGNED),"
    "CAST(birth_zone_layernum AS UNSIGNED),CAST(speed_move AS UNSIGNED),CAST(base_str AS UNSIGNED),"
    "CAST(base_dex AS UNSIGNED),CAST(base_aim AS UNSIGNED) FROM S_Data.s_hero "
    "WHERE BINARY type IN ('0','1','2','3') ORDER BY BINARY type LIMIT 5;"
)
GROUP_B_QUERY = (
    "SELECT 1872,CAST(type AS UNSIGNED),COALESCE(CONCAT(base_luck,':',make_freepoint,':',"
    "make_bonus_item0,':',make_bonus_item1,':',make_bonus_item2,'=') REGEXP BINARY "
    "'^[0-9]{1,10}(:[0-9]{1,10}){4}=$',0),CAST(base_luck AS UNSIGNED),CAST(make_freepoint AS UNSIGNED),"
    "CAST(make_bonus_item0 AS UNSIGNED),CAST(make_bonus_item1 AS UNSIGNED),"
    "CAST(make_bonus_item2 AS UNSIGNED) FROM S_Data.s_hero "
    "WHERE BINARY type IN ('0','1','2','3') ORDER BY BINARY type LIMIT 5;"
)
QUERIES = (COUNT_QUERY, GROUP_A_QUERY, GROUP_B_QUERY)
LIMITS = [
    'Only exact BINARY type 0,1,2,3 configuration rows from S_Data.s_hero are queried.',
    'No names, accounts, hero business rows, SELECT *, dynamic SQL or mutations.',
    'Every varchar must be non-NULL ASCII decimal with 1..10 digits; invalid flags fail closed.',
    'Loader u8/u16/u32 bounds are conservatively enforced; no truncation or wrapping.',
    'Independent COUNT must be four; both groups must have exactly one of each type.',
    'Three separate SELECTs are not an atomic snapshot; schema evidence is historical.',
    'Current S_Data values do not prove the running Manager database or loaded memory.',
    'Actual 03 templates and newly created character persistence require separate verification.',
    'No creation authorization, operation lease acquisition, retries or automatic console recovery.',
    'Source hashes describe disk files, not loaded services; source commit is operator-attested.',
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_fingerprints():
    paths = [Path(__file__).resolve(), ROOT / 'tools/check_inventory_save.py', SCHEMA_REPORT]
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
    close = transport['last_close']
    require(set(close) <= {'complete', 'epoch', 'roles'}, 'Unexpected close fields')
    if 'epoch' in close:
        require(type(close['epoch']) is int and 0 <= close['epoch'] < 2 ** 32, 'Invalid close epoch')
    if 'roles' in close:
        require(isinstance(close['roles'], list) and len(close['roles']) <= 3
                and all(role in ('login', 'manager', 'zone') for role in close['roles']),
                'Invalid closed roles')
    return {**{key: state[key] for key in ('mode', 'phase', 'connected', 'ready', 'epoch', 'retry')},
            'transport': {'last_close': {key: list(value) if key == 'roles' else value
                                        for key, value in close.items()}}}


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


def validate_schema_report():
    data = SCHEMA_REPORT.read_bytes()
    require(sha(data) == SCHEMA_REPORT_SHA256, 'Schema report hash differs')
    report = json.loads(data)
    require(isinstance(report, dict) and report.get('tool') == 'T185'
            and report.get('status') == 'schema_observed' and report.get('read_only') is True
            and report.get('base_table_found') is True and report.get('schema_hypothesis') == 'S_Data'
            and report.get('table') == 's_hero' and report.get('column_count') == 30
            and report.get('console_logged_out') is True, 'Invalid schema evidence')
    expected = [dict(ordinal=i, column=name, type='varchar') for i, name in enumerate(SCHEMA_NAMES, 1)]
    require(report.get('schema') == expected
            and all(type(row['ordinal']) is int for row in report['schema']),
            'Schema ordinal/name/type differs')


def validate_count(rows):
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], list)
            and len(rows[0]) == 2 and all(type(v) is int for v in rows[0])
            and rows[0] == [187, 4], 'Expected exactly four fixed profile rows')
    return 4


def validate_group(rows, marker, fields):
    require(isinstance(rows, list) and len(rows) == 4, 'Invalid profile cardinality')
    profiles = {}
    for row in rows:
        require(isinstance(row, list) and len(row) == len(fields) + 3
                and all(type(v) is int for v in row), 'Invalid numeric profile row')
        require(row[0] == marker and row[1] in (0, 1, 2, 3) and row[1] not in profiles
                and row[2] == 1, 'Invalid type/format marker')
        require(all(0 <= value < 2 ** FIELD_BITS[field] for field, value in zip(fields, row[3:])),
                'Value exceeds loader width')
        profiles[row[1]] = dict(zip(fields, row[3:]))
    require(set(profiles) == {0, 1, 2, 3}, 'Missing profile type')
    return profiles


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


def inspect_values(result, expected_sources, setup_doc):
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

    def query(step, sql):
        guard()
        result.update(inspection_stage='values_read', query_step=step, console_logged_out=False)
        metadata = run_console({**credentials, 'query': sql, 'logout_existing': True})
        require(isinstance(metadata, dict) and metadata.get('read_only') is True
                and metadata.get('console_logged_out') is True, 'Read/logout not confirmed')
        result['console_logged_out'] = True
        guard()
        result['inspection_stage'] = 'values_validate'
        return metadata.get('tabular_rows')

    sample('offline_before')
    result['inspection_stage'] = 'credentials_memory'
    credentials = load_credentials(setup_doc)
    try:
        guard()
        result['matching_row_count'] = validate_count(query('count', COUNT_QUERY))
        sample('offline_before_group_a')
        group_a = validate_group(query('group_a', GROUP_A_QUERY), 1871, GROUP_A)
        sample('offline_before_group_b')
        group_b = validate_group(query('group_b', GROUP_B_QUERY), 1872, GROUP_B)
        sample('offline_after')
        guard()
        result['source_sha256_end'] = source_fingerprints()
        require(result['source_sha256_end'] == expected_sources, 'Source drift at completion')
        result['profiles'] = [dict(type=i, **group_a[i], **group_b[i]) for i in range(4)]
        result.update(status='values_observed', inspection_stage='complete')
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
        validate_schema_report()
        fingerprints = source_fingerprints()
        require(source_digest(fingerprints) == args.source_digest, 'Reviewed source digest differs')
    except Exception:
        print(json.dumps({'status': 'refused', 'error': 'preflight_failed'}))
        return 1
    result = dict(tool='T187', status='running', read_only=True,
                  schema='S_Data', table='s_hero', profiles=[],
                  schema_report_sha256=SCHEMA_REPORT_SHA256, field_loader_bits=FIELD_BITS,
                  creation_authorized=False, exclusive_root_lease_attested=True, lock_acquired=False,
                  source_sha256_start=fingerprints, source_digest=args.source_digest,
                  source_commit_attested=args.source_commit,
                  numeric_queries=[{'query': sql, 'sha256': sha(sql.encode())}
                                    for sql in QUERIES],
                  limits=LIMITS, console_logged_out=False, total_timeout_seconds=TOTAL_TIMEOUT_SECONDS,
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with total_deadline():
            inspect_values(result, fingerprints, args.setup_doc)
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
    return 0 if result['status'] == 'values_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
