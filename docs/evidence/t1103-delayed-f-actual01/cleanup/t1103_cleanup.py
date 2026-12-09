from pathlib import Path
import datetime as dt
import hashlib,json,subprocess,shutil
root=Path('/Users/jun/Repos/lrmm-web');tree=Path('/Users/jun/.codex/worktrees/t1103/lrmm-web');dest=root/'var/milestone-archives/t1103'
old='660e1f0ef0e18ae7d9c2f0145744954eecb5fae9';integrated='b51ce52e7655168b9c79600f0336f777f1d0307c';branch='refs/heads/codex/t1103-delayed-f-live-flow'
def call(a,cwd=root):return subprocess.check_output(a,cwd=cwd,text=True).strip()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not dest.exists() and call(['git','status','--porcelain'],tree)=='' and call(['git','rev-parse','HEAD'],tree)==old
subprocess.run(['git','merge-base','--is-ancestor',integrated,'HEAD'],cwd=root,check=True)
patches=[]
for h in (old,integrated):
 p=subprocess.check_output(['git','show','--format=medium',h],cwd=root)
 patches.append(subprocess.check_output(['git','patch-id','--stable'],input=p,cwd=root).decode().split()[0])
assert patches[0]==patches[1]
users=subprocess.run(['lsof','-nP','+D',str(tree)],capture_output=True,text=True);assert users.returncode==1 and not users.stdout and not users.stderr
dest.mkdir(parents=True);files=[]
ignored=call(['git','ls-files','--others','--ignored','--exclude-standard'],tree).splitlines()
assert ignored and all(n.startswith('var/t1103/') for n in ignored)
for name in ignored:
 src=tree/name;target=dest/'files'/name;assert src.is_file() and not src.is_symlink()
 archived=root/'docs/evidence/t1103-delayed-f-actual01/delivery'/src.name
 assert sha(src)==sha(archived);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
 assert sha(target)==sha(src);files.append(dict(source=str(src),archive=str(target),sha256=sha(target)))
bundle=dest/'delivery.bundle';subprocess.run(['git','bundle','create',str(bundle),branch,'^HEAD'],cwd=root,check=True)
verify=subprocess.run(['git','bundle','verify',str(bundle)],cwd=root,capture_output=True,text=True);assert verify.returncode==0
heads=call(['git','bundle','list-heads',str(bundle)]);assert old+' '+branch in heads
prereqs=[]
with bundle.open('rb') as f:
 for line in f:
  if line==b'\n':break
  if line.startswith(b'-'):prereqs.append(line[1:].decode().split()[0])
for h in prereqs:subprocess.run(['git','merge-base','--is-ancestor',h,'HEAD'],cwd=root,check=True)
r=dict(path=str(tree),branch=branch,head=old,integrated=integrated,patch_id=patches[0],artifacts=files,bundle=str(bundle),bundle_sha256=sha(bundle),heads=heads,prerequisites=prereqs,retained_by=call(['git','rev-parse','HEAD']),verified_before=True)
(dest/'recovery.json').write_text(json.dumps(r,indent=2)+'\n')
assert call(['git','status','--porcelain'],tree)=='' and call(['git','rev-parse','HEAD'],tree)==old
subprocess.run(['git','worktree','remove',str(tree)],cwd=root,check=True)
subprocess.run(['git','update-ref','-d',branch,old],cwd=root,check=True)
assert not tree.exists() and sha(bundle)==r['bundle_sha256']
subprocess.run(['git','bundle','verify',str(bundle)],cwd=root,capture_output=True,check=True)
r.update(status='removed_after_verified_archive',removed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),verified_after=True)
(dest/'cleanup.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(dict(status=r['status'],artifacts=len(files),bundle_sha256=r['bundle_sha256'])))
