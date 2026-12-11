from pathlib import Path
import datetime,hashlib,json,subprocess,urllib.request
R=Path('/Users/jun/Repos/lrmm-web');old=json.loads((R/'var/t1603-deployment01.json').read_text());out=R/'var/t1756-stop-before.json';assert not out.exists()
def call(a):return subprocess.check_output(a,text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
head=call(['git','rev-parse','HEAD']);assert head.startswith('9196539a')
changed={p for p,h in old['source_sha256'].items()if sha(R/p)!=h};assert changed=={'gateway/standalone.py','gateway/player_growth.py'}
for p in changed:assert hashlib.sha256(subprocess.check_output(['git','show',head+':'+p],cwd=R)).hexdigest()==sha(R/p)
assert sha(R/'assets-manifest.json')==old['manifest_sha256']
for p,item in old['assets'].items():assert sha(R/'web'/p)==item['sha256']and(R/'web'/p).stat().st_size==item['bytes']
for p,h in old['http_sha256'].items():assert hashlib.sha256(urllib.request.urlopen('http://127.0.0.1:18800/'+p,timeout=10).read()).hexdigest()==h
proc={}
for k in ('gateway','ssh'):
 pid=str(old[k+'_pid']);assert call(['ps','-p',pid,'-o','lstart='])==old[k+'_lstart']
 assert '\nn'+str(R)+'\n' in subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True)
 args=call(['ps','-p',pid,'-o','command=']);assert ('gateway/standalone.py'in args if k=='gateway' else 'ssh -fNT -M -S /tmp/lrmm-web-ssh.'in args)
 lines=call(['lsof','-nP','-a','-p',pid,'-iTCP','-sTCP:LISTEN']).splitlines();ports=(18800,)if k=='gateway'else(34005,33286,33167,33168)
 assert len(lines)==len(ports)+1 and all(any('127.0.0.1:'+str(port)+' (LISTEN)'in v for v in lines[1:])for port in ports)
 proc[k]=dict(pid=int(pid),lstart=old[k+'_lstart'],cwd=str(R),command_sha256=hashlib.sha256(args.encode()).hexdigest(),parent_pid=int(call(['ps','-p',pid,'-o','ppid='])))
 assert subprocess.run(['lsof','-nP','-a','-p',pid,'-iTCP','-sTCP:ESTABLISHED'],capture_output=True).returncode==1 if k=='gateway'else True
for port in (34005,33286,33167,33168):assert subprocess.run(['lsof','-nP','-a','-p',str(old['ssh_pid']),f'-iTCP:{port}','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
with urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=10)as response:s=json.load(response)
t=json.loads((R/'var/t1754-growth01/report.json').read_text())['terminal_state']
assert all(s[k]==t[k]for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'))
assert s['phase']=='offline'and s['epoch']==962 and s['transport']['zone_connections']==0
for p in ('var/t1754-lease01.json','var/t1752-lease01.json','var/t1750-lease01.json'):assert json.loads((R/p).read_text())['status']=='released'
out.write_text(json.dumps(dict(status='verified_own_idle_runtime_no_users',processes=proc,offline_state=s,verified_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),old_delivery_sha256=sha(R/'var/t1603-deployment01.json'),expected_session=15310,game_POSTs=0,reviewed_disk_changes=sorted(changed),new_commit=head,old_runtime_unchanged=True),indent=2)+'\n')
print(dict(status='verified_own_idle_runtime_no_users',gateway_pid=proc['gateway']['pid'],gateway_parent=proc['gateway']['parent_pid'],ssh_pid=proc['ssh']['pid'],epoch=s['epoch'],game_POSTs=0))
