"""Root cleanup of fixed accepted milestones; dry-run unless --execute."""
import json
from pathlib import Path
import sys
from cleanup_quest2_milestone import ROOT,git,sha
PAIRS={'t633':('685a87b','c3d6182'),'t634':('5614094','57aaeb1'),'t636':('4efb8cd','e000d79')}


def main(execute=False,map_npcs=False,paid_revive=False,revive_recovery=False,synthesis_query=False,synthesis_execution=False,synthesis_partners=False):
    assert git('branch','--show-current').strip()==b'codex/1707-complete-client'
    assert sum((map_npcs,paid_revive,revive_recovery,synthesis_query,synthesis_execution,synthesis_partners)) <= 1
    proofs=([('t639-root-verification-01.json','verified_map023_npc_art_movement_recovery')] if map_npcs else
        [('t634-root-verification-01.json','verified_actual_swap_roundtrip_and_recovery'),
         ('t636-root-verification-01.json','verified_actual_swap_source85_recovery')])
    pairs={'t638':('7ba6647','f6c639d'),'t639':('4ec1d05','bd1bf97')} if map_npcs else PAIRS
    if paid_revive:
        proofs=[('t641-root-verification-01.json','verified_actual_paid_revive_and_reentry'),
                ('t643-root-verification-01.json','verified_selected_paid_revive_saved_fields')]
        pairs={'t641':('eebc029','3c01990'),'t643':('ca122f5','f8c4a99')}
    if revive_recovery:
        proofs=[('t644-root-verification-01.json','verified_actual_paid_revive_BE_recovery')]
        pairs={'t644':('fb23ec0','afac816'),'t646':('615c2d8','a5796b2')}
    if synthesis_query:
        proofs=[('t649-root-verification-01.json','verified_actual_normal_synthesis_query_recovery')]
        pairs={'t647':('c4fd27f','35e83be'),'t648':('d226d79','20456b9'),'t649':('4194584','80282ee')}
    if synthesis_execution:
        proofs=[('t650-root-verification-01.json','verified_bounded_actual_configuration'),
                ('t652-regression-01.json','default_passed_with_separately_checked_followups')]
        pairs={'t650':('ed35647','c8b2dbc'),'t651':('028840f','129bf4d'),'t653':('9f2b082','7ecb4d0')}
    if synthesis_partners:
        proofs=[('t655-root-verification-01.json','verified_actual_current_pet_partners')]
        pairs={'t655':('8bd0fcb','42eb3fa'),'t656':('954601c','5fd6474')}
    for name,status in proofs:
        assert json.loads((ROOT/'docs/evidence'/name).read_text())['status']==status
    result=dict(status='audited',tasks=[],scope=('Original NPC39/223 art, actual movement, refresh and recovery; services and Windows parity remain open.' if map_npcs else
        'Plain distinct single-item swap normal UI, first85 interruption and authoritative recovery. Other types/SQL serial remain open.'))
    if paid_revive:
        result['scope']='Normal paid revival, four return gates, refresh/reentry and selected wallet/pet SQL. Partial-payment cut, real refusal and other levels remain open.'
    if revive_recovery:
        result['scope']='Actual paid revival BE-only recovery; T646 finite static synthesis contract accepted separately, no synthesis gameplay claim.'
    if synthesis_query:
        result['scope']='Normal UI readonly synthesis C1/C2 query, cancel/refresh/reentry and full unchanged assets. A0/random outcomes remain open.'
    if synthesis_execution:
        result['scope']='Actual bounded configuration only; execution model/UI accepted offline with root review. No real A0, random outcome, technique growth or save claim; profile provider remains unavailable.'
    if synthesis_partners:
        result['scope']='Actual bounded partner configuration and offline original44/A3 technique integration. No natural core acquisition, real synthesis or save claim.'
    def ignored_archive(tree,task):
        ignored=git('ls-files','--others','--ignored','--exclude-standard',cwd=tree).decode().splitlines()
        if task!='t638':assert not ignored;return {}
        source=tree/'var/t638-assets';archive=ROOT/'var/milestone-archives/t638/delivery'
        actual={str(p.relative_to(source)):sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        saved={str(p.relative_to(archive)):sha(p.read_bytes()) for p in archive.rglob('*') if p.is_file()}
        assert actual==saved and len(actual)==31 and 'delivery-manifest.json' in actual
        for name in ignored:
            p=tree/name;assert p.is_file() and not p.is_symlink()
            assert p.is_relative_to(source) or ('__pycache__' in p.parts and p.suffix=='.pyc')
        return actual
    for task,(original,integrated) in pairs.items():
        tree=Path('/Users/jun/.codex/worktrees')/task/'lrmm-web'
        branch=git('branch','--show-current',cwd=tree).decode().strip()
        head=git('rev-parse','HEAD',cwd=tree).decode().strip()
        assert branch.startswith('codex/'+task+'-') and head==git('rev-parse',original).decode().strip()
        assert not git('status','--porcelain','--untracked-files=all',cwd=tree)
        archived=ignored_archive(tree,task)
        original_base='61a35e2^' if task=='t650' else 'd490b93' if task=='t644' else '856d63c^' if task=='t648' else original+'^'
        integrated_base='0a0d5b3^' if task=='t644' else integrated+'^'
        original_commits=set(git('rev-list',original_base+'..'+head).decode().split())
        assert len(original_commits)==(2 if task in ('t644','t648','t650') else 1)
        assert set(git('rev-list','HEAD..'+head).decode().split())==original_commits
        patch=git('diff','--binary',original_base,original)
        if task in ('t648','t650'):
            # Root commits between the two integrations must not be mistaken for
            # agent changes. Check each complete patch and both ancestry links.
            per_commit=(('61a35e2','5ee48f7'),('ed35647','c8b2dbc')) if task=='t650' else (('856d63c','7df6e5c'),('d226d79','20456b9'))
            for source,target in per_commit:
                assert git('diff','--binary',source+'^',source)==git('diff','--binary',target+'^',target)
                git('merge-base','--is-ancestor',target,'HEAD')
            integrated_base='per-commit:'+','.join(source+'->'+target for source,target in per_commit)
        else:
            assert patch==git('diff','--binary',integrated_base,integrated)
        git('merge-base','--is-ancestor',integrated,'HEAD')
        result['tasks'].append(dict(task=task,tree=str(tree),branch=branch,head=head,original=original,
            integrated=integrated,original_base=original_base,integrated_base=integrated_base,
            original_commits=sorted(original_commits),binary_patch_sha256=sha(patch),archived_files=archived,
            worktree_removed=False,branch_removed=False))
    if execute:
        filename=('pet-synthesis-partners-technique-cleanup.json' if synthesis_partners else
                  'pet-synthesis-execution-preparation-cleanup.json' if synthesis_execution else
                  'pet-synthesis-query-milestone-cleanup.json' if synthesis_query else
                  'paid-revive-recovery-milestone-cleanup.json' if revive_recovery else
                  'paid-revive-milestone-cleanup.json' if paid_revive else
                  'map023-npc-milestone-cleanup.json' if map_npcs else 'inventory-swap-milestone-cleanup.json')
        path=ROOT/'docs/evidence'/filename;assert not path.exists()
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
            assert ignored_archive(Path(row['tree']),row['task'])==row['archived_files']
            git('worktree','remove',row['tree']);row['worktree_removed']=True;save()
            assert git('rev-parse',row['branch']).decode().strip()==row['head']
            git('branch','-D',row['branch']);row['branch_removed']=True;save()
        result['status']=('removed_two_accepted_synthesis_partner_technique_checkouts' if synthesis_partners else
                          'removed_three_accepted_synthesis_preparation_checkouts' if synthesis_execution else
                          'removed_three_accepted_synthesis_query_checkouts' if synthesis_query else
                          'removed_accepted_recovery_and_contract_checkouts' if revive_recovery else
                          'removed_two_accepted_revive_checkouts' if paid_revive else
                          'removed_two_accepted_npc_checkouts' if map_npcs else 'removed_three_accepted_swap_checkouts');save()
    print(json.dumps(dict(status=result['status'],tasks=[r['task'] for r in result['tasks']])))


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--execute'],['--map-npcs'],['--map-npcs','--execute'],
                           ['--paid-revive'],['--paid-revive','--execute'],
                           ['--revive-recovery'],['--revive-recovery','--execute'],
                           ['--synthesis-query'],['--synthesis-query','--execute'],
                           ['--synthesis-execution'],['--synthesis-execution','--execute'],
                           ['--synthesis-partners'],['--synthesis-partners','--execute'])
    main('--execute' in sys.argv[1:],'--map-npcs' in sys.argv[1:],'--paid-revive' in sys.argv[1:],
         '--revive-recovery' in sys.argv[1:],'--synthesis-query' in sys.argv[1:],'--synthesis-execution' in sys.argv[1:],'--synthesis-partners' in sys.argv[1:])
