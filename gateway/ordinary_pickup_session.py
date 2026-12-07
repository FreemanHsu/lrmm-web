"""Finite ordinary pickup adapter using the host's single inventory lock/IDs.

Host hooks: init_ordinary_pickup(); pickup_item(obj); after authoritative packet
reduction observe_ordinary_pickup(body), then check_ordinary_pickup_continuity().
Generic observe_inventory must skip OrdinaryPickup. finish_inventory must call
its finish for uncertainty and clear pickup_pending at any terminal. History
and entry reset remain host-owned. No old entry packet can complete a receipt.
"""
import asyncio
from copy import deepcopy

from bridge import now
from client import ProtocolError
from core_pickup import core_pickup_request
from gameplay import inventory_delta
from movement_guard import reported_near
from ordinary_pickup import OrdinaryPickup, DROP_FIELDS, check_drop, strict_equal

SEND_TIMEOUT = REPLY_TIMEOUT = 3
ASSET_REQUEST_CACHES = (
    'inventory_requests', 'equipment_requests', 'growth_requests',
    'pet_revive_payment_requests', 'pet_revive_scroll_requests', 'pet_summon_requests',
    'quest_action_requests', 'shop_purchase_requests', 'shop_sale_requests',
    'skill_allocation_requests', 'skill_learning_requests', 'skill_requests',
    '_evasion_requests', 'storage_gold_requests', 'storage_item_requests',
    'storage_pet_requests', 'storage_purchase_requests')


class OrdinaryPickupSession:
    def init_ordinary_pickup(self):
        self._ordinary_pickup_watch = None

    def retire_ordinary_pickup_watch(self):
        """Host calls when admitting ANY later asset intent, before its await."""
        watch = self._ordinary_pickup_watch
        if watch is not None and watch['pure'].status != 'pending':
            self._ordinary_pickup_watch = None

    def _ordinary_pickup_request_marker(self):
        # Request IDs persist when a compound reply immediately clears pending.
        # They identify a later intent even at the tail of its confirming packet.
        return tuple((name, frozenset(getattr(self, name, {}))) for name in ASSET_REQUEST_CACHES)

    def _ordinary_pickup_context(self):
        return (self.epoch, self.client, self.world, getattr(self.client, 'zone', None),
                self.entry_generation, self.owner_pet_context,
                self.inventory_history_owner(), self.world['player']['entity_id'])

    def _ordinary_pickup_current(self, watch):
        if watch is None or not self.world:
            return False
        c = watch['context']
        return (self.epoch == c[0] and self.client is c[1] and self.world is c[2]
                and getattr(self.client, 'zone', None) is c[3]
                and self.entry_generation == c[4] and self.owner_pet_context is c[5]
                and self.inventory_history_owner() == c[6]
                and self.world['player']['entity_id'] == c[7] and self._owner_pet_current())

    def _ordinary_pickup_assets(self):
        # Host's existing storage asset projection includes complete equipment,
        # gold and stable pet ownership/equipment; natural pet HP/MP may change.
        return dict(shared=deepcopy(self._storage_item_assets()),
                    skills=deepcopy(self.world['skills']), points=self.world['skill_points'],
                    quests=deepcopy(self.world.get('quests')))

    def _ordinary_pickup_preflight(self, expected, operation=None):
        self.check_skill_idle()
        self.check_shop_idle()
        if not self.ready or not self.world or not self.client or self.client.zone is None:
            raise ValueError('请等待重新入图')
        if (self.inventory_intent is not operation
                or any(key != str(expected['id']) or operation is None
                       for key in self.world['pickup_pending'])):
            raise ValueError('请等待物品操作结果同步')
        if self.dialog_session.pending is not None or self.dialog_session.uncertain:
            raise ValueError('请等待NPC对话同步')
        if (not {0x66, 0x68}.issubset(self.seen)
                or not self.world.get('pets_snapshot_complete')
                or not self.world.get('skills_snapshot_complete')
                or not self._owner_pet_current() or self.inventory_history_owner() is None):
            raise ValueError('请等待当前角色的完整资产快照')
        drop = self.world['drops'].get(str(expected['id']))
        if not drop or not strict_equal({k: drop.get(k) for k in DROP_FIELDS}, expected):
            raise ValueError('地面物品已变化，请重新选择')
        p = self.world['player']
        if type(p.get('hp')) is not int or p['hp'] <= 0 or p.get('status') == 1:
            raise ValueError('角色生命状态未就绪')
        if self.pending is not None or self.world['combat']['target']:
            raise ValueError('请先停止移动和战斗再拾取')
        if (not self.motion_proof or self.motion_attack_tainted
                or not reported_near(self.latest.get(0), expected['cell'], 1,
                                     self.flags, self.width, self.height)):
            raise ValueError('请靠近物品并等待服务器位置确认')

    def _ordinary_pickup_finish(self, watch, outcome, *, recover=False):
        pure = watch['pure']
        if outcome in ('unconfirmed', 'conflict'):
            pure.finish(outcome)
        watch['requests'][pure.request_id] = pure.public()
        # A captured old sender/timer must never publish into or close a new entry.
        if not self._ordinary_pickup_current(watch):
            return
        current = self.inventory_intent
        if current is pure:
            self.finish_inventory(pure.status)
            self.world['pickup_pending'].pop(str(pure.drop['id']), None)
        elif watch is self._ordinary_pickup_watch and current is None:
            # Terminal late contradictions preserve status, expose recovery.
            result = pure.public()
            self.remember_inventory_history(pure, result)
            self.inventory_requests[pure.request_id] = deepcopy(result)
            self.world['inventory_operation'] = deepcopy(result)
            self.emit('inventory_operation', operation=deepcopy(result))
        if recover and not watch['recovering']:
            watch['recovering'] = True
            self.reconcile_inventory()

    def _ordinary_pickup_active_watch(self):
        watch = self._ordinary_pickup_watch
        if not self._ordinary_pickup_current(watch):
            return None
        pure = watch['pure']
        if self.inventory_intent is not None and self.inventory_intent is not pure:
            self._ordinary_pickup_watch = None
            return None
        if pure.status != 'pending':
            if self._ordinary_pickup_request_marker() != watch['request_marker']:
                self._ordinary_pickup_watch = None
                return None
            receipt = self.world.get('inventory_operation') or {}
            if receipt.get('request_id') != pure.request_id:
                self._ordinary_pickup_watch = None
                return None
            try:
                self.check_skill_idle()
                self.check_shop_idle()
            except ValueError:
                self._ordinary_pickup_watch = None
                return None
        return watch

    async def pickup_item(self, obj):
        async with self.request_lock:
            # Preserve common action-gate feedback before fresh business checks.
            # An existing typed receipt remains readable without a new send.
            known = (type(obj) is dict and type(obj.get('request_id')) is str
                     and obj['request_id'] in self.inventory_requests)
            if not known:
                self.check_skill_idle(); self.check_shop_idle()
            if type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected'}:
                raise ValueError('请选择当前地面物品及完整版本')
            if type(obj['epoch']) is not int or obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化，请重新选择')
            check_drop(obj['expected'])
            expected = deepcopy(obj['expected'])
            rid = obj['request_id']
            # Validate IDs before lookup (also rejects unhashable values).
            import re
            if type(rid) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', rid) is None:
                raise ValueError('无效拾取操作编号')
            cached = self.inventory_requests.get(rid)
            if cached is not None:
                if cached.get('kind') != 'pickup_item' or not strict_equal(cached.get('drop'), expected):
                    raise ValueError('操作编号已用于另一请求')
                return deepcopy(cached)
            self._ordinary_pickup_preflight(expected)
            if len(self.inventory_requests) >= 256:
                raise ValueError('本次会话操作较多，请重新入图')
            pure = OrdinaryPickup(rid, expected, self.world['inventory']['pocket'],
                                  self.world['player']['entity_id'], sequence=self.skill_rx_seq)
            watch = dict(pure=pure, context=self._ordinary_pickup_context(),
                         requests=self.inventory_requests,
                         assets=self._ordinary_pickup_assets(),
                         inventory=deepcopy(self.world['inventory']),
                         write_started=False, recovering=False)
            self._ordinary_pickup_watch = watch
            self.inventory_intent = pure
            self.world['pickup_pending'][str(expected['id'])] = now()
            self.start_inventory_history(pure)
            result = pure.public()
            self.inventory_requests[rid] = deepcopy(result)
            watch['request_marker'] = self._ordinary_pickup_request_marker()
            self.world['inventory_operation'] = deepcopy(result)
            self.emit('inventory_operation', operation=deepcopy(result))

            def guard():
                if (watch['write_started'] or not self._ordinary_pickup_current(watch)
                        or self.inventory_intent is not pure or pure.status != 'pending'):
                    return False
                try:
                    self._ordinary_pickup_preflight(expected, pure)
                    if (not strict_equal(self.world['inventory'], watch['inventory'])
                            or not strict_equal(self._ordinary_pickup_assets(), watch['assets'])):
                        return False
                except (ValueError, KeyError, TypeError):
                    return False
                pure.last_sequence = self.skill_rx_seq
                watch['write_started'] = True
                return True

            try:
                await asyncio.wait_for(watch['context'][1].send_guarded(
                    core_pickup_request(expected['id']), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, ValueError, TimeoutError, asyncio.CancelledError) as error:
                if pure.status == 'pending':
                    self._ordinary_pickup_finish(watch, 'unconfirmed', recover=True)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._ordinary_pickup_current(watch):
                self._ordinary_pickup_finish(watch, 'unconfirmed')
                return pure.public()
            if pure.status == 'pending':
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._ordinary_pickup_current(watch) and self.inventory_intent is pure and pure.status == 'pending':
                        self._ordinary_pickup_finish(watch, 'unconfirmed', recover=True)
                self.task(expire())
            return deepcopy(self.inventory_requests[rid])

    def observe_ordinary_pickup(self, body):
        """One call per current packet AFTER world reduction; no synthetic ACKs."""
        watch = self._ordinary_pickup_active_watch()
        if watch is None:
            return
        pure = watch['pure']
        if not watch['write_started']:
            # Pre-write packets cannot count; the actual guard will revalidate.
            return
        if self.skill_rx_seq <= pure.last_sequence:
            return
        op = body[0]
        outcome = None
        try:
            if pure.status == 'pending' and not strict_equal(self._ordinary_pickup_assets(), watch['assets']):
                self._ordinary_pickup_finish(watch, 'conflict', recover=True)
                return
            if pure.status == 'pending' and op not in (0x85, 0x68):
                if pure.check_inventory(self.world['inventory']['pocket']) is not None:
                    self._ordinary_pickup_finish(watch, 'conflict', recover=True)
                    return
            if op == 0x85:
                slot, _ = inventory_delta(body)
                outcome = pure.observe_inventory(self.world['inventory']['pocket'], slot,
                                                 sequence=self.skill_rx_seq)
            elif op == 0x87 and len(body) == 5:
                actor, drop = int.from_bytes(body[1:3], 'little'), int.from_bytes(body[3:], 'little')
                outcome = pure.observe_pickup(actor >> 13, actor & 8191, drop,
                                              sequence=self.skill_rx_seq)
            elif op == 0x86 and len(body) == 1:
                outcome = pure.observe_rejection(attributed=self.inventory_intent is pure,
                                                 sequence=self.skill_rx_seq)
            elif op == 0x68 and pure.status == 'pending':
                outcome = pure.finish('unconfirmed', 'full_snapshot_is_not_ack')
            elif op in (0x70, 0x71, 0x77):
                current = self.world['drops'].get(str(pure.drop['id']))
                reused = current is not None and not strict_equal(
                    {k: current.get(k) for k in DROP_FIELDS}, pure.drop)
                if pure.status == 'pending' and (reused or current is None and not pure.own_pickup_observed):
                    outcome = pure.invalidate_drop(reused=reused)
                elif pure.status != 'pending' and reused:
                    self._ordinary_pickup_watch = None
                    return
            if outcome is not None or pure.recovery_required:
                self._ordinary_pickup_finish(watch, pure.status, recover=pure.recovery_required)
        except (ValueError, KeyError, TypeError):
            self._ordinary_pickup_finish(watch, 'conflict', recover=True)

    def check_ordinary_pickup_continuity(self):
        watch = self._ordinary_pickup_active_watch()
        if watch is None or not watch['write_started'] or watch['pure'].status != 'pending':
            return True
        pure = watch['pure']
        try:
            outcome = pure.check_inventory(self.world['inventory']['pocket'])
            if not strict_equal(self._ordinary_pickup_assets(), watch['assets']):
                outcome = pure.finish('conflict', 'other_assets_changed')
            if outcome is not None or pure.recovery_required:
                self._ordinary_pickup_finish(watch, pure.status, recover=True)
                return False
        except (ValueError, KeyError, TypeError):
            self._ordinary_pickup_finish(watch, 'conflict', recover=True)
            return False
        return True
