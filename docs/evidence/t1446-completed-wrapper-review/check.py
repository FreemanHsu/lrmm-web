"""T1446 AST-extracted methods with control fakes only. No wrapper imports,
main/attest/HTTP/SQL, no credential reading, no live source invocation."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import ast,datetime as dt,hashlib,json,unittest
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1446'
p=R/'var/t1444_completed.py';source=p.read_text();tree=ast.parse(source)
build=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='build_session')
cls=next(n for n in build.body if isinstance(n,ast.ClassDef)and n.name=='CompletedOwned')
methods=[deepcopy(n)for n in cls.body if isinstance(n,ast.FunctionDef)]
caps=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='CAPS'for t in n.targets)))
def require(v,m):
 if not v:raise AssertionError(m)
class Auth:
 def snapshot(self,label,state):self.report['steps'].append(dict(step=label,state=deepcopy(state)));return state
 def npc300_boundary(self,stage,before,state):
  self.events.append('auth_'+stage)
  if self.auth_fail:raise AssertionError('mock auth not accepted')
  self.context={'attempt':state['epoch']}
  if stage=='post_resync':self.recovery=None
 def prewrite(self,path,body,s,*,dispatch=False):self.events.append(('auth_prewrite',path,dispatch))
class FakeParent(Auth):
 def __init__(self):
  self.assets=None;self.recovery=None;self.cleanup_only=False;self.auth_fail=False;self.assets_fail=False;self.construct_fail=False;self.resync_stages=set();self.context={'attempt':876};self.journal='mock metadata only';self.events=[];self.report={'steps':[],'requests':[],'errors':[]};self.s={'epoch':876,'transport':{'zone_connections':1}}
 def state(self):return deepcopy(self.s)
 def anchor(self,s):self.events.append('anchor')
 def rows(self):return []
 def asset_gate(self,s,label):
  self.events.append('asset_'+label)
  if self.assets_fail:raise AssertionError('mock protected asset failure')
 def exact(self,s):require(s['epoch']==876,'mock exact epoch')
class Assets:
 def __init__(self,*a):self.mapping={'control_fake_only':True}
lease={'wrapper_sha256':'fixed','expires_at_utc':'2099-01-01T00:00:00+00:00'};runtime={'active_lease_sha256':'fixed','driver_source_sha256':{'fixed':'source'}}
env=dict(AuthBase=Auth,Parent=FakeParent,assets=SimpleNamespace(CompletedSevenAssets=Assets),require=require,deepcopy=deepcopy,prior_reference=lambda:({}, {'old':True}, []),ROOT=R,SELF='var/t1444_completed.py',LEASE='mock-lease',lease=lease,runtime=runtime,CAPS=caps,sha=lambda p:'fixed',sources=lambda:((),{'fixed':'source'}),dt=dt,m=SimpleNamespace(complete_offset=lambda p:17))
newclass=ast.ClassDef(name='Extracted',bases=[ast.Name(id='FakeParent',ctx=ast.Load())],keywords=[],body=methods,decorator_list=[]);env['FakeParent']=FakeParent
exec(compile(ast.fix_missing_locations(ast.Module(body=[newclass],type_ignores=[])),'<T1446 original CompletedOwned methods>','exec'),env);C=env['Extracted']
class Checks(unittest.TestCase):
 def test_candidate_kept_when_auth_or_assets_fail(self):
  x=C();x.auth_fail=True
  with self.assertRaises(AssertionError):x.snapshot('fresh_entry',x.s)
  self.assertEqual([q['step']for q in x.report['steps']],['fresh_entry_candidate_unvalidated'])
  y=C();y.assets_fail=True
  with self.assertRaises(AssertionError):y.snapshot('fresh_entry',y.s)
  self.assertEqual([q['step']for q in y.report['steps']],['fresh_entry_candidate_unvalidated']);self.assertEqual(y.context,{'attempt':876});self.assertEqual(y.events,['auth_fresh','anchor','asset_fresh_entry'])
 def test_recovered_candidate_adopted_before_asset_failure(self):
  x=C();x.assets=Assets();x.assets_fail=True;x.recovery={'before':{'epoch':876}};state=dict(x.s,epoch=877)
  with self.assertRaises(AssertionError):x.snapshot('recovered',state)
  self.assertEqual(x.context,{'attempt':877});self.assertIsNone(x.recovery);self.assertEqual(x.report['steps'][0]['state'],state)
 def test_only_auth_close_and_one_resync(self):
  for path in('/api/skills/learn','/api/skills/allocate','/api/skills/self-evasion','/api/move','/api/inventory/use-return-scroll'):
   with self.assertRaises(AssertionError):C().prewrite(path,{},C().s)
  x=C();x.report['completed_refresh_zero_POST']=True;x.assets=Assets()
  x.prewrite('/api/resync',{'epoch':876},x.s);self.assertIsNone(x.recovery)
  x.prewrite('/api/resync',{'epoch':876},x.s,dispatch=True)
  self.assertEqual(x.recovery['offset'],17);self.assertEqual(x.recovery['origin_close'],dict(epoch=876,complete=True,roles=['login','manager','zone']));self.assertEqual(x.resync_stages,{'post_resync'})
  with self.assertRaises(AssertionError):x.prewrite('/api/resync',{'epoch':876},x.s,dispatch=True)
 def test_refresh_body_close_and_cleanup_only(self):
  x=C();x.assets=Assets()
  with self.assertRaises(AssertionError):x.prewrite('/api/resync',{'epoch':876},x.s)
  x.report['completed_refresh_zero_POST']=True
  with self.assertRaises(AssertionError):x.prewrite('/api/resync',{'epoch':875},x.s)
  x.cleanup_only=True
  with self.assertRaises(AssertionError):x.prewrite('/api/resync',{'epoch':876},x.s)
  x.report['errors']=[{'type':'mock failure'}];x.prewrite('/api/logout',{},x.s)
  self.assertIn(('auth_prewrite','/api/logout',False),x.events)
  x.report['requests'].append({'path':'/api/logout'})
  with self.assertRaises(AssertionError):x.prewrite('/api/characters/cancel',{},x.s)
 def test_source_and_expiry_before_resync(self):
  x=C();x.assets=Assets();x.report['completed_refresh_zero_POST']=True
  original=env['sources'];env['sources']=lambda:((),{'changed':'source'})
  try:
   with self.assertRaises(AssertionError):x.prewrite('/api/resync',{'epoch':876},x.s)
   x.prewrite('/api/logout',{},x.s)
  finally:env['sources']=original
  old=lease['expires_at_utc'];lease['expires_at_utc']='2000-01-01T00:00:00+00:00'
  try:
   with self.assertRaises(AssertionError):x.prewrite('/api/resync',{'epoch':876},x.s)
   x.prewrite('/api/logout',{},x.s)
  finally:lease['expires_at_utc']=old
if __name__=='__main__':unittest.main(verbosity=2)
