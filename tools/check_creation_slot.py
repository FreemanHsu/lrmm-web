"""T167 fixed uid=1/slot=1 read-only sample; only root under an existing lease.

No creation authorization, lock acquisition, game request or SQL mutation.
Import and --print-source-digest are offline; execution requires all opt-ins.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
import urllib.request

from check_inventory_save import load_credentials, run_console

ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT / 'docs/evidence/t158-character-selection-live-01/report.json'
HISTORY_SHA256 = '532bc3e7b9dc9f7988dff63dba37b002f3d76463b4ed3ce131bbc592267c9336'
STATE_URL = 'http://127.0.0.1:18800/api/state'
TABLES = (
    ('u_hero', 'id_idx', 'hero_order'),
    ('u_guildmember', 'HeroIdx', 'HeroOrder'),
    ('u_item', 'id_idx', 'hero_order'),
    ('u_hench_1', 'id_idx', 'hero_order'),
    ('u_hero_quest', 'id_idx', 'hero_order'),
    ('u_HeroSkill', 'heroIndex', 'heroSocketNum'),
)
INTEGER_TYPES = frozenset(('tinyint', 'smallint', 'mediumint', 'int', 'bigint'))
COUNT_QUERIES = tuple(
    f'SELECT {701 + index},COUNT(*) FROM gamedata.{table} WHERE {owner}=1 AND {slot}=1;'
    for index, (table, owner, slot) in enumerate(TABLES)
)
# Separate fixed SELECTs avoid the metadata JOIN. Reuse the helper's NPC_COL_
# transport for table identity + BASE TABLE boolean; validate it independently.
TABLE_QUERY = (
    "SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_NAME) "
    "FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' "
    "AND BINARY TABLE_NAME IN ("
    + ','.join(f"'{table}'" for table, _, _ in TABLES) + ') LIMIT 7;'
)
# Match exact schema/table/column case. Only twelve owner columns, never assets.
SCHEMA_QUERY = (
    "SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',TABLE_NAME,'__',COLUMN_NAME,'__',DATA_TYPE) "
    "FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' AND ("
    + ' OR '.join(
        f"(BINARY TABLE_NAME='{table}' AND BINARY COLUMN_NAME IN ('{owner}','{slot}'))"
        for table, owner, slot in TABLES
    ) + ') LIMIT 13;'
)
LIMITS = [
    'Only uid=1/slot=1 in the six fixed tables was sampled; no asset contents were read.',
    'Historical T158 slot0 list is not current slot or asset evidence.',
    'slot_empty is only this bounded SQL observation; it does not authorize creation.',
    'No atomic snapshot, race exclusion, transaction acknowledgement or persistence guarantee.',
    'Offline samples and lease attestation do not acquire or prove exclusive operation ownership.',
    'Disk source hashes do not prove which gateway code is loaded.',
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def uint(value, bits=64):
    return type(value) is int and 0 <= value < 2 ** bits


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_fingerprints():
    paths = [Path(__file__).resolve(), ROOT / 'tools/check_inventory_save.py', HISTORY]
    paths += sorted((ROOT / 'gateway').glob('*.py'))
    paths += sorted((ROOT / 'web').glob('*.js'))
    paths += [ROOT / 'web/index.html']
    return {str(path.relative_to(ROOT)): sha(path.read_bytes()) for path in paths}


def source_digest(fingerprints):
    return sha(json.dumps(fingerprints, sort_keys=True, separators=(',', ':')).encode())


def validate_history(data):
    require(sha(data) == HISTORY_SHA256, 'Expected fixed archived T158 bytes')
    report = json.loads(data)
    require(report.get('tool') == 'T158' and report.get('status') == 'passed'
            and report.get('actual_game_server') is True and report.get('synthetic_events') is False
            and report.get('ended_offline') is True, 'Expected real completed T158')
    steps = report.get('steps')
    require(isinstance(steps, list) and steps, 'Missing historical steps')
    require_offline(steps[-1])
    selected = [step for step in steps if step.get('step') in ('first_waiting', 'second_waiting')]
    require(len(selected) == 2, 'Missing historical character lists')
    for step in selected:
        selection = step.get('character_selection', {})
        characters = selection.get('characters')
        require(step.get('phase') == 'selecting' and selection.get('status') == 'waiting'
                and isinstance(characters, list) and len(characters) == 1
                and type(characters[0].get('slot')) is int and characters[0]['slot'] == 0,
                'Unexpected historical occupied slots')
    return {'report': str(HISTORY.relative_to(ROOT)), 'sha256': HISTORY_SHA256,
            'historical_occupied_slots': [0], 'current_evidence': False}


def require_offline(state):
    require(isinstance(state, dict) and state.get('mode') == 'standalone'
            and state.get('phase') == 'offline' and state.get('connected') is False
            and state.get('ready') is False and uint(state.get('epoch'), 32),
            'Expected strict standalone offline state')
    return {key: state[key] for key in ('mode', 'phase', 'connected', 'ready', 'epoch')}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('State redirect refused')


def offline_state():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(STATE_URL, method='GET')
    with opener.open(request, timeout=5) as response:
        require(response.status == 200 and response.geturl() == STATE_URL, 'Unexpected state response')
        data = response.read(4 * 1024 * 1024 + 1)
    require(len(data) <= 4 * 1024 * 1024, 'State exceeds bounded response size')
    return require_offline(json.loads(data))


def validate_tables(rows):
    expected = {table for table, _, _ in TABLES}
    require(isinstance(rows, list) and len(rows) == len(expected), 'Expected six base tables')
    seen = set()
    for record in rows:
        require(isinstance(record, dict) and set(record) == {'ordinal', 'name'}
                and type(record['ordinal']) is int and record['ordinal'] == 1
                and isinstance(record['name'], str) and record['name'] in expected
                and record['name'] not in seen, 'Missing, duplicate, unknown or non-base table')
        seen.add(record['name'])
    require(seen == expected, 'Base tables incomplete')
    return sorted(seen)


def validate_schema(columns):
    expected = {(table, column) for table, owner, slot in TABLES for column in (owner, slot)}
    require(isinstance(columns, list) and len(columns) == len(expected), 'Expected twelve owner columns')
    seen, positions, result = set(), set(), []
    for record in columns:
        require(isinstance(record, dict) and set(record) == {'ordinal', 'name'}
                and uint(record['ordinal'], 32) and record['ordinal'] > 0
                and isinstance(record['name'], str), 'Invalid schema metadata')
        parts = record['name'].split('__')
        require(len(parts) == 3, 'Invalid schema encoding')
        table, column, dtype = parts
        key, position = (table, column), (table, record['ordinal'])
        require(key in expected and key not in seen and position not in positions
                and dtype in INTEGER_TYPES, 'Missing, duplicate, unknown or noninteger owner column')
        seen.add(key)
        positions.add(position)
        result.append(dict(table=table, column=column, type=dtype, ordinal=record['ordinal']))
    require(seen == expected, 'Owner schema incomplete')
    return sorted(result, key=lambda item: (item['table'], item['column']))


def validate_counts(rows):
    require(isinstance(rows, list) and len(rows) == len(TABLES), 'Expected six count results')
    found = {}
    for row in rows:
        require(isinstance(row, list) and len(row) == 2 and all(uint(value) for value in row),
                'Invalid count result')
        marker, count = row
        require(701 <= marker <= 706 and marker not in found, 'Unknown or duplicate count marker')
        found[marker] = count
    return {table: found[701 + index] for index, (table, _, _) in enumerate(TABLES)}


def validate_output(path):
    # Reject even symlinks pointing inside var; do not overwrite dangling links.
    absolute = path.absolute()
    require(not any(part.is_symlink() for part in (absolute, *absolute.parents)), 'Symlink output refused')
    resolved = absolute.resolve()
    require(resolved.is_relative_to((ROOT / 'var').resolve()) and resolved.suffix == '.json'
            and not resolved.exists(), 'Output must be a new JSON under repository var/')
    return resolved


def inspect_slot(result, expected_sources, setup_doc):
    """Bounded orchestration; tests replace all external helpers with pure mocks."""
    def source_guard():
        require(source_fingerprints() == expected_sources, 'Source changed during inspection')

    def sample(key):
        source_guard()
        result[key] = require_offline(offline_state())
        require(result[key] == result['offline_before'], 'Offline epoch changed during inspection')

    source_guard()
    result['inspection_stage'] = 'offline_before'
    result['offline_before'] = require_offline(offline_state())
    source_guard()
    result['inspection_stage'] = 'credentials_memory'
    credentials = load_credentials(setup_doc)
    try:
        for step, query, key, validate in (
                ('base_tables', TABLE_QUERY, 'base_tables', validate_tables),
                ('owner_columns', SCHEMA_QUERY, 'schema', validate_schema)):
            source_guard()
            result['console_logged_out'] = False
            # Keep schema_read compatible with root's bounded recovery helper.
            result['inspection_stage'] = 'schema_read'
            result['schema_step'] = step
            metadata = run_console({**credentials, 'query': query, 'logout_existing': True})
            require(metadata.get('read_only') is True and metadata.get('console_logged_out') is True,
                    'Metadata read/logout not confirmed')
            result['console_logged_out'] = True
            result['inspection_stage'] = 'schema_validate'
            result[key] = validate(metadata.get('npc_columns'))
            if step == 'base_tables':
                sample('offline_before_columns')
        sample('offline_before_counts')
        source_guard()
        result['console_logged_out'] = False
        result['inspection_stage'] = 'counts_read'
        saved = run_console({**credentials, 'query': ' '.join(COUNT_QUERIES), 'logout_existing': True})
        require(saved.get('read_only') is True and saved.get('console_logged_out') is True,
                'Count read/logout not confirmed')
        result['console_logged_out'] = True
        result['inspection_stage'] = 'counts_validate'
        sample('offline_after')
        result['counts'] = validate_counts(saved.get('tabular_rows'))
        source_guard()
        result['source_sha256_end'] = source_fingerprints()
        require(result['source_sha256_end'] == expected_sources, 'Source changed at completion')
        result['slot_empty'] = all(count == 0 for count in result['counts'].values())
        result['status'] = 'slot_empty' if result['slot_empty'] else 'residue_present'
        result['inspection_stage'] = 'complete'
    finally:
        credentials.clear()


def argument_parser():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--print-source-digest', action='store_true')
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--read-only', action='store_true')
    parser.add_argument('--setup-doc', type=Path)
    parser.add_argument('--source-digest')
    parser.add_argument('--output', type=Path)
    return parser


def main(argv=None):
    args = argument_parser().parse_args(argv)
    try:
        if args.print_source_digest:
            require(not any((args.exclusive_root_lease, args.read_only, args.setup_doc,
                             args.source_digest, args.output)), 'Digest mode cannot execute')
            print(source_digest(source_fingerprints()))
            return 0
        require(args.exclusive_root_lease and args.read_only and args.setup_doc is not None
                and args.output is not None and args.source_digest is not None, 'All execution opt-ins required')
        output = validate_output(args.output)
        history = validate_history(HISTORY.read_bytes())
        fingerprints = source_fingerprints()
        require(source_digest(fingerprints) == args.source_digest, 'Reviewed source digest differs')
    except Exception:
        print(json.dumps({'status': 'refused', 'error': 'preflight_failed'}))
        return 1
    result = dict(tool='T167', status='running', read_only=True, uid=1, slot=1, slot_empty=False,
                  creation_authorized=False, exclusive_root_lease_attested=True, lock_acquired=False,
                  source_sha256_start=fingerprints, source_digest=args.source_digest,
                  historical_character_list=history, table_query=TABLE_QUERY,
                  schema_query=SCHEMA_QUERY, queries=COUNT_QUERIES,
                  limits=LIMITS, console_logged_out=False,
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        inspect_slot(result, fingerprints, args.setup_doc)
    except Exception as error:
        # Never propagate helper exception text, raw result or credential values.
        result.update(status='failed', slot_empty=False, error='inspection_failed')
        result['error_type'] = type(error).__name__ if type(error).__name__ in {
            'ValueError', 'RuntimeError', 'TimeoutExpired', 'URLError', 'HTTPError',
            'TimeoutError', 'OSError', 'FileNotFoundError'} else 'other'
        # The existing helper already sanitizes these fields. Match a fixed
        # vocabulary only; never retain its full message or subprocess args.
        if type(error) is RuntimeError:
            match = re.search(r'; stage=(query|password_prompt|login_or_shell|shell_prompt|unknown)(?:;|$)', str(error))
            if match: result['console_failure_stage'] = match[1]
            match = re.search(r'; sql_codes=([0-9]{1,5}(?:,[0-9]{1,5}){0,10}|unknown)(?:;|$)', str(error))
            if match: result['sql_error_codes'] = match[1]
            match = re.search(r'safe categories: ((?:ImportError|SyntaxError|NameError|TypeError|IOError|OSError|AttributeError)(?:,(?:ImportError|SyntaxError|NameError|TypeError|IOError|OSError|AttributeError)){0,6}|unknown)(?:;|$)', str(error))
            if match: result['console_error_categories'] = match[1]
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    except Exception:
        print(json.dumps({'status': 'failed', 'error': 'output_failed'}))
        return 1
    print(json.dumps({key: result[key] for key in ('status', 'read_only', 'slot_empty', 'creation_authorized')}))
    return 0 if result['status'] == 'slot_empty' else 1


if __name__ == '__main__':
    raise SystemExit(main())
