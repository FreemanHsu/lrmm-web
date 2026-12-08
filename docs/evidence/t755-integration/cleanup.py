"""Root-reviewed T755 finite cleanup. Historical, fixed refs; fails on reuse."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path.insert(0,str(ROOT/'tools'))
from archive_milestone_artifacts import manifest,digest
base=ROOT/'var/milestone-archives/t755';plan=json.loads((base/'integration-plan.json').read_text());saved=json.loads((base/'manifest.json').read_text())
git=lambda *a,cwd=ROOT:subprocess.check_output(['git',*a],cwd=cwd)
assert sys.argv[1:]==['--execute-reviewed-plan']
assert git('branch','--show-current').decode().strip()=='codex/1707-complete-client'
assert {r['task'] for r in plan['rows']}=={'t752','t753','t754'}
assert saved['complete'] and digest(base/'manifest.json')=='70d5b2b293d8a653ada69d7cd0fd3e3f12490db11e456670f7d37cf3e3de2b7d'
assert json.loads((ROOT/'docs/evidence/t755-integration/report.json').read_text())['default_regression']['exit_code']==0
result=ROOT/'docs/evidence/t755-milestone-cleanup.json';assert not result.exists()
for row in plan['rows']:
 tree=Path(row['worktree']);assert tree==Path('/Users/jun/.codex/worktrees')/row['task']/'lrmm-web' and tree.resolve()==tree
 assert row['clean'] and row['stopped'] and not git('status','--porcelain','--untracked-files=all',cwd=tree).strip()
 assert git('rev-parse','HEAD',cwd=tree).decode().strip()==row['head']==git('rev-parse',row['branch']).decode().strip()
 assert git('branch','--show-current',cwd=tree).decode().strip()==row['branch']
 assert git('ls-files','--others','--ignored','--exclude-standard',cwd=tree).decode().splitlines()==row['ignored_files']
 for p in row['patches']:
  a=git('diff',p['original']+'^',p['original'],'--binary');b=git('diff',p['integrated']+'^',p['integrated'],'--binary')
  assert a==b and hashlib.sha256(a).hexdigest()==p['exact_patch_sha256']
  subprocess.run(['git','merge-base','--is-ancestor',p['integrated'],'HEAD'],cwd=ROOT,check=True)
 if row['ignored_files']:
  item=next(x for x in saved['worktrees'] if x['path']==str(tree))
  assert manifest(tree/'var')==item['manifest']==manifest(Path(item['archive']))
bundle=base/'accepted-task-branches.bundle';assert not bundle.exists()
git('bundle','create',str(bundle),*[r['branch'] for r in plan['rows']]);git('bundle','verify',str(bundle))
heads={line.split()[1]:line.split()[0] for line in git('bundle','list-heads',str(bundle)).decode().splitlines()}
assert all(heads.get('refs/heads/'+r['branch'])==r['head'] for r in plan['rows'])
r={'milestone':'T755 finite level UI and original stun presentation; full feature debt retained','source_commit':git('rev-parse','HEAD').decode().strip(),'rows':plan['rows'],'archive_manifest_sha256':digest(base/'manifest.json'),'bundle':str(bundle.relative_to(ROOT)),'bundle_sha256':digest(bundle),'bundle_verified':True,'complete':False,'attachments_removed':False,'retained':['main','codex/1707-complete-client'],'retained_reasons':'Main and current integration; T756 stopped read-only documents already archived, no task tree.'}
def save():result.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
save()
for row in r['rows']:
 tree=Path(row['worktree']);assert not git('status','--porcelain','--untracked-files=all',cwd=tree).strip()
 git('worktree','remove',str(tree));row['worktree_removed']=True;save()
 assert git('rev-parse',row['branch']).decode().strip()==row['head']
 # Non-ancestor cherry-picks are proven equal above and retained in the full bundle.
 git('branch','-D',row['branch']);row['branch_removed']=True;save()
r['complete']=True;save();print(json.dumps({'removed_worktrees':3,'removed_task_branches':3,'main_and_integration_preserved':True}))
