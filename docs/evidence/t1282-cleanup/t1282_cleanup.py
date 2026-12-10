"""Archive verified stopped deliveries; only non-force removal after exact checks."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
root=Path('/Users/jun/Repos/lrmm-web')
tasks=[('t1270','codex/t1270-refined-strength-backend','e3e9b1bc40cb44cbbf04593e9a38bd676360a928',[('e3e9b1bc','08782831')]),('t1271','codex/t1271-refined-strength-ui','86c3f5e2816ac88cec24ed40c5de1ad9a9fbbb37',[('86c3f5e2','dc3bacf6')]),('t1276','codex/t1276-refined-strength-assets','4d158e60c36de30d128589a8239cee3cfd8250a3',[('4d158e60','9504514f')]),('t1277','codex/t1277-refined-strength-flow','6e8798bcd5f0299a078480e315d693ffe6a6cfce',[('6e8798bc','09e60d84')])]
bases={t:('4b186d02' if t in ('t1270','t1271') else 'a8448c7d') for t,_,_,_ in tasks}
archives={t:{t:'docs/evidence/'+t+'-delivery'} for t,_,_,_ in tasks}
archives['t1277']['t1276-dependency']='docs/evidence/t1277-delivery/dependency'
extras={t:[] for t,_,_,_ in tasks}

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
 actual=set(call(['git','rev-list',bases[tid]+'..'+head]).splitlines());assert actual==set(c['original'] for c in commits)
 users=subprocess.run(['lsof','-nP','+D',str(tree)],capture_output=True,text=True);assert users.returncode==1 and not users.stdout and not users.stderr
 ignored=call(['git','ls-files','--others','--ignored','--exclude-standard'],tree).splitlines()
 assert ignored and all(n.startswith('var/') and n.split('/')[1] in archives[tid] or '/__pycache__/' in n and n.endswith('.pyc') for n in ignored)
 caches=[dict(path=n,sha256=sha(tree/n),classification='rebuildable_python_bytecode') for n in ignored if not n.startswith('var/')]
 ignored=[n for n in ignored if n.startswith('var/')]
 dest.mkdir(parents=True);files=[]
 for name in ignored:
  src=tree/name;target=dest/'files'/name;assert src.is_file() and not src.is_symlink()
  archived=root/archives[tid][name.split('/')[1]]/Path(*Path(name).parts[2:])
  assert sha(src)==sha(archived);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target);assert sha(target)==sha(src)
  files.append(dict(source=str(src),archive=str(target),sha256=sha(target)))
 bundle=dest/'delivery.bundle';subprocess.run(['git','bundle','create',str(bundle),ref,*extras[tid],'^HEAD'],cwd=root,check=True)
 subprocess.run(['git','bundle','verify',str(bundle)],cwd=root,capture_output=True,check=True)
 heads=call(['git','bundle','list-heads',str(bundle)]);assert head+' '+ref in heads
 for extra in extras[tid]:assert call(['git','rev-parse',extra])+' '+extra in heads
 prereqs=[]
 with bundle.open('rb') as f:
  for line in f:
   if line==b'\n':break
   if line.startswith(b'-'):prereqs.append(line[1:].decode().split()[0])
 for h in prereqs:subprocess.run(['git','merge-base','--is-ancestor',h,'HEAD'],cwd=root,check=True)
 r=dict(task=tid,path=str(tree),branch=ref,head=head,commits=commits,artifacts=files,rebuildable_cache=caches,bundle=str(bundle),bundle_sha256=sha(bundle),heads=heads,retained_extra_refs=extras[tid],prerequisites=prereqs,retained_by=call(['git','rev-parse','HEAD']),verified_before=True)
 (dest/'recovery.json').write_text(json.dumps(r,indent=2)+'\n')
 assert call(['git','status','--porcelain'],tree)=='' and call(['git','rev-parse','HEAD'],tree)==head
 subprocess.run(['git','worktree','remove',str(tree)],cwd=root,check=True)
 subprocess.run(['git','update-ref','-d',ref,head],cwd=root,check=True)
 assert not tree.exists() and sha(bundle)==r['bundle_sha256'];subprocess.run(['git','bundle','verify',str(bundle)],cwd=root,capture_output=True,check=True)
 r.update(status='removed_after_verified_archive',removed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),verified_after=True)
 (dest/'cleanup.json').write_text(json.dumps(r,indent=2)+'\n');results.append(r)
(root/'var/t1282-cleanup-summary.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(dict(status='removed_and_verified',trees=len(results),artifacts=sum(len(r['artifacts']) for r in results))))
