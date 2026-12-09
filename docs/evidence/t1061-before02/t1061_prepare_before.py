"""Root-only fixed before inputs; requires independently recorded stopped gateway."""
from pathlib import Path
import datetime as dt,hashlib,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path.insert(0,str(ROOT/'tools'))
import check_npc300_guidance_save as driver
out=ROOT/'var/t1061';out.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(name,value):
 p=out/name;p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');return p
s=json.loads((out/'before-offline.json').read_text());stop=json.loads((out/'before-shutdown-final.json').read_text())
assert stop['status']=='stopped_owned_offline' and stop['offline_sha256']==sha(out/'before-offline.json')
assert all(subprocess.run(['kill','-0',str(pid)],capture_output=True).returncode!=0 for pid in stop['pids'])
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
live_head=json.loads((ROOT/'var/t1045-post-save-startup.json').read_text())['source_commit']
now=dt.datetime.now(dt.timezone.utc);stamp=stop['checked_utc'];end=(dt.datetime.fromisoformat(stamp)+dt.timedelta(minutes=12)).isoformat()
r=write('before-input.json',dict(tool='T1061-root-input',mode='before',actual_game_server=True,synthetic_events=False,character=driver.model.CHARACTER,source_commit=live_head,terminal_state=s,guidance_actions=None,before_report_sha256=None))
proof=write('before-proof.json',dict(report_sha256=sha(r),terminal_sha256=sha(out/'before-offline.json'),source_commit=live_head,mode='before',offline_checked_utc=stamp,guidance_not_yet_attempted=True,**{k:True for k in driver.model.PROOF_FLAGS}))
lease=write('before-lease-active.json',dict(owner='root',status='active',character=driver.model.NAME,slot=2,serial=driver.model.SERIAL,source_commit=head,live_source_commit=live_head,offline_epoch=s['epoch'],offline_retry=s['retry'],mode='before',offline_state_sha256=sha(out/'before-offline.json'),live_report_sha256=sha(r),root_verification_sha256=sha(proof),gateway_stopped=True,account_ref='configured test account (not emitted)',purpose='T1061 before selected165/167 fields, four SELECTs only',expected_end='One fresh console normal exit and gateway stays stopped; zero retries',issued_utc=stamp,offline_checked_utc=stamp,expires_utc=end))
args=['.venv/bin/python','-B','tools/check_npc300_guidance_save.py','--read-only','--exclusive-root-lease','--gateway-stopped','--mode','before','--source-commit',head,'--source-digest',driver.prior.source_digest(driver.source_fingerprints()),'--live-source-commit',live_head,'--offline-epoch',str(s['epoch']),'--setup-doc','/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc','--output',str(out/'before-01.json')]
for key,path in [('offline-state',out/'before-offline.json'),('live-report',r),('root-verification',proof),('root-lease',lease)]:args.extend(['--'+key,str(path),'--'+key+'-sha256',sha(path)])
write('before-command.json',dict(args=args));print('before inputs frozen; no console/network executed')
