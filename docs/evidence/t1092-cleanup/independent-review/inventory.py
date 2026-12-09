import subprocess,json,os,stat,re,hashlib
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web'); OUT=Path('/private/tmp/t1092-cleanup-review')
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
def git(path,*args,check=True):
 p=subprocess.run(['git','-c','core.fsmonitor=false','-C',str(path),*args],capture_output=True,env=ENV)
 if check and p.returncode: raise RuntimeError(p.stderr.decode())
 return p
MAIN=git(ROOT,'rev-parse','HEAD').stdout.decode().strip()
assert MAIN=='ba713d04a61471c59a56e911499ac7baf198c2fb'
def z(b): return [x.decode(errors='surrogateescape') for x in b.split(b'\0') if x]
cacheparts={'.venv','venv','node_modules','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','.cache'}
def cache(n): return any(p in cacheparts for p in Path(n).parts) or Path(n).name=='.DS_Store' or n.endswith(('.pyc','.pyo'))
def private(n): return bool(re.search(r'(^|/)(?:\.env(?:\..*)?|system\.dat|credentials[^/]*|[^/]*private[^/]*\.json|config\.local\.json)$|\.(?:pem|p12|pfx|key)$',n,re.I))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
 return h.hexdigest()
def patch(commit):
 data=git(ROOT,'show','--format=','--binary',commit).stdout
 p=subprocess.run(['git','patch-id','--stable'],input=data,capture_output=True,env=ENV,check=True)
 return p.stdout.decode().split()[0] if p.stdout.strip() else None
mapping={1077:[('cf41d65b','7a05d395')],1078:[('493ace41','8b8c1fda')],1081:[('ee453a97','a55e1159'),('1f35e180','a5951821'),('614644f3','87bb3dc2')]}
results=[]
for task,pairs in mapping.items():
 path=Path(f'/Users/jun/.codex/worktrees/t{task}/lrmm-web'); assert path.is_dir()
 head=git(path,'rev-parse','HEAD').stdout.decode().strip(); base=git(path,'merge-base',head,MAIN).stdout.decode().strip()
 untracked=set(z(git(path,'ls-files','--others','--exclude-standard','-z').stdout)); ignored=set(z(git(path,'ls-files','--others','--ignored','--exclude-standard','-z').stdout))
 files=[]; caches=[]
 for name in sorted(untracked|ignored):
  p=path/name;s=p.lstat();kind='symlink' if stat.S_ISLNK(s.st_mode) else 'regular' if stat.S_ISREG(s.st_mode) else 'other'
  row=dict(path=name,bytes=s.st_size,type=kind,mode=oct(stat.S_IMODE(s.st_mode)),git='ignored' if name in ignored else 'untracked',private_name=private(name))
  if cache(name) and not name.startswith('var/'):
   caches.append(row);continue
  if kind=='regular':row['sha256']=sha(p)
  elif kind=='symlink':
   row['link_target']=os.readlink(p);row['link_target_sha256']=hashlib.sha256(os.fsencode(row['link_target'])).hexdigest()
  same=ROOT/name;row['main_same_path_exists']=same.exists() or same.is_symlink();row['main_same_content']=False
  if kind=='regular' and same.is_file() and not same.is_symlink():row['main_same_content']=sha(same)==row['sha256']
  elif kind=='symlink' and same.is_symlink():row['main_same_content']=os.readlink(same)==row['link_target']
  files.append(row)
 cherry=git(path,'cherry',MAIN,head).stdout.decode().splitlines()
 mapped=[]
 for old,new in pairs:
  a=patch(old);b=patch(new);mapped.append(dict(delivery=git(ROOT,'rev-parse',old).stdout.decode().strip(),integrated=git(ROOT,'rev-parse',new).stdout.decode().strip(),delivery_patch_id=a,integrated_patch_id=b,equal=a==b,integrated_ancestor=git(ROOT,'merge-base','--is-ancestor',new,MAIN,check=False).returncode==0))
 row=dict(task=f'T{task}',path=str(path),main_head=MAIN,head=head,branch=git(path,'symbolic-ref','--short','HEAD').stdout.decode().strip(),merge_base=base,head_actual_ancestor=git(ROOT,'merge-base','--is-ancestor',head,MAIN,check=False).returncode==0,base_actual_ancestor=git(ROOT,'merge-base','--is-ancestor',base,MAIN,check=False).returncode==0,cherry=cherry,all_patch_equivalent=all(x.startswith('- ') for x in cherry),status_z=git(path,'status','--porcelain=v1','--untracked-files=all','-z').stdout.decode(),tracked_changes=git(path,'diff','HEAD','--name-status').stdout.decode(),tracked_var=[n for n in z(git(path,'ls-files','-z').stdout) if n.startswith('var/')],mapping=mapped,artifact_files=len(files),artifact_bytes=sum(x['bytes'] for x in files),unique_vs_main_same_path_files=sum(not x['main_same_content'] for x in files),unique_vs_main_same_path_bytes=sum(x['bytes'] for x in files if not x['main_same_content']),private_names=[x['path'] for x in files if x['private_name']],symlinks=[x for x in files if x['type']=='symlink'],excluded_cache_files=len(caches),excluded_cache_bytes=sum(x['bytes'] for x in caches),artifact_inventory=files,cache_inventory=caches,bundle_required_ref=git(path,'symbolic-ref','HEAD').stdout.decode().strip(),bundle_incremental_prerequisite=base,bundle_recommendation='self-contained full branch bundle preferred; incremental bundle requires exact merge_base available')
 (OUT/f't{task}-inventory.json').write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n');results.append({k:v for k,v in row.items() if k not in ('artifact_inventory','cache_inventory','status_z')})
worktrees=git(ROOT,'worktree','list','--porcelain').stdout.decode();(OUT/'worktrees.txt').write_text(worktrees)
p=subprocess.run(['/usr/sbin/lsof','-a','-d','cwd','-Fn'],capture_output=True)
current_pid=None;matches=[]
for line in p.stdout.decode(errors='replace').splitlines():
 if line.startswith('p'):current_pid=line[1:]
 if line.startswith('n'):
  for row in results:
   if line[1:]==row['path'] or line[1:].startswith(row['path']+'/'):matches.append(dict(task=row['task'],pid=current_pid,cwd=line[1:]))
lsof=dict(command=['/usr/sbin/lsof','-a','-d','cwd','-Fn'],returncode=p.returncode,stderr=p.stderr.decode(),candidate_cwd_matches=matches,scope='visible local process cwd only; no stop/signals; does not prove no file handles or hidden processes')
(OUT/'lsof-cwd.json').write_text(json.dumps(lsof,indent=2)+'\n')
summary=dict(main_head=MAIN,trees=results,lsof=lsof)
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))
