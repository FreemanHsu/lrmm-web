from pathlib import Path
import json,hashlib,datetime,importlib.util
r=Path('/Users/jun/Repos/lrmm-web');read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('t1360_release_wrapper',r/'var/t1360_counter_learning.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
report=read(r/'var/t1360-learning01/report.json');audit=read(r/'var/t1360-learning01/root-audit.json');runtime=read(m.RUNTIME);lease=read(m.LEASE)
assert lease['owner']=='root' and lease['status']=='active' and lease['phase']=='learning3' and lease['slot']==2
assert report['status']=='passed' and report['normal_close_verified'] and report['source_hashes_stable'] and not report['errors']
assert audit['status']=='root_single3_actual_verified' and audit['report_sha256']==sha(r/'var/t1360-learning01/report.json') and audit['raw_sha256']==report['raw_sha256']==sha(r/'var/t1360-learning01/packets.ndjson')
assert m.sources()[1]==runtime['driver_source_sha256']==report['source_sha256']
s=m.attest(runtime);assert all(s[k]==report['terminal_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
lease.update(status='released',released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),normal_close_verified=True,offline_epoch=s['epoch'],report_sha256=audit['report_sha256'],raw_sha256=audit['raw_sha256'],root_audit_sha256=sha(r/'var/t1360-learning01/root-audit.json'),source_files_verified=len(report['source_sha256']),actual_learning_count=1,actual_gp_spent=4000,actual_sp_spent=0)
m.put(r/'var/t1360-lease01.json',lease);m.put(r/'var/t1360-offline-after01.json',s)
print(json.dumps({'status':'released','offline_epoch':s['epoch'],'source_files_verified':len(report['source_sha256']),'new_game_POSTs':0}))
