"""Release only root's timed-out creation-check private console, no SQL/game I/O.

Requires an explicit root-owned-query attestation and an archived failed T167
schema_read report, or T190's final login-stage failure plus an unsuccessful
read-only prompt inspection. Never prints raw console bytes or reads credentials.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
REMOTE=r'''
import socket,time,re,json
s=socket.socket(socket.AF_UNIX);s.settimeout(.3)
result={'tool':'T167-console-recovery','console_logged_out':False,'own_query_cancel_requested':False}
def prompt(timeout,login_only=False):
 end=time.monotonic()+timeout;data=b'';changed=time.monotonic()
 while time.monotonic()<end:
  try:
   part=s.recv(16384)
   if not part:return 'closed'
   data=(data+part)[-65536:];changed=time.monotonic()
  except socket.timeout:pass
  if time.monotonic()-changed<.25:continue
  if re.search(rb'login:\s*$',data):return 'login'
  if not login_only and re.search(rb'\[root@[^\r\n]+#\s*$',data):return 'root_shell'
 return 'unrecognized'
try:
 s.connect('/Users/jun/lrmm-1707/console.sock')
 # Sole root operation lease: interrupt only the query/line we just submitted.
 s.sendall(b'\x03\n');result['own_query_cancel_requested']=True
 result['prompt_after_cancel']=prompt(8)
 if result['prompt_after_cancel']=='root_shell':
  s.sendall(b'exit\n');result['prompt_after_exit']=prompt(8,True)
  result['console_logged_out']=result['prompt_after_exit']=='login'
 elif result['prompt_after_cancel']=='login':result['console_logged_out']=True
except Exception:
 result['error']='console_recovery_failed'
finally:s.close()
print(json.dumps(result))
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--root-owned-query',action='store_true')
    parser.add_argument('--failed-report',type=Path,required=True)
    parser.add_argument('--inspection-report',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    report=json.loads(args.failed_report.read_text())
    t167 = (report.get('tool')=='T167' and report.get('status')=='failed'
            and report.get('inspection_stage')=='schema_read'
            and report.get('console_failure_stage')=='query')
    t190 = False
    before = None
    if args.inspection_report is not None:
        from inspect_creation_console import validate_failure
        from check_created_character_save import offline_state, validate_evidence
        inspection=json.loads(args.inspection_report.read_text())
        t190=(validate_failure(report) and inspection.get('tool')=='T190-console-inspection'
              and inspection.get('prompt')=='unrecognized'
              and inspection.get('offline_unchanged') is True
              and inspection.get('failed_report_sha256')==hashlib.sha256(args.failed_report.read_bytes()).hexdigest())
        before=offline_state()
        t190=t190 and before==validate_evidence()==inspection.get('offline_after')
    if not args.root_owned_query or not (t167 or t190):
        raise ValueError('Requires root-owned timed-out T167 query')
    output=args.output.resolve()
    if not output.is_relative_to(ROOT/'var') or output.exists():
        raise ValueError('Requires fresh repository var output')
    process=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=5','mini','python3','-'],
                           input=REMOTE,text=True,capture_output=True,timeout=25)
    if process.returncode: result={'tool':'T167-console-recovery','error':'remote_failed','console_logged_out':False}
    else: result=json.loads(process.stdout)
    if t190:
        result.update(tool='T190-console-recovery',offline_before=before,offline_after=offline_state(),
                      source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        result['offline_unchanged']=result['offline_after']==before
        if not result['offline_unchanged']:result['console_logged_out']=False
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    return 0 if result.get('console_logged_out') else 1


if __name__=='__main__':raise SystemExit(main())
