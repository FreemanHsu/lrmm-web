"""Fixed accepted T507 save review, T508 withdrawal recovery and T509 gold contract cleanup."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
TASKS=(('507','stack-save-driver',(('17159c3','dcddec5'),('ae5d5e4','2600b05'))),('508','stack-withdraw-recovery',(('85dec87','b621e1d'),)),('509','storage-gold-contract',(('56796d5','d768249'),('c7b09f6','64bd8fa'))))


def git(*args,cwd=ROOT):
    return subprocess.check_output(['git',*args],cwd=cwd)


def need(value):
    if not value:raise ValueError('Fixed accepted cleanup precondition changed')


def main():
    need(sys.argv[1:]==['--execute-reviewed-plan'])
    need(git('branch','--show-current').strip()==b'codex/1707-complete-client')
    proof=json.loads((ROOT/'docs/evidence/t510-stack-withdraw-actual-review.json').read_text())
    need(proof['status']=='accepted_single_quantity_withdraw_recovery' and proof['source_count']==130 and proof['normal_close'])
    review=json.loads((ROOT/'docs/evidence/t507-root-offline-review.json').read_text())
    need(review['selected_fields_match'] and review['new_sql_queries']==0 and review['original_status']=='failed')
    need((ROOT/'docs/tasks/T509-storage-gold-contract.md').is_file())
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
            if task=='507' and name=='var/t507-stack-save-review-01.json':
                archived=ROOT/'docs/evidence/t507-stack-save-offline-review.json'
                need(not cache.is_symlink() and cache.read_bytes()==archived.read_bytes() and hashlib.sha256(cache.read_bytes()).hexdigest()=='e77fd7a47f354e0b243c846d32ccfc89a2e36a4bfb18f88b2fba69ffbb08b651')
                continue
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
                         stopped=True,clean=True,untracked=[],ignored_files_checked=ignored,
                         unique_artifacts_archived=([dict(source='var/t507-stack-save-review-01.json',archive='docs/evidence/t507-stack-save-offline-review.json')] if task=='507' else []),worktree_removed=False,branch_removed=False))
    dest=ROOT/'var/milestone-archives/t507-510';dest.mkdir(parents=True,exist_ok=False)
    bundle=dest/'accepted-task-branches.bundle'
    git('bundle','create',str(bundle),*[r['branch'] for r in rows]);git('bundle','verify',str(bundle))
    refs=dict(line.split()[::-1] for line in git('bundle','list-heads',str(bundle)).decode().splitlines())
    need(all(refs['refs/heads/'+r['branch']]==r['head'] for r in rows))
    result=dict(rows=rows,complete=False,bundle=str(bundle.relative_to(ROOT)),bundle_verified=True,
                bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
                retained={'main':'baseline','codex/1707-complete-client':'current integration','codex/t511-storage-gold-model':'accepted offline model; awaits integrated gold milestone','codex/t512-storage-gold-ui':'active UI','codex/t513-storage-gold-session':'active session'})
    output=ROOT/'docs/evidence/t507-510-worktree-cleanup.json'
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
