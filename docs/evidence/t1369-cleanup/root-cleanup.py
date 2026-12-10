from pathlib import Path
import hashlib,json,subprocess
ROOT=Path('/Users/jun/Repos/lrmm-web');WT=Path('/Users/jun/.codex/worktrees/t1357/lrmm-web')
REF='refs/heads/codex/t1357-counter-learning-three';OLD='de2f366e8a8b4e18a43456939291fe8ffabeee0e';NEW='759389737421ea9160381d1f084553b957d71e73'
def git(*a,cwd=ROOT):return subprocess.check_output(['git',*a],cwd=cwd)
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,v):
 assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
assert git('rev-parse','HEAD',cwd=WT).decode().strip()==OLD
assert git('rev-parse',REF).decode().strip()==OLD
assert not git('status','--porcelain',cwd=WT)
assert git('diff',OLD+'^',OLD,'--binary','--full-index')==git('diff',NEW+'^',NEW,'--binary','--full-index')
subprocess.run(['git','merge-base','--is-ancestor',NEW,'HEAD'],cwd=ROOT,check=True)
checks=json.loads((ROOT/'var/t1369/checks.json').read_text())
files=git('ls-files','--others','--ignored','--exclude-standard','-z',cwd=WT).decode().split('\0');files=[p for p in files if p]
assert len(files)==19 and all(p.startswith('var/t1357/') for p in files)
archive=[]
for name in files:
 p=WT/name;q=ROOT/'docs/evidence/t1357-delivery'/p.name
 assert p.is_file() and not p.is_symlink() and p.read_bytes()==q.read_bytes()
 archive.append(dict(source=name,archive=str(q.relative_to(ROOT)),sha256=sha(p.read_bytes())))
cwd=subprocess.run(['lsof','-n','-P','-a','-d','cwd','-F','pn'],capture_output=True,text=True)
assert cwd.returncode==0 and not cwd.stderr and not any(line[1:]==str(WT) or line[1:].startswith(str(WT)+'/') for line in cwd.stdout.splitlines() if line.startswith('n'))
out=ROOT/'var/milestone-archives/t1357';out.mkdir(parents=True,exist_ok=True);bundle=out/'delivery.bundle';assert not bundle.exists()
git('bundle','create',str(bundle),REF)
verify=git('bundle','verify',str(bundle));heads=git('bundle','list-heads',str(bundle)).decode();assert OLD+' '+REF in heads
digest=sha(bundle.read_bytes())
put(out/'recovery.json',dict(worktree=str(WT),branch=REF,original_commit=OLD,integrated_commit=NEW,main_head=git('rev-parse','HEAD').decode().strip(),bundle=str(bundle),bundle_sha256=digest,heads=heads,archived_files=archive,method='patch byte equality; ignored files individually archived then removed; non-force worktree remove; expected-old ref deletion'))
for row in archive:
 p=WT/row['source'];assert sha(p.read_bytes())==row['sha256'];p.unlink()
git('worktree','remove',str(WT))
git('update-ref','-d',REF,OLD)
assert not WT.exists() and str(WT) not in git('worktree','list','--porcelain').decode()
assert sha(bundle.read_bytes())==digest;git('bundle','verify',str(bundle))
put(out/'cleanup.json',dict(status='tree_and_branch_removed',bundle_sha256=digest,worktree_absent=True,integrated_commit=NEW,unique_files_archived=len(archive),attachment_unlinked=False))
print(json.dumps(dict(status='tree_and_branch_removed',archived_files=len(archive),bundle_sha256=digest)))
