"""T250 root opt-in, fixed uid1/slot1 selected-field save observation.

Import/help/digest are offline. No arbitrary SQL/target, retries, journal access,
game actions, process discovery or persistence-verification claim.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
try:
    import starter_reward_save_model as model
finally:
    sys.path.pop(0)
import check_created_character_save as prior

require, sha = prior.require, prior.sha
load_credentials, offline_state = prior.load_credentials, prior.offline_state
total_deadline = prior.total_deadline
MAX_REPORT_BYTES = 4 * 1024 * 1024
MAX_CONSOLE_BYTES = 2 * 1024 * 1024
MAX_REPORT_AGE_SECONDS = 1800
QUERY_PLAN = (
    ('tables', model.TABLE_QUERY, 'npc_columns'),
    *((f'schema_{t}', model.METADATA_QUERIES[t], 'npc_columns') for t in model.TABLES),
    ('counts_before', model.COUNT_QUERY, 'tabular_rows'),
    *((f'data_{t}', model.DATA_QUERIES[t], 'tabular_rows') for t in model.TABLES),
    ('counts_after', model.COUNT_QUERY, 'tabular_rows'),
)
QUERIES = tuple(entry[1] for entry in QUERY_PLAN)
SNAPSHOT_KEYS = ('epoch', 'entry_generation', 'identity', 'world', 'barriers', 'owner')
POST_PATHS = ['/api/login', '/api/characters/select', '/api/npc/open',
              '/api/npc/starter-reward', '/api/logout', '/api/login',
              '/api/characters/select', '/api/logout']

# Separate transport: the old helper can reuse/logout someone else's shell and
# has no byte bound. Only its credential loader is reused. Nothing is executed
# until main has verified all explicit attestations and the T248 report.
REMOTE = r'''
import socket,time,re,json,shlex
p=PAYLOAD
s=socket.socket(socket.AF_UNIX);s.settimeout(.3)
received=0
owned=False
def read_until(pattern,timeout=8):
    global received
    end=time.monotonic()+timeout;data=b''
    while time.monotonic()<end:
        try:
            chunk=s.recv(16384)
            if not chunk:raise RuntimeError('console_closed')
            received+=len(chunk)
            if received>2097152:raise RuntimeError('console_limit')
            data+=chunk
        except socket.timeout:pass
        text=data.decode(errors='replace')
        if re.search(pattern,text):return text
    raise RuntimeError('console_timeout')
def send(text):s.sendall((text+'\n').encode())
shell=r'\[root@[^\r\n]+# '
try:
    s.connect('/Users/jun/lrmm-1707/console.sock')
    send('')
    prompt=read_until(r'login:|'+shell)
    if re.search(shell,prompt) or not re.search(r'login:\s*$',prompt):
        raise RuntimeError('existing_console_refused')
    send(p['system_user']);read_until(r'Password:')
    send(p['system_password']);read_until(shell);owned=True
    command='read -s LRMM_DB_PASSWORD; export MYSQL_PWD="$LRMM_DB_PASSWORD"; mysql -u'+shlex.quote(p['db_user'])+' --batch --skip-column-names -e '+shlex.quote(p['query'])+'; LRMM_DB_STATUS=$?; unset MYSQL_PWD LRMM_DB_PASSWORD; printf "\\nLRMM_QUERY_DONE:%s\\n" "$LRMM_DB_STATUS"'
    send(command);time.sleep(.3);send(p['db_password'])
    output=read_until(r'(?m)^LRMM_QUERY_DONE:[0-9]+\r?\n'+shell,15)
    match=re.search(r'(?m)^LRMM_QUERY_DONE:([0-9]+)\r?$',output)
    send('exit');read_until(r'login:\s*$');owned=False
    if not match or match.group(1)!='0':raise RuntimeError('query_failed')
    columns=[{'ordinal':int(a),'name':b} for a,b in re.findall(r'(?m)^([0-9]+)\tNPC_COL_([A-Za-z0-9_]+)\s*$',output)]
    rows=[list(map(int,line.strip().split('\t'))) for line in output.splitlines() if re.fullmatch(r'-?\d+(?:\t-?\d+)+',line.strip())]
    print(json.dumps({'npc_columns':columns,'tabular_rows':rows,'read_only':True,'console_logged_out':True}))
finally:
    # On ambiguous prompt/timeout do not send an exit which could be interpreted
    # as input to another program. Root handles any remaining owned login.
    s.close()
'''


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def t248():
    spec = importlib.util.spec_from_file_location('t250_reward_live',
        ROOT / 'tests/browser/test_starter_reward_live.py')
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def source_fingerprints():
    result = t248().hashes()  # Fixed source/assets only; no commit/process call.
    paths = (Path(__file__).resolve(), ROOT / 'tools/starter_reward_save_model.py', ROOT / 'tools/research_item_duration.py',
             ROOT / 'tests/unit/test_starter_reward_save_driver.py',
             ROOT / 'docs/tasks/T250-starter-reward-save-driver.md')
    for path in paths:
        result[path.relative_to(ROOT).as_posix()] = sha(prior.no_symlink(path).read_bytes())
    return result


def expected_offline(epoch, close_epoch):
    require(type(epoch) is int and type(close_epoch) is int
            and 1 <= close_epoch < epoch < 2**32 and epoch == close_epoch + 1,
            'Explicit offline/close epochs required')
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=epoch, retry=0, transport={'last_close': dict(epoch=close_epoch,
                    complete=True, roles=['login', 'manager', 'zone'])})


def strict_offline(state, expected):
    clean = prior.require_offline(state)
    require(clean == expected and clean['retry'] == 0, 'Offline identity changed')
    return clean


def read_report(path, wanted_sha):
    require(type(wanted_sha) is str and re.fullmatch('[0-9a-f]{64}', wanted_sha), 'Report SHA required')
    path = prior.no_symlink(path).resolve()
    require(path.is_file() and path.suffix == '.json' and any(path.is_relative_to((ROOT / p).resolve())
            for p in ('var', 'docs/evidence')), 'Expected repository report')
    with path.open('rb') as stream:
        raw = stream.read(MAX_REPORT_BYTES + 1)
    require(len(raw) <= MAX_REPORT_BYTES and sha(raw) == wanted_sha, 'Report bytes differ')
    return json.loads(raw, object_pairs_hook=unique_pairs)


def validate_evidence(report, sources, commit, expected, now):
    """Authenticate pinned report by its caller; replay its extracted operation.

    The validation-only envelope below is NOT the original journal file and is
    never written or hashed as such. T248's root-pinned report is the provenance
    of the extracted operation and the original journal SHA attestation.
    """
    live = t248()
    require(type(report) is dict and report.get('tool') == 'T248'
            and report.get('status') == 'passed' and report.get('first_grant') is True
            and report.get('actual_game_server') is True and report.get('synthetic_events') is False
            and report.get('ended_offline') is True and report.get('source_hashes_stable') is True
            and report.get('assets_stable') is True and report.get('errors') == []
            and report.get('exclusive_root_lease_attested') is True
            and report.get('loaded_source_attested_by_root') is True
            and report.get('fixed_target') == prior.FIXED_TARGET
            and not report.get('cleanup_error') and not report.get('root_action_required'),
            'Successful actual T248 report required')
    require(report.get('commit_start') == report.get('commit_end') == commit,
            'Frozen commit differs')
    original = live.hashes()
    require(original and all(sources.get(k) == v for k, v in original.items())
            and report.get('source_sha256_start') == report.get('source_sha256_end') == original
            and report.get('source_digest') == live.digest(original), 'T248 sources differ')
    require(type(report.get('assets')) is dict and report['assets'] and all(
        sources.get('web/' + key.lstrip('/')) == value for key, value in report['assets'].items()),
        'T248 loaded assets differ')
    started = datetime.fromisoformat(report['started_utc'])
    finished = datetime.fromisoformat(report['finished_utc'])
    require(started.utcoffset() is not None and finished.utcoffset() is not None
            and started <= finished <= now
            and 0 <= (now - finished).total_seconds() <= MAX_REPORT_AGE_SECONDS,
            'Fresh completed T248 report required')
    require([r['path'] for r in report['requests'] if r['method'] == 'POST'] == POST_PATHS
            and all(r.get('stage') != 'cleanup' for r in report['requests']),
            'Normal T248 request sequence required')
    require(type(report.get('journal_sha256')) is str
            and re.fullmatch('[0-9a-f]{64}', report['journal_sha256']), 'Journal SHA attestation missing')
    operation = report['journal_evidence']
    identity = report['reward_intent']['request_id']
    posts = operation['postcondition']
    destination, reentry = (posts[k]['snapshot'] for k in ('destination_entry', 'reentry'))
    require(all(posts[k]['state'] == 'visible_targets_match' for k in ('destination_entry', 'reentry')),
            'Complete visible target observations required')
    require(operation['source']['state'] == 'sealed', 'Source must be sealed')
    envelope = dict(schema='lrmm-starter-reward-journal-v1', profile='starter383-first-grant-v1',
        revision=operation['revision'], epoch_high_water=reentry['epoch'], tombstone=identity,
        operations=[operation])
    checked = live.journal_evidence(envelope, identity, report['reentry_receipt'],
        report['reentry_public'], intent=report['reward_intent'],
        destination_receipt=report['destination_receipt'], destination_public=report['destination_public'])
    require(checked == operation, 'Extracted operation differs')
    closes = report['closes']
    wanted_closes = [expected_offline(s['epoch'] + 1, s['epoch'])['transport']['last_close']
                     for s in (destination, reentry)]
    require(closes == wanted_closes and closes[-1] == expected['transport']['last_close']
            and reentry['epoch'] == destination['epoch'] + 2, 'Two normal close epochs required')
    steps = report['steps']
    normal = [s for s in steps if s.get('step', '').startswith('normal_closed_cycle_')]
    require([s['step'] for s in normal] == ['normal_closed_cycle_0', 'normal_closed_cycle_1']
            and steps[-1] == normal[-1], 'Final normal closes missing')
    for step, close in zip(normal, closes):
        strict_offline(dict(step, transport={'last_close': close}),
                       expected_offline(close['epoch'] + 1, close['epoch']))
    snapshot = {key: reentry[key] for key in SNAPSHOT_KEYS}
    require(model.normalize_snapshot(snapshot)['complete'] is True, 'Complete canonical snapshot required')
    return snapshot


def run_console(payload):
    require(type(payload) is dict and set(payload) == {'system_user', 'system_password',
            'db_user', 'db_password', 'query'} and payload['query'] in QUERIES,
            'Only fixed query payloads permitted')
    require(all(type(payload[k]) is str and payload[k] and len(payload[k]) <= 1024
                and '\n' not in payload[k] and '\r' not in payload[k] and '\0' not in payload[k]
                for k in ('system_user', 'system_password', 'db_user', 'db_password')),
            'Invalid private credential transport')
    import subprocess
    process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'],
        input=REMOTE.replace('PAYLOAD', repr(payload), 1), text=True, capture_output=True, timeout=50)
    require(process.returncode == 0 and len(process.stdout.encode()) <= MAX_CONSOLE_BYTES,
            'Console failed; output suppressed; root inspection may be required')
    return json.loads(process.stdout, object_pairs_hook=unique_pairs)


def inspect_save(result, sources, setup_doc, expected, snapshot, evidence_guard):
    credentials = {}
    index = 0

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
        index += 1  # consumed before dispatch; never retried
        result['queries_dispatched'] = index
        try:
            reply = run_console(dict(credentials, query=sql))
            require(type(reply) is dict and set(reply) == {'read_only', 'console_logged_out',
                    'npc_columns', 'tabular_rows'} and reply['read_only'] is True
                    and reply['console_logged_out'] is True, 'Read/logout not confirmed')
            result['console_logged_out'] = True
        finally:
            sample()  # Also record post-attempt offline state after a failed query.
        value = reply[key]
        require(type(value) is list and len(value) <= 1866, 'Result capacity exceeded')
        # Unused transport projection must also be bounded, never archived.
        require(type(reply['npc_columns']) is list and len(reply['npc_columns']) <= 128
                and type(reply['tabular_rows']) is list and len(reply['tabular_rows']) <= 1866,
                'Unexpected transport capacity')
        return value

    try:
        sample()
        credentials = load_credentials(setup_doc)
        tables = query('tables')
        model.validate_tables(tables)
        metadata = {t: query('schema_' + t) for t in model.TABLES}
        model.validate_metadata(metadata)  # Gate all data SELECTs on current schema.
        before = query('counts_before')
        counts = model.validate_counts(before)
        rows = {}
        for table in model.TABLES:
            value = query('data_' + table)
            width = len(model.COLUMNS[table]) + (2 if table == 'u_hero' else 1)
            require(len(value) == counts[table] and all(type(row) is list
                and len(row) == width and all(type(n) is int and 0 <= n < 2**64 for n in row)
                for row in value), 'Missing, NULL, invalid or truncated numeric row')
            rows[table] = value
        after = query('counts_after')
        comparison = model.compare_save(snapshot, table_rows=tables, metadata=metadata,
            rows=rows, counts_before=before, counts_after=after, untouched_starter_reward=True)
        sample()
        require(index == len(QUERY_PLAN), 'Incomplete query plan')
        result.update(status='selected_fields_observed', comparison=comparison,
            selected_fields_match=comparison['state'] == 'compared_fields_match',
            metadata=metadata, counts_before=before, counts_after=after,
            source_sha256_end=sources, inspection_complete=True)
    finally:
        credentials.clear()


def argument_parser():
    parser = prior.SafeParser(description=__doc__)
    for name in ('exclusive-root-lease', 'loaded-source-attested', 'read-only', 'print-source-digest'):
        parser.add_argument('--' + name, action='store_true')
    for name in ('source-digest', 'source-commit', 'reward-report-sha256'):
        parser.add_argument('--' + name)
    for name in ('setup-doc', 'reward-report', 'output'):
        parser.add_argument('--' + name, type=Path)
    for name in ('expected-offline-epoch', 'expected-close-epoch'):
        parser.add_argument('--' + name, type=int)
    return parser


def main(argv=None):
    try:
        args = argument_parser().parse_args(argv)
        options = vars(args).copy()
        options.pop('print_source_digest')
        if args.print_source_digest:
            require(not any(options.values()), 'Mixed digest mode refused')
            print(prior.source_digest(source_fingerprints()))
            return 0
        require(all(options.values()), 'All root execution opt-ins required')
        require(re.fullmatch('[0-9a-f]{64}', args.source_digest)
                and re.fullmatch('[0-9a-f]{40}', args.source_commit), 'Frozen source required')
        expected = expected_offline(args.expected_offline_epoch, args.expected_close_epoch)
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed sources differ')
        report = read_report(args.reward_report, args.reward_report_sha256)
        snapshot = validate_evidence(report, sources, args.source_commit, expected, datetime.now(timezone.utc))
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T250', status='running', read_only=True, uid=1, slot=1,
        serial=str(model.SERIAL), selected_fields_match=False, inspection_complete=False,
        persistence='partial_field_observation', game_actions=False, retries=0,
        exclusive_root_lease_attested=True, loaded_source_attested_by_root=True, lock_acquired=False,
        source_sha256_start=sources, source_digest=args.source_digest, source_commit_attested=args.source_commit,
        reward_report_sha256=args.reward_report_sha256, journal_sha256_attested=report['journal_sha256'],
        snapshot_digest=report['journal_evidence']['postcondition']['reentry']['snapshot']['digest'],
        console_logged_out=False, queries_dispatched=0, maximum_queries=len(QUERY_PLAN),
        query_sha256=[sha(sql.encode()) for sql in QUERIES],
        total_timeout_seconds=prior.TOTAL_TIMEOUT_SECONDS, maximum_console_bytes=MAX_CONSOLE_BYTES,
        observed_start_utc=datetime.now(timezone.utc).isoformat(),
        limits=['Separate SELECTs are not an atomic snapshot or save queue barrier.',
                'Selected field matches are not persistence verified or a 25-call reward ACK.',
                'Only untouched pocket8326 uses T252 exact seconds; other durations, unmapped pet fields and crash durability remain unknown.',
                'Root lease/loaded-source/report provenance attestations are not process verification.',
                'Original journal SHA is attested by pinned T248; no live journal is opened.'])
    try:
        def evidence_guard():
            require(read_report(args.reward_report, args.reward_report_sha256) == report, 'Report changed')
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(report['finished_utc'])).total_seconds()
            require(0 <= age <= MAX_REPORT_AGE_SECONDS, 'Report freshness expired')
        with total_deadline():
            inspect_save(result, sources, args.setup_doc, expected, snapshot, evidence_guard)
    except Exception:
        result.update(status='failed', error='inspection_failed', selected_fields_match=False,
                      inspection_complete=False, root_action_required=not result['console_logged_out'])
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        output = prior.validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + '\n')
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({key: result[key] for key in ('status', 'read_only', 'selected_fields_match')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
