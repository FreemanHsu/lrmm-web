"""T1369 read-only archive/worktree inspection. Writes only its own result JSON.
No bundle creation, worktree removal, ref/attachment mutation or process control.
"""
import hashlib,json,os,stat,subprocess
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');TREE=Path('/Users/jun/.codex/worktrees/t1357/lrmm-web')
ARCHIVE=ROOT/'docs/evidence/t1357-delivery';OUT=ROOT/'var/t1369'
ORIGINAL='de2f366e8a8b4e18a43456939291fe8ffabeee0e';INTEGRATED='759389737421ea9160381d1f084553b957d71e73'
BRANCH='codex/t1357-counter-learning-three'
def git(*args,cwd=ROOT):return subprocess.check_output(['git','-C',str(cwd),*args])
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
 assert p.is_file()and not p.is_symlink(),str(p)
 return sha(p.read_bytes())
def zpaths(*args):return [p.decode()for p in git(*args,'-z',cwd=TREE).split(b'\0')if p]
assert TREE.is_dir()and not TREE.is_symlink()
head=git('rev-parse','HEAD').decode().strip();treehead=git('rev-parse','HEAD',cwd=TREE).decode().strip()
branch=git('symbolic-ref','--short','HEAD',cwd=TREE).decode().strip()
assert treehead==ORIGINAL and branch==BRANCH
status=git('status','--porcelain=v1','--untracked-files=all',cwd=TREE).decode();assert not status
ordinary=zpaths('ls-files','--others','--exclude-standard');ignored=zpaths('ls-files','--others','--ignored','--exclude-standard')
assert not ordinary
assert len(ignored)==19 and all(p.startswith('var/t1357/')for p in ignored)
registration=git('worktree','list','--porcelain').decode();records=registration.strip().split('\n\n')
record=next(r for r in records if r.splitlines()[0]=='worktree '+str(TREE))
assert 'HEAD '+ORIGINAL in record and 'branch refs/heads/'+BRANCH in record and not any(line.startswith(('locked','prunable'))for line in record.splitlines())
unique=git('rev-list','HEAD..'+BRANCH).decode().splitlines();assert unique==[ORIGINAL]
assert subprocess.run(['git','-C',str(ROOT),'merge-base','--is-ancestor',INTEGRATED,'HEAD'],capture_output=True).returncode==0
original_patch=git('diff',ORIGINAL+'^',ORIGINAL,'--binary','--full-index')
integrated_patch=git('diff',INTEGRATED+'^',INTEGRATED,'--binary','--full-index');assert original_patch==integrated_patch
patch_id=lambda b:subprocess.check_output(['git','patch-id','--stable'],input=b,cwd=ROOT).decode().split()[0]
assert patch_id(original_patch)==patch_id(integrated_patch)
changed=git('diff-tree','--no-commit-id','--name-only','-r',ORIGINAL).decode().splitlines();assert len(changed)==5
committed=[]
for p in changed:
 old=git('show',ORIGINAL+':'+p);new=git('show',INTEGRATED+':'+p)
 assert old==new and file_sha(TREE/p)==sha(old)
 committed.append(dict(path=p,original_integrated_blob_sha256=sha(old),original_blob=git('rev-parse',ORIGINAL+':'+p).decode().strip(),main_current_sha256=file_sha(ROOT/p)))
archived=[]
for p in ignored:
 source=TREE/p;target=ARCHIVE/Path(p).relative_to('var/t1357')
 digest=file_sha(source);assert digest==file_sha(target)
 archived.append(dict(source=p,archive=str(target.relative_to(ROOT)),bytes=source.stat().st_size,sha256=digest))
archive_manifest=json.loads((ARCHIVE/'archive-sha256.json').read_text())
assert set(archive_manifest)=={Path(p).name for p in ignored}
assert all(file_sha(ARCHIVE/p)==h for p,h in archive_manifest.items())
archive_entries=sorted(p.name for p in ARCHIVE.iterdir());assert archive_entries==sorted([*archive_manifest,'archive-sha256.json'])
original_manifest=json.loads((TREE/'var/t1357/manifest.json').read_text())
assert len(original_manifest)==23 and all(file_sha(TREE/p)==h for p,h in original_manifest.items())
assert set(original_manifest)==set(changed)|set(ignored)-{'var/t1357/manifest.json'}
tracked_archive=git('ls-files','docs/evidence/t1357-delivery').decode().splitlines();assert len(tracked_archive)==20
assert not git('status','--porcelain=v1','--','docs/evidence/t1357-delivery').decode()
# Cwd-only snapshot, no process command lines/environment, no signal/termination.
cwd_check=dict(scope='cwd only; not all open file descriptors',available=False)
if Path('/usr/sbin/lsof').is_file():
 proc=subprocess.run(['/usr/sbin/lsof','-n','-P','-a','-d','cwd','-F','pn'],capture_output=True,text=True)
 pid=None;matching=[]
 for line in proc.stdout.splitlines():
  if line.startswith('p'):pid=line[1:]
  elif line.startswith('n')and (line[1:]==str(TREE)or line[1:].startswith(str(TREE)+'/')):matching.append(dict(pid=pid,cwd=line[1:]))
 cwd_check.update(available=True,returncode=proc.returncode,matching=matching,stderr_present=bool(proc.stderr))
 assert not matching
assert not git('status','--porcelain=v1','--untracked-files=all',cwd=TREE).decode()
assert ignored==zpaths('ls-files','--others','--ignored','--exclude-standard')
assert all(file_sha(TREE/r['source'])==r['sha256']==file_sha(ROOT/r['archive'])for r in archived)
assert git('rev-parse','HEAD',cwd=TREE).decode().strip()==ORIGINAL
result=dict(status='archive_equivalence_verified_cleanup_candidate_only',checked_at_utc=datetime.now(timezone.utc).isoformat(),root_head=head,tree=str(TREE),tree_head=treehead,branch=branch,registration=record,worktree_status=status,nonignored_untracked=ordinary,ignored_untracked=ignored,branch_commits_not_in_main=unique,integrated_commit=INTEGRATED,integrated_is_ancestor_of_root=True,exact_binary_diff_sha256=sha(original_patch),stable_patch_id=patch_id(original_patch),committed_files=committed,archive_files=archived,archive_manifest_sha256=file_sha(ARCHIVE/'archive-sha256.json'),original_manifest_sha256=file_sha(TREE/'var/t1357/manifest.json'),original_manifest_items=23,archive_tracked_count=20,process_cwd_observation=cwd_check,process_stop=False,bundle_created=False,worktree_deleted=False,branch_deleted=False,attachments_changed=False,missing_artifacts=[],limits=['No recovery bundle created or verified in this task; root must preserve original commit/ref mapping and verify bundle before cleanup.','Task-use statements are recorded separately; process cwd inspection is not an all-open-handles proof.','Root must recheck status/worktree registration and active use immediately before non-force cleanup.'])
(OUT/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k]for k in ('status','root_head','tree_head','branch','exact_binary_diff_sha256','stable_patch_id','archive_tracked_count','original_manifest_items','process_cwd_observation','missing_artifacts')},indent=2))
