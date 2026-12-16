"""Profile-backed ordinary one-line purchase; no economic retry or invented state."""
import asyncio
from copy import deepcopy
import re
from client import ProtocolError
from movement_guard import reported_near
from pet_summon_session import strict_equal
from shop import buy_request
from shop_purchase import OrdinaryPurchase, purchase_quote
from shop_purchase_profile import ordinary_purchase_profile, travel_ring_profile, potion_profile, potion_needed
from shop_towns import TOWNS, town_purchase_profile
from shop_session import POLICY

SEND_TIMEOUT=3
REPLY_TIMEOUT=3
EXPECTED={'kind':2,'resource':806,'base_price':100,'tax_ratio':100,'quantity':1,'total':100}

class ShopPurchaseSession:
 def init_shop_purchase(self):
  self.shop_purchase_intent=None;self.shop_purchase_context=None;self.shop_purchase_write_started=False
  self.shop_purchase_requests={};self.last_shop_operation=None
 def shop_purchase_current(self,c):
  return (c is not None and self.epoch==c[0] and self.client is c[1]
          and self.world is c[2] and getattr(self.client,'zone',None) is c[3]
          and self.shop_session is c[4])
 def check_shop_purchase_idle(self):
  if self.shop_purchase_intent is not None:raise ValueError('请等待购买结果同步；不要重复购买')
 def publish_shop_purchase_progress(self):
  op=self.shop_purchase_intent;c=self.shop_purchase_context
  if op is None or not self.shop_purchase_current(c):return
  result={**op.public(),'epoch':c[0],**self.shop_purchase_metadata}
  self.shop_purchase_requests[op.public()['request_id']]['result']=deepcopy(result)
  self.world['shop_operation']=deepcopy(result)
  self.emit('shop_operation',operation=deepcopy(result))
 def finish_shop_purchase(self,status):
  op=self.shop_purchase_intent
  if op is None:return
  if status in ('unconfirmed','conflict'):op.finish(status)
  context=self.shop_purchase_context
  result={**op.public(),'epoch':context[0],**self.shop_purchase_metadata}
  self.shop_purchase_requests[op.public()['request_id']]['result']=deepcopy(result)
  self.last_shop_operation=deepcopy(result)
  if self.shop_purchase_current(context):self.world['shop_operation']=deepcopy(result)
  self.shop_purchase_intent=None;self.shop_purchase_context=None;self.shop_purchase_write_started=False
  self.emit('shop_operation',operation=deepcopy(result))
 def invalidate_shop_purchase(self):
  if self.shop_purchase_intent is not None:self.finish_shop_purchase('unconfirmed')
 def reset_shop_purchase_entry(self):
  self.invalidate_shop_purchase();self.shop_purchase_requests={}
  self.world['shop_operation']=deepcopy(self.last_shop_operation)
  if self.world['shop_operation']:self.world['shop_operation']['prior_session']=True
 def recover_shop_purchase(self,c):
  if not self.shop_purchase_current(c):return
  self.set_phase('reconnecting',reason='Shop purchase requires authoritative resync')
  if c[3] is not None:c[3].writer.transport.abort()
 def invalidate_shop_purchase_npc(self,key):
  c=self.shop_purchase_context
  if (self.shop_purchase_intent is None or not self.shop_purchase_current(c)
      or key!=self.shop_purchase_metadata['npc_key']):return
  self.finish_shop_purchase('unconfirmed');self.recover_shop_purchase(c)
 def observe_shop_purchase_inventory(self,slot=None,full=False):
  c=self.shop_purchase_context;op=self.shop_purchase_intent
  if op is None or not self.shop_purchase_current(c) or not self.shop_purchase_write_started:return
  if full:
   # A new full pocket response is not an on-wire purchase ACK.
   self.finish_shop_purchase('unconfirmed');self.recover_shop_purchase(c);return
  outcome=op.observe_inventory(self.world['inventory']['pocket'],slot,self.skill_rx_seq)
  if outcome:
   self.finish_shop_purchase(outcome)
   if outcome=='conflict':self.recover_shop_purchase(c)
  else:self.publish_shop_purchase_progress()
 def observe_shop_purchase_gold(self,value):
  c=self.shop_purchase_context;op=self.shop_purchase_intent
  if op is None or not self.shop_purchase_current(c) or not self.shop_purchase_write_started:return
  outcome=op.observe_gold(value,self.skill_rx_seq)
  if outcome:
   self.finish_shop_purchase(outcome)
   if outcome=='conflict':self.recover_shop_purchase(c)
  else:self.publish_shop_purchase_progress()
 async def buy_shop_item(self,obj):
  return await self._buy_shop_item(obj,legacy=True)
 async def buy_ordinary_shop_item(self,obj):
  return await self._buy_shop_item(obj,legacy=False)
 async def _buy_shop_item(self,obj,*,legacy):
  async with self.request_lock:
   fields={'epoch','request_id','npc_key','expected_resource','revision','slot','expected'}
   if type(obj)is not dict or set(obj)!=fields:raise ValueError('购买仅接受当前目录中的单行确认')
   if type(obj['epoch'])is not int or obj['epoch']!=self.epoch:raise ValueError('地图或会话已变化，请重新选择商品')
   request_id=obj['request_id']
   if type(request_id)is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',request_id):raise ValueError('无效购买操作编号')
   if not self.ready or not self.world or not self.client or not self._shop_is_current(self._shop_context):raise ValueError('请等待重新入图')
   if (type(obj['expected_resource'])is not int or obj['expected_resource'] not in POLICY
       or type(obj['revision'])is not int or type(obj['slot'])is not int
       or not 0<=obj['slot']<100 or type(obj['npc_key'])is not str):raise ValueError('无效购买目录身份')
   expected=obj['expected']
   required=set(EXPECTED) if legacy else set(EXPECTED)|{'profile_id'}
   if (type(expected)is not dict or set(expected)!=required
       or any(type(expected[k])is not int for k in EXPECTED)
       or (legacy and expected!=EXPECTED)
       or (not legacy and (type(expected['profile_id'])is not str or not expected['profile_id']))):
    raise ValueError('无效购买数量、价格或物品规则；请重新选择商品')
   cached=self.shop_purchase_requests.get(request_id)
   if cached is not None:
    if cached['intent']!=obj:raise ValueError('购买编号已经用于不同的确认')
    return deepcopy(cached['result'])
   if len(self.shop_purchase_requests)>=256:raise ValueError('本次会话购买请求已达上限，请重新登录')
   self.check_shop_idle();self.check_skill_idle()
   w=self.world;flow=self.shop_session;catalog=flow.catalog
   policy=POLICY[obj['expected_resource']]
   if (w['map']!=policy['map'] or not catalog or catalog['resource']!=obj['expected_resource'] or catalog['mode']!=0
       or catalog['revision']!=obj['revision']
       or obj['npc_key']!=f"5:{catalog['npc']}" or obj['slot']>=len(catalog['items'])):raise ValueError('目录已经变化，请重新读取和选择商品')
   row=catalog['items'][obj['slot']]
   if row!={'slot':obj['slot'],'kind':expected['kind'],'resource':expected['resource'],'base_price':expected['base_price']} or catalog['tax_ratio']!=expected['tax_ratio']:
    raise ValueError('商品或价格已经变化，请重新选择')
   if row['kind']!=2:raise ValueError('此类商品的购买规则尚未核验')
   merchant=obj['expected_resource']
   profile=(travel_ring_profile(merchant) if row['resource']==170
            else potion_profile(merchant) if row['resource']==8019
            else town_purchase_profile(merchant,row['resource']) if merchant in TOWNS
            else ordinary_purchase_profile(row['resource']))
   if profile is None:raise ValueError('此物品的生成规则尚未核验，暂未开放购买')
   if not legacy and expected['profile_id']!=profile['profile_id']:raise ValueError('物品规则已经变化，请重新选择')
   if catalog['tax_ratio']!=100:raise ValueError('此税率的原版舍入规则尚未核验，暂未开放购买')
   if profile['item']==170 and row['base_price']!=0:raise ValueError('传送戒指报价与已核验目录不符，暂未开放购买')
   if profile['item']==8019 and (row['base_price']!=500000 or not potion_needed(w)):
    raise ValueError('请核对凯利的测试第一阶段、背包和药水报价')
   if row['base_price']==0 and profile['item'] not in (170,311,319):raise ValueError('免费商品的结果确认规则尚未核验，暂未开放购买')
   npc=w['entities'].get(obj['npc_key'])
   if (not npc or npc['kind']!=5 or npc['id']!=catalog['npc'] or npc['resource']!=obj['expected_resource']):raise ValueError('商人已离开或身份变化')
   p=w['player'];hp,maximum=p.get('hp'),p.get('max_hp')
   if type(hp)is not int or type(maximum)is not int or not 0<hp<=maximum<=65535 or p.get('status')==1:raise ValueError('角色生命状态未知或已死亡，请重新同步')
   if (0x68 not in self.seen or not w.get('pets_snapshot_complete') or not w.get('skills_snapshot_complete')
       or self.pending is not None or w['combat']['target'] or self.inventory_intent is not None
       or w['pickup_pending'] or self.dialog_session.pending is not None or self.dialog_session.uncertain):raise ValueError('请等待完整快照并结束移动、战斗、物品或对话操作')
   cell=npc.get('cell')
   if (not isinstance(cell,(list,tuple)) or len(cell)!=2 or any(type(n)is not int for n in cell)
       or not 0<=cell[0]<self.width or not 0<=cell[1]<self.height
       or not self.motion_proof or self.motion_attack_tainted
       or not reported_near(self.latest.get(0),cell,16,self.flags,self.width,self.height)):raise ValueError('请靠近商人并等待服务器位置确认')
   g=self.gold_context
   if g is None or g[0]!=self.epoch or g[1] is not self.client or g[2] is not w:raise ValueError('请等待当前会话的金币同步')
   quote=purchase_quote(profile,expected['quantity'],row['base_price'],p.get('gold'))
   if quote['total_price']!=expected['total']:raise ValueError('购买合计已变化，请重新选择')
   # Native mode0 checkout48d2f0 requires empty slots >= cart rows, even for a merge.
   if len(w['inventory']['pocket'])>=80:raise ValueError('购买前请保留至少一个空背包槽')
   op=OrdinaryPurchase(request_id,w['inventory']['pocket'],p.get('gold'),self.skill_rx_seq,
                       profile=profile,quantity=expected['quantity'],unit_price=row['base_price'])
   context=(self.epoch,self.client,w,self.client.zone,flow)
   self.shop_purchase_intent=op;self.shop_purchase_context=context
   self.shop_purchase_metadata={'npc_key':obj['npc_key'],'npc_resource':obj['expected_resource'],'catalog_revision':catalog['revision'],'catalog_slot':obj['slot']}
   result={**op.public(),'epoch':self.epoch,**self.shop_purchase_metadata}
   receipt={'intent':deepcopy(obj),'result':deepcopy(result)}
   self.shop_purchase_requests[request_id]=receipt;w['shop_operation']=deepcopy(result)
   self.emit('shop_operation',operation=deepcopy(result))
   # Waiting on the connection's writer may outlive the chosen merchant or
   # catalog. A new NPC at the same index must not inherit a paid request.
   pocket_before,catalog_before=deepcopy((w['inventory']['pocket'],catalog))
   npc_before={k:npc.get(k) for k in ('kind','id','resource','entry_generation')}
   location=tuple(cell)
   owner={k:p.get(k) for k in ('name','type','entity_id','gold','max_hp')}
   def can_send():
    valid=(self.shop_purchase_current(context) and self.ready and self.shop_purchase_intent is op
            and w.get('map')==policy['map'] and w.get('player') is p
            and strict_equal({k:p.get(k) for k in owner},owner)
            and type(p.get('hp')) is int and 0<p['hp']<=maximum and p.get('status')!=1
            and flow.catalog is catalog and strict_equal(catalog,catalog_before)
            and w['entities'].get(receipt['intent']['npc_key']) is npc
            and strict_equal({k:npc.get(k) for k in npc_before},npc_before)
            and isinstance(npc.get('cell'),(list,tuple)) and tuple(npc['cell'])==location
            and strict_equal(w['inventory']['pocket'],pocket_before)
            and (profile['item']!=8019 or potion_needed(w))
            and 0x68 in self.seen and w.get('pets_snapshot_complete') and w.get('skills_snapshot_complete')
            and self.gold_context is g and self.inventory_intent is None
            and self.pending is None and not w['combat']['target'] and not w['pickup_pending']
            and self.motion_proof and not self.motion_attack_tainted
            and reported_near(self.latest.get(0),location,16,self.flags,self.width,self.height))
    if valid:self.shop_purchase_write_started=True
    return valid
   try:await asyncio.wait_for(context[1].send_guarded(buy_request(catalog['npc'],catalog['tax_ratio'],obj['slot'],expected['quantity']),can_send),SEND_TIMEOUT)
   except (OSError,ProtocolError,TimeoutError,asyncio.CancelledError) as error:
    if self.shop_purchase_current(context) and self.shop_purchase_intent is op:
     self.finish_shop_purchase('unconfirmed');self.recover_shop_purchase(context)
    if isinstance(error,asyncio.CancelledError):raise
    if not self.shop_purchase_current(context):raise ValueError('会话已变化，旧购买不会重发') from error
   if not self.shop_purchase_current(context):raise ValueError('会话已变化，购买结果以重新同步为准')
   async def expire():
    await asyncio.sleep(REPLY_TIMEOUT)
    if self.shop_purchase_current(context) and self.shop_purchase_intent is op:
     self.finish_shop_purchase('unconfirmed');self.recover_shop_purchase(context)
   if self.shop_purchase_intent is op:self.task(expire())
   return deepcopy(receipt['result'])
