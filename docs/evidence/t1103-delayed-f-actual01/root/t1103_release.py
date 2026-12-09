from pathlib import Path
import datetime as dt
import hashlib
import importlib.util
import json
import sys
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('t1103_release_root',Path('var/t1103_root_runner.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
r=m.read(m.OUT/'report.json');runtime=m.read(m.RUNTIME);lease=m.read(m.LEASE)
assert r['normal_close_verified'] is True and r['ended_offline'] is True and r['source_hashes_stable'] is True and not r['errors'] and not r.get('cleanup_error')
assert m.sources()[1]==runtime['driver_source_sha256']==r['source_sha256']
s=m.loading.local(runtime,expected_purpose=m.DEPLOY_PURPOSE)
assert all(s[k]==r['terminal_state'][k] for k in ('epoch','retry','phase','ready','connected','world','pending','transport','latest'))
m.put(Path('var/t1103-offline-after01.json'),s)
lease.update(status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),ended_offline_epoch=s['epoch'],normal_close_verified=True,
 report_sha256=m.sha(m.OUT/'report.json'),packets_sha256=m.sha(m.OUT/'packets.ndjson'),source_files_verified=len(r['source_sha256']),
 actual_paths=[q['path'] for q in r['requests']],actual_quantity_bought=r['quantity_bought'],actual_gp_spent=r['total_price'],
 actual_use=1,actual_moves=0,root_review_status='pending_original_packet_audit')
m.put(Path('var/t1103-lease01.json'),lease)
print(json.dumps(dict(status='released',offline_epoch=s['epoch'],source_files=len(r['source_sha256']),normal_close=True)))
