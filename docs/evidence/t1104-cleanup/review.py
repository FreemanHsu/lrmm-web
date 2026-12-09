from pathlib import Path
import subprocess,json,hashlib,os,datetime,gzip
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1104-cleanup-review');MAIN='7571b8a4f184a896af58a295e8f340a495fcec32'
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
def run(args,cwd=ROOT,**kw):return subprocess.check_output(args,cwd=cwd,env=ENV,**kw)
def git(*args,cwd=ROOT):return run(['git',*args],cwd=cwd,text=True).strip()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def patchid(commit):return run(['git','patch-id','--stable'],input=run(['git','show','--pretty=format:','--binary',commit])).decode().split()[0]
specs={'t1087':[('b9405bd6','6ff6f5e1')],'t1088':[('58f29260','72099e8c'),('2ec1f14f','ba713d04')],'t1090':[('8a32e589','8a21664f')],'t1096':[('8c761e33','d837d698'),('fd985a11','1dba5f95')]}
archive_dirs=['docs/evidence/t1089-other-integration','docs/evidence/t1102-delayed-shortcut-integration']
archives={};archive_manifests=[]
for directory in archive_dirs:
 manifest=ROOT/directory/'archive-manifest.json';rows=json.loads(manifest.read_text());archive_manifests.append(dict(path=str(manifest.relative_to(ROOT)),sha256=sha(manifest)))
 for q in rows:
  p=manifest.parent/q['archive'];payload=p.read_bytes();payload=gzip.decompress(payload) if p.suffix=='.gz' else payload
  assert hashlib.sha256(payload).hexdigest()==q['sha256'] and len(payload)==q['bytes'],str(p)
  archives.setdefault(q['sha256'],[]).append(dict(path=str(p.relative_to(ROOT)),original_source=q['source'],compressed=p.suffix=='.gz'))
result=dict(status='conditional_cleanup_candidates_no_mutation',reviewed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),main_head=git('rev-parse','HEAD'),expected_main=MAIN,default_regression='running per root; not queried or interrupted; milestone acceptance remains root responsibility',worktrees_porcelain=git('worktree','list','--porcelain'),archive_manifests_verified=archive_manifests,trees=[])
assert result['main_head']==MAIN
for task,pairs in specs.items():
 tree=Path('/Users/jun/.codex/worktrees')/task/'lrmm-web';head=git('rev-parse','HEAD',cwd=tree);branch=git('symbolic-ref','HEAD',cwd=tree)
 status=git('status','--porcelain=v1','--untracked-files=all',cwd=tree);assert status==''
 commits=[];changed=set()
 for original,integrated in pairs:
  o,i=git('rev-parse',original),git('rev-parse',integrated);op,ip=patchid(o),patchid(i);assert op==ip
  assert subprocess.run(['git','merge-base','--is-ancestor',i,MAIN],cwd=ROOT,env=ENV).returncode==0
  files=git('diff-tree','--no-commit-id','--name-only','-r',o).splitlines();changed.update(files)
  commits.append(dict(original=o,main_equivalent=i,patch_id=op,exact_patch_equivalent=True,files=files))
 assert head==commits[-1]['original']
 unique=git('rev-list',MAIN+'..'+head,cwd=tree).splitlines();assert set(unique)=={c['original'] for c in commits}
 post=[]
 for name in sorted(changed):
  old=git('rev-parse',head+':'+name);now=git('rev-parse',MAIN+':'+name)
  if old!=now:
   last=next(c['main_equivalent'] for c in reversed(commits) if name in c['files'])
   post.append(dict(path=name,tree_blob=old,main_blob=now,followup_commits=git('log','--format=%H %s',last+'..'+MAIN,'--',name).splitlines()))
 ignored=[q for q in run(['git','ls-files','--others','--ignored','--exclude-standard','-z'],cwd=tree).decode().split('\0') if q]
 untracked=[q for q in run(['git','ls-files','--others','--exclude-standard','-z'],cwd=tree).decode().split('\0') if q];assert not untracked
 artifact=[];cache=[];other=[]
 for name in ignored:
  p=tree/name;assert not p.is_symlink() and p.is_file(),str(p)
  info=dict(path=name,bytes=p.stat().st_size,sha256=sha(p))
  if name.startswith('var/'):
   info['verified_archive_matches']=archives.get(info['sha256'],[]);artifact.append(info)
  elif name.startswith('web/'):cache.append(info)
  else:other.append(info)
 assert not other
 cache_check=None
 if task=='t1096':
  mapping=json.loads((tree/'var/t1100/cache-copy.json').read_text());assert mapping['count']==274==len(cache)
  expected={q['path']:q for q in mapping['items']};assert set(expected)=={q['path'] for q in cache}
  assert sha(Path(mapping['source_manifest']))==mapping['source_manifest_sha256']
  for q in cache:
   assert q['sha256']==expected[q['path']]['sha256']==sha(ROOT/q['path']) and q['bytes']==expected[q['path']]['bytes']
  cache_check=dict(count=len(cache),bytes=sum(q['bytes'] for q in cache),mapping='var/t1100/cache-copy.json',mapping_sha256=sha(tree/'var/t1100/cache-copy.json'),source_manifest=mapping['source_manifest'],source_manifest_sha256=mapping['source_manifest_sha256'],all_tree_and_main_copies_match=True,reconstructible=True)
 lsof=subprocess.run(['lsof','-nP','+D',str(tree)],text=True,capture_output=True)
 assert lsof.returncode in (0,1) and not lsof.stderr
 usage=dict(command=['lsof','-nP','+D',str(tree)],returncode=lsof.returncode,stdout=lsof.stdout,stderr=lsof.stderr,observed_open_users=bool(lsof.stdout),scope='Point-in-time OS open handles/cwd only; does not prove idle agent ownership')
 assert not usage['observed_open_users']
 reports=[]
 if task=='t1096':
  for n in ('01','02','03'):
   p=tree/f'var/t1100-delayed-quick-item-{n}/report.json';v=json.loads(p.read_text())
   reports.append(dict(path=str(p.relative_to(tree)),status=v.get('status'),failure=v.get('failure'),sha256=sha(p),archived_matches=archives.get(sha(p),[])))
   assert reports[-1]['archived_matches']
  assert [q['status'] for q in reports]==['failed','passed','failed']
 assert git('status','--porcelain=v1','--untracked-files=all',cwd=tree)==status and git('rev-parse','HEAD',cwd=tree)==head
 existing=[]
 archivebase=ROOT/'var/milestone-archives'/task
 if archivebase.exists():existing=[str(p.relative_to(ROOT)) for p in archivebase.rglob('*') if p.is_file()]
 result['trees'].append(dict(task=task,path=str(tree),head=head,branch=branch,clean=True,commits=commits,git_cherry=git('cherry','-v',MAIN,'HEAD',cwd=tree),post_integration_changes=post,ignored_files_count=len(ignored),nonignored_untracked=[],artifacts=artifact,artifacts_count=len(artifact),artifacts_bytes=sum(q['bytes'] for q in artifact),artifact_paths_without_verified_archive=[q['path'] for q in artifact if not q['verified_archive_matches']],generated_cache=cache_check,generated_cache_files=cache,usage=usage,t1100_original_reports=reports,existing_milestone_files=existing,recommendation='Eligible for archive preparation; removal only after preserved artifacts, verified recovery bundle and fresh no-user/clean recheck',archive_roots=sorted(set('/'.join(q['path'].split('/')[:2]) for q in artifact)),bundle_required=dict(head=head,branch=branch,include_all_original_commits=[q['original'] for q in commits],require=['Store exact original branch/head mapping; main cherry-picks alone do not preserve original commit identities','Create delivery.bundle outside worktree; git bundle verify succeeds; list-heads contains this exact head','Record bundle SHA256, prerequisites (if incremental), archive SHA/path mapping; verify prerequisites remain recoverable','Preserve task vars and all original failures before removing directory; root alone performs later cleanup'])))
result['keep']=dict(path='/Users/jun/.codex/worktrees/t1103/lrmm-web',reason='Explicitly active root-owned T1103; excluded from archive/removal',main_checkout=str(ROOT))
result['mutations_performed']=[]
result['final_main_head']=git('rev-parse','HEAD');assert result['final_main_head']==MAIN
(OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps([dict(task=q['task'],head=q['head'][:8],commits=len(q['commits']),artifacts=q['artifacts_count'],not_yet_archived=len(q['artifact_paths_without_verified_archive']),cache=q['generated_cache']['count'] if q['generated_cache'] else 0,followup_files=len(q['post_integration_changes'])) for q in result['trees']],ensure_ascii=False,indent=2))
