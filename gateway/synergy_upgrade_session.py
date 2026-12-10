"""One supported item-synergy request through the shared economic writer."""
from copy import deepcopy
import re

from equipment_enchant import enchant_request
from synergy_upgrade import SynergyUpgrade, synergy_material, synergy_target


class SynergyUpgradeSession:
    def _synergy_idle(self):
        self.check_skill_idle()
        self.check_shop_idle()
        if self.dialog_session.pending or self.dialog_session.uncertain:
            raise ValueError('请等待NPC对话结果同步')
        world = self.world
        if (not self.ready or not world or not self.client or self.phase != 'online'
                or 0x68 not in self.seen
                or not all(world.get(k) is True for k in ('pets_snapshot_complete', 'skills_snapshot_complete'))):
            raise ValueError('请等待当前角色与完整背包同步')
        player = world['player']
        hp, maximum = player.get('hp'), player.get('max_hp')
        if (type(hp) is not int or type(maximum) is not int
                or not 0 < hp <= maximum <= 65535 or player.get('status') == 1):
            raise ValueError('请等待角色正常状态')
        if self.pending is not None or world['combat']['target'] or world['pickup_pending']:
            raise ValueError('请先结束移动、战斗和拾取')
        motion = self.latest.get(0)
        if (self.motion_proof is not True or self.motion_attack_tainted is not False
                or not motion or motion.get('position_valid') is not True
                or type(motion.get('cell')) is not list or len(motion['cell']) != 2
                or any(type(v) is not int or not 0 <= v <= 255 for v in motion['cell'])
                or motion['cell'] != motion.get('target')):
            raise ValueError('请停止移动并等待服务器位置确认')

    async def synergy_upgrade_inventory(self, obj):
        async with self.request_lock:
            keys = {'epoch', 'request_id', 'material_slot', 'expected_material', 'target_slot', 'expected_target'}
            if type(obj) is not dict or set(obj) != keys or type(obj['epoch']) is not int or obj['epoch'] != self.epoch:
                raise ValueError('请重新选择当前背包材料与装备')
            if not self.ready or not self.world or not self.client or self.phase != 'online':
                raise ValueError('请等待完整入图后操作')
            rid, ms, ts = obj['request_id'], obj['material_slot'], obj['target_slot']
            material, target = obj['expected_material'], obj['expected_target']
            if type(rid) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', rid) is None:
                raise ValueError('无效物品操作编号')
            material_item = material.get('item') if type(material) is dict else None
            if (not synergy_material(material, ms, material_item)
                    or not synergy_target(target, ts, material_item) or ms == ts):
                raise ValueError('请选择支持的共鸣材料及与其匹配的背包装备（共鸣等级1至24）')
            cached = self.inventory_requests.get(rid)
            if cached is not None:
                if (cached.get('kind'), cached.get('material_slot'), cached.get('material'), cached.get('target_slot'), cached.get('target')) != ('synergy_upgrade_item', ms, material, ts, target):
                    raise ValueError('操作编号已用于另一请求')
                return deepcopy(cached)
            previous = getattr(self, '_inventory_previous', None)
            if previous and previous[1]['operation']['request_id'] == rid:
                raise ValueError('历史操作不能重新提交，请以当前背包为准')
            self._synergy_idle()
            if self.inventory_intent is not None:
                raise ValueError('请等待当前物品结果')
            if len(self.inventory_requests) >= 256:
                raise ValueError('本次会话操作较多，请重新登录后继续')
            pocket = self.world['inventory']['pocket']
            operation = SynergyUpgrade(rid, ms, material, ts, target, pocket)
            player = self.world['player']
            operation._synergy_owner = (self.world, self.owner_pet_context, player.get('entity_id'), player.get('name'),
                                       self.entry_generation, self.epoch, self.client, self.client.zone)
            return await self.submit_economic(operation, enchant_request(ts, ms))

    def synergy_current(self, operation):
        c = getattr(operation, '_synergy_owner', None)
        p = (self.world or {}).get('player', {})
        return bool(c and self.world is c[0] and self.owner_pet_context is c[1]
                    and p.get('entity_id') == c[2] and p.get('name') == c[3]
                    and self.entry_generation == c[4] and self.epoch == c[5]
                    and self.client is c[6] and getattr(self.client, 'zone', None) is c[7])

    def synergy_writable(self, operation):
        if not self.synergy_current(operation):
            return False
        try:
            self._synergy_idle()
        except ValueError:
            return False
        return operation.writable(self.world['inventory']['pocket'])

    def observe_synergy_result(self, result):
        operation = self.inventory_intent
        if not isinstance(operation, SynergyUpgrade) or not self.synergy_current(operation):
            return
        if (self.inventory_requests.get(operation.request_id, {}).get('status') != 'pending'
                or not getattr(operation, '_gateway_write_gate_passed', False)
                or self.skill_rx_seq <= getattr(operation, '_gateway_rx_floor', self.skill_rx_seq)):
            return
        outcome = operation.observe_result(self.world['inventory']['pocket'], result)
        if outcome is not None:
            self.finish_inventory(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self.reconcile_inventory()
