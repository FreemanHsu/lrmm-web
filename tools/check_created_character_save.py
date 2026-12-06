"""T190 fixed newly-created character persistence observation; opt-in root only.

Import/digest mode is offline. Fixed uid 1 / slot 1 only, no game actions,
config discovery, arbitrary SQL, account rows, retries or automatic recovery.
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
from check_creation_slot import (TABLES, TABLE_QUERY, SCHEMA_QUERY as OWNER_SCHEMA_QUERY,
                                 validate_tables, validate_schema as validate_owner_schema)

ROOT = Path(__file__).resolve().parents[1]
STATE_URL = 'http://127.0.0.1:18800/api/state'
TOTAL_TIMEOUT_SECONDS = 180
CREATION_REPORT = ROOT / 'docs/evidence/t186-character-creation-live-01/report.json'
CREATION_SHA = 'a7805fb183e21708bbc9841cbe0574345eb30c7cc2f02baa09467c775b75c168'
SLOT_REPORT = ROOT / 'docs/evidence/t167-creation-slot-readonly-05.json'
SLOT_SHA = 'b1edee7088be7203156e48fe73d3ddd6e8f58071f1b9315d24b44a272a3b8d05'
STATIC_SOURCE = ROOT / 'tools/research_creation_initial_profile.py'
STATIC_SHA = 'b75cbc6b47a453463dcd9d6a7994d080f6855b428e5a81cf96d736be195110cc'
FIXED_TARGET = dict(slot=1, name='1707120701', type=0, level=1)
FIELDS = ('id_idx', 'hero_order', 'serial', 'hero_type', 'avatar_head', 'baselevel',
          'str', 'dex', 'aim', 'luck', 'now_zone_idx', 'init_pos_layer',
          'revive_zone_idx', 'speed_move', 'skill_point')
FIELD_BITS = dict(zip(FIELDS, (32, 8, 64, 8, 16, 16, 16, 16, 16, 16, 16, 8, 16, 8, 16)))
EXPECTED = dict(id_idx=1, hero_order=1, hero_type=0, avatar_head=8569, baselevel=1,
                str=6, dex=5, aim=5, luck=5, skill_point=0)
# This is a selected-column gate, not a complete schema inventory. Exact required
# keys/cardinality catch an omitted unsupported/NULL metadata transport record.
HERO_SCHEMA_QUERY = (
    "SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',COLUMN_NAME,'__',DATA_TYPE) "
    "FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' "
    "AND BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME IN ("
    + ','.join("'" + name + "'" for name in FIELDS + ('name',)) + ') LIMIT 17;'
)
COUNT_QUERIES = tuple(
    f'SELECT {1901 + index},COUNT(*) FROM gamedata.{table} WHERE {owner}=1 AND {slot}=1;'
    for index, (table, owner, slot) in enumerate(TABLES)
)
# Two bounded single statements reduce console login/logout churn. UNION ALL
# keeps duplicate transport rows visible to the exact-marker validator.
COUNT_GROUP_QUERIES = tuple(
    ' UNION ALL '.join(sql[:-1] for sql in COUNT_QUERIES[start:start + 3]) + ';'
    for start in (0, 3)
)
HERO_QUERY = (
    "SELECT 1900,COALESCE(BINARY name=BINARY '1707120701',0),"
    + ','.join('`' + field + '`' for field in FIELDS)
    + ' FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=1 LIMIT 2;'
)
QUERIES = (TABLE_QUERY, OWNER_SCHEMA_QUERY, HERO_SCHEMA_QUERY, *COUNT_GROUP_QUERIES,
           HERO_QUERY, COUNT_QUERIES[0])
LIMITS = [
    'Fixed gamedata uid=1/slot=1 only; name is an equality flag, never returned text.',
    'Creation fields are justified by archived T184 INSERT; live selected-column metadata is required.',
    'Six owner-table counts include no item, pet, quest, guild or skill row contents.',
    'Two groups of three counts, schema and hero row are separate SELECTs, not an atomic snapshot.',
    'Matching identity/attributes/head/level/skill_point proves only this observed stored row.',
    'Map/layer/speed/serial are observations, not asserted runtime configuration defaults.',
    'No Zone entry, initial assets, transaction durability, crash recovery or whole-account verification.',
    'Historical T186 listed evidence and disk hashes do not prove currently loaded service code.',
    'Root lease/loaded-source attestations are not locks; no creation, journal changes or retries.',
]


def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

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

class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError('Invalid arguments')


def no_symlink(path):
    absolute = path.absolute()
    require(not any(p.is_symlink() for p in (absolute, *absolute.parents)), 'Symlink refused')
    return absolute


def source_fingerprints():
    paths = [Path(__file__).resolve(), ROOT / 'tools/check_inventory_save.py',
             ROOT / 'tools/check_creation_slot.py', CREATION_REPORT, SLOT_REPORT, STATIC_SOURCE]
    paths += sorted((ROOT / 'gateway').glob('*.py'))
    paths += sorted((ROOT / 'web').glob('*.js'))
    paths += [ROOT / 'web/index.html']
    return {str(path.relative_to(ROOT)): sha(no_symlink(path).read_bytes()) for path in paths}


def validate_evidence():
    """Only pinned public report bytes; never the live production journal."""
    for path, wanted in ((CREATION_REPORT, CREATION_SHA), (SLOT_REPORT, SLOT_SHA),
                         (STATIC_SOURCE, STATIC_SHA)):
        require(sha(no_symlink(path).read_bytes()) == wanted, 'Evidence hash differs')
    creation = json.loads(CREATION_REPORT.read_bytes())
    require(creation.get('tool') == 'T186' and creation.get('status') == 'passed'
            and creation.get('actual_game_server') is True and creation.get('synthetic_events') is False
            and creation.get('relogin_listed') is True and creation.get('ended_offline') is True
            and creation.get('source_hashes_stable') is True
            and creation.get('fixed_target') == FIXED_TARGET, 'Creation not confirmed listed')
    require(creation.get('server_result', {}).get('code') == 0
            and creation['server_result'].get('listed') is True, 'Missing successful listing')
    requested = creation.get('requested', {})
    require(all(requested.get(k) == v for k, v in dict(slot=1, name='1707120701', type=0,
            head=8569, attributes=dict(str=6, dex=5, aim=5, luck=5)).items()), 'Wrong creation target')
    steps = creation.get('steps', [])
    require(steps and steps[-1].get('step') == 'second_closed', 'Missing final close')
    final = dict(steps[-1], transport={'last_close': creation.get('closes', [None])[-1]})
    expected_offline = require_offline(final)
    require(expected_offline['epoch'] == 4 and expected_offline['retry'] == 0
            and expected_offline['transport']['last_close'] == {
                'epoch': 3, 'complete': True, 'roles': ['login', 'manager']}, 'Unexpected historical close')
    listed = [step for step in steps if step.get('step') in
              ('created_new_selection', 'second_readonly_waiting')]
    require(len(listed) == 2 and all(
        [row for row in step.get('characters', []) if row.get('slot') == 1] == [FIXED_TARGET]
        for step in listed), 'Missing exact listed target')
    slot = json.loads(SLOT_REPORT.read_bytes())
    require(slot.get('tool') == 'T167' and slot.get('status') == 'slot_empty'
            and slot.get('read_only') is True and slot.get('console_logged_out') is True
            and slot.get('counts') == {table: 0 for table, _, _ in TABLES}, 'Invalid prior empty slot')
    return expected_offline


def validate_hero_schema(rows):
    wanted = set(FIELDS) | {'name'}
    require(isinstance(rows, list) and len(rows) == len(wanted), 'Missing required metadata')
    seen, ordinals, clean = set(), set(), []
    for row in rows:
        require(isinstance(row, dict) and set(row) == {'ordinal', 'name'}
                and type(row['ordinal']) is int and 1 <= row['ordinal'] <= 4096
                and isinstance(row['name'], str), 'Invalid metadata')
        parts = row['name'].split('__')
        require(len(parts) == 2, 'Invalid metadata encoding')
        name, dtype = parts
        require(name in wanted and name not in seen and row['ordinal'] not in ordinals,
                'Unexpected or duplicate metadata')
        require(dtype in (('char', 'varchar', 'binary', 'varbinary') if name == 'name'
                          else ('tinyint', 'smallint', 'mediumint', 'int', 'bigint')),
                'Expected integer or name string column')
        seen.add(name)
        ordinals.add(row['ordinal'])
        clean.append(dict(column=name, type=dtype, ordinal=row['ordinal']))
    require(seen == wanted, 'Incomplete required metadata')
    return sorted(clean, key=lambda item: item['ordinal'])


def validate_count(rows, marker):
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], list)
            and len(rows[0]) == 2 and all(type(v) is int for v in rows[0])
            and rows[0][0] == marker and 0 <= rows[0][1] < 2 ** 64, 'Invalid owner count')
    return rows[0][1]


def validate_count_group(rows, first_marker):
    require(type(first_marker) is int and first_marker in (1901, 1904), 'Invalid count group')
    require(isinstance(rows, list) and len(rows) == 3, 'Expected three owner counts')
    expected = set(range(first_marker, first_marker + 3))
    found = {}
    for row in rows:
        require(isinstance(row, list) and len(row) == 2 and type(row[0]) is int
                and row[0] in expected and row[0] not in found,
                'Unexpected or duplicate count marker')
        found[row[0]] = validate_count([row], row[0])
    require(set(found) == expected, 'Incomplete count group')
    return found


def validate_hero(rows):
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], list)
            and len(rows[0]) == len(FIELDS) + 2 and all(type(v) is int for v in rows[0]),
            'Expected one complete numeric hero row')
    require(rows[0][:2] == [1900, 1], 'Hero marker/name differs')
    record = dict(zip(FIELDS, rows[0][2:]))
    require(all(0 <= value < 2 ** FIELD_BITS[field] for field, value in record.items()),
            'Hero field exceeds supported width')
    require(all(record[k] == v for k, v in EXPECTED.items()),
            'Creation fields differ')
    return dict(record, name_exact_match=True)


def inspect_save(result, expected_sources, setup_doc, expected_offline):
    """No SQL until pinned T186 listed evidence and independent offline guards."""
    def guard():
        require(source_fingerprints() == expected_sources, 'Source drift')

    def sample(key):
        guard()
        result['inspection_stage'] = key
        state = require_offline(offline_state())
        guard()
        require(state == expected_offline and state['retry'] == 0, 'Offline state changed')
        result[key] = state

    def query(step, sql, key='tabular_rows'):
        sample('offline_before_' + step)
        result.update(inspection_stage='console_read', query_step=step, console_logged_out=False)
        metadata = run_console({**credentials, 'query': sql, 'logout_existing': True})
        require(isinstance(metadata, dict) and metadata.get('read_only') is True
                and metadata.get('console_logged_out') is True, 'Read/logout not confirmed')
        result['console_logged_out'] = True
        guard()
        sample('offline_after_' + step)
        return metadata.get(key)

    sample('offline_before')
    result['inspection_stage'] = 'credentials_memory'
    credentials = load_credentials(setup_doc)
    try:
        guard()
        tables = validate_tables(query('tables', TABLE_QUERY, 'npc_columns'))
        owners = validate_owner_schema(query('owners', OWNER_SCHEMA_QUERY, 'npc_columns'))
        schema = validate_hero_schema(query('hero_schema', HERO_SCHEMA_QUERY, 'npc_columns'))
        counts = {}
        for index, sql in enumerate(COUNT_GROUP_QUERIES):
            group = validate_count_group(query('count_group_' + str(index + 1), sql),
                                         1901 + 3 * index)
            counts.update({TABLES[marker - 1901][0]: value for marker, value in group.items()})
            if index == 0:
                require(counts['u_hero'] == 1, 'Expected exactly one stored hero')
        hero = validate_hero(query('hero', HERO_QUERY))
        require(validate_count(query('hero_count_after', COUNT_QUERIES[0]), 1901) == 1,
                'Owner cardinality changed')
        sample('offline_after')
        end = source_fingerprints()
        require(end == expected_sources, 'Source drift at completion')
        # No partial row/count claims when any read, final state or source check fails.
        result.update(status='stored_creation_observed', inspection_stage='complete',
                      source_sha256_end=end, base_tables=tables, owner_schema=owners,
                      creation_schema=schema, counts=counts, hero=hero,
                      creation_fields_match=True, hero_count_after=1)
    finally:
        credentials.clear()


def argument_parser():
    parser = SafeParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--print-source-digest', action='store_true')
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--loaded-source-attested', action='store_true')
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
            require(not any((args.exclusive_root_lease, args.loaded_source_attested, args.read_only,
                             args.setup_doc, args.source_digest, args.source_commit, args.output)),
                    'Mixed digest mode')
            print(source_digest(source_fingerprints()))
            return 0
        require(args.exclusive_root_lease and args.loaded_source_attested and args.read_only
                and args.setup_doc is not None and args.output is not None
                and isinstance(args.source_digest, str) and re.fullmatch(r'[0-9a-f]{64}', args.source_digest)
                and isinstance(args.source_commit, str) and re.fullmatch(r'[0-9a-f]{7,40}', args.source_commit),
                'Execution opt-ins required')
        output = validate_output(args.output)
        no_symlink(args.setup_doc)
        expected_offline = validate_evidence()
        fingerprints = source_fingerprints()
        require(source_digest(fingerprints) == args.source_digest, 'Reviewed source digest differs')
    except Exception:
        print(json.dumps({'status': 'refused', 'error': 'preflight_failed'}))
        return 1
    result = dict(tool='T190', status='running', read_only=True, uid=1, slot=1,
                  creation_fields_match=False, hero=None, counts=None,
                  creation_report_sha256=CREATION_SHA, prior_slot_report_sha256=SLOT_SHA,
                  static_insert_source_sha256=STATIC_SHA, field_supported_bits=FIELD_BITS,
                  exclusive_root_lease_attested=True, loaded_source_attested_by_root=True,
                  lock_acquired=False, game_actions=False, creation_authorized=False,
                  source_sha256_start=fingerprints, source_digest=args.source_digest,
                  source_commit_attested=args.source_commit,
                  query_sha256=[sha(sql.encode()) for sql in QUERIES],
                  limits=LIMITS, console_logged_out=False, total_timeout_seconds=TOTAL_TIMEOUT_SECONDS,
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with total_deadline():
            inspect_save(result, fingerprints, args.setup_doc, expected_offline)
    except Exception as error:
        result.update(status='failed', error='inspection_failed')
        result['error_type'] = type(error).__name__ if type(error).__name__ in {
            'ValueError', 'RuntimeError', 'TimeoutExpired', 'URLError', 'HTTPError',
            'TimeoutError', 'OSError', 'FileNotFoundError'} else 'other'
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
    print(json.dumps({key: result[key] for key in ('status', 'read_only', 'creation_fields_match')}))
    return 0 if result['status'] == 'stored_creation_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
