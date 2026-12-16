"""Bounded read-only ordinary-shop transport; no economic operation exists here.

The owner calls reset_shop_entry after installing a new 66 world, invalidates
on every non-online phase, and guards packet callbacks by their owning client.
"""
import asyncio
from copy import deepcopy
import re
from types import MappingProxyType

from client import ProtocolError
from movement_guard import reported_near
from shop import shop_catalog, shop_catalog_request
from shop_catalog_session import ShopCatalogSession
from shop_purchase_profile import ordinary_purchase_profiles, travel_ring_profile, potion_profile
from shop_towns import TOWNS, SELLERS, town_purchase_profile


POLICY = MappingProxyType({90: MappingProxyType({
    'service': 'ordinary_shop', 'menu_type': 2, 'server_type': 2,
    'map': '057', 'name': '普通道具商人', 'evidence': 'T077',
}), 58: MappingProxyType({
    'service': 'ordinary_shop', 'menu_type': 2, 'server_type': 2,
    'map': '059', 'name': '杂货商人', 'evidence': 'T1800 N0058 and s_npc row 2718',
}), 60: MappingProxyType({
    'service': 'ordinary_shop', 'menu_type': 2, 'server_type': 2,
    'map': '063', 'name': '杂货商人', 'evidence': 'T1800 N0060 and s_npc row 2818',
}), 66: MappingProxyType({
    'service': 'ordinary_shop', 'menu_type': 2, 'server_type': 2,
    'map': '111', 'name': '杂货商人', 'evidence': 'T089',
}), 57: MappingProxyType({
    'service': 'ordinary_shop', 'menu_type': 2, 'server_type': 2,
    'map': '057', 'name': '特殊道具商人', 'evidence': 'T792/T798',
}), 77: MappingProxyType({
    'service': 'ordinary_shop', 'menu_type': 2, 'server_type': 2,
    'map': '057', 'name': '预备商人', 'evidence': 'T804/T806; actual9C required',
}), **{resource: MappingProxyType({
    'service': 'ordinary_shop', 'menu_type': 2, 'server_type': 2,
    'map': map_id, 'name': name, 'evidence': f'T1802 N{resource:04} and s_npc row {offset}',
}) for resource, (map_id, name, offset, _) in TOWNS.items()}})

def shop_capabilities():
    # Profiles authorize generation rules, never the existence or current price
    # of a catalog row. New profiles enter only after reviewed configuration.
    def public(profile, *, town=False):
        fields = {key: profile[key] for key in ('profile_id', 'item', 'max_count', 'generation')}
        if town and profile['type'] == 1:
            fields['wear_level'] = profile['configuration']['require_level']
        return fields

    profiles = {item: public(p) for item, p in ordinary_purchase_profiles().items()}
    caps = {}
    for resource, row in POLICY.items():
        allowed = deepcopy(profiles) if resource not in TOWNS or resource == 33 else {}
        ring = travel_ring_profile(resource)
        if ring:
            allowed[str(ring['item'])] = public(ring)
        potion = potion_profile(resource)
        if potion:
            allowed[str(potion['item'])] = public(potion)
        if resource in TOWNS:
            allowed.update({str(item): public(town_purchase_profile(resource, item), town=True)
                            for item in TOWNS[resource][3]})
        caps[str(resource)] = dict(map=row['map'], name=row['name'], open=True,
                                   sell=resource in SELLERS, purchase_profiles=allowed)
    return caps


def _request_id(value):
    if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value):
        raise ValueError('无效商店操作编号')


class ShopSession:
    def init_shop_session(self):
        self.shop_session = ShopCatalogSession()
        self._shop_waiting_guard = None
        self._shop_context = None

    def reset_shop_entry(self):
        self.shop_session = ShopCatalogSession()
        self._shop_waiting_guard = None
        self._shop_context = (self.epoch, self.client, self.world,
                              self.shop_session, getattr(self.client, 'zone', None))
        self._publish_shop()

    def _shop_is_current(self, context):
        return (context is not None and self._shop_context is context
                and self.epoch == context[0] and self.client is context[1]
                and self.world is context[2] and self.shop_session is context[3]
                and getattr(self.client, 'zone', None) is context[4])

    def _publish_shop(self, result=None):
        self.emit('shop_session', state=self.shop_session.view(),
                  result=deepcopy(result))

    def invalidate_shop_phase(self):
        flow = self.shop_session
        result = flow.expire(flow.pending['request_id']) if flow.pending else None
        flow.close()
        flow.uncertain = True
        self._shop_context = None
        self._publish_shop(result)

    def check_shop_purchase_idle(self):
        pass  # Overridden by the owning purchase mixin.

    def invalidate_shop_purchase_npc(self, key):
        pass  # Read-only harnesses do not own economic intentions.

    def check_shop_idle(self):
        self.check_shop_purchase_idle()
        if self.shop_session.pending is not None or self.shop_session.uncertain:
            raise ValueError('请等待商店目录重新同步')

    def _recover_shop(self, context, request_id):
        # Both ownership and the pending ID are checked before any mutation.
        # A received response wins even if the send subsequently raises.
        if not self._shop_is_current(context):
            return
        result = context[3].expire(request_id)
        if result is None:
            return
        self._publish_shop(result)
        self.set_phase('reconnecting', reason='Shop catalog requires authoritative resync')
        if context[4] is not None:
            context[4].writer.transport.abort()

    def invalidate_shop_npc(self, key):
        self.invalidate_shop_purchase_npc(key)
        context = self._shop_context
        if not self._shop_is_current(context):
            return
        flow = context[3]
        active = flow.pending or flow.catalog
        if active is None or key != f"5:{active['npc']}":
            return
        if flow.pending is not None:
            self._recover_shop(context, active['request_id'])
        else:
            flow.close()
            self._publish_shop()

    def observe_shop_catalog(self, body, t):
        context = self._shop_context
        if not self._shop_is_current(context) or context[3].pending is None:
            self.emit('shop_ignored', opcode=0x9c, bytes=len(body),
                      reason='No current pending catalog', received_ms=t)
            return
        if context[3].pending is self._shop_waiting_guard:
            self.emit('shop_ignored', opcode=0x9c, bytes=len(body),
                      reason='Catalog arrived before request write', received_ms=t)
            return
        parsed = shop_catalog(body)  # Full validation before any state change.
        entity = self.world['entities'].get(f"5:{parsed['npc']}")
        resource = (entity.get('resource') if entity
                    and type(entity.get('kind')) is int and entity['kind'] == 5
                    and type(entity.get('id')) is int and entity['id'] == parsed['npc']
                    else None)
        result = context[3].receive(parsed, resource)
        if result is None:
            self.emit('shop_ignored', opcode=0x9c, npc=parsed['npc'],
                      reason='No matching visible pending catalog', received_ms=t)
        else:
            self._publish_shop(result)

    def observe_shop_notice(self, body, t):
        if not isinstance(body, (bytes, bytearray)) or len(body) < 2 or body[0] != 0x52:
            raise ValueError('Invalid shop notice')
        mode = body[1]
        if mode not in (0, 1):
            self.emit('shop_ignored', opcode=0x52, mode=mode, bytes=len(body),
                      reason='Unknown notice mode', received_ms=t)
            return
        if len(body) != (3 if mode == 0 else 4) or body[2] > 63:
            raise ValueError('Invalid shop notice length or NPC index')
        # Status remains raw diagnostic data, never a business ACK. Even mode0
        # is only our conservative invalidation policy, not native UI behavior.
        self.emit('shop_notice', mode=mode, npc=body[2],
                  status=body[3] if mode == 1 else None, received_ms=t)
        self.invalidate_shop_npc(f'5:{body[2]}')

    async def shop_action(self, path, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id'}
            if path == '/api/shop/open':
                fields |= {'npc_key', 'expected_resource'}
            elif path != '/api/shop/close':
                raise ValueError('未知商店操作')
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('商店只接受当前会话与目标身份')
            if type(obj['epoch']) is not int or obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化，请重新同步后操作')
            _request_id(obj['request_id'])
            context = self._shop_context
            if (not self.ready or not self.world or not self.client
                    or not self._shop_is_current(context)):
                raise ValueError('请等待重新入图')
            flow = context[3]
            if path == '/api/shop/close':
                active = flow.pending or flow.catalog
                if active and active['request_id'] != obj['request_id']:
                    raise ValueError('旧商店已失效，不能关闭新窗口')
                flow.close()
                self._publish_shop()
                return {'closed': True}

            key, resource = obj['npc_key'], obj['expected_resource']
            if (type(key) is not str or not re.fullmatch(r'5:(0|[1-9][0-9]?)', key)
                    or type(resource) is not int or not 1 <= resource <= 65535):
                raise ValueError('无效商店NPC身份')
            npc = int(key[2:])
            shop_catalog_request(npc)  # Enforce the native 0..63 index limit.
            request_id = obj['request_id']
            if request_id in flow.requests:
                result, _ = flow.request(request_id, npc, resource)
                return result  # Never revive a hidden catalog or send twice.

            self.check_shop_idle()
            self.check_skill_idle()
            entity = self.world['entities'].get(key)
            if (not entity or type(entity.get('kind')) is not int or entity['kind'] != 5
                    or type(entity.get('id')) is not int or entity['id'] != npc
                    or type(entity.get('resource')) is not int or entity['resource'] != resource):
                raise ValueError('NPC已离开或身份已变化')
            policy = POLICY.get(resource)
            if policy is None or self.world['map'] != policy['map']:
                raise ValueError('此商店尚未完成当前地图服务核验')
            player = self.world['player']
            hp, maximum = player.get('hp'), player.get('max_hp')
            if (type(hp) is not int or type(maximum) is not int
                    or not 0 < hp <= maximum <= 65535 or player.get('status') == 1):
                raise ValueError('角色生命状态未知或已死亡，请重新同步')
            if (self.pending is not None or self.world['combat']['target']
                    or self.inventory_intent is not None or self.world['pickup_pending']
                    or self.dialog_session.pending is not None or self.dialog_session.uncertain):
                raise ValueError('请先结束移动、战斗、物品或NPC未决操作')
            cell = entity.get('cell')
            if (not isinstance(cell, (list, tuple)) or len(cell) != 2
                    or any(type(n) is not int for n in cell)
                    or not 0 <= cell[0] < self.width or not 0 <= cell[1] < self.height
                    or not self.motion_proof or self.motion_attack_tainted
                    or not reported_near(self.latest.get(0), cell, 16,
                                         self.flags, self.width, self.height)):
                raise ValueError('请靠近商店并等待服务器位置确认')

            close_sale = getattr(self, 'close_shop_sale_for_handoff', None)
            if close_sale is not None:
                close_sale()
            result, _ = flow.request(request_id, npc, resource)
            self._shop_waiting_guard = pending = flow.pending
            location = tuple(cell)
            self._publish_shop(result)  # Persist and publish before yielding.

            def can_send():
                if (not self._shop_is_current(context) or not self.ready
                        or flow.pending is not pending or self._shop_waiting_guard is not pending
                        or self.world.get('map') != policy['map']
                        or self.world['entities'].get(key) is not entity
                        or (entity.get('kind'), entity.get('id'), entity.get('resource')) != (5, npc, resource)
                        or not isinstance(entity.get('cell'), (list, tuple)) or tuple(entity['cell']) != location
                        or self.world.get('player') is not player or player.get('status') == 1
                        or type(player.get('hp')) is not int or not 0 < player['hp'] <= maximum
                        or self.pending is not None or self.world['combat']['target']
                        or self.world['pickup_pending'] or not self.motion_proof or self.motion_attack_tainted
                        or not reported_near(self.latest.get(0), location, 16,
                                             self.flags, self.width, self.height)):
                    return False
                self._shop_waiting_guard = None
                return True

            try:
                await asyncio.wait_for(context[1].send_guarded(shop_catalog_request(npc), can_send), 3)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                self._recover_shop(context, request_id)
                if isinstance(error, asyncio.CancelledError):
                    raise
                # Recovery invalidates the context itself. Its own terminal
                # result remains returnable, but a replaced world never does.
                if (self.epoch != context[0] or self.client is not context[1]
                        or self.world is not context[2] or self.shop_session is not flow
                        or getattr(self.client, 'zone', None) is not context[4]):
                    raise ValueError('会话已变化，旧商店请求不会重发') from error
                return deepcopy(flow.requests[request_id])
            if not self._shop_is_current(context):
                raise ValueError('会话已变化，旧商店结果已失效')

            async def expire():
                await asyncio.sleep(3)
                self._recover_shop(context, request_id)

            if flow.pending is not None and flow.pending['request_id'] == request_id:
                self.task(expire())
            return deepcopy(flow.requests[request_id])
