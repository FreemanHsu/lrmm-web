"""Freeze and attest own local backend; this script never starts/stops/logs in."""
from pathlib import Path
import datetime,hashlib,json,subprocess,sys,urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');START=ROOT/'var/t1377-startup01.json';DEPLOY=ROOT/'var/t1377-deployment01.json'
PURPOSE='T1377 reviewed ordinary807 purchase and different color; own loopback only'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(a):return subprocess.check_output(a,cwd=ROOT,text=True).strip()
def put(p,r):assert not p.exists();p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def offline(s):
 assert s['mode']=='standalone' and s['phase']=='offline' and s['world'] is None and s['pending'] is None
 assert s['ready'] is False and s['connected'] is False and not s['latest'] and s['transport']['zone_connections']==0 and not s['transport']['handoffs']
def no_process(pid):return subprocess.run(['ps','-p',str(pid),'-o','pid='],capture_output=True).returncode==1
assert sys.argv[1:] in (['--freeze'],['--attest'])
if sys.argv[1:] == ['--freeze']:
 before=json.loads((ROOT/'var/t1377-stop-before.json').read_text());now=datetime.datetime.now(datetime.timezone.utc)
 assert 0<=(now-datetime.datetime.fromisoformat(before['verified_at_utc'])).total_seconds()<120
 assert all(no_process(row['pid']) for row in before['processes'].values())
 for port in (18800,34005,33286,33167,33168):assert subprocess.run(['lsof','-nP',f'-iTCP:{port}','-sTCP:LISTEN'],capture_output=True).returncode==1
 put(ROOT/'var/t1377-stop-after.json',{'status':'own_runtime_closed_and_ports_free','verified_at_utc':now.isoformat(),'before_sha256':sha(ROOT/'var/t1377-stop-before.json'),'processes':before['processes'],'ports':[18800,34005,33286,33167,33168]})
 old=json.loads((ROOT/'var/t1360-deployment01.json').read_text());head=call(['git','rev-parse','HEAD'])
 source={p:sha(ROOT/p) for p in call(['git','ls-files','gateway']).splitlines()}
 for p,h in source.items():assert hashlib.sha256(subprocess.check_output(['git','show',head+':'+p],cwd=ROOT)).hexdigest()==h
 assert sha(ROOT/'assets-manifest.json')==old['manifest_sha256']
 for p,row in old['assets'].items():assert sha(ROOT/'web'/p)==row['sha256'] and (ROOT/'web'/p).stat().st_size==row['bytes']
 put(START,dict(purpose=PURPOSE,source_commit=head,source_sha256=source,manifest_sha256=old['manifest_sha256'],assets=old['assets'],predecessor_stop_sha256=sha(ROOT/'var/t1377-stop-after.json'),started_utc=now.isoformat()))
 print(json.dumps(dict(status='frozen_not_started',backend_files=len(source),cache_files=len(old['assets']))))
else:
 r=json.loads(START.read_text());assert r['purpose']==PURPOSE
 for p,h in r['source_sha256'].items():assert sha(ROOT/p)==h
 assert sha(ROOT/'assets-manifest.json')==r['manifest_sha256']
 for p,row in r['assets'].items():assert sha(ROOT/'web'/p)==row['sha256'] and (ROOT/'web'/p).stat().st_size==row['bytes']
 gateway=call(['lsof','-nP','-t','-iTCP:18800','-sTCP:LISTEN']).splitlines();assert len(gateway)==1
 ssh=call(['lsof','-nP','-t','-iTCP:34005','-sTCP:LISTEN']).splitlines();assert len(ssh)==1 and ssh!=gateway
 for port in (33286,33167,33168):assert call(['lsof','-nP','-t',f'-iTCP:{port}','-sTCP:LISTEN']).splitlines()==ssh
 for kind,values in (('gateway',gateway),('ssh',ssh)):
  pid=values[0];args=call(['ps','-p',pid,'-o','command='])
  assert ('gateway/standalone.py' in args if kind=='gateway' else 'ssh -fNT -M -S /tmp/lrmm-web-ssh.' in args)
  assert '\nn'+str(ROOT)+'\n' in subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True)
  r[kind+'_pid']=int(pid);r[kind+'_lstart']=call(['ps','-p',pid,'-o','lstart='])
 ssh_listeners=call(['lsof','-nP','-a','-p',ssh[0],'-iTCP','-sTCP:LISTEN']).splitlines()
 assert len(ssh_listeners)==5 and all(any(f'127.0.0.1:{port} (LISTEN)' in line for line in ssh_listeners[1:]) for port in (34005,33286,33167,33168))
 listeners=call(['lsof','-nP','-a','-p',gateway[0],'-iTCP','-sTCP:LISTEN'])
 assert len(listeners.splitlines())==2 and '127.0.0.1:18800 (LISTEN)' in listeners
 assert subprocess.run(['lsof','-nP','-a','-p',gateway[0],'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
 def get(p):return urllib.request.urlopen('http://127.0.0.1:18800'+p,timeout=10).read()
 s=json.loads(get('/api/state'));offline(s);assert s['transport']['last_close'] is None
 import sys
 sys.path.insert(0,str(ROOT/'gateway'))
 from enchant_profiles import enchant_capability,enchant_capabilities
 assert s['enchant_capability']==enchant_capability() and s['enchant_capabilities']==enchant_capabilities()
 assert [p['material_item'] for p in s['enchant_capabilities']['profiles']]==[875,311,319,876,877,878,879,880,881]
 from synergy_upgrade import synergy_capability,synergy_capabilities
 assert s['synergy_upgrade_capability']==synergy_capability() and s['synergy_upgrade_capabilities']==synergy_capabilities()
 from shop_purchase_profile import ordinary_purchase_profile
 profile=ordinary_purchase_profile(807)
 assert s['shop_capabilities']['66']['purchase_profiles']['807']=={k:profile[k] for k in ('item','max_count','profile_id','generation')}
 old=json.loads((ROOT/'var/t1360-deployment01.json').read_text())
 paths=set(old['http_sha256'])|{'equipment-enchant-ui.js','synergy-upgrade-ui.js'}|{p.removeprefix('web/') for p in call(['git','diff','--name-only',old['source_commit'],r['source_commit'],'--','web']).splitlines()}
 http={p:sha(ROOT/'web'/p) for p in paths}
 for p,h in http.items():assert hashlib.sha256(get('/'+p)).hexdigest()==h
 r.update(offline_state=s,http_sha256=http,attested_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),startup_record_sha256=sha(START))
 put(DEPLOY,r);print(json.dumps(dict(status='attested',gateway_pid=r['gateway_pid'],ssh_pid=r['ssh_pid'],epoch=s['epoch'],backend_files=len(r['source_sha256']),cache_files=len(r['assets']),http_files=len(http),game_POSTs=0)))
