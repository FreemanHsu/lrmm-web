from pathlib import Path
import json,subprocess,hashlib
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1107-delayed-f-actual-review');SNAP=OUT/'source'
r=json.loads((ROOT/'var/t1103-actual01/report.json').read_text());runtime=json.loads((ROOT/'var/t1103-runtime01.json').read_text())
def digest(b):return hashlib.sha256(b).hexdigest()
def blobs(commit,paths):
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines())
 names=sorted(set(paths)&tracked);data=subprocess.check_output(['git','cat-file','--batch'],cwd=ROOT,input=''.join(commit+':'+n+'\n' for n in names).encode());cursor=0;out={}
 for n in names:
  end=data.index(b'\n',cursor);h=data[cursor:end].split();assert h[1]==b'blob';size=int(h[2]);cursor=end+1;out[n]=data[cursor:cursor+size];cursor+=size+1
 assert cursor==len(data);return out
snapshot=blobs(r['source_commit'],r['source_sha256']);checks=[]
for name,expected in r['source_sha256'].items():
 origin='git_blob' if name in snapshot else 'frozen_untracked_file';payload=snapshot.get(name)
 if payload is None:payload=(ROOT/name).read_bytes()
 assert digest(payload)==expected,(name,origin,expected,digest(payload))
 dest=SNAP/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(payload)
 current=digest((ROOT/name).read_bytes()) if (ROOT/name).exists() else None
 checks.append(dict(path=name,source=origin,sha256=expected,current_matches=current==expected))
assert r['source_sha256']==runtime['driver_source_sha256']
backend=blobs(runtime['source_commit'],runtime['source_sha256'])
for name,expected in runtime['source_sha256'].items():assert digest(backend.get(name,(ROOT/name).read_bytes()))==expected,(name,'backend')
result=dict(driver_commit=r['source_commit'],backend_commit=runtime['source_commit'],source_count=len(checks),tracked=sum(q['source']=='git_blob' for q in checks),frozen_untracked=sum(q['source']!='git_blob' for q in checks),current_changes=[q['path'] for q in checks if not q['current_matches']],backend_count=len(backend),checks=checks)
(OUT/'source-audit.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k!='checks'})

# Known pure import support, outside537 source map; independently commit pinned.
p="gateway/cipher-table.json"
b=subprocess.check_output(["git","show",r["source_commit"]+":"+p],cwd=ROOT)
(SNAP/p).write_bytes(b)
(OUT/"offline-support.json").write_text(json.dumps({p:dict(commit=r["source_commit"],sha256=digest(b))},indent=2)+"\n")
