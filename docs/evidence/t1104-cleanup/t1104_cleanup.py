import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
ROOT=Path('/Users/jun/Repos/lrmm-web')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(a,cwd=ROOT):return subprocess.check_output(a,cwd=cwd,text=True).strip()
rows=json.loads((ROOT/'var/t1104-archive-summary.json').read_text());out=[]
for r in rows:
 p=Path(r['path']);bundle=Path(r['bundle'])
 assert p.is_dir() and call(['git','rev-parse','HEAD'],p)==r['head'] and call(['git','status','--porcelain'],p)==''
 assert sha(bundle)==r['bundle_sha256']
 subprocess.run(['git','bundle','verify',str(bundle)],cwd=ROOT,check=True,capture_output=True)
 for h in r['prerequisites']:subprocess.run(['git','merge-base','--is-ancestor',h,'HEAD'],cwd=ROOT,check=True)
 for item in r['artifacts']:assert sha(item['archive'])==item['sha256'] and sha(item['source'])==item['sha256']
 users=subprocess.run(['lsof','-nP','+D',str(p)],capture_output=True,text=True)
 assert users.returncode==1 and not users.stdout and not users.stderr
 # Non-forced worktree removal only after complete ignored-delivery archiving.
 subprocess.run(['git','worktree','remove',str(p)],cwd=ROOT,check=True)
 assert not p.exists()
 subprocess.run(['git','update-ref','-d',r['branch'],r['head']],cwd=ROOT,check=True)
 assert sha(bundle)==r['bundle_sha256']
 subprocess.run(['git','bundle','verify',str(bundle)],cwd=ROOT,check=True,capture_output=True)
 item=dict(task=r['task'],path=str(p),branch=r['branch'],original_head=r['head'],bundle_sha256=sha(bundle),
  status='removed_after_verified_archive',removed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
 (bundle.parent/'cleanup.json').write_text(json.dumps(item,ensure_ascii=False,indent=2)+'\n');out.append(item)
(ROOT/'var/t1104-cleanup-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status='removed_after_verified_archive',trees=len(out))))
