"""T200 fixed post-first-entry save observation; offline import/digest, root opt-in.

Only uid=1/slot=1 after pinned T193 normal close. Seven read-only queries,
no game actions, retries, recovery or arbitrary SQL. Credentials stay in helper.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re

import check_created_character_save as prior
from check_created_character_save import (
    require, sha, source_digest, require_offline, offline_state, validate_output,
    total_deadline, no_symlink, load_credentials, run_console,
    TABLES, TABLE_QUERY, OWNER_SCHEMA_QUERY, validate_tables, validate_owner_schema,
    validate_count, validate_count_group, COUNT_QUERIES, COUNT_GROUP_QUERIES,
    TOTAL_TIMEOUT_SECONDS,
)

ROOT = Path(__file__).resolve().parents[1]
ENTRY_REPORT = ROOT / 'docs/evidence/t193-created-character-entry-live-01/report.json'
ENTRY_SHA = '9b815deda1b8f59b938add894b1e7c2d19a87e8dac573589f683e23bffc8fc9a'
SAVE_REPORT = ROOT / 'docs/evidence/t190-created-character-save-02.json'
SAVE_SHA = '1ea91ea557f34a2adf37c54a3f8ff2e391c3db74e296d242eb3494e0749e7cc4'
SERIAL = 7716319698333339649
FIELDS = prior.FIELDS + ('now_zone_x', 'now_zone_y', 'gold')
FIELD_BITS = dict(prior.FIELD_BITS, now_zone_x=16, now_zone_y=16, gold=32)
EXPECTED = dict(prior.EXPECTED, serial=SERIAL, now_zone_idx=130,
                now_zone_x=134, now_zone_y=157, gold=0)
# T098's exact known ZoneServer ELF was rechecked offline, SHA256 below.
# NUL-terminated load SQL at 0xe1ea8 selects now_zone_idx,now_zone_x,now_zone_y;
# save SQL at 0xe2830 sets those columns and gold. No guessed coordinate names.
STATIC_ZONE_SHA = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
HERO_SCHEMA_QUERY = (
    "SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',COLUMN_NAME,'__',DATA_TYPE) "
    "FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' "
    "AND BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME IN ("
    + ','.join("'" + name + "'" for name in FIELDS + ('name',)) + ') LIMIT 20;'
)
HERO_QUERY = (
    "SELECT 2000,COALESCE(BINARY name=BINARY '1707120701',0),"
    + ','.join('`' + field + '`' for field in FIELDS)
    + ' FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=1 LIMIT 2;'
)
QUERIES = (TABLE_QUERY, OWNER_SCHEMA_QUERY, HERO_SCHEMA_QUERY, *COUNT_GROUP_QUERIES,
           HERO_QUERY, COUNT_QUERIES[0])
LIMITS = [
    'Only fixed uid1/slot1/serial and pinned T193 initial/before-logout observations.',
    'Current selected-column metadata is required; static SQL is not live schema proof.',
    'Seven separate SELECTs are not an atomic snapshot or crash/transaction durability proof.',
    'Empty item/pet/skill owner counts must match complete T193 public snapshots.',
    'Guild and quest counts are observations only; T193 did not observe their contents.',
    'Layer/revive/speed are observations, not runtime defaults or coordinates.',
    'No whole-account or old-character asset verification, game action or automatic retry.',
    'Root lease and loaded-source attestations are not locks or process verification.',
]


def expected_offline():
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=6, retry=0, transport={'last_close': {
                    'epoch': 5, 'complete': True, 'roles': ['login', 'manager', 'zone']}})


def source_fingerprints():
    paths = [Path(__file__).resolve(), ENTRY_REPORT, SAVE_REPORT,
             ROOT / 'tests/browser/test_created_character_entry_live.py',
             ROOT / 'tests/unit/test_created_character_entry_save.py',
             ROOT / 'docs/tasks/T200-created-character-entry-save.md']
    return {**prior.source_fingerprints(),
            **{str(path.relative_to(ROOT)): sha(no_symlink(path).read_bytes()) for path in paths}}


def validate_evidence():
    prior.validate_evidence()
    for path, wanted in ((ENTRY_REPORT, ENTRY_SHA), (SAVE_REPORT, SAVE_SHA)):
        require(sha(no_symlink(path).read_bytes()) == wanted, 'Evidence hash differs')
    entry = json.loads(ENTRY_REPORT.read_bytes())
    saved = json.loads(SAVE_REPORT.read_bytes())
    require(saved.get('tool') == 'T190' and saved.get('status') == 'stored_creation_observed'
            and saved.get('read_only') is True and saved.get('console_logged_out') is True
            and saved.get('creation_fields_match') is True
            and saved.get('uid') == 1 and saved.get('slot') == 1
            and saved.get('hero', {}).get('serial') == SERIAL
            and saved.get('hero', {}).get('name_exact_match') is True
            and saved.get('counts') == {t: int(t == 'u_hero') for t, _, _ in TABLES},
            'Invalid prior save')
    require(entry.get('tool') == 'T193' and entry.get('status') == 'passed'
            and entry.get('actual_game_server') is True and entry.get('synthetic_events') is False
            and entry.get('source_hashes_stable') is True and entry.get('ended_offline') is True
            and entry.get('fixed_target') == prior.FIXED_TARGET
            and entry.get('save_preflight_sha256') == SAVE_SHA
            and entry.get('creation_report_sha256') == prior.CREATION_SHA,
            'Invalid first entry evidence')
    require(entry.get('source_sha256_start') == entry.get('source_sha256_end'), 'Entry source drift')
    current = source_fingerprints()
    # Bind all gateway code and the exact SQL helpers to the observed entry.
    bound = [key for key in current if key.startswith('gateway/')]
    bound += ['tools/check_inventory_save.py', 'tools/check_creation_slot.py',
              'tools/check_created_character_save.py',
              'tests/browser/test_created_character_entry_live.py']
    require(all(entry['source_sha256_end'].get(k) == current[k] for k in bound),
            'Entry runtime/helper source differs')
    require(entry.get('closes') == [expected_offline()['transport']['last_close']],
            'Entry close differs')
    steps = entry.get('steps', [])
    require(steps and steps[-1].get('step') == 'normal_closed', 'Missing normal close')
    require(require_offline(dict(steps[-1], transport={'last_close': entry['closes'][0]}))
            == expected_offline(), 'Entry offline identity differs')
    initial = entry.get('initial_public')
    require(initial == entry.get('before_logout_public') and isinstance(initial, dict),
            'Entry observations changed')
    require(initial.get('mode') == 'standalone' and initial.get('phase') == 'online'
            and initial.get('epoch') == 5 and initial.get('retry') == 0
            and initial.get('ready') is True and initial.get('connected') is True
            and initial.get('map') == '130' and initial.get('cell') == [134, 157]
            and initial.get('gold') == 0 and initial.get('skill_points') == 0
            and initial.get('pets_snapshot_complete') is True
            and initial.get('skills_snapshot_complete') is True
            and initial.get('pets') == {} and initial.get('skills') == []
            and initial.get('inventory') == {'pocket': {}, 'equipment': {}},
            'Unsupported first-entry snapshot')
    player = initial.get('player', {})
    require(all(player.get(k) == v for k, v in dict(name='1707120701', type=0,
            level=1, cell=[134, 157], gold=0, color=8569).items()), 'Wrong entry player')
    return expected_offline()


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



def validate_hero(rows):
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], list)
            and len(rows[0]) == len(FIELDS) + 2 and all(type(v) is int for v in rows[0]),
            'Expected one complete numeric hero row')
    require(rows[0][:2] == [2000, 1], 'Hero marker/name differs')
    record = dict(zip(FIELDS, rows[0][2:]))
    require(all(0 <= value < 2 ** FIELD_BITS[field] for field, value in record.items()),
            'Hero field exceeds supported width')
    require(all(record[k] == v for k, v in EXPECTED.items()),
            'Post-entry fields differ')
    return dict(record, name_exact_match=True)


def inspect_save(result, expected_sources, setup_doc, expected_offline):
    """Publish observations only after all seven queries and final guards pass."""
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
        require(all(counts[t] == 0 for t in ('u_item', 'u_hench_1', 'u_HeroSkill')),
                'Stored assets differ from complete entry snapshots')
        require(validate_count(query('hero_count_after', COUNT_QUERIES[0]), 1901) == 1,
                'Owner cardinality changed')
        sample('offline_after')
        end = source_fingerprints()
        require(end == expected_sources, 'Source drift at completion')
        # No partial row/count claims when any read, final state or source check fails.
        result.update(status='stored_entry_observed', inspection_stage='complete',
                      source_sha256_end=end, base_tables=tables, owner_schema=owners,
                      entry_schema=schema, counts=counts, hero=hero,
                      entry_fields_match=True, empty_assets_match=True, hero_count_after=1)
    finally:
        credentials.clear()



def argument_parser():
    parser = prior.argument_parser()
    parser.description = __doc__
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
    result = dict(tool='T200', status='running', read_only=True, uid=1, slot=1,
                  entry_fields_match=False, empty_assets_match=False, hero=None, counts=None,
                  entry_report_sha256=ENTRY_SHA, prior_save_report_sha256=SAVE_SHA,
                  static_zone_sha256=STATIC_ZONE_SHA, field_supported_bits=FIELD_BITS,
                  exclusive_root_lease_attested=True, loaded_source_attested_by_root=True,
                  lock_acquired=False, game_actions=False,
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
    print(json.dumps({key: result[key] for key in ('status', 'read_only', 'entry_fields_match')}))
    return 0 if result['status'] == 'stored_entry_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
