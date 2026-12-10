"""T1168 bounded read-only five retired worktree audit. No git mutation."""
import subprocess,json,os,stat,re,hashlib
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent.resolve()
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
def git(path,*args,check=True,input=None):
 p=subprocess.run(['git','-c','core.fsmonitor=false','-C',str(path),*args],input=input,capture_output=True,env=ENV)
 if check and p.returncode:raise RuntimeError(p.stderr.decode())
 return p
MAIN=git(ROOT,'rev-parse','HEAD').stdout.decode().strip()
def z(b):return [s.decode() for s in b.split(b'\0') if s]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def patch(commit):
 d=git(ROOT,'show','--pretty=format:','--no-ext-diff',commit).stdout
 return git(ROOT,'patch-id','--stable',input=d).stdout.decode().split()[0] if d else None
cacheparts={'.venv','venv','node_modules','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','.cache'}
def cache(name):return bool(set(Path(name).parts)&cacheparts) or name.endswith(('.pyc','.pyo')) or Path(name).name=='.DS_Store'
def private(name):return bool(re.search(r'(^|/)(\.env(?:\..*)?|system\.dat|[^/]*(?:credential|secret|password|setup-doc|setup_doc|private)[^/]*|config\.local\.json)$|\.(pem|p12|pfx|key)$',name,re.I))
archive={'var/t1147':'docs/evidence/t1147-public-review','var/t1152':'docs/evidence/t1152-occupied-equipment-review','var/t1153':'docs/evidence/t1153-option319-current-review','var/t1155':'docs/evidence/t1155-synthesis-material-source','var/t1162':'docs/evidence/t1162-target-acquisition-review','var/t1144':'docs/evidence/t1144-delivery','var/t1157':'docs/evidence/t1157-refined-attack-source','var/t1164':'docs/evidence/t1164-browser-review'}
summary=[]
registry=git(ROOT,'worktree','list','--porcelain').stdout.decode();(OUT/'worktrees.txt').write_text(registry)
for number in (1144,1157,1159,1160,1161):
 tree=Path(f'/Users/jun/.codex/worktrees/t{number}/lrmm-web')
 head=git(tree,'rev-parse','HEAD').stdout.decode().strip();branch=git(tree,'symbolic-ref','--short','HEAD').stdout.decode().strip();base=git(tree,'merge-base',head,MAIN).stdout.decode().strip()
 status=git(tree,'status','--porcelain=v1','--untracked-files=all','-z').stdout.decode();cherry=git(tree,'cherry',MAIN,head).stdout.decode().splitlines()
 commits=git(tree,'rev-list','--reverse',base+'..'+head).stdout.decode().splitlines();candidates=git(ROOT,'rev-list',base+'..'+MAIN).stdout.decode().splitlines();index={}
 for c in candidates:index.setdefault(patch(c),[]).append(c)
 delivery=[]
 for c in commits:
  p=patch(c);delivery.append(dict(commit=c,subject=git(tree,'show','-s','--format=%s',c).stdout.decode().strip(),patch_id=p,main_equivalents=index.get(p,[])))
 untracked=set(z(git(tree,'ls-files','--others','--exclude-standard','-z').stdout));ignored=set(z(git(tree,'ls-files','--others','--ignored','--exclude-standard','-z').stdout));tracked=z(git(tree,'ls-files','-z').stdout)
 artifacts=[];caches=[]
 for name in sorted(untracked|ignored):
  if name.startswith('var/t1168/'):continue # final audit files are separately inventoried after report generation
  path=tree/name;s=path.lstat();kind='symlink' if stat.S_ISLNK(s.st_mode) else 'regular' if stat.S_ISREG(s.st_mode) else 'other'
  row=dict(path=name,bytes=s.st_size,kind=kind,git='ignored' if name in ignored else 'untracked',private_name=private(name))
  if not name.startswith('var/') and cache(name):caches.append(row);continue
  if kind=='regular' and not row['private_name']:row['sha256']=sha(path)
  if kind=='symlink':row['link_target']=os.readlink(path)
  group='/'.join(Path(name).parts[:2]);dest=archive.get(group)
  if dest:
   q=ROOT/dest/Path(name).relative_to(group);row['archive_path']=str(q);row['archive_exists']=q.is_file()
   row['archive_sha_match']=bool(row.get('sha256') and q.is_file() and not q.is_symlink() and sha(q)==row['sha256'])
  else:row['archive_sha_match']=False
  artifacts.append(row)
 groups={}
 for row in artifacts:
  group='/'.join(Path(row['path']).parts[:2]) if row['path'].startswith('var/') else Path(row['path']).parts[0]
  g=groups.setdefault(group,dict(files=0,bytes=0,verified_archived=0));g['files']+=1;g['bytes']+=row['bytes'];g['verified_archived']+=row['archive_sha_match']
 actual=git(ROOT,'merge-base','--is-ancestor',head,MAIN,check=False).returncode==0
 r=dict(task=f'T{number}',path=str(tree),main=MAIN,head=head,branch=branch,merge_base=base,head_actual_ancestor=actual,base_actual_ancestor=git(ROOT,'merge-base','--is-ancestor',base,MAIN,check=False).returncode==0,status=status,cherry=cherry,delivery=delivery,all_commits_patch_equivalent=all(d['main_equivalents'] for d in delivery),registered=('worktree '+str(tree)+'\n') in registry,tracked_var_diff_from_main=git(ROOT,'diff','--name-only',head,MAIN,'--','var').stdout.decode().splitlines(),tracked_files=len(tracked),tracked_var=[p for p in tracked if p.startswith('var/')],groups=groups,artifact_files=len(artifacts),artifact_bytes=sum(r['bytes'] for r in artifacts),not_yet_verified_archived=[r['path'] for r in artifacts if not r['archive_sha_match']],private_names=[r['path'] for r in artifacts if r['private_name']],symlinks=[r for r in artifacts if r['kind']=='symlink'],excluded_cache_files=len(caches),excluded_cache_bytes=sum(r['bytes'] for r in caches),artifacts=artifacts,caches=caches,bundle_baseline=dict(delivery_head=head,base=base,note='Root must preserve and verify delivery head plus required base; no bundle generated here.'))
 (OUT/f't{number}-inventory.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 summary.append({k:v for k,v in r.items() if k not in ('artifacts','caches','not_yet_verified_archived')})
assert git(ROOT,'rev-parse','HEAD').stdout.decode().strip()==MAIN,'main advanced during inventory; review fresh base'
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
