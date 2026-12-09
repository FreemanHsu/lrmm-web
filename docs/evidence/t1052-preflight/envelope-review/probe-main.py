import ast, datetime as dt, hashlib, json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1052-root-review')
source=(ROOT/'var/t1052_root_runner.py').read_text();tree=ast.parse(source);main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
timed=next(n for n in main.body if isinstance(n,ast.ClassDef) and n.name=='TimedOwned')
class FakeRoot:
 def __init__(self):self.report={'requests':[]};self.snapshots=[]
 def save(self):self.snapshots.append(deepcopy(self.report))
 def guard(self,route):
  if route.request.url.endswith('/outer'):self.guard(SimpleNamespace(request=SimpleNamespace(method='POST',url='http://synthetic/inner')))
  self.report['requests'].append({'path':route.request.url})
 def snapshot(self,label,state=None):return {'bridge_ms':1,'last_event_id':2}
g={'RootOwned':FakeRoot,'dt':dt,'urlsplit':urlsplit};exec(compile(ast.Module(body=[timed],type_ignores=[]),'extracted-TimedOwned','exec'),g)
x=g['TimedOwned']();x.guard(SimpleNamespace(request=SimpleNamespace(method='POST',url='http://synthetic/outer')))
results=[{'case':'nested_guard_timing','windows':x.report['http_dispatch_windows'],'all_closed':all('ended_utc' in r for r in x.report['http_dispatch_windows'])}]
# Extract ONLY the main try-finally cleanup, never preflight/main/browser/HTTP.
withnode=next(n for n in main.body if isinstance(n,ast.With))
runtry=next(n for n in withnode.body if isinstance(n,ast.Try))
cleanup=compile(ast.Module(body=runtry.finalbody,type_ignores=[]),'extracted-final-cleanup','exec')
def require(ok,message):
 if not ok:raise AssertionError(message)
class FakeX:
 def __init__(self,r,save_fail=False):self.r=r;self.saved=[];self.close_count=0;self.save_fail=save_fail
 def close(self):self.close_count+=1;raise AssertionError('synthetic exact close failed')
 def save(self):
  if self.save_fail:raise OSError('synthetic report write failed')
  self.saved.append(deepcopy(self.r))
class FakeRaw:
 def stat(self):raise OSError('synthetic archive unavailable')
for save_fail in (False,True):
 r={'normal_close_verified':False};q=FakeX(r,save_fail);browser=SimpleNamespace(closed=False)
 def close_browser():browser.closed=True
 browser.close=close_browser
 env={'x':q,'report':r,'dt':dt,'raw':FakeRaw(),'offset':0,'out':OUT,'hashlib':hashlib,'source':{},'sources':lambda: (_ for _ in ()).throw(OSError('synthetic source unavailable')),'require':require,'browser':browser}
 error=None
 try:exec(cleanup,env)
 except Exception as e:error=type(e).__name__
 results.append({'case':'cleanup_with_save_failure' if save_fail else 'cleanup_with_archive_and_source_failure','close_count':q.close_count,'browser_closed':browser.closed,'error':error,'saved_first':q.saved[0] if q.saved else None,'saved_last':q.saved[-1] if q.saved else None})
result={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'results':results};(OUT/'probe-main-results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
