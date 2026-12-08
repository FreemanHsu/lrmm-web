"""Ordinary3704 split/merge and plain single-item swap intent; shared transport owns confirmation."""
import copy,re
from inventory_transfer import InventoryTransfer, plain_single

FIELDS={'slot','item','count','option','option_level','duration','synergy','synergy_level'}
def ordinary(record,slot):
 return (type(record)is dict and set(record)==FIELDS
         and all(type(v)is int for v in record.values()) and record['slot']==slot
         and record['item']==3704 and 1<=record['count']<=999
         and all(record[k]==0 for k in FIELDS-{'slot','item','count'}))

class InventoryTransferSession:
 async def transfer_inventory(self,obj):
  async with self.request_lock:
   fields={'epoch','request_id','source_slot','target_slot','count','expected_source','expected_target'}
   if type(obj)is not dict or set(obj)!=fields:raise ValueError('请重新选择背包整理的两个槽位与数量')
   if type(obj['epoch'])is not int or obj['epoch']!=self.epoch:raise ValueError('地图或会话已变化，请重新选择物品')
   if not self.ready or not self.world or not self.client:raise ValueError('请等待重新入图')
   rid=obj['request_id'];source,target,count=obj['source_slot'],obj['target_slot'],obj['count']
   if type(rid)is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',rid):raise ValueError('无效背包操作编号')
   if any(type(v)is not int or not 0<=v<80 for v in (source,target)) or source==target:raise ValueError('请选择不同的有效背包槽位')
   if type(count)is not int or not 1<=count<=999:raise ValueError('数量必须是1到999的整数')
   before,target_before=obj['expected_source'],obj['expected_target']
   quantity_ok=ordinary(before,source) and (target_before is None or ordinary(target_before,target))
   swap_ok=(plain_single(before) and plain_single(target_before) and before['slot']==source
            and target_before['slot']==target and before['item']!=target_before['item'] and count==1)
   if not quantity_ok and not swap_ok:raise ValueError('请选择普通3704拆分合并，或两个不同种类、无附加属性且各1件的永久物品交换')
   expected={str(source):copy.deepcopy(before)}
   if target_before is not None:expected[str(target)]=copy.deepcopy(target_before)
   candidate=InventoryTransfer(rid,source,target,count,expected).public()
   cached=self.inventory_requests.get(rid)
   if cached is not None:
    if any(cached.get(k)!=value for k,value in candidate.items()):raise ValueError('操作编号已用于另一请求')
    return copy.deepcopy(cached)
   self.check_shop_idle();self.check_skill_idle()
   if self.inventory_intent or self.world['pickup_pending']:raise ValueError('请等待物品操作结果同步')
   if self.dialog_session.pending or self.dialog_session.uncertain:raise ValueError('请等待NPC对话结果同步')
   if self.pending is not None or self.world['combat']['target']:raise ValueError('请先结束移动和战斗再整理数量')
   if len(self.inventory_requests)>=256:raise ValueError('本次会话操作较多，请重新登录后继续整理')
   w=self.world;p=w['player'];hp,maximum=p.get('hp'),p.get('max_hp')
   if type(hp)is not int or type(maximum)is not int or not 0<hp<=maximum<=65535 or p.get('status')==1:raise ValueError('角色生命状态未知或已死亡，请重新同步')
   if 0x68 not in self.seen or not w.get('pets_snapshot_complete') or not w.get('skills_snapshot_complete'):raise ValueError('请等待完整入图快照')
   pocket=w['inventory']['pocket']
   if pocket.get(str(source))!=before or pocket.get(str(target))!=target_before:raise ValueError('源槽或目标槽已经变化，请重新选择')
   operation=InventoryTransfer(rid,source,target,count,pocket)
   from inventory_ops import move_request
   return await self.submit_economic(operation,move_request(source,target,count))
