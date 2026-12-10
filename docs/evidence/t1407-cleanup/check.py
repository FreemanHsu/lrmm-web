"""Read-only worktree/archive check. Writes only var/t1407, no Git mutation."""
from pathlib import Path
import datetime,gzip,hashlib,json,subprocess,os
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1407'
SPECS={'t1397':('6ff3c69c2f2176d7ad07da161162e2e59053e217','a39cb479','codex/t1397-dye808-purchase'),
       't1398':('58d5302c0b4b1c44302ce2f69ffebfbf963625ba','905fec75','codex/t1398-dye808-assets'),
       't1399':('1d9e4e5ac6dd0dd4b7a6dff6fac101042cd95fdf','1b0ffa77','codex/t1399-dye808-flow')}
def git(*args,cwd=ROOT,input=None):
 return subprocess.check_output(['git',*args],cwd=cwd,input=input,env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'})
def sha(b):return hashlib.sha256(b).hexdigest()
def decoded(p):return gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
def cache(p):return any(v in ('__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','node_modules')for v in p.parts)or p.suffix in ('.pyc','.pyo')
worktrees=git('worktree','list','--porcelain').decode();result=dict(observed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),main_head=git('rev-parse','HEAD').decode().strip(),git_worktrees=worktrees,read_only=True,mutation_performed=False,worktrees=[],active_use='Only collaborator statements; no process/file-descriptor or OS cwd scan. Recheck immediately before root cleanup.',root_remaining=['wait for selected-save milestone','create and verify recovery bundles','fresh task-use/HEAD/status/archive recheck','normal worktree removal, branch cleanup and attachment unlink by root only'])
for task,(original,integrated,branch) in SPECS.items():
 tree=Path('/Users/jun/.codex/worktrees')/task/'lrmm-web';arc=ROOT/'docs/evidence'/f'{task}-delivery'
 row=dict(task=task,path=str(tree),exists=tree.is_dir(),archive=str(arc));result['worktrees'].append(row)
 if not tree.is_dir():row['blockers']=['missing tree'];continue
 head=git('rev-parse','HEAD',cwd=tree).decode().strip();status=git('status','--porcelain=v1','--untracked-files=all',cwd=tree).decode();actualbranch=git('branch','--show-current',cwd=tree).decode().strip()
 originalpatch=git('show','--format=','--binary',original);integratedfull=git('rev-parse',integrated).decode().strip();integratedpatch=git('show','--format=','--binary',integratedfull)
 patchid=lambda b:git('patch-id','--stable',input=b).decode().split()[0]
 changed=git('diff-tree','--no-commit-id','--name-only','-r',original).decode().splitlines()
 blobs=[dict(path=name,original_blob=git('rev-parse',f'{original}:{name}').decode().strip(),integrated_blob=git('rev-parse',f'{integratedfull}:{name}').decode().strip())for name in changed]
 tracked={s.decode()for s in git('ls-files','-z','var',cwd=tree).split(b'\0')if s}
 inventory=[];block=[];counts={'tracked_inherited':0,'unique_archived':0,'cache_excluded':0}
 manifest=json.loads((arc/'root-archive.json').read_text());used=set()
 for p in sorted((tree/'var').rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(tree);name=str(rel)
  if cache(rel):counts['cache_excluded']+=1;continue
  b=p.read_bytes();record=dict(path=name,bytes=len(b),sha256=sha(b))
  if name in tracked:
   committed=git('show',f'HEAD:{name}',cwd=tree);record.update(kind='tracked_inherited',head_blob=git('rev-parse',f'HEAD:{name}',cwd=tree).decode().strip(),matches_head=b==committed)
   if b!=committed:block.append('tracked var differs:'+name)
   counts['tracked_inherited']+=1
  else:
   record['kind']='unique_var'
   expectedprefix=f'var/{task}/'
   if not name.startswith(expectedprefix):record['archive_error']='outside task directory';block.append('unmapped unique var:'+name)
   else:
    tail=name[len(expectedprefix):];candidates=[arc/tail,arc/(tail+'.gz')];matched=None
    for candidate in candidates:
     if candidate.is_file() and (candidate.read_bytes()==b or decoded(candidate)==b):matched=candidate;break
    if matched is None:record['archive_error']='missing or bytes differ';block.append('archive missing/diff:'+name)
    else:
     entry=manifest.get(tail);used.add(tail)
     record.update(archive=str(matched.relative_to(ROOT)),archive_file_sha256=sha(matched.read_bytes()),archive_content_matches=True,manifest_matches=entry==dict(bytes=len(b),sha256=sha(b)))
     if not record['manifest_matches']:block.append('archive manifest mismatch:'+tail)
     counts['unique_archived']+=1
  inventory.append(record)
 if head!=original:block.append('unexpected HEAD')
 if actualbranch!=branch:block.append('unexpected branch')
 if status:block.append('dirty status')
 if originalpatch!=integratedpatch:block.append('patch bytes differ')
 if any(v['original_blob']!=v['integrated_blob']for v in blobs):block.append('changed file blob differs')
 if set(manifest)!=used:block.append('archive manifest inventory differs')
 ignored=git('ls-files','--others','--ignored','--exclude-standard','-z',cwd=tree).split(b'\0')
 outside=[v.decode()for v in ignored if v and not v.decode().startswith('var/') and not cache(Path(v.decode()))]
 row.update(head=head,branch=actualbranch,status_porcelain=status,clean=not status,original_commit=original,integrated_commit=integratedfull,original_patch_sha256=sha(originalpatch),integrated_patch_sha256=sha(integratedpatch),patch_bytes_equal=originalpatch==integratedpatch,original_patch_id=patchid(originalpatch),integrated_patch_id=patchid(integratedpatch),changed_files=blobs,counts=counts,var_files=inventory,archive_manifest_sha256=sha((arc/'root-archive.json').read_bytes()),ignored_noncache_outside_var=outside,blockers=block,archive_candidate=not block)
 if outside:row['blockers'].append('ignored noncache outside var requires root classification');row['archive_candidate']=False
result['all_file_checks_pass']=all(v.get('archive_candidate')for v in result['worktrees'])
(OUT/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({t['task']:{k:t[k]for k in ('clean','head','patch_bytes_equal','counts','blockers','ignored_noncache_outside_var')}for t in result['worktrees']},ensure_ascii=False,indent=2))
