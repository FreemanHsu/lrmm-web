"""AST-only root wrapper review: all IO/auth/clock transport boundaries mocked."""
from pathlib import Path
from types import SimpleNamespace as NS
from copy import deepcopy
import ast,datetime as dt,hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1423';path=ROOT/'var/t1422_learning.py';source=path.read_text();tree=ast.parse(source)
(OUT/'root-reviewed02.py').write_text(source)
def require(ok,msg):
 if not ok:raise AssertionError(msg)
# New pure prerequisite functions only: future artifacts exist solely in memory.
prior='var/t1422-return01/report.json';keys=[prior,'var/t1422-return01/packets.ndjson','var/t1422-return01/root-audit.json','var/t1422-return01-lease.json']
reference=ROOT/'var/t1422-learning-reference.json'
terminal=dict(mode='standalone',phase='offline',epoch=900,retry=0,world=None,pending=None,ready=False,connected=False,latest=[],transport=dict(zone_connections=0,last_close=dict(epoch=899,complete=True)))
before=dict(world=dict(map='057',player=dict(name='1707120702'),skills=[dict(skill=3)]))
records={str(reference):dict(final_step='synthetic_final'),str(ROOT/prior):dict(normal_close_verified=True,source_hashes_stable=True,ended_offline=True,errors=[],raw_sha256='sha',steps=[dict(step='synthetic_final',state=before)],terminal_state=terminal),str(ROOT/keys[2]):dict(status='root_return_precondition_verified',report_sha256='sha',raw_sha256='sha',normal_close_verified=True),str(ROOT/keys[3]):dict(report_sha256='sha',status='released',normal_close_verified=True)}
env=dict(require=require,PRIOR_PINS=dict.fromkeys(keys,'sha'),sha=lambda p:'sha',ROOT=ROOT,REFERENCE=reference,PRIOR=prior,read=lambda p:records[str(p)],m=NS(CHARACTER='1707120702'),strict_equal=lambda a,b:type(a)is type(b) and json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True))
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('prior_reference','predecessor_offline')]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'pure-reference-ast','exec'),env)
assert env['predecessor_offline'](deepcopy(terminal))==before
original=deepcopy(records);rejected=[]
mutations={'wrong_sha':lambda:env['PRIOR_PINS'].update({prior:'wrong'}),'audit_unaccepted':lambda:records[str(ROOT/keys[2])].update(status='pending'),'not_released':lambda:records[str(ROOT/keys[3])].update(status='active'),'error':lambda:records[str(ROOT/prior)].update(errors=[{'type':'synthetic'}]),'wrong_map':lambda:records[str(ROOT/prior)]['steps'][0]['state']['world'].update(map='111'),'already7':lambda:records[str(ROOT/prior)]['steps'][0]['state']['world']['skills'].append({'skill':7}),'incomplete_close':lambda:records[str(ROOT/prior)]['terminal_state'].update(connected=True)}
for name,mutate in mutations.items():
 records.clear();records.update(deepcopy(original));env['PRIOR_PINS']=dict.fromkeys(keys,'sha');mutate()
 try:env['predecessor_offline'](deepcopy(terminal))
 except AssertionError:rejected.append(name)
 else:raise AssertionError('Accepted '+name)
records.clear();records.update(deepcopy(original));env['PRIOR_PINS']=dict.fromkeys(keys,'sha')
try:env['predecessor_offline'](dict(terminal,epoch=901))
except AssertionError:rejected.append('different_offline')
else:raise AssertionError('Wrong current offline accepted')
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
body=ast.unparse(main)
assert body.count('prior_reference()')==2 and body.count('predecessor_offline(s)')==2
assert body.index('prior_reference()')<body.index('s = attest(r)')
assert body.rindex('predecessor_offline(s)')<body.index('from playwright.sync_api')
preflight=dict(status='fixed_pure_prerequisite_gate_verified',synthetic_only=True,rejected=rejected,main_executed=False,future_artifacts_created=False)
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
(OUT/'checks02.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
