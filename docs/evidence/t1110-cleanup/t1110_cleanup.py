"""Archive verified stopped deliveries; only non-force removal after exact checks."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
root=Path('/Users/jun/Repos/lrmm-web')
tasks=[('t1111','codex/t1111-bulk-revive-intent','399ad61eb36ec970e989f5b58b2e74a7388174f8',[('399ad61e','da96da2b')]),('t1112','codex/t1112-bulk-revive-session','d709cd660c95a730c8bcdcd653d19913141a6115',[('1afed037','da96da2b'),('d709cd66','dc891efe')]),('t1113','codex/t1113-bulk-revive-ui','2d3fe781891914565ddfd9fba55605f6d1509dec',[('2d3fe781','b8507617')])]
def call(a,cwd=root):return subprocess.check_output(a,cwd=cwd,text=True).strip()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
results=[]
for tid,branch,head,pairs in tasks:
 tree=Path('/Users/jun/.codex/worktrees')/tid/'lrmm-web';dest=root/'var/milestone-archives'/tid;ref='refs/heads/'+branch
 assert tree.is_dir() and not dest.exists()
 assert call(['git','status','--porcelain'],tree)=='' and call(['git','rev-parse','HEAD'],tree)==head
 assert call(['git','rev-parse','--abbrev-ref','HEAD'],tree)==branch
 commits=[]
 for old,new in pairs:
  old,new=(call(['git','rev-parse',x]) for x in (old,new))
  subprocess.run(['git','merge-base','--is-ancestor',new,'HEAD'],cwd=root,check=True)
  ids=[subprocess.check_output(['git','patch-id','--stable'],input=subprocess.check_output(['git','show','--format=medium',h],cwd=root),cwd=root).decode().split()[0] for h in (old,new)]
  assert ids[0]==ids[1];commits.append(dict(original=old,integrated=new,patch_id=ids[0]))
 actual=set(call(['git','rev-list','8e6bca4c..'+head]).splitlines());assert actual==set(c['original'] for c in commits)
 users=subprocess.run(['lsof','-nP','+D',str(tree)],capture_output=True,text=True);assert users.returncode==1 and not users.stdout and not users.stderr
 ignored=call(['git','ls-files','--others','--ignored','--exclude-standard'],tree).splitlines()
 assert ignored and all(n.startswith('var/'+tid+'/') for n in ignored)
 dest.mkdir(parents=True);files=[]
 for name in ignored:
  src=tree/name;target=dest/'files'/name;assert src.is_file() and not src.is_symlink()
  archived=root/'docs/evidence/t1110-bulk-revive-integration/deliveries'/tid/src.name
  assert sha(src)==sha(archived);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target);assert sha(target)==sha(src)
  files.append(dict(source=str(src),archive=str(target),sha256=sha(target)))
 bundle=dest/'delivery.bundle';subprocess.run(['git','bundle','create',str(bundle),ref,'^HEAD'],cwd=root,check=True)
 subprocess.run(['git','bundle','verify',str(bundle)],cwd=root,capture_output=True,check=True)
 heads=call(['git','bundle','list-heads',str(bundle)]);assert head+' '+ref in heads
 prereqs=[]
 with bundle.open('rb') as f:
  for line in f:
   if line==b'\n':break
   if line.startswith(b'-'):prereqs.append(line[1:].decode().split()[0])
 for h in prereqs:subprocess.run(['git','merge-base','--is-ancestor',h,'HEAD'],cwd=root,check=True)
 r=dict(task=tid,path=str(tree),branch=ref,head=head,commits=commits,artifacts=files,bundle=str(bundle),bundle_sha256=sha(bundle),heads=heads,prerequisites=prereqs,retained_by=call(['git','rev-parse','HEAD']),verified_before=True)
 (dest/'recovery.json').write_text(json.dumps(r,indent=2)+'\n')
 assert call(['git','status','--porcelain'],tree)=='' and call(['git','rev-parse','HEAD'],tree)==head
 subprocess.run(['git','worktree','remove',str(tree)],cwd=root,check=True)
 subprocess.run(['git','update-ref','-d',ref,head],cwd=root,check=True)
 assert not tree.exists() and sha(bundle)==r['bundle_sha256'];subprocess.run(['git','bundle','verify',str(bundle)],cwd=root,capture_output=True,check=True)
 r.update(status='removed_after_verified_archive',removed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),verified_after=True)
 (dest/'cleanup.json').write_text(json.dumps(r,indent=2)+'\n');results.append(r)
(root/'var/t1110-cleanup-summary.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(dict(status='removed_and_verified',trees=len(results),artifacts=sum(len(r['artifacts']) for r in results))))
