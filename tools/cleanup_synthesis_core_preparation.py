"""Root cleanup of stopped and integrated T657/T659; dry-run by default."""
import json
from pathlib import Path
import shutil
import sys
from cleanup_quest2_milestone import ROOT, git, sha

PAIRS = {'t657': ('dbce200', '643aadc'), 't659': ('74d3a31', '162265a')}


def main(execute=False, browser=False, core=False, core_return=False, synthesis_result=False, synthesis_save=False, generated_preparation=False):
    assert git('branch', '--show-current').strip() == b'codex/1707-complete-client'
    if generated_preparation:
        assert json.loads((ROOT/'docs/evidence/t673-root-offline-review.json').read_text())['status']=='verified_offline_partner_cycle_driver'
        assert json.loads((ROOT/'docs/evidence/t674-root-cache-01.json').read_text())['status']=='verified_original_synthesis_npc_art_cache'
        assert json.loads((ROOT/'docs/evidence/t675-regression-03.json').read_text())['exit_code']==0
    elif synthesis_save:
        assert json.loads((ROOT/'docs/evidence/t671-root-verification-01.json').read_text())['status']=='verified_selected_synthesis_saved_fields'
    elif synthesis_result:
        assert json.loads((ROOT/'docs/evidence/t670-root-verification-01.json').read_text())['status']=='verified_synthesis_result_display_and_recovery'
        assert json.loads((ROOT/'docs/evidence/t668-root-verification-01.json').read_text())['actual_success'] is True
    elif core_return:
        assert json.loads((ROOT/'docs/evidence/t666-root-verification-04.json').read_text())['status']=='verified_effective_synthesis_query_and_recovery'
    elif core:
        assert json.loads((ROOT/'docs/evidence/t660-root-verification-08.json').read_text())['status']=='verified_natural_core_pickup_and_recovery'
    elif browser:
        assert json.loads((ROOT/'docs/evidence/t661-root-verification-02.json').read_text())['status'] == 'verified_offline_synthesis_execution_browser'
    else:
        assert json.loads((ROOT/'docs/evidence/t657-root-verification-01.json').read_text())['status'] == 'verified_actual_synthesis_partner_spawn_configuration'
        assert json.loads((ROOT/'docs/evidence/t659-root-cache-01.json').read_text())['asset_tests_passed'] is True
    result = dict(status='audited', scope=('Offline actual Chrome, synthetic synthesis UI only; real A0 remains unverified.' if browser else 'Bounded actual spawn configuration and original partner art. No natural core or synthesis gameplay acceptance.'), tasks=[])
    pairs = {'t661': ('024132f', '1d3250c')} if browser else PAIRS
    if core:
        result['scope']='Natural resource21 core pickup and actual recovery accepted; original synthesis A0 remains unverified.'
        pairs={'t660':('a628608','3d72649')}
    if core_return:
        result['scope']='Revival/recall, actual return, effective C2, cancel and recovery accepted across root fixes; no A0 claim.'
        pairs={'t664':('5dde429','2a95a10')}
    if synthesis_result:
        result['scope']='Actual single synthesis economic success, corrected empty equipment capacity and normal result display/recovery accepted. Original failed report preserved; direct confirmed UI and random failure remain incomplete.'
        pairs={'t668':('1b550a4','dfdb355')}
    if synthesis_save:
        result['scope']='Bounded actual six SELECTs verify selected saved gold, twelve inventory slots and six pets. Technique SQL, full save and crash durability remain unverified.'
        pairs={'t671':('6e8abf6','4e724d7')}
    if generated_preparation:
        result['scope']='Root-reviewed offline partner driver and original NPC18/19 art/cache accepted. Actual next partner acquisition and map visual/movement verification remain tracked in root tasks; active T676 retained.'
        pairs={'t673':('18cbbf0','9260888'),'t674':('6e8a84b','1aac1a3')}
    for task, (original, integrated) in pairs.items():
        tree = Path('/Users/jun/.codex/worktrees')/task/'lrmm-web'
        branch = git('branch', '--show-current', cwd=tree).decode().strip()
        head = git('rev-parse', 'HEAD', cwd=tree).decode().strip()
        assert branch.startswith('codex/'+task+'-') and head == git('rev-parse', original).decode().strip()
        assert not git('status', '--porcelain', '--untracked-files=all', cwd=tree)
        ignored = git('ls-files', '--others', '--ignored', '--exclude-standard', cwd=tree).decode().splitlines()
        if task == 't674':
            manifest = json.loads((tree/'var/t674-assets/delivery-manifest.json').read_text())
            expected = {'var/t674-assets/'+n for n in manifest['files']} | {'var/t674-assets/delivery-manifest.json'}
            assert set(ignored)==expected
            accepted = json.loads((ROOT/'docs/evidence/t674-root-cache-01.json').read_text())
            assert sha((tree/'var/t674-assets/delivery-manifest.json').read_bytes()) == accepted['archive_manifest_sha256']
            for name,meta in manifest['files'].items():
                assert sha((tree/'var/t674-assets'/name).read_bytes())==meta['sha256']
        else:
            assert ignored == (['var/t659-assets/tests.log'] if task == 't659' else [])
        assert set(git('rev-list', 'HEAD..'+head).decode().split()) == {head}
        patch = git('diff', '--binary', original+'^', original)
        assert patch == git('diff', '--binary', integrated+'^', integrated)
        git('merge-base', '--is-ancestor', integrated, 'HEAD')
        result['tasks'].append(dict(task=task, tree=str(tree), branch=branch, head=head,
            original=original, integrated=integrated, binary_patch_sha256=sha(patch),
            artifacts={name:sha((tree/name).read_bytes()) for name in ignored},
            worktree_removed=False, branch_removed=False))
    if execute:
        path = ROOT/'docs/evidence'/('generated-pet-preparation-cleanup.json' if generated_preparation else 'synthesis-save-cleanup.json' if synthesis_save else 'synthesis-result-cleanup.json' if synthesis_result else 'synthesis-core-return-cleanup.json' if core_return else 'synthesis-natural-core-cleanup.json' if core else 'synthesis-execution-browser-cleanup.json' if browser else 'synthesis-core-preparation-cleanup.json')
        assert not path.exists()
        def save(): path.write_text(json.dumps(result, indent=2)+'\n')
        for row in result['tasks']:
            archive = ROOT/'var/milestone-archives'/row['task']
            archive.mkdir(parents=True, exist_ok=True)
            for name, digest in row['artifacts'].items():
                source = Path(row['tree'])/name
                assert source.is_file() and not source.is_symlink() and sha(source.read_bytes()) == digest
                relative = Path(name).relative_to('var/t674-assets') if row['task']=='t674' else Path(name)
                target = archive/'delivery'/relative
                target.parent.mkdir(parents=True, exist_ok=True)
                if row['task']=='t674' and target.exists():
                    assert target.is_file() and not target.is_symlink() and sha(target.read_bytes())==digest
                else:
                    assert not target.exists()
                    shutil.copyfile(source, target)
                assert sha(target.read_bytes()) == digest
            bundle = archive/'accepted-task-branch.bundle'
            assert not bundle.exists()
            git('bundle', 'create', str(bundle), row['branch'])
            git('bundle', 'verify', str(bundle))
            assert (row['head']+' refs/heads/'+row['branch']).encode() in git('bundle', 'list-heads', str(bundle))
            row.update(bundle=str(bundle.relative_to(ROOT)), bundle_sha256=sha(bundle.read_bytes()), bundle_verified=True)
        save()
        for row in result['tasks']:
            tree = Path(row['tree'])
            assert not git('status', '--porcelain', '--untracked-files=all', cwd=tree)
            assert set(git('ls-files', '--others', '--ignored', '--exclude-standard', cwd=tree).decode().splitlines()) == set(row['artifacts'])
            assert all(sha((tree/name).read_bytes()) == digest for name,digest in row['artifacts'].items())
            git('worktree', 'remove', str(tree)); row['worktree_removed'] = True; save()
            assert git('rev-parse', row['branch']).decode().strip() == row['head']
            git('branch', '-D', row['branch']); row['branch_removed'] = True; save()
        result['status'] = 'removed_accepted_generated_pet_preparation_checkouts' if generated_preparation else 'removed_accepted_synthesis_save_checkout' if synthesis_save else 'removed_accepted_synthesis_result_checkout' if synthesis_result else 'removed_accepted_core_return_checkout' if core_return else 'removed_accepted_natural_core_checkout' if core else 'removed_accepted_synthesis_browser_checkout' if browser else 'removed_two_accepted_core_preparation_checkouts'; save()
    print(json.dumps(dict(status=result['status'], tasks=[r['task'] for r in result['tasks']])))


if __name__ == '__main__':
    assert sys.argv[1:] in ([], ['--execute'], ['--browser'], ['--browser', '--execute'],['--core'],['--core','--execute'],['--return'],['--return','--execute'],['--result'],['--result','--execute'],['--save'],['--save','--execute'],['--generated'],['--generated','--execute'])
    main('--execute' in sys.argv[1:], '--browser' in sys.argv[1:], '--core' in sys.argv[1:], '--return' in sys.argv[1:], '--result' in sys.argv[1:], '--save' in sys.argv[1:], '--generated' in sys.argv[1:])
