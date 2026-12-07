"""Inspect root-owned T461-01 uncertain console logout, never query or exit."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from inspect_creation_console import REMOTE

ROOT=Path(__file__).resolve().parents[1]
PIN='850fd841397f91db119385a265459e544e52bc6334f20db3438394e783fad01b'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-owned-console',action='store_true')
    a=p.parse_args()
    failed=ROOT/'var/t461-storage-configuration-01.json'
    raw=failed.read_bytes();r=json.loads(raw)
    if not (a.root_owned_console and hashlib.sha256(raw).hexdigest()==PIN
            and r['tool']=='T461' and r['status']=='failed' and r['read_only']
            and r['exclusive_root_lease_attested']):raise ValueError('Exact failed root operation required')
    output=ROOT/'var/t461-console-inspection-01.json'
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
    result=dict(tool='T461-console-inspection',failed_report_sha256=PIN,prompt=v['prompt'],
                console_logged_out=v['prompt']=='login',newline_sent=v.get('newline_sent') is True,
                received_bytes=v['received_bytes'],known_notices=v.get('known_notices',[]),
                no_credentials=True,no_sql=True,no_exit=True)
    with output.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    return 0 if result['console_logged_out'] else 1

if __name__=='__main__':raise SystemExit(main())
