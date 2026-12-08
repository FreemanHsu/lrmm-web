"""Root cleanup of three accepted swap tasks; dry-run unless --execute."""
import json
from pathlib import Path
import sys
from cleanup_quest2_milestone import ROOT,git,sha
PAIRS={'t633':('685a87b','c3d6182'),'t634':('5614094','57aaeb1'),'t636':('4efb8cd','e000d79')}


def main(execute=False):
    assert git('branch','--show-current').strip()==b'codex/1707-complete-client'
    for name,status in [('t634-root-verification-01.json','verified_actual_swap_roundtrip_and_recovery'),
                        ('t636-root-verification-01.json','verified_actual_swap_source85_recovery')]:
        assert json.loads((ROOT/'docs/evidence'/name).read_text())['status']==status
    result=dict(status='audited',tasks=[],scope='Plain distinct single-item swap normal UI, first85 interruption and authoritative recovery. Other types/SQL serial remain open.')
    for task,(original,integrated) in PAIRS.items():
        tree=Path('/Users/jun/.codex/worktrees')/task/'lrmm-web'
        branch=git('branch','--show-current',cwd=tree).decode().strip()
        head=git('rev-parse','HEAD',cwd=tree).decode().strip()
        assert branch.startswith('codex/'+task+'-') and head==git('rev-parse',original).decode().strip()
        assert not git('status','--porcelain','--untracked-files=all',cwd=tree)
        assert not git('ls-files','--others','--ignored','--exclude-standard',cwd=tree)
        assert set(git('rev-list','HEAD..'+head).decode().split())=={head}
        patch=git('diff','--binary',original+'^',original)
        assert patch==git('diff','--binary',integrated+'^',integrated)
        git('merge-base','--is-ancestor',integrated,'HEAD')
        result['tasks'].append(dict(task=task,tree=str(tree),branch=branch,head=head,original=original,
            integrated=integrated,binary_patch_sha256=sha(patch),untracked_or_ignored_files=0,
            worktree_removed=False,branch_removed=False))
    if execute:
        path=ROOT/'docs/evidence/inventory-swap-milestone-cleanup.json';assert not path.exists()
        def save():path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        for row in result['tasks']:
            directory=ROOT/'var/milestone-archives'/row['task'];directory.mkdir(parents=True,exist_ok=True)
            bundle=directory/'accepted-task-branch.bundle';assert not bundle.exists()
            git('bundle','create',str(bundle),row['branch']);git('bundle','verify',str(bundle))
            assert (row['head']+' refs/heads/'+row['branch']).encode() in git('bundle','list-heads',str(bundle))
            row.update(bundle=str(bundle.relative_to(ROOT)),bundle_sha256=sha(bundle.read_bytes()),bundle_verified=True)
        save()
        for row in result['tasks']:
            assert not git('status','--porcelain','--untracked-files=all',cwd=Path(row['tree']))
            assert not git('ls-files','--others','--ignored','--exclude-standard',cwd=Path(row['tree']))
            git('worktree','remove',row['tree']);row['worktree_removed']=True;save()
            assert git('rev-parse',row['branch']).decode().strip()==row['head']
            git('branch','-D',row['branch']);row['branch_removed']=True;save()
        result['status']='removed_three_accepted_swap_checkouts';save()
    print(json.dumps(dict(status=result['status'],tasks=[r['task'] for r in result['tasks']])))


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--execute']);main(bool(sys.argv[1:]))
