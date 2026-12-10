from pathlib import Path
import datetime,hashlib,json,subprocess,urllib.request
R=Path('/Users/jun/Repos/lrmm-web');oldpath=R/'var/t1455-static-delivery01.json';D=R/'var/t1464-static-delivery01.json';assert not D.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=json.loads(oldpath.read_text());head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert all(sha(R/n)==h for n,h in old['source_sha256'].items())
assert subprocess.call(['git','diff','--quiet',old['source_commit'],head,'--','gateway'],cwd=R)==0
for key in ('gateway','ssh'):
 pid=str(old[key+'_pid']);assert subprocess.check_output(['ps','-p',pid,'-o','lstart='],text=True).strip()==old[key+'_lstart']
 assert '\nn'+str(R)+'\n' in subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True)
lines=subprocess.check_output(['lsof','-nP','-a','-p',str(old['gateway_pid']),'-iTCP','-sTCP:LISTEN'],text=True).splitlines();assert len(lines)==2 and '127.0.0.1:18800 (LISTEN)'in lines[1]
assert subprocess.run(['lsof','-nP','-a','-p',str(old['gateway_pid']),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
ssh=subprocess.check_output(['lsof','-nP','-a','-p',str(old['ssh_pid']),'-iTCP','-sTCP:LISTEN'],text=True).splitlines();assert len(ssh)==5
for port in (34005,33286,33167,33168):assert any('127.0.0.1:'+str(port)+' (LISTEN)'in line for line in ssh[1:])
manifest=json.loads((R/'assets-manifest.json').read_text())['files']
for n,v in manifest.items():assert (R/'web'/n).stat().st_size==v['bytes']and sha(R/'web'/n)==v['sha256']
for n,v in old['assets'].items():assert v==manifest[n]
paths=set(old['http_sha256'])|{'index.html','world-player.js','play-shell.js','world-map-ui.js','world-map-ui.css','world-map/world-map-assets.js','world-map/world-map.png','world-map/manifest.json'};http={}
for n in sorted(paths):
 b=urllib.request.urlopen('http://127.0.0.1:18800/'+n,timeout=10).read();h=hashlib.sha256(b).hexdigest();assert h==sha(R/'web'/n);http[n]=h
s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=10));prior=json.loads((R/'var/t1449-selected-save01-offline-after.json').read_text())
assert all(s[k]==prior[k]for k in ('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'))
record=dict(old,purpose='T1464 reviewed original M world map static delivery; unchanged backend and own loopback only',source_commit=head,backend_source_commit=old['backend_source_commit'],manifest_sha256=sha(R/'assets-manifest.json'),assets=manifest,http_sha256=http,offline_state=s,attested_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),delivery_mode='static_files_only_same_process',predecessor_deployment_sha256=sha(oldpath),verifier_sha256=sha(Path(__file__)),gateway_restarted=False,game_POSTs=0)
D.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print({'status':'static_delivery_verified','backend_commit':old['backend_source_commit'][:8],'static_commit':head[:8],'backend_files':len(old['source_sha256']),'cache_files':len(manifest),'HTTP_files':len(http),'offline_epoch':s['epoch'],'gateway_restarted':False,'game_POSTs':0})
