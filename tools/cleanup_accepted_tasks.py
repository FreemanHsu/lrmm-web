"""Reuse a root-reviewed exact-patch/archived-var plan to remove stopped task trees.
Without --execute this only verifies the plan. Never force-cleans or rewrites refs.
"""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
from archive_milestone_artifacts import ROOT,WORKTREES,manifest,digest

def git(*args,cwd=ROOT):return subprocess.check_output(['git',*args],cwd=cwd)
def need(ok):
    if not ok:raise ValueError('Accepted task cleanup precondition changed')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args()
    planfile=a.plan.resolve();out=a.output.resolve();base=planfile.parent
    need(base.parent==ROOT/'var/milestone-archives' and re.fullmatch(r't[0-9]+',base.name) and out.parent==ROOT/'docs/evidence' and out.name==base.name+'-milestone-cleanup.json' and not out.exists())
    plan=json.loads(planfile.read_text());saved=json.loads((base/'manifest.json').read_text())
    need(plan.get('accepted') is True and saved['complete'] is True and plan['archive_manifest_sha256']==digest(base/'manifest.json'))
    need(git('branch','--show-current').decode().strip()=='codex/1707-complete-client')
    rows=plan['rows'];need(type(rows)is list and 1<=len(rows)<=16 and len({r['task'] for r in rows})==len(rows))
    for row in rows:
        task=row['task'];tree=Path(row['worktree']);branch=row['branch']
        need(re.fullmatch(r't[0-9]+',task) and tree==WORKTREES/task/'lrmm-web' and tree.resolve()==tree and not tree.is_symlink() and re.fullmatch('codex/'+task+r'-[a-z0-9-]+',branch))
        need(row['stopped'] is True and git('rev-parse','HEAD',cwd=tree).decode().strip()==row['head']==git('rev-parse',branch).decode().strip() and git('branch','--show-current',cwd=tree).decode().strip()==branch)
        need(not git('status','--porcelain','--untracked-files=all',cwd=tree).strip())
        need(git('ls-files','--others','--ignored','--exclude-standard',cwd=tree).decode().splitlines()==row['ignored_files'] and all(n.startswith('var/') for n in row['ignored_files']))
        need(set(git('rev-list',row['base']+'..'+row['head']).decode().split())=={p['original'] for p in row['patches']})
        for proof in row['patches']:
            original,integrated=proof['original'],proof['integrated'];need(re.fullmatch(r'[a-f0-9]{40}',original) and re.fullmatch(r'[a-f0-9]{40}',integrated))
            patch=git('diff',original+'^',original,'--binary');applied=git('diff',integrated+'^',integrated,'--binary')
            if 'exact_patch_sha256' in proof:
                need(patch==applied and hashlib.sha256(patch).hexdigest()==proof['exact_patch_sha256'])
            else:
                # A prior unrelated edit can change only the index blob IDs.
                # Preserve every textual hunk/context/mode byte; binary patches
                # require exact equality and cannot use this metadata exception.
                need(b'GIT binary patch' not in patch and b'GIT binary patch' not in applied)
                normalize=lambda raw:re.sub(rb'^index [0-9a-f]+\.\.[0-9a-f]+(?= |$)',b'index <reviewed-blob-ids>',raw,flags=re.M)
                need(normalize(patch)==normalize(applied)
                     and hashlib.sha256(patch).hexdigest()==proof['original_patch_sha256']
                     and hashlib.sha256(applied).hexdigest()==proof['integrated_patch_sha256']
                     and hashlib.sha256(normalize(patch)).hexdigest()==proof['index_metadata_normalized_sha256'])
            subprocess.run(['git','merge-base','--is-ancestor',integrated,'HEAD'],cwd=ROOT,check=True)
        if row['ignored_files']:
            item=next(r for r in saved['worktrees'] if r['path']==str(tree));need(Path(item['archive'])==base/task/'var' and manifest(tree/'var')==item['manifest']==manifest(Path(item['archive'])))
    if not a.execute:print(json.dumps({'verified_tasks':len(rows),'removed':False}));return
    bundle=base/'accepted-task-branches.bundle';need(not bundle.exists());git('bundle','create',str(bundle),*[r['branch'] for r in rows]);git('bundle','verify',str(bundle))
    heads={line.split()[1]:line.split()[0] for line in git('bundle','list-heads',str(bundle)).decode().splitlines()};need(all(heads.get('refs/heads/'+r['branch'])==r['head'] for r in rows))
    result={'milestone':plan['milestone'],'rows':rows,'plan_sha256':digest(planfile),'tool_sha256':digest(Path(__file__)),'bundle':str(bundle.relative_to(ROOT)),'bundle_sha256':digest(bundle),'bundle_verified':True,'complete':False,'attachments_removed':False,'retained':['main','codex/1707-complete-client'],'retained_reasons':'Main/current integration and any task not named in reviewed plan.'}
    def save():out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    save()
    for row in rows:
        tree=Path(row['worktree']);need(not git('status','--porcelain','--untracked-files=all',cwd=tree).strip() and git('rev-parse','HEAD',cwd=tree).decode().strip()==row['head'])
        git('worktree','remove',str(tree));row['worktree_removed']=True;save()
        need(git('rev-parse',row['branch']).decode().strip()==row['head']);git('branch','-D',row['branch']);row['branch_removed']=True;save()
    result['complete']=True;save();print(json.dumps({'removed_tasks':len(rows),'bundle_verified':True}))
if __name__=='__main__':main()
