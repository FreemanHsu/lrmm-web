"""Explicit storage purchase, isolated F8/03 + applied BE evidence, no retry.

Cooperative mixin before StorageItemSession/StorageSession. The dispatcher must
apply BE to world first, call observe_storage_purchase_gold, and call
check_storage_purchase_continuity at the end of every current-client packet.
"""
import asyncio
from copy import deepcopy

from client import ProtocolError
from storage import storage_purchase_request
from storage_purchase import StoragePurchase
from storage_session import _id, _int

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class StoragePurchaseSession:
    def init_storage_session(self):
        super().init_storage_session()
        self.storage_purchase_pending = None
        self.storage_purchase_requests = {}
        self._storage_purchase_result = None
        self._storage_purchase_character = None

    def _purchase_character(self):
        player = (self.world or {}).get('player', {})
        selected = getattr(self.client, 'character', {}) or {}
        name = player.get('name')
        slot = selected.get('slot')
        if (type(name) is not str or not name or selected.get('name') != name
                or type(slot) is not int or not 0 <= slot <= 255):
            return None
        return (slot, name, player.get('type'))

    def reset_storage_entry(self):
        if self.storage_purchase_pending is not None:
            self._finish_storage_purchase(self.storage_purchase_pending, abnormal=True)
        previous = deepcopy(self._storage_purchase_result)
        character = self._storage_purchase_character
        super().reset_storage_entry()
        if character is not None and character == self._purchase_character() and previous:
            self._storage_purchase_result = dict(previous, prior_session=True)
            self._storage_purchase_character = character
        self._publish_storage_purchase()

    def storage_purchase_operation_view(self):
        result = self._storage_purchase_result
        if (self._storage_purchase_character != self._purchase_character()
                or result is not None and result['epoch'] != self.epoch
                and result.get('prior_session') is not True):
            return None
        return deepcopy(self._storage_purchase_result)

    def storage_purchase_operations_view(self):
        character = self._purchase_character()
        return [deepcopy(row['result']) for row in self.storage_purchase_requests.values()
                if row['character'] == character and row['result']['epoch'] == self.epoch]

    def _publish_storage_purchase(self, operation=None):
        if operation is not None:
            result = dict(operation['pure'].public(), **operation['metadata'])
            operation['receipt']['result'] = deepcopy(result)
            self._storage_purchase_result = result
            self._storage_purchase_character = operation['character']
        view = self.storage_purchase_operation_view()
        if view is not None:
            self.emit('storage_purchase_operation', operation=view)

    def _purchase_current(self, operation):
        return (operation is not None and self.storage_purchase_pending is operation
                and self._storage_current(operation['context'])
                and operation['character'] == self._purchase_character())

    def _finish_storage_purchase(self, operation, abnormal=False):
        if self.storage_purchase_pending is not operation:
            return
        pure = operation['pure']
        if abnormal:
            public = pure.public()
            pure.finish('conflict' if public['reply_observed'] or public['gold_observed']
                        else 'unconfirmed')
        self._publish_storage_purchase(operation)
        self.storage_purchase_pending = None
        if pure.public()['status'] == 'confirmed' and self._storage_current(operation['context']):
            # Even the successful wire reply carries the OLD capacities.
            self.storage_quote = None
            if self.storage_state is not None:
                self.storage_state.invalidate('closed')
            self._publish_storage()

    def invalidate_storage_phase(self):
        if self.storage_purchase_pending is not None:
            self._finish_storage_purchase(self.storage_purchase_pending, abnormal=True)
        return super().invalidate_storage_phase()

    def invalidate_storage_npc(self, key):
        operation = self.storage_purchase_pending
        if (self._purchase_current(operation)
                and key == operation['metadata']['npc_key']):
            self._recover_storage(operation['context'], operation)
        return super().invalidate_storage_npc(key)

    def check_storage_idle(self):
        super().check_storage_idle()
        if self.storage_purchase_pending is not None:
            raise ValueError('请等待仓库购买结果同步，不要重复购买')

    def _recover_storage(self, context, pending=None):
        operation = self.storage_purchase_pending
        if (self._storage_current(context) and operation is not None
                and operation['context'] is context
                and (pending is None or pending is operation)):
            self._finish_storage_purchase(operation, abnormal=True)
            if pending is operation:
                pending = None
        # Preserve another mixin's request token, including obsolete read timers.
        return super()._recover_storage(context, pending)

    def _purchase_snapshot(self):
        world = self.world
        player = (world or {}).get('player', {})
        hp, maximum = player.get('hp'), player.get('max_hp')
        inventory = (world or {}).get('inventory')
        if (0x68 not in self.seen or type(inventory) is not dict
                or type(inventory.get('pocket')) is not dict
                or type(inventory.get('equipment')) is not dict
                or world.get('pets_snapshot_complete') is not True
                or world.get('skills_snapshot_complete') is not True
                or type(hp) is not int or type(maximum) is not int
                or not 0 < hp <= maximum <= 65535 or player.get('status') == 1
                or self._purchase_character() is None):
            raise ValueError('请等待完整快照并确认角色存活')

    def _purchase_preflight(self, obj, context):
        self._storage_target(context, self.storage_npc_key, self.storage_resource)
        self._purchase_snapshot()
        state = self.storage_state
        if (self.storage_closed or self.storage_uncertain or state is None
                or not state.complete or state.catalog is None
                or state.epoch != self.epoch or state.generation != self.storage_generation
                or state.npc_key != self.storage_npc_key or state.resource != self.storage_resource
                or obj['session_id'] != self.storage_session_id
                or obj['generation'] != self.storage_generation
                or obj['revision'] != state.revision
                or obj['expected_quote'] != self.storage_quote
                or obj['expected_gold'] != self.world['player'].get('gold')):
            raise ValueError('仓库目录、报价或金币已变化，请重新确认')

    def _purchase_stable(self, operation):
        """Local hiding may revoke details/quote, never the private before-image."""
        self._storage_target(operation['context'], operation['metadata']['npc_key'],
                             operation['metadata']['npc_resource'])
        self._purchase_snapshot()
        if (self.storage_session_id != operation['metadata']['session_id']
                or self.storage_generation != operation['metadata']['generation']
                or self.storage_state is not operation['state']
                or self.storage_state.catalog != operation['catalog']
                or not self.storage_closed and (not self.storage_state.complete
                    or self.storage_state.revision != operation['metadata']['revision'])
                or self.world['inventory'] != operation['inventory']):
            raise ValueError('仓库购买期间资产或目录已变化')

    def check_storage_purchase_continuity(self):
        operation = self.storage_purchase_pending
        if not self._purchase_current(operation):
            return
        try:
            self._purchase_stable(operation)
            public = operation['pure'].public()
            expected = (public['expected_gold_after'] if public['gold_observed']
                        else public['gold_before'])
            if self.world['player'].get('gold') != expected:
                raise ValueError('金币变化缺少当前BE归属')
        except (ValueError, NotImplementedError):
            self._recover_storage(operation['context'], operation)

    def _purchase_observation(self, operation, event=None, gold=None):
        if not self._purchase_current(operation):
            return None
        barrier = operation['barrier']
        if barrier is not None and self.skill_rx_seq <= barrier:
            return True
        try:
            if barrier is None:
                raise ValueError('仓库购买尚未实际发送')
            self._purchase_stable(operation)
            if event is not None:
                if event['kind'] != 'purchase':
                    raise ValueError('仓库购买期间收到不相关回包')
                public = operation['pure'].public()
                expected = public['expected_gold_after'] if public['gold_observed'] else public['gold_before']
                if self.world['player'].get('gold') != expected:
                    raise ValueError('金币变化缺少BE证据')
                outcome = operation['pure'].observe_reply(event, self.skill_rx_seq)
            else:
                if type(gold) is not int or self.world['player'].get('gold') != gold:
                    raise ValueError('BE尚未应用到真实世界')
                outcome = operation['pure'].observe_gold(gold, self.skill_rx_seq)
        except (ValueError, NotImplementedError):
            self._recover_storage(operation['context'], operation)
            return True
        if outcome is None:
            self._publish_storage_purchase(operation)
        elif outcome in ('confirmed', 'rejected'):
            self._finish_storage_purchase(operation)
        else:
            self._recover_storage(operation['context'], operation)
        return True

    def observe_storage_operation(self, event):
        other = super().observe_storage_operation(deepcopy(event))
        operation = self.storage_purchase_pending
        if operation is None:
            return other
        handled = self._purchase_observation(operation, event=event)
        return other if handled is None else handled

    def observe_storage_purchase_gold(self, value):
        return self._purchase_observation(self.storage_purchase_pending, gold=value)

    async def purchase_storage(self, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id', 'session_id', 'generation', 'revision',
                      'expected_quote', 'expected_gold'}
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('无效仓库购买确认字段')
            obj = deepcopy(obj)
            for field in ('epoch', 'generation', 'revision'):
                _int(obj[field], 0, 2**53 - 1)
            for field in ('request_id', 'session_id'):
                _id(obj[field])
            _int(obj['expected_gold'], 0, 2**32 - 1)
            quote = obj['expected_quote']
            if type(quote) is not dict or set(quote) != {'request_id', 'current_state', 'price'}:
                raise ValueError('必须确认完整当前仓库报价')
            _id(quote['request_id'])
            _int(quote['current_state'], 0, 4)
            _int(quote['price'], 1, 2**32 - 1)
            if obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化')
            cached = self.storage_purchase_requests.get(obj['request_id'])
            if cached is not None:
                if cached['intent'] != obj or cached['character'] != self._purchase_character():
                    raise ValueError('购买编号已用于不同确认')
                return deepcopy(cached['result'])
            self.check_storage_idle()
            if len(self.storage_purchase_requests) >= 256:
                raise ValueError('仓库购买请求已达上限，请重新入图')
            context = self._storage_context
            self._purchase_preflight(obj, context)
            state = self.storage_state
            pure = StoragePurchase(obj['request_id'],
                {k: quote[k] for k in ('current_state', 'price')}, obj['expected_gold'],
                {k: state.catalog[k] for k in ('unowned', 'pet_capacity', 'item_capacity')},
                self.skill_rx_seq)
            receipt = dict(intent=obj, character=self._purchase_character())
            operation = dict(pure=pure, receipt=receipt, context=context,
                character=receipt['character'], state=state, catalog=deepcopy(state.catalog),
                inventory=deepcopy(self.world['inventory']), barrier=None,
                metadata=dict(epoch=self.epoch, session_id=self.storage_session_id,
                    generation=self.storage_generation, revision=state.revision,
                    npc_key=self.storage_npc_key, npc_resource=self.storage_resource))
            self.storage_purchase_requests[obj['request_id']] = receipt
            self.storage_purchase_pending = operation
            self._publish_storage_purchase(operation)

            def guard():
                if not self._purchase_current(operation):
                    return False
                try:
                    # Bypass only this reservation; all other cooperative gates run.
                    super(StoragePurchaseSession, self).check_storage_idle()
                    self._purchase_preflight(obj, context)
                    self._purchase_stable(operation)
                except (ValueError, NotImplementedError):
                    return False
                operation['barrier'] = self.skill_rx_seq
                # StorageSession decodes F8 before invoking our economic hook;
                # exclude even malformed pre-write packets at that outer gate.
                self._storage_last_rx = max(self._storage_last_rx, self.skill_rx_seq)
                operation['pure'] = StoragePurchase(obj['request_id'],
                    {k: quote[k] for k in ('current_state', 'price')}, obj['expected_gold'],
                    {k: operation['catalog'][k] for k in ('unowned', 'pet_capacity', 'item_capacity')},
                    operation['barrier'])
                return True

            try:
                await asyncio.wait_for(context[1].send_guarded(
                    storage_purchase_request(int(operation['metadata']['npc_key'][2:])), guard),
                    SEND_TIMEOUT)
            except (OSError, ProtocolError, ValueError, TimeoutError, asyncio.CancelledError) as error:
                recovered = False
                if self._purchase_current(operation):
                    recovered = self._recover_storage(context, operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
                if ((not recovered and not self._storage_current(context))
                        or self.epoch != context[0] or self.client is not context[1]
                        or self.world is not context[2]
                        or getattr(self.client, 'zone', None) is not context[3]):
                    raise ValueError('旧仓库购买已失效，不会重发') from error
                return deepcopy(receipt['result'])
            if not self._storage_current(context):
                raise ValueError('旧仓库购买已失效，不会重发')

            async def expire():
                await asyncio.sleep(REPLY_TIMEOUT)
                if self._purchase_current(operation):
                    self._recover_storage(context, operation)

            if self._purchase_current(operation):
                self.task(expire())
            return deepcopy(receipt['result'])
