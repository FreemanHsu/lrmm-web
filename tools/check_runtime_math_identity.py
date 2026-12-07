"""T264 root-only, single-console read of bound ZoneServer math library identity.

Import, tests and digest are offline. No SQL, arbitrary guest paths, library
execution/download, process control, game action, retry or existing-shell reuse.
"""
from datetime import datetime, timezone
import inspect as pyinspect
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

import check_created_character_save as prior

ROOT = Path(__file__).resolve().parents[1]
require = prior.require
GATEWAY_PID = 54500
LOADED_COMMIT = '3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a'
ZONE_PATHS = ('/root/mm2/server/zs1/ZoneServer', '/root/mm2/server/zs2/ZoneServer')
ZONE_SHA = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
MAX_BYTES = 2 * 1024 * 1024
# Python 2.4 builtin-only guest program: -S prevents site imports/pyc writes.
# Only the exact two discovered executables and their mapped library files are
# opened. No cmdline, environ, cwd, arbitrary directory traversal or dlopen.
GUEST = r'''
import sys
sys.stdout.write('T264_RESULT\n')
if 'posix' not in sys.builtin_module_names:
 sys.stdout.write('T264_GAP:posix_builtin\n');sys.exit(1)
import posix as os
if not hasattr(os,'popen'):
 sys.stdout.write('T264_GAP:posix_popen\n');sys.exit(1)
class Rejected(Exception):pass
def need(ok):
 if not ok:raise Rejected()
def read(path,limit):
 f=open(path,'rb')
 try:data=f.read(limit+1)
 finally:f.close()
 need(len(data)<=limit)
 return data
def text(data):
 return data
def digits(value):
 return bool(value) and not [c for c in value if c not in '0123456789']
def hexnum(value):
 return bool(value) and not [c for c in value if c not in '0123456789abcdef']
def safe(path):
 return path.startswith('/') and len(path)<=512 and not [c for c in path if c not in '/ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.+-'] and '//' not in path and '/./' not in path and '/../' not in path
def identity(pid):
 base='/proc/'+pid
 target=os.readlink(base+'/exe')
 need(target in paths)
 data=text(read(base+'/stat',8192))
 end=data.rfind(')')
 need(end>0 and data[:data.find('(')].strip()==pid)
 fields=data[end+2:].split()
 need(len(fields)>=20 and digits(fields[19]))
 return (target,fields[19])
def stamp(s):
 return (s.st_dev,s.st_ino,s.st_size,s.st_mtime,s.st_ctime)
def fingerprint(path,kind):
 before=os.stat(path)
 need(before.st_mode & 61440 == 32768 and 52<=before.st_size<=67108864)
 f=open(path,'rb')
 try:
  need(stamp(os.fstat(f.fileno()))==stamp(before))
  header=f.read(52)
 finally:f.close()
 values=[ord(c) for c in header]
 head=''.join(['%02x' % c for c in values])
 need(head[:14]=='7f454c46010101')
 need(values[16:24]==[kind,0,3,0,1,0,0,0] and values[40:42]==[52,0])
 need(safe(path))
 stream=os.popen('sha256sum '+path+' 2>/dev/null','r')
 out=stream.read(2049)
 status=stream.close()
 need(status is None and len(out)<=2048 and len(out)>=64)
 need(hexnum(out[:64]) and out[64:]=='  '+path+'\n')
 need(stamp(os.stat(path))==stamp(before))
 return (before.st_size,out[:64],head,stamp(before))
def library_kind(name):
 if name.startswith('libm-') and name.endswith('.so') and name[5:6] in '0123456789' and len(name)>8:return 'libm'
 if name.startswith('libm.so.') and False not in [digits(p) for p in name[8:].split('.')]:return 'libm'
 if name.startswith('libgcc_s.so.') and False not in [digits(p) for p in name[12:].split('.')]:return 'libgcc_s'
 if name.startswith('libgcc_s-') and '.so.' in name:
  prefix,suffix=name.rsplit('.so.',1)
  if len(prefix)>9 and False not in [digits(p) for p in suffix.split('.')]:return 'libgcc_s'
 return None
def mappings(pid):
 data=text(read('/proc/'+pid+'/maps',1048576))
 found={}
 for line in data.splitlines():
  fields=line.split(None,5)
  need(len(fields)>=5)
  if len(fields)!=6:continue
  path=fields[5]
  candidate=path
  if candidate.endswith(' (deleted)'):candidate=candidate[:-10]
  kind=library_kind(candidate.rsplit('/',1)[-1])
  if kind is None:continue
  need(candidate==path and safe(path))
  addr=fields[0].split('-');perm=fields[1]
  need(len(addr)==2 and hexnum(addr[0]) and hexnum(addr[1]) and int(addr[0],16)<int(addr[1],16))
  need(len(perm)==4 and perm[0] in 'r-' and perm[1] in 'w-' and perm[2] in 'x-' and perm[3] in 'ps')
  need(hexnum(fields[2]))
  dev=fields[3].split(':')
  need(len(dev)==2 and hexnum(dev[0]) and hexnum(dev[1]) and digits(fields[4]))
  inode=int(fields[4]);major=int(dev[0],16);minor=int(dev[1],16)
  st=os.stat(path)
  need(inode>0 and (os.major(st.st_dev),os.minor(st.st_dev),st.st_ino)==(major,minor,inode))
  if kind not in found:found[kind]=(path,[])
  need(found[kind][0]==path)
  found[kind][1].append(tuple(fields[:5]))
 need(sorted(found.keys())==['libgcc_s','libm'])
 return found
paths=('/root/mm2/server/zs1/ZoneServer','/root/mm2/server/zs2/ZoneServer')
expected='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
try:
 entries=os.listdir('/proc');need(len(entries)<=8192)
 pids=[p for p in entries if digits(p) and not p.startswith('0')]
 need(len(pids)<=4096)
 targets={}
 for pid in pids:
  try:exe=os.readlink('/proc/'+pid+'/exe')
  except OSError:continue
  need(exe not in [p+' (deleted)' for p in paths])
  if exe not in paths:continue
  need(exe not in targets)
  ident=identity(pid);image=fingerprint('/proc/'+pid+'/exe',2)
  need(image[1]==expected and identity(pid)==ident)
  targets[exe]=(pid,ident,image)
 need(sorted(targets.keys())==sorted(paths))
 before={};libraries={}
 for path in paths:
  pid,ident,image=targets[path]
  need(identity(pid)==ident)
  maps=mappings(pid);before[pid]=maps
  libs={}
  for kind in ['libm','libgcc_s']:
   libs[kind]=fingerprint(maps[kind][0],3)
  libraries[pid]=libs
 # All first observations finish before any final observations begin.
 for path in paths:
  pid,ident,image=targets[path]
  need(identity(pid)==ident and fingerprint('/proc/'+pid+'/exe',2)==image)
  need(mappings(pid)==before[pid])
  for kind in ['libm','libgcc_s']:
   need(fingerprint(before[pid][kind][0],3)==libraries[pid][kind])
  need(mappings(pid)==before[pid] and identity(pid)==ident)
 rows=[]
 for path in paths:
  pid,ident,image=targets[path]
  rows.append('T264_PROCESS\t%s\t%s\t%s\t%s' % (pid,path,ident[1],image[1]))
  for kind in ['libm','libgcc_s']:
   lib=libraries[pid][kind]
   rows.append('T264_LIBRARY\t%s\t%s\t%s\t%s\t%s\t%s' % (pid,kind,before[pid][kind][0],lib[0],lib[1],lib[2]))
 sys.stdout.write('\n'.join(rows)+'\nT264_IDENTITY_STABLE\n')
except Exception:
 sys.stdout.write('T264_REJECTED\n');sys.exit(1)
'''


def remote_main(p):
    """Runs on mini, not the guest. No raw console bytes leave this adapter."""
    import json
    import re
    import shlex
    import socket
    import time
    s = None
    stage = 'connect'
    received = 0
    logged_in = logged_out = False
    dispatched = False
    shell = r'\[root@[^\r\n]+# '
    reply = {}

    class Refused(Exception):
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
                if received > 2097152:
                    raise Refused('console_limit')
                data += chunk
            except socket.timeout:
                continue
            text = data.decode('ascii', errors='strict')
            if re.search(pattern, text):
                return text
        raise Refused('console_timeout')

    def send(text):
        s.sendall((text + '\n').encode())

    def command(text):
        if len((text + '\n').encode()) > 192:
            raise Refused('internal')
        send(text)

    def confirmed(command_text, marker, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Refused('console_timeout')
        command(command_text)
        return read_until(r'(?m)^' + re.escape(marker) + r'\r?\n' + shell + r'\Z', remaining)

    try:
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(.3)
        s.connect('/Users/jun/lrmm-1707/console.sock')
        stage = 'initial_prompt'
        send('')
        prompt = read_until(r'(?:login: |' + shell + r')\Z')
        if re.search(shell, prompt) or not re.search(r'login: \Z', prompt):
            raise Refused('existing_console_refused')
        stage = 'password_prompt'
        send(p['system_user'])
        read_until(r'Password: \Z')
        stage = 'login'
        send(p['system_password'])
        read_until(shell + r'\Z')
        logged_in = True
        stage = 'capabilities'
        for dependency in ('python', 'sha256sum'):
            command("command -v " + dependency + " >/dev/null; LRMM_S=$?; printf '\\nT264_CAP:%s\\n' \"$LRMM_S\"")
            cap = read_until(r'(?m)^T264_CAP:[0-9]+\r?\n' + shell + r'\Z')
            if not re.search(r'(?m)^T264_CAP:0\r?$', cap):
                stage = 'logout'
                send('exit'); read_until(r'login: \Z'); logged_out = True
                raise Refused('guest_' + dependency + '_missing')
        stage = 'setup'
        encoded = repr(GUEST)  # One ASCII Python string literal; no physical newlines.
        if not encoded.isascii() or '\n' in encoded or '\r' in encoded:
            raise Refused('internal')
        deadline, offset, index = time.monotonic() + 8, 0, 0
        while offset < len(encoded):
            count = min(48, len(encoded) - offset)
            marker = 'T264_SETUP:' + str(index)
            prefix = 'LRMM_P=' + ('"$LRMM_P"' if offset else '')
            while count:
                cmd = prefix + shlex.quote(encoded[offset:offset + count]) + " && printf '\\n" + marker + "\\n'"
                if len((cmd + '\n').encode()) <= 192:
                    break
                count -= 1
            if not count:
                raise Refused('internal')
            confirmed(cmd, marker, deadline)
            offset += count
            index += 1
        stage = 'probe'
        dispatched = True
        confirmed("printf '\\nT264_BEGIN\\n'", 'T264_BEGIN', time.monotonic() + 8)
        command("python -S -c 'import sys; exec(eval(sys.argv[1],{\"__builtins__\":{}},{}))' \"$LRMM_P\"; LRMM_S=$?; unset LRMM_P; printf '\\nT264_DONE:%s\\n' \"$LRMM_S\"")
        output = read_until(r'(?m)^T264_DONE:[0-9]+\r?\n' + shell + r'\Z', 15)
        stage = 'logout'
        send('exit'); read_until(r'login: \Z'); logged_out = True
        stage = 'result'
        match = re.findall(r'(?m)^T264_RESULT\r?\n([\s\S]*?)\r?\nT264_DONE:([0-9]+)\r?$', output)
        if len(match) != 1:
            raise Refused('invalid_probe_reply')
        body, code = match[0]
        if body.strip() == 'T264_GAP:posix_builtin':
            raise Refused('guest_posix_builtin_missing')
        if body.strip() == 'T264_GAP:posix_popen':
            raise Refused('guest_posix_popen_missing')
        if code != '0':
            raise Refused('identity_rejected')
        # Host parser revalidates every byte; only these bounded lines may leave.
        lines = body.replace('\r\n', '\n').splitlines()
        if len(lines) != 7 or lines[-1] != 'T264_IDENTITY_STABLE':
            raise Refused('invalid_probe_reply')
        if any(re.fullmatch(r'T264_(?:PROCESS|LIBRARY)\t[A-Za-z0-9_./+\-\t]+', line) is None for line in lines[:-1]):
            raise Refused('invalid_probe_reply')
        reply['records'] = lines
    except Refused as error:
        reply = {'error': error.args[0]}
    except Exception:
        reply = {'error': 'transport_or_internal'}
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:
                pass
        p.clear()
    reply.update(read_only=True, console_logged_in=logged_in, console_logged_out=logged_out,
                 failure_stage=stage, probe_dispatched=dispatched, received_bytes=received)
    print(json.dumps(reply))


ERRORS = {'console_closed', 'console_limit', 'console_timeout', 'internal',
          'existing_console_refused', 'guest_python_missing', 'guest_sha256sum_missing',
          'guest_posix_builtin_missing', 'guest_posix_popen_missing', 'invalid_probe_reply', 'identity_rejected',
          'transport_or_internal', 'ssh_failed'}
STAGES = {'connect', 'initial_prompt', 'password_prompt', 'login', 'capabilities',
          'setup', 'probe', 'logout', 'result', 'transport'}


def checked_reply(reply):
    keys = {'read_only', 'console_logged_in', 'console_logged_out', 'failure_stage',
            'probe_dispatched', 'received_bytes'}
    require(type(reply) is dict and set(reply) in (keys | {'records'}, keys | {'error'}), 'Reply shape')
    require(reply['read_only'] is True and reply['failure_stage'] in STAGES, 'Reply stage')
    require(all(type(reply[k]) is bool for k in ('console_logged_in', 'console_logged_out', 'probe_dispatched')), 'Reply flags')
    require(type(reply['received_bytes']) is int and 0 <= reply['received_bytes'] <= MAX_BYTES + 16384, 'Reply bytes')
    require(not reply['console_logged_out'] or reply['console_logged_in'], 'Logout ownership')
    if 'error' in reply:
        require(type(reply['error']) is str and reply['error'] in ERRORS, 'Reply error')
    else:
        require(reply['console_logged_in'] and reply['console_logged_out'] and reply['probe_dispatched'], 'Incomplete read')
        validate_records(reply['records'])
    return reply


def run_console(credentials):
    # Existing loader extracts all credentials in memory; only system auth ever
    # leaves this process. No DB username/password is serialized or transported.
    payload = {key: credentials[key] for key in ('system_user', 'system_password')}
    require(all(type(v) is str and 0 < len(v) <= 256 and not any(c in v for c in '\r\n\0')
                for v in payload.values()), 'Credential shape')
    try:
        script = 'GUEST=' + repr(GUEST) + '\n' + pyinspect.getsource(remote_main) + '\nremote_main(' + repr(payload) + ')\n'
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-B', '-S', '-'],
                                 input=script, text=True, capture_output=True, timeout=50)
        require(process.returncode == 0 and len(process.stdout) <= MAX_BYTES, 'SSH failed')
        return checked_reply(json.loads(process.stdout, object_pairs_hook=unique_pairs))
    except Exception:
        return dict(read_only=True, console_logged_in=False, console_logged_out=False,
                    failure_stage='transport', probe_dispatched=True, received_bytes=0, error='ssh_failed')
    finally:
        payload.clear()


def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'Duplicate key')
        out[key] = value
    return out


def validate_records(lines):
    require(type(lines) is list and len(lines) == 7 and all(type(x) is str for x in lines)
            and lines[-1] == 'T264_IDENTITY_STABLE', 'Records shape')
    processes = []
    seen = set()
    for i, expected_path in enumerate(ZONE_PATHS):
        fields = lines[i * 3].split('\t')
        require(len(fields) == 5 and fields[0] == 'T264_PROCESS' and fields[2] == expected_path
                and fields[4] == ZONE_SHA and re.fullmatch(r'[1-9][0-9]{0,9}', fields[1])
                and re.fullmatch(r'[1-9][0-9]{0,19}', fields[3]), 'Process record')
        pid = int(fields[1])
        require(pid not in seen and pid <= 2 ** 31 - 1, 'Duplicate/invalid PID')
        seen.add(pid)
        libraries = []
        for j, kind in enumerate(('libm', 'libgcc_s')):
            values = lines[i * 3 + j + 1].split('\t')
            require(len(values) == 7 and values[:3] == ['T264_LIBRARY', fields[1], kind], 'Library binding')
            path, size, digest, header = values[3:]
            require(re.fullmatch(r'/[A-Za-z0-9_./+\-]{1,511}', path) and not any(s in path for s in ('//', '/./', '/../')), 'Library path')
            pattern = r'libm(?:-[0-9][A-Za-z0-9._-]*\.so|\.so(?:\.[0-9]+)+)' if kind == 'libm' else r'libgcc_s(?:-[A-Za-z0-9._-]+)?\.so(?:\.[0-9]+)+'
            require(re.fullmatch(pattern, path.rsplit('/', 1)[-1]), 'Library name')
            require(re.fullmatch(r'[0-9]{1,8}', size) and 52 <= int(size) <= 67108864
                    and re.fullmatch(r'[0-9a-f]{64}', digest) and re.fullmatch(r'[0-9a-f]{104}', header), 'Library fingerprint')
            data = bytes.fromhex(header)
            require(data[:7] == b'\x7fELF\x01\x01\x01' and struct.unpack('<HHI', data[16:24]) == (3, 3, 1)
                    and struct.unpack('<H', data[40:42])[0] == 52, 'Library ELF32 x86')
            libraries.append(dict(kind=kind, path=path, size=int(size), sha256=digest, elf_header_hex=header))
        processes.append(dict(pid=pid, exe_path=expected_path, starttime_ticks=fields[3],
                              exe_sha256=ZONE_SHA, libraries=libraries, identity_consistent=True))
    return processes


def expected_offline():
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=6, retry=0, transport={'last_close': {
                    'epoch': 5, 'complete': True, 'roles': ['login', 'manager', 'zone']}})


def source_fingerprints():
    names = ('tools/check_runtime_math_identity.py', 'tests/unit/test_runtime_math_identity.py',
             'docs/tasks/T264-runtime-math-identity.md', 'tools/check_created_character_save.py',
             'tools/check_inventory_save.py', 'tools/check_creation_slot.py',
             'docs/tasks/T258-pet-revive-fee.md', 'docs/tasks/T261-reward-console-transport.md',
             'docs/evidence/t211-starter-npc-deployment-01.json')
    return {name: prior.sha(prior.no_symlink(ROOT / name).read_bytes()) for name in names}


def inspect(result, sources, setup_doc):
    def sample(label):
        require(source_fingerprints() == sources, 'Source drift')
        state = prior.offline_state()
        require(prior.require_offline(state) == expected_offline(), 'Offline changed')
        result[label] = expected_offline()
        require(source_fingerprints() == sources, 'Source drift')
    sample('offline_before')
    credentials = prior.load_credentials(setup_doc)
    try:
        require(source_fingerprints() == sources, 'Source drift')
        try:
            reply = checked_reply(run_console(credentials))
            result.update({k: v for k, v in reply.items() if k != 'records'})
        finally:
            # Failure still gets a final GET; never a second console.
            sample('offline_after')
        require('error' not in reply and reply['console_logged_out'], 'Console failed')
        processes = validate_records(reply['records'])
        require(source_fingerprints() == sources, 'Source drift')
        result.update(status='identity_observed', processes=processes, identity_consistent=True,
                      source_sha256_end=sources)
    finally:
        credentials.clear()


def main(argv=None):
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        options = [v.split('=', 1)[0] for v in argv if v.startswith('--')]
        require(len(options) == len(set(options)), 'Repeated options')
        ap = prior.SafeParser(description=__doc__, allow_abbrev=False)
        for name in ('print-source-digest', 'exclusive-root-lease', 'read-only'):
            ap.add_argument('--' + name, action='store_true')
        ap.add_argument('--gateway-pid', type=int)
        for name in ('loaded-source-commit', 'source-commit', 'source-digest'):
            ap.add_argument('--' + name)
        for name in ('setup-doc', 'output'):
            ap.add_argument('--' + name, type=Path)
        args = ap.parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed mode')
            print(prior.source_digest(source_fingerprints())); return 0
        require(args.exclusive_root_lease and args.read_only and args.gateway_pid == GATEWAY_PID
                and args.loaded_source_commit == LOADED_COMMIT and args.setup_doc and args.output
                and re.fullmatch('[0-9a-f]{40}', args.source_commit or '')
                and re.fullmatch('[0-9a-f]{64}', args.source_digest or ''), 'Opt-ins required')
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Digest mismatch')
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed'))); return 1
    result = dict(tool='T264', status='running', read_only=True, console_logged_out=False,
                  identity_consistent=False, exact_target_fee_verified=False, fpu_state_known=False,
                  library_bytes_archived=False, game_actions=False, maximum_console_logins=1,
                  exclusive_root_lease_attested=True, lock_acquired=False,
                  gateway_pid_attested=GATEWAY_PID, gateway_loaded_commit_attested=LOADED_COMMIT,
                  tool_disk_commit_attested=args.source_commit, source_digest=args.source_digest,
                  source_sha256_start=sources, observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with prior.total_deadline():
            inspect(result, sources, args.setup_doc)
    except Exception:
        result.update(status='failed', error=result.get('error', 'inspection_failed'))
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        prior.validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed'))); return 1
    print(json.dumps({k: result[k] for k in ('status', 'identity_consistent', 'console_logged_out')}))
    return 0 if result['status'] == 'identity_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
