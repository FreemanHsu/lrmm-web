"""Fixed ordinary hair dye adapter; shared inventory transport owns one write."""
from copy import deepcopy
import re
from dye_profiles import ordinary_dye
from dye_item import DyeItemUse,dye_use_request

class DyeItemSession:
    async def use_dye_inventory(self,obj):
        async with self.request_lock:
            if (type(obj)is not dict or set(obj)!={'epoch','request_id','source_slot','expected','expected_color'}
                or type(obj['epoch'])is not int or obj['epoch']!=self.epoch):
                raise ValueError('请重新选择当前背包中的染色药')
            if not self.ready or not self.world or not self.client or self.phase!='online':
                raise ValueError('请等待完整入图后染色')
            rid=obj['request_id'];source=obj['source_slot'];expected=obj['expected'];color=obj['expected_color']
            if type(rid)is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}',rid)is None:
                raise ValueError('无效物品操作编号')
            if ordinary_dye(expected,source)is None or type(color)is not int or not 0<=color<=65535:
                raise ValueError('请选择一件普通头发染色药，并核对当前发色')
            cached=self.inventory_requests.get(rid)
            if cached is not None:
                if (cached.get('kind')!='use_dye' or cached.get('source_slot')!=source or cached.get('item')!=expected
                    or cached.get('state_before')!={'color':color}):
                    raise ValueError('操作编号已用于另一请求')
                return deepcopy(cached)
            previous=getattr(self,'_inventory_previous',None)
            if previous and previous[1]['operation']['request_id']==rid:
                raise ValueError('历史操作不能重新提交，请以当前状态为准')
            self.check_skill_idle();self.check_shop_idle()
            if self.inventory_intent or self.world['pickup_pending']:
                raise ValueError('请等待物品结果同步')
            if self.dialog_session.pending or self.dialog_session.uncertain:
                raise ValueError('请等待NPC对话结果同步')
            if len(self.inventory_requests)>=256:
                raise ValueError('本次会话操作较多，请重新登录后继续')
            if 0x68 not in self.seen or not all(self.world.get(k)is True for k in ('pets_snapshot_complete','skills_snapshot_complete')):
                raise ValueError('请等待完整角色与背包状态')
            if self.pending is not None or self.world['combat']['target']:
                raise ValueError('请先结束移动和战斗再使用染色药')
            p=self.world['player'];hp,maximum=p.get('hp'),p.get('max_hp')
            if (type(hp)is not int or type(maximum)is not int or not 0<hp<=maximum<=65535
                or p.get('status')==1 or type(p.get('color'))is not int or p['color']!=color):
                raise ValueError('角色状态或发色已变化，请重新选择')
            if self.world['inventory']['pocket'].get(str(source))!=expected:
                raise ValueError('源槽物品已变化，请重新选择')
            operation=DyeItemUse(rid,source,expected,color_before=color)
            operation._dye_owner=(self.world,self.owner_pet_context,p.get('entity_id'),p.get('name'),self.entry_generation,self.epoch,self.client,self.client.zone)
            return await self.submit_economic(operation,dye_use_request(source))

    def dye_item_current(self,operation):
        context=getattr(operation,'_dye_owner',None);p=(self.world or{}).get('player',{})
        return bool(context and self.world is context[0] and self.owner_pet_context is context[1]
            and p.get('entity_id')==context[2] and p.get('name')==context[3] and self.entry_generation==context[4]
            and self.epoch==context[5] and self.client is context[6] and getattr(self.client,'zone',None)is context[7])

    def dye_item_writable(self,operation):
        if not self.dye_item_current(operation):return False
        p=self.world['player'];public=operation.public()
        return (ordinary_dye(self.world['inventory']['pocket'].get(str(operation.source)),operation.source)is not None
            and self.world['inventory']['pocket'].get(str(operation.source))==public['item']
            and type(p.get('color'))is int and p['color']==public['state_before']['color']
            and p.get('status')!=1 and type(p.get('hp'))is int and p['hp']>0
            and self.pending is None and not self.world['combat']['target'])

    def observe_dye_color(self,channel,color):
        operation=self.inventory_intent
        if not isinstance(operation,DyeItemUse) or not self.dye_item_current(operation):return
        if (self.inventory_requests.get(operation.request_id,{}).get('status')!='pending'
            or not getattr(operation,'_gateway_write_gate_passed',False)
            or self.skill_rx_seq<=getattr(operation,'_gateway_rx_floor',self.skill_rx_seq)):
            return
        outcome=operation.observe_color(self.world['inventory']['pocket'],channel,color)
        if outcome is not None:
            self.finish_inventory(outcome)
            if outcome in ('unconfirmed','conflict'):self.reconcile_inventory()
