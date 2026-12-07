"""Fixed stopped/integrated warehouse-normal and hard-reload milestone cleanup.

Task-code acceptance does not mark purchase, SQL, all warehouse items or economic
recovery complete. Active T475/T477 and main/current are retained."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
TASKS=(('461','storage-configuration',(('f5ab8e0','29b6a7f'),('5d5d122','dfecc7e'))),
       ('462','storage-codec',(('c2a8b37','c0575d5'),)),
       ('464','storage-transfer',(('f8d8074','3c38a22'),)),
       ('465','storage-read-session',(('f965856','8ec5198'),)),
       ('466','storage-purchase',(('9376ece','1f782b6'),)),
       ('467','storage-item-session',(('7d4fc0a','dc76196'),('3a46cd5','6161e09'))),
       ('470','storage-purchase-session',(('8417e2f','d2685be'),)),
       ('471','storage-live',(('04699d2','eceff69'),)),
       ('473','hard-reload-resume',(('16ef758','f2a9ded'),)),
       ('474','storage-reentry',(('28c5c91','a55bb5a'),('1d86a83','5a84e0e'))))


def git(*args,cwd=ROOT):
    return subprocess.check_output(['git',*args],cwd=cwd)


def need(value):
    if not value:raise ValueError('Fixed accepted cleanup precondition changed')


def main():
    need(sys.argv[1:]==['--execute-reviewed-plan'])
    need(git('branch','--show-current').strip()==b'codex/1707-complete-client')
    proof=json.loads((ROOT/'docs/evidence/t474-root-verification-02.json').read_text())
    review=json.loads((ROOT/'docs/evidence/t478-reload-review.json').read_text())
    normal=json.loads((ROOT/'docs/evidence/t471-root-verification.json').read_text())
    need(proof['reentry_and_hard_reload_observed'] and review['accepted']
         and review['report_sha256']==proof['report_sha256']
         and normal['normal_deposit_withdraw_confirmed'])
    rows=[]
    for task,suffix,pairs in TASKS:
        path=Path('/Users/jun/.codex/worktrees')/('t'+task)/'lrmm-web'
        branch='codex/t'+task+'-'+suffix
        head=git('rev-parse',pairs[-1][0]).decode().strip()
        need(path.resolve()==path and git('rev-parse','HEAD',cwd=path).decode().strip()==head)
        need(git('branch','--show-current',cwd=path).decode().strip()==branch
             and git('rev-parse',branch).decode().strip()==head)
        need(not git('status','--porcelain','--untracked-files=all',cwd=path))
        ignored=[v.decode() for v in git('ls-files','--others','--ignored','--exclude-standard','-z',cwd=path).split(b'\0') if v]
        for name in ignored:
            cache=path/name
            need(cache.parent.name=='__pycache__' and cache.suffix=='.pyc' and not cache.is_symlink())
            source=cache.parent.parent/(cache.name.split('.cpython-',1)[0]+'.py')
            need(source.is_file() and not source.is_symlink())
            git('ls-files','--error-unmatch',str(source.relative_to(path)),cwd=path)
        proofs=[]
        for original,integrated in pairs:
            a=git('rev-parse',original).decode().strip();b=git('rev-parse',integrated).decode().strip()
            need(git('diff','--binary',a+'^',a)==git('diff','--binary',b+'^',b))
            subprocess.run(['git','merge-base','--is-ancestor',b,'HEAD'],cwd=ROOT,check=True)
            proofs.append(dict(original=a,integrated=b,full_binary_patch_equal=True))
        need(set(git('rev-list','HEAD','--not','codex/1707-complete-client',cwd=path).decode().splitlines())=={p['original'] for p in proofs})
        rows.append(dict(task='T'+task,path=str(path),branch=branch,head=head,proofs=proofs,
                         stopped=True,accepted_scope='reviewed task implementation; actual 5904 normal loop and hard reload; purchase/SQL/economic recovery remain unaccepted feature scopes',clean=True,untracked=[],ignored_rebuildable_bytecode=ignored,
                         unique_artifacts=[],worktree_removed=False,branch_removed=False))
    dest=ROOT/'var/milestone-archives/t474';dest.mkdir(parents=True,exist_ok=False)
    bundle=dest/'accepted-task-branches.bundle'
    git('bundle','create',str(bundle),*[r['branch'] for r in rows]);git('bundle','verify',str(bundle))
    refs=dict(line.split()[::-1] for line in git('bundle','list-heads',str(bundle)).decode().splitlines())
    need(all(refs['refs/heads/'+r['branch']]==r['head'] for r in rows))
    result=dict(rows=rows,complete=False,bundle=str(bundle.relative_to(ROOT)),bundle_verified=True,
                bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
                retained={'main':'baseline','codex/1707-complete-client':'current integration','codex/t475-storage-save':'active single-console SQL implementation and pending real acceptance','codex/t477-storage-deposit-recovery':'active partial-result recovery implementation'})
    output=ROOT/'docs/evidence/t474-worktree-cleanup.json'
    def save():output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    save()
    for row in rows:
        need(not git('status','--porcelain','--untracked-files=all',cwd=Path(row['path'])))
        git('worktree','remove',row['path']);row['worktree_removed']=True;save()
        need(git('rev-parse',row['branch']).decode().strip()==row['head'])
        git('branch','-D',row['branch']);row['branch_removed']=True;save()
    result['complete']=True;save()
    print(json.dumps(dict(cleaned=len(rows),complete=True,retained=result['retained'])))


if __name__=='__main__':main()
