"""Inspect root-owned T475-01 uncertain console logout, never query or exit."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
from inspect_creation_console import REMOTE

ROOT=Path(__file__).resolve().parents[1]
PIN='4622717abcebc4d7893481de7a005e2f3215090e40dce227922fc66877802bf4'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-owned-console',action='store_true')
    p.add_argument('--output',default='var/t475-console-inspection-01.json')
    a=p.parse_args()
    failed=ROOT/'var/t475-storage-save-01.json'
    raw=failed.read_bytes();r=json.loads(raw)
    if not (a.root_owned_console and hashlib.sha256(raw).hexdigest()==PIN
            and r['tool']=='T475' and r['status']=='failed' and r['read_only']
            and r['exclusive_root_lease_attested']):raise ValueError('Exact failed root operation required')
    if not re.fullmatch(r'var/t475-console-inspection-[0-9]{2}\.json',a.output):
        raise ValueError('Dedicated output required')
    output=ROOT/a.output
    if output.exists():raise ValueError('Existing inspection must be reviewed, not repeated')
    proc=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=5','mini','python3','-'],
        input=REMOTE,text=True,capture_output=True,timeout=20)
    if proc.returncode or len(proc.stdout)>4096:raise ValueError('Inspection transport failed')
    v=json.loads(proc.stdout)
    if (set(v)-{'prompt','console_logged_out','newline_sent','received_bytes','known_notices','error'}
            or v.get('prompt') not in ('unrecognized','closed','login','password','root_shell')
            or type(v.get('received_bytes')) is not int or not 0<=v['received_bytes']<=2097152
            or any(x not in ('respawning too fast','disabled for','Login incorrect','Authentication failure')
                   for x in v.get('known_notices',[]))
            or ('error' in v and v['error']!='console_inspection_failed')):
        raise ValueError('Invalid bounded inspection')
    result=dict(tool='T475-console-inspection',failed_report_sha256=PIN,prompt=v['prompt'],
                console_logged_out=v['prompt']=='login',newline_sent=v.get('newline_sent') is True,
                received_bytes=v['received_bytes'],known_notices=v.get('known_notices',[]),
                no_credentials=True,no_sql=True,no_exit=True)
    with output.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    return 0 if result['console_logged_out'] else 1

if __name__=='__main__':raise SystemExit(main())
