"""Ordinary single-item sale service and evidence window; no optimistic assets.

The owner dispatches mode-one 9C separately, supplies actual owner inventory
before/after for 85/68/BE/8A/8B, and checks continuity after every packet.
Trusted current item profiles are injected internally, never supplied by HTTP.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from movement_guard import reported_near
from owner_pet_session import _rows
from pet_summon_session import SAFE_INTEGER, strict_equal
from pet_revive_scroll import _inventory
from shop_purchase_session import ShopPurchaseSession
from shop_sale import SaleIntent, sale_offer, sale_offer_request
from shop_session import POLICY
from shop_towns import SELLERS

SEND_TIMEOUT = REPLY_TIMEOUT = 3
REQUIRED = frozenset((0x66, 0x68, 0x4a, 0x46, 0x44, 0xce))
PRICES = {item: 550 if item < 5908 else 825 for item in range(5904, 5911)}
PRICES[5917] = 2750  # T1797 separately observed ordinary silver-bell gloves.
PROFILE_FIELDS = {'item', 'base_price', 'max_count', 'duration', 'duration_type',
                  'restrict_type', 'price_profile'}


class ShopSaleSession(ShopPurchaseSession):
    def init_shop_purchase(self):
        self.shop_sale_pending = None
        self.shop_sale_requests = {}
        self.shop_sale_operation = None
        self.last_shop_sale_operation = None
        self._last_shop_sale_character = None
        self._sale_context = None
        self._new_sale_service()
        super().init_shop_purchase()

    def _new_sale_service(self):
        self.shop_sale_session = {'pending': None, 'offer': None, 'uncertain': False}
        self._sale_open_requests = {}
        self._sale_open = None
        self._sale_revision = 0

    def reset_shop_purchase_entry(self):
        self.invalidate_shop_sale()
        self.shop_sale_requests = {}
        previous = self.last_shop_sale_operation
        character = self.world['player'].get('name')
        self.shop_sale_operation = (
            {**deepcopy(previous), 'prior_session': True}
            if previous and type(character) is str and character
            and character == self._last_shop_sale_character else None)
        super().reset_shop_purchase_entry()
        self._new_sale_service()
        self._sale_context = (self.epoch, self.client, self.world,
                              getattr(self.client, 'zone', None), self.entry_generation)
        self._publish_sale_service()

    def _sale_owned(self, context):
        return (context is not None and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3])

    def _sale_current(self, context):
        return (self._sale_owned(context) and self._sale_context is context
                and self.entry_generation == context[4])

    def _sale_operation_current(self, operation):
        return (operation is not None and self._sale_current(operation['context'])
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def invalidate_shop_purchase(self):
        self.invalidate_shop_sale()
        super().invalidate_shop_purchase()

    def invalidate_shop_sale(self):
        operation = self.shop_sale_pending
        if operation is not None:
            self._finish_sale(operation)
            # set_phase revokes entry/owner before this explicit lifecycle hook.
            # Preserve the terminal public receipt in the same world only.
            if (self._sale_owned(operation['context'])
                    and not strict_equal(self.shop_sale_operation, operation['receipt']['result'])):
                self.shop_sale_operation = deepcopy(operation['receipt']['result'])
                self.emit('shop_sale_operation', operation=deepcopy(self.shop_sale_operation))
        opened = self._sale_open
        if opened is not None and self.shop_sale_session['pending'] is not None:
            opened['receipt']['result']['status'] = 'unconfirmed'
        self.shop_sale_session.update(pending=None, offer=None, uncertain=True)
        self._sale_open = None
        self._sale_context = None

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        if (self.shop_sale_pending is not None or self.shop_sale_session['pending'] is not None
                or self.shop_sale_session['uncertain']):
            raise ValueError('请等待出售结果重新同步；不要重复提交')

    def invalidate_shop_purchase_npc(self, key):
        super().invalidate_shop_purchase_npc(key)
        opened = self._sale_open
        if opened is None or key != opened['key'] or not self._sale_current(opened['context']):
            return
        if self.shop_sale_pending is not None or self.shop_sale_session['pending'] is not None:
            self._recover_sale(opened['context'])
        else:
            self.shop_sale_session['offer'] = None
            self._sale_open = None
            self._publish_sale_service()

    def shop_sale_session_view(self):
        state = deepcopy(self.shop_sale_session)
        if state['offer'] is not None:
            current = self._sale_quotes(state['offer'])
            state['offer']['quotes'] = [q for q in state['offer']['quotes'] if q in current]
        return state

    def shop_sale_operation_view(self):
        result = self.shop_sale_operation
        return (deepcopy(result) if result and
                (result['epoch'] == self.epoch or result.get('prior_session') is True) else None)

    def shop_sale_operations_view(self):
        return [deepcopy(receipt['result']) for receipt in self.shop_sale_requests.values()
                if receipt['result']['epoch'] == self.epoch]

    def _publish_sale_service(self, result=None):
        self.emit('shop_sale_session', state=self.shop_sale_session_view(), result=deepcopy(result))

    def _publish_sale(self, operation):
        if self._sale_operation_current(operation):
            self.shop_sale_operation = deepcopy(operation['receipt']['result'])
            self.emit('shop_sale_operation', operation=deepcopy(self.shop_sale_operation))

    def _finish_sale(self, operation, status='unconfirmed'):
        if operation['receipt']['result']['status'] != 'pending':
            return
        if status in ('conflict', 'unconfirmed'):
            operation['pure'].finish(status)
        operation['receipt']['result'] = {**operation['pure'].public(), **operation['metadata']}
        self._publish_sale(operation)
        # Explicit lifecycle invalidation may follow entry_generation/owner
        # invalidation. Retain history only while this is still our reservation.
        if self.shop_sale_pending is operation:
            self.last_shop_sale_operation = deepcopy(operation['receipt']['result'])
            self._last_shop_sale_character = operation['character']
            self.shop_sale_pending = None
        if status in ('conflict', 'unconfirmed') and self._sale_operation_current(operation):
            self.shop_sale_session.update(offer=None, uncertain=True)
            self._publish_sale_service()

    def _recover_sale(self, context):
        if (not self._sale_current(context) or self._sale_open is None
                or self.owner_pet_context is not self._sale_open['owner_context']
                or not self._owner_pet_current()):
            return
        operation = self.shop_sale_pending
        if operation is not None:
            self._finish_sale(operation)
        opened = self._sale_open
        result = None
        if opened is not None and self.shop_sale_session['pending'] is not None:
            opened['receipt']['result']['status'] = 'unconfirmed'
            result = opened['receipt']['result']
        self.shop_sale_session.update(pending=None, offer=None, uncertain=True)
        self._publish_sale_service(result)
        self.set_phase('reconnecting', reason='Shop sale requires authoritative resync')
        if self._sale_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    def _shop_sale_profile(self, item):
        """Override with a trusted CURRENT profile matching PROFILE_FIELDS, or None."""
        return None

    def _sale_profile(self, item):
        profile = self._shop_sale_profile(item)
        if (type(profile) is not dict or set(profile) != PROFILE_FIELDS
                or any(type(profile[field]) is not int for field in PROFILE_FIELDS - {'price_profile'})
                or profile['item'] != item or profile['base_price'] != PRICES.get(item)
                or profile['max_count'] != 0 or profile['duration'] != 0
                or profile['duration_type'] != 0 or not 0 <= profile['restrict_type'] <= 65535
                or profile['restrict_type'] & 1
                or type(profile['price_profile']) is not str or not profile['price_profile'].strip()):
            return None
        return deepcopy(profile)

    def _sale_quotes(self, parsed):
        if parsed['sell_type'] != 2:
            return []
        quotes = []
        for item in PRICES:
            profile = self._sale_profile(item)
            if profile is not None:
                revenue = profile['base_price'] * parsed['sell_ratio'] // 100
                if revenue > 0:
                    quotes.append(dict(item=item, quantity=1, base_price=profile['base_price'],
                                       sell_ratio=parsed['sell_ratio'], revenue=revenue))
        return quotes

    def _sale_ready(self):
        w = self.world
        if (not self._sale_current(self._sale_context) or self.phase != 'online'
                or self.ready is not True or self.loaded is not True or not w
                or self.pet_snapshot.complete is not True or not self._owner_pet_current()
                or w.get('pets_snapshot_complete') is not True
                or w.get('skills_snapshot_complete') is not True or not REQUIRED.issubset(self.seen)):
            raise ValueError('请等待角色、背包与宠物完整同步')
        p = w['player']
        if (type(p.get('hp')) is not int or type(p.get('max_hp')) is not int
                or not 0 < p['hp'] <= p['max_hp'] <= 65535 or p.get('status') == 1):
            raise ValueError('角色生命状态未知或已死亡')
        gc = self.gold_context
        if (gc is None or gc[0] != self.epoch or gc[1] is not self.client or gc[2] is not w
                or type(p.get('gold')) is not int or not 0 <= p['gold'] <= 4200000000):
            raise ValueError('请等待当前金币同步')
        _inventory(w['inventory'])
        snapshot = self.owner_pets.snapshot()
        if snapshot['retired'] or not strict_equal(_rows(snapshot['records']), w['pets']):
            raise ValueError('宠物完整状态不一致，请重新同步')
        return snapshot

    def _sale_other_idle(self):
        # Skip our own reserved sale, but retain every existing shared guard.
        super().check_shop_purchase_idle()
        self.check_skill_idle()
        self.check_pet_summon_idle()
        self.check_pet_revive_idle()
        self.check_starter_reward_idle()
        if (self.shop_session.pending is not None or self.shop_session.uncertain
                or self.pending is not None or self.world['combat']['target']
                or self.inventory_intent is not None or self.world['pickup_pending']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _sale_entity(self, key, captured=None):
        npc = int(key[2:])
        entity = self.world['entities'].get(key)
        if (not entity
                or type(entity.get('kind')) is not int or entity['kind'] != 5
                or type(entity.get('id')) is not int or entity['id'] != npc
                or type(entity.get('resource')) is not int or entity['resource'] not in SELLERS
                or self.world['map'] != POLICY[entity['resource']]['map']
                or captured is not None and entity['resource'] != captured.get('resource')
                or captured is not None and entity is not captured['entity']):
            raise ValueError('当前商人已离开或服务身份已变化')
        cell = entity.get('cell')
        motion = self.latest.get(0)
        if (not isinstance(cell, (list, tuple)) or len(cell) != 2
                or any(type(n) is not int for n in cell)
                or not 0 <= cell[0] < self.width or not 0 <= cell[1] < self.height
                or captured is not None and tuple(cell) != captured['cell']
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or not motion or motion.get('position_valid') is not True
                # 75 reports a movement segment, not an arrival acknowledgement.
                # The shared radius16 envelope keeps the entire possible path
                # in range; Stop need not produce a later C=T report.
                or not reported_near(motion, cell, 16, self.flags, self.width, self.height)):
            raise ValueError('请靠近商人并等待服务器位置确认')
        return entity

    def _sale_schema(self, obj, fields):
        if type(obj) is not dict or set(obj) != fields:
            raise ValueError('无效出售确认字段')
        if (type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                or not strict_equal(obj, obj)):
            raise ValueError('无效或过期的出售会话身份')
        if 'npc_key' in fields and (
                type(obj['npc_key']) is not str
                or re.fullmatch(r'5:(0|[1-9][0-9]?)', obj['npc_key']) is None
                or int(obj['npc_key'][2:]) > 63
                or type(obj['expected_resource']) is not int or obj['expected_resource'] not in SELLERS):
            raise ValueError('请选择当前城镇已核验的收购商人')

    def _sale_cached(self, table, obj):
        cached = table.get(obj['request_id'])
        if cached is not None:
            if not strict_equal(cached['intent'], obj):
                raise ValueError('出售编号已用于不同确认')
            return deepcopy(cached['result'])
        if len(table) >= 256:
            raise ValueError('本次入图出售请求已达上限，请重新登录')
        return None

    async def open_shop_sale(self, obj):
        async with self.request_lock:
            self._sale_schema(obj, {'epoch', 'request_id', 'npc_key', 'expected_resource'})
            if not self._sale_current(self._sale_context):
                raise ValueError('请等待重新入图')
            cached = self._sale_cached(self._sale_open_requests, obj)
            if cached is not None:
                return cached
            self.check_shop_idle()
            self._sale_ready()
            self._sale_other_idle()
            entity = self._sale_entity(obj['npc_key'])
            if entity['resource'] != obj['expected_resource']:
                raise ValueError('当前商人身份已变化')
            npc = int(obj['npc_key'][2:])
            # A finished buy catalog is local UI state, not a pending service.
            if self.shop_session.catalog is not None:
                self.shop_session.close()
                self._publish_shop()
            if self.pet_revive_flow.service is not None:
                self.pet_revive_flow.close()
                self._publish_pet_revive()
            result = dict(request_id=obj['request_id'], npc=npc, resource=entity['resource'], status='pending', closed=False)
            receipt = dict(intent=deepcopy(obj), result=deepcopy(result))
            opened = dict(receipt=receipt, context=self._sale_context, key=obj['npc_key'],
                          entity=entity, resource=entity['resource'], cell=tuple(entity['cell']), write_started=False,
                          owner_context=self.owner_pet_context, rx_floor=None)
            self._sale_open_requests[obj['request_id']] = receipt
            self._sale_open = opened
            self.shop_sale_session.update(pending=deepcopy(result), offer=None)
            self._publish_sale_service(result)

            def guard():
                if (not self._sale_current(opened['context']) or self._sale_open is not opened
                        or self.owner_pet_context is not opened['owner_context']
                        or self.shop_sale_session['pending'] is None):
                    return False
                try:
                    self._sale_ready()
                    self._sale_other_idle()
                    self._sale_entity(opened['key'], opened)
                except ValueError:
                    return False
                opened['rx_floor'] = self.skill_rx_seq
                opened['write_started'] = True
                return True

            try:
                await asyncio.wait_for(opened['context'][1].send_guarded(sale_offer_request(npc), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    receipt['result']['status'] = 'unconfirmed'
                    self._recover_sale(opened['context'])
                if isinstance(error, asyncio.CancelledError):
                    raise
            if (receipt['result']['status'] == 'pending'
                    and (not self._sale_current(opened['context'])
                         or self.owner_pet_context is not opened['owner_context'])):
                receipt['result']['status'] = 'unconfirmed'
            if receipt['result']['status'] == 'pending':
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._sale_open is opened and self.shop_sale_session['pending'] is not None:
                        self._recover_sale(opened['context'])
                self.task(expire())
            return deepcopy(receipt['result'])

    def receive_shop_sale_offer(self, payload):
        opened = self._sale_open
        if (opened is None or not self._sale_current(opened['context'])
                or self.shop_sale_session['pending'] is None or not opened['write_started']
                or self.skill_rx_seq <= opened['rx_floor']):
            return None
        parsed = sale_offer(payload)
        pending = self.shop_sale_session['pending']
        if parsed['npc'] != pending['npc']:
            return None
        try:
            self._sale_ready()
            self._sale_other_idle()
            if self.owner_pet_context is not opened['owner_context']:
                raise ValueError('Owner changed')
            self._sale_entity(opened['key'], opened)
        except ValueError:
            self._recover_sale(opened['context'])
            return None
        self._sale_revision += 1
        result = opened['receipt']['result']
        result.update(status='closed' if pending['closed'] else 'received', closed=pending['closed'])
        self.shop_sale_session['pending'] = None
        self.shop_sale_session['offer'] = (None if pending['closed'] else dict(
            parsed, request_id=result['request_id'], resource=opened['resource'], revision=self._sale_revision,
            quotes=self._sale_quotes(parsed)))
        self._publish_sale_service(result)
        return deepcopy(result)

    async def close_shop_sale(self, obj):
        async with self.request_lock:
            self._sale_schema(obj, {'epoch', 'request_id'})
            if not self._sale_current(self._sale_context):
                raise ValueError('请等待重新入图')
            active = self.shop_sale_session['pending'] or self.shop_sale_session['offer']
            if active and active['request_id'] != obj['request_id']:
                raise ValueError('旧出售窗口不能关闭新服务')
            self.shop_sale_session['offer'] = None
            if self.shop_sale_session['pending'] is not None:
                self.shop_sale_session['pending']['closed'] = True
            self._publish_sale_service()
            return {'closed': True}

    def close_shop_sale_for_handoff(self):
        """Root calls before opening another NPC service, after shared guards."""
        self.check_shop_purchase_idle()
        if self.shop_sale_session['offer'] is not None:
            self.shop_sale_session['offer'] = None
            self._sale_open = None
            self._publish_sale_service()

    def _sale_role(self):
        return {key: deepcopy(value) for key, value in self.world['player'].items() if key != 'gold'}

    def _sale_selection(self, obj, frozen=None):
        snapshot = self._sale_ready()
        self._sale_other_idle()
        opened, offer = self._sale_open, self.shop_sale_session['offer']
        if (opened is None or offer is None or self.shop_sale_session['uncertain']
                or offer['resource'] != obj['expected_resource'] or opened['resource'] != obj['expected_resource']
                or offer['sell_type'] != 2 or offer['request_id'] != obj['service_request_id']
                or offer['revision'] != obj['revision'] or obj['npc_key'] != opened['key']
                or self.owner_pet_context is not opened['owner_context']):
            raise ValueError('出售服务已变化，请重新读取')
        self._sale_entity(opened['key'], opened)
        inventory = self.world['inventory']
        gold = self.world['player']['gold']
        item = inventory['pocket'].get(str(obj['item_slot']))
        profile = self._sale_profile(item['item']) if item else None
        quote = next((q for q in self._sale_quotes(offer) if item and q['item'] == item['item']), None)
        role = self._sale_role()
        if (profile is None or quote is None or not strict_equal(quote, obj['expected_quote'])
                or quote not in offer['quotes'] or gold != obj['expected_gold']
                or not strict_equal(item, obj['expected_item'])
                or frozen is not None and (
                    not strict_equal(snapshot, frozen['snapshot'])
                    or not strict_equal(inventory, frozen['inventory'])
                    or not strict_equal(profile, frozen['profile'])
                    or not strict_equal(role, frozen['role'])
                    or not strict_equal(offer, frozen['offer']))):
            raise ValueError('物品、金币或出售报价已变化，请重新选择')
        return dict(snapshot=snapshot, inventory=deepcopy(inventory), profile=profile,
                    role=role, offer=deepcopy(offer))

    async def sell_shop_item(self, obj):
        async with self.request_lock:
            self._sale_schema(obj, {'epoch', 'request_id', 'npc_key', 'expected_resource',
                'service_request_id', 'revision', 'item_slot', 'expected_item', 'expected_gold', 'expected_quote'})
            if (type(obj['item_slot']) is not int or not 0 <= obj['item_slot'] < 80
                    or type(obj['revision']) is not int or not 0 < obj['revision'] <= SAFE_INTEGER
                    or type(obj['service_request_id']) is not str
                    or type(obj['expected_gold']) is not int or not 0 <= obj['expected_gold'] <= 4200000000
                    or type(obj['expected_item']) is not dict or type(obj['expected_quote']) is not dict):
                raise ValueError('无效出售源或报价')
            if not self._sale_current(self._sale_context):
                raise ValueError('请等待重新入图')
            cached = self._sale_cached(self.shop_sale_requests, obj)
            if cached is not None:
                return cached
            self.check_shop_idle()
            obj = deepcopy(obj)
            frozen = self._sale_selection(obj)
            offer = {key: frozen['offer'][key] for key in ('npc', 'mode', 'sell_type', 'sell_ratio')}

            def prepare():
                return SaleIntent(obj['request_id'], obj['epoch'], obj['item_slot'],
                    expected_item=obj['expected_item'], inventory=frozen['inventory'],
                    expected_gold=obj['expected_gold'], offer=offer,
                    base_price=frozen['profile']['base_price'], sequence=self.skill_rx_seq)

            pure = prepare()
            metadata = dict(npc_key=obj['npc_key'], npc_resource=obj['expected_resource'],
                            service_request_id=obj['service_request_id'], service_revision=obj['revision'])
            receipt = dict(intent=deepcopy(obj), result={**pure.public(), **metadata})
            operation = dict(frozen, pure=pure, receipt=receipt, metadata=metadata,
                context=self._sale_context, owner_context=self.owner_pet_context,
                character=self.world['player'].get('name'), write_started=False,
                observed_inventory=deepcopy(frozen['inventory']), observed_gold=obj['expected_gold'])
            self.shop_sale_pending = operation
            self.shop_sale_requests[obj['request_id']] = receipt
            self._publish_sale(operation)

            def guard():
                if not self._sale_operation_current(operation) or self.shop_sale_pending is not operation:
                    return False
                try:
                    self._sale_selection(receipt['intent'], operation)
                    operation['pure'] = prepare()
                except ValueError:
                    return False
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self._finish_sale(operation)
                    self._recover_sale(operation['context'])
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._sale_operation_current(operation):
                self._finish_sale(operation)
            if self.shop_sale_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if receipt['result']['status'] == 'pending':
                        self._finish_sale(operation)
                        self._recover_sale(operation['context'])
                self.task(expire())
            return deepcopy(receipt['result'])

    def observe_shop_sale(self, body, *, inventory_before, inventory_after, gold_before, gold_after):
        operation = self.shop_sale_pending
        if not self._sale_operation_current(operation):
            return
        if not operation['write_started']:
            return  # Actual send guard must revalidate the new full preimage.
        try:
            snapshot = self._sale_ready()
            if (not strict_equal(snapshot, operation['snapshot'])
                    or not strict_equal(self._sale_role(), operation['role'])):
                raise ValueError('Owner assets changed')
            status = operation['pure'].observe(body, self.epoch, self.skill_rx_seq,
                inventory_before=inventory_before, inventory_after=inventory_after,
                gold_before=gold_before, gold_after=gold_after)
        except ValueError:
            status = 'conflict'
        operation['observed_inventory'] = deepcopy(inventory_after)
        operation['observed_gold'] = gold_after
        if status:
            self._finish_sale(operation, status)
            if status in ('conflict', 'unconfirmed'):
                self._recover_sale(operation['context'])
        else:
            operation['receipt']['result'] = {**operation['pure'].public(), **operation['metadata']}
            self._publish_sale(operation)

    def check_shop_sale_continuity(self):
        opened = self._sale_open
        if opened is None or not self._sale_current(opened['context']):
            return
        operation = self.shop_sale_pending
        try:
            snapshot = self._sale_ready()
            self._sale_entity(opened['key'], opened)
            if self.owner_pet_context is not opened['owner_context']:
                raise ValueError('Owner context changed')
            if operation is not None and operation['write_started']:
                self._sale_other_idle()
                if (not strict_equal(snapshot, operation['snapshot'])
                        or not strict_equal(self._sale_role(), operation['role'])
                        or not strict_equal(self.world['inventory'], operation['observed_inventory'])
                        or self.world['player']['gold'] != operation['observed_gold']):
                    self._finish_sale(operation, 'conflict')
                    self._recover_sale(operation['context'])
        except ValueError:
            if operation is not None:
                self._finish_sale(operation, 'conflict')
                self._recover_sale(operation['context'])
            elif self.shop_sale_session['pending'] is not None:
                self._recover_sale(opened['context'])
            elif self.shop_sale_session['offer'] is not None:
                self.shop_sale_session['offer'] = None
                self._sale_open = None
                self._publish_sale_service()
