"""Read-only five-tree cleanup preflight. No bundle creation or Git mutations."""
from pathlib import Path
import subprocess,os,json,hashlib,gzip,re,stat
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1393';ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
MAPPING={1374:[('3c4a6fb8','28e1ecf6')],1375:[('bad7587','55b2bb49')],1376:[('c30bb047','4b214e28'),('5b0bb0b','01f89ece')],1385:[('c85eb3c','dddebbf5')],1386:[('00e1103','d8b0aa3b')]}
def git(path,*a,check=True,input=None):
 p=subprocess.run(['git','-c','core.fsmonitor=false','-C',str(path),*a],input=input,env=ENV,capture_output=True)
 if check and p.returncode:raise AssertionError((a,p.stderr.decode()))
 return p
text=lambda p,*a:git(p,*a).stdout.decode().strip()
sha=lambda b:hashlib.sha256(b).hexdigest()
z=lambda b:[x.decode()for x in b.split(b'\0')if x]
def private(p):return bool(re.search(r'(^|/)(\.env(?:\..*)?|system\.dat|credentials[^/]*|[^/]*private[^/]*\.json|config\.local\.json)$|\.(pem|p12|pfx|key)$',p,re.I))
def patch(commit):return git(ROOT,'patch-id','--stable',input=git(ROOT,'show','--pretty=format:','--no-ext-diff',commit).stdout).stdout.decode().split()[0]
main=text(ROOT,'rev-parse','HEAD');registration=text(ROOT,'worktree','list','--porcelain');results=[]
for n,pairs in MAPPING.items():
 tree=Path(f'/Users/jun/.codex/worktrees/t{n}/lrmm-web');head=text(tree,'rev-parse','HEAD');branch=text(tree,'symbolic-ref','--short','HEAD');base=text(ROOT,'merge-base',main,head)
 status=z(git(tree,'status','--porcelain=v1','--untracked-files=all','-z').stdout)
 untracked=set(z(git(tree,'ls-files','--others','--exclude-standard','-z').stdout));ignored=set(z(git(tree,'ls-files','--others','--ignored','--exclude-standard','-z').stdout))
 tracked=z(git(tree,'ls-files','-z').stdout);files=[];caches=[];delivery=ROOT/f'docs/evidence/t{n}-delivery'
 for name in sorted(untracked|ignored):
  p=tree/name;st=p.lstat();typ='symlink'if stat.S_ISLNK(st.st_mode)else'regular'if stat.S_ISREG(st.st_mode)else'other'
  row=dict(path=str(p),relative_path=name,bytes=st.st_size,type=typ,git='ignored'if name in ignored else'untracked',private_name=private(name))
  # Only specifically identified Python-generated cache; no broad unknown-cache exclusion.
  if '__pycache__'in Path(name).parts and p.suffix in ('.pyc','.pyo') and typ=='regular':
   row.update(exclusion='rebuildable Python bytecode only',sha256=sha(p.read_bytes()));caches.append(row);continue
  if typ!='regular' or row['private_name']:
   row['archive_status']='hold_special_or_private_without_read';files.append(row);continue
  original=p.read_bytes();row['sha256']=sha(original)
  if p.suffix=='.gz':row['original_decompressed_sha256']=sha(gzip.decompress(original))
  prefix=f'var/t{n}/'
  if not name.startswith(prefix):row['archive_status']='unmapped_non_task_path';files.append(row);continue
  rel=name[len(prefix):];candidates=[delivery/rel,delivery/(rel+'.gz')];found=[]
  for dest in candidates:
   if not dest.is_file()or dest.is_symlink():continue
   raw=dest.read_bytes();kind='raw'
   # A compressed copy of an uncompressed input must match decompressed original bytes.
   if dest.suffix=='.gz' and p.suffix!='.gz':compare=gzip.decompress(raw);kind='gzip_decompressed'
   else:compare=raw
   item=dict(path=str(dest),bytes=len(raw),sha256=sha(raw),comparison=kind,compared_bytes=len(compare),compared_sha256=sha(compare),matches_original=compare==original)
   if dest.suffix=='.gz':item['decompressed_sha256']=sha(gzip.decompress(raw))
   found.append(item)
  row['archive_candidates']=found;row['archive_status']='verified'if any(x['matches_original']for x in found)else'missing_or_mismatch';files.append(row)
 equivalence=[]
 for old,new in pairs:
  o=text(ROOT,'rev-parse',old);v=text(ROOT,'rev-parse',new);po=patch(o);pn=patch(v)
  equivalence.append(dict(delivery_commit=o,integrated_commit=v,delivery_patch_id=po,integrated_patch_id=pn,equivalent=po==pn,integrated_ancestor_of_main=git(ROOT,'merge-base','--is-ancestor',v,main,check=False).returncode==0,delivery_ancestor_of_tree=git(ROOT,'merge-base','--is-ancestor',o,head,check=False).returncode==0))
 cherry=text(ROOT,'cherry',main,head).splitlines();missing=[x['relative_path']for x in files if x['archive_status']!='verified']
 row=dict(task=f'T{n}',tree=str(tree),branch=branch,head=head,registered=f'worktree {tree}\nHEAD {head}\nbranch refs/heads/{branch}'in registration,status=status,merge_base=base,head_actual_ancestor=git(ROOT,'merge-base','--is-ancestor',head,main,check=False).returncode==0,cherry=cherry,all_cherry_equivalent=all(x.startswith('- ')for x in cherry),commit_equivalence=equivalence,tracked_var=[x for x in tracked if x.startswith('var/')],artifact_count=len(files),artifact_bytes=sum(x['bytes']for x in files),artifacts=files,excluded_python_cache_count=len(caches),excluded_python_cache_bytes=sum(x['bytes']for x in caches),excluded_python_caches=caches,missing=missing,delivery_archive=str(delivery),expected_recovery_bundle=str(ROOT/f'var/milestone-archives/t{n}/delivery.bundle'),bundle_tip=head,bundle_base=base,bundle_strategy='Prefer full branch-reachable history; if incremental, retain and verify merge-base prerequisite in main. No bundle created here.',not_yet_authorized_for_removal=True)
 row['eligible_after_root_bundle_and_final_idle_checks']=not status and not missing and row['registered'] and row['all_cherry_equivalent']and all(x['equivalent']and x['integrated_ancestor_of_main']and x['delivery_ancestor_of_tree']for x in equivalence)
 (OUT/f't{n}.json').write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n');results.append({k:v for k,v in row.items()if k not in ('artifacts','excluded_python_caches')})
assert text(ROOT,'rev-parse','HEAD')==main
for row in results:assert text(Path(row['tree']),'rev-parse','HEAD')==row['head'] and z(git(Path(row['tree']),'status','--porcelain=v1','--untracked-files=all','-z').stdout)==row['status']
prior=ROOT/'var/t1377-dye807-actual01/report.json';actual=ROOT/'var/t1387-dye807-prepared01/report.json'
actual_scope=[dict(path=str(p),sha256=sha(p.read_bytes()),status=json.loads(p.read_bytes())['status'])for p in (prior,actual)]
summary=dict(main_head=main,worktree_registration=registration,trees=results,actual_scope=actual_scope,no_mutations=True,no_service_or_process_checks=True)
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print(json.dumps([dict(task=r['task'],head=r['head'],status=r['status'],artifacts=r['artifact_count'],bytes=r['artifact_bytes'],excluded_cache=r['excluded_python_cache_count'],missing=r['missing'],equivalent=r['all_cherry_equivalent'],eligible_after_bundle=r['eligible_after_root_bundle_and_final_idle_checks'])for r in results],ensure_ascii=False,indent=2))
