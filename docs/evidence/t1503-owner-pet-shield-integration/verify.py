"""Read-only archive verification; no source execution, network or game calls."""
from pathlib import Path
import gzip,hashlib,json
BASE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
m=json.loads((BASE/'archive-manifest.json').read_text())
for row in m['records']:
 p=BASE/row['archive'];encoded=p.read_bytes()
 assert len(encoded)==row['archive_bytes'] and sha(encoded)==row['archive_sha256'],str(p)
 raw=gzip.decompress(encoded) if row['encoding']=='gzip' else encoded
 assert len(raw)==row['bytes'] and sha(raw)==row['sha256'],str(p)
result=json.loads((BASE/'default/result.json').read_text());start=json.loads((BASE/'default/start.json').read_text())
assert result['exit_code']==0 and result['head_stable'] and result['source_hashes_stable']
assert result['source_count']==len(start['source_sha256'])==1885
assert sha(gzip.decompress((BASE/'default/default.log.gz').read_bytes()))==result['log_sha256']
for name,count in [('shield01',16),('shield-old201',14)]:
 d=BASE/('browser-'+name);r=json.loads((d/'report.json').read_text())
 assert r['status']=='passed' and len(r['checks'])==count and not r['errors'] and not r['forbidden']
 assert r['actual_server_receipts'] is False and r['synthetic_events'] is True
 for name,h in r['screenshots'].items():assert sha((d/name).read_bytes())==h
print(f"Verified {len(m['records'])} original-byte archives; default exit0/1885 sources; browser16+14 and4 screenshot hashes. No live actions.")
