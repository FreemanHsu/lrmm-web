"""Root finite read-only deployment/configuration refresh. No game actions or retries."""
from pathlib import Path
import datetime,hashlib,json,sys,urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path.insert(0,str(ROOT/'tools'))
import check_inventory_save as shared
OUT=ROOT/'var/t1060-deployment01'
QUERY=('SELECT 1,from_zone_idx,from_zone_attr,dest_zone_idx,dest_zone_layer,0 FROM S_Data.s_gate WHERE from_zone_idx IN (17,3,57,111,113) '
       'UNION ALL SELECT 2,idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE idx IN (283,300) ORDER BY 1,2,3;')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def state():return json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
def idle(s):
 assert s['mode']=='standalone' and s['phase']=='offline' and s['epoch']==734 and not s['ready'] and not s['connected'] and s['world'] is None and s['pending'] is None
 assert s['transport']['zone_connections']==0 and s['transport']['last_close']['complete'] is True
before=state();idle(before);OUT.mkdir()
lease=dict(owner='root',status='active',purpose='T1060 three finite fresh read-only deployment/configuration reads',character='1707120702',slot=2,gateway_pid=9596,ssh_pid=9595,before_offline_epoch=734,expected_end='Three new consoles normally logged out; same offline world; no retry or game action',started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(OUT/'lease-active.json').write_text(json.dumps(lease,indent=2)+'\n')
result=dict(status='running',read_only=True,maximum_console_sessions=3,retries=0,query=QUERY,observations=[],source_sha256={p:sha(ROOT/p) for p in ('tools/check_inventory_save.py','var/t1060_read_deployment.py')})
# Retain the accepted executor; narrow it to require a fresh login prompt.
# An already open shell is left untouched; no password, command or logout sent.
needle="    logged_in='login:' in prompt\n"
assert shared.REMOTE.count(needle)==1
shared.REMOTE=shared.REMOTE.replace(needle,needle+"    if not logged_in:raise RuntimeError('Fresh console required')\n")
result['remote_sha256']=hashlib.sha256(shared.REMOTE.encode()).hexdigest()
try:
 credentials=shared.load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc'))
 for operation in ('npc_deployment','server_fingerprint','route_context'):
  payload=dict(credentials,logout_existing=False)
  if operation=='route_context':payload['query']=QUERY
  else:payload['operation']=operation
  row=shared.run_console(payload)
  assert row['read_only'] is True and row['console_logged_out'] is True
  result['observations'].append(dict(operation=operation,**row));(OUT/'report.json').write_text(json.dumps(result,indent=2)+'\n')
 old=json.loads((ROOT/'docs/evidence/t1041-root/deployment/report.json').read_text())
 def script_rows(v):return sorted((r['root_hex'],r['name_hex'],r['sha256']) for r in v['npc_scripts'])
 assert script_rows(result['observations'][0])==script_rows(old['observations'][0])
 assert all(r['sha256']=='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb' for r in result['observations'][1]['fingerprints'])
 assert result['observations'][1]['fingerprints']
 after=state();idle(after);assert after['transport']==before['transport'] and after['last_event_id']==before['last_event_id']
 result.update(status='passed',all_deployed_lua_equal=True,limits=['Disk fingerprints/current configuration only; no Lua VM inspection or actual current NPC entity.', 'No character login, movement or asset change.'])
 lease.update(status='released',ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),after_offline_epoch=after['epoch'])
except Exception as error:
 result.update(status='failed',error_type=type(error).__name__,root_action_required=True)
finally:
 (OUT/'report.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'lease.json').write_text(json.dumps(lease,indent=2)+'\n')
 print(json.dumps({k:result[k] for k in ('status','read_only','maximum_console_sessions')}))
raise SystemExit(0 if result['status']=='passed' else 1)
