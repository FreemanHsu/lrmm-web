"""Read-only stopped-worktree inventory; writes only var/t1355."""
import hashlib,json,subprocess,datetime,os
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1355'
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a])
def sha(b):return hashlib.sha256(b).hexdigest()
def pid(p,c):
 patch=git(p,'show','--format=','--binary',c)
 return subprocess.check_output(['git','patch-id','--stable'],input=patch).decode().split()[0]
def status(p):return git(p,'status','--porcelain=v1','-z').decode().split('\0')[:-1]
def names(p,*a):return [s for s in git(p,*a,'-z').decode().split('\0') if s]
main_head=git(ROOT,'rev-parse','HEAD').decode().strip()
rows=[]
for task,integrated in [('t1346','49998914'),('t1347','c3368ad3')]:
 tree=Path('/Users/jun/.codex/worktrees')/task/'lrmm-web';head=git(tree,'rev-parse','HEAD').decode().strip();branch=git(tree,'branch','--show-current').decode().strip();before=status(tree)
 integ=git(ROOT,'rev-parse',integrated).decode().strip()
 changes=git(tree,'diff-tree','--no-commit-id','--name-only','-r',head).decode().splitlines()
 tracked=[]
 for name in changes:
  child=git(tree,'show',head+':'+name);parent=git(ROOT,'show',integ+':'+name)
  current=(tree/name).read_bytes()
  tracked.append(dict(path=name,child_blob=git(tree,'rev-parse',head+':'+name).decode().strip(),integrated_blob=git(ROOT,'rev-parse',integ+':'+name).decode().strip(),bytes=len(child),sha256=sha(child),integrated_sha256=sha(parent),exact_integrated=child==parent,worktree_equals_committed=current==child))
 vardir=tree/'var'/task;art=[]
 for p in sorted(vardir.rglob('*')):
  if p.is_symlink():raise AssertionError('unexpected symlink in authorized artifact directory')
  if not p.is_file():continue
  data=p.read_bytes();relative=p.relative_to(tree).as_posix();main=ROOT/relative
  art.append(dict(path=relative,bytes=len(data),sha256=sha(data),proposed_archive='var/milestone-archives/'+task+'/artifacts/'+p.relative_to(vardir).as_posix(),main_same_relative_exists=main.is_file(),main_same_relative_sha256=sha(main.read_bytes()) if main.is_file() else None))
 untracked=names(tree,'ls-files','--others','--exclude-standard');ignored=names(tree,'ls-files','--others','--ignored','--exclude-standard')
 expected={x['path'] for x in art}
 extra=sorted(set(untracked+ignored)-expected)
 child_pid=pid(tree,head);integrated_pid=pid(ROOT,integ)
 after=status(tree)
 assert before==after==[]
 assert child_pid==integrated_pid
 assert all(x['exact_integrated'] and x['worktree_equals_committed'] for x in tracked)
 assert not extra
 assert all(sha((tree/x['path']).read_bytes())==x['sha256'] for x in art)
 rows.append(dict(task=task,tree=str(tree),branch=branch,head=head,parent=git(tree,'rev-parse',head+'^').decode().strip(),integrated_commit=integ,patch_id=child_pid,integrated_patch_id=integrated_pid,patch_equal=True,status_before=before,status_after=after,untracked=untracked,ignored=ignored,extra_outside_task_var=extra,tracked_delivery=tracked,artifacts=art,artifact_count=len(art),artifact_bytes=sum(x['bytes'] for x in art),recommended_recovery_ref='refs/codex/archives/'+task,proposed_bundle='var/milestone-archives/'+task+'/delivery.bundle',bundle_created=False,ready_for_root_archive=True))
report=dict(task='T1355',observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),main_head=main_head,worktree_registration=git(ROOT,'worktree','list','--porcelain').decode(),trees=rows,boundaries=dict(processes_inspected=False,stopped_status_source='root task authorization; no process/service inspection',research_or_configuration_read=False,trees_modified=False,bundles_created=False,attachments_modified=False,commits_created=False,cleanup_performed=False),required_before_cleanup=['Archive every listed artifact preserving exact bytes and manifests, including superseded observer/test before ACK-field removal.','Create delivery bundle including the exact child HEAD plus named recovery ref; git bundle verify in root context and record heads/SHA.','Verify archived artifact count/size/SHA against this manifest and retain original task/delivery mapping.','Refresh clean HEAD/status and root confirmation no active consumer before non-force worktree removal.','Only root may remove worktree/attachment after successful recovery-material verification; preserve bundles and mappings.'])
(OUT/'metadata.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(main_head=main_head,trees=[{k:r[k] for k in ['task','head','integrated_commit','patch_id','artifact_count','artifact_bytes','ready_for_root_archive']} for r in rows]),indent=2))
