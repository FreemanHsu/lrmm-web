import ast,hashlib,json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
p=Path('/Users/jun/Repos/lrmm-web/var/t1052_root_runner.py');tree=ast.parse(p.read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
start=next(i for i,n in enumerate(main.body) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and any(isinstance(x,ast.Constant) and x.value=='Loaded backend ancestry proof missing' for x in n.value.args))
end=next(i for i,n in enumerate(main.body) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and any(isinstance(x,ast.Constant) and x.value=='Exclusive bounded root lease required' for x in n.value.args))
code=compile(ast.Module(body=main.body[start:end],type_ignores=[]),'extracted-startup-binding','exec')
content=b'synthetic immutable backend';digest=hashlib.sha256(content).hexdigest()
original={'source_commit':'old-startup','source_sha256':{'gateway/synthetic.py':digest},'manifest_sha256':'manifest','assets':{'asset':{'sha256':'cache','bytes':1}}}
results=[]
for case in ('valid_old_backend_new_frontend','record_hash_changed','source_map_changed','manifest_changed','cache_changed','startup_git_bytes_changed','startup_commit_changed','gateway_pid_changed','ssh_pid_changed','process_record_hash_changed'):
 startup=deepcopy(original);runtime={'startup_commit':'old-startup','backend_startup_commit':'old-startup','backend_unchanged':True,'backend_startup_record_sha256':'record','source_sha256':deepcopy(startup['source_sha256']),'manifest_sha256':startup['manifest_sha256'],'assets':deepcopy(startup['assets']),'source_commit':'new-frontend','gateway_pid':123,'ssh_pid':456,'backend_process_record_sha256':'process-record'}
 process={'gateway_pid':123,'ssh_pid':456,'source_commit':'old-startup','source_sha256':deepcopy(original['source_sha256'])};process_sha='process-record'
 sha='record';git=content
 if case=='record_hash_changed':sha='different'
 if case=='source_map_changed':runtime['source_sha256']={}
 if case=='manifest_changed':runtime['manifest_sha256']='different'
 if case=='cache_changed':runtime['assets']={}
 if case=='startup_git_bytes_changed':git=b'different'
 if case=='startup_commit_changed':startup['source_commit']='different'
 if case=='gateway_pid_changed':runtime['gateway_pid']=789
 if case=='ssh_pid_changed':runtime['ssh_pid']=789
 if case=='process_record_hash_changed':process_sha='different'
 def require(ok,message):
  if not ok:raise AssertionError(message)
 calls=[]
 def check_output(args,**kwargs):calls.append(args);return git
 env={'ROOT':Path('/synthetic'),'runtime':runtime,'read':lambda path:process if 'runtime' in path.name else startup,'sha':lambda path:process_sha if 'runtime' in path.name else sha,'require':require,'hashlib':hashlib,'subprocess':SimpleNamespace(check_output=check_output)}
 error=None
 try:exec(code,env)
 except Exception as e:error=str(e)
 results.append({'case':case,'accepted':error is None,'error':error,'synthetic_git_calls':calls})
print(json.dumps(results,indent=2));Path('/private/tmp/t1052-root-review/probe-startup-results.json').write_text(json.dumps(results,indent=2))
