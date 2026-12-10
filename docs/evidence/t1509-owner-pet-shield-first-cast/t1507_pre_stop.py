from pathlib import Path
import datetime,hashlib,json,subprocess,urllib.request
R=Path('/Users/jun/Repos/lrmm-web');old=json.loads((R/'var/t1478-deployment01.json').read_text());out=R/'var/t1507-stop-before.json';assert not out.exists()
def call(a):return subprocess.check_output(a,text=True).strip()
proc={}
for k in ('gateway','ssh'):
 pid=str(old[k+'_pid']);assert call(['ps','-p',pid,'-o','lstart='])==old[k+'_lstart']
 assert '\nn'+str(R)+'\n' in subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True)
 args=call(['ps','-p',pid,'-o','command=']);assert ('gateway/standalone.py'in args if k=='gateway' else 'ssh -fNT -M -S /tmp/lrmm-web-ssh.'in args)
 lines=call(['lsof','-nP','-a','-p',pid,'-iTCP','-sTCP:LISTEN']).splitlines()
 ports=(18800,)if k=='gateway'else(34005,33286,33167,33168)
 assert len(lines)==len(ports)+1 and all(any('127.0.0.1:'+str(port)+' (LISTEN)'in v for v in lines[1:])for port in ports)
 proc[k]=dict(pid=int(pid),lstart=old[k+'_lstart'],cwd=str(R),command_sha256=hashlib.sha256(args.encode()).hexdigest(),parent_pid=int(call(['ps','-p',pid,'-o','ppid='])))
assert subprocess.run(['lsof','-nP','-a','-p',str(old['gateway_pid']),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
with urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=10)as r:s=json.load(r)
assert all(s[k]==json.loads((R/'var/t1497/offline-after.json').read_text())[k]for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'))
assert s['phase']=='offline' and s['epoch']==886 and s['transport']['zone_connections']==0
for k in ('var/t1489-lease01.json','var/t1484-lease01.json','var/t1477-lease01.json','var/t1449-selected-save01-lease.json'):assert json.loads((R/k).read_text())['status']=='released'
out.write_text(json.dumps(dict(status='verified_own_idle_runtime_no_users',processes=proc,offline_state=s,verified_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),old_delivery_sha256=hashlib.sha256((R/'var/t1478-deployment01.json').read_bytes()).hexdigest(),expected_session=73419,game_POSTs=0),indent=2)+'\n')
print(dict(status='verified_own_idle_runtime_no_users',gateway_pid=proc['gateway']['pid'],gateway_parent=proc['gateway']['parent_pid'],ssh_pid=proc['ssh']['pid'],epoch=s['epoch'],game_POSTs=0))
