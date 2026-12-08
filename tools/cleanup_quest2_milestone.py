"""Archive and remove only the stopped, accepted task2 milestone checkouts.
Dry-run by default. Exact binary patch checks, no forced worktree removal.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
PAIRS = {
 't600': [('117191b','7de9b7d')],
 't615': [('24576f0','19a4da1')],
 't618': [('5d063f5','576c466'),('e0a0ecb','ad57db5'),('7ffbcdc','b5e3d6e'),('0240704','8c865dd'),('839821d','caa599a'),('237cbb6','fe98b93'),('3b356fd','4bcedc3')],
 't624': [('d94fc99','a7b2f77')],
 't626': [('54b5c76','7daa23f'),('c09aecf','b734c83')],
 't627': [('bac0f74','5ffc2b6')],
 't630': [('855df9c','d9c14b1')],
}
def git(*args,cwd=ROOT):
 return subprocess.check_output(['git',*args],cwd=cwd)
def sha(b): return hashlib.sha256(b).hexdigest()
def run(execute=False):
 assert git('branch','--show-current').strip()==b'codex/1707-complete-client'
 for name,status in [('t626-root-verification-01.json','verified_selected_saved_fields'),('t630-root-verification-01.json','verified_completed_quest_reentry_refresh_recovery'),('t627-root-verification-01.json','verified_pet_cycle_and_personal_leaf_pickup')]:
  assert json.loads((ROOT/'docs/evidence'/name).read_text())['status']==status
 plan=[]
 for task,pairs in PAIRS.items():
  tree=Path('/Users/jun/.codex/worktrees')/task/'lrmm-web'
  branch=git('branch','--show-current',cwd=tree).decode().strip()
  assert branch.startswith('codex/'+task+'-')
  head=git('rev-parse','HEAD',cwd=tree).decode().strip()
  assert head==git('rev-parse',pairs[-1][0]).decode().strip()==git('rev-parse',branch).decode().strip()
  assert not git('status','--porcelain','--untracked-files=all',cwd=tree)
  assert not git('ls-files','--others','--ignored','--exclude-standard',cwd=tree)
  patches=[]
  for original,integrated in pairs:
   patch=git('diff','--binary',original+'^',original)
   assert patch==git('diff','--binary',integrated+'^',integrated)
   git('merge-base','--is-ancestor',integrated,'HEAD')
   patches.append(dict(original=original,integrated=integrated,binary_sha256=sha(patch)))
  unique=set(git('rev-list','HEAD..'+head).decode().split())
  allowed={git('rev-parse',a).decode().strip() for a,_ in pairs}
  if task=='t618':
   merge='81e9d7f';allowed.add(git('rev-parse',merge).decode().strip())
   base=git('merge-base',merge+'^1',merge+'^2').decode().strip()
   assert git('diff','--binary',merge+'^1',merge)==git('diff','--binary',base,merge+'^2')
   git('merge-base','--is-ancestor',merge+'^2','HEAD')
  assert unique==allowed,(task,'unaccounted unique commits')
  plan.append(dict(task=task,tree=str(tree),branch=branch,head=head,patches=patches,untracked_or_ignored_files=0,worktree_removed=False,branch_removed=False))
 out=dict(status='audited_stopped_accepted_tasks',acceptance='Root-reviewed task2 consumption, natural pet collection, return submission, recovery and selected save. Historical failed/partial reports retained; not full client acceptance.',tasks=plan,retained={'t604/t614':'remaining visual coverage','t613/t625':'unvalidated original positive driver branches; current collection uses accepted T627','main':'baseline','codex/1707-complete-client':'integration'})
 if execute:
  path=ROOT/'docs/evidence/quest2-milestone-cleanup.json';assert not path.exists()
  def save():path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
  # All archives and head references verified before the first removal.
  for row in plan:
   dest=ROOT/'var/milestone-archives'/row['task'];dest.mkdir(parents=True,exist_ok=True)
   bundle=dest/'accepted-task-branch.bundle';assert not bundle.exists()
   git('bundle','create',str(bundle),row['branch']);git('bundle','verify',str(bundle))
   assert (row['head']+' refs/heads/'+row['branch']).encode() in git('bundle','list-heads',str(bundle))
   row.update(bundle=str(bundle.relative_to(ROOT)),bundle_sha256=sha(bundle.read_bytes()),bundle_verified=True)
  save()
  for row in plan:
   tree=Path(row['tree']);assert not git('status','--porcelain','--untracked-files=all',cwd=tree)
   assert not git('ls-files','--others','--ignored','--exclude-standard',cwd=tree)
   git('worktree','remove',str(tree));row['worktree_removed']=True;save()
   assert git('rev-parse',row['branch']).decode().strip()==row['head']
   git('branch','-D',row['branch']);row['branch_removed']=True;save()
  out['status']='removed_seven_accepted_task_checkouts';save()
 print(json.dumps({'status':out['status'],'tasks':[r['task'] for r in plan]},ensure_ascii=False))
if __name__=='__main__':
 assert sys.argv[1:] in ([],['--execute']);run(bool(sys.argv[1:]))
