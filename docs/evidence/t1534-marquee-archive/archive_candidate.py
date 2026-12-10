"""T1534 local-only byte archive; no gameplay/audit wrapper imports or tests."""
from pathlib import Path,PurePosixPath
import gzip,hashlib,json,tarfile
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1534';CANDIDATE=OUT/'candidate'
sha=lambda data:hashlib.sha256(data).hexdigest()
def read(path):return json.loads((ROOT/path).read_text())
def write(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
# Closed source directories; never recurse through any research/cache/credential tree.
DIRECTORIES={
 'var/t1526':'docs/evidence/t1526-marquee-movement-assets',
 'var/t1528':'docs/evidence/t1528-marquee-predecessor',
 'var/t1531':'docs/evidence/t1531-marquee-root-review',
 'var/t1530':'docs/evidence/t1530-marquee-preparation',
 'var/t1530-marquee01':'docs/evidence/t1530-marquee-unstarted01',
 'var/t1530-marquee02':'docs/evidence/t1530-marquee-actual02',
}
EXTERNAL='var/t1530-marquee01/execution-sources.tar.gz'
FILES=['var/t1530_marquee.py','var/t1530_marquee02.py','var/t1530-pins.json','var/t1530-pins02.json',
 'var/t1530-runtime01.json','var/t1530-runtime02.json','var/t1530-lease01-active.json','var/t1530-lease01.json',
 'var/t1530-lease02-active.json','var/t1530-lease02.json']
source_targets={}
for src,dest in DIRECTORIES.items():
 for p in sorted((ROOT/src).rglob('*')):
  assert not p.is_symlink(),str(p)
  if p.is_file() and str(p.relative_to(ROOT))!=EXTERNAL:source_targets[str(p.relative_to(ROOT))]=str(Path(dest)/p.relative_to(ROOT/src))
for src in FILES:
 assert (ROOT/src).is_file() and not (ROOT/src).is_symlink(),src
 source_targets[src]=str(Path('docs/evidence/t1530-marquee-preparation')/Path(src).name)
entries=[];targets=set()
for src,dest in sorted(source_targets.items()):
 data=(ROOT/src).read_bytes();binary=src.endswith(('.png','.tar.gz'))
 if binary:
  if src.endswith('.png'):assert data[:8]==b'\x89PNG\r\n\x1a\n',src
  else:assert src=='var/t1530-marquee02/execution-sources.tar.gz',src
  packed=data;encoding='identity'
 else:
  assert Path(src).suffix in('.py','.js','.md','.json','.log','.txt','.ndjson'),src
  data.decode('utf-8');packed=gzip.compress(data,compresslevel=9,mtime=0);dest+='.gz';encoding='gzip'
 assert dest not in targets;targets.add(dest)
 p=CANDIDATE/dest;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(packed)
 restored=gzip.decompress(p.read_bytes())if encoding=='gzip'else p.read_bytes()
 assert restored==data,src
 entries.append(dict(source=src,source_bytes=len(data),source_sha256=sha(data),target=dest,encoding=encoding,target_bytes=len(packed),target_sha256=sha(packed),decoded_sha256=sha(restored)))
external_data=(ROOT/EXTERNAL).read_bytes()
external=dict(source=EXTERNAL,source_bytes=len(external_data),source_sha256=sha(external_data),included=False,
 reason='01未启动的重复执行源归档仅留原件及外部SHA引用；本候选没有完整打包01源码tar，不能称自足恢复包。')
report=read('var/t1530-marquee02/report.json');runtime=read('var/t1530-runtime02.json');audit=read('var/t1530-marquee02/root-audit.json')
archive_path=ROOT/'var/t1530-marquee02/execution-sources.tar.gz'
assert sha(archive_path.read_bytes())==audit['archive_sha256']
assert report['source_sha256']==runtime['driver_source_sha256'];assert len(report['source_sha256'])==630
members={};nested=[];total=0
with tarfile.open(archive_path,'r:gz')as tar:
 for member in tar:
  path=PurePosixPath(member.name)
  assert member.isfile() and not path.is_absolute() and '..' not in path.parts and member.name not in members,member.name
  assert member.name in report['source_sha256'],member.name
  if member.name.endswith(('.tar','.tar.gz','.tgz')):nested.append(member.name)
  f=tar.extractfile(member);h=hashlib.sha256();n=0
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk);n+=len(chunk)
  assert n==member.size and h.hexdigest()==report['source_sha256'][member.name],member.name
  members[member.name]=dict(bytes=n,sha256=h.hexdigest());total+=n
assert set(members)==set(report['source_sha256']) and not nested
for name,key in [('var/t1530-marquee02/report.json','report_sha256'),('var/t1530-marquee02/packets.ndjson','raw_sha256')]:assert sha((ROOT/name).read_bytes())==audit[key]
assert len((ROOT/'var/t1530-marquee02/packets.ndjson').read_text().splitlines())==76
assert read('var/t1530-lease01.json')['status']==read('var/t1530-lease02.json')['status']=='released'
assert read('var/t1530-marquee01/not-started-audit.json')['archive_sha256']==external['source_sha256']
assert read('var/t1530-marquee01/not-started-audit.json')['game_POSTs']==0
for e in entries:assert sha((ROOT/e['source']).read_bytes())==e['source_sha256'],e['source']
assert sha((ROOT/EXTERNAL).read_bytes())==external['source_sha256']
opaque=[dict(source=p,sha256=h,included_as_separate_archive=False,role='原report已固定的不透明历史证据；本次仅保留原reference，不递归复制')for p,h in report['opaque_evidence_sha256'].items()]
write(OUT/'archive-mapping.json',dict(status='candidate_byte_archive_verified_independent_actual_review_pending',entries=entries,external=[external],opaque_history_references=opaque))
write(OUT/'execution-members.json',dict(source=str(archive_path.relative_to(ROOT)),sha256=sha(archive_path.read_bytes()),member_count=len(members),uncompressed_member_bytes=total,nested_archives=nested,members=members))
write(OUT/'target-manifest.json',{e['target']:e['target_sha256']for e in entries})
write(OUT/'checks.json',dict(status='archive_bytes_verified_not_gameplay_reaudit',included_files=len(entries),text_gzip=sum(e['encoding']=='gzip'for e in entries),original_png=sum(e['source'].endswith('.png')for e in entries),included_execution_tar=1,external_execution_tar=[external],source_bytes=sum(e['source_bytes']for e in entries),candidate_bytes=sum(e['target_bytes']for e in entries),all_roundtrip_exact=True,all_sources_unchanged=True,tar_members=630,tar_member_sha_match_report_and_runtime=True,nested_archives=0,original_report_status=report['status'],original_errors=report['errors'],root_audit_status=audit['status'],independent_T1533_status='pending_not_claimed',tests_rerun=False))
print(json.dumps({k:v for k,v in read('var/t1534/checks.json').items()if k not in('external_execution_tar',)},ensure_ascii=False,indent=2))
