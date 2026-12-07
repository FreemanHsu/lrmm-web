"""Accepted ordinary-purchase implementation/browser and recovered catalog cleanup; live purchase stays active."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
TASKS=(('543','ordinary-purchase-model',(('25192ec','901b363'),)),('544','ordinary-purchase-ui',(('795f1e4','48936ce'),)),('546','shop90-catalog',(('50720d6','92e81b1'),)),('550','shop-approach-recovery',(('711b53b','8b8efa4'),)))


def git(*args,cwd=ROOT):
    return subprocess.check_output(['git',*args],cwd=cwd)


def need(value):
    if not value:raise ValueError('Fixed accepted cleanup precondition changed')


def main():
    need(sys.argv[1:]==['--execute-reviewed-plan'])
    need(git('branch','--show-current').strip()==b'codex/1707-complete-client')
    proof=json.loads((ROOT/'docs/evidence/t550-root-verification.json').read_text())
    need(proof['status']=='verified_actual_recovered_movement_and_shop90_catalog'
         and proof['wrapper_exit_code']==0 and proof['offline_epoch']==149 and proof['five_ports_free_after'] is True)
    for name,digest in proof['files_sha256'].items():
        archived=ROOT/'docs/evidence/t550-shop90-catalog-01'/name
        original=ROOT/'var/t550-shop90-catalog-01'/name
        need(original.read_bytes()==archived.read_bytes() and hashlib.sha256(archived.read_bytes()).hexdigest()==digest)
    independent=json.loads((ROOT/'docs/evidence/t549-ordinary-purchase-review.json').read_text())
    need(independent['decision']=='accept_current_production_scope' and independent['blocking_findings']==[])
    browser=ROOT/'docs/evidence/t547-ordinary-purchase-browser-03'
    need(json.loads((browser/'report.json').read_text())['status']=='passed')
    for archived in browser.iterdir():
        need(archived.read_bytes()==(ROOT/'var/t547-ordinary-purchase-browser-03'/archived.name).read_bytes())
    regression=json.loads((ROOT/'docs/evidence/t545-purchase-integration-verification.json').read_text())
    need(regression['default_script_exit']==0 and regression['python_tests']==4560)
    for archived in (ROOT/'docs/evidence/t546-shop90-catalog-01').iterdir():
        need(archived.read_bytes()==(ROOT/'var/t546-shop90-catalog-01'/archived.name).read_bytes())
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
    dest=ROOT/'var/milestone-archives/t543-550';dest.mkdir(parents=True,exist_ok=False)
    bundle=dest/'accepted-task-branches.bundle'
    git('bundle','create',str(bundle),*[r['branch'] for r in rows],'--not','codex/1707-complete-client');git('bundle','verify',str(bundle))
    refs=dict(line.split()[::-1] for line in git('bundle','list-heads',str(bundle)).decode().splitlines())
    need(all(refs['refs/heads/'+r['branch']]==r['head'] for r in rows))
    result=dict(rows=rows,complete=False,bundle=str(bundle.relative_to(ROOT)),bundle_verified=True,
                bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
                retained={'main':'baseline','codex/1707-complete-client':'current integration','codex/t552-ordinary-purchase-live':'active quantity2 actual-browser purchase preparation'})
    output=ROOT/'docs/evidence/t543-550-worktree-cleanup.json'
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
