from pathlib import Path
import hashlib,json,subprocess,time
root=Path.cwd();out=root/'var/t1281-resume';out.mkdir(exist_ok=False)
original=json.loads((root/'var/t1281-default/report.json').read_text());before=json.loads((root/'var/t1281-default/sources-before.json').read_text())
assert original['exit']==1 and original['sources_stable'] is True
old=subprocess.check_output(['git','show','3261de40:scripts/test.sh'],text=True)
script=(root/'scripts/test.sh').read_text();assert script==old
marker='node tests/js/test_live_connection.js';tail=script[script.index(marker):]
changed={p:dict(before=h,after=hashlib.sha256((root/p).read_bytes()).hexdigest()) for p,h in before.items() if hashlib.sha256((root/p).read_bytes()).hexdigest()!=h}
assert set(changed)=={'tests/unit/test_option_upgrade.py','tests/unit/test_shop_purchase_profile.py'}
fixed={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in before}
command='set -eu\npython_bin=.venv/bin/python\n'+tail
(out/'resumed-commands.sh').write_text(command)
start=time.monotonic()
with (out/'resumed-default.log').open('w') as log:result=subprocess.run(['sh','-c',command],cwd=root,stdout=log,stderr=subprocess.STDOUT)
report=dict(exit=result.returncode,elapsed_seconds=time.monotonic()-start,original_default_exit=1,
 unchanged_remaining_commands=True,reviewed_only_change=changed,
 sources_stable=all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in fixed.items()),
 script_sha256=hashlib.sha256((root/'scripts/test.sh').read_bytes()).hexdigest(),source_baseline='3261de40',actual_game_server=False)
(out/'resume-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
