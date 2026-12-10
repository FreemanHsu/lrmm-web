"""Pure AST-isolated root methods, actual auth_progress, no network/process/game."""
import ast,sys,json,hashlib,datetime as dt,math
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace,MethodType
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1230'
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,m='failed'):
 if not v:raise AssertionError(m)
def extract(path,names,env):
 tree=ast.parse(Path(path).read_text());nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
 require(len(nodes)==len(names),'missing definition');exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env)
paths=['var/t1227_root_runner.py','var/t1227_preflight.py','var/t1227_deploy.py','var/t1227_audit.py','var/t1060_root_runner.py','tests/browser/test_quest2_return_submit_live.py','tests/browser/test_equipment_enchant_live.py','tests/browser/synergy_upgrade_assets.py','gateway/pet_summon_session.py']
before={p:sha(ROOT/p) for p in paths};tag=sys.argv[1] if len(sys.argv)>1 else '01'
for p in paths:
 dest=OUT/(tag+'-'+p.replace('/','__'));require(not dest.exists(),'Preserve source capture');dest.write_bytes((ROOT/p).read_bytes())
checks=[]
def case(name,fn):
 try:checks.append(dict(name=name,returned=fn(),error=None))
 except Exception as e:checks.append(dict(name=name,error=type(e).__name__,message=str(e)))
authenv=dict(require=require,deepcopy=deepcopy)
extract(ROOT/'tests/browser/test_quest2_return_submit_live.py',{'auth_progress'},authenv)
recovery=SimpleNamespace(auth_progress=authenv['auth_progress'])
class Owned:
 def state(self):
  if getattr(self,'advance',False) and self.wait_calls:self.current=deepcopy(self.after)
  return deepcopy(self.current)
 def save(self):pass
 def wait(self,fn,timeout=0):
  self.wait_calls+=1
  for _ in range(3):
   s=self.state()
   if fn(s):return s
  raise AssertionError('Mock bounded wait exhausted')
 def write(self,path,body,action,**kw):
  require(path=='/api/logout','probe permits only mock logout')
  self.exact(self.current,False);self.sent.append(path);self.report['requests'].append(dict(path=path,body=body))
  c=self.context;self.closing=dict(public=c['epoch'],attempt=c['attempt'],retry=c['retry'],roles=['login','manager','zone'])
  self.current=dict(self.current,epoch=c['epoch']+1,phase='offline',connected=False,ready=False,world=None,latest=[],pending=None,
   transport=dict(zone_connections=0,handoffs=[],last_close=dict(epoch=c['attempt'],complete=True,roles=['login','manager','zone'])))
  self.advance=False
meta=[]
def metadata(*args):return deepcopy(meta)
env=dict(ROOT=ROOT,require=require,deepcopy=deepcopy,CHARACTER='arlen1707',CHARACTER_PROFILE='slot0-synergy-upgrade',metadata=metadata,dt=dt)
extract(ROOT/'var/t1060_root_runner.py',{'make_session','binding','configured_transport'},env)
m=SimpleNamespace(make_session=env['make_session'],load=lambda *a:None,AUTH='',AUTH_SHA='',FILTER='',FILTER_SHA='',CHARACTER='arlen1707',metadata=metadata,complete_offset=lambda p:0)
import synergy_upgrade_assets as assets
from pet_summon_session import strict_equal
wrap=dict(ROOT=ROOT,m=m,OwnedSession=Owned,recovery=recovery,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,sha=sha,strict_equal=strict_equal,dt=dt)
wrap['SELF']='var/t1227_root_runner.py';wrap['flow']=SimpleNamespace(refined_entry_proof=lambda *a:(_ for _ in ()).throw(AssertionError('synthetic post-adopt raw audit failure')))
extract(ROOT/'var/t1201_root_runner01.py',{'json_equal'},dict_dummy:=dict(json=json,math=math))
wrap['json_equal']=dict_dummy['json_equal']
extract(ROOT/'var/t1227_root_runner.py',{'build_session'},wrap)
cfg=SimpleNamespace(lease=ROOT/'var/t1227_root_runner.py',runtime=ROOT/'var/t1227_root_runner.py',purpose='offline probe')
Root=wrap['build_session']({},dict(phase='synergy'),cfg)
def state(epoch=100,retry=0):
 return dict(mode='standalone',epoch=epoch,retry=retry,phase='online',connected=True,ready=True,entry_generation=epoch,last_event_id=20,latest=[{}],pending=None,
  world=dict(map='057',player=dict(name='arlen1707',type=0,entity_id=7)),
  transport=dict(last_close=None,zone_connections=1,handoffs=[],manager_login_result=1))
def obj(extra=False):
 global meta
 x=Root.__new__(Root);old=state();new=state(102 if extra else 101,2 if extra else 1)
 origin=dict(epoch=100,complete=True,roles=['login','manager','zone']);new['transport']['last_close']=dict(epoch=101,complete=True,roles=['login','manager']) if extra else origin
 meta=([dict(epoch=101,type='login_status',stage='manager_auth',shape='valid',result=0,id=1),dict(epoch=101,type='phase',phase='reconnecting',reason='LoginRejected',retry=2,id=2)]if extra else [])+[dict(epoch=new['epoch'],type='login_status',stage='manager_auth',shape='valid',result=1,id=3)]
 x.current=deepcopy(new);x.after=deepcopy(new);x.journal=Path('/unread/mock');x.report=dict(requests=[],errors=[],synergy_upgrade_receipts=[])
 x.receipts=[1,2,3];x.initial=x.previous=None;x.ownership_anchor=dict(before=deepcopy(old),offset=0,origin_close=origin);x.auto_cleanup=None;x.cleanup_only=False;x.owned=True;x.armed=None;x.wait_calls=0;x.sent=[];x.last_npc_before=x.last_npc=x.last_move_before=None;x.rows=lambda:[]
 x.write=MethodType(Owned.write,x);x.adopt(old,100);x.recovery=dict(stage='post_resync',before=deepcopy(old),offset=0,closes={'100':origin},origin_close=origin)
 return x,old,new

def adopted_failure():
 x,old,new=obj(True);proof=x.state();require(x.recovery['latest_proof']['accepted'])
 try:x.synergy_upgrade_boundary('recovered',old,new)
 except AssertionError as e:require(str(e)=='synthetic post-adopt raw audit failure')
 require(x.context['epoch']==102 and x.recovery is None,'Base did adopt')
 try:x.close()
 except AssertionError as e:return dict(failure=str(e),adopted_epoch=x.context['epoch'],anchor_epoch=x.ownership_anchor['before']['epoch'],sent=x.sent)
 return dict(sent=x.sent,normal_close=x.report.get('normal_close_verified'))
case('accepted_extra_auth_then_raw_failure_cleanup',adopted_failure)
def delayed_explicit():
 x,old,new=obj(False);x.current=dict(old,phase='reconnecting',world=None,ready=False,connected=False)
 x.current['transport']=dict(old['transport'],zone_connections=0,last_close=x.recovery['origin_close']);x.advance=True
 try:x.close()
 except AssertionError as e:return dict(failure=str(e),read_only_wait_calls=x.wait_calls,sent=x.sent,accepted=x.recovery.get('latest_proof'))
 return dict(read_only_wait_calls=x.wait_calls,sent=x.sent,normal_close=x.report.get('normal_close_verified'))
case('explicit_recovery_pending_when_flow_stops',delayed_explicit)
def accepted_close():
 x,old,new=obj(False);x.close();return dict(sent=x.sent,normal_close=x.report.get('normal_close_verified'))
case('already_accepted_explicit_cleanup',accepted_close)
def receiptproof():
 import test_synergy_upgrade_assets as f
 initial,end,records,rows=f.chain();rows[0]['received_ms']=float(rows[0]['received_ms'])+0.125
 r=records[0];p=assets.synergy_equipment_proof(r['before'],r['after'],r['body'],rows,'unequip')
 require(strict_equal(p['receipt'],p['receipt']),'receipt is strict-safe')
 return dict(actual_model_receipt_equal=True,whole_actual_proof_strict_self_equal=strict_equal(p,p),whole_actual_proof_json_self_equal=wrap['json_equal'](p,p),raw_clock_type=type(p['raw'][0]['received_ms']).__name__)
case('actual_model_proof_float_audit',receiptproof)
after={p:sha(ROOT/p) for p in paths}
result=dict(synthetic=True,network=False,game_POSTs=0,source_before=before,source_after=after,source_stable=before==after,checks=checks)
p=OUT/('probe-'+tag+'.json');require(not p.exists());p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
