from pathlib import Path
import datetime,hashlib,json,sys,urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path.insert(0,str(ROOT/'tools'))
from check_inventory_save import load_credentials,run_console
out=ROOT/'var/t1041/deployment';out.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def state():return json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
def idle(s):
 assert s['phase']=='offline' and s['epoch']==725 and not s['connected'] and not s['ready'] and s['world'] is None and s['pending'] is None
 assert s['transport']['zone_connections']==0 and s['transport']['last_close']['complete'] is True
before=state();idle(before)
lease=dict(owner='root',status='active',purpose='T1041 two bounded read-only deployment fingerprints; no SQL or game operation',character='1707120702',slot=2,gateway_pid=94250,ssh_pid=94249,loaded_gateway_commit='4641abea',before_offline_epoch=before['epoch'],account_ref='configured test account (not emitted)',expected_end='Both bounded console reads logged out and gateway remains same offline; no retries',started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(out/'lease-active.json').write_text(json.dumps(lease,indent=2)+'\n')
result=dict(read_only=True,maximum_console_sessions=2,retries=0,source_sha256={p:sha(ROOT/p) for p in ('tools/check_inventory_save.py','var/t1041_read_deployment.py')},status='running',observations=[])
try:
 credentials=load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc'))
 for operation in ('npc_deployment','server_fingerprint'):
  row=run_console(dict(credentials,operation=operation,logout_existing=True))
  assert row['read_only'] is True and row['console_logged_out'] is True
  result['observations'].append(dict(operation=operation,**row))
  (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
 rows=result['observations'][0]['npc_scripts'];chosen=[]
 for row in rows:
  name=bytes.fromhex(row['name_hex'])
  if name.endswith(b'_251.lua'):
   assert row['sha256']=='7c7cd1dd6f89771a38ee334d6cd355dc7cbfff7ecf9d277f1e5e2ced5dcdbffc'
   chosen.append({k:row[k] for k in ('pid','root_hex','name_hex','sha256')})
 assert len(chosen)==2 and len({r['root_hex'] for r in chosen})==2
 executable=result['observations'][1]['fingerprints'];assert executable and all(r['sha256']=='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb' for r in executable)
 after=state();idle(after);assert after['transport']==before['transport'] and after['last_event_id']==before['last_event_id']
 result.update(status='passed',npc251=chosen,limits=['Running process cwd disk files and executable hashes only; Lua VM state not inspected.','No SQL, login, movement, A6 or hidden/save value observed.'])
 lease.update(status='released',ended_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),after_offline_epoch=after['epoch'])
except Exception as error:
 result.update(status='failed',error_type=type(error).__name__,root_action_required=True)
finally:
 (out/'report.json').write_text(json.dumps(result,indent=2)+'\n');(out/'lease.json').write_text(json.dumps(lease,indent=2)+'\n')
 print(json.dumps({k:result[k] for k in ('status','read_only','maximum_console_sessions')}))
raise SystemExit(0 if result['status']=='passed' else 1)
