"""AST-only root wrapper review: all IO/auth/clock transport boundaries mocked."""
from pathlib import Path
from types import SimpleNamespace as NS
from copy import deepcopy
import ast,datetime as dt,hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1423';path=ROOT/'var/t1422_learning.py';source=path.read_text();tree=ast.parse(source)
(OUT/'root-reviewed01.py').write_text(source)
def require(ok,msg):
 if not ok:raise AssertionError(msg)
# Execute only main AST with fake reads/attest/puts; no imports or root functions.
main=next(x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name=='main')
reads=[];writes=[];attests=[]
prior='var/t1422-return01/report.json';keys=[prior,'var/t1422-return01/packets.ndjson','var/t1422-return01/root-audit.json','var/t1422-return01-lease.json']
class FakePath:
 def __init__(self,name):self.name=name
 def exists(self):return False
 def __truediv__(self,s):return FakePath(self.name+'/'+s)
 def __str__(self):return self.name
reference=FakePath('reference');deploy=FakePath('deploy')
def read(p):
 reads.append(str(p))
 if p is reference:return {'source_sha256':dict.fromkeys(keys,'incorrect-pins')}
 if p is deploy:return {'source_commit':'head','gateway_pid':123}
 raise AssertionError('Unexpected read: '+str(p))
def attest(r):
 attests.append('mock-only');return {'epoch':900,'transport':{'last_close':{'epoch':899}}}
env=dict(read=read,REFERENCE=reference,PRIOR=prior,require=require,sys=NS(argv=['wrapper','--prepare']),sources=lambda:((),{}),ROOT=FakePath('root'),subprocess=NS(check_output=lambda *a,**k:b'head\n',call=lambda *a,**k:0),m=NS(CHARACTER='1707120702'),partial=lambda f,**kw:f,module=lambda *a:NS(metadata=lambda:None),META='metadata',OUT=FakePath('out'),RUNTIME=FakePath('runtime'),LEASE=FakePath('lease'),DEPLOY=deploy,attest=attest,dt=dt,put=lambda p,r:writes.append((str(p),r)),sha=lambda p:'sha',SELF='wrapper',ENVELOPE='envelope',LEASE_PURPOSE='purpose',BUDGET={'max_seconds':600},json=json)
exec(compile(ast.Module(body=[main],type_ignores=[]),'main-ast','exec'),env)
assert env['main']()==0 and len(writes)==2 and reads==['reference','deploy']
preflight=dict(status='reproduced_missing_prelogin_acceptance_gate',read_paths=reads,emitted_files=[p for p,_ in writes],wrong_pin_values_accepted=True,actual_artifacts_created=False)
# Compile only final LearningOwned.state/close with bounded synthetic Base.
cls=next(n for n in ast.walk(tree)if isinstance(n,ast.ClassDef)and n.name=='LearningOwned')
methods=[deepcopy(next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name==name))for name in ('state','close')]
class Stub:
 def state(self):
  if self.samples:self.sample=self.samples.pop(0)
  return self.sample
 def save(self):pass
 def adopt(self,s,attempt):self.context={'attempt':attempt,'epoch':s['epoch']};self.adopts+=1
 def exact(self,s,*a):require(s['phase']=='online'and s.get('role')=='1707120702'and self.context['epoch']==s['epoch'],'Not exact owned online')
 def wait(self,predicate,timeout=40):
  self.waits+=1
  for _ in range(4):
   s=self.state()
   if predicate(s):return s
  raise AssertionError('bounded mock wait exhausted')
 def write(self,path,body,action):
  self.exact(self.sample);require(path=='/api/logout','Only logout')
  self.report['requests'].append({'path':path,'body':body});self.closing=dict(public=self.sample['epoch'],attempt=self.context['attempt'],retry=self.sample['retry'],roles=['login','manager','zone'])
  self.samples=[dict(epoch=self.closing['public']+1,retry=self.sample['retry'],phase='offline',connected=False,world=None,latest=[],ready=False,pending=None,transport=dict(zone_connections=0,handoffs=[],last_close=dict(epoch=self.closing['attempt'],complete=True,roles=self.closing['roles'])))]
class Auth:
 @staticmethod
 def auth_progress(s,*a,**kw):return dict(accepted=s['phase']=='online'and s.get('role')=='1707120702',epoch=s['epoch'])
env2=dict(deepcopy=deepcopy,require=require,OwnedSession=Stub,Stub=Stub,m=NS(metadata=lambda *a:[],CHARACTER='1707120702'),recovery=Auth)
node=ast.ClassDef(name='LearningOwned',bases=[ast.Name(id='Stub',ctx=ast.Load())],keywords=[],body=methods,decorator_list=[])
exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'close-state-ast','exec'),env2)
def instance(wrong=False):
 x=env2['LearningOwned']();x.anchor_state=dict(before=dict(epoch=900,retry=0,phase='online',last_event_id=1,entry_generation=1,world={'map':'057'}),offset=0,origin_close={});x.recovery=None;x.auto_cleanup=None;x.cleanup_only=False;x.report=dict(requests=[],errors=[]);x.owned=True;x.context={'epoch':900,'attempt':900};x.journal=None;x.waits=x.adopts=0
 x.samples=[dict(epoch=901,retry=1,phase='reconnecting'),dict(epoch=901,retry=1,phase='online',role='wrong'if wrong else'1707120702',entry_generation=2)]
 return x
x=instance();x.close();assert x.report['normal_close_verified']and x.adopts==1 and x.waits==2 and x.anchor_state is None and [q['path']for q in x.report['requests']]==['/api/logout']
y=instance();y.in_close=True;s=y.state();assert s['epoch']==901 and s['phase']=='online'and y.adopts==1 and y.waits==1
z=instance(True)
try:z.close()
except AssertionError as e:assert str(e)=='bounded mock wait exhausted'
else:raise AssertionError('Unowned accepted')
assert z.adopts==0 and not z.report['requests']
result=dict(wrapper_sha256=hashlib.sha256(source.encode()).hexdigest(),prelogin=preflight,close_checks=['first close state discovers recovery: bounded wait then one logout','dispatch state discovers recovery: returns adopted fresh state','wrong owner: bounded refusal, zero adoption/post'],auth_boundary='mock accepted/rejected; real auth_progress not executed',network_calls=0,wrapper_imported=False)
(OUT/'checks01.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
