"""T250 root opt-in, fixed uid1/slot1 selected-field save observation.

Import/help/digest are offline. No arbitrary SQL/target, retries, journal access,
game actions, process discovery or persistence-verification claim.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess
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
RECOVERY_COMMIT = '3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a'
RECOVERY_NEW_SOURCE = 'tests/unit/test_starter_reward_cross_zone_close.py'
QUERY_PLAN = (
    ('tables', model.TABLE_QUERY, 'npc_columns'),
    ('schemas', model.METADATA_GROUP_QUERY, 'npc_columns'),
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
s=None
stage='connect'
received=0
logged_in=False
logged_out=False
echo_disabled=False
echo_restored=False
last_prompt='none'
query_done=False
query_command_sent=False
query_exit_code=None
sql_error_code=None
shell=r'\[root@[^\r\n]+# '
class ControlledFailure(Exception):pass
def scan(text):
    global last_prompt,query_done,query_exit_code,sql_error_code
    if re.search(r'login:\s*$',text):last_prompt='login'
    elif re.search(r'Password:\s*$',text):last_prompt='password'
    elif re.search(shell+r'$',text):last_prompt='shell'
    else:last_prompt='other'
    if stage=='query':
        marker=re.search(r'(?m)^LRMM_QUERY_DONE:([0-9]{1,3})\r?$',text)
        if marker:
            query_done=True
            value=int(marker.group(1))
            query_exit_code=value if value<=255 else None
        error=re.search(r'(?m)^ERROR ([0-9]{4,5})(?: \([A-Z0-9]{5}\))?(?=[: ])',text)
        if error:sql_error_code=int(error.group(1))
def read_until(pattern,timeout=8):
    global received
    end=time.monotonic()+timeout;data=b''
    while time.monotonic()<end:
        try:
            chunk=s.recv(16384)
            if not chunk:raise ControlledFailure('console_closed')
            received+=len(chunk)
            if received>2097152:raise ControlledFailure('console_limit')
            data+=chunk
        except socket.timeout:pass
        text=data.decode(errors='replace')
        scan(text)
        if re.search(pattern,text):return text
    raise ControlledFailure('console_timeout')
def send(text):s.sendall((text+'\n').encode())
# Bounds cover shell command bytes including the newline, never raw credentials.
# A quoted 48-character fragment can expand; shorten it until the byte cap fits.
MAX_COMMAND_BYTES=192
MAX_FRAGMENT_CHARS=48
def command(text):
    if len((text+'\n').encode())>MAX_COMMAND_BYTES:
        raise ControlledFailure('internal')
    send(text)
def confirmed(text,marker,deadline):
    remaining=deadline-time.monotonic()
    if remaining<=0:raise ControlledFailure('console_timeout')
    command(text)
    return read_until(r'(?m)^'+re.escape(marker)+r'\r?\n'+shell+r'\Z',remaining)
def setup_values(values):
    deadline=time.monotonic()+8
    index=0
    for variable,value in values:
        # Names are fixed locally; payload bytes appear only in shlex literals.
        offset=0
        first=True
        while offset<len(value):
            count=min(MAX_FRAGMENT_CHARS,len(value)-offset)
            marker='LRMM_SETUP:'+str(index)
            prefix=variable+'='+('' if first else '"$'+variable+'"')
            suffix=" && printf '\\n"+marker+"\\n'"
            while count:
                text=prefix+shlex.quote(value[offset:offset+count])+suffix
                if len((text+'\n').encode())<=MAX_COMMAND_BYTES:break
                count-=1
            if not count:raise ControlledFailure('internal')
            confirmed(text,marker,deadline)
            offset+=count;index+=1;first=False
    confirmed("LRMM_TTY=$(stty -g) && printf '\\nLRMM_TTY_SAVED\\n'",
              'LRMM_TTY_SAVED',deadline)

def failure(code):
    return {'read_only':True,'console_logged_out':logged_out,'diagnostic':{
        'stage':stage,'code':code,'console_logged_in':logged_in,
        'console_logged_out':logged_out,'received_bytes':received,
        'console_echo_disabled':echo_disabled,'console_echo_restored':echo_restored,
        'last_prompt':last_prompt,'query_done':query_done,
        'query_command_sent':query_command_sent,
        'query_exit_code':query_exit_code,'sql_error_code':sql_error_code}}
try:
    s=socket.socket(socket.AF_UNIX);s.settimeout(.3)
    s.connect('/Users/jun/lrmm-1707/console.sock')
    stage='initial_prompt'
    send('')
    prompt=read_until(r'(?:login: |'+shell+r')\Z')
    if re.search(shell,prompt) or not re.search(r'login:\s*$',prompt):
        raise ControlledFailure('existing_console_refused')
    stage='password_prompt'
    send(p['system_user']);read_until(r'Password: \Z')
    stage='login'
    send(p['system_password']);read_until(shell+r'\Z');logged_in=True
    stage='sql_setup'
    setup_values((('LRMM_Q',p['query']),('LRMM_U',p['db_user'])))
    stage='credential_ready'
    # Disable echo before announcing readiness. No password is sent until this
    # standalone marker is received. The read and SET marker run only on success.
    command("stty -echo && { printf '\\nLRMM_CREDENTIAL_READY\\n'; IFS= read -r MYSQL_PWD && export MYSQL_PWD && stty \"$LRMM_TTY\" && printf '\\nLRMM_CREDENTIAL_SET\\n'; }")
    read_until(r'(?m)^LRMM_CREDENTIAL_READY\r?\n\Z',8)
    echo_disabled=True
    send(p['db_password'])
    read_until(r'(?m)^LRMM_CREDENTIAL_SET\r?\n'+shell+r'\Z',8)
    echo_restored=True
    stage='query'
    # Consume dispatch before sendall: an exception may still have sent bytes.
    query_command_sent=True
    command("mysql -u\"$LRMM_U\" --batch --skip-column-names -e \"$LRMM_Q\"; LRMM_S=$?; unset MYSQL_PWD; printf '\\nLRMM_QUERY_DONE:%s\\n' \"$LRMM_S\"")
    output=read_until(r'(?m)^LRMM_QUERY_DONE:[0-9]+\r?\n'+shell+r'\Z',15)
    stage='logout'
    send('exit');read_until(r'login: \Z');logged_out=True
    stage='query_result'
    if not query_done or query_exit_code!=0:raise ControlledFailure('query_failed')
    columns=[{'ordinal':int(a),'name':b} for a,b in re.findall(r'(?m)^([0-9]+)\tNPC_COL_([A-Za-z0-9_]+)\s*$',output)]
    rows=[list(map(int,line.strip().split('\t'))) for line in output.splitlines() if re.fullmatch(r'-?\d+(?:\t-?\d+)+',line.strip())]
    reply={'npc_columns':columns,'tabular_rows':rows,'read_only':True,'console_logged_out':True}
except ControlledFailure as exc:
    reply=failure(exc.args[0])
except OSError:
    reply=failure('transport_error')
except Exception:
    reply=failure('internal')
finally:
    # Ambiguous prompt/timeout: close only our transport, never blindly exit.
    if s is not None:
        try:s.close()
        except Exception:pass
print(json.dumps(reply))
'''

DIAGNOSTIC_STAGES = {'connect', 'initial_prompt', 'password_prompt', 'login',
                     'sql_setup', 'credential_ready', 'query', 'logout', 'query_result', 'transport'}
DIAGNOSTIC_CODES = {'console_closed', 'console_limit', 'console_timeout',
    'existing_console_refused', 'query_failed', 'transport_error', 'internal',
    'ssh_timeout', 'ssh_failed', 'invalid_reply'}


def checked_diagnostic(value):
    """Never archive arbitrary remote keys, strings, error text or output."""
    require(type(value) is dict and set(value) == {'stage', 'code', 'console_logged_in',
        'console_logged_out', 'console_echo_disabled', 'console_echo_restored',
        'received_bytes', 'last_prompt', 'query_done', 'query_command_sent',
        'query_exit_code', 'sql_error_code'}, 'Invalid console diagnostic')
    require(type(value['stage']) is str and value['stage'] in DIAGNOSTIC_STAGES
        and type(value['code']) is str and value['code'] in DIAGNOSTIC_CODES
        and type(value['last_prompt']) is str and value['last_prompt'] in
            {'none', 'login', 'password', 'shell', 'other'}, 'Invalid diagnostic enum')
    require(all(type(value[k]) is bool for k in ('console_logged_in', 'console_logged_out',
            'console_echo_disabled', 'console_echo_restored', 'query_done', 'query_command_sent')),
            'Invalid diagnostic flags')
    require(value['received_bytes'] is None or type(value['received_bytes']) is int
        and 0 <= value['received_bytes'] <= MAX_CONSOLE_BYTES + 16384, 'Invalid byte count')
    for key, lower, upper in (('query_exit_code', 0, 255), ('sql_error_code', 1000, 99999)):
        require(value[key] is None or type(value[key]) is int and lower <= value[key] <= upper,
                'Invalid numeric diagnostic')
    require(not value['console_echo_restored'] or value['console_echo_disabled'],
            'Echo restoration without ready confirmation')
    require(not value['query_done'] or value['query_command_sent'], 'Query marker before dispatch')
    require(value['query_done'] or value['query_exit_code'] is None, 'Unconfirmed query marker')
    require(not value['console_logged_out'] or value['last_prompt'] == 'login', 'Logout prompt not confirmed')
    return dict(value)


class ConsoleFailure(Exception):
    def __init__(self, diagnostic):
        self.diagnostic = checked_diagnostic(diagnostic)
        super().__init__(self.diagnostic['code'])


def transport_failure(code):
    # Missing remote evidence cannot establish that SQL was never sent.
    return ConsoleFailure(dict(stage='transport', code=code, console_logged_in=False,
        console_logged_out=False, console_echo_disabled=False, console_echo_restored=False,
        received_bytes=None, last_prompt='none', query_done=False, query_command_sent=True,
        query_exit_code=None, sql_error_code=None))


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
    result = t251().hashes()  # Fixed source/assets only; no commit/process call.
    paths = (Path(__file__).resolve(), ROOT / 'gateway/cipher-table.json', ROOT / 'tools/starter_reward_save_model.py', ROOT / 'tools/research_item_duration.py',
             ROOT / 'tests/unit/test_starter_reward_save_driver.py',
             ROOT / 'docs/tasks/T250-starter-reward-save-driver.md',
             ROOT / 'docs/tasks/T256-reward-save-recovery.md',
             ROOT / 'docs/tasks/T260-reward-sql-diagnostics.md',
             ROOT / 'docs/tasks/T261-reward-console-transport.md',
             ROOT / 'docs/tasks/T262-reward-save-schema-group.md')
    for path in paths:
        result[path.relative_to(ROOT).as_posix()] = sha(prior.no_symlink(path).read_bytes())
    return result


def t251():
    spec = importlib.util.spec_from_file_location('t256_reward_observe',
        ROOT / 'tests/browser/test_starter_reward_observe_live.py')
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def expected_offline(epoch, close_epoch, zone_connections=1):
    require(type(epoch) is int and type(close_epoch) is int
            and type(zone_connections) is int and zone_connections in (1, 2)
            and 1 <= close_epoch < epoch < 2**32 and epoch == close_epoch + zone_connections,
            'Explicit offline/connection epochs and zone count required')
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=epoch, retry=0, transport={'last_close': dict(epoch=close_epoch,
                    complete=True, roles=['login', 'manager'] + ['zone'] * zone_connections)})


def strict_offline(state, expected):
    # Connection ownership survives a transfer; the public epoch advances.
    close = expected['transport']['last_close']
    t248().validate_closed(state, close['epoch'], expected['epoch'] - 1,
                           close['roles'].count('zone'))
    clean = {key: state[key] for key in ('mode', 'phase', 'connected', 'ready', 'epoch', 'retry')}
    clean['transport'] = {'last_close': state['transport']['last_close']}
    require(clean == expected, 'Offline identity changed')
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
    connection_epoch = report['reward_intent']['epoch']
    require(destination['epoch'] == connection_epoch + 1, 'Reward transfer epoch differs')
    wanted_states = [expected_offline(destination['epoch'] + 1, connection_epoch, 2),
                     expected_offline(reentry['epoch'] + 1, reentry['epoch'])]
    wanted_closes = [s['transport']['last_close'] for s in wanted_states]
    require(closes == wanted_closes and wanted_states[-1] == expected
            and reentry['epoch'] == destination['epoch'] + 2, 'Two normal close epochs required')
    steps = report['steps']
    normal = [s for s in steps if s.get('step', '').startswith('normal_closed_cycle_')]
    require([s['step'] for s in normal] == ['normal_closed_cycle_0', 'normal_closed_cycle_1']
            and steps[-1] == normal[-1], 'Final normal closes missing')
    for step, wanted in zip(normal, wanted_states):
        strict_offline(dict(step, transport=wanted['transport']), wanted)
    snapshot = {key: reentry[key] for key in SNAPSHOT_KEYS}
    require(model.normalize_snapshot(snapshot)['complete'] is True, 'Complete canonical snapshot required')
    return snapshot


def git_fingerprints(commit, paths):
    """Read immutable local objects only; never fetch or execute historical code."""
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}', commit), 'Full commit required')
    require(all(type(p) is str and p and not p.startswith('/') and '..' not in Path(p).parts
                for p in paths), 'Invalid source path')
    tree = subprocess.run(['git', 'ls-tree', '-r', '--name-only', commit], cwd=ROOT,
        check=True, capture_output=True, timeout=20).stdout.decode().splitlines()
    tracked = set(tree)
    result = {}
    for path in sorted(set(paths) & tracked):
        raw = subprocess.run(['git', 'show', commit + ':' + path], cwd=ROOT,
            check=True, capture_output=True, timeout=20).stdout
        result[path] = sha(raw)
    # Generated web cache is intentionally absent from Git. All other inputs
    # must be immutable tracked objects, never an arbitrary untracked script.
    require(all(p in result or p.startswith('web/') for p in paths), 'Untracked source refused')
    return result


def report_sources(report, expected_sources, commit, current):
    source = report.get('source_sha256_start')
    require(type(source) is dict and source and source == report.get('source_sha256_end')
            and set(source) == set(expected_sources)
            and report.get('source_digest') == prior.source_digest(source)
            and report.get('commit_start') == report.get('commit_end') == commit,
            'Report source envelope differs')
    tracked = git_fingerprints(commit, source)
    require(all(source[p] == tracked.get(p, current.get(p)) for p in source),
            'Report committed source or generated asset differs')
    require(type(report.get('assets')) is dict and report['assets'] and all(
        source.get('web/' + p.lstrip('/')) == value == current.get('web/' + p.lstrip('/'))
        for p, value in report['assets'].items()), 'Loaded assets differ')


def report_times(report):
    start, end = (datetime.fromisoformat(report[k]) for k in ('started_utc', 'finished_utc'))
    require(start.utcoffset() is not None and end.utcoffset() is not None and start <= end,
            'Report chronology invalid')
    return start, end


def request_trace(report, paths, stages, *, cycle=None):
    rows = report['requests']
    require(type(rows) is list and all(type(r) is dict and r.get('method') in ('GET', 'POST')
            and r.get('stage') != 'cleanup' for r in rows), 'Unrelated or cleanup request')
    posts = [r for r in rows if r['method'] == 'POST']
    require([r['path'] for r in posts] == paths and [r['stage'] for r in posts] == stages
            and (cycle is None or all(type(r.get('cycle')) is int and r['cycle'] == cycle for r in rows)),
            'Exact completed request trace required')
    require(all(r['path'] in ('/api/config', '/api/events', '/api/state') for r in rows if r['method'] == 'GET'),
            'Unrelated read request')
    responses = report['responses']
    require([(r['path'], r['stage'], r['status']) for r in responses if r['path'] in paths]
            == list(zip(paths, stages, [200] * len(paths))), 'Completed POST responses required')
    require(any(r['method'] == 'GET' and r['path'] == '/api/events' for r in rows)
            and any(r['path'] == '/api/events' and r['status'] == 200 for r in responses),
            'Actual event stream required')


def validate_recovery_evidence(report, observation, reward_sha, sources, commit, expected, now):
    """Narrow logout-validator recovery, never a general failed-report override.

    Only the pinned T248 five-POST destination followed immediately by one T251
    three-POST new reentry qualifies. Both journal envelopes are extracted
    evidence from T251, not live files and not reconstructed original bytes.
    """
    live, observe = t248(), t251()
    for value in (report, observation):
        require(type(value) is dict and value.get('actual_game_server') is True
                and value.get('synthetic_events') is False and value.get('errors') == []
                and value.get('source_hashes_stable') is True and value.get('assets_stable') is True
                and value.get('exclusive_root_lease_attested') is True
                and value.get('loaded_source_attested_by_root') is True
                and value.get('fixed_target') == prior.FIXED_TARGET,
                'Actual stable fixed-role root reports required')
    require(report.get('status') == 'failed' and report.get('failed_stage') == 'logout'
            and report.get('error') == {'type': 'HarnessFailure', 'message': 'Matching complete owned close required'}
            and report.get('cleanup_error') == {'type': 'HarnessFailure', 'message': 'Owned epoch/retry changed'}
            and report.get('root_action_required') is True and report.get('ended_offline') is False
            and report.get('closes') == [] and report.get('first_grant') is True
            and all(report.get(k) is None for k in ('journal_evidence', 'journal_sha256', 'reentry_receipt', 'reentry_public')),
            'Only original cross-zone logout validation failure is recoverable')
    require(observation.get('tool') == 'T251' and observation.get('status') == 'observed'
            and observation.get('first_grant') is False and observation.get('observation_only') is True
            and observation.get('ended_offline') is True and observation.get('prior_may_have_sent_proven') is True
            and observation.get('prior_reentry_present') is False
            and not any(observation.get(k) for k in ('cleanup_error', 'root_action_required', 'error', 'failed_stage'))
            and observation.get('prior_report_sha256') == reward_sha,
            'Successful immediate passive observation required')
    original_commit = report['commit_start']
    require(original_commit == RECOVERY_COMMIT, 'Only reviewed original logout-validator build is recoverable')
    original_sources = report['source_sha256_start']
    require(set(original_sources) <= set(sources)
            and {'gateway/standalone.py', 'tests/browser/test_starter_reward_live.py'} <= set(original_sources),
            'Original source inventory missing')
    # T255 adds exactly this close regression file to T248's hash inventory.
    # Do not weaken the old inventory to an arbitrary subset of current inputs.
    original_inventory = {p: h for p, h in live.hashes().items() if p != RECOVERY_NEW_SOURCE}
    report_sources(report, original_inventory, original_commit, sources)
    observer_sources = observe.hashes()
    observation_commit = observation.get('commit_start')
    report_sources(observation, observer_sources, observation_commit, sources)
    require(observation['source_sha256_start'] == observer_sources
            and all(sources.get(p) == h for p, h in observer_sources.items()),
            'Current observer sources differ')
    frozen = git_fingerprints(commit, sources)
    require(all(sources[p] == h for p, h in frozen.items()), 'Current tools differ from frozen commit')
    loaded = observation.get('loaded_gateway_sha256')
    require(observation.get('loaded_gateway_commit') == original_commit and type(loaded) is dict and loaded
            and loaded == observe.loaded_gateway_sources(original_commit)
            and all(loaded[p] == sources.get(p) for p in loaded)
            and all(loaded.get(p) == h for p, h in original_sources.items() if p.startswith('gateway/')),
            'Root-attested loaded gateway differs from original committed gateway')
    _, original_end = report_times(report)
    observe_start, observe_end = report_times(observation)
    require(original_end <= observe_start <= observe_end <= now
            and 0 <= (now - observe_end).total_seconds() <= MAX_REPORT_AGE_SECONDS,
            'Ordered fresh passive observation required')
    request_trace(report, POST_PATHS[:5], ['login', 'select', 'open', 'submit', 'logout'], cycle=0)
    request_trace(observation, POST_PATHS[5:], ['login', 'select', 'logout'])
    identity = report['reward_intent']['request_id']
    earlier = observe.prior_evidence(report, identity)
    require(observation.get('request_id') == identity and observation.get('reward_intent') == earlier['intent']
            and observation.get('prior_receipts') == earlier['receipts'], 'Fixed original intent differs')
    for key in ('prior_journal_sha256', 'journal_sha256'):
        require(type(observation.get(key)) is str and re.fullmatch('[0-9a-f]{64}', observation[key]),
                'Journal byte-hash attestation missing')
    require(observation['prior_journal_sha256'] != observation['journal_sha256'], 'New reentry must advance journal bytes')
    initial, operation = (observation[k] for k in ('prior_journal_evidence', 'journal_evidence'))
    envelopes = []
    for metadata, op in ((observation['prior_journal_metadata'], initial),
                         (observation['final_journal_metadata'], operation)):
        require(type(metadata) is dict and set(metadata) == {'schema', 'profile', 'revision', 'epoch_high_water', 'tombstone'},
                'Extracted journal metadata required')
        envelopes.append(observe.validate_journal(dict(metadata, operations=[op])))
    require(observe.operation_evidence(envelopes[0], earlier) == initial
            and initial['postcondition']['reentry'] is None and initial['source']['state'] == 'sealed',
            'Original permanent operation incomplete')
    original_receipt = report['destination_receipt']
    require(type(original_receipt.get('operation_revision')) is int
            and original_receipt['operation_revision'] == initial['revision']
            and type(original_receipt.get('journal_revision')) is int
            and initial['revision'] <= original_receipt['journal_revision'] <= envelopes[0]['revision'],
            'Original receipt revision provenance differs')
    checked, comparison = observe.journal_evidence(envelopes[1], earlier, initial,
        observation['observed_receipt'], observation['current_public'])
    require(checked == operation and observation['reentry_receipt'] == observation['observed_receipt']
            and observation.get('current_public_comparison') == comparison
            and comparison['kind'] == 'new_reentry' and comparison['differences'] == []
            and observation.get('current_public_matches_stored_snapshot') is True
            and observation.get('stored_reentry_state') == 'visible_targets_match',
            'Current complete new reentry differs')
    require(live.journal_evidence(envelopes[1], identity, observation['reentry_receipt'],
        observation['current_public'], intent=earlier['intent'], destination_receipt=report['destination_receipt'],
        destination_public=report['destination_public']) == operation, 'Original destination/public chain differs')
    destination, reentry = (operation['postcondition'][k]['snapshot'] for k in ('destination_entry', 'reentry'))
    require(all(operation['postcondition'][k]['state'] == 'visible_targets_match' for k in ('destination_entry', 'reentry'))
            and destination['world']['inventory'] == reentry['world']['inventory'], 'Untouched visible inventory chain required')
    connection = earlier['intent']['epoch']
    require(destination['epoch'] == connection + 1 and reentry['epoch'] == connection + 3,
            'No intervening login or map epoch permitted')
    before, after = expected_offline(connection + 2, connection, 2), expected_offline(connection + 4, connection + 3)
    require(after == expected and observation.get('expected_offline_epoch') == before['epoch']
            and observation.get('prior_close_attestation') == dict(offline_epoch=before['epoch'],
                connection_epoch=connection, zone_connections=2, close=before['transport']['last_close'])
            and observation['closes'] == [after['transport']['last_close']], 'Exact prior and final owned close required')
    steps = observation['steps']
    require([s['step'] for s in steps] == ['offline_before', 'protected_actual02', 'normally_closed'],
            'One normal observation cycle required')
    require(steps[0].get('world_empty') is True and steps[-1].get('world_empty') is True,
            'Empty world at both closes required')
    strict_offline(dict(steps[0], transport=before['transport']), before)
    strict_offline(dict(steps[-1], transport=after['transport']), after)
    require(steps[1]['epoch'] == reentry['epoch'] and steps[1]['retry'] == 0
            and envelopes[0]['epoch_high_water'] == before['epoch']
            and envelopes[1]['epoch_high_water'] == after['epoch']
            and envelopes[1]['revision'] > envelopes[0]['revision'], 'Journal/session chronology differs')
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
    try:
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'],
            input=REMOTE.replace('PAYLOAD', repr(payload), 1), text=True, capture_output=True, timeout=50)
    except subprocess.TimeoutExpired:
        raise transport_failure('ssh_timeout') from None
    except OSError:
        raise transport_failure('transport_error') from None
    except Exception:
        raise transport_failure('internal') from None
    if process.returncode != 0:
        raise transport_failure('ssh_failed')
    try:
        require(len(process.stdout.encode()) <= MAX_CONSOLE_BYTES, 'Reply bound')
        reply = json.loads(process.stdout, object_pairs_hook=unique_pairs)
        require(type(reply) is dict, 'Reply object required')
        if 'diagnostic' in reply:
            require(set(reply) == {'read_only', 'console_logged_out', 'diagnostic'}
                    and reply['read_only'] is True, 'Invalid failure envelope')
            diagnostic = checked_diagnostic(reply['diagnostic'])
            require(type(reply['console_logged_out']) is bool
                    and reply['console_logged_out'] == diagnostic['console_logged_out'], 'Logout differs')
        else:
            return reply
    except Exception:
        raise transport_failure('invalid_reply') from None
    raise ConsoleFailure(diagnostic)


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
        except ConsoleFailure as exc:
            result['console_diagnostic'] = exc.diagnostic
            result['console_logged_out'] = exc.diagnostic['console_logged_out']
            raise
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
        metadata = model.split_metadata_group(query('schemas'))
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
    for name in ('source-digest', 'source-commit', 'reward-report-sha256', 'observation-report-sha256'):
        parser.add_argument('--' + name)
    for name in ('setup-doc', 'reward-report', 'observation-report', 'output'):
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
        for key in ('observation_report', 'observation_report_sha256'):
            options.pop(key)
        require(all(options.values()), 'All root execution opt-ins required')
        require((args.observation_report is None) == (args.observation_report_sha256 is None),
                'Both observation report and byte SHA required')
        require(re.fullmatch('[0-9a-f]{64}', args.source_digest)
                and re.fullmatch('[0-9a-f]{40}', args.source_commit), 'Frozen source required')
        expected = expected_offline(args.expected_offline_epoch, args.expected_close_epoch)
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed sources differ')
        report = read_report(args.reward_report, args.reward_report_sha256)
        observation = None
        if args.observation_report is not None:
            observation = read_report(args.observation_report, args.observation_report_sha256)
            snapshot = validate_recovery_evidence(report, observation, args.reward_report_sha256,
                sources, args.source_commit, expected, datetime.now(timezone.utc))
        else:
            snapshot = validate_evidence(report, sources, args.source_commit, expected, datetime.now(timezone.utc))
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    final_evidence = observation if observation is not None else report
    result = dict(tool='T250', status='running', read_only=True, uid=1, slot=1,
        serial=str(model.SERIAL), selected_fields_match=False, inspection_complete=False,
        persistence='partial_field_observation', game_actions=False, retries=0,
        exclusive_root_lease_attested=True, loaded_source_attested_by_root=True, lock_acquired=False,
        source_sha256_start=sources, source_digest=args.source_digest, source_commit_attested=args.source_commit,
        reward_report_sha256=args.reward_report_sha256, journal_sha256_attested=final_evidence['journal_sha256'],
        snapshot_digest=final_evidence['journal_evidence']['postcondition']['reentry']['snapshot']['digest'],
        console_logged_out=False, queries_dispatched=0, maximum_queries=len(QUERY_PLAN),
        query_sha256=[sha(sql.encode()) for sql in QUERIES],
        total_timeout_seconds=prior.TOTAL_TIMEOUT_SECONDS, maximum_console_bytes=MAX_CONSOLE_BYTES,
        observed_start_utc=datetime.now(timezone.utc).isoformat(),
        limits=['Separate SELECTs are not an atomic snapshot or save queue barrier.',
                'Selected field matches are not persistence verified or a 25-call reward ACK.',
                'Only untouched pocket8326 uses T252 exact seconds; other durations, unmapped pet fields and crash durability remain unknown.',
                'Root lease/loaded-source/report provenance attestations are not process verification.',
                'Journal byte hashes are attested by pinned reports; no live journal is opened.'])
    result['evidence_mode'] = 'T248_logout_T251_new_reentry' if observation is not None else 'T248_normal_eight_posts'
    if observation is not None:
        result.update(observation_report_sha256=args.observation_report_sha256,
            prior_journal_sha256_attested=observation['prior_journal_sha256'],
            original_reward_commit=report['commit_start'], observation_commit=observation['commit_start'],
            loaded_gateway_commit=observation['loaded_gateway_commit'],
            loaded_gateway_sha256=observation['loaded_gateway_sha256'],
            loaded_gateway_provenance='root_attestation_and_local_git_byte_comparison_not_process_self_proof')
    try:
        def evidence_guard():
            require(read_report(args.reward_report, args.reward_report_sha256) == report, 'Report changed')
            if observation is not None:
                require(read_report(args.observation_report, args.observation_report_sha256) == observation,
                        'Observation report changed')
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(final_evidence['finished_utc'])).total_seconds()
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
