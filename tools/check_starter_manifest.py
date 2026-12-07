"""T228 root-only fixed starter item/monster configuration and Zone image reads.

Import/digest mode is offline. Execution needs the separately held root lease.
No arbitrary SQL, process discovery, game packets, retries or service changes.
"""
from datetime import datetime, timezone
import inspect as python_inspect
import json
from pathlib import Path
import re
import subprocess
import sys

from check_created_character_save import (
    SafeParser, require, sha, source_digest, no_symlink, validate_output,
    require_offline, offline_state, total_deadline, TOTAL_TIMEOUT_SECONDS,
)
from check_inventory_save import load_credentials
import research_starter_manifest_fields as archive

ROOT = Path(__file__).resolve().parents[1]
GATEWAY_PID = 42453
LOADED_COMMIT = 'c4aaff5'
ZONE_PIDS = (4894, 4895)
ZONE_SHA = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
IMAGE_PATHS = ('/proc/4894/exe', '/proc/4895/exe', '/root/mm2/server/zs1/ZoneServer')
MAX_CONSOLE_BYTES = 65536
ITEM_IDS = (5904,5905,5906,5907,5908,5909,5910,8115,8326,8423,8593)
MONSTER_IDS = (208,278,327,341)
ITEM_FIELDS = ('idx','type','maxCnt','duration','duration_type')
MONSTER_FIELDS = ('type','start_base_level','restrict_type','sp','sexratio','duration','duration_type')
ITEM_CALLS = ((8326,1),(8593,99),(8115,10),(5904,1),(5905,1),(5906,1),(5907,1),
              (5908,1),(5908,1),(5909,1),(5909,1),(5910,1))
PET_CALLS = (208,208,208,341,327,278)
LIMITS = [
    'Root lease, gateway PID and loaded commit are attestations, not locks or process verification.',
    'Only fixed two-table metadata, 11 item rows, four monster rows and three image hashes are read.',
    'Metadata includes ordinal/name/DATA_TYPE/null/key, never defaults or unrelated table rows.',
    'DDL string types and nullable columns are not rejected; actual values must be strict bounded decimals.',
    'SQL ordering is not assumed numeric; validated IDs are canonicalized locally.',
    'Source and image hashes plus SQL describe disk configuration, not loaded runtime tables or Lua VM.',
    'Independent reads and offline samples are not an atomic snapshot or exclusion mechanism.',
    'Quantity/level/candidate derivations are conditional configuration facts, not generated assets.',
    'No random function, packet, reward claim, service authorization, write, retry or recovery is performed.',
    'Unconfirmed console logout fails; unknown prompts are never sent blind exit commands.',
]


def fixed_queries():
    """Finite reviewed literals; neither CLI nor remote payload accepts SQL."""
    return {
        'item_schema': "SELECT ORDINAL_POSITION,COLUMN_NAME,DATA_TYPE,IS_NULLABLE,COLUMN_KEY FROM INFORMATION_SCHEMA.COLUMNS WHERE BINARY TABLE_SCHEMA='S_Data' AND BINARY TABLE_NAME='s_item' ORDER BY ORDINAL_POSITION;",
        'monster_schema': "SELECT ORDINAL_POSITION,COLUMN_NAME,DATA_TYPE,IS_NULLABLE,COLUMN_KEY FROM INFORMATION_SCHEMA.COLUMNS WHERE BINARY TABLE_SCHEMA='S_Data' AND BINARY TABLE_NAME='s_monster' ORDER BY ORDINAL_POSITION;",
        'item_rows': 'SELECT idx,type,maxCnt,duration,duration_type FROM S_Data.s_item WHERE idx IN (5904,5905,5906,5907,5908,5909,5910,8115,8326,8423,8593) ORDER BY idx;',
        'monster_rows': 'SELECT type,start_base_level,restrict_type,sp,sexratio,duration,duration_type FROM S_Data.s_monster WHERE type IN (208,278,327,341) ORDER BY type;',
    }

ITEM_COLUMNS = ('idx', 'name', 'price', 'barter_price', 'rarity', 'type', 'maxCnt', 'require_level', 'require_type', 'require_value', 'equip_type', 'equip_part0', 'equip_part1', 'equip_part2', 'block_part0', 'block_part1', 'roll_spell_idx', 'roll_spell_level', 'ech_type0', 'ech_type1', 'ech_type2', 'ech_type3', 'ech_type4', 'ech_type5', 'ech_type6', 'ech_typenum0', 'ech_typenum1', 'ech_typenum2', 'ech_typenum3', 'ech_typenum4', 'ech_typenum5', 'ech_typenum6', 'ech_x0', 'ech_x1', 'ech_x2', 'ech_x3', 'ech_x4', 'ech_x5', 'ech_x6', 'ech_speed_move', 'ech_speed_attack', 'ech_speed_skill', 'range', 'duration', 'kind', 'rank', 'duration_type', 'restrict_type', 'make_synergy_type', 'make_synergy_level')
MONSTER_COLUMNS = ('type', 'name', 'race', 'start_base_level', 'price', 'sexratio', 'speed_move', 'speed_attack', 'hench_speed_attack', 'speed_skill', 'hench_speed_skill', 'core_rate', 'stat_rate', 'HenchStatRate', 'loot_type', 'hp_rate', 'hench_hp_rate', 'exp_rate', 'attack_range', 'hench_attack_range', 'restrict_type', 'sp', 'skill', 'attack_range_x1', 'attack_range_x2', 'attack_range_y1', 'attack_range_y2', 'use_item_type', 'mix_restrict', 'duration', 'duration_type')


def expected_offline():
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=5, retry=0, transport={'last_close': {
                    'epoch': 4, 'complete': True, 'roles': ['login', 'manager', 'zone']}})


def source_fingerprints():
    names = ('tools/check_starter_manifest.py', 'tools/check_inventory_save.py',
             'tools/check_created_character_save.py', 'tools/check_creation_slot.py',
             'tests/unit/test_starter_manifest_probe.py', 'docs/tasks/T228-starter-manifest-probe.md',
             'tools/research_starter_manifest_fields.py', 'tools/research_core_save.py',
             'docs/research/shop66-purchase-candidate.md', 'docs/tasks/T225-starter-manifest-fields.md',
             'docs/tasks/T201-starter-grant-semantics.md',
             'docs/evidence/t211-starter-npc-deployment-01.json')
    return {name: sha(no_symlink(ROOT / name).read_bytes()) for name in names}


class ManifestValidationError(ValueError):
    """No raw data, original exceptions or unknown metadata enter failures."""
    def __init__(self, reason):
        super().__init__('Manifest configuration validation failed')
        self.reason = reason


def check(condition, reason):
    if not condition:
        raise ManifestValidationError(reason)


def decimal(value, maximum):
    check(type(value) is str and re.fullmatch(r'[0-9]{1,10}', value) is not None,
          'decimal_format')
    parsed = int(value)
    check(parsed <= maximum, 'numeric_range')
    return parsed


def validate_archive():
    # Default verifier reads only the two pinned repository schema archives.
    archive.verify()
    text = archive.bounded(ROOT / 'docs/research/shop66-purchase-candidate.md', 100_000).decode()
    item = json.loads(text.split('<!-- T091-ARCHIVE -->\n```json\n', 1)[1].split('\n```', 1)[0])
    monster = tuple(c.decode('ascii') for c in bytes.fromhex(archive.MONSTER_FRM['anchors'][0][1])
                    .rstrip(b'\x00\xff').split(b'\xff'))
    require(tuple(item['fields']) == ITEM_COLUMNS and monster == MONSTER_COLUMNS,
            'Archived schema differs')


def validate_schema(rows, table):
    check(table in ('item', 'monster'), 'table_mode')
    columns = ITEM_COLUMNS if table == 'item' else MONSTER_COLUMNS
    check(type(rows) is list and len(rows) == len(columns), 'schema_count')
    clean = []
    for ordinal, (row, name) in enumerate(zip(rows, columns), 1):
        check(type(row) is list and len(row) == 5 and all(type(v) is str for v in row),
              'schema_shape')
        check(decimal(row[0], 50) == ordinal and row[1] == name, 'schema_order_or_name')
        # DATA_TYPE is retained as metadata, not an invented loader-compatibility rule.
        check(re.fullmatch(r'[a-z]{1,32}', row[2]) is not None and row[3] in ('YES','NO')
              and row[4] in ('','PRI','UNI','MUL'), 'schema_metadata')
        clean.append(dict(ordinal=ordinal, name=name, data_type=row[2], nullable=row[3], key=row[4]))
    return clean


def validate_rows(rows, table):
    check(table in ('item', 'monster'), 'table_mode')
    fields, ids, bounds = ((ITEM_FIELDS, ITEM_IDS, (65535,255,65535,65535,255)) if table == 'item'
                           else (MONSTER_FIELDS, MONSTER_IDS, (2047,65535,255,255,255,65535,255)))
    check(type(rows) is list and len(rows) == len(ids), 'row_count')
    clean, seen = [], set()
    for row in rows:
        check(type(row) is list and len(row) == len(fields), 'row_shape')
        values = [decimal(value, maximum) for value, maximum in zip(row, bounds)]
        check(values[0] in ids and values[0] not in seen, 'id_set_or_duplicate')
        seen.add(values[0])
        clean.append(dict(zip(fields, values)))
    check(seen == set(ids), 'id_set_or_duplicate')
    return sorted(clean, key=lambda row: row[fields[0]])


def derive_manifest(items, monsters):
    """T225 deterministic inputs only; do not synthesize 67/68 records or RNG."""
    by_item = {row['idx']: row for row in items}
    item_calls = []
    for ordinal, (idx, requested) in enumerate(ITEM_CALLS, 1):
        capacity = by_item[idx]['maxCnt']
        quantity = 1 if capacity == 0 else requested if capacity >= requested else 0
        item_calls.append(dict(call=ordinal, idx=idx, requested=requested, maxCnt=capacity,
                               capacity_supported_quantity=quantity,
                               full_requested_quantity_supported=quantity == requested))
    totals = {}
    for call in item_calls:
        idx = str(call['idx'])
        totals[idx] = totals.get(idx, 0) + call['capacity_supported_quantity']
    pet_config = []
    for row in monsters:
        base = row['start_base_level']
        candidates = [i for i in range(1,6) if row['sp'] & (1 << i)]
        # Reject empty candidate sets; never restore the loader's reset defaults.
        check(bool(candidates), 'empty_sp_candidates')
        restricted = bool(row['restrict_type'] & 0x10)
        check(base + 25 <= 65535, 'level_parameter_overflow')
        pet_config.append(dict(type=row['type'], start_base_level_raw=base,
                               initial_current_level_parameter=base,
                               maximum_level_parameter=base if restricted else base + 25,
                               sp_candidates=candidates, sp_candidate_count=len(candidates)))
    return dict(state='configuration_derived', runtime_verified=False, full_claim_verified=False,
                conditions=['Rows must actually be loaded; each original call must succeed.',
                            'Quantity derivations assume the reviewed empty initial inventory.',
                            'Capacity alone does not prove type-specific merging or runtime success.',
                            'Level parameters precede runtime refresh and are not sampled levels.'],
                negative_item_call=dict(idx=8423, requested=-999, empty_before_expected_after=0,
                                        actual_effect_verified=False),
                positive_item_calls=item_calls, capacity_supported_totals=totals,
                monster_configuration=pet_config,
                pet_call_resources=list(PET_CALLS), random_outcomes_verified=False)


def validate_images(rows):
    require(type(rows) is list and len(rows) == 3, 'Invalid image count')
    require(all(type(row) is dict and set(row) == {'path', 'sha256'}
                and type(row['path']) is str and row['path'] in IMAGE_PATHS
                and row['sha256'] == ZONE_SHA for row in rows), 'Zone image differs')
    require({row['path'] for row in rows} == set(IMAGE_PATHS), 'Missing or duplicate image')
    return dict(processes=[dict(pid=pid, sha256=ZONE_SHA) for pid in ZONE_PIDS],
                reference_disk_sha256=ZONE_SHA)


def remote_main(p):
    """Self-contained remote adapter; bounded reads and no raw output escape.

    Only this function and fixed_queries are sent via SSH stdin. Secrets remain
    in stdin/memory; the database password is entered through bash read -s.
    """
    import json
    import re
    import shlex
    import socket
    import time

    s = None
    shell_ready = False
    shell_authenticated = False
    logged_out = False
    stage = 'connect'
    result = dict(status='failed', error='console_failed', read_only=True)
    total_bytes = 0

    def send(value):
        s.sendall((value + '\n').encode())

    def read_until(pattern, timeout=8):
        nonlocal total_bytes
        end, data = time.monotonic() + timeout, b''
        while time.monotonic() < end:
            try:
                chunk = s.recv(4096)
                if not chunk:
                    raise ValueError('closed')
                total_bytes += len(chunk)
                if total_bytes > 65536:
                    raise ValueError('bound')
                data += chunk
            except socket.timeout:
                continue
            text = data.decode('utf8', errors='strict')
            if re.search(pattern, text):
                return text
        raise ValueError('timeout')

    shell = r'(?m:^\[root@[^\r\n]+# )'
    login = r'(?m:^[^\r\n]*login: *$)'
    try:
        if p['operation'] not in ('images', *fixed_queries()):
            raise ValueError('operation')
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(.3)
        s.connect('/Users/jun/lrmm-1707/console.sock')
        stage = 'login_or_shell'
        send('')
        prompt = read_until(login + '|' + shell)
        if re.search(login, prompt):
            send(p['system_user'])
            stage = 'password_prompt'
            read_until(r'Password:')
            send(p['system_password'])
            stage = 'shell_prompt'
            read_until(shell)
        shell_authenticated = shell_ready = True
        stage = 'query'
        begin = 'printf "\\nT228_BEGIN\\n"; '
        end = '; LRMM_T228_STATUS=$?; printf "\\nT228_DONE:%s\\n" "$LRMM_T228_STATUS"'
        if p['operation'] == 'images':
            command = begin + ('sha256sum /proc/4894/exe /proc/4895/exe '
                               '/root/mm2/server/zs1/ZoneServer') + end
        else:
            sql = fixed_queries()[p['operation']]
            command = ('read -s LRMM_T228_PASSWORD; ' + begin
                       + 'MYSQL_PWD="$LRMM_T228_PASSWORD" mysql -u' + shlex.quote(p['db_user'])
                       + ' --batch --skip-column-names -e ' + shlex.quote(sql)
                       + '; LRMM_T228_STATUS=$?; unset LRMM_T228_PASSWORD; '
                         'printf "\\nT228_DONE:%s\\n" "$LRMM_T228_STATUS"')
        shell_ready = False
        send(command)
        if p['operation'] != 'images':
            time.sleep(.3)
            send(p['db_password'])
        output = read_until(r'(?m)^T228_DONE:[0-9]+\r?$[\s\S]*' + shell, 18)
        shell_ready = True
        matches = re.findall(r'(?m)^T228_BEGIN\r?\n([\s\S]*?)\r?\nT228_DONE:([0-9]+)\r?$', output)
        if len(matches) != 1 or matches[0][1] != '0':
            raise ValueError('query')
        lines = matches[0][0].replace('\r\n', '\n').splitlines()
        # A command with no rows yields one empty line between the sentinels.
        if lines == ['']:
            lines = []
        if p['operation'] != 'images':
            schema = p['operation'].endswith('_schema')
            count, width = {'item_schema': (50,5), 'monster_schema': (31,5),
                            'item_rows': (11,5), 'monster_rows': (4,7)}[p['operation']]
            rows = [line.split('\t') for line in lines]
            if len(rows) != count or any(len(row) != width for row in rows):
                raise ValueError('rows')
            if schema:
                for row in rows:
                    if (re.fullmatch(r'[0-9]{1,2}', row[0]) is None
                            or re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}', row[1]) is None
                            or re.fullmatch(r'[a-z]{1,32}', row[2]) is None
                            or row[3] not in ('YES','NO') or row[4] not in ('','PRI','UNI','MUL')):
                        raise ValueError('metadata')
            elif any(re.fullmatch(r'[0-9]{1,10}', value) is None for row in rows for value in row):
                raise ValueError('numbers')
            result = dict(status='ok', read_only=True, tabular_rows=rows)
        else:
            rows = []
            for line in lines:
                match = re.fullmatch(r'([a-f0-9]{64})  (/proc/(?:4894|4895)/exe|/root/mm2/server/zs1/ZoneServer)', line)
                if not match:
                    raise ValueError('image')
                rows.append(dict(path=match[2], sha256=match[1]))
            if len(rows) != 3:
                raise ValueError('image_count')
            result = dict(status='ok', read_only=True, fingerprints=rows)
    except Exception:
        result = dict(status='failed', error='console_failed', read_only=True, failure_stage=stage)
    finally:
        if s is not None:
            try:
                # Read-only recovery of a prompt is safe; an unknown prompt is
                # never sent exit (which might otherwise become a password).
                if shell_authenticated and not shell_ready:
                    read_until(shell, 3)
                    shell_ready = True
                if shell_ready:
                    send('exit')
                    read_until(login)
                    logged_out = True
            except Exception:
                pass
            s.close()
        result['console_logged_out'] = logged_out
        if not logged_out:
            result = dict(status='failed', error='console_failed', read_only=True,
                          console_logged_out=False,
                          failure_stage=result.get('failure_stage', 'logout'))
        p.clear()
    print(json.dumps(result))


def run_console(credentials, operation):
    require(operation in ('images', *fixed_queries()), 'Unsupported operation')
    require(type(credentials) is dict and set(credentials) == {
        'system_user', 'system_password', 'db_user', 'db_password'}, 'Invalid credentials')
    require(all(type(value) is str and 0 < len(value) <= 256
                and not any(c in value for c in '\r\n\0') for value in credentials.values()),
            'Invalid credential shape')
    payload = dict(credentials, operation=operation)
    try:
        script = python_inspect.getsource(fixed_queries) + '\n' + python_inspect.getsource(remote_main) + '\nremote_main(' + repr(payload) + ')\n'
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'],
                                 input=script, text=True, capture_output=True, timeout=50)
        require(process.returncode == 0 and len(process.stdout) <= MAX_CONSOLE_BYTES,
                'Console transport failed')
        return json.loads(process.stdout)
    finally:
        payload.clear()


def inspect(result, expected_sources, setup_doc):
    def guard():
        result['inspection_stage'] = 'source_guard'
        require(source_fingerprints() == expected_sources, 'Source drift')

    def sample(label):
        guard()
        result['inspection_stage'] = label
        state = require_offline(offline_state())
        guard()
        require(state == expected_offline(), 'Offline identity changed')
        result[label] = state

    def read(operation, key):
        sample('offline_before_' + operation)
        result.update(inspection_stage=operation, console_logged_out=False)
        metadata = run_console(credentials, operation)
        require(type(metadata) is dict, 'Invalid console metadata')
        result['console_logged_out'] = metadata.get('console_logged_out') is True
        stage = metadata.get('failure_stage')
        if type(stage) is str and stage in {'connect', 'login_or_shell', 'password_prompt', 'shell_prompt', 'query', 'logout'}:
            result['console_failure_stage'] = stage
        require(metadata.get('status') == 'ok' and metadata.get('read_only') is True
                and result['console_logged_out'], 'Read/logout not confirmed')
        require(set(metadata) == {'status', 'read_only', 'console_logged_out', key}, 'Unexpected metadata')
        sample('offline_after_' + operation)
        return metadata[key]

    sample('offline_before')
    result['inspection_stage'] = 'archive_validation'
    validate_archive()
    guard()
    result['inspection_stage'] = 'credentials_memory'
    credentials = load_credentials(setup_doc)
    try:
        guard()
        images = validate_images(read('images', 'fingerprints'))
        schemas = {}
        for table in ('item', 'monster'):
            rows = read(table + '_schema', 'tabular_rows')
            result['inspection_stage'] = table + '_schema_validation'
            schemas[table] = validate_schema(rows, table)
        raw_rows, configuration = {}, {}
        for table in ('item', 'monster'):
            rows = read(table + '_rows', 'tabular_rows')
            result['inspection_stage'] = table + '_rows_validation'
            configuration[table] = validate_rows(rows, table)
            # Archive accepted raw decimal strings in local numeric ID order.
            raw_rows[table] = sorted((list(row) for row in rows), key=lambda row: int(row[0]))
        result['inspection_stage'] = 'manifest_derivation'
        manifest = derive_manifest(configuration['item'], configuration['monster'])
        sample('offline_after')
        end = source_fingerprints()
        require(end == expected_sources, 'Source drift at completion')
        result.update(status='configuration_observed', inspection_stage='complete',
                      images=images, schemas=schemas,
                      items=configuration['item'], monsters=configuration['monster'],
                      raw_decimal_rows=raw_rows, configuration_derivation=manifest,
                      configuration_sha256=source_digest(dict(items=configuration['item'],
                                                             monsters=configuration['monster'])),
                      derivation_sha256=source_digest(manifest),
                      images_match_reference=True, source_sha256_end=end, console_reads=5)
    except ManifestValidationError as error:
        result['configuration_diagnostic'] = error.reason
        raise
    finally:
        credentials.clear()


def parser():
    ap = SafeParser(description=__doc__, allow_abbrev=False)
    ap.add_argument('--print-source-digest', action='store_true')
    ap.add_argument('--exclusive-root-lease', action='store_true')
    ap.add_argument('--read-only', action='store_true')
    ap.add_argument('--gateway-pid', type=int)
    ap.add_argument('--loaded-source-commit')
    ap.add_argument('--source-commit')
    ap.add_argument('--source-digest')
    ap.add_argument('--setup-doc', type=Path)
    ap.add_argument('--output', type=Path)
    return ap


def main(argv=None):
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        options = [value.split('=', 1)[0] for value in argv if value.startswith('--')]
        require(len(options) == len(set(options)), 'Repeated options refused')
        args = parser().parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed digest mode')
            print(source_digest(source_fingerprints()))
            return 0
        require(args.exclusive_root_lease and args.read_only and args.gateway_pid == GATEWAY_PID
                and args.loaded_source_commit == LOADED_COMMIT and args.setup_doc and args.output
                and isinstance(args.source_digest, str) and re.fullmatch('[0-9a-f]{64}', args.source_digest)
                and isinstance(args.source_commit, str) and re.fullmatch('[0-9a-f]{7,40}', args.source_commit),
                'Execution opt-ins required')
        output = validate_output(args.output)
        no_symlink(args.setup_doc)
        fingerprints = source_fingerprints()
        require(source_digest(fingerprints) == args.source_digest, 'Reviewed source digest differs')
    except Exception:
        print(json.dumps({'status': 'refused', 'error': 'preflight_failed'}))
        return 1
    result = dict(tool='T228', status='running', read_only=True, game_actions=False,
                  exclusive_root_lease_attested=True, lock_acquired=False,
                  gateway_pid_attested=GATEWAY_PID, gateway_loaded_commit_attested=LOADED_COMMIT,
                  tool_disk_commit_attested=args.source_commit, source_digest=args.source_digest,
                  source_sha256_start=fingerprints,
                  query_sha256={mode: sha(sql.encode()) for mode, sql in fixed_queries().items()},
                  images_match_reference=False, loaded_configuration_verified=False,
                  full_claim_verified=False, random_outcomes_verified=False,
                  service_enabled=False, console_logged_out=False,
                  limits=LIMITS, total_timeout_seconds=TOTAL_TIMEOUT_SECONDS,
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with total_deadline():
            inspect(result, fingerprints, args.setup_doc)
    except Exception:
        result.update(status='failed', error='inspection_failed')
        # Also cover a deadline arriving during the final publication boundary.
        result['images_match_reference'] = False
        for key in ('items', 'monsters', 'schemas', 'images', 'raw_decimal_rows',
                    'configuration_derivation', 'configuration_sha256', 'derivation_sha256',
                    'source_sha256_end', 'console_reads'):
            result.pop(key, None)
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    except Exception:
        print(json.dumps({'status': 'failed', 'error': 'output_failed'}))
        return 1
    print(json.dumps({key: result[key] for key in ('status', 'read_only', 'images_match_reference')}))
    return 0 if result['status'] == 'configuration_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
