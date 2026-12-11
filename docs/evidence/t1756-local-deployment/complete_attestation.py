from pathlib import Path
import json,hashlib,urllib.request,datetime,importlib.util
R=Path.cwd();p=R/'var/t1756-deployment01.json';r=json.loads(p.read_text());old=json.loads((R/'var/t1603-deployment01.json').read_text());missing=set(old['http_sha256'])-set(r['http_sha256']);assert missing=={'battle-feedback.js'}
for name in missing:
 h=hashlib.sha256((R/'web'/name).read_bytes()).hexdigest();assert h==old['http_sha256'][name]
 assert hashlib.sha256(urllib.request.urlopen('http://127.0.0.1:18800/'+name,timeout=10).read()).hexdigest()==h
 r['http_sha256'][name]=h
spec=importlib.util.spec_from_file_location('fresh_new_runtime',R/'var/t1082_observe_slot2.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
s=m.local(r,expected_purpose='T1756 reviewed BA03 capture; own loopback only');assert s['epoch']==963 and s['transport']['last_close']is None
r.update(attested_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),offline_state=s,previous_attestation_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),http_set_correction='Preserve previously attested battle-feedback.js in inherited HTTP coverage')
out=R/'var/t1756-deployment02.json';assert not out.exists();out.write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(dict(status='complete_http_set_attested',gateway_pid=r['gateway_pid'],ssh_pid=r['ssh_pid'],epoch=s['epoch'],backend_files=len(r['source_sha256']),cache_files=len(r['assets']),http_files=len(r['http_sha256']),game_POSTs=0)))
