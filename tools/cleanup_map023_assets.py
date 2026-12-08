"""Archive accepted T604/T614 task trees, verify every retained artifact, remove.

Dry run by default. Full binary patch equivalence and full-history bundles are
required before removal. Remaining visual scope stays in the main task records.
"""
import json
from pathlib import Path
import sys
from cleanup_quest2_milestone import ROOT, git, sha

PAIRS = {'t604':('bdfd0e3','4138f04'), 't614':('5ce8ed6','30e084e')}


def main(execute=False):
    assert git('branch','--show-current').strip() == b'codex/1707-complete-client'
    assert (ROOT/'docs/tasks/T637-visual-closeout.md').is_file()
    assert json.loads((ROOT/'docs/evidence/t627-root-verification-01.json').read_text())['status'] == 'verified_pet_cycle_and_personal_leaf_pickup'
    result = dict(status='audited',acceptance='T637 root historical image review; original assets integrated, actual traversal, battle and recovery evidence reused. Full visual scope remains open.',tasks=[])
    for task,(original,integrated) in PAIRS.items():
        tree = Path('/Users/jun/.codex/worktrees')/task/'lrmm-web'
        assert not git('status','--porcelain','--untracked-files=all',cwd=tree)
        head = git('rev-parse','HEAD',cwd=tree).decode().strip()
        branch = git('branch','--show-current',cwd=tree).decode().strip()
        assert branch.startswith('codex/'+task+'-')
        assert head == git('rev-parse',original).decode().strip() == git('rev-parse',branch).decode().strip()
        assert set(git('rev-list','HEAD..'+head).decode().split()) == {head}
        patch = git('diff','--binary',original+'^',original)
        assert patch == git('diff','--binary',integrated+'^',integrated)
        git('merge-base','--is-ancestor',integrated,'HEAD')
        source = tree/'var'/ (task+'-assets')
        archive = ROOT/'var/milestone-archives'/task/'delivery'
        actual = {str(p.relative_to(source)):sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        saved = {str(p.relative_to(archive)):sha(p.read_bytes()) for p in archive.rglob('*') if p.is_file()}
        assert actual == saved and 'archive-manifest.json' in actual
        ignored = git('ls-files','--others','--ignored','--exclude-standard',cwd=tree).decode().splitlines()
        for name in ignored:
            p = tree/name
            assert p.is_file() and not p.is_symlink()
            assert p.is_relative_to(source) or ('__pycache__' in p.parts and p.suffix == '.pyc')
        result['tasks'].append(dict(task=task,tree=str(tree),branch=branch,head=head,
            original=original,integrated=integrated,binary_patch_sha256=sha(patch),
            archived_files=len(actual),artifact_hashes=actual,ignored_files=len(ignored),
            worktree_removed=False,branch_removed=False))
    if execute:
        evidence = ROOT/'docs/evidence/map023-assets-cleanup.json'
        assert not evidence.exists()
        def save(): evidence.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        for row in result['tasks']:
            bundle = ROOT/'var/milestone-archives'/row['task']/'accepted-task-branch.bundle'
            assert not bundle.exists()
            git('bundle','create',str(bundle),row['branch']); git('bundle','verify',str(bundle))
            assert (row['head']+' refs/heads/'+row['branch']).encode() in git('bundle','list-heads',str(bundle))
            row.update(bundle=str(bundle.relative_to(ROOT)),bundle_sha256=sha(bundle.read_bytes()),bundle_verified=True)
        save()
        for row in result['tasks']:
            assert not git('status','--porcelain','--untracked-files=all',cwd=Path(row['tree']))
            git('worktree','remove',row['tree']); row['worktree_removed']=True; save()
            assert git('rev-parse',row['branch']).decode().strip() == row['head']
            git('branch','-D',row['branch']); row['branch_removed']=True; save()
        result['status']='removed_two_accepted_map_asset_checkouts'; save()
    print(json.dumps(dict(status=result['status'],tasks=[r['task'] for r in result['tasks']])))


if __name__ == '__main__':
    assert sys.argv[1:] in ([],['--execute'])
    main(bool(sys.argv[1:]))
