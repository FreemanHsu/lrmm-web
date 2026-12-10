"""Archive verified stopped deliveries; only non-force removal after exact checks."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
root=Path('/Users/jun/Repos/lrmm-web')
tasks=[
 ('t1130','codex/t1130-pet-equipment-intent','e14cfac5900cd2d4cd70b14bffe5a703207401f5',[('e14cfac5','ec499151')]),
 ('t1131','codex/t1131-pet-equipment-session','ba31f38224bb9893b1ac4ca69f9d8ab03c995c6e',[('ba31f382','150e55c1')]),
 ('t1132','codex/t1132-pet-equipment-ui','346e738db6b893713f6de89758ab01115af96ee8',[('a265520a','d0908304'),('346e738d','05c00be7')]),
 ('t1137','codex/t1137-pet-equipment-flow','07f22700eccc595d4fe45eebda23962458fbf23d',[('07f22700','b1d51abc')])]
bases={t:('51e2f0e6' if t=='t1137' else '0dc38f2a') for t,_,_,_ in tasks}
archives={t:('docs/evidence/t1137-flow-integration/delivery' if t=='t1137' else 'docs/evidence/t1129-pet-equipment-integration/deliveries/'+t) for t,_,_,_ in tasks}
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
 assert ignored and all(n.startswith('var/'+tid+'/') or '/__pycache__/' in n and n.endswith('.pyc') for n in ignored)
 caches=[dict(path=n,sha256=sha(tree/n),classification='rebuildable_python_bytecode') for n in ignored if not n.startswith('var/'+tid+'/')]
 ignored=[n for n in ignored if n.startswith('var/'+tid+'/')]
 dest.mkdir(parents=True);files=[]
 for name in ignored:
  src=tree/name;target=dest/'files'/name;assert src.is_file() and not src.is_symlink()
  archived=root/archives[tid]/src.name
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
(root/'var/t1141-cleanup-summary.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(dict(status='removed_and_verified',trees=len(results),artifacts=sum(len(r['artifacts']) for r in results))))
