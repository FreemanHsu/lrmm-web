"""Root adapter for the original875/311/319 material-to-pocket enchant."""
from copy import deepcopy
import re
from enchant_profiles import ordinary_record,enchant_target
from equipment_enchant import EquipmentEnchant,enchant_request

class EquipmentEnchantSession:
    async def enchant_inventory(self,obj):
        async with self.request_lock:
            keys={'epoch','request_id','material_slot','expected_material','target_slot','expected_target'}
            if type(obj)is not dict or set(obj)!=keys or type(obj['epoch'])is not int or obj['epoch']!=self.epoch:
                raise ValueError('请重新选择当前背包中的材料与装备')
            if not self.ready or not self.world or not self.client or self.phase!='online':raise ValueError('请等待完整入图后操作')
            rid=obj['request_id'];material=obj['material_slot'];target=obj['target_slot'];m=obj['expected_material'];t=obj['expected_target']
            if type(rid)is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}',rid)is None:raise ValueError('无效物品操作编号')
            if not ordinary_record(m,material,True) or not enchant_target(t,target,m['item']) or material==target:
                raise ValueError('请选择支持的附加属性材料和与其匹配的背包装备')
            cached=self.inventory_requests.get(rid)
            if cached is not None:
                if (cached.get('kind'),cached.get('material_slot'),cached.get('material'),cached.get('target_slot'),cached.get('target'))!=('enchant_item',material,m,target,t):raise ValueError('操作编号已用于另一请求')
                return deepcopy(cached)
            previous=getattr(self,'_inventory_previous',None)
            if previous and previous[1]['operation']['request_id']==rid:raise ValueError('历史操作不能重新提交，请以当前背包为准')
            self.check_skill_idle();self.check_shop_idle()
            if self.inventory_intent or self.world['pickup_pending']:raise ValueError('请等待当前物品结果')
            if self.dialog_session.pending or self.dialog_session.uncertain:raise ValueError('请等待NPC对话结果同步')
            if len(self.inventory_requests)>=256:raise ValueError('本次会话操作较多，请重新登录后继续')
            if 0x68 not in self.seen or not all(self.world.get(k)is True for k in ('pets_snapshot_complete','skills_snapshot_complete')):raise ValueError('请等待完整角色与背包状态')
            p=self.world['player'];hp,maximum=p.get('hp'),p.get('max_hp')
            if self.pending is not None or self.world['combat']['target']:raise ValueError('请先结束移动和战斗')
            if type(hp)is not int or type(maximum)is not int or not 0<hp<=maximum<=65535 or p.get('status')==1:raise ValueError('请等待角色正常状态')
            pocket=self.world['inventory']['pocket']
            if pocket.get(str(material))!=m or pocket.get(str(target))!=t:raise ValueError('材料或装备已变化，请重新选择')
            operation=EquipmentEnchant(rid,material,m,target,t)
            operation._enchant_owner=(self.world,self.owner_pet_context,p.get('entity_id'),p.get('name'),self.entry_generation,self.epoch,self.client,self.client.zone)
            return await self.submit_economic(operation,enchant_request(target,material))

    def enchant_current(self,operation):
        c=getattr(operation,'_enchant_owner',None);p=(self.world or{}).get('player',{})
        return bool(c and self.world is c[0] and self.owner_pet_context is c[1] and p.get('entity_id')==c[2]
            and p.get('name')==c[3] and self.entry_generation==c[4] and self.epoch==c[5]
            and self.client is c[6] and getattr(self.client,'zone',None)is c[7])

    def enchant_writable(self,operation):
        if not self.enchant_current(operation):return False
        p=self.world['player'];o=operation.public();pocket=self.world['inventory']['pocket']
        return (pocket.get(str(o['material_slot']))==o['material'] and pocket.get(str(o['target_slot']))==o['target']
            and p.get('status')!=1 and type(p.get('hp'))is int and p['hp']>0
            and self.pending is None and not self.world['combat']['target'])

    def observe_enchant_result(self,result):
        operation=self.inventory_intent
        if not isinstance(operation,EquipmentEnchant) or not self.enchant_current(operation):return
        if (self.inventory_requests.get(operation.request_id,{}).get('status')!='pending'
            or not getattr(operation,'_gateway_write_gate_passed',False)
            or self.skill_rx_seq<=getattr(operation,'_gateway_rx_floor',self.skill_rx_seq)):return
        outcome=operation.observe_result(self.world['inventory']['pocket'],result)
        if outcome is not None:
            self.finish_inventory(outcome)
            if outcome in ('unconfirmed','conflict'):self.reconcile_inventory()
