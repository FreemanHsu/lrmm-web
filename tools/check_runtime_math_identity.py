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
ZONE_CWDS = ('/root/mm2/server/zones-a', '/root/mm2/server/zones-b')
ZONE_SHA = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
MAX_BYTES = 2 * 1024 * 1024
# Python 2.4 builtin-only guest program: -S prevents site imports/pyc writes.
# Only exact executable candidates may have their cwd symlink read. The two
# fixed cwd roles may share one whitelisted exe. No cmdline, environ, config,
# arbitrary directory traversal or dlopen; mapped library checks remain strict.
GUEST = r'''
import sys
sys.stdout.write('T264_RESULT\n')
sys.stdout.write('T264_VERSION\t%d\t%d\t%d\n' % sys.version_info[:3])
if 'posix' not in sys.builtin_module_names:
 sys.stdout.write('T264_GAP:posix_builtin\n');sys.exit(1)
import posix as os
if not hasattr(os,'popen'):
 sys.stdout.write('T264_GAP:posix_popen\n');sys.exit(1)
class Rejected(Exception):pass
stage='discovery';active_check='process_discovery';ordinal=-1;lib='none'
def mark(check):
 global active_check
 active_check=check
def need(ok,check):
 if not ok:raise Rejected(check)
def ordinal_for(cwd):
 if cwd==cwds[0]:return 0
 if cwd==cwds[1]:return 1
 return -1
def exception_kind(error):
 for cls,label in ((AssertionError,'AssertionError'),(AttributeError,'AttributeError'),(NameError,'NameError'),(TypeError,'TypeError'),(OSError,'OSError'),(IOError,'IOError'),(ValueError,'ValueError')):
  if isinstance(error,cls):return label
 return 'other'
def read(path,limit):
 f=open(path,'rb')
 try:data=f.read(limit+1)
 finally:f.close()
 need(len(data)<=limit,'read_bound')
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
 mark('process_identity')
 target=os.readlink(base+'/exe')
 need(target in paths,'process_identity')
 cwd=os.readlink(base+'/cwd')
 need(cwd in cwds,'process_identity')
 mark('process_identity')
 data=text(read(base+'/stat',8192))
 end=data.rfind(')')
 need(end>0 and data[:data.find('(')].strip()==pid,'process_identity')
 fields=data[end+2:].split()
 need(len(fields)>=20 and digits(fields[19]),'process_identity')
 return (target,fields[19],cwd)
def stamp(s):
 return (s.st_dev,s.st_ino,s.st_size,s.st_mtime,s.st_ctime)
def fingerprint(path,kind):
 mark('file_stat')
 before=os.stat(path)
 need(before.st_mode & 61440 == 32768 and 52<=before.st_size<=67108864,'file_stat')
 mark('elf_header')
 f=open(path,'rb')
 try:
  need(stamp(os.fstat(f.fileno()))==stamp(before),'file_stat')
  header=f.read(52)
 finally:f.close()
 values=[ord(c) for c in header]
 head=''.join(['%02x' % c for c in values])
 need(head[:14]=='7f454c46010101','elf_header')
 need(values[16:24]==[kind,0,3,0,1,0,0,0] and values[40:42]==[52,0],'elf_header')
 need(safe(path),'sha256')
 mark('sha256')
 stream=os.popen('sha256sum '+path+' 2>/dev/null','r')
 out=stream.read(2049)
 status=stream.close()
 need(status is None and len(out)<=2048 and len(out)>=64,'sha256')
 need(hexnum(out[:64]) and out[64:]=='  '+path+'\n','sha256')
 mark('file_stat')
 need(stamp(os.stat(path))==stamp(before),'file_stat')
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
 global lib
 lib='none'
 mark('maps_parse')
 data=text(read('/proc/'+pid+'/maps',1048576))
 found={}
 for line in data.splitlines():
  lib='none'
  fields=line.split(None,5)
  need(len(fields)>=5,'maps_parse')
  if len(fields)!=6:continue
  path=fields[5]
  candidate=path
  if candidate.endswith(' (deleted)'):candidate=candidate[:-10]
  kind=library_kind(candidate.rsplit('/',1)[-1])
  if kind is None:continue
  lib=kind
  need(candidate==path and safe(path),'maps_parse')
  addr=fields[0].split('-');perm=fields[1]
  need(len(addr)==2 and hexnum(addr[0]) and hexnum(addr[1]) and int(addr[0],16)<int(addr[1],16),'maps_parse')
  need(len(perm)==4 and perm[0] in 'r-' and perm[1] in 'w-' and perm[2] in 'x-' and perm[3] in 'ps','maps_parse')
  need(hexnum(fields[2]),'maps_parse')
  dev=fields[3].split(':')
  need(len(dev)==2 and hexnum(dev[0]) and hexnum(dev[1]) and digits(fields[4]),'maps_parse')
  inode=int(fields[4]);major=int(dev[0],16);minor=int(dev[1],16)
  mark('maps_device_inode')
  st=os.stat(path)
  need(inode>0 and (os.major(st.st_dev),os.minor(st.st_dev),st.st_ino)==(major,minor,inode),'maps_device_inode')
  if kind not in found:found[kind]=(path,[])
  need(found[kind][0]==path,'library_cardinality')
  found[kind][1].append(tuple(fields[:5]))
 lib='none'
 need(sorted(found.keys())==['libgcc_s','libm'],'library_cardinality')
 return found
paths=('/root/mm2/server/zs1/ZoneServer','/root/mm2/server/zs2/ZoneServer')
cwds=('/root/mm2/server/zones-a','/root/mm2/server/zones-b')
expected='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
try:
 entries=os.listdir('/proc');need(len(entries)<=8192,'process_discovery')
 pids=[p for p in entries if digits(p) and not p.startswith('0')]
 need(len(pids)<=4096,'process_discovery')
 targets={}
 for pid in pids:
  stage='discovery';ordinal=-1;lib='none'
  mark('process_identity')
  try:exe=os.readlink('/proc/'+pid+'/exe')
  except OSError:continue
  need(exe not in [p+' (deleted)' for p in paths],'process_discovery')
  if exe not in paths:continue
  cwd=os.readlink('/proc/'+pid+'/cwd')
  need(cwd in cwds,'process_discovery')
  ordinal=ordinal_for(cwd)
  need(cwd not in targets,'process_discovery')
  stage='exe_initial'
  ident=identity(pid)
  need(ident[0]==exe and ident[2]==cwd,'process_identity')
  image=fingerprint('/proc/'+pid+'/exe',2)
  need(image[1]==expected and identity(pid)==ident,'exe_hash')
  targets[cwd]=(pid,ident,image)
 stage='discovery';ordinal=-1;lib='none'
 need(sorted(targets.keys())==sorted(cwds),'process_discovery')
 before={};libraries={}
 for cwd in cwds:
  ordinal=ordinal_for(cwd);lib='none';stage='maps_initial'
  pid,ident,image=targets[cwd]
  need(identity(pid)==ident,'stability')
  maps=mappings(pid);before[pid]=maps
  libs={}
  for kind in ['libm','libgcc_s']:
   stage='library_initial';lib=kind
   libs[kind]=fingerprint(maps[kind][0],3)
  libraries[pid]=libs
 # All first observations finish before any final observations begin.
 for cwd in cwds:
  ordinal=ordinal_for(cwd);lib='none';stage='exe_final'
  pid,ident,image=targets[cwd]
  need(identity(pid)==ident and fingerprint('/proc/'+pid+'/exe',2)==image,'stability')
  stage='maps_final';lib='none'
  need(mappings(pid)==before[pid],'stability')
  for kind in ['libm','libgcc_s']:
   stage='library_final';lib=kind
   need(fingerprint(before[pid][kind][0],3)==libraries[pid][kind],'stability')
  stage='maps_final';lib='none'
  need(mappings(pid)==before[pid] and identity(pid)==ident,'stability')
 stage='publication';lib='none';ordinal=-1
 mark('publication')
 rows=[]
 for cwd in cwds:
  pid,ident,image=targets[cwd]
  rows.append('T264_PROCESS\t%s\t%s\t%s\t%s\t%s' % (pid,ident[0],ident[1],image[1],cwd))
  for kind in ['libm','libgcc_s']:
   entry=libraries[pid][kind]
   rows.append('T264_LIBRARY\t%s\t%s\t%s\t%s\t%s\t%s' % (pid,kind,before[pid][kind][0],entry[0],entry[1],entry[2]))
 sys.stdout.write('\n'.join(rows)+'\nT264_IDENTITY_STABLE\n')
except Rejected:
 check=sys.exc_info()[1].args[0]
 sys.stdout.write('T264_FAILURE\t%s\t%s\t%s\t%s\tnone\n' % (stage,check,ordinal,lib));sys.exit(1)
except Exception:
 kind=exception_kind(sys.exc_info()[1])
 sys.stdout.write('T264_FAILURE\t%s\t%s\t%s\t%s\t%s\n' % (stage,active_check,ordinal,lib,kind));sys.exit(1)
'''


GUEST_STAGES = {'discovery', 'exe_initial', 'maps_initial', 'library_initial',
                'exe_final', 'maps_final', 'library_final', 'publication'}
GUEST_CHECKS = {
    'process_discovery', 'process_identity', 'exe_hash', 'read_bound', 'file_stat', 'elf_header',
    'sha256', 'maps_parse', 'maps_device_inode', 'library_cardinality', 'stability', 'publication'}

GUEST_EXCEPTION_KINDS = {'none', 'AssertionError', 'AttributeError', 'NameError', 'TypeError',
                         'OSError', 'IOError', 'ValueError', 'other'}


def checked_guest_version(value):
    if (type(value) is not list or len(value) != 3
            or not all(type(n) is int and 0 <= n <= 255 for n in value)):
        raise ValueError('Guest version shape')
    return list(value)


def checked_guest_diagnostic(value):
    if type(value) is not dict or set(value) != {'stage', 'check', 'target_ordinal', 'library_kind', 'exception_kind'}:
        raise ValueError('Guest diagnostic shape')
    if (type(value['stage']) is not str or value['stage'] not in GUEST_STAGES
            or type(value['check']) is not str or value['check'] not in GUEST_CHECKS
            or type(value['target_ordinal']) is not int or value['target_ordinal'] not in (-1, 0, 1)
            or type(value['library_kind']) is not str or value['library_kind'] not in ('none', 'libm', 'libgcc_s')
            or type(value['exception_kind']) is not str or value['exception_kind'] not in GUEST_EXCEPTION_KINDS):
        raise ValueError('Guest diagnostic enum')
    return dict(value)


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
    guest_diagnostic = None
    guest_version = None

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
        version_line, separator, body = body.replace('\r\n', '\n').partition('\n')
        version = re.fullmatch(r'T264_VERSION\t([0-9]{1,3})\t([0-9]{1,3})\t([0-9]{1,3})', version_line)
        if not separator or version is None:
            raise Refused('invalid_probe_reply')
        try:
            guest_version = checked_guest_version([int(n) for n in version.groups()])
        except ValueError:
            raise Refused('invalid_probe_reply')
        if body.strip() == 'T264_GAP:posix_builtin':
            raise Refused('guest_posix_builtin_missing')
        if body.strip() == 'T264_GAP:posix_popen':
            raise Refused('guest_posix_popen_missing')
        if code != '0':
            failure = re.fullmatch(r'T264_FAILURE\t([a-z_]+)\t([a-z0-9_]+)\t(-1|0|1)\t(none|libm|libgcc_s)\t([A-Za-z]+)\r?\n?', body)
            if failure is None:
                raise Refused('invalid_probe_reply')
            try:
                guest_diagnostic = checked_guest_diagnostic(dict(stage=failure[1], check=failure[2],
                    target_ordinal=int(failure[3]), library_kind=failure[4], exception_kind=failure[5]))
            except ValueError:
                raise Refused('invalid_probe_reply')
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
        if error.args[0] == 'identity_rejected' and guest_diagnostic is not None:
            reply['guest_diagnostic'] = guest_diagnostic
    except Exception:
        reply = {'error': 'transport_or_internal'}
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:
                pass
        p.clear()
    if guest_version is not None:
        reply['guest_python_version'] = guest_version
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
    require(type(reply) is dict and set(reply) in (keys | {'records', 'guest_python_version'}, keys | {'error'},
            keys | {'error', 'guest_python_version'}, keys | {'error', 'guest_diagnostic', 'guest_python_version'}), 'Reply shape')
    require(reply['read_only'] is True and reply['failure_stage'] in STAGES, 'Reply stage')
    require(all(type(reply[k]) is bool for k in ('console_logged_in', 'console_logged_out', 'probe_dispatched')), 'Reply flags')
    require(type(reply['received_bytes']) is int and 0 <= reply['received_bytes'] <= MAX_BYTES + 16384, 'Reply bytes')
    require(not reply['console_logged_out'] or reply['console_logged_in'], 'Logout ownership')
    if 'guest_python_version' in reply:
        require(reply['console_logged_out'] and reply['probe_dispatched'] and reply['failure_stage'] == 'result', 'Version context')
        checked_guest_version(reply['guest_python_version'])
    if 'error' in reply:
        require(type(reply['error']) is str and reply['error'] in ERRORS, 'Reply error')
        if 'guest_diagnostic' in reply:
            require(reply['error'] == 'identity_rejected' and reply['console_logged_out']
                    and reply['probe_dispatched'] and reply['failure_stage'] == 'result', 'Diagnostic context')
            checked_guest_diagnostic(reply['guest_diagnostic'])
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
        script = ('GUEST=' + repr(GUEST) + '\nGUEST_STAGES=' + repr(GUEST_STAGES)
                  + '\nGUEST_CHECKS=' + repr(GUEST_CHECKS)
                  + '\nGUEST_EXCEPTION_KINDS=' + repr(GUEST_EXCEPTION_KINDS) + '\n'
                  + pyinspect.getsource(checked_guest_version) + '\n'
                  + pyinspect.getsource(checked_guest_diagnostic) + '\n' + pyinspect.getsource(remote_main)) + '\nremote_main(' + repr(payload) + ')\n'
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
    for i, expected_cwd in enumerate(ZONE_CWDS):
        fields = lines[i * 3].split('\t')
        require(len(fields) == 6 and fields[0] == 'T264_PROCESS' and fields[2] in ZONE_PATHS
                and fields[5] == expected_cwd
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
        processes.append(dict(pid=pid, role=expected_cwd.rsplit('/', 1)[-1], cwd=expected_cwd,
                              exe_path=fields[2], starttime_ticks=fields[3],
                              exe_sha256=ZONE_SHA, libraries=libraries, identity_consistent=True))
    return processes


def positive_epoch(value):
    require(type(value) is str and re.fullmatch(r'[1-9][0-9]{0,9}', value), 'Invalid expected epoch')
    result = int(value)
    require(result < 2 ** 32, 'Invalid expected epoch')
    return result


def expected_offline(offline_epoch, close_epoch):
    require(type(offline_epoch) is int and type(close_epoch) is int
            and 0 < close_epoch < offline_epoch < 2 ** 32
            and close_epoch == offline_epoch - 1, 'Invalid expected epoch pair')
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=offline_epoch, retry=0, transport={'last_close': {
                    'epoch': close_epoch, 'complete': True, 'roles': ['login', 'manager', 'zone']}})


def source_fingerprints():
    names = ('tools/check_runtime_math_identity.py', 'tests/unit/test_runtime_math_identity.py',
             'docs/tasks/T264-runtime-math-identity.md', 'docs/tasks/T271-runtime-zone-binding.md',
             'tools/check_starter_npc_deployment.py', 'docs/tasks/T211-starter-npc-deployment.md',
             'tools/check_created_character_save.py',
             'tools/check_inventory_save.py', 'tools/check_creation_slot.py',
             'docs/tasks/T258-pet-revive-fee.md', 'docs/tasks/T261-reward-console-transport.md',
             'docs/evidence/t211-starter-npc-deployment-01.json')
    return {name: prior.sha(prior.no_symlink(ROOT / name).read_bytes()) for name in names}


def inspect(result, sources, setup_doc, offline_epoch, close_epoch):
    expected = expected_offline(offline_epoch, close_epoch)
    result['offline_identity_root_attested'] = expected
    def sample(label):
        require(source_fingerprints() == sources, 'Source drift')
        state = prior.offline_state()
        require(prior.require_offline(state) == expected, 'Offline changed')
        result[label] = expected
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
        ap.add_argument('--expected-offline-epoch', type=positive_epoch)
        ap.add_argument('--expected-close-epoch', type=positive_epoch)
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
        expected_offline(args.expected_offline_epoch, args.expected_close_epoch)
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
            inspect(result, sources, args.setup_doc, args.expected_offline_epoch, args.expected_close_epoch)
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
