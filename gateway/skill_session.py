"""One fixed self-heal intent integrated with the owning gateway session.

Current DB evidence: T056, skill6/lv5 MP70/shared4000ms. Server replies and
absolute stats remain authoritative; there is never an automatic 98 retry.
"""
import asyncio
import copy
from client import ProtocolError
from skill_cast import skill_alarm
from skill_intent import SelfHeal


class SkillSession:
 def init_skill_session(self):
  self.skill_intent=None;self.skill_context=None;self.skill_requests={}
  self.last_skill_operation=None;self.skill_rx_seq=0;self.skill_cooldown_until=0

 def skill_is_current(self,context):
  return context and self.epoch==context[0] and self.client is context[1] and self.world is context[2] and getattr(context[1],'zone',None) is context[3]

 def check_skill_idle(self):
  if self.skill_intent is not None:raise ValueError('请等待治愈术结果同步')

 def finish_skill(self,outcome):
  operation=self.skill_intent
  if operation is None:return
  if outcome in ('unconfirmed','conflict'):operation.finish(outcome)
  result={**operation.public(),'epoch':self.skill_context[0],'started_ms':self.skill_started_ms}
  self.skill_requests[operation.request_id]=result;self.last_skill_operation=copy.deepcopy(result)
  if self.skill_is_current(self.skill_context):self.world['skill_operation']=copy.deepcopy(result)
  self.emit('skill_operation',operation=copy.deepcopy(result))
  self.skill_intent=None;self.skill_context=None

 def invalidate_skill(self):
  if self.skill_intent is not None:self.finish_skill('unconfirmed')

 def reset_skill_entry(self):
  self.invalidate_skill();self.skill_requests={}
  self.world['skill_operation']=copy.deepcopy(self.last_skill_operation)
  if self.world['skill_operation']:self.world['skill_operation']['prior_session']=True

 def recover_skill(self,context):
  if not self.skill_is_current(context):return
  self.set_phase('reconnecting',reason='Skill result requires authoritative resync')
  if context[3]:context[3].writer.transport.abort()

 def observe_skill_stats(self,values):
  if self.skill_intent is None or not self.skill_is_current(self.skill_context):return
  outcome=self.skill_intent.observe_stats(values,self.skill_rx_seq)
  if outcome:self.finish_skill(outcome)

 def observe_skill_alarm(self,packet):
  alarm=skill_alarm(packet)
  self.emit('skill_result',**alarm)
  if self.skill_intent is None or not self.skill_is_current(self.skill_context):return
  context=self.skill_context
  outcome=self.skill_intent.observe_alarm(alarm,self.skill_rx_seq)
  if self.skill_intent.public().get('raw_result') in (0,1,14):
   self.skill_cooldown_until=max(self.skill_cooldown_until,self.skill_started_ms+4000)
  if outcome:
   self.finish_skill(outcome)
   if outcome in ('unconfirmed','conflict'):self.recover_skill(context)

 async def cast_self_heal(self,obj):
  async with self.request_lock:
   if not isinstance(obj,dict) or set(obj)!={'epoch','request_id','expected'}:raise ValueError('治愈术只接受当前会话与已学技能确认')
   if type(obj['epoch'])is not int or obj['epoch']!=self.epoch:raise ValueError('地图或会话已变化，请重新同步后操作')
   if not self.ready or not self.world or not self.client:raise ValueError('请等待重新入图')
   if not isinstance(obj['expected'],dict) or any(type(obj['expected'].get(key))is not int for key in ('skill','level')) or obj['expected']!={'skill':6,'level':5}:raise ValueError('当前仅开放已学5级治愈术给自己')
   request_id=obj['request_id']
   if not isinstance(request_id,str) or not 1<=len(request_id)<=80 or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id):raise ValueError('无效技能操作编号')
   if (getattr(self,'_owner_pet_positive_history',None)or{}).get('request_id')==request_id:raise ValueError('历史技能编号不能用于新的发送')
   if request_id in self.skill_requests:
    cached=self.skill_requests[request_id]
    if cached.get('kind')!='self_heal':raise ValueError('技能操作编号已用于其它目标或技能')
    return copy.deepcopy(cached)
   if len(self.skill_requests)>=256:raise ValueError('本次会话技能请求已达上限，请重新登录')
   self.check_skill_idle();self.check_shop_idle()
   w=self.world;p=w['player'];stats=p.get('stats')
   if not w.get('skills_snapshot_complete') or not any(row['skill']==6 and row['level']==5 for row in w.get('skills',[])):raise ValueError('等待完整技能同步或尚未学会5级治愈术')
   if not isinstance(stats,list) or len(stats)!=14 or any(type(stats[i])is not int or not 0<=stats[i]<=65535 for i in (10,11,12,13)):raise ValueError('生命或MP状态未知，请重新同步')
   if not 0<stats[10]<=stats[12] or not stats[11]<=stats[13] or p.get('status')==1 or p.get('hp')!=stats[10] or p.get('max_hp')!=stats[12]:raise ValueError('角色生命或MP状态不一致，请重新同步')
   if stats[11]<70:raise ValueError('治愈术需要至少70 MP；请等待恢复')
   if self.pending or w['combat']['target'] or self.inventory_intent or w['pickup_pending'] or self.dialog_session.pending or self.dialog_session.uncertain:raise ValueError('请先结束移动、战斗、物品或NPC未决操作')
   from bridge import now
   started=now()
   if started<self.skill_cooldown_until:raise ValueError('技能共享冷却尚未结束，请稍后再试')
   operation=SelfHeal(request_id,p['entity_id'],self.skill_rx_seq)
   context=(self.epoch,self.client,w,self.client.zone)
   self.skill_intent=operation;self.skill_context=context;self.skill_started_ms=started
   result={**operation.public(),'epoch':self.epoch,'started_ms':started}
   self.skill_requests[request_id]=result;w['skill_operation']=copy.deepcopy(result)
   self.emit('skill_operation',operation=copy.deepcopy(result))
   try:await asyncio.wait_for(context[1].send_self_heal_guarded(p['entity_id'],lambda:self.skill_is_current(context) and self.ready and self.skill_intent is operation),3)
   except (OSError,ProtocolError,TimeoutError,asyncio.CancelledError) as error:
    if self.skill_is_current(context) and self.skill_intent is operation:
     self.finish_skill('unconfirmed');self.recover_skill(context)
    if isinstance(error,asyncio.CancelledError):raise
    if not self.skill_is_current(context):raise ValueError('会话已变化，旧技能不会重发') from error
   if not self.skill_is_current(context):raise ValueError('会话已变化，旧技能结果以重新同步为准')
   async def expire():
    await asyncio.sleep(3)
    if self.skill_is_current(context) and self.skill_intent is operation:
     self.finish_skill('unconfirmed');self.recover_skill(context)
   if self.skill_intent is operation:self.task(expire())
   return copy.deepcopy(self.skill_requests[request_id])
