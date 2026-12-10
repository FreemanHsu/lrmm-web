"""Synthetic in-memory actual state-method MRO; no wrapper import or IO backend."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,datetime as dt,json,hashlib
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
sources={p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in ['var/t1484_completed.py','var/t1422_learning.py','var/t1060_root_runner.py','tests/browser/test_quest2_return_submit_live.py']}
def require(v,s):
 if not v:raise AssertionError(s)
def function(path,name,cls=None):
 t=ast.parse((R/path).read_text())
 if cls:t=next(n for n in ast.walk(t)if isinstance(n,ast.ClassDef)and n.name==cls)
 return deepcopy(next(n for n in ast.walk(t)if isinstance(n,ast.FunctionDef)and n.name==name))
env=dict(require=require,deepcopy=deepcopy,dt=dt,strict_equal=lambda a,b:json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True),CHARACTER='arlen1707')
exec(compile(ast.fix_missing_locations(ast.Module(body=[function('tests/browser/test_quest2_return_submit_live.py','auth_progress')],type_ignores=[])),'<auth_progress>','exec'),env)
events=[dict(type='login_status',stage='manager_auth',shape='valid',result=1,epoch=901,id=10)]
env['recovery']=SimpleNamespace(auth_progress=env['auth_progress']);env['metadata']=lambda *a:events;env['m']=SimpleNamespace(metadata=lambda *a:events,CHARACTER='arlen1707')
class Leaf:
 def state(self):return deepcopy(self.input)
 def save(self):self.saved+=1
 def adopt(self,s,attempt):self.context=dict(epoch=s['epoch'],attempt=attempt)
env['Leaf']=Leaf
for name,parent,path,cls in [('AuthLayer','Leaf','var/t1060_root_runner.py','RootOwned'),('LearningLayer','AuthLayer','var/t1422_learning.py','LearningOwned'),('CompletedLayer','LearningLayer','var/t1484_completed.py','CompletedOwned')]:
 node=ast.ClassDef(name=name,bases=[ast.Name(id=parent,ctx=ast.Load())],keywords=[],body=[function(path,'state',cls)],decorator_list=[])
 exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),path,'exec'),env)
origin=dict(epoch=900,complete=True,roles=['login','manager','zone'])
before=dict(mode='standalone',epoch=900,retry=0,phase='online',last_event_id=1,bridge_ms=1000,entry_generation=4,world=dict(map='057',player=dict(name='arlen1707',type=0)),transport=dict(last_close=None,zone_connections=1,handoffs=[]),ready=True,connected=True,packet_counts={'zone:receive:102':1})
def obj():
 x=env['CompletedLayer']();x.saved=0;x.journal=None;x.in_close=False;x.cleanup_only=False;x.auto_cleanup=None
 x.report=dict(requests=[dict(path='/api/login'),dict(path='/api/characters/select'),dict(path='/api/resync')],errors=[],clock_start=dict(utc='2026-12-10T00:00:00+00:00',monotonic_ms=1000))
 x.anchor_state=dict(before=deepcopy(before));x.recovery=dict(before=deepcopy(before),offset=0,closes={},origin_close=deepcopy(origin),stage='post_resync');return x
teardown=deepcopy(before);teardown.update(phase='reconnecting',retry=1,bridge_ms=1500);teardown['transport']=dict(last_close=deepcopy(origin),zone_connections=0,handoffs=[])
enter=deepcopy(teardown);enter.update(epoch=901,phase='login',world=None,ready=False,connected=False,bridge_ms=1700,packet_counts={})
online=deepcopy(before);online.update(epoch=901,retry=1,entry_generation=5,bridge_ms=2200);online['transport']=dict(last_close=deepcopy(origin),zone_connections=1,handoffs=[],manager_login_result=1)
x=obj();x.input=teardown;x.state();boundary=deepcopy(x.report['recovery_close_boundary']);assert boundary['clock']==dict(utc='2026-12-10T00:00:00.500000+00:00',monotonic_ms=1500)
for s in (enter,online):x.input=s;x.state();assert x.report['recovery_close_boundary']==boundary and x.auto_cleanup is None and not x.cleanup_only and not x.report['errors']
assert x.recovery['latest_proof']['accepted']is True and x.recovery['latest_state']==online
results=[dict(case='explicit_recovery_old_close_new_login_online',accepted=True,boundary_retained=True,no_auto_cleanup=True)]
x=obj();x.input=online;x.state();assert 'recovery_close_boundary'not in x.report
results.append(dict(case='only_after_new66_observed',no_boundary=True,expected='snapshot recovered must reject; normal cleanup remains root-owned'))
for case,edit in [('incomplete_close',lambda q:q['transport']['last_close'].update(complete=False)),('wrong_roles',lambda q:q['transport']['last_close'].update(roles=['zone'])),('wrong_old_retry',lambda q:q.update(retry=99))]:
 x=obj();x.input=deepcopy(teardown);edit(x.input)
 try:x.state()
 except AssertionError as e:results.append(dict(case=case,rejected=str(e)))
 else:raise AssertionError(case)
# Exact boundary capture is first matching HTTP observation; no input mutation.
assert teardown['transport']['last_close']==origin
(O/'probe.json').write_text(json.dumps(dict(synthetic=True,actual_source_methods=True,scope='state MRO+real auth_progress only; synthetic metadata and no actual adoption/close/asset approval',results=results,source_sha256=sources),indent=2)+'\n')
print(json.dumps(results,indent=2))
