import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
ROOT=Path('/Users/jun/Repos/lrmm-web')
def call(args,cwd=ROOT):return subprocess.check_output(args,cwd=cwd,text=True).strip()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,r):p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
r=json.loads(Path('/private/tmp/t1104-cleanup-review/report.json').read_text())
results=[]
for t in r['trees']:
 path=Path(t['path']);dest=ROOT/'var/milestone-archives'/t['task']
 assert path.is_dir() and not dest.exists()
 assert call(['git','status','--porcelain'],path)=='' and call(['git','rev-parse','HEAD'],path)==t['head']
 for c in t['commits']:
  subprocess.run(['git','merge-base','--is-ancestor',c['main_equivalent'],'HEAD'],cwd=ROOT,check=True)
  ids=[]
  for h in (c['original'],c['main_equivalent']):
   patch=subprocess.check_output(['git','show','--format=medium',h],cwd=ROOT)
   ids.append(subprocess.check_output(['git','patch-id','--stable'],input=patch,cwd=ROOT).decode().split()[0])
  assert ids==[c['patch_id']]*2
 usage=subprocess.run(['lsof','-nP','+D',str(path)],capture_output=True,text=True)
 assert usage.returncode==1 and not usage.stdout and not usage.stderr
 dest.mkdir(parents=True)
 mapping=[]
 for f in t['artifacts']:
  src=path/f['path'];out=dest/'files'/f['path']
  assert src.is_file() and not src.is_symlink() and sha(src)==f['sha256']
  out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out)
  assert sha(out)==f['sha256'];mapping.append(dict(source=str(src),archive=str(out),sha256=f['sha256'],bytes=out.stat().st_size))
 bundle=dest/'delivery.bundle'
 subprocess.run(['git','bundle','create',str(bundle),t['branch'],'^'+r['main_head']],cwd=ROOT,check=True)
 verify=subprocess.run(['git','bundle','verify',str(bundle)],cwd=ROOT,capture_output=True,text=True)
 assert verify.returncode==0
 heads=call(['git','bundle','list-heads',str(bundle)])
 assert t['head']+' '+t['branch'] in heads
 prerequisites=[]
 with bundle.open('rb') as f:
  for line in f:
   if line==b'\n':break
   if line.startswith(b'-'):prerequisites.append(line[1:].decode().split()[0])
 for h in prerequisites:subprocess.run(['git','merge-base','--is-ancestor',h,r['main_head']],cwd=ROOT,check=True)
 out=dict(task=t['task'],path=str(path),branch=t['branch'],head=t['head'],integrated_commits=t['commits'],
  bundle=str(bundle),bundle_sha256=sha(bundle),heads=heads,prerequisites=prerequisites,prerequisite_retained_by=r['main_head'],
  verification=dict(stdout=verify.stdout,stderr=verify.stderr),artifacts=mapping,
  generated_cache=t['generated_cache'],generated_cache_files=t['generated_cache_files'],
  review_sha256=sha('/private/tmp/t1104-cleanup-review/report.json'),archived_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),status='archived_verified_not_removed')
 put(dest/'recovery.json',out);results.append(out)
put(ROOT/'var/t1104-archive-summary.json',results)
print(json.dumps(dict(status='archived_verified_not_removed',trees=len(results),artifacts=sum(len(v['artifacts']) for v in results))))
