"""Archive integrated, stopped historical leaf probes; never relabel partial runs."""
import json
from pathlib import Path
import sys
from cleanup_quest2_milestone import ROOT,git,sha

TASKS={
    't613':dict(head='7068054',pairs=[('dbc8c1c','0d1dbb5'),('bc8cb9d','bc48f09'),('7068054','47fa52d')],
        files=['docs/tasks/T613-natural-leaf-live.md','tests/browser/test_natural_leaf_live.py','tests/unit/test_natural_leaf_live_driver.py'],
        unexecuted='Original owner-only resource197 kill/drop success branch; prior failed/partial reports remain unchanged.'),
    't625':dict(head='db61339',pairs=[('db61339','75f3771')],
        files=['docs/tasks/T625-leaf-pickup-continuation-live.md','tests/browser/test_leaf_pickup_continuation_live.py','tests/unit/test_leaf_pickup_continuation_live_driver.py'],
        unexecuted='Original old-ground-leaf pickup followed by same-run explicit resync/receipt branch; prior partial remains unchanged.')}


def main(execute=False):
    assert git('branch','--show-current').strip()==b'codex/1707-complete-client'
    decision=ROOT/'docs/tasks/T665-retired-leaf-driver-audit.md'
    assert 'root 接受历史工具交付并退役旧执行方案' in decision.read_text()
    report=dict(status='audited_retired_integrated_probes',decision_sha256=sha(decision.read_bytes()),tasks=[])
    for task,info in TASKS.items():
        tree=Path('/Users/jun/.codex/worktrees')/task/'lrmm-web'
        head=git('rev-parse','HEAD',cwd=tree).decode().strip();assert head==git('rev-parse',info['head']).decode().strip()
        branch=git('branch','--show-current',cwd=tree).decode().strip();assert branch.startswith('codex/'+task+'-')
        assert not git('status','--porcelain','--untracked-files=all','--ignored',cwd=tree)
        assert not (tree/'var').exists()
        assert set(git('rev-list','HEAD..'+head).decode().split())=={git('rev-parse',a).decode().strip() for a,b in info['pairs']}
        patches=[]
        for original,integrated in info['pairs']:
            patch=git('diff','--binary',original+'^',original)
            assert patch==git('diff','--binary',integrated+'^',integrated)
            git('merge-base','--is-ancestor',integrated,'HEAD')
            patches.append(dict(original=original,integrated=integrated,binary_patch_sha256=sha(patch)))
        files={}
        for name in info['files']:
            original=git('show',head+':'+name);current=(ROOT/name).read_bytes()
            if task=='t613' and name.endswith('/test_natural_leaf_live.py'):
                assert original==git('show','e94cf81^:'+name)
                assert current==git('show','e94cf81:'+name)
            else:assert original==current
            files[name]=dict(original_sha256=sha(original),current_sha256=sha(current))
        report['tasks'].append(dict(task=task,tree=str(tree),branch=branch,head=head,patches=patches,files=files,
            unexecuted_paths_retained=info['unexecuted'],unique_unsaved_artifacts=[],worktree_removed=False,branch_removed=False))
    if execute:
        output=ROOT/'docs/evidence/retired-leaf-driver-cleanup.json';assert not output.exists()
        def save():output.write_text(json.dumps(report,indent=2)+'\n')
        for row in report['tasks']:
            folder=ROOT/'var/milestone-archives'/row['task'];folder.mkdir(parents=True,exist_ok=True)
            bundle=folder/'retired-integrated-branch.bundle';assert not bundle.exists()
            git('bundle','create',str(bundle),row['branch']);git('bundle','verify',str(bundle))
            assert (row['head']+' refs/heads/'+row['branch']).encode() in git('bundle','list-heads',str(bundle))
            row.update(bundle=str(bundle.relative_to(ROOT)),bundle_sha256=sha(bundle.read_bytes()),bundle_verified=True)
        save()
        for row in report['tasks']:
            assert not git('status','--porcelain','--untracked-files=all','--ignored',cwd=Path(row['tree']))
            git('worktree','remove',row['tree']);row['worktree_removed']=True;save()
            assert git('rev-parse',row['branch']).decode().strip()==row['head']
            git('branch','-D',row['branch']);row['branch_removed']=True;save()
        report['status']='removed_two_retired_integrated_leaf_probes';save()
    print(json.dumps(dict(status=report['status'],tasks=[r['task'] for r in report['tasks']])))


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--execute']);main('--execute' in sys.argv[1:])
