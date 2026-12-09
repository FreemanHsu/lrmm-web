"""Root-only frozen startup and runtime attestations; no login/game commands."""
from pathlib import Path
import argparse,datetime as dt,hashlib,importlib.util,json,subprocess,sys,urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');ORIGIN='http://127.0.0.1:18800'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):
 p=ROOT/p;assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');return p
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
def sources():
 names=git('ls-files','gateway').splitlines()+['assets-manifest.json']
 return {p:sha(ROOT/p) for p in names if (ROOT/p).is_file()}
def assets():
 m=read(ROOT/'assets-manifest.json')['files']
 for p,r in m.items():assert (ROOT/'web'/p).stat().st_size==r['bytes'] and sha(ROOT/'web'/p)==r['sha256']
 return m
def listeners(port):
 r=subprocess.run(['lsof','-nP','-t','-iTCP:'+str(port),'-sTCP:LISTEN'],capture_output=True,text=True)
 assert r.returncode in (0,1);return set(int(x) for x in r.stdout.split())
p=argparse.ArgumentParser();p.add_argument('mode',choices=['startup','attest']);p.add_argument('--session',type=int);a=p.parse_args()
now=lambda:dt.datetime.now(dt.timezone.utc).isoformat()
if a.mode=='startup':
 assert all(not listeners(p) for p in (18800,34005,33286,33167,33168))
 put('var/t1060-startup.json',dict(source_commit=git('rev-parse','HEAD'),source_sha256=sources(),manifest_sha256=sha(ROOT/'assets-manifest.json'),assets=assets(),started_utc=now(),purpose='NPC300 integrated own local gateway; no automatic login'))
 print('startup source/cache pinned; five local ports free')
else:
 assert a.session is not None
 r=read(ROOT/'var/t1060-startup.json');head=git('rev-parse','HEAD')
 assert r['source_commit']==head and r['source_sha256']==sources() and r['assets']==assets()
 gateway=listeners(18800);ssh=listeners(34005);assert len(gateway)==len(ssh)==1
 gateway=next(iter(gateway));ssh=next(iter(ssh));assert gateway!=ssh
 assert all(listeners(p)=={ssh} for p in (33286,33167,33168))
 for pid in (gateway,ssh):
  cwd=subprocess.check_output(['lsof','-a','-p',str(pid),'-d','cwd','-Fn'],text=True);assert '\nn'+str(ROOT)+'\n' in cwd
  listing=subprocess.check_output(['lsof','-nP','-a','-p',str(pid),'-iTCP','-sTCP:LISTEN'],text=True)
  assert all('127.0.0.1:' in line for line in listing.splitlines()[1:])
 assert subprocess.run(['lsof','-nP','-a','-p',str(gateway),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
 old=read(ROOT/'var/t1045-runtime01.json')['http_sha256']
 paths=set(old)|{'npc300-guidance-ui.js','npc-assets.js','npc/300.png'}
 http={}
 for path in sorted(paths):
  data=urllib.request.urlopen(ORIGIN+'/'+path,timeout=10).read();h=hashlib.sha256(data).hexdigest();assert h==sha(ROOT/'web'/path);http[path]=h
 s=json.load(urllib.request.urlopen(ORIGIN+'/api/state',timeout=10))
 assert s['phase']=='offline' and not s['connected'] and not s['ready'] and s['world'] is None and s['pending'] is None and s['transport']['zone_connections']==0
 sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
 spec=importlib.util.spec_from_file_location('root_runner',ROOT/'var/t1060_root_runner.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 r.update(startup_commit=head,attested_at_utc=now(),gateway_pid=gateway,ssh_pid=ssh,session=a.session,http_sha256=http,offline_state=s,driver_source_sha256=m.sources()[1],npc300_observation=dict(map='113',resource=300,cell=[63,41],source_sha256=sha(ROOT/'var/t1060-deployment01/report.json')))
 runtime=put('var/t1060-runtime01.json',r)
 stamp=dt.datetime.now(dt.timezone.utc)
 lease=put('var/t1060-lease01-active.json',dict(owner='root',status='active',character=m.CHARACTER,slot=2,source_commit=head,purpose='T1060 bounded NPC300 guidance',max_check_passage=1,max_ask_guidance=1,max_moves=140,max_seconds=1800,script_sha256=sha(ROOT/'var/t1060_root_runner.py'),runtime_sha256=sha(runtime),issued_at_utc=stamp.isoformat(),expires_at_utc=(stamp+dt.timedelta(seconds=2000)).isoformat(),before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=gateway,ssh_pid=ssh,expected_end='Exact own normal logout, preserve original result and full assets; no unresolved business retry'))
 put('var/t1060-command01.json',dict(args=['.venv/bin/python','-B','var/t1060_root_runner.py','--runtime',str(runtime),'--runtime-sha256',sha(runtime),'--lease',str(lease),'--lease-sha256',sha(lease),'--output','var/t1060-actual01']))
 print(json.dumps(dict(status='attested',gateway_pid=gateway,ssh_pid=ssh,offline_epoch=s['epoch'],backend_files=len(r['source_sha256']),cache_files=len(r['assets']),http_files=len(http))))
