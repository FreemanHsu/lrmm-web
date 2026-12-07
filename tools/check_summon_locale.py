"""T356 root-only fixed Zone cwd/zs.cfg LOCALE_MODE observation.

Import/digest/tests are offline. No config dump, discovery, SQL, game operation,
process memory, configuration write, retry or automatic recovery.
"""
from datetime import datetime, timezone
import inspect
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.request

import check_created_character_save as prior

ROOT = Path(__file__).resolve().parents[1]
require = prior.require
ZONE_SHA = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
ZONE_PIDS = (4894, 4895)
GATEWAY_PID = 43715
LOADED_COMMIT = '60693f5'
MAX_CONFIG_BYTES = 65536

# Pure, Python 2.4-compatible parser is included verbatim in the bounded guest.
# This observes an explicit disk key, never simulates the native loader/default.
def parse_mode(text):
    if type(text) is not str or len(text) > 65536 or '\x00' in text:
        raise ValueError('configuration_shape')
    found = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#') or line.startswith(';') or line.startswith('//'):
            continue
        if 'LOCALE_MODE' not in line:
            continue
        for marker in ('#', ';', '//'):
            line = line.split(marker, 1)[0]
        parts = line.replace('=', ' = ').split()
        if len(parts) == 3 and parts[1] == '=':
            parts = [parts[0], parts[2]]
        if len(parts) != 2 or parts[0] != 'LOCALE_MODE' or parts[1] not in ('korea', 'china', 'japan'):
            raise ValueError('locale_ambiguous')
        found.append(parts[1])
    if len(found) > 1:
        raise ValueError('locale_duplicate')
    if found:
        return found[0]
    return 'unknown'


GUEST_BODY = r'''
import posix as os
import sys
import signal
import resource
stage='limits';rows=[]
class Rejected(Exception):pass
def need(ok):
 if not ok:raise Rejected()
def alarm(signum,frame):raise Rejected()
def stamp(st):return (st.st_dev,st.st_ino,st.st_size,st.st_mtime,st.st_ctime)
def regular(path,limit):
 st=os.stat(path)
 need(st.st_mode & 61440 == 32768 and 0 < st.st_size <= limit)
 return stamp(st)
def sha(path):
 pipe=os.popen('sha256sum '+path+' 2>/dev/null','r')
 try:raw=pipe.read(1025)
 finally:status=pipe.close()
 need(status is None and len(raw)==64+2+len(path)+1 and raw[64:]=='  '+path+'\n')
 need(not [c for c in raw[:64] if c not in '0123456789abcdef'])
 return raw[:64]
try:
 signal.signal(signal.SIGALRM,alarm);signal.alarm(15)
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 resource.setrlimit(resource.RLIMIT_CPU,(5,5))
 resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
 for pid in (4894,4895):
  exe='/proc/'+str(pid)+'/exe';cwdlink='/proc/'+str(pid)+'/cwd';cfg=cwdlink+'/zs.cfg'
  stage='image';before=regular(exe,67108864)
  need(sha(exe)=='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb')
  stage='cwd';cwd=os.readlink(cwdlink)
  need(18<len(cwd)<=256 and cwd.startswith('/root/mm2/server/') and not [c for c in cwd if c not in '/ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-'] and '..' not in cwd.split('/'))
  stage='configuration'
  try:cs=os.lstat(cfg)
  except OSError:
   raise Rejected()
  need(cs.st_mode & 61440 == 32768 and 0<=cs.st_size<=65536)
  cs=stamp(cs);configsha=sha(cfg)
  f=open(cfg,'rb')
  try:raw=f.read(65537)
  finally:f.close()
  need(len(raw)<=65536 and len(raw)==cs[2]);mode=parse_mode(raw)
  need(stamp(os.lstat(cfg))==cs and sha(cfg)==configsha)
  stage='identity_after'
  need(os.readlink(cwdlink)==cwd and regular(exe,67108864)==before and sha(exe)=='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb')
  rows.append('T356_ROW\t'+str(pid)+'\t5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb\t'+cwd+'\t'+configsha+'\t'+mode)
 signal.alarm(0)
 sys.stdout.write('T356_RESULT\n'+'\n'.join(rows)+'\n')
except:
 signal.alarm(0)
 sys.stdout.write('T356_RESULT\nT356_FAIL\t'+stage+'\n')
'''


def build_guest():
    return inspect.getsource(parse_mode) + '\n' + GUEST_BODY

def remote_main(p):
    """T338 owned-console/short-command template; only parsed whitelist lines escape."""
    import json
    import re
    import shlex
    import socket
    import time
    s = None
    received = 0
    state = dict(stage='connect', console_logged_in=False, console_logged_out=False,
                 read_dispatched=False)
    shell = r'\[root@[^\r\n]+# '
    at_shell = False

    class Refused(Exception):
        pass

    def checkpoint():
        pass

    def read_until(pattern, timeout=8):
        nonlocal received
        end, data = time.monotonic() + timeout, b''
        while time.monotonic() < end:
            try:
                chunk = s.recv(16384)
                if not chunk:
                    raise Refused('console_closed')
                received += len(chunk)
                if received > 262144:
                    raise Refused('console_limit')
                data += chunk
            except socket.timeout:
                continue
            text = data.decode('ascii')
            if re.search(pattern, text):
                return text
        raise Refused('console_timeout')

    def send(value):
        s.sendall((value + '\n').encode())

    def command(value):
        nonlocal at_shell
        if len((value + '\n').encode()) > 192:
            raise Refused('internal')
        at_shell = False
        send(value)

    def confirmed(value, pattern, timeout=8):
        nonlocal at_shell
        command(value)
        result = read_until(pattern + shell + r'\Z', timeout)
        at_shell = True
        return result

    reply = {}
    try:
        checkpoint()
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(.3)
        s.connect('/Users/jun/lrmm-1707/console.sock')
        state['stage'] = 'initial_prompt'; checkpoint()
        send('')
        initial = read_until(r'(?:login: |' + shell + r')\Z')
        if re.search(shell, initial):
            raise Refused('existing_console_refused')
        state['stage'] = 'password_prompt'; checkpoint()
        send(p['system_user']); read_until(r'Password: \Z')
        state['stage'] = 'login'; checkpoint()
        send(p['system_password']); read_until(shell + r'\Z')
        state['console_logged_in'] = True; at_shell = True
        state['stage'] = 'capabilities'; checkpoint()
        for dependency in ('python', 'sha256sum'):
            cap = confirmed('command -v ' + dependency + " >/dev/null; LRMM_S=$?; printf '\\nT356_CAP:%s\\n' \"$LRMM_S\"",
                            r'(?m)^T356_CAP:[0-9]+\r?\n')
            if not re.search(r'(?m)^T356_CAP:0\r?$', cap):
                raise Refused('guest_capability_missing')
        state['stage'] = 'setup'; checkpoint()
        encoded = repr(GUEST)
        if not encoded.isascii() or '\n' in encoded or '\r' in encoded:
            raise Refused('internal')
        deadline, offset, index = time.monotonic() + 25, 0, 0
        while offset < len(encoded):
            count = min(48, len(encoded) - offset)
            marker = 'T356_SETUP:' + str(index)
            prefix = 'LRMM_P=' + ('"$LRMM_P"' if offset else '')
            while count:
                cmd = prefix + shlex.quote(encoded[offset:offset + count]) + " && printf '\\n" + marker + "\\n'"
                if len((cmd + '\n').encode()) <= 192:
                    break
                count -= 1
            if count == 0 or deadline <= time.monotonic():
                raise Refused('console_timeout')
            confirmed(cmd, r'(?m)^' + re.escape(marker) + r'\r?\n', deadline - time.monotonic())
            offset += count; index += 1
        state['stage'] = 'read'
        confirmed("printf '\\nT356_BEGIN\\n'", r'(?m)^T356_BEGIN\r?\n')
        state['read_dispatched'] = True; checkpoint()
        output = confirmed("python -S -c 'import sys; exec(eval(sys.argv[1],{\"__builtins__\":{}},{}))' \"$LRMM_P\"; LRMM_S=$?; unset LRMM_P; printf '\\nT356_DONE:%s\\n' \"$LRMM_S\"",
                           r'(?m)^T356_DONE:[0-9]+\r?\n', 20)
        state['stage'] = 'result'; checkpoint()
        match = re.findall(r'(?m)^T356_RESULT\r?\n([\s\S]*?)\r?\nT356_DONE:([0-9]+)\r?$', output)
        if len(match) != 1 or match[0][1] != '0':
            raise Refused('invalid_read_reply')
        lines = match[0][0].replace('\r\n', '\n').splitlines()
        if len(lines) not in (1, 2) or any(re.fullmatch(r'T356_(?:ROW|FAIL)\t[A-Za-z0-9_./\t-]+', line) is None for line in lines):
            raise Refused('invalid_read_reply')
        reply['records'] = lines
    except Refused as error:
        reply['error'] = error.args[0]
        reply['failure_stage'] = state['stage']
    except Exception:
        reply['error'] = 'transport_or_internal'
        reply['failure_stage'] = state['stage']
    finally:
        # Exit only an owned, positively confirmed shell. Never blind recovery.
        if s is not None and state['console_logged_in'] and at_shell:
            try:
                state['stage'] = 'logout'; checkpoint()
                send('exit'); at_shell = False
                read_until(r'login: \Z')
                state['console_logged_out'] = True
            except Exception:
                reply['error'] = 'logout_unconfirmed'
                reply.setdefault('failure_stage', 'logout')
        if s is not None:
            s.close()
        p.clear()
    reply.update(state, kind='final', received_bytes=received)
    print(json.dumps(reply), flush=True)


def unique_pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'Duplicate JSON key')
        value[key] = item
    return value


def parse_records(lines):
    require(type(lines) is list and len(lines) == 2, 'Incomplete locale observation')
    rows = []
    for pid, line in zip(ZONE_PIDS, lines):
        require(type(line) is str, 'Record type')
        match = re.fullmatch(r'T356_ROW\t(4894|4895)\t([0-9a-f]{64})\t(/root/mm2/server/[A-Za-z0-9_./-]{1,238})\t([0-9a-f]{64})\t(korea|china|japan|unknown)', line)
        require(match is not None, 'Record shape')
        found_pid, image, cwd, config, mode = match.groups()
        require(int(found_pid) == pid and image == ZONE_SHA and '..' not in cwd.split('/'), 'Image or cwd identity')
        delta = {'korea': 15, 'china': 5, 'japan': 5, 'unknown': None}[mode]
        rows.append(dict(pid=pid, image_sha256=image, cwd=cwd, config_sha256=config,
                         locale_mode=mode, rule_level_delta=delta,
                         rule_scope='T355 explicit disk enum; not loaded global or summon outcome'))
    return rows


def run_console(credentials):
    payload = {key: credentials.get(key) for key in ('system_user', 'system_password')}
    require(all(type(v) is str and 0 < len(v) <= 256 and not any(c in v for c in '\r\n\0')
                for v in payload.values()), 'Credential shape')
    try:
        script = 'GUEST=' + repr(build_guest()) + '\n' + inspect.getsource(remote_main) + '\nremote_main(' + repr(payload) + ')\n'
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-B', '-S', '-'],
                                 input=script, text=True, capture_output=True, timeout=75)
        require(process.returncode == 0 and len(process.stdout) <= 32768, 'Console transport')
        value = json.loads(process.stdout, object_pairs_hook=unique_pairs)
        require(type(value) is dict, 'Console reply')
        # Never include unknown fields or exception strings in a local report.
        clean = {key: value.get(key) is True for key in ('console_logged_in', 'console_logged_out', 'read_dispatched')}
        stages = {'connect','initial_prompt','password_prompt','login','capabilities','setup','read','result','logout'}
        if value.get('failure_stage') in stages:
            clean['console_failure_stage'] = value['failure_stage']
        if 'error' not in value and all(clean.get(key) is True for key in ('console_logged_in','console_logged_out','read_dispatched')):
            try:
                clean['observations'] = parse_records(value.get('records'))
            except ValueError:
                lines = value.get('records')
                allowed = {'limits','image','cwd','configuration','identity_after'}
                if type(lines) is list and len(lines) == 1 and type(lines[0]) is str:
                    parts = lines[0].split('\t')
                    if len(parts) == 2 and parts[0] == 'T356_FAIL' and parts[1] in allowed:
                        clean['guest_failure_stage'] = parts[1]
        return clean
    finally:
        payload.clear()


def expected_offline():
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                world=None, epoch=34, retry=0, transport={'last_close': None})


def validate_offline(value):
    require(type(value) is dict and value.get('mode') == 'standalone' and value.get('phase') == 'offline'
            and value.get('connected') is False and value.get('ready') is False
            and 'world' in value and value['world'] is None
            and type(value.get('epoch')) is int and value['epoch'] == 34
            and type(value.get('retry')) is int and value['retry'] == 0
            and type(value.get('transport')) is dict and 'last_close' in value['transport']
            and value['transport']['last_close'] is None, 'Expected fresh offline identity')
    return expected_offline()


def offline_state():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), prior.NoRedirect())
    request = urllib.request.Request(prior.STATE_URL, method='GET')
    with opener.open(request, timeout=5) as response:
        require(response.status == 200 and response.geturl() == prior.STATE_URL, 'State response')
        raw = response.read(4 * 1024 * 1024 + 1)
    require(len(raw) <= 4 * 1024 * 1024, 'State bound')
    return validate_offline(json.loads(raw, object_pairs_hook=unique_pairs))


def source_fingerprints():
    names = ('tools/check_summon_locale.py', 'tests/unit/test_summon_locale_driver.py',
             'docs/tasks/T356-summon-locale-read.md', 'docs/tasks/T355-summon-level-prerequisite.md',
             'tools/check_created_character_save.py', 'tools/check_inventory_save.py',
             'tools/check_creation_slot.py', 'tools/run_revive_math_probe.py',
             'tools/check_pet_revive_deployment.py')
    return {name: prior.sha(prior.no_symlink(ROOT / name).read_bytes()) for name in names}


def run(result, args, sources):
    def sample(label):
        require(source_fingerprints() == sources, 'Source drift')
        value = validate_offline(offline_state())
        require(source_fingerprints() == sources, 'Source drift')
        result[label] = value
    sample('offline_before')
    credentials = {}
    try:
        credentials = prior.load_credentials(args.setup_doc)
        require(source_fingerprints() == sources, 'Source drift')
        metadata = run_console(credentials)
    finally:
        credentials.clear()
        sample('offline_after')
    require(type(metadata) is dict, 'Console metadata')
    for key in ('console_logged_in','console_logged_out','read_dispatched'):
        result[key] = metadata.get(key) is True
    if metadata.get('console_failure_stage') in {'connect','initial_prompt','password_prompt','login','capabilities','setup','read','result','logout'}:
        result['console_failure_stage'] = metadata['console_failure_stage']
    if metadata.get('guest_failure_stage') in {'limits','image','cwd','configuration','identity_after'}:
        result['guest_failure_stage'] = metadata['guest_failure_stage']
    require(all(result[key] for key in ('console_logged_in','console_logged_out','read_dispatched'))
            and 'observations' in metadata, 'Read or logout unconfirmed')
    result.update(status='configuration_observed', observations=metadata['observations'], source_sha256_end=sources)


def main(argv=None):
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        options = [v.split('=',1)[0] for v in argv if v.startswith('--')]
        require(len(options) == len(set(options)), 'Repeated options')
        ap = prior.SafeParser(description=__doc__, allow_abbrev=False)
        for name in ('print-source-digest','exclusive-root-lease','read-only'):
            ap.add_argument('--'+name, action='store_true')
        ap.add_argument('--gateway-pid', type=int)
        for name in ('loaded-source-commit','source-commit','source-digest'):
            ap.add_argument('--'+name)
        for name in ('setup-doc','output'):
            ap.add_argument('--'+name,type=Path)
        args = ap.parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k,v in vars(args).items() if k != 'print_source_digest'), 'Mixed digest')
            print(prior.source_digest(source_fingerprints())); return 0
        require(args.exclusive_root_lease and args.read_only and args.gateway_pid == GATEWAY_PID
                and args.loaded_source_commit == LOADED_COMMIT and args.setup_doc and args.output
                and re.fullmatch('[0-9a-f]{7,40}',args.source_commit or '')
                and re.fullmatch('[0-9a-f]{64}',args.source_digest or ''), 'Root execution attestations')
        output = prior.validate_output(args.output); prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed source digest')
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed'))); return 1
    result = dict(tool='T356',status='running',read_only=True,game_actions=False,database_access=False,
                  process_memory_read=False,guest_files_written=False,loaded_global_verified=False,
                  root_lease_attested=True,lock_acquired=False,gateway_pid_attested=GATEWAY_PID,
                  gateway_loaded_commit_attested=LOADED_COMMIT,tool_disk_commit_attested=args.source_commit,
                  source_digest=args.source_digest,source_sha256_start=sources,
                  guest_script_sha256=prior.sha(build_guest().encode('ascii')),
                  maximum_console_logins=1,max_config_bytes=MAX_CONFIG_BYTES,
                  console_logged_in=None,console_logged_out=None,read_dispatched=None,
                  scope='Fixed historical PIDs 4894/4895; image SHA before cwd; regular cwd/zs.cfg only; unique explicit LOCALE_MODE enum',
                  limitations=['Disk configuration is not loaded process global, map routing or successful summon.',
                   'Missing LOCALE_MODE yields unknown; no native default is inferred. Missing cfg or ambiguity fails.',
                   'PID, source commit and root lease are attestations, not an exclusion lock.',
                   'Sequential reads and offline samples are not atomic; no retries or recovery.',
                   'Only allowlisted /root/mm2/server cwd paths are returned; no raw configuration or other keys.',
                   'Console loss may leave logout unknown; no blind exit or automatic replay.'],
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with prior.total_deadline():run(result,args,sources)
    except Exception:
        result.update(status='failed',error='inspection_failed')
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        prior.validate_output(output); output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('x') as stream:stream.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    except Exception:
        print(json.dumps(dict(status='failed',error='output_failed'))); return 1
    print(json.dumps({k:result.get(k) for k in ('status','console_logged_out')}))
    return 0 if result['status'] == 'configuration_observed' else 1


if __name__ == '__main__':raise SystemExit(main())
