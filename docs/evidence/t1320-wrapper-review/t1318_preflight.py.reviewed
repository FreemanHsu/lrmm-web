"""Read-only known-runtime verification before any possible own-session stop."""
from pathlib import Path
import datetime,hashlib,json,subprocess,urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1318-stop-before.json'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(a):return subprocess.check_output(a,cwd=ROOT,text=True).strip()
def get(path):return urllib.request.urlopen('http://127.0.0.1:18800'+path,timeout=10).read()
assert not OUT.exists()
for lease_path in ('var/t1302-prepared01-lease.json','var/t1306-selected-save01-lease.json','var/t1313-current-configuration01-lease.json'):
 assert json.loads((ROOT/lease_path).read_text())['status']=='released'
r=json.loads((ROOT/'var/t1302-deployment01.json').read_text());startup=json.loads((ROOT/'var/t1302-startup01.json').read_text())
for k in ('source_commit','source_sha256','manifest_sha256','assets'):assert r[k]==startup[k]
for path,h in r['source_sha256'].items():assert hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)).hexdigest()==h
head=call(['git','rev-parse','HEAD']);diff=call(['git','diff','--name-status',r['source_commit'],head,'--','gateway']).splitlines()
expected={'M\tgateway/enchant_profiles.py','M\tgateway/enchant_purchase_profiles.py'}
assert set(diff)==expected
for path in call(['git','ls-files','gateway']).splitlines():assert sha(ROOT/path)==hashlib.sha256(subprocess.check_output(['git','show',head+':'+path],cwd=ROOT)).hexdigest()
assert sha(ROOT/'assets-manifest.json')==r['manifest_sha256']
for path,v in r['assets'].items():assert sha(ROOT/'web'/path)==v['sha256'] and (ROOT/'web'/path).stat().st_size==v['bytes']
processes={}
for kind in ('gateway','ssh'):
 pid=str(r[kind+'_pid']);assert call(['ps','-p',pid,'-o','lstart='])==r[kind+'_lstart']
 assert '\nn'+str(ROOT)+'\n' in subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True)
 # argv is inspected for provenance, never include configuration/secrets.
 args=call(['ps','-p',pid,'-o','command='])
 assert ('gateway/standalone.py' in args if kind=='gateway' else 'ssh -fNT -M -S /tmp/lrmm-web-ssh.' in args)
 processes[kind]={'pid':int(pid),'lstart':r[kind+'_lstart'],'cwd':str(ROOT),'expected_argv_verified':True}
ssh_listeners=call(['lsof','-nP','-a','-p',str(r['ssh_pid']),'-iTCP','-sTCP:LISTEN']).splitlines()
assert len(ssh_listeners)==5 and all(any(f'127.0.0.1:{port} (LISTEN)' in line for line in ssh_listeners[1:]) for port in (34005,33286,33167,33168))
listeners=call(['lsof','-nP','-a','-p',str(r['gateway_pid']),'-iTCP','-sTCP:LISTEN'])
assert len(listeners.splitlines())==2 and '127.0.0.1:18800 (LISTEN)' in listeners
assert subprocess.run(['lsof','-nP','-a','-p',str(r['gateway_pid']),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
state=json.loads(get('/api/state'));assert state['mode']=='standalone' and state['phase']=='offline' and state['world'] is None and state['pending'] is None
assert state['ready'] is False and state['connected'] is False and not state['latest'] and state['transport']['zone_connections']==0 and not state['transport']['handoffs']
assert state['transport']['last_close']['complete'] is True
prior=json.loads((ROOT/'var/t1313-current-configuration01-offline-after.json').read_text())
assert all(state[k]==prior[k] for k in ('epoch','retry','phase','ready','connected','world','pending','transport','latest'))
paths=set(r['http_sha256'])|{'equipment-enchant-ui.js','synergy-upgrade-ui.js'}|{p.removeprefix('web/') for p in call(['git','diff','--name-only',r['source_commit'],head,'--','web']).splitlines()}
http={p:sha(ROOT/'web'/p) for p in sorted(paths)}
for p,h in http.items():assert hashlib.sha256(get('/'+p)).hexdigest()==h
result={'status':'readonly_verified_not_stopped','verified_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'old_deployment_sha256':sha(ROOT/'var/t1302-deployment01.json'),'startup_sha256':sha(ROOT/'var/t1302-startup01.json'),'old_backend_commit':r['source_commit'],'current_commit':head,'backend_changes':diff,'backend_old_files':len(r['source_sha256']),'assets':len(r['assets']),'manifest_sha256':r['manifest_sha256'],'processes':processes,'http_sha256':http,'state':state,'game_POSTs':0,'owner':'root','character':None,'purpose':'T1318 load reviewed refined accuracy880 profile; own loopback only','operation_status':'readonly_verified_not_stopped','expected_end':'Own old gateway and SSH normally closed, new loopback runtime attested offline; no game login'}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','backend_changes','backend_old_files','assets','game_POSTs')}))
