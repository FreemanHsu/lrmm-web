"""Root-only reuse of normal observer and reviewed T1060 ownership envelope.
One slot2 login/observation/logout after actual death; no resync or game intent.
"""
from pathlib import Path
from types import SimpleNamespace
import datetime as dt,hashlib,importlib.util,json,subprocess,sys,urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import observe_owned_session as d
spec=importlib.util.spec_from_file_location('t1060_root',ROOT/'var/t1060_root_runner.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
import test_quest2_return_submit_live as recovery
OUT='var/t1064-loading01';RUNTIME=ROOT/'var/t1064-runtime01.json';LEASE=ROOT/'var/t1064-lease01-active.json'
d.EXTRA=m.sources()[0]+('var/t1064_observe_post_death.py',)
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,v):
 p=Path(p);assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def local(r):
 for p,h in r['source_sha256'].items():assert sha(ROOT/p)==h
 assert sha(ROOT/'assets-manifest.json')==r['manifest_sha256']
 for p,i in r['assets'].items():assert sha(ROOT/'web'/p)==i['sha256'] and (ROOT/'web'/p).stat().st_size==i['bytes']
 for p,h in r['http_sha256'].items():assert hashlib.sha256(urllib.request.urlopen(d.ORIGIN+'/'+p,timeout=10).read()).hexdigest()==h
 assert '\nn'+str(ROOT)+'\n' in subprocess.check_output(['lsof','-a','-p',str(r['gateway_pid']),'-d','cwd','-Fn'],text=True)
 assert '127.0.0.1:18800 (LISTEN)' in subprocess.check_output(['lsof','-nP','-a','-p',str(r['gateway_pid']),'-iTCP:18800','-sTCP:LISTEN'],text=True)
 assert subprocess.run(['lsof','-nP','-a','-p',str(r['gateway_pid']),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
 s=json.load(urllib.request.urlopen(d.ORIGIN+'/api/state',timeout=10))
 assert s['phase']=='offline' and s['world'] is None and s['pending'] is None and not s['ready'] and not s['connected'] and s['transport']['zone_connections']==0
 return s
if sys.argv[1:] == ['--prepare']:
 r=read(ROOT/'var/t1060-runtime01.json');s=local(r);assert s['epoch']==741
 old=read(ROOT/'var/t1060-actual01/report.json');assert old['normal_close_verified'] and not old['root_action_required'] and old['source_hashes_stable']
 assert all(s[k]==old['terminal_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport'))
 now=dt.datetime.now(dt.timezone.utc)
 r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=d.source_hashes(d.EXTRA),observer_sha256=sha(__file__),prior_actual_sha256=sha(ROOT/'var/t1060-actual01/report.json'))
 put(RUNTIME,r)
 put(LEASE,dict(owner='root',status='active',character='1707120702',slot=2,purpose='T1064 post-death ordinary loading only',max_logins=1,max_resync=0,max_business=0,script_sha256=sha(ROOT/'var/t1060_root_runner.py'),observer_sha256=sha(__file__),runtime_sha256=sha(RUNTIME),issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),before_offline_epoch=741,before_last_close=s['transport']['last_close'],gateway_pid=r['gateway_pid'],expected_end='One normal selected entry, snapshots and exact own logout; no C0/move/NPC/item/skill'))
 print('fresh offline741 and source verified; observer lease frozen');sys.exit(0)
assert sys.argv[1:]==['--execute'] and not (ROOT/OUT).exists()
r=read(RUNTIME);l=read(LEASE);now=dt.datetime.now(dt.timezone.utc)
assert l['owner']=='root' and l['status']=='active' and l['slot']==2 and l['purpose']=='T1064 post-death ordinary loading only'
assert l['max_business']==l['max_resync']==0 and l['max_logins']==1
assert l['observer_sha256']==r['observer_sha256']==sha(__file__) and l['runtime_sha256']==sha(RUNTIME)
assert now<dt.datetime.fromisoformat(l['expires_at_utc']) and 0<=(now-dt.datetime.fromisoformat(r['attested_at_utc'])).total_seconds()<120
assert d.source_hashes(d.EXTRA)==r['driver_source_sha256']
s=local(r);assert all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport'))
a=SimpleNamespace(lease=LEASE,lease_sha256=sha(LEASE),runtime_sha256=sha(RUNTIME))
auth=m.load('t1064_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1064_filter',m.FILTER,m.FILTER_SHA)
Base=m.make_session(d.OwnedSession,auth,filt,recovery,a,r,l)
class LoadingOnly(Base):
 def prewrite(self,path,body,state,*,dispatch=False):
  m.require(path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'),'Zero-business observation only')
  m.require(sha(__file__)==l['observer_sha256'],'Observer changed')
  return super().prewrite(path,body,state,dispatch=dispatch)
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs)
  self.report['root_scope']='T1064 one slot2 post-death loading only; no C0/resync/business'
  self.report['observer_sha256']=sha(__file__)
d.OwnedSession=LoadingOnly
sys.argv=[d.__file__,'--execute','--slot','2','--gateway-pid',str(r['gateway_pid']),'--output',OUT]
sys.exit(d.main())
