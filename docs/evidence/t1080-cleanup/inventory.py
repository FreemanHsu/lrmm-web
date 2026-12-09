import subprocess,json,os,stat,re
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1080-cleanup-review');MAIN='d3c95cdb0561c3c2751a3f32041eba71d4dc29cc'
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
def git(path,*args,check=True):
 p=subprocess.run(['git','-c','core.fsmonitor=false','-C',str(path),*args],capture_output=True,env=ENV)
 if check and p.returncode:raise RuntimeError(p.stderr.decode())
 return p
cacheparts={'.venv','venv','node_modules','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','.cache'}
def iscache(name):return any(p in cacheparts for p in Path(name).parts) or Path(name).name in ('.DS_Store',) or name.endswith(('.pyc','.pyo'))
def private_name(name):return bool(re.search(r'(^|/)(?:\.env(?:\..*)?|system\.dat|credentials[^/]*|[^/]*private[^/]*\.json|config\.local\.json)$|\.(?:pem|p12|pfx|key)$',name,re.I))
def decode_z(b):return [x.decode(errors='surrogateescape') for x in b.split(b'\0') if x]
result=[]
for n in (1054,1055,1056,1057,1060,1061,1066,1067):
 path=Path(f'/Users/jun/.codex/worktrees/t{n}/lrmm-web');head=git(path,'rev-parse','HEAD').stdout.decode().strip();branch=git(path,'symbolic-ref','--short','HEAD').stdout.decode().strip();base=git(path,'merge-base',head,MAIN).stdout.decode().strip();cherry=git(path,'cherry',MAIN,head).stdout.decode().splitlines();status=git(path,'status','--porcelain=v1','--untracked-files=all','-z').stdout
 tracked=decode_z(git(path,'ls-files','-z').stdout);untracked=set(decode_z(git(path,'ls-files','--others','--exclude-standard','-z').stdout));ignored=set(decode_z(git(path,'ls-files','--others','--ignored','--exclude-standard','-z').stdout))
 files=[];caches=[]
 for name in sorted(untracked|ignored):
  p=path/name;s=p.lstat();row=dict(path=name,bytes=s.st_size,type='symlink' if stat.S_ISLNK(s.st_mode) else 'regular' if stat.S_ISREG(s.st_mode) else 'other',mode=oct(stat.S_IMODE(s.st_mode)),git='ignored' if name in ignored else 'untracked',private_name=private_name(name),main_same_path_exists=(ROOT/name).exists())
  if name.startswith('var/') or not iscache(name):files.append(row)
  else:caches.append(row)
 groups={}
 for q in files:
  parts=Path(q['path']).parts;group='/'.join(parts[:2]) if parts[0]=='var' and len(parts)>2 else parts[0]
  g=groups.setdefault(group,dict(files=0,bytes=0));g['files']+=1;g['bytes']+=q['bytes']
 ancestors=git(ROOT,'merge-base','--is-ancestor',head,MAIN,check=False).returncode==0
 row=dict(task=f'T{n}',path=str(path),head=head,branch=branch,merge_base=base,head_actual_ancestor=ancestors,base_actual_ancestor=git(ROOT,'merge-base','--is-ancestor',base,MAIN,check=False).returncode==0,cherry=cherry,all_patch_equivalent=all(q.startswith('- ') for q in cherry),status_z=status.decode(errors='replace'),tracked_var=[p for p in tracked if p.startswith('var/')],artifact_files=len(files),artifact_bytes=sum(q['bytes'] for q in files),var_files=sum(q['path'].startswith('var/') for q in files),var_bytes=sum(q['bytes'] for q in files if q['path'].startswith('var/')),other_artifacts=[q for q in files if not q['path'].startswith('var/')],groups=groups,private_names=[q['path'] for q in files if q['private_name']],excluded_cache_files=len(caches),excluded_cache_bytes=sum(q['bytes'] for q in caches),symlinks=[q for q in files if q['type']=='symlink'],artifact_inventory=files)
 (OUT/f't{n}-inventory.json').write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n');result.append({k:v for k,v in row.items() if k not in ('artifact_inventory','status_z')})
print(json.dumps(result,ensure_ascii=False,indent=2));(OUT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
