"""T1519 local copy/member verification only; never imports execution sources."""
from pathlib import Path
import hashlib,json,shutil,tarfile
R=Path(__file__).resolve().parents[3]
A=R/'docs/evidence/t1516-owner-pet-shield-completed-recovery';C=R/'docs/evidence/t1513-owner-pet-shield-recovery-wrapper'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  while b:=f.read(1024*1024):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def copy(src,dst):
 assert src.is_file()and not src.is_symlink()
 if dst.exists():assert sha(src)==sha(dst),'Existing archive differs'
 else:shutil.copyfile(src,dst)
 assert sha(src)==sha(dst)
 return dict(source=str(src.relative_to(R)),destination=str(dst.relative_to(R)),bytes=src.stat().st_size,sha256=sha(src))
D=R/'var/t1516-completed01';r=read(D/'report.json');audit=read(D/'root-audit.json');pins=read(R/'var/t1516-pins.json');lease=read(R/'var/t1516-lease01.json')
assert r['status']=='observed_requires_root_review'and r['errors']==[] and lease['status']=='released'and lease['offline_epoch']==892
assert sha(D/'report.json')==audit['report_sha256']==lease['report_sha256']
assert sha(D/'packets.ndjson')==r['raw_sha256']==audit['raw_sha256']==lease['raw_sha256']
assert sha(D/'root-audit.json')==lease['audit_sha256']
assert sha(D/'execution-sources.tar.gz')==audit['archive_sha256']
opaque=r['opaque_evidence_sha256'];assert opaque==audit['opaque_evidence_sha256']=={p:h for p,h in pins.items()if p.endswith('.tar.gz')}
for p,h in opaque.items():assert sha(R/p)==h
assert len(r['source_sha256'])==604 and len((D/'packets.ndjson').read_bytes().splitlines())==140
with tarfile.open(D/'execution-sources.tar.gz','r:gz')as tf:
 members=tf.getmembers();assert len(members)==604 and len({x.name for x in members})==604
 assert {x.name for x in members}==set(r['source_sha256'])
 assert not any(x.name.endswith('.tar.gz')for x in members)
 for m in members:
  assert m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts
  assert not any(x in m.name.lower()for x in ('system.dat','credentials.json','.env','id_rsa','id_ed25519'))
  assert hashlib.sha256(tf.extractfile(m).read()).hexdigest()==r['source_sha256'][m.name]
 for p,h in pins.items():
  if p not in opaque:assert r['source_sha256'].get(p)==h,'Non-opaque pin missing from actual source closure'
manifest=[]
for p in sorted((R/'var/t1513').iterdir()):
 assert p.is_file()and not p.is_symlink();manifest.append(copy(p,C/p.name))
for p in sorted(D.iterdir()):
 assert p.is_file()and not p.is_symlink();manifest.append(copy(p,A/p.name))
for name in ('var/t1516_completed.py','var/t1516_root_audit.py','var/t1516-pins.json','var/t1516-runtime01.json','var/t1516-lease01-active.json','var/t1516-lease01.json'):
 manifest.append(copy(R/name,A/Path(name).name))
(A/'copy-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
external=[dict(path=p,sha256=h,bytes=(R/p).stat().st_size,copied=False,reason='opaque historical evidence; retained original, no recursive nesting')for p,h in opaque.items()]
(A/'external-evidence.json').write_text(json.dumps(external,indent=2)+'\n')
checks=dict(status='local_archive_copy_and_exact_member_sha_verified',actual_source_members=604,raw_rows=140,all_nonopaque_pins_in_source_archive=True,
 no_opaque_tar_member=True,opaque_original_sha_verified=True,new_tar_bytes=(D/'execution-sources.tar.gz').stat().st_size,
 copies=len(manifest),copied_bytes=sum(v['bytes']for v in manifest),originals_retained=True,independent_T1518_status='in_progress_not_claimed',
 raw_utc_start=r['clock_start']['utc'],raw_utc_end=r['clock_end']['utc'],elapsed_monotonic_seconds=(r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000,
 lease_status=lease['status'],offline_epoch=892,no_live_or_SQL_called=True)
(A/'archive-checks.json').write_text(json.dumps(checks,indent=2)+'\n');print(json.dumps(checks,indent=2))
