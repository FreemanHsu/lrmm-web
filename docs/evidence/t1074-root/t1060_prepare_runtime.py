"""Root-only T1068 attestation of the retained own gateway; no game POSTs."""
from pathlib import Path
import argparse,datetime as dt,hashlib,importlib.util,json,subprocess,sys,urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');ORIGIN='http://127.0.0.1:18800'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):
 p=ROOT/p;assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');return p
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
def listeners(port):
 r=subprocess.run(['lsof','-nP','-t','-iTCP:'+str(port),'-sTCP:LISTEN'],capture_output=True,text=True)
 assert r.returncode in (0,1);return set(int(x) for x in r.stdout.split())
def main():
 p=argparse.ArgumentParser();p.add_argument('--phase',choices=['preparation','route'],required=True);p.add_argument('--sequence',type=int,required=True);p.add_argument('--session',type=int,required=True);p.add_argument('--preparation');p.add_argument('--resume-from');p.add_argument('--resume-after-loading');p.add_argument('--resume-route')
 a=p.parse_args();assert 1<=a.sequence<=99
 prefix='t1068-'+a.phase+f'{a.sequence:02d}';assert not (ROOT/'var'/prefix).exists()
 for suffix in ('-runtime.json','-lease-active.json','-command.json'):assert not (ROOT/'var'/(prefix+suffix)).exists()
 startup_path=ROOT/'var/t1060-startup.json';process_path=ROOT/'var/t1060-runtime01.json'
 startup,process=read(startup_path),read(process_path);head=git('rev-parse','HEAD')
 assert git('rev-parse','--show-toplevel')==str(ROOT) and git('branch','--show-current')=='codex/1707-complete-client'
 assert startup['source_commit']==process['source_commit'] and a.session==process['session']
 loaded={k:v for k,v in startup['source_sha256'].items() if k.startswith('gateway/')}
 assert len(loaded)==205 and set(loaded)=={k for k in git('ls-files','gateway').splitlines() if (ROOT/k).is_file()}
 for path,h in loaded.items():
  assert sha(ROOT/path)==h and hashlib.sha256(subprocess.check_output(['git','show',startup['source_commit']+':'+path],cwd=ROOT)).hexdigest()==h
 gateway,ssh=process['gateway_pid'],process['ssh_pid']
 assert listeners(18800)=={gateway} and all(listeners(port)=={ssh} for port in (34005,33286,33167,33168))
 for pid in (gateway,ssh):
  cwd=subprocess.check_output(['lsof','-a','-p',str(pid),'-d','cwd','-Fn'],text=True);assert '\nn'+str(ROOT)+'\n' in cwd
  listing=subprocess.check_output(['lsof','-nP','-a','-p',str(pid),'-iTCP','-sTCP:LISTEN'],text=True)
  assert all('127.0.0.1:' in line for line in listing.splitlines()[1:])
 assert subprocess.run(['lsof','-nP','-a','-p',str(gateway),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
 assets=read(ROOT/'assets-manifest.json')['files']
 for path,r in assets.items():assert (ROOT/'web'/path).stat().st_size==r['bytes'] and sha(ROOT/'web'/path)==r['sha256']
 http={}
 for path in sorted(set(process['http_sha256'])|{'npc-assets.js','npc/29.png','npc/265.png'}):
  data=urllib.request.urlopen(ORIGIN+'/'+path,timeout=10).read();h=hashlib.sha256(data).hexdigest();assert h==sha(ROOT/'web'/path);http[path]=h
 s=json.load(urllib.request.urlopen(ORIGIN+'/api/state',timeout=10))
 assert s['mode']=='standalone' and s['phase']=='offline' and s['connected'] is False and s['ready'] is False and s['world'] is None and s['pending'] is None and s['latest']==[] and s['transport']['zone_connections']==0 and not s['transport']['handoffs']
 close=s['transport']['last_close'];assert close['complete'] is True
 sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
 spec=importlib.util.spec_from_file_location('root_runner',ROOT/'var/t1060_root_runner.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 preparation=None
 if a.phase=='route':
  assert a.preparation
  prior=(ROOT/a.preparation).resolve();assert prior.parent==ROOT/'var' and prior.name.startswith('t1068-preparation')
  report,audit=prior/'report.json',prior/'root-audit.json'
  preparation=dict(report_path=str(report.relative_to(ROOT)),report_sha256=sha(report),audit_path=str(audit.relative_to(ROOT)),audit_sha256=sha(audit))
  if a.resume_route:
   assert a.sequence==2 and a.resume_route=='var/t1068-route01'
   p=ROOT/a.resume_route;rr,ra=p/'report.json',p/'root-audit.json'
   preparation['route']=dict(report_path=str(rr.relative_to(ROOT)),report_sha256=sha(rr),audit_path=str(ra.relative_to(ROOT)),audit_sha256=sha(ra))
  else:assert a.sequence==1
  m.preparation_baseline(preparation,s)
 else:assert a.preparation is None and a.resume_route is None
 resume=None
 if a.resume_from:
  assert a.phase=='preparation' and a.sequence in (2,3) and a.resume_from=='var/t1068-preparation01'
  prior=ROOT/a.resume_from;report,audit=prior/'report.json',prior/'root-partial-audit.json'
  resume=dict(report_path=str(report.relative_to(ROOT)),report_sha256=sha(report),audit_path=str(audit.relative_to(ROOT)),audit_sha256=sha(audit))
  if a.sequence==3:
   assert a.resume_after_loading=='var/t1068-preparation02'
   p=ROOT/a.resume_after_loading;lr,la=p/'report.json',p/'root-audit.json'
   resume['loading']=dict(report_path=str(lr.relative_to(ROOT)),report_sha256=sha(lr),audit_path=str(la.relative_to(ROOT)),audit_sha256=sha(la))
  else:assert a.resume_after_loading is None
  m.partial_preparation_baseline(resume,s)
 elif a.phase=='preparation':assert a.sequence==1 and a.resume_after_loading is None
 stamp=dt.datetime.now(dt.timezone.utc)
 r=dict(source_commit=head,startup_commit=startup['source_commit'],source_sha256=loaded,
  backend_startup_record_sha256=sha(startup_path),backend_process_record_sha256=sha(process_path),backend_unchanged=True,
  manifest_sha256=sha(ROOT/'assets-manifest.json'),assets=assets,attested_at_utc=stamp.isoformat(),gateway_pid=gateway,ssh_pid=ssh,session=a.session,http_sha256=http,offline_state=s,
  driver_source_sha256=m.sources()[1],preparation=preparation,preparation_resume=resume,npc300_observation=process['npc300_observation'],attestation_script_sha256=sha(__file__))
 runtime=put('var/'+prefix+'-runtime.json',r)
 route=a.phase=='route'
 duration=0
 if route and a.resume_route:
  old=read(ROOT/a.resume_route/'report.json')
  duration=(dt.datetime.fromisoformat(old['observed_end_utc'])-dt.datetime.fromisoformat(old['observed_start_utc'])).total_seconds()
  assert 0<duration<1800
 lease=put('var/'+prefix+'-lease-active.json',dict(owner='root',status='active',character='arlen1707',slot=0,character_profile='slot0-pocket8',phase=a.phase,source_commit=head,purpose='T1068 bounded NPC300 '+a.phase,
  max_check_passage=int(route),max_ask_guidance=int(route),max_moves=140 if route else 0,max_seconds=1800 if route else 180,max_recalls=0 if route else 3,
  script_sha256=sha(ROOT/'var/t1060_root_runner.py'),runtime_sha256=sha(runtime),issued_at_utc=stamp.isoformat(),expires_at_utc=(stamp+dt.timedelta(seconds=(1800-duration if a.resume_route else 2000) if route else 240)).isoformat(),
  prior_route_elapsed_seconds=duration,before_offline_epoch=s['epoch'],before_last_close=close,gateway_pid=gateway,ssh_pid=ssh,
  expected_end='Exact own normal logout, preserve original result and full assets; no unresolved business retry'))
 put('var/'+prefix+'-command.json',dict(args=['.venv/bin/python','-B','var/t1060_root_runner.py','--runtime',str(runtime),'--runtime-sha256',sha(runtime),'--lease',str(lease),'--lease-sha256',sha(lease),'--output','var/'+prefix,'--phase',a.phase,'--character-profile','slot0-pocket8']))
 print(json.dumps(dict(status='attested',phase=a.phase,gateway_pid=gateway,ssh_pid=ssh,offline_epoch=s['epoch'],backend_files=len(loaded),cache_files=len(assets),http_files=len(http),game_POSTs=0)))
if __name__=='__main__':main()
