"""Bounded type4/mode0 read adapter; payment lives in its separate adapter.

The owner routes 9C by the unique pending service, filters callbacks by their
connection, resets only after a real 66, and invalidates on non-online phases.
The RX floor excludes pre-write input only: it cannot identify a delayed old
same-NPC reply received after a new write (T226).
"""
import asyncio
from copy import deepcopy
import re
from types import MappingProxyType

from client import ProtocolError
from movement_guard import reported_near
from pet_revive import parse_revive_service, revive_open_request
from pet_revive_service import PetReviveService
from shop_session import ShopSession


POLICY = MappingProxyType({resource: MappingProxyType({
    'map': map_id, 'service': 'pet_revive', 'menu_type': 4,
    'server_type': 4, 'mode': 0, 'name': name,
    'evidence': 'T219/T220-03/T227' if map_id == '057' else 'T1802 towns type4',
}) for resource, map_id, name in (
    (16, '057', '合成助手'), (17, '057', '合成助手'), (28, '057', '恢复宠物'),
    (19, '060', '合成助手'), (21, '067', '合成助手'))})
REQUIRED = frozenset((0x66, 0x68, 0x4a, 0x46, 0x44, 0xce))
SEND_TIMEOUT = REPLY_TIMEOUT = 3


def pet_revive_capabilities(*, single_revive=False, all_revive=False):
    return {str(resource): {'map': row['map'], 'name': row['name'],
                           'open': True, 'read_only': not (single_revive or all_revive),
                           **({'single_revive': True} if single_revive else {}),
                           **({'all_revive': True} if all_revive else {})}
            for resource, row in POLICY.items()}


class PetReviveSession:
    def init_pet_revive_session(self):
        self.pet_revive_flow = PetReviveService()
        self._pet_revive_context = None
        self._pet_revive_operation = None

    def reset_pet_revive_entry(self):
        if (type(self.epoch) is not int or type(self.entry_generation) is not int
                or self.client is None or getattr(self.client, 'zone', None) is None
                or not isinstance(self.world, dict)):
            raise ValueError('Missing revive service entry context')
        self.pet_revive_flow = PetReviveService()
        self._pet_revive_operation = None
        self._pet_revive_context = (self.epoch, self.client, self.world,
                                    self.pet_revive_flow, self.client.zone,
                                    self.entry_generation)
        self._publish_pet_revive()

    def _pet_revive_owned(self, context):
        return (context is not None and type(self.epoch) is int
                and self.epoch == context[0] and self.client is context[1]
                and self.world is context[2] and self.pet_revive_flow is context[3]
                and getattr(self.client, 'zone', None) is context[4])

    def _pet_revive_is_current(self, context):
        return (self._pet_revive_owned(context)
                and self._pet_revive_context is context
                and type(self.entry_generation) is int
                and self.entry_generation == context[5])

    def pet_revive_service_view(self):
        return {**self.pet_revive_flow.view(), 'quotes': []}

    def _publish_pet_revive(self, result=None):
        state = self.pet_revive_service_view()
        self._pet_revive_last_view = deepcopy(state)
        self.emit('pet_revive_service', state=state,
                  result=deepcopy(result))

    def invalidate_pet_revive_phase(self):
        flow = self.pet_revive_flow
        result = flow.expire(flow.pending['request_id']) if flow.pending else None
        flow.close()
        flow.uncertain = True
        self._pet_revive_context = None
        self._pet_revive_operation = None
        self._publish_pet_revive(result)

    def check_pet_revive_idle(self):
        if self.pet_revive_flow.pending is not None or self.pet_revive_flow.uncertain:
            raise ValueError('请等待宠物恢复服务重新同步')

    def _recover_pet_revive(self, context, request_id):
        if not self._pet_revive_is_current(context):
            return
        result = context[3].expire(request_id)
        if result is None:  # A received response wins over a late send error.
            return
        self._publish_pet_revive(result)
        self.set_phase('reconnecting', reason='Pet revive service requires authoritative resync')
        # set_phase intentionally invalidates the context/generation. Recheck
        # the remaining ownership before aborting only the captured zone.
        if self._pet_revive_owned(context):
            context[4].writer.transport.abort()

    def invalidate_pet_revive_npc(self, key):
        context = self._pet_revive_context
        if not self._pet_revive_is_current(context):
            return
        flow = context[3]
        active = flow.pending or flow.service
        if active is None or key != f"5:{active['npc']}":
            return
        if flow.pending is not None:
            self._recover_pet_revive(context, active['request_id'])
        else:
            flow.close()
            self._pet_revive_operation = None
            self._publish_pet_revive()

    def _pet_revive_ready(self):
        world = self.world
        if (self.phase != 'online' or self.ready is not True or self.loaded is not True
                or not world or not self.client or not getattr(self.client, 'zone', None)
                or self.pet_snapshot.complete is not True
                or world.get('pets_snapshot_complete') is not True
                or world.get('skills_snapshot_complete') is not True
                or not REQUIRED.issubset(self.seen) or not self._owner_pet_current()):
            raise ValueError('请等待宠物和角色完整入图同步')
        hp, maximum = world['player'].get('hp'), world['player'].get('max_hp')
        if (type(hp) is not int or type(maximum) is not int
                or not 0 < hp <= maximum <= 65535
                or world['player'].get('status') == 1):
            raise ValueError('角色生命状态未知或已死亡')

    def _pet_revive_other_idle(self):
        self.check_skill_idle()
        # The owner's common check_shop_idle includes OUR pending reservation.
        # Invoke the ordinary-shop gate without recursively checking ourselves.
        ShopSession.check_shop_idle(self)
        self.check_pet_summon_idle()
        if (self.pending is not None or self.world['combat']['target']
                or self.inventory_intent is not None or self.world['pickup_pending']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _pet_revive_entity(self, key, npc, resource, captured=None):
        entity = self.world['entities'].get(key)
        if (not entity or type(entity.get('kind')) is not int or entity['kind'] != 5
                or type(entity.get('id')) is not int or entity['id'] != npc
                or type(entity.get('resource')) is not int or entity['resource'] != resource
                or captured is not None and entity is not captured['entity']):
            raise ValueError('NPC已离开或身份已变化')
        policy = POLICY.get(resource)
        if policy is None or self.world['map'] != policy['map']:
            raise ValueError('此NPC尚未完成当前地图恢复服务核验')
        cell = entity.get('cell')
        if (not isinstance(cell, (list, tuple)) or len(cell) != 2
                or any(type(n) is not int for n in cell)
                or not 0 <= cell[0] < self.width or not 0 <= cell[1] < self.height
                or captured is not None and tuple(cell) != captured['cell']
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or not reported_near(self.latest.get(0), cell, 16,
                                     self.flags, self.width, self.height)):
            raise ValueError('请靠近恢复服务NPC并等待服务器位置确认')
        return entity

    def observe_pet_revive_service(self, body, t):
        context, operation = self._pet_revive_context, self._pet_revive_operation
        if (not self._pet_revive_is_current(context) or operation is None
                or context[3].pending is None or not operation['write_started']
                or type(self.skill_rx_seq) is not int
                or self.skill_rx_seq <= operation['rx_floor']):
            self.emit('pet_revive_ignored', reason='No current written pending service', received_ms=t)
            return
        try:
            parsed = parse_revive_service(body)
            pending = context[3].pending
            if parsed['npc'] != pending['npc']:
                return
            self._pet_revive_ready()
            self._pet_revive_other_idle()
            entity = self._pet_revive_entity(operation['key'], pending['npc'],
                                             pending['resource'], operation)
        except ValueError:
            self._recover_pet_revive(context, operation['request_id'])
            raise
        result = context[3].receive(body, entity['resource'])
        if result is not None:
            self._publish_pet_revive(result)
        return result

    async def pet_revive_action(self, path, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id'}
            if path == '/api/pets/revive/open':
                fields |= {'npc_key', 'expected_resource'}
            elif path != '/api/pets/revive/close':
                raise ValueError('未知宠物恢复服务操作')
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('恢复服务只接受当前会话与目标身份')
            if type(obj['epoch']) is not int or obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化，请重新同步后操作')
            request_id = obj['request_id']
            if type(request_id) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None:
                raise ValueError('无效恢复服务操作编号')
            context = self._pet_revive_context
            if not self._pet_revive_is_current(context):
                raise ValueError('请等待重新入图')
            flow = context[3]
            if path == '/api/pets/revive/close':
                active = flow.pending or flow.service
                if active and active['request_id'] != request_id:
                    raise ValueError('旧恢复服务不能关闭新窗口')
                flow.close()
                self._publish_pet_revive()
                return {'closed': True}
            key, resource = obj['npc_key'], obj['expected_resource']
            if (type(key) is not str or re.fullmatch(r'5:(0|[1-9][0-9]?)', key) is None
                    or type(resource) is not int or not 1 <= resource <= 65535):
                raise ValueError('无效恢复服务NPC身份')
            npc = int(key[2:])
            payload = revive_open_request(npc)
            if request_id in flow.requests:
                result, _ = flow.request(request_id, npc, resource)
                return result
            self.check_pet_revive_idle()
            self._pet_revive_ready()
            self._pet_revive_other_idle()
            entity = self._pet_revive_entity(key, npc, resource)
            if type(self.skill_rx_seq) is not int or self.skill_rx_seq < 0:
                raise ValueError('无效服务接收屏障')
            close_sale = getattr(self, 'close_shop_sale_for_handoff', None)
            if close_sale is not None:
                close_sale()
            result, _ = flow.request(request_id, npc, resource)
            operation = {'request_id': request_id, 'key': key, 'entity': entity,
                         'cell': tuple(entity['cell']), 'write_started': False,
                         'rx_floor': self.skill_rx_seq}
            self._pet_revive_operation = operation
            self._publish_pet_revive(result)

            def guard():
                if (not self._pet_revive_is_current(context)
                        or self._pet_revive_operation is not operation
                        or flow.pending is None or flow.pending['request_id'] != request_id):
                    return False
                try:
                    self._pet_revive_ready()
                    self._pet_revive_other_idle()
                    self._pet_revive_entity(key, npc, resource, operation)
                except ValueError:
                    return False
                if type(self.skill_rx_seq) is not int or self.skill_rx_seq < operation['rx_floor']:
                    return False
                # No await from this guard through the actual writer.write.
                operation['rx_floor'] = self.skill_rx_seq
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(context[1].send_guarded(payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                self._recover_pet_revive(context, request_id)
                if isinstance(error, asyncio.CancelledError):
                    raise
                if (not self._pet_revive_owned(context)
                        or flow.requests[request_id]['status'] == 'pending'):
                    raise ValueError('会话已变化，旧恢复服务请求不会重发') from error
                return deepcopy(flow.requests[request_id])
            if not self._pet_revive_is_current(context):
                raise ValueError('会话已变化，旧恢复服务结果已失效')

            async def expire():
                await asyncio.sleep(REPLY_TIMEOUT)
                self._recover_pet_revive(context, request_id)

            if flow.pending is not None and flow.pending['request_id'] == request_id:
                self.task(expire())
            return deepcopy(flow.requests[request_id])
