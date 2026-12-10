"""Actual current base close, AST-loaded, in-memory states only; no main/import/live."""
import ast,json,copy,datetime,hashlib
from pathlib import Path
from types import SimpleNamespace,MethodType
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
basepath=ROOT/'var/t1060_root_runner.py'
source=basepath.read_text();tree=ast.parse(source)
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='make_session')
def require(ok,message):
 if not ok:raise AssertionError(message)
ns={'deepcopy':copy.deepcopy,'require':require,'CHARACTER':'arlen1707','CHARACTER_PROFILE':'slot0-pet-equipment','ROOT':ROOT,'dt':datetime,'sha':lambda p:'hash','__file__':str(basepath),'PATHS':{'/api/login','/api/characters/select','/api/characters/cancel','/api/move','/api/pets/recall','/api/quests/npc300-guidance','/api/npc/open','/api/npc/select','/api/resync','/api/logout'}}
exec(compile(ast.Module(body=[node],type_ignores=[]),str(basepath),'exec'),ns)
class FakeBase:
 def state(self):return copy.deepcopy(self.mock_state)
 def save(self):pass
lease={'phase':'equipment','script_sha256':'hash','expires_at_utc':'2099-01-01T00:00:00+00:00'}
a=SimpleNamespace(lease='lease',lease_sha256='hash')
Root=ns['make_session'](FakeBase,None,None,None,a,{},lease)
def sample(epoch,retry):
 return {'mode':'standalone','epoch':epoch,'retry':retry,'connected':True,'phase':'online','ready':True,'entry_generation':epoch,'world':{'map':'111','player':{'name':'arlen1707','type':0,'entity_id':1}},'transport':{'zone_connections':1,'handoffs':[],'last_close':None}}
results=[]
for changed in (False,True):
 x=Root.__new__(Root);x.owned=True;x.recovery=None;x.last_move_before=None;x.last_npc=None;x.last_npc_before=None;x.armed=None
 original=sample(7,0);x.adopt(original,7);x.mock_state=sample(8,1) if changed else original
 x.report={'requests':[{'path':p,'body':{}} for p in ('/api/login','/api/characters/select','/api/pets/equipment/equip')],'errors':[]};sent=[]
 def write(self,path,body,action):
  self.prewrite(path,body,self.mock_state)
  sent.append(path)
 def wait(self,predicate):
  c=self.closing
  return dict(epoch=c['public']+1,retry=c['retry'],phase='offline',connected=False,world=None,latest=[],ready=False,pending=None,transport={'zone_connections':0,'handoffs':[],'last_close':{'epoch':c['attempt'],'complete':True,'roles':c['roles']}})
 x.write=MethodType(write,x);x.wait=MethodType(wait,x)
 try:x.close();result={'case':'automatic_recovered' if changed else 'same_owned_epoch','status':'closed','sent':sent}
 except AssertionError as e:result={'case':'automatic_recovered' if changed else 'same_owned_epoch','status':'rejected','reason':str(e),'sent':sent,'owned':x.owned}
 results.append(result)
assert results[0]['status']=='closed' and results[0]['sent']==['/api/logout']
assert results[1]['status']=='rejected' and results[1]['sent']==[] and results[1]['owned']
print(json.dumps({'kind':'synthetic_states_actual_base_close','base_sha256':hashlib.sha256(source.encode()).hexdigest(),'captured_fix01_wrapper_sha256':hashlib.sha256((OUT/'wrapper-fix01.py').read_bytes()).hexdigest(),'results':results},indent=2))
