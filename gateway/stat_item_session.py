"""Ordinary single-stat consumables; shared inventory transport owns I/O.

T683/T849 configuration boundaries; no claim of runtime memory equality.
Client delay never confirms a consumption or releases unknown economic state.
"""
import copy
import re
from consumable_profiles import consumable_profiles, ordinary_consumable, consumption_state
from consumables import StatItemUse, stat_use_request
from stat_item_delay_session import StatItemDelaySession


def capabilities():
    fields = ('profile_id', 'item', 'name', 'target', 'quantity', 'stat_index',
              'stat', 'maximum_stat', 'amount', 'client_delay_ms')
    return {'profiles': [{k: p[k] for k in fields} for p in consumable_profiles()]}


def player_state(player):
    result = dict(player)
    stats = player.get('stats')
    # MP has always been preserved in the authoritative 14-stat array.
    if isinstance(stats, list) and len(stats) == 14:
        result.update(mp=stats[11], max_mp=stats[13])
    return result


class StatItemSession(StatItemDelaySession):
    async def use_stat_inventory(self, obj):
        async with self.request_lock:
            if type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'source_slot', 'expected'}:
                raise ValueError('请选择当前背包中的一件可用药品')
            if type(obj['epoch']) is not int or obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化，请重新选择')
            if not self.ready or not self.world or not self.client:
                raise ValueError('请等待重新入图')
            rid, source, expected = obj['request_id'], obj['source_slot'], obj['expected']
            if type(rid) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', rid):
                raise ValueError('无效物品操作编号')
            profile = ordinary_consumable(expected, source)
            if profile is None:
                raise ValueError('当前物品尚不支持这种角色使用方式')
            if rid in self.inventory_requests:
                old = self.inventory_requests[rid]
                if old.get('kind') != 'use_stat' or old.get('source_slot') != source or old.get('item') != expected:
                    raise ValueError('操作编号已用于另一请求')
                return copy.deepcopy(old)
            self.check_skill_idle(); self.check_shop_idle()
            if self.inventory_intent or self.world['pickup_pending']:
                raise ValueError('请等待物品操作结果同步')
            if self.dialog_session.pending or self.dialog_session.uncertain:
                raise ValueError('请等待NPC对话结果同步')
            if len(self.inventory_requests) >= 256:
                raise ValueError('本次会话操作较多，请重新登录后继续')
            if 0x68 not in self.seen or not self.world.get('pets_snapshot_complete') or not self.world.get('skills_snapshot_complete'):
                raise ValueError('请等待完整入图快照')
            if self.world['inventory']['pocket'].get(str(source)) != expected:
                raise ValueError('源槽物品已变化，请重新选择')
            player = player_state(self.world['player'])
            if player.get('status') == 1:
                raise ValueError('角色已死亡，请先复活')
            operation = StatItemUse(rid, source, expected, player=player)
            self.prepare_stat_item_delay(operation)
            return await self.submit_economic(operation, stat_use_request(source))

    def stat_item_writable(self, operation):
        if self.world['inventory']['pocket'].get(str(operation.source)) != operation.public()['item']:
            return False
        player = player_state(self.world['player'])
        if player.get('status') == 1:
            return False
        try:
            return (consumption_state(ordinary_consumable(operation.public()['item'], operation.source), player) == operation.public()['state_before']
                    and self.stat_delay_writable(operation))
        except ValueError:
            return False

    def observe_item_stat(self, actor, index, value):
        operation = self.inventory_intent
        if not isinstance(operation, StatItemUse) or not self.world:
            return
        if (self.inventory_requests.get(operation.request_id, {}).get('status') != 'pending'
                or not getattr(operation, '_gateway_write_gate_passed', False)
                or self.skill_rx_seq <= operation._gateway_rx_floor):
            return
        outcome = operation.observe_stat(self.world['inventory']['pocket'], actor, index, value)
        if outcome is not None:
            self.finish_inventory(outcome)
            if outcome in ('conflict', 'unconfirmed'):
                self.reconcile_inventory()
