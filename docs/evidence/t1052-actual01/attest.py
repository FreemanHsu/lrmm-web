import json,hashlib,subprocess,datetime as dt,urllib.request,sys,importlib.util
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path.insert(0,str(R/'tests/browser'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
startup=R/'var/t1045-post-save-startup.json';v=json.loads(startup.read_text());head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();startup_commit=v['source_commit']
for p,h in v['source_sha256'].items():assert sha(R/p)==h and hashlib.sha256(subprocess.check_output(['git','show',startup_commit+':'+p],cwd=R)).hexdigest()==h
for p,x in v['assets'].items():assert sha(R/'web'/p)==x['sha256'] and (R/'web'/p).stat().st_size==x['bytes']
assert sha(R/'assets-manifest.json')==v['manifest_sha256']
for pid,port in ((9596,18800),(9595,34005)):
 assert f'127.0.0.1:{port} (LISTEN)' in subprocess.check_output(['lsof','-nP','-a','-p',str(pid),f'-iTCP:{port}','-sTCP:LISTEN'],text=True)
 assert '\nn'+str(R)+'\n' in subprocess.check_output(['lsof','-a','-p',str(pid),'-d','cwd','-Fn'],text=True)
http={}
for p in sorted(set(json.loads((R/'var/t1038-loaded-runtime.json').read_text())['http_sha256'])|{'quest-handoff-ui.js','quest-action-ui.js','quickbar-ui.js','quickbar-integration.js','gameplay-ui.js','pet-stat-item-ui.js','member-selection-ui.js','world-player.js'}):
 data=urllib.request.urlopen('http://127.0.0.1:18800/'+p,timeout=10).read();assert hashlib.sha256(data).hexdigest()==sha(R/'web'/p);http[p]=sha(R/'web'/p)
s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=10));assert s['phase']=='offline' and s['epoch']==731 and s['world'] is None and s['pending'] is None and s['transport']['zone_connections']==0 and not s['connected'] and not s['ready']
spec=importlib.util.spec_from_file_location('runner',R/'var/t1052_root_runner.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
v.update(source_commit=head,startup_commit=startup_commit,backend_startup_commit=startup_commit,backend_startup_record_sha256=sha(startup),backend_process_record_sha256=sha(R/'var/t1045-post-save-runtime.json'),backend_unchanged=True,attested_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),gateway_pid=9596,ssh_pid=9595,session=52606,http_sha256=http,offline_state=s,driver_source_sha256=m.sources()[1])
r=R/'var/t1052-runtime01.json';write(r,v)
l=R/'var/t1052-lease01-active.json';write(l,dict(owner='root',status='active',purpose='T1052 one F-key item',account_ref='configured test account (not emitted)',character='arlen1707',slot=0,source_commit=head,max_use=1,max_moves=0,max_resync=1,max_seconds=600,script_sha256=sha(R/'var/t1052_root_runner.py'),runtime_sha256=sha(r),gateway_pid=9596,ssh_pid=9595,before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),expires_at_utc=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=600)).isoformat(),expected_end='One normalF item consumption; refresh zero write; one post-confirmation recovery; exact own normal close. No replay or other business. Fresh asset preimage captured before use.'))
args=[str(R/'.venv/bin/python'),'-B',str(R/'var/t1052_root_runner.py'),'--runtime',str(r),'--runtime-sha256',sha(r),'--lease',str(l),'--lease-sha256',sha(l),'--output','var/t1052-actual01'];write(R/'var/t1052-command01.json',args)
p=subprocess.run(args+['--preflight-only'],cwd=R,capture_output=True,text=True);write(R/'var/t1052-preflight01.json',dict(exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr));print(p.stdout,p.stderr);assert p.returncode==0
