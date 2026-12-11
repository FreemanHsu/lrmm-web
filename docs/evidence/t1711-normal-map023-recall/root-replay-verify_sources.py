from pathlib import Path
import json,hashlib,tarfile
R=Path.cwd();P=R/'var/t1711-growth01';r=json.loads((P/'report.json').read_text())
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(P/'packets.ndjson')==r['raw_sha256']
with tarfile.open(P/'execution-sources.tar.gz')as tf:
 ms=tf.getmembers();assert len(ms)==len({m.name for m in ms})==len(r['source_sha256'])==616
 assert {m.name for m in ms}==set(r['source_sha256'])
 for m in ms:
  assert m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts
  with tf.extractfile(m)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==r['source_sha256'][m.name]
  assert sha(R/m.name)==r['source_sha256'][m.name],m.name
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256']and sha(R/p)==h
assert r['status']=='failed'and r['failure']['message']=='Recall-only active208 changes require natural BD'
assert r['source_hashes_stable']and r['normal_close_verified']and r['within_root_budget']and not r['errors']
a=dict(status='original616_sources_and_raw_verified',report_sha256=sha(P/'report.json'),raw_sha256=sha(P/'packets.ndjson'),source_archive_sha256=sha(P/'execution-sources.tar.gz'),count=616,opaque=r['opaque_evidence_sha256'],original_failure=r['failure'])
(R/'var/t1711/root-replay/sources.json').write_text(json.dumps(a,indent=2)+'\n');print('Original616 sources/raw/four opaque archives verified; no game actions')
