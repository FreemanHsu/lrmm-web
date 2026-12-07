"""T358 root executor: recheck accepted task refs/artifacts, bundle, remove.

Requires the fixed completed audit and verified private artifact archive. Never
resets, checks out, prunes, rewrites main, or deletes recovery/archive refs.
"""
import sys,json,hashlib,re,subprocess
from pathlib import Path
from datetime import datetime,timezone
import audit_milestone_worktrees as audit
import archive_milestone_artifacts as archive
ROOT=audit.ROOT
PLAN=ROOT/'var/t358-worktree-audit.json'
PLAN_SHA='c4920a1707ca7615e8b74ea89eb5e68185cedeabfa6a0cf2719f563aba8bcfd9'
BACKUP=ROOT/'var/milestone-archives/t353'
ARCHIVE_SHA='328ce2f0ffb538df6af94fc3afebf7dc0e4bc58c071f1158792a64211e4f613c'
OUTPUT=ROOT/'var/t358-cleanup-result.json'

def need(ok):
    if not ok:raise ValueError('Cleanup precondition changed; no further removal')

def main():
    need(sys.argv[1:]==['--execute-reviewed-plan'])
    need(not OUTPUT.exists() and archive.digest(PLAN)==PLAN_SHA
         and archive.digest(BACKUP/'manifest.json')==ARCHIVE_SHA)
    plan=json.loads(PLAN.read_text());backup=json.loads((BACKUP/'manifest.json').read_text())
    need(plan['inactive_tasks_root_attested'] is True and backup['complete'] is True)
    baseline=plan['integration_baseline'];need(audit.git('branch','--show-current').strip()=='codex/1707-complete-client')
    need(subprocess.run(['git','merge-base','--is-ancestor',baseline,'HEAD'],cwd=ROOT).returncode==0)
    rows=[r for r in plan['worktrees'] if r['classification'].startswith('candidate_')]
    need(len(rows)==31)
    saved={r['path']:r for r in backup['worktrees']}
    proofs=[]
    for row in rows:
        p=Path(row['path']);branch=row['branch'];head=row['head']
        need(p.parent.parent==Path('/Users/jun/.codex/worktrees') and p.name=='lrmm-web'
             and p.resolve()==p and re.fullmatch(r'codex/t[0-9]+-[a-z0-9-]+',branch))
        need(audit.git('rev-parse','HEAD',cwd=p).strip()==head
             and audit.git('branch','--show-current',cwd=p).strip()==branch
             and audit.git('rev-parse',branch).strip()==head)
        need(not audit.git('status','--porcelain','--untracked-files=all',cwd=p).strip())
        inv=audit.inventory(p,baseline)
        need(not any(inv[k] for k in ['protected','symlinks','untracked_files','other_ignored']))
        need(inv['var_artifacts']==row['inventory']['var_artifacts'])
        need(audit.acceptance(row['task'],baseline)==row['acceptance'])
        for commit in row['unique_commits']:
            need(audit.stable_ids(commit['commit'],single=True)[0][0]==commit['stable_patch_id'])
            if commit.get('equivalent_main_commits'):
                for target in commit['equivalent_main_commits']:
                    need(audit.stable_ids(target,single=True)[0][0]==commit['stable_patch_id'])
                    need(subprocess.run(['git','merge-base','--is-ancestor',target,baseline],cwd=ROOT).returncode==0)
            else:need(audit.manual_equivalence(commit['commit'],baseline)==commit['manual_integration'])
        if inv['var_files']:
            saved_row=saved[str(p)];target=Path(saved_row['archive'])
            need(saved_row['head']==head and target.parent.parent==BACKUP
                 and target==BACKUP/p.parent.name/'var')
            need(archive.manifest(p/'var')==saved_row['manifest']==archive.manifest(target))
            for artifact in inv['var_artifacts']:
                item=saved_row['manifest'][artifact['path'][4:]]
                need(item=={'kind':'file','size':artifact['bytes'],'sha256':artifact['sha256']})
        proofs.append({'path':str(p),'branch':branch,'head':head,'task':row['task'],
                       'var_files':inv['var_files'],'var_bytes':inv['var_bytes']})
    bundle=BACKUP/'old-task-branches.bundle';need(not bundle.exists())
    subprocess.run(['git','bundle','create',str(bundle),*[r['branch'] for r in rows]],cwd=ROOT,check=True,capture_output=True)
    subprocess.run(['git','bundle','verify',str(bundle)],cwd=ROOT,check=True,capture_output=True)
    refs={line.split()[1]:line.split()[0] for line in audit.git('bundle','list-heads',str(bundle)).splitlines()}
    need(all(refs.get('refs/heads/'+r['branch'])==r['head'] for r in rows))
    report=dict(tool='T358-root',started_utc=datetime.now(timezone.utc).isoformat(),complete=False,
                source_sha256=archive.digest(Path(__file__)),plan_sha256=PLAN_SHA,archive_manifest_sha256=ARCHIVE_SHA,
                bundle=str(bundle),bundle_sha256=archive.digest(bundle),checked=proofs,removed=[],
                retained=['main','codex/1707-complete-client'],app_attachments_removed=False)
    def save():OUTPUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    save()
    try:
        for row in rows:
            p=Path(row['path'])
            need(audit.git('rev-parse','HEAD',cwd=p).strip()==row['head']
                 and not audit.git('status','--porcelain','--untracked-files=all',cwd=p).strip())
            # Clean tracked/untracked state proved; ignored artifacts are already
            # copied and hashed. No force worktree removal is used.
            subprocess.run(['git','worktree','remove',str(p)],cwd=ROOT,check=True,capture_output=True)
            report['removed'].append({'path':str(p),'branch':row['branch'],'head':row['head'],
                                      'worktree_removed':True,'branch_removed':False});save()
            need(audit.git('rev-parse',row['branch']).strip()==row['head'])
            # Cherry-picked refs are deliberately non-ancestors. The proofs and
            # verified full Git bundle above replace the ancestor-only -d test.
            subprocess.run(['git','branch','-D',row['branch']],cwd=ROOT,check=True,capture_output=True)
            report['removed'][-1]['branch_removed']=True;save()
        report['complete']=True
    except Exception as error:
        report['failure_type']=type(error).__name__
        raise
    finally:
        report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    print(json.dumps({'complete':True,'worktrees':len(report['removed']),'branches':sum(r['branch_removed'] for r in report['removed']),
                      'retained':report['retained'],'report_sha256':archive.digest(OUTPUT)}))
if __name__=='__main__':main()
