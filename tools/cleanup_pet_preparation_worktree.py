"""Fixed stopped T616 milestone cleanup; dry run by default, no forced worktree removal."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
TREE=Path('/Users/jun/.codex/worktrees/t616/lrmm-web')
BRANCH='codex/t616-pet-combat-preparation'
PAIRS=(('2ab7f3a','538ee8d'),('3ddab20','94e9248'))
def git(*args,cwd=ROOT):return subprocess.check_output(['git',*args],cwd=cwd)
def run(execute=False):
    proof=json.loads((ROOT/'docs/evidence/t616-root-verification-01.json').read_text())
    assert proof['preparation_confirmed'] and proof['normal_close'] and proof['no_unresolved_economic_result']
    assert git('branch','--show-current').strip()==b'codex/1707-complete-client'
    assert git('branch','--show-current',cwd=TREE).decode().strip()==BRANCH
    head=git('rev-parse','3ddab20').decode().strip()
    assert git('rev-parse','HEAD',cwd=TREE).decode().strip()==head==git('rev-parse',BRANCH).decode().strip()
    assert not git('status','--porcelain','--untracked-files=all',cwd=TREE)
    assert not git('ls-files','--others','--ignored','--exclude-standard',cwd=TREE)
    patches=[]
    for original,integrated in PAIRS:
        a=git('diff','--binary',original+'^',original)
        assert a==git('diff','--binary',integrated+'^',integrated)
        git('merge-base','--is-ancestor',integrated,'HEAD')
        patches.append(dict(original=original,integrated=integrated,binary_patch_sha256=hashlib.sha256(a).hexdigest()))
    # The one merge only brought an already integrated dependency.
    assert git('rev-parse','30cecf0^2')==git('rev-parse','596dc22')
    assert not git('diff','30cecf0','3ddab20^')
    out=dict(task='T616',status='audited_stopped_accepted_preparation',patches=patches,unique_var_files=0,
             scope='Confirmed three preparation actions, qualified active-budget reentry and owned cleanup; no combat acceptance',
             worktree_removed=False,branch_removed=False,retained={'T600/T604/T613/T614/T615':'unaccepted remaining scopes',
             'T617':'pet-only live control pending','T618':'active','main':'baseline','codex/1707-complete-client':'integration'})
    if execute:
        dest=ROOT/'var/milestone-archives/t616';dest.mkdir(parents=True,exist_ok=True)
        bundle=dest/'accepted-task-branch.bundle';assert not bundle.exists()
        git('bundle','create',str(bundle),BRANCH);git('bundle','verify',str(bundle))
        assert (head+' refs/heads/'+BRANCH).encode() in git('bundle','list-heads',str(bundle))
        out.update(bundle=str(bundle.relative_to(ROOT)),bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),bundle_verified=True)
        path=ROOT/'docs/evidence/t616-worktree-cleanup.json'
        def save():path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        save();git('worktree','remove',str(TREE));out['worktree_removed']=True;save()
        assert git('rev-parse',BRANCH).decode().strip()==head
        git('branch','-D',BRANCH);out['branch_removed']=True;out['status']='removed_accepted_stopped_task';save()
    print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':
    assert sys.argv[1:] in ([],['--execute']);run(bool(sys.argv[1:]))
