"""Inspect the private console after the exact T190 login-stage timeout.

Root-only, no credentials, SQL, control signals, login or service commands.
One newline asks the root-owned console to redisplay its prompt. Raw bytes stay
inside the remote helper; only a bounded prompt classification is returned.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REMOTE = r'''
import socket,time,re,json
s=socket.socket(socket.AF_UNIX);s.settimeout(.3)
result={'prompt':'unrecognized','console_logged_out':False,'newline_sent':False,'received_bytes':0,'known_notices':[]}
try:
 s.connect('/Users/jun/lrmm-1707/console.sock')
 s.sendall(b'\n');result['newline_sent']=True
 end=time.monotonic()+8;changed=time.monotonic();data=b''
 while time.monotonic()<end:
  try:
   part=s.recv(16384)
   if not part:result['prompt']='closed';break
   result['received_bytes']+=len(part)
   data=(data+part)[-65536:];changed=time.monotonic()
   for notice in ('respawning too fast','disabled for','Login incorrect','Authentication failure'):
    if notice.encode() in data and notice not in result['known_notices']:result['known_notices'].append(notice)
  except socket.timeout:pass
  if time.monotonic()-changed<.3:continue
  for name,pattern in [('login',rb'login:\s*$'),('password',rb'Password:\s*$'),('root_shell',rb'\[root@[^\r\n]+#\s*$')]:
   if re.search(pattern,data):result['prompt']=name;break
  if result['prompt']!='unrecognized':break
 result['console_logged_out']=result['prompt']=='login'
except Exception:result['error']='console_inspection_failed'
finally:s.close()
print(json.dumps(result))
'''


def validate_failure(report):
    return (report.get('tool') == 'T190' and report.get('status') == 'failed'
            and report.get('inspection_stage') == 'console_read'
            and report.get('query_step') == 'hero_count_after'
            and report.get('console_failure_stage') == 'login_or_shell'
            and report.get('exclusive_root_lease_attested') is True
            and report.get('read_only') is True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root-owned-console', action='store_true')
    parser.add_argument('--failed-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    from check_created_character_save import offline_state, validate_evidence, validate_output
    failure = args.failed_report.read_bytes()
    if not args.root_owned_console or not validate_failure(json.loads(failure)):
        raise ValueError('Exact root-owned T190 timeout required')
    output = validate_output(args.output)
    before = offline_state()
    if before != validate_evidence():
        raise ValueError('Offline context differs')
    process = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5',
                              'mini', 'python3', '-'], input=REMOTE, text=True,
                             capture_output=True, timeout=20)
    result = json.loads(process.stdout) if process.returncode == 0 else {'prompt': 'remote_failed'}
    allowed = {'prompt', 'console_logged_out', 'newline_sent', 'error', 'received_bytes', 'known_notices'}
    if not isinstance(result, dict) or not set(result) <= allowed:
        raise ValueError('Unexpected response')
    result.update(tool='T190-console-inspection', failed_report_sha256=hashlib.sha256(failure).hexdigest(),
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  offline_before=before, offline_after=offline_state())
    result['offline_unchanged'] = result['offline_after'] == before
    with output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    return 0 if result.get('console_logged_out') and result['offline_unchanged'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
