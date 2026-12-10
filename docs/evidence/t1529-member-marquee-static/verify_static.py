"""Existing own loopback runtime, read-only frontend delivery. Never restart or login."""
from pathlib import Path
import hashlib,json,subprocess,urllib.request,datetime,importlib.util,sys
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1529';sys.dont_write_bytecode=True
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=read(R/'var/t1507-deployment01.json');original=sha(R/'var/t1507-deployment01.json')
assert not(O/'delivery.json').exists()
for name in ('t1509','t1516'):assert read(R/f'var/{name}-lease01.json')['status']=='released'
# Only currently served static files change; backend/process/start/cache provenance stays original.
paths=set(d['http_sha256'])|{'member-selection-ui.js','member-marquee.js','index.html','world-player.js'}
prior=dict(d['http_sha256']);d['http_sha256']={p:sha(R/'web'/p)for p in sorted(paths)}
spec=importlib.util.spec_from_file_location('t1529_existing_loading',R/'var/t1082_observe_slot2.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
s=m.local(d,expected_purpose='T1507 reviewed owner7 level5 to own active pet; own loopback only')
t=read(R/'var/t1516-completed01/offline-after.json')
for k in ('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'):assert s[k]==t[k],k
assert s['epoch']==892 and s['transport']['last_close']==dict(epoch=891,complete=True,roles=['login','manager','zone'])
for kind in ('gateway','ssh'):
 command=subprocess.check_output(['ps','-p',str(d[kind+'_pid']),'-o','command='],text=True)
 assert ('gateway/standalone.py' in command if kind=='gateway' else 'ssh -fNT -M -S /tmp/lrmm-web-ssh.' in command)
# Never emit command arguments or config.
after=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=10))
for k in ('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'):assert after[k]==s[k],k
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
d.update(static_delivery_verified_utc=now,static_delivery_parent_sha256=original,offline_state=after,
 static_execution_source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
 static_source_changes={p:{'before':prior.get(p),'after':h}for p,h in d['http_sha256'].items()if prior.get(p)!=h},
 static_only=True,game_POSTs=0,service_restarted=False,actual_marquee_movement_verified=False)
for name,obj in [('delivery.json',d),('offline-after.json',after)]:
 (O/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status='static_delivery_verified',backend_files=len(d['source_sha256']),cache_files=len(d['assets']),http_files=len(d['http_sha256']),offline_epoch=after['epoch'],game_POSTs=0,service_restarted=False)))
