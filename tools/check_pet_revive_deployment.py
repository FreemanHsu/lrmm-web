"""T220 root-only fixed map057/type4 configuration and two Zone image reads.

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

ROOT = Path(__file__).resolve().parents[1]
QUERY = 'SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE birth_zone_idx=57 AND type=4 ORDER BY idx;'
GATEWAY_PID = 42453
LOADED_COMMIT = 'c4aaff5'
ZONE_PIDS = (4894, 4895)
ZONE_SHA = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
IMAGE_PATHS = ('/proc/4894/exe', '/proc/4895/exe', '/root/mm2/server/zs1/ZoneServer')
MAX_ROWS = 64  # Conservative tool limit; not an assertion about deployed count.
MAX_CONSOLE_BYTES = 65536
FIELDS = ('idx', 'type', 'birth_zone_idx', 'birth_zone_x', 'birth_zone_y')
LIMITS = [
    'Root lease, gateway PID and loaded commit are attestations, not locks or process verification.',
    'Only the fixed map57/type4 five-column SELECT and three fixed image paths are read.',
    'Numeric NPC order is canonicalized locally; SQL column collation/type is not assumed.',
    'Zero through 64 validated rows are allowed; 64 is a safety bound, not an expected NPC count.',
    'Fixed historical Zone PIDs must still match; no process discovery or replacement is attempted.',
    'Image hashes do not establish map routing, Lua VM state or loaded NPC configuration.',
    'Independent reads and offline samples are not an atomic snapshot or exclusion mechanism.',
    'No client resource mapping, current NPC index, tax byte, price, balance or service authorization is proved.',
    'No game action, revive, summon, retry, configuration write or automatic recovery is performed.',
    'Failed console cleanup remains unconfirmed; no blind exit is sent at an unknown prompt.',
]


def expected_offline():
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=5, retry=0, transport={'last_close': {
                    'epoch': 4, 'complete': True, 'roles': ['login', 'manager', 'zone']}})


def source_fingerprints():
    names = ('tools/check_pet_revive_deployment.py', 'tools/check_inventory_save.py',
             'tools/check_created_character_save.py', 'tools/check_creation_slot.py',
             'tests/unit/test_pet_revive_deployment.py', 'docs/tasks/T220-pet-revive-deployment.md',
             'docs/evidence/t014-npc-schema.json', 'docs/evidence/t211-starter-npc-deployment-01.json')
    return {name: sha(no_symlink(ROOT / name).read_bytes()) for name in names}


class NPCValidationError(ValueError):
    """Only fixed field names and bounded numeric SQL diagnostics escape."""
    def __init__(self, reason, row_index=None, field=None, value=None):
        super().__init__('NPC configuration validation failed')
        self.diagnostic = {'reason': reason}
        if row_index is not None:
            self.diagnostic['row_index'] = row_index
        if field is not None:
            self.diagnostic['field'] = field
        if type(value) is int and 0 <= value <= 0xffffffff:
            self.diagnostic['value'] = value


def validate_npcs(rows):
    if type(rows) is not list or len(rows) > MAX_ROWS:
        raise NPCValidationError('row_count_or_type')
    clean, seen = [], set()
    for position, row in enumerate(rows):
        if type(row) is not list or len(row) != 5 or not all(type(v) is int for v in row):
            raise NPCValidationError('row_shape', position)
        idx, kind, zone, x, y = row
        checks = ((0 <= idx < 65536, 'idx_domain', 'idx', idx),
                  (idx not in seen, 'duplicate_idx', 'idx', idx),
                  (kind == 4, 'type_mismatch', 'type', kind),
                  (zone == 57, 'zone_mismatch', 'birth_zone_idx', zone),
                  (0 <= x <= 255, 'coordinate_domain', 'birth_zone_x', x),
                  (0 <= y <= 255, 'coordinate_domain', 'birth_zone_y', y))
        for valid, reason, field, value in checks:
            if not valid:
                raise NPCValidationError(reason, position, field, value)
        seen.add(idx)
        clean.append(dict(zip(FIELDS, row)))
    return sorted(clean, key=lambda row: row['idx'])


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

    Only this function's reviewed source is sent via SSH stdin. Secrets remain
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
        if p['operation'] not in ('images', 'configuration'):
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
        begin = 'printf "\\nT220_BEGIN\\n"; '
        end = '; LRMM_T220_STATUS=$?; printf "\\nT220_DONE:%s\\n" "$LRMM_T220_STATUS"'
        if p['operation'] == 'images':
            command = begin + ('sha256sum /proc/4894/exe /proc/4895/exe '
                               '/root/mm2/server/zs1/ZoneServer') + end
        else:
            sql = 'SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE birth_zone_idx=57 AND type=4 ORDER BY idx;'
            command = ('read -s LRMM_T220_PASSWORD; ' + begin
                       + 'MYSQL_PWD="$LRMM_T220_PASSWORD" mysql -u' + shlex.quote(p['db_user'])
                       + ' --batch --skip-column-names -e ' + shlex.quote(sql)
                       + '; LRMM_T220_STATUS=$?; unset LRMM_T220_PASSWORD; '
                         'printf "\\nT220_DONE:%s\\n" "$LRMM_T220_STATUS"')
        shell_ready = False
        send(command)
        if p['operation'] == 'configuration':
            time.sleep(.3)
            send(p['db_password'])
        output = read_until(r'(?m)^T220_DONE:[0-9]+\r?$[\s\S]*' + shell, 18)
        shell_ready = True
        matches = re.findall(r'(?m)^T220_BEGIN\r?\n([\s\S]*?)\r?\nT220_DONE:([0-9]+)\r?$', output)
        if len(matches) != 1 or matches[0][1] != '0':
            raise ValueError('query')
        lines = matches[0][0].replace('\r\n', '\n').splitlines()
        # A command with no rows yields one empty line between the sentinels.
        if lines == ['']:
            lines = []
        if p['operation'] == 'configuration':
            if len(lines) > 64 or any(re.fullmatch(r'[0-9]+(?:\t[0-9]+){4}', line) is None for line in lines):
                raise ValueError('rows')
            result = dict(status='ok', read_only=True, tabular_rows=[list(map(int, line.split('\t'))) for line in lines])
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
    require(operation in ('images', 'configuration'), 'Unsupported operation')
    require(type(credentials) is dict and set(credentials) == {
        'system_user', 'system_password', 'db_user', 'db_password'}, 'Invalid credentials')
    require(all(type(value) is str and 0 < len(value) <= 256
                and not any(c in value for c in '\r\n\0') for value in credentials.values()),
            'Invalid credential shape')
    payload = dict(credentials, operation=operation)
    try:
        script = python_inspect.getsource(remote_main) + '\nremote_main(' + repr(payload) + ')\n'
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
    credentials = load_credentials(setup_doc)
    try:
        guard()
        images = validate_images(read('images', 'fingerprints'))
        rows = read('configuration', 'tabular_rows')
        result['inspection_stage'] = 'configuration_validation'
        try:
            npcs = validate_npcs(rows)
        except NPCValidationError as error:
            result['configuration_diagnostic'] = dict(error.diagnostic)
            raise
        sample('offline_after')
        end = source_fingerprints()
        require(end == expected_sources, 'Source drift at completion')
        result.update(status='configuration_observed', inspection_stage='complete',
                      images=images, npcs=npcs, observed_row_count=len(npcs),
                      images_match_reference=True, source_sha256_end=end, console_reads=2)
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
    result = dict(tool='T220', status='running', read_only=True, game_actions=False,
                  exclusive_root_lease_attested=True, lock_acquired=False,
                  gateway_pid_attested=GATEWAY_PID, gateway_loaded_commit_attested=LOADED_COMMIT,
                  tool_disk_commit_attested=args.source_commit, source_digest=args.source_digest,
                  source_sha256_start=fingerprints, query_sha256=sha(QUERY.encode()),
                  images_match_reference=False, loaded_npc_configuration_verified=False,
                  client_resource_mapping_verified=False, service_enabled=False,
                  tax_observed=False, console_logged_out=False, max_rows=MAX_ROWS,
                  limits=LIMITS, total_timeout_seconds=TOTAL_TIMEOUT_SECONDS,
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with total_deadline():
            inspect(result, fingerprints, args.setup_doc)
    except Exception:
        result.update(status='failed', error='inspection_failed')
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
