"""T259 bounded prompt classification after the root-owned T250 failure.

No credentials or SQL are sent. Default mode sends only one empty line. The
explicit close mode requires a pinned prior shell report and sends only exit
after rechecking the shell prompt. Raw text never leaves the remote process.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import check_starter_reward_save as save

REMOTE = r'''
import socket,time,re,json
s=socket.socket(socket.AF_UNIX);s.settimeout(.2)
data=b''
try:
 s.connect('/Users/jun/lrmm-1707/console.sock')
 s.sendall(b'\n')
 until=time.monotonic()+4
 while time.monotonic()<until:
  try:
   b=s.recv(4096)
   if not b:break
   data+=b
   if len(data)>65536:raise RuntimeError('size_bound')
  except socket.timeout:pass
 text=data.decode(errors='replace')
 kind='unknown'
 for name,pattern in [('respawn_throttled',r'respawning too fast'),('login',r'login:\s*$'),('shell',r'\[root@[^\r\n]+#\s*$'),('password',r'Password:\s*$'),('mysql',r'mysql>\s*$')]:
  if re.search(pattern,text):kind=name;break
 closed=False
 if CLOSE_OWNED:
  if kind!='shell':raise RuntimeError('owned_shell_not_current')
  s.sendall(b'exit\n');data=b'';until=time.monotonic()+5
  while time.monotonic()<until:
   try:
    b=s.recv(4096)
    if not b:break
    data+=b
    if len(data)>65536:raise RuntimeError('size_bound')
   except socket.timeout:pass
   if re.search(r'login:\s*$',data.decode(errors='replace')):closed=True;break
 print(json.dumps(dict(prompt_kind=kind,bytes_received=len(data),empty_lines_sent=1,
                      commands_sent=int(CLOSE_OWNED),owned_shell_closed=closed)))
finally:s.close()
'''


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--exclusive-root-lease',action='store_true')
    p.add_argument('--failed-report',type=Path,required=True)
    p.add_argument('--failed-report-sha256',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--close-owned-shell',action='store_true')
    p.add_argument('--prompt-report',type=Path)
    p.add_argument('--prompt-report-sha256')
    a=p.parse_args(argv)
    save.require(a.exclusive_root_lease,'Exclusive existing operation lease required')
    report=save.read_report(a.failed_report,a.failed_report_sha256)
    known_failure=(report.get('query_step')=='schema_u_hench_1' and report.get('queries_dispatched')==4)
    if report.get('query_step')=='data_u_hero_quest' and report.get('queries_dispatched')==11:
        d=report.get('console_diagnostic',{})
        known_failure=(d.get('stage')=='logout' and d.get('code')=='console_timeout'
            and d.get('console_logged_in') is True and d.get('console_echo_restored') is True
            and d.get('query_done') is True and d.get('query_exit_code')==0)
    save.require(report.get('tool')=='T250' and report.get('status')=='failed' and known_failure
        and report.get('root_action_required') is True and report.get('read_only') is True,
        'Fixed prior owned failure required')
    out=save.prior.validate_output(a.output)
    if a.close_owned_shell:
        save.require(a.prompt_report is not None and a.prompt_report_sha256,'Pinned prior prompt required')
        prompt_before=save.read_report(a.prompt_report,a.prompt_report_sha256)
        save.require(prompt_before.get('tool')=='T259' and prompt_before.get('failed_report_sha256')==a.failed_report_sha256
            and prompt_before.get('prompt',{}).get('prompt_kind')=='shell'
            and prompt_before['prompt'].get('commands_sent')==0,'Prior root-owned shell classification required')
    else:save.require(a.prompt_report is None and a.prompt_report_sha256 is None,'Mixed probe options')
    expected=save.expected_offline(6,5)
    before=save.strict_offline(save.offline_state(),expected)
    result=subprocess.run(['ssh','-o','BatchMode=yes','mini','python3','-'],input=REMOTE.replace('CLOSE_OWNED',str(a.close_owned_shell)),
        text=True,capture_output=True,timeout=12)
    save.require(result.returncode==0 and len(result.stdout)<1024,'Prompt classification failed; raw output suppressed')
    prompt=json.loads(result.stdout,object_pairs_hook=save.unique_pairs)
    save.require(set(prompt)=={'prompt_kind','bytes_received','empty_lines_sent','commands_sent','owned_shell_closed'}
        and prompt['prompt_kind'] in ('login','shell','password','mysql','respawn_throttled','unknown')
        and prompt['empty_lines_sent']==1 and prompt['commands_sent']==int(a.close_owned_shell),'Unexpected prompt result')
    after=save.strict_offline(save.offline_state(),expected)
    value=dict(tool='T259',failed_report_sha256=a.failed_report_sha256,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        before=before,after=after,prompt=prompt,raw_console_retained=False,
        prior_prompt_report_sha256=a.prompt_report_sha256)
    with out.open('x') as f:json.dump(value,f,indent=2);f.write('\n')
    print(json.dumps(prompt))


if __name__=='__main__':main()
