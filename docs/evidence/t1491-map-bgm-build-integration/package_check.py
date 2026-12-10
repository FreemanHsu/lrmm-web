from pathlib import Path
import gzip,hashlib,io,json,tarfile
R=Path.cwd();B=R/'var/t1491';S=R/'var/t1483/build02'
expected=json.loads((B/'new-cache-entries.json').read_text())
def build():
 o=io.BytesIO()
 with tarfile.open(fileobj=o,mode='w',format=tarfile.USTAR_FORMAT) as tar:
  for name,meta in sorted(expected.items()):
   data=(S/Path(name).name).read_bytes()
   assert len(data)==meta['bytes'] and hashlib.sha256(data).hexdigest()==meta['sha256']
   i=tarfile.TarInfo(name);i.size=len(data);i.mode=0o644;i.mtime=0;i.uid=i.gid=0;i.uname=i.gname=''
   tar.addfile(i,io.BytesIO(data))
 return gzip.compress(o.getvalue(),mtime=0)
a,b=build(),build();assert a==b
p=B/'map-bgm-cache.tar.gz';p.write_bytes(a)
with tarfile.open(fileobj=io.BytesIO(a),mode='r:gz') as t:
 assert t.getnames()==sorted(expected)
 for m in t.getmembers():
  assert m.isfile() and not m.name.startswith('/') and '..' not in Path(m.name).parts
  raw=t.extractfile(m).read();assert hashlib.sha256(raw).hexdigest()==expected[m.name]['sha256']
result={'status':'two_local_packages_byte_identical','sha256':hashlib.sha256(a).hexdigest(),'bytes':len(a),'members':expected,'fixed_tar_headers':True,'gzip_mtime':0,'scope':'three new outputs only; not full 282 cache export'}
(B/'package-checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
