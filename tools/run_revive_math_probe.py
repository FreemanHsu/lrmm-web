"""T338 root-only fixed T335 i386 probe; preparation/import/digest are offline.

One owned console, one fixed probe. No service/process inspection, DB or game
actions. Writes only an exclusive guest tmp directory and a new local report.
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
PROFILE_SHA256 = '25f156e637547dd52ad4370bd77f20453ae67287b9fb5313f34dbed9691c21ec'
OUTPUT_SIZE = 64 + 12 * 65536 * 16
CONTROL_WORDS = tuple(0x7f | pc | rc for pc in (0, 0x200, 0x300)
                      for rc in (0, 0x400, 0x800, 0xc00))
MAX_CONSOLE = 2 * 1024 * 1024
MAX_REPLY = 32768
SSH_SECONDS = 135
LIBM = ('/lib/libm-2.5.so', 206372,
        'e56441932057c122b093d6a110a41960bcad19a4c77801c775b8c34f2d576db3')


def profile():
    path = ROOT / 'tests/fixtures/t335-revive-math-probe/profile.json'
    raw = prior.no_symlink(path).read_bytes()
    require(prior.sha(raw) == PROFILE_SHA256, 'Fixed profile differs')
    value = json.loads(raw, object_pairs_hook=unique_pairs)
    return value


# Python 2.4 compatible. Standard resource is imported only in the owned child.
# The manifest is generated from the one hash-pinned T335 profile, never CLI.
GUEST_BODY = r'''
import sys
import posix as os
import time
import struct
class Rejected(Exception):pass
stage='library_before';created=False;child=None;waited=False;cleanup=False
exit_status=None;timed_out=False;success=False;selected=[];digest='none'
check='not_started';exception_kind='none';output_size=-1;header_match=-1
records_checked=0;parse_millis=-1
targets_checked=0;targets_complete=False
def need(ok):
 if not ok:raise Rejected()
def stamp(st):return (st.st_dev,st.st_ino,st.st_size,st.st_mtime,st.st_ctime)
def read(path,limit):
 f=open(path,'rb')
 try:data=f.read(limit+1)
 finally:f.close()
 need(len(data)<=limit)
 return data
def sha(path):
 p=os.popen('sha256sum '+path+' 2>/dev/null','r')
 try:s=p.read(1025)
 finally:status=p.close()
 need(status is None and len(s)==64+2+len(path)+1 and s[64:]=='  '+path+'\n')
 need(not [c for c in s[:64] if c not in '0123456789abcdef'])
 return s[:64]
def libcheck():
 st=os.lstat('/lib/libm-2.5.so')
 need(st.st_mode & 61440 == 32768 and st.st_size==206372)
 need(sha('/lib/libm-2.5.so')==LIBSHA)
 need(stamp(os.lstat('/lib/libm-2.5.so'))==stamp(st))
 return stamp(st)
def trunc(bits):
 if bits==0:return 0
 exponent=((bits>>23)&255)-127
 need(bits<0x80000000 and -126<=exponent<=62)
 if exponent<0:return 0
 mantissa=(bits&0x7fffff)|0x800000
 if exponent<23:return mantissa>>(23-exponent)
 return mantissa<<(exponent-23)
def scan_records(data):
 global check,records_checked,parse_millis
 # Locals avoid Python 2.4 module-scope dictionary lookups for every record.
 unpack=struct.unpack;truncate=trunc;require=need;control_words=CWS
 bases=[];different=[False]*65536;count=0;current='record_unpack'
 started=time.time();elapsed=os.times()[4]
 try:
  for mode in range(12):
   for level in range(65536):
    offset=64+(mode*65536+level)*16
    current='record_unpack'
    cw,actual,bits,integer=unpack('<HHIQ',data[offset:offset+16])
    current='record_order';require(cw==control_words[mode] and actual==level)
    current='record_value';expected=truncate(bits)
    current='record_integer';require(integer==expected)
    if mode==0:bases.append(integer & 0xffffffff)
    elif bases[level]!=(integer & 0xffffffff):different[level]=True
    count+=1
    if level%4096==0:
     current='parse_deadline';require(time.time()-started<20 and os.times()[4]-elapsed<20)
 finally:
  check=current;records_checked=count
  parse_millis=int(max(0,time.time()-started,os.times()[4]-elapsed)*1000)
 return different
try:
 try:
  before=libcheck()
  stage='directory'
  os.umask(63)
  os.mkdir(DIRECTORY,448);created=True
  os.chdir(DIRECTORY)
  stage='build'
  image='\0'*ELFSIZE
  lib=read('/lib/libm-2.5.so',206372)
  need(len(lib)==206372)
  for offset,payload in PARTS:
   if isinstance(payload,tuple):payload=lib[payload[0]:payload[0]+payload[1]]
   else:payload=''.join([chr(int(payload[i:i+2],16)) for i in range(0,len(payload),2)])
   need(0<=offset and offset+len(payload)<=ELFSIZE)
   image=image[:offset]+payload+image[offset+len(payload):]
  need(libcheck()==before)
  fd=os.open('probe',os.O_WRONLY|os.O_CREAT|os.O_EXCL,384)
  try:
   while image:
    count=os.write(fd,image);need(count>0);image=image[count:]
  finally:os.close(fd)
  need(sha(DIRECTORY+'/probe')==ELFSHA)
  os.chmod('probe',448)
  out=os.open('output',os.O_WRONLY|os.O_CREAT|os.O_EXCL,384)
  stage='child'
  started=time.time();elapsed=os.times()[4]
  try:child=os.fork()
  except:
   os.close(out);raise
  if child==0:
   try:import resource
   except Exception:os._exit(125)
   try:
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(20,20))
    resource.setrlimit(resource.RLIMIT_FSIZE,(13631488,13631488))
    os.dup2(out,1);os.dup2(out,2)
    if out>2:os.close(out)
    os.execve(DIRECTORY+'/probe',[DIRECTORY+'/probe'],{'LC_ALL':'C'})
   except Exception:os._exit(126)
  os.close(out)
  while True:
   got,status=os.waitpid(child,1)
   if got==child:waited=True;exit_status=status;break
   if time.time()-started>=30 or os.times()[4]-elapsed>=30:
    timed_out=True;os.kill(child,9)
    got,status=os.waitpid(child,0);waited=True;exit_status=status;break
   time.sleep(.02)
  need(exit_status==0 and not timed_out)
  stage='output'
  check='output_stat';output_size=os.lstat('output').st_size
  check='output_read'
  data=read('output',13631488)
  check='output_size';need(len(data)==OUTPUTSIZE and output_size==OUTPUTSIZE)
  check='output_header';header_match=int(data[:64]==HEADER);need(header_match==1)
  check='output_hash'
  digest=sha(DIRECTORY+'/output')
  # The three currently needed levels do not depend on completing the full scan.
  for mode in range(12):
   for level in (16,35,38):
    offset=64+(mode*65536+level)*16
    check='target_unpack'
    cw,actual,bits,integer=struct.unpack('<HHIQ',data[offset:offset+16])
    check='target_order';need(cw==CWS[mode] and actual==level)
    check='target_value';expected=trunc(bits)
    check='target_integer';need(integer==expected)
    selected.append((cw,level,bits,integer));targets_checked+=1
  check='target_library_after';need(libcheck()==before)
  targets_complete=True
  check='record_setup';different=scan_records(data)
  stage='library_after'
  check='library_after'
  need(libcheck()==before)
  disagreement=sum(different);first=-1;first_values='-'
  if disagreement:
   first=different.index(True)
   values=[]
   for mode in range(12):
    offset=64+(mode*65536+first)*16
    values.append('%08x' % (struct.unpack('<HHIQ',data[offset:offset+16])[3]&0xffffffff))
   first_values=','.join(values)
  success=True;check='complete'
 except:
  exception_kind=sys.exc_info()[0].__name__
  if exception_kind not in ('Rejected','ValueError','TypeError','IOError','OSError','MemoryError','OverflowError','AttributeError','error'):exception_kind='other'
finally:
 if child is not None and child>0 and not waited:
  try:
   # Not reaped yet: PID cannot be reused for an unrelated process.
   os.kill(child,9)
   got,status=os.waitpid(child,0);waited=True;exit_status=status
  except:pass
 if created:
  try:
   os.chdir('/')
   for name in ('probe','output'):
    path=DIRECTORY+'/'+name
    try:os.unlink(path)
    except OSError:
     # Only ENOENT is acceptable, without needing the errno module.
     error=sys.exc_info()[1]
     if error.errno!=2:raise
   os.rmdir(DIRECTORY);cleanup=True
  except:pass
sys.stdout.write('T338_RESULT\n')
if exit_status is None:exit_status=-1
sys.stdout.write('T338_META\t%s\t%d\t%d\t%d\t%d\t%d\t%d\n' % (stage,created,waited,exit_status,timed_out,cleanup,success))
sys.stdout.write('T338_DIAG\t%s\t%s\t%d\t%d\t%d\t%d\t%s\t%d\n' % (check,exception_kind,output_size,header_match,records_checked,parse_millis,digest,targets_checked))
if success and cleanup:
 sys.stdout.write('T338_SUMMARY\t%s\t%d\t%d\n' % (digest,OUTPUTSIZE,12*65536))
 sys.stdout.write('T338_AGREEMENT\t%d\t%d\t%d\t%s\n' % (65536-disagreement,disagreement,first,first_values))
if targets_complete:
 for cw,level,bits,integer in selected:sys.stdout.write('T338_ROW\t%d\t%d\t%08x\t%016x\n' % (cw,level,bits,integer))
sys.stdout.flush()
'''


def build_guest(nonce):
    require(type(nonce) is str and re.fullmatch('[0-9a-f]{32}', nonce), 'Nonce')
    value = profile()
    # Adapt only the fixed builder profile; never an arbitrary input ELF.
    parts = []
    for segment in value['literal_segments']:
        parts.append((segment['offset'], segment['hex']))
    for segment in value['libm_slices']:
        parts.append((segment['offset'], (segment['source_offset'], segment['size'])))
    constants = dict(DIRECTORY='/tmp/lrmm-t338-' + nonce, LIBSHA=LIBM[2],
                     ELFSIZE=value['elf_size'], ELFSHA=value['elf_sha256'],
                     OUTPUTSIZE=OUTPUT_SIZE, CWS=CONTROL_WORDS, PARTS=parts)
    # Latin-1 literal preserves all 64 header bytes on Python 2.4.
    header = bytes.fromhex(value['output_header_hex'])
    require(len(header) == 64, 'Header')
    source = ''.join(k + '=' + repr(v) + '\n' for k, v in constants.items())
    source += 'HEADER=' + ascii(header.decode('latin1')) + '\n'
    return source + GUEST_BODY


def remote_main(p):
    """mini adapter: emits only bounded parsed protocol/checkpoint JSON lines."""
    import json
    import re
    import shlex
    import socket
    import time
    s = None
    received = 0
    state = dict(stage='connect', console_logged_in=False, console_logged_out=False,
                 probe_dispatched=False)
    shell = r'\[root@[^\r\n]+# '
    at_shell = False

    class Refused(Exception):
        pass

    def checkpoint():
        print(json.dumps(dict(kind='checkpoint', **state)), flush=True)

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
            cap = confirmed('command -v ' + dependency + " >/dev/null; LRMM_S=$?; printf '\\nT338_CAP:%s\\n' \"$LRMM_S\"",
                            r'(?m)^T338_CAP:[0-9]+\r?\n')
            if not re.search(r'(?m)^T338_CAP:0\r?$', cap):
                raise Refused('guest_capability_missing')
        state['stage'] = 'setup'; checkpoint()
        encoded = repr(GUEST)
        if not encoded.isascii() or '\n' in encoded or '\r' in encoded:
            raise Refused('internal')
        deadline, offset, index = time.monotonic() + 25, 0, 0
        while offset < len(encoded):
            count = min(48, len(encoded) - offset)
            marker = 'T338_SETUP:' + str(index)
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
        state['stage'] = 'probe'
        confirmed("printf '\\nT338_BEGIN\\n'", r'(?m)^T338_BEGIN\r?\n')
        state['probe_dispatched'] = True; checkpoint()
        output = confirmed("python -S -c 'import sys; exec(eval(sys.argv[1],{\"__builtins__\":{}},{}))' \"$LRMM_P\"; LRMM_S=$?; unset LRMM_P; printf '\\nT338_DONE:%s\\n' \"$LRMM_S\"",
                           r'(?m)^T338_DONE:[0-9]+\r?\n', 80)
        state['stage'] = 'result'; checkpoint()
        match = re.findall(r'(?m)^T338_RESULT\r?\n([\s\S]*?)\r?\nT338_DONE:([0-9]+)\r?$', output)
        if len(match) != 1 or match[0][1] != '0':
            raise Refused('invalid_probe_reply')
        lines = match[0][0].replace('\r\n', '\n').splitlines()
        if len(lines) not in (1, 2, 38, 40) or any(re.fullmatch(r'T338_(?:META|DIAG|SUMMARY|AGREEMENT|ROW)\t[A-Za-z0-9_,\t-]+', line) is None for line in lines):
            raise Refused('invalid_probe_reply')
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
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate key')
        result[key] = value
    return result


def parse_records(lines):
    require(type(lines) is list and len(lines) in (1, 2, 38, 40), 'Record count')
    match = re.fullmatch(r'T338_META\t(library_before|directory|build|child|output|library_after)\t([01])\t([01])\t(-1|[0-9]{1,5})\t([01])\t([01])\t([01])', lines[0])
    require(match is not None, 'Guest metadata')
    stage, created, waited, code, timeout, cleanup, success = match.groups()
    result = dict(guest_stage=stage, guest_directory_created=created == '1',
                  child_reaped=waited == '1', child_wait_status=int(code),
                  child_resource_unavailable=int(code) == (125 << 8),
                  probe_not_executed=True if int(code) in (125 << 8, 126 << 8)
                    else False if int(code) == 0 else None,
                  child_wall_timeout=timeout == '1', guest_cleanup_confirmed=cleanup == '1',
                  guest_probe_complete=success == '1', targets_verified=False, full_domain_verified=False)
    require((waited == '1') == (int(code) >= 0), 'Wait status')
    require(cleanup != '1' or created == '1', 'Cleanup ownership')
    if len(lines) > 1:
        result['output_diagnostic'] = parse_diagnostic(lines[1])
    if success != '1' or cleanup != '1':
        require(len(lines) in (1, 2, 38), 'Failure payload')
        if len(lines) == 38:
            diagnostic = result['output_diagnostic']
            require(code == '0' and waited == '1' and diagnostic['targets_checked'] == 36
                    and diagnostic['observed_size'] == OUTPUT_SIZE and diagnostic['header_match'] is True
                    and diagnostic['observed_sha256'] is not None and diagnostic['check'] in {
                        'record_setup', 'record_unpack', 'record_order', 'record_value',
                        'record_integer', 'parse_deadline', 'library_after', 'complete'}, 'Partial target context')
            result.update(targets=parse_target_rows(lines[2:]), targets_verified=True,
                          selected_records_revalidated_on_host=True, target_libm_before_after_match=True)
        return result
    require(stage == 'library_after' and waited == '1' and code == '0' and timeout == '0'
            and len(lines) == 40, 'Incomplete success')
    match = re.fullmatch(r'T338_SUMMARY\t([0-9a-f]{64})\t12582976\t786432', lines[2])
    require(match is not None, 'Summary')
    diagnostic = result['output_diagnostic']
    require(diagnostic['check'] == 'complete' and diagnostic['exception_kind'] == 'none'
            and diagnostic['observed_size'] == OUTPUT_SIZE and diagnostic['header_match'] is True
            and diagnostic['records_checked'] == 786432 and diagnostic['targets_checked'] == 36
            and diagnostic['parse_millis'] >= 0
            and diagnostic['observed_sha256'] == match[1], 'Success diagnostic')
    agreement = re.fullmatch(r'T338_AGREEMENT\t([0-9]{1,5})\t([0-9]{1,5})\t(-1|[0-9]{1,5})\t(-|[0-9a-f,]+)', lines[3])
    require(agreement is not None, 'Agreement')
    same, different, first = map(int, agreement.groups()[:3])
    values = agreement[4]
    require(same + different == 65536 and same <= 65536 and different <= 65536, 'Agreement cardinality')
    if different == 0:
        require(first == -1 and values == '-', 'Empty disagreement')
        first_values = None
    else:
        require(0 <= first < 65536 and re.fullmatch('[0-9a-f]{8}(?:,[0-9a-f]{8}){11}', values), 'First disagreement')
        first_values = [int(v, 16) for v in values.split(',')]
        require(len(set(first_values)) > 1, 'False disagreement')
    result['base_u32_mode_agreement'] = dict(consistent_levels=same, inconsistent_levels=different,
        first_inconsistent_level=None if first == -1 else first,
        first_base_u32_by_control_word=first_values)
    rows = parse_target_rows(lines[4:])
    result.update(output_sha256=lines[2].split('\t')[1], output_size=OUTPUT_SIZE,
                  records_checked=786432, all_record_structure_checked=True,
                  all_float_to_integer_correspondence_checked=True,
                  output_validation_location='guest', selected_records_revalidated_on_host=True,
                  libm_before_after_match=True, targets=rows, targets_verified=True, full_domain_verified=True)
    return result


def parse_target_rows(lines):
    require(len(lines) == 36, 'Target cardinality')
    rows = []
    for line, (cw, level) in zip(lines, ((cw, level) for cw in CONTROL_WORDS for level in (16, 35, 38))):
        match = re.fullmatch(r'T338_ROW\t([0-9]{1,4})\t(16|35|38)\t([0-9a-f]{8})\t([0-9a-f]{16})', line)
        require(match is not None and tuple(map(int, match.groups()[:2])) == (cw, level), 'Target row order')
        bits, integer = (int(x, 16) for x in match.groups()[2:])
        exponent = ((bits >> 23) & 255) - 127
        require(bits == 0 or (bits < 0x80000000 and -126 <= exponent <= 62), 'Finite nonnegative int64 output')
        mantissa = (bits & 0x7fffff) | 0x800000
        expected = 0 if exponent < 0 else mantissa >> (23-exponent) if exponent < 23 else mantissa << (exponent-23)
        require(integer == expected, 'FISTP correspondence')
        rows.append(dict(control_word=cw, level=level, powf_f32_bits=f'{bits:08x}',
                         server_fistp_u64_bits=f'{integer:016x}', base_integer=integer))
    return rows


def parse_diagnostic(line):
    fields = line.split('\t')
    checks = {'not_started', 'output_stat', 'output_read', 'output_size', 'output_header',
              'output_hash', 'record_setup', 'record_unpack', 'record_order', 'record_value',
              'record_integer', 'parse_deadline', 'library_after', 'complete',
              'target_unpack', 'target_order', 'target_value', 'target_integer', 'target_library_after'}
    exceptions = {'none', 'Rejected', 'ValueError', 'TypeError', 'IOError', 'OSError',
                  'MemoryError', 'OverflowError', 'AttributeError', 'error', 'other'}
    require(len(fields) == 9 and fields[0] == 'T338_DIAG' and fields[1] in checks
            and fields[2] in exceptions, 'Diagnostic enums')
    require(all(re.fullmatch(r'-1|[0-9]{1,19}', value) for value in fields[3:7]), 'Diagnostic numbers')
    size, header, count, elapsed = map(int, fields[3:7])
    require(-1 <= size < 2**63 and header in (-1, 0, 1) and 0 <= count <= 786432
            and -1 <= elapsed < 2**63, 'Diagnostic ranges')
    require(fields[7] == 'none' or re.fullmatch('[0-9a-f]{64}', fields[7]), 'Diagnostic digest')
    require(re.fullmatch('[0-9]{1,2}', fields[8]) and 0 <= int(fields[8]) <= 36, 'Target progress')
    return dict(check=fields[1], exception_kind=fields[2],
                observed_size=None if size == -1 else size,
                header_match=None if header == -1 else bool(header), records_checked=count,
                parse_millis=elapsed, observed_sha256=None if fields[7] == 'none' else fields[7],
                targets_checked=int(fields[8]))


STAGES = {'connect', 'initial_prompt', 'password_prompt', 'login', 'capabilities',
          'setup', 'probe', 'result', 'logout'}
ERRORS = {'console_closed', 'console_limit', 'console_timeout', 'internal',
          'existing_console_refused', 'guest_capability_missing', 'invalid_probe_reply',
          'transport_or_internal', 'logout_unconfirmed'}


def _parse_transport(raw, complete):
    """Partial SSH output retains checkpoints; unknown never becomes false."""
    require(type(raw) is str and len(raw) <= MAX_REPLY, 'SSH output bound')
    result = dict(stage='transport', console_logged_in=None, console_logged_out=None,
                  probe_dispatched=None, transport_complete=False)
    final = None
    for line in raw.splitlines():
        try:
            value = json.loads(line, object_pairs_hook=unique_pairs)
        except Exception:
            break  # An interrupted last line must not erase prior checkpoints.
        base = {'kind', 'stage', 'console_logged_in', 'console_logged_out', 'probe_dispatched'}
        require(type(value) is dict and value.get('kind') in ('checkpoint', 'final'), 'Transport shape')
        require(value.get('stage') in STAGES and all(type(value.get(k)) is bool
                for k in base - {'kind', 'stage'}), 'Checkpoint shape')
        require(not value['console_logged_out'] or value['console_logged_in'], 'Logout ownership')
        require(final is None, 'Trailing transport data')
        if value['kind'] == 'checkpoint':
            require(set(value) == base, 'Checkpoint keys')
        else:
            require(set(value) <= base | {'received_bytes', 'records', 'error', 'failure_stage'}
                    and type(value.get('received_bytes')) is int
                    and 0 <= value['received_bytes'] <= MAX_CONSOLE + 16384, 'Final keys')
            require('error' not in value or value['error'] in ERRORS, 'Error enum')
            require('failure_stage' not in value or value['failure_stage'] in STAGES, 'Failure stage')
            require('records' not in value or (value['console_logged_in'] and value['probe_dispatched']),
                    'Records require owned dispatch')
            final = value
        result.update({k: value[k] for k in base - {'kind'}})
    if final is not None:
        result.update({k: v for k, v in final.items() if k not in ('kind', 'records')})
        if 'records' in final:
            try:
                result.update(parse_records(final['records']))
            except Exception:
                result['error'] = 'invalid_probe_reply'
    result['transport_complete'] = complete and final is not None
    if not result['transport_complete']:
        # Checkpoint false means "not confirmed yet", not proof no later login.
        for key in ('console_logged_in', 'console_logged_out', 'probe_dispatched'):
            if result[key] is False:
                result[key] = None
        result['error'] = 'ssh_incomplete'
    return result


def parse_transport(raw, complete):
    try:
        return _parse_transport(raw, complete)
    except Exception:
        # A malformed/truncated later reply cannot erase an earlier known login.
        lines = raw[:MAX_REPLY].splitlines() if type(raw) is str else []
        for count in range(len(lines)-1, -1, -1):
            try:
                result = _parse_transport('\n'.join(lines[:count]), False)
                result['error'] = 'invalid_transport_reply'
                return result
            except Exception:
                continue
        return dict(stage='transport', console_logged_in=None, console_logged_out=None,
                    probe_dispatched=None, transport_complete=False, error='invalid_transport_reply')


def run_console(credentials, guest):
    payload = {key: credentials[key] for key in ('system_user', 'system_password')}
    require(all(type(v) is str and 0 < len(v) <= 256 and not any(c in v for c in '\r\n\0')
                for v in payload.values()), 'Credential shape')
    raw, complete = '', False
    try:
        script = 'GUEST=' + repr(guest) + '\n' + inspect.getsource(remote_main) + '\nremote_main(' + repr(payload) + ')\n'
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-B', '-S', '-'],
                                 input=script, text=True, capture_output=True, timeout=SSH_SECONDS)
        raw, complete = process.stdout, process.returncode == 0
    except subprocess.TimeoutExpired as error:
        raw = error.stdout or ''
        if isinstance(raw, bytes):
            raw = raw.decode('ascii', errors='ignore')
    except Exception:
        pass
    finally:
        payload.clear()
    return parse_transport(raw, complete)


def expected_offline(epoch, close, retry):
    require(all(type(n) is int and 0 <= n < 2**32 for n in (epoch, close, retry))
            and close > 0 and epoch == close + 1, 'Explicit offline counters')
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                world=None, epoch=epoch, retry=retry, transport={'last_close': {
                    'epoch': close, 'complete': True, 'roles': ['login', 'manager', 'zone']}})


def offline_state():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), prior.NoRedirect())
    request = urllib.request.Request(prior.STATE_URL, method='GET')
    with opener.open(request, timeout=5) as response:
        require(response.status == 200 and response.geturl() == prior.STATE_URL, 'State response')
        raw = response.read(4 * 1024 * 1024 + 1)
    require(len(raw) <= 4 * 1024 * 1024, 'State bound')
    value = json.loads(raw, object_pairs_hook=unique_pairs)
    require(type(value) is dict and 'world' in value and value['world'] is None, 'Empty world')
    return dict(prior.require_offline(value), world=None)


def source_fingerprints():
    names = ('tools/run_revive_math_probe.py', 'tools/build_revive_math_probe.py',
             'tests/fixtures/t335-revive-math-probe/profile.json',
             'tests/unit/test_revive_math_probe_runner.py', 'docs/tasks/T338-revive-math-probe-runner.md',
             'tools/check_created_character_save.py', 'tools/check_inventory_save.py',
             'tools/check_creation_slot.py', 'tools/check_runtime_math_identity.py',
             'tools/extract_runtime_math_libraries.py')
    return {name: prior.sha(prior.no_symlink(ROOT / name).read_bytes()) for name in names}


def run(result, args, sources, guest):
    expected = expected_offline(args.expected_offline_epoch, args.expected_close_epoch, args.expected_retry)
    def sample(label):
        require(source_fingerprints() == sources, 'Source drift')
        value = offline_state()
        require(value == expected, 'Offline changed')
        result[label] = value
    sample('offline_before')
    credentials = {}
    try:
        credentials = prior.load_credentials(args.setup_doc)
        require(source_fingerprints() == sources, 'Source drift')
        result.update(run_console(credentials, guest))
    finally:
        credentials.clear()
        sample('offline_after')
    require(result.get('transport_complete') and 'error' not in result
            and result.get('console_logged_out') is True and result.get('guest_cleanup_confirmed') is True
            and result.get('guest_probe_complete') is True, 'Probe incomplete')
    result.update(status='probe_observed', source_sha256_end=sources)


def main(argv=None):
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        options = [v.split('=', 1)[0] for v in argv if v.startswith('--')]
        require(len(options) == len(set(options)), 'Repeated options')
        ap = prior.SafeParser(description=__doc__, allow_abbrev=False)
        for name in ('print-source-digest', 'exclusive-root-lease', 'execute-fixed-probe'):
            ap.add_argument('--' + name, action='store_true')
        for name in ('gateway-pid', 'expected-offline-epoch', 'expected-close-epoch', 'expected-retry'):
            ap.add_argument('--' + name, type=int)
        for name in ('loaded-source-commit', 'source-commit', 'source-digest'):
            ap.add_argument('--' + name)
        for name in ('setup-doc', 'output'):
            ap.add_argument('--' + name, type=Path)
        args = ap.parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed mode')
            profile()
            print(prior.source_digest(source_fingerprints())); return 0
        require(args.exclusive_root_lease and args.execute_fixed_probe
                and type(args.gateway_pid) is int and 0 < args.gateway_pid < 2**31
                and args.setup_doc and args.output
                and re.fullmatch('[0-9a-f]{40}', args.loaded_source_commit or '')
                and re.fullmatch('[0-9a-f]{40}', args.source_commit or '')
                and re.fullmatch('[0-9a-f]{64}', args.source_digest or ''), 'Explicit attestations')
        expected_offline(args.expected_offline_epoch, args.expected_close_epoch, args.expected_retry)
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Source digest')
        import secrets
        nonce = secrets.token_hex(16)
        guest = build_guest(nonce)
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed'))); return 1
    result = dict(tool='T338', status='running', game_actions=False, database_access=False,
                  service_process_access=False, maximum_console_logins=1,
                  profile_sha256=PROFILE_SHA256, elf_sha256=profile()['elf_sha256'],
                  guest_directory='/tmp/lrmm-t338-' + nonce,
                  libm_sha256=LIBM[2], control_words=list(CONTROL_WORDS),
                  execution_limits=dict(child_cpu_seconds=20, child_wall_seconds=30,
                    child_file_limit_max_bytes=13631488, parse_wall_seconds=20,
                    console_probe_seconds=80, ssh_seconds=SSH_SECONDS),
                  guest_script_sha256=prior.sha(guest.encode('ascii')), source_digest=args.source_digest,
                  source_sha256_start=sources, gateway_pid_attested=args.gateway_pid,
                  gateway_loaded_commit_attested=args.loaded_source_commit,
                  tool_disk_commit_attested=args.source_commit, exclusive_root_lease_attested=True,
                  console_logged_in=None, console_logged_out=None, guest_cleanup_confirmed=None,
                  runtime_got_observed=False, service_thread_cw_observed=False,
                  wrapper_normal_path_simulated=True, exact_target_fee_verified=False,
                  limitations=[
                    'Owned standalone probe in the fixed console guest; not a ZoneServer thread.',
                    'Original fixed kernel bytes plus adapter f32 store/reload and server FISTP truncation.',
                    'No observation of service GOT/PLT, live code pages, current thread CW or actual fee.',
                    'Mode agreement covers base_u32 only; it does not establish final tax, balance or charge.',
                    'Root lease, gateway PID and loaded commit are explicit attestations, not process evidence.',
                    'Transport loss can leave cleanup/logout unknown; never automatically retry or recover.'
                  ],
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with prior.total_deadline():
            run(result, args, sources, guest)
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
    print(json.dumps({k: result.get(k) for k in ('status', 'console_logged_in', 'console_logged_out', 'guest_cleanup_confirmed')}))
    return 0 if result['status'] == 'probe_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
