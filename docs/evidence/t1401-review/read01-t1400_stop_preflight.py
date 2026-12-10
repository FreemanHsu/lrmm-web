"""Read-only current local provenance; no credentials/login/service changes."""
from pathlib import Path
import datetime,hashlib,json,subprocess,urllib.request
r=Path('/Users/jun/Repos/lrmm-web');d=json.loads((r/'var/t1377-deployment01.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
result={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_commit':d['source_commit'],'loaded_file_count':len(d['source_sha256']),'loaded_source_git_verified':False,'disk_deltas':[]}
for p,h in d['source_sha256'].items():
 assert hashlib.sha256(subprocess.check_output(['git','show',d['source_commit']+':'+p],cwd=r)).hexdigest()==h
 if sha(r/p)!=h:result['disk_deltas'].append(p)
result['loaded_source_git_verified']=True
assert result['disk_deltas']==['gateway/shop_purchase_profile.py']
for kind,fragment in [('gateway','gateway/standalone.py'),('ssh','ssh -fNT -M -S /tmp/lrmm-web-ssh.')]:
 pid=str(d[kind+'_pid']);cmd=subprocess.check_output(['ps','-p',pid,'-o','command='],text=True)
 assert fragment in cmd
 assert subprocess.check_output(['ps','-p',pid,'-o','lstart='],text=True).strip()==d[kind+'_lstart']
 assert '\nn'+str(r)+'\n' in subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True)
 result[kind+'_pid']=int(pid);result[kind+'_source_verified']=True
 result.setdefault('processes',{})[kind]=dict(pid=int(pid),lstart=d[kind+'_lstart'],source_verified=True)
ports={d['gateway_pid']:(18800,),d['ssh_pid']:(34005,33286,33167,33168)}
for pid,expected in ports.items():
 rows=subprocess.check_output(['lsof','-nP','-a','-p',str(pid),'-iTCP','-sTCP:LISTEN'],text=True).splitlines()
 assert len(rows)==len(expected)+1 and all(any(f'127.0.0.1:{p} (LISTEN)' in row for row in rows[1:]) for p in expected)
assert subprocess.run(['lsof','-nP','-a','-p',str(d['gateway_pid']),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
assert sha(r/'assets-manifest.json')==d['manifest_sha256']
for p,v in d['assets'].items():assert sha(r/'web'/p)==v['sha256'] and (r/'web'/p).stat().st_size==v['bytes']
for p,h in d['http_sha256'].items():assert hashlib.sha256(urllib.request.urlopen('http://127.0.0.1:18800/'+p,timeout=10).read()).hexdigest()==h
s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=10))
assert s['mode']=='standalone' and s['phase']=='offline' and s['world'] is None and s['pending'] is None and not s['latest'] and not s['connected'] and not s['ready']
assert s['transport']['zone_connections']==0 and not s['transport']['handoffs']
latest_lease=r/'var/t1394-current-configuration01-lease.json'
assert sha(latest_lease)=='b44bbe96e739cba2cf59740aaf72afbafbfccf9c21bf2fa43ecba4978b7bc1c2'
released=json.loads(latest_lease.read_text());assert released['status']=='released' and released['offline_unchanged'] is True and released['console_logged_out'] is True
assert all(s[k]==released['before'][k] for k in ('mode','phase','epoch','entry_generation','retry','world','pending','latest','transport','ready','connected'))
assert s['epoch']==857 and s['transport']['last_close']==dict(epoch=856,complete=True,roles=['login','manager','zone'])
result['matches_last_released_offline']=True
result['last_release_sha256']=sha(latest_lease)
result.update(phase=s['phase'],epoch=s['epoch'],world_empty=True,no_pending=True,zone_connections=0,no_http_users=True,assets_verified=len(d['assets']),http_verified=len(d['http_sha256']),offline_state=s)
for name in ['t1377-lease01.json','t1387-lease01.json','t1390-selected-save01-lease.json','t1394-current-configuration01-lease.json']:
 lease=json.loads((r/'var'/name).read_text());assert lease['status']=='released'
result['latest_operation_rights_released']=True
result['verified_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
out=r/'var/t1400-stop-before.json';assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('offline_state',)}))
