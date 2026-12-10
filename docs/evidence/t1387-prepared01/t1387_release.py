from pathlib import Path
import json,hashlib,datetime,importlib.util
r=Path('/Users/jun/Repos/lrmm-web');read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('t1387_release_wrapper',r/'var/t1387_dye807_prepared.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
out=r/'var/t1387-dye807-prepared01';j=read(out/'report.json');audit=read(out/'root-audit.json');runtime=read(m.RUNTIME);lease=read(m.LEASE)
assert lease['owner']=='root' and lease['status']=='active' and lease['slot']==2 and lease['phase']=='dye807-prepared'
assert j['status']=='passed' and j['normal_close_verified'] and j['ended_offline'] and j['source_hashes_stable'] and not j['errors']
assert audit['status']=='root_prepared807_actual_verified' and audit['report_sha256']==sha(out/'report.json') and audit['raw_sha256']==j['raw_sha256']==sha(out/'packets.ndjson')
assert m.sources()[1]==runtime['driver_source_sha256']==j['source_sha256']
s=m.attest(runtime);assert all(s[k]==j['terminal_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
lease.update(status='released',released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),normal_close_verified=True,offline_epoch=s['epoch'],report_sha256=sha(out/'report.json'),raw_sha256=j['raw_sha256'],root_audit_sha256=sha(out/'root-audit.json'),actual_purchase_count=0,actual_gp_spent=0,actual_dye_count=1,actual_resync_count=1,no_repurchase=True)
m.put(r/'var/t1387-lease01.json',lease);m.put(r/'var/t1387-offline-after01.json',s)
print(json.dumps({'status':'released','offline_epoch':s['epoch'],'purchase_count':0,'dye_count':1,'source_count':len(j['source_sha256']),'new_game_POSTs':0}))
