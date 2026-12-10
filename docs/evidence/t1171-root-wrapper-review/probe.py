"""T1171 AST-only bounded probes; no imports of wrappers/unfinished flow/services."""
import ast,json,math,hashlib,uuid
from pathlib import Path
from copy import deepcopy
from urllib.parse import urlsplit
from types import SimpleNamespace
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent

def require(ok,msg):
 if not ok:raise AssertionError(msg)
def extract(path,name,env):
 tree=ast.parse((ROOT/path).read_text());node=next(n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
 exec(compile(ast.Module(body=[node],type_ignores=[]),str(ROOT/path),'exec'),env);return env[name]
results=[]
def check(name,value):assert value,name;results.append(name)
baseenv={'deepcopy':deepcopy,'require':require,'math':math}
safe=extract('tests/browser/test_pet_target_live.py','safe_rows',baseenv)
prefix=extract('tests/browser/test_pet_target_live.py','snapshot_rx_prefix',baseenv)
rows=[dict(epoch=90,received_ms=10.5,data='b0',direction='receive',role='zone'),dict(epoch=91,received_ms=11.5,data='4a',direction='receive',role='zone')]
s=dict(epoch=91,bridge_ms=12.5)
old=prefix(s,rows)
check('original bug1: old epoch B0 erased by one-entry snapshot_rx_prefix',not any(r['data']=='b0' for r in old))
# Current exact filtering statements, extracted from reviewed return_transition.
env=dict(baseenv,rows=safe(rows),s=s,before={'epoch':90},snapshot_rx_prefix=prefix)
source=ast.parse((ROOT/'var/t1170_root_runner01.py').read_text());ret=next(n for n in ast.walk(source) if isinstance(n,ast.FunctionDef) and n.name=='return_transition')
nodes=[]
for n in ret.body:
 if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='snapshot_rx_prefix':nodes.append(n)
 if isinstance(n,ast.Assign) and isinstance(n.value,ast.ListComp):nodes.append(n)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'current-return-prefix','exec'),env)
check('fixed return prefix preserves ordered old B0 and current entry',len(nodes)==3 and env['rows']==rows)
for changed in ([dict(rows[0],received_ms=float('nan')),rows[1]],[rows[0],dict(rows[1],received_ms=-1)]):
 try:
  for epoch in (90,91):prefix(dict(s,epoch=epoch),changed)
 except AssertionError:pass
 else:raise AssertionError('Malformed clock accepted')
check('invalid old/new epoch clocks still rejected',True)
strict_env={'SAFE_INTEGER':2**53-1};strict=extract('gateway/pet_summon_session.py','strict_equal',strict_env)
je=extract('var/t1170_root_runner01.py','json_equal',{'json':json})
actual=json.loads((ROOT/'var/t1149-actual01/report.json').read_text())['steps'][10]['state']
check('original bug2: exact actual snapshot deepcopy rejected by API strict_equal',not strict(actual,deepcopy(actual)))
check('fixed json_equal accepts exact actual full snapshot',je(actual,deepcopy(actual)))
for a,b in ((1,True),(1,1.0),({'x':float('nan')},{'x':float('nan')}),({'x':float('inf')},{'x':float('inf')}),(actual,dict(actual,epoch=actual['epoch']+1))):check('JSON equality rejects type/nonfinite/epoch drift',not je(a,b))
# Original trigger and current state method exercised with a mock parent + auth observer.
class StateBase:
 def state(self):return self.sample
class Holder(StateBase):pass
env={'Base':StateBase,'require':require,'deepcopy':deepcopy,'m':SimpleNamespace(CHARACTER='arlen1707',metadata=lambda *a:[]),'recovery':SimpleNamespace(auth_progress=lambda s,*a,**kw:{'accepted':False,'epoch':s['epoch']}),'cfg':SimpleNamespace(mode='acquire')}
cls=next(n for n in ast.walk(source) if isinstance(n,ast.ClassDef) and n.name=='RefinedOwned')
# Compile full class only; no constructor/import executed.
exec(compile(ast.Module(body=[cls],type_ignores=[]),'RefinedOwned-isolated','exec'),env);Ref=env['RefinedOwned']
x=object.__new__(Ref);x.context={'epoch':90,'retry':0};x.journal=None;x.report={'requests':[],'errors':[]};x.recovery=None;x.auto_cleanup=None;x.cleanup_only=False;x.return_anchor=None;x.last_move_before=None;x.save=lambda:None
x.ownership_anchor={'before':{'epoch':90,'retry':0,'last_event_id':1,'world':{'map':'111'}},'offset':0,'origin_close':{}}
x.sample={'epoch':90,'retry':0,'phase':'reconnecting'}
check('original bug3: retry-only trigger misses old-epoch teardown',not (x.sample['retry']>x.ownership_anchor['before']['retry']))
x.state();check('fixed old-epoch teardown establishes cleanup-only watcher',x.cleanup_only and x.auto_cleanup is not None)
# Actual RootOwned.guard and actual OwnedSession.guard with mocked local I/O only.
ownedenv={'deepcopy':deepcopy,'require':require,'urlsplit':urlsplit,'uuid':uuid,'ORIGIN':'http://127.0.0.1:18800','source_hashes':lambda *_:{}}
Owned=extract('tests/browser/live_owned_session.py','OwnedSession',ownedenv)
rootenv={'base':Owned,'deepcopy':deepcopy,'urlsplit':urlsplit};Root=extract('var/t1060_root_runner.py','RootOwned',rootenv)
class GuardProbe(Root):
 def state(self):return {}
 def save(self):pass
 def prewrite(self,path,body,s,dispatch=False):self.return_anchor={'before':{},'body':deepcopy(body)}
class Route:
 def __init__(self,body):self.request=SimpleNamespace(method='POST',url='http://127.0.0.1:18800/api/inventory/use-return-scroll',post_data_json=body);self.continued=False;self.aborted=False
 def continue_(self):self.continued=True;raise RuntimeError('simulated unknown transport')
 def abort(self):self.aborted=True
for armed in (False,True):
 g=object.__new__(GuardProbe);g.report={'requests':[],'errors':[]};g.source={};g.extra_sources=();g.return_anchor=None;g.armed=('/api/inventory/use-return-scroll',{'epoch':90},False) if armed else None
 r=Route({'epoch':90});g.guard(r)
 if not armed:
  check('Base guard retains new anchor on inherited abort but no dispatch record',g.return_anchor is not None and not g.report['requests'] and not r.continued)
  # Actual return_transition must reject this retained anchor before touching raw.
  g.exact=lambda s:None
  try:Ref.return_transition(g,{'epoch':91})
  except AssertionError as e:check('retained aborted anchor cannot claim return',str(e)=='Unique real return request')
  else:raise AssertionError('Aborted anchor adopted')
 else:check('enter continue_ conservatively keeps request and anchor on transport exception',r.continued and len(g.report['requests'])==1 and g.return_anchor is not None)
sha=hashlib.sha256((ROOT/'var/t1170_root_runner01.py').read_bytes()).hexdigest()
(OUT/'probe-result.json').write_text(json.dumps(dict(status='passed',wrapper_sha256=sha,checks=results),indent=2)+'\n')
print(json.dumps(dict(status='passed',count=len(results),wrapper_sha256=sha,checks=results),indent=2))
