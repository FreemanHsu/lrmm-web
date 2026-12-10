"""Finite AST-only root-envelope policy checks. No main/build_session/import actions.
Base auth/transport, root source hashes and exact ownership are explicit stand-ins.
Real fixed quote/selection and asset helper use synthetic full state from unit fixture.
"""
import ast
from copy import deepcopy
import datetime as dt
import hashlib,json,sys,uuid
from pathlib import Path
from types import SimpleNamespace
MAIN=Path('/Users/jun/Repos/lrmm-web')
TREE=Path('/Users/jun/.codex/worktrees/t1198/lrmm-web')
sys.dont_write_bytecode=True
sys.path[:0]=[str(TREE/'tests/unit'),str(TREE/'tests/browser'),str(MAIN/'gateway')]
import test_refined_evasion_live as fixture
flow=fixture.d
from pet_summon_session import strict_equal
from live_owned_session import npc,require
source=MAIN/'var/t1201_root_runner01.py'
data=source.read_bytes();tree=ast.parse(data)
(MAIN/'var/t1202/reviewed-wrapper.py').write_bytes(data)
cls=next(n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name=='RefinedOwned')
class Base:
 def prewrite(self,*args,**kwargs):self.delegated.append(args[0])
 def state(self):return deepcopy(self.fake_state)
 def close(self):self.base_closed=True
scope=dict(Base=Base,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,dt=dt,uuid=uuid,
 ROOT=MAIN,SELF='var/t1201_root_runner01.py',PROFILE=fixture.PROFILE,
 sha=lambda path:'stable',lease={'wrapper_sha256':'stable','expires_at_utc':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=600)).isoformat()},
 a=SimpleNamespace(lease_sha256='stable'),cfg=SimpleNamespace(mode='acquire',lease=Path('fake')),
 flow=flow,strict_equal=strict_equal,require=require,npc=npc)
exec(compile(ast.Module(body=[cls],type_ignores=[]),str(source),'exec'),scope)
C=scope['RefinedOwned']
results=[]
def check(name,fn,*,reject=False):
 try:fn();accepted=True
 except (AssertionError,ValueError):accepted=False
 results.append(dict(name=name,accepted=accepted,expected=not reject,passed=accepted is not reject))

def obj(mode='acquire',state=None):
 scope['cfg'].mode=mode
 x=C.__new__(C);x.report={'requests':[],'errors':[]};x.initial=state or fixture.fresh(prepared=mode=='prepared')
 x.receipts=[];x.cleanup_only=False;x.recovery=None;x.resync_stages=set();x.journal=Path('fake')
 x.context={'attempt':x.initial['epoch']};x.delegated=[];x.exact=lambda s:None;x.asset_gate=lambda s,label:None
 return x

def post(x,s,path,body):
 fresh=path not in ('/api/move','/api/shop/close','/api/resync')
 C.prewrite(x,path,deepcopy(body),s)
 full=dict(body,request_id=str(uuid.uuid5(uuid.NAMESPACE_DNS,str(len(x.report['requests']))))) if fresh else body
 C.prewrite(x,path,full,s,dispatch=True)
 x.report['requests'].append(dict(path=path,body=deepcopy(full),http_status=200))
 return full

s=fixture.fresh();x=obj(state=s)
for phase,(item,resource,key) in enumerate(((201,33,8),(877,57,9))):
 for iteration in range(2):
  body=dict(epoch=s['epoch'],npc_key=f'5:{key}',expected_resource=resource)
  check(f'phase{phase}_open{iteration}',lambda:post(x,s,'/api/shop/open',body))
  rid=x.report['requests'][-1]['body']['request_id']
  catalog=dict(npc=key,resource=resource,mode=0,tax_ratio=100,revision=len(x.report['requests']),request_id=rid,
               items=[dict(slot=0,kind=2,resource=item,base_price=2500 if item==201 else 5000000)])
  s['shop_session'].update(catalog=catalog,pending=None,uncertain=False)
  if not iteration:
   check(f'phase{phase}_first_close',lambda:post(x,s,'/api/shop/close',dict(epoch=s['epoch'],request_id=rid)))
   check(f'phase{phase}_move_after_quote_close_allowed',lambda:C.prewrite(x,'/api/move',dict(epoch=s['epoch'],actors=[dict(slot=0,target=[97,95])]),s))
 quote,row=flow.RefinedFlow.purchase_quote(SimpleNamespace(evasion=True),catalog,item)
 body=dict(epoch=s['epoch'],npc_key=f'5:{key}',expected_resource=resource,revision=catalog['revision'],slot=0,expected=quote)
 check(f'phase{phase}_buy_with_old_enhanced201',lambda:post(x,s,'/api/shop/buy',body))
 if phase==0:
  move=dict(epoch=s['epoch'],actors=[dict(slot=0,target=[97,95])])
  check('pending_first_buy_must_block_move',lambda:C.prewrite(x,'/api/move',move,s),reject=True)
 x.receipts.append(dict(kind='purchase',receipt={'item':item}))
 check(f'phase{phase}_confirmed_but_unclosed_move_rejected',lambda:C.prewrite(x,'/api/move',dict(epoch=s['epoch'],actors=[dict(slot=0,target=[97,95])]),s),reject=True)
 check(f'phase{phase}_final_close',lambda:post(x,s,'/api/shop/close',dict(epoch=s['epoch'],request_id=rid)))
 slot=next(i for i in range(80) if str(i) not in s['world']['inventory']['pocket'])
 s['world']['inventory']['pocket'][str(slot)]=flow.ordinary(slot,item)
 s['world']['player']['gold']-=quote['total']
check('third_catalog_rejected',lambda:C.prewrite(x,'/api/shop/open',dict(epoch=s['epoch'],npc_key='5:9',expected_resource=57),s),reject=True)
check('movement_after_second_buy_rejected',lambda:C.prewrite(x,'/api/move',dict(epoch=s['epoch'],actors=[dict(slot=0,target=[97,95])]),s),reject=True)

s=fixture.fresh(prepared=True);x=obj('prepared',s)
body=flow.refined_selection(s,profile_id=fixture.PROFILE)
check('prepared_selects_new_ordinary201',lambda:require(body['target_slot']==20 and body['material_slot']==21,'Unique ordinary target'))
check('prepared_enchant_dispatch',lambda:post(x,s,'/api/inventory/enchant',body))
check('prepared_second_enchant_rejected',lambda:C.prewrite(x,'/api/inventory/enchant',body,s),reject=True)
check('unknown_enchant_resync_rejected',lambda:C.prewrite(x,'/api/resync',dict(epoch=s['epoch']),s),reject=True)
receipt={'status':'confirmed','request_id':x.report['requests'][-1]['body']['request_id']}
x.receipts=[dict(kind='enchant',receipt=receipt)];s['world']['inventory_operation']=deepcopy(receipt)
scope['m']=SimpleNamespace(complete_offset=lambda p:0)
check('confirmed_resync_dispatch',lambda:post(x,s,'/api/resync',dict(epoch=s['epoch'])))
check('second_resync_rejected',lambda:C.prewrite(x,'/api/resync',dict(epoch=s['epoch']),s),reject=True)
x.cleanup_only=True
check('automatic_cleanup_blocks_business',lambda:C.prewrite(x,'/api/inventory/enchant',body,s),reject=True)
check('automatic_cleanup_delegates_logout',lambda:C.prewrite(x,'/api/logout',{},s))

# Exact complete receipt-boundary verification is tested separately with no IO.
scope['json_equal']=lambda a,b:json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
s=fixture.fresh();x=obj(state=s);x.anchor=lambda s:None
request_id=str(uuid.uuid4());op={'request_id':request_id,'status':'confirmed'}
before=deepcopy(s);after=deepcopy(s);after['world']['shop_operation']=op
record=dict(kind='purchase',before=before,after=after,receipt=op)
x.report['refined_attack_receipts']=[record]
x.report['requests']=[dict(path='/api/shop/buy',body={'request_id':str(uuid.uuid4())})]
check('wrong_request_uuid_cannot_own_receipt',lambda:C.refined_attack_boundary(x,'purchase_confirmed',before,after),reject=True)
x.report['requests']=[dict(path='/api/shop/buy',body={'request_id':request_id})]*2
check('duplicate_request_uuid_cannot_own_receipt',lambda:C.refined_attack_boundary(x,'purchase_confirmed',before,after),reject=True)

out=dict(wrapper_sha256=hashlib.sha256(data).hexdigest(),checks=results,
 failures=[r['name'] for r in results if not r['passed']],
 scope='AST root policy only; source/auth/transport/asset_gate substituted; no live or main calls')
assert source.read_bytes()==data,'Source changed during finite probe'
print(json.dumps(out,indent=2))
