"""AST isolated real wrapper/Base close methods; I/O/raw proof producers are mock boundaries."""
import ast,json,math,uuid,datetime as dt,hashlib
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent

def require(ok,msg):
 if not ok:raise AssertionError(msg)
def get(path,name,ns):
 n=next(n for n in ast.walk(ast.parse((ROOT/path).read_text())) if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
 exec(compile(ast.Module(body=[n],type_ignores=[]),path,'exec'),ns);return ns[name]
strict=get('gateway/pet_summon_session.py','strict_equal',{'SAFE_INTEGER':2**53-1})
jen=get('var/t1170_root_runner01.py','json_equal',{'json':json})
rowsns={'deepcopy':deepcopy,'math':math,'require':require}
safe=get('tests/browser/test_pet_target_live.py','safe_rows',rowsns);prefix=get('tests/browser/test_pet_target_live.py','snapshot_rx_prefix',rowsns)
transport=get('var/t1060_root_runner.py','configured_transport',{'require':require})
binding=get('var/t1060_root_runner.py','binding',{})
auth=get('tests/browser/test_quest2_return_submit_live.py','auth_progress',{'require':require,'deepcopy':deepcopy})
class IO:
 def state(self):return deepcopy(self.sample)
 def wait(self,predicate,timeout=40):
  s=self.state();require(predicate(s),'mock wait predicate');return s
 def save(self):pass
ns={'base':IO,'require':require,'deepcopy':deepcopy,'CHARACTER':'arlen1707','binding':binding,'metadata':lambda *args:[dict(type='login_status',epoch=91,stage='manager_auth',shape='valid',result=1,id=30)],'recovery':SimpleNamespace(auth_progress=auth),'configured_transport':transport}
Base=get('var/t1060_root_runner.py','RootOwned',ns)
raw=[dict(epoch=90,received_ms=1.5,data='b0'),dict(epoch=91,received_ms=2.5,data='4a')]
proof_calls=[]
def proofs(rows,old,new,item):
 require(any(r['epoch']==old and r['data']=='b0' for r in rows),'B0 preserved before proof producer');proof_calls.append((old,new));return {'mock':'validated raw proof'}
def receipt(before,after,item,rid,proof):
 require(after['return_scroll_operation']['status']=='confirmed' and after['return_scroll_operation']['request_id']==rid and proof=={'mock':'validated raw proof'},'Mock wire/receipt boundary')
m=SimpleNamespace(CHARACTER='arlen1707',complete_offset=lambda _:0,configured_transport=transport)
env={'Base':Base,'require':require,'deepcopy':deepcopy,'strict_equal':strict,'json_equal':jen,'ROOT':ROOT,'m':m,'safe_rows':safe,'snapshot_rx_prefix':prefix,'packet_rows':lambda *args:raw,'return_proofs':proofs,'return_receipt':receipt,'check_counts':lambda *_:None,'OwnedSession':IO,'cfg':SimpleNamespace(mode='acquire')}
Ref=get('var/t1170_root_runner01.py','RefinedOwned',env)
class Mock(Ref):
 def save(self):pass
 def write(self,path,body,action,*,fresh=False):
  # Only transport is replaced: preserve actual exact-context and close proof checks.
  self.exact(self.sample,False);require(path=='/api/logout' and body=={},'No extra action')
  require(not any(r['path']=='/api/logout' for r in self.report['requests']),'No repeated logout')
  self.report['requests'].append(dict(path=path,body=body));self.closing=dict(public=self.sample['epoch'],attempt=self.context['attempt'],retry=self.sample['retry'],roles=['login','manager']+['zone']*self.sample['transport']['zone_connections'])
  c=self.closing;self.sample=dict(self.sample,epoch=c['public']+1,phase='offline',ready=False,connected=False,world=None,pending=None,latest=[],transport={'zone_connections':0,'handoffs':[],'last_close':dict(epoch=c['attempt'],complete=True,roles=c['roles'])})

def state(epoch=90,retry=0,map='111',entry=1):return dict(mode='standalone',epoch=epoch,retry=retry,phase='online',ready=True,connected=True,entry_generation=entry,bridge_ms=3.5,last_event_id=25,world={'map':map,'player':{'name':'arlen1707','type':0,'entity_id':2},'inventory_operation':None},transport={'zone_connections':1,'handoffs':[],'zone_port':20167,'last_close':None,'manager_login_result':1},packet_counts={},latest=[],pending=None)
def make(s):
 x=object.__new__(Mock);x.owned=True;x.report={'requests':[],'errors':[]};x.context=None;x.adopt(s,88);x.sample=deepcopy(s);x.recovery=None;x.ownership_anchor=None;x.return_anchor=None;x.auto_cleanup=None;x.cleanup_only=False;x.last_move_before=None;x.armed=None;x.journal=None;x.receipts=[]
 return x
checks=[]
def check(name,v):require(v,name);checks.append(name)
before=state();x=make(before);body={'epoch':90,'request_id':'r','expected':{'item':8593}}
x.return_anchor=dict(before=before,body=body,offset=0);x.report['requests']=[dict(path='/api/inventory/use-return-scroll',body=body)]
after=state(91,0,'003',2);after['return_scroll_operation']={'status':'confirmed','request_id':'r'}
after['packet_counts']={k:1 for k in ('zone:receive:176','zone:receive:102','zone:receive:104','zone:receive:67','zone:send:105')};after['packet_counts']['zone:receive:103']=8;x.sample=after
x.close();check('normal return independently adopted then exactly one normal close',not x.owned and x.report['normal_close_verified'] and x.report['terminal_state']['epoch']==92 and x.report['terminal_state']['transport']['last_close']['epoch']==88 and len([r for r in x.report['requests'] if r['path']=='/api/logout'])==1)
# Prepared recovery: real auth_progress + Base.latest_state binding/adopt + normal close.
before=state(map='057');y=make(before);origin={'epoch':88,'complete':True,'roles':['login','manager','zone']}
y.recovery=dict(stage='post_resync',before=before,offset=0,closes={},origin_close=origin)
y.sample=state(91,1,'057',2);y.sample['transport']['last_close']=origin
y.report['requests']=[dict(path='/api/inventory/enchant',body={'request_id':'r'}),dict(path='/api/resync',body={'epoch':90})]
y.close();check('prepared accepted recovery adopted then normal close uses recovered attempt',not y.owned and y.report['normal_close_verified'] and y.report['terminal_state']['epoch']==92 and y.report['terminal_state']['transport']['last_close']['epoch']==91 and len(y.report['requests'])==3)
z=make(state());z.owned=False;z.state=lambda:(_ for _ in ()).throw(AssertionError('must not read nonowned'));z.close();check('nonowned close produces no read or write',not z.report['requests'])
for field in ('map','entity','entry'):
 z=make(state())
 if field=='map':z.sample['world']['map']='057'
 elif field=='entity':z.sample['world']['player']['entity_id']=3
 else:z.sample['entry_generation']=2
 try:z.close()
 except AssertionError:pass
 else:raise AssertionError('wrong owned binding accepted')
 check('wrong '+field+' rejected before logout',not z.report['requests'])
sha=hashlib.sha256((ROOT/'var/t1170_root_runner01.py').read_bytes()).hexdigest()
result=dict(status='passed',checks=checks,wrapper_sha256=sha,limitations=['raw proof producers, packet file reader, transport and save replaced by explicit mocks','real return root counter/transport guard, Base exact/adopt/recovery auth/binding and close terminal checks executed','no unfinished flow/helper import; no network or live actions'])
(OUT/'close-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
