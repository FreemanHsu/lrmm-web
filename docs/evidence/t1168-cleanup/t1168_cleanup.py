"""Archive verified stopped deliveries; only non-force removal after exact checks."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
root=Path('/Users/jun/Repos/lrmm-web')
tasks=[('t1144', 'codex/t1144-pet-unequip-session', '3b7be1020aa71dfda9d78c3f81fc0edc59d11525', [('3b7be1020aa71dfda9d78c3f81fc0edc59d11525', '5a1147a61892443e7a03e76af2b10e12061ff1d5')]), ('t1157', 'codex/t1157-refined-attack-source', 'd5f15f9b1eb759d46c7a29b414475785ea249469', [('d5f15f9b1eb759d46c7a29b414475785ea249469', 'd3beb76d69542b1041674b4e4d3a5dfcab7f64b4')]), ('t1159', 'codex/t1159-refined-attack-model', '535efe71920b92237a4154ff16889273584e32bb', [('535efe71920b92237a4154ff16889273584e32bb', '7f67a448e5517ab3337b14ecec36ee930931b38c')]), ('t1160', 'codex/t1160-refined-attack-ui', '54a279800a028964fd2082a43dc76d0ac604c650', [('54a279800a028964fd2082a43dc76d0ac604c650', '7ca0cdca6b4e22eb557bd763036c766891e9607b')]), ('t1161', 'codex/t1161-refined-attack-config', '5f5c76b0a183e610516fdc776c435b36a182f92a', [('5f5c76b0a183e610516fdc776c435b36a182f92a', 'b344d57e29f7cf151b36cab2755cbbfd4b86b62e')])]
bases={'t1144': 'e48a3276a7c259b1f488a5c5e75cb574af0a149d', 't1157': 'c938a3b13e0f074140411c891f7fee8a2e89eab6', 't1159': '64defce1dd5b0795f7570fa07d0571f58131d64c', 't1160': '64defce1dd5b0795f7570fa07d0571f58131d64c', 't1161': '64defce1dd5b0795f7570fa07d0571f58131d64c'}
archives={'t1144': {'t1144': 'docs/evidence/t1144-delivery', 't1147': 'docs/evidence/t1147-public-review', 't1152': 'docs/evidence/t1152-occupied-equipment-review', 't1153': 'docs/evidence/t1153-option319-current-review', 't1155': 'docs/evidence/t1155-synthesis-material-source'}, 't1157': {'t1157': 'docs/evidence/t1157-refined-attack-source'}, 't1159': {'t1159': 'docs/evidence/t1159-delivery', 't1162': 'docs/evidence/t1162-target-acquisition-review'}, 't1160': {'t1160': 'docs/evidence/t1160-delivery', 't1164': 'docs/evidence/t1164-browser-review', 't1168': 'docs/evidence/t1168-cleanup'}, 't1161': {'t1161': 'docs/evidence/t1161-delivery'}}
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
(root/'var/t1168-cleanup-summary.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(dict(status='removed_and_verified',trees=len(results),artifacts=sum(len(r['artifacts']) for r in results))))
