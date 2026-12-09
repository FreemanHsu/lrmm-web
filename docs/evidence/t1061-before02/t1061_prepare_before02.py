"""Root-only before02 inputs with explicit normal-shutdown proof; requires independently recorded stopped gateway."""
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
for port in (18800,34005,33286,33167,33168):
 check=subprocess.run(['lsof','-nP','-iTCP:'+str(port),'-sTCP:LISTEN'],capture_output=True)
 assert check.returncode==1 and not check.stdout, 'Unexpected local listener; no action'
assert not (out/'before-02.json').exists()
audit=json.loads((out/'shutdown-epoch-audit.json').read_text())
shutdown=dict(kind='normal_offline_logout_plus_one',api_offline_epoch=s['epoch'],api_offline_retry=s['retry'],
 api_offline_sha256=sha(out/'before-offline.json'),normal_shutdown_verified=True,
 journal_path=driver.model.SHUTDOWN_JOURNAL,journal_sha256=audit['journal_sha256'],
 journal_bytes=(ROOT/driver.model.SHUTDOWN_JOURNAL).stat().st_size,last_event=audit['shutdown_phase'],
 registry_path=driver.model.SHUTDOWN_REGISTRY,registry_sha256=audit['registry_sha256'],registry_epoch=audit['registry_epoch'])
driver.model.validate_shutdown(shutdown,s,sha(out/'before-offline.json'))
verified=driver.shutdown_registry(shutdown)
write('before02-stopped-recheck.json',dict(checked_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
 original_stop_sha256=sha(out/'before-shutdown-final.json'),original_api_sha256=sha(out/'before-offline.json'),
 old_pids_absent=True,local_ports_unbound=True,shutdown_files_verified=verified,
 note='Independent stopped-process/file recheck; original HTTP snapshot remains epoch734'))
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
live_head=json.loads((ROOT/'var/t1045-post-save-startup.json').read_text())['source_commit']
now=dt.datetime.now(dt.timezone.utc);stamp=now.isoformat();end=(dt.datetime.fromisoformat(stamp)+dt.timedelta(minutes=12)).isoformat()
r=write('before02-input.json',dict(tool='T1061-root-input',mode='before',actual_game_server=True,synthetic_events=False,character=driver.model.CHARACTER,source_commit=live_head,terminal_state=s,guidance_actions=None,before_report_sha256=None))
proof=write('before02-proof.json',dict(report_sha256=sha(r),terminal_sha256=sha(out/'before-offline.json'),source_commit=live_head,mode='before',offline_checked_utc=stamp,guidance_not_yet_attempted=True,gateway_shutdown=shutdown,**{k:True for k in driver.model.PROOF_FLAGS}))
lease=write('before02-lease-active.json',dict(owner='root',status='active',character=driver.model.NAME,slot=2,serial=driver.model.SERIAL,source_commit=head,live_source_commit=live_head,offline_epoch=s['epoch'],offline_retry=s['retry'],mode='before',offline_state_sha256=sha(out/'before-offline.json'),live_report_sha256=sha(r),root_verification_sha256=sha(proof),gateway_stopped=True,account_ref='configured test account (not emitted)',purpose='T1061 before selected165/167 fields, four SELECTs only',expected_end='One fresh console normal exit and gateway stays stopped; zero retries',issued_utc=stamp,offline_checked_utc=stamp,expires_utc=end))
args=['.venv/bin/python','-B','tools/check_npc300_guidance_save.py','--read-only','--exclusive-root-lease','--gateway-stopped','--mode','before','--source-commit',head,'--source-digest',driver.prior.source_digest(driver.source_fingerprints()),'--live-source-commit',live_head,'--offline-epoch',str(s['epoch']),'--setup-doc','/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc','--output',str(out/'before-02.json')]
for key,path in [('offline-state',out/'before-offline.json'),('live-report',r),('root-verification',proof),('root-lease',lease)]:args.extend(['--'+key,str(path),'--'+key+'-sha256',sha(path)])
write('before02-command.json',dict(args=args));print('before inputs frozen; no console/network executed')
