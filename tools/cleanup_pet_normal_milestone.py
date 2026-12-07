"""Fixed accepted normal pet UI/roundtrip milestone cleanup; selected-save model stays pending."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
TASKS=(
('522','storage-pet-model',(('6b1ebb8','d996ad7'),)),
('523','storage-pet-session',(('f49699e','a476cf9'),('85d0e9f','2064da3'))),
('524','storage-pet-ui',(('294d591','3c44262'),('54fde4a','5f5db76'),('f404203','449c4fd'))),
('526','storage-pet-browser',(('294d591','3c44262'),('ac29643','651f6e4'))),
('527','storage-pet-live',(('deb3017','f6a269e'),)),
('530','storage-pet-wire-time',(('1f23560','e3cc2cb'),)),
('531','storage-pet-live-followup',(('f240118','16f7af5'),)),
)


def git(*args,cwd=ROOT):
    return subprocess.check_output(['git',*args],cwd=cwd)


def need(value):
    if not value:raise ValueError('Fixed accepted cleanup precondition changed')


def main():
    need(sys.argv[1:]==['--execute-reviewed-plan'])
    need(git('branch','--show-current').strip()==b'codex/1707-complete-client')
    proof=json.loads((ROOT/'docs/evidence/t531-root-verification.json').read_text())
    need(proof['status']=='accepted_actual_roundtrip_limited_refresh_receipt_defect'
         and proof['deposit_dual_verified'] is True and proof['withdraw_dual_verified'] is True
         and proof['offline_epoch']==139)
    replay=json.loads((ROOT/'docs/evidence/t526-browser-03-root-verification.json').read_text())
    need(replay['status']=='accepted_limited_synthetic_UI_and_real_snapshot_replay'
         and replay['additional_posts_during_actual_snapshot_replay']==0)
    original=ROOT/'var/t531-pet-live-01/report.json'
    archived=ROOT/'docs/evidence/t531-pet-live-01/report.json'
    need(original.read_bytes()==archived.read_bytes()
         and hashlib.sha256(archived.read_bytes()).hexdigest()==proof['report_sha256'])
    for name,digest in replay['files_sha256'].items():
        need(hashlib.sha256((ROOT/'docs/evidence/t526-storage-pet-browser-03'/name).read_bytes()).hexdigest()==digest)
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
                         stopped=True,clean=True,untracked=[],ignored_rebuildable_bytecode=ignored,
                         unique_artifacts=[],worktree_removed=False,branch_removed=False))
    dest=ROOT/'var/milestone-archives/t522-531';dest.mkdir(parents=True,exist_ok=False)
    bundle=dest/'accepted-task-branches.bundle'
    git('bundle','create',str(bundle),*[r['branch'] for r in rows],'--not','codex/1707-complete-client');git('bundle','verify',str(bundle))
    refs=dict(line.split()[::-1] for line in git('bundle','list-heads',str(bundle)).decode().splitlines())
    need(all(refs['refs/heads/'+r['branch']]==r['head'] for r in rows))
    result=dict(rows=rows,complete=False,bundle=str(bundle.relative_to(ROOT)),bundle_verified=True,
                bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
                retained={'main':'baseline','codex/1707-complete-client':'current integration','codex/t532-storage-pet-save-model':'pending independent review and integration'})
    output=ROOT/'docs/evidence/t522-531-worktree-cleanup.json'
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
