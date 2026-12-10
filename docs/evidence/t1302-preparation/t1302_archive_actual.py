from pathlib import Path
import gzip,hashlib,json,shutil,tarfile
import sys
assert sys.argv[1:] in (['acquire'],['prepared'])
mode=sys.argv[1];root=Path.cwd();src=root/('var/t1302-'+mode+'01');dest=root/('docs/evidence/t1302-'+mode+'01');assert not dest.exists();dest.mkdir();actual=dest/'actual';actual.mkdir()
r=json.loads((src/'report.json').read_text());assert r['normal_close_verified'] and r['source_hashes_stable'] and not r['root_action_required']
for p in src.iterdir():
 if p.suffix in ('.json','.ndjson'):
  with gzip.GzipFile(filename=str(actual/(p.name+'.gz')),mode='wb',mtime=0) as f:f.write(p.read_bytes())
 else:shutil.copy2(p,actual/p.name)
for name in ('t1302-'+mode+'01-runtime.json','t1302-'+mode+'01-lease-active.json','t1302-'+mode+'01-prepare.log','t1302-'+mode+'01-execution.log','t1302_root_runner.py','t1201_cross_entry.py'):
 shutil.copy2(root/'var'/name,dest/name)
with tarfile.open(dest/'execution-sources.tar.gz','w:gz') as tar:
 for name,h in r['source_sha256'].items():
  p=root/name;assert hashlib.sha256(p.read_bytes()).hexdigest()==h;tar.add(p,arcname=name,recursive=False)
with tarfile.open(dest/'execution-sources.tar.gz','r:gz') as tar:
 assert set(tar.getnames())==set(r['source_sha256'])
 for name,h in r['source_sha256'].items():assert hashlib.sha256(tar.extractfile(name).read()).hexdigest()==h
(dest/'README.md').write_text('T1279 '+mode+' 原始执行结果与完整执行源归档；原报告保持，根审结论另附。\n')
(dest/'sha256.json').write_text(json.dumps({str(p.relative_to(dest)):hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*') if p.is_file()},indent=2)+'\n')
print(json.dumps({'archived':True,'sources':len(r['source_sha256']),'raw_rows':len((src/'packets.ndjson').read_text().splitlines()),'original_status':r['status']}))
