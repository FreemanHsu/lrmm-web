"""Unique gold intent; actual BE plus already reduced F8/0B, never retries.

Mixin order: Gold -> Purchase -> Item -> Storage. The host applies BE to world
before observe_storage_gold, includes gold_update in StorageSession's deltas,
and checks continuity after every current-client packet. Full replacement 68
must recover the pending operation before installing a new snapshot.
"""
import asyncio
from copy import deepcopy

from client import ProtocolError
from storage import storage_gold_request
from storage_gold import GOLD_CAP, StorageGoldTransfer
from storage_session import _id, _int

SEND_TIMEOUT = REPLY_TIMEOUT = 3
FIELDS = {'epoch', 'request_id', 'session_id', 'generation', 'revision',
          'direction', 'amount', 'expected_gold', 'expected_stored_gold'}


class StorageGoldSession:
    def init_storage_session(self):
        super().init_storage_session()
        self.storage_gold_pending = None
        self.storage_gold_requests = {}
        self._storage_gold_result = None
        self._storage_gold_character = None

    def reset_storage_entry(self):
        self._finish_storage_gold(self.storage_gold_pending, abnormal=True)
        previous = deepcopy(self._storage_gold_result)
        character = self._storage_gold_character
        super().reset_storage_entry()
        if character is not None and character == self._purchase_character() and previous:
            self._storage_gold_result = dict(previous, prior_session=True)
            self._storage_gold_character = character
        self._publish_storage_gold()

    def storage_gold_operation_view(self):
        result = self._storage_gold_result
        if (self._storage_gold_character != self._purchase_character()
                or result is not None and result['epoch'] != self.epoch
                and result.get('prior_session') is not True):
            return None
        return deepcopy(result)

    def storage_gold_operations_view(self):
        character = self._purchase_character()
        return [deepcopy(row['result']) for row in self.storage_gold_requests.values()
                if row['character'] == character and row['result']['epoch'] == self.epoch]

    def _publish_storage_gold(self, operation=None):
        if operation is not None:
            result = dict(operation['pure'].public(), **operation['metadata'])
            operation['receipt']['result'] = deepcopy(result)
            # Keep the sealed old receipt for a later same-character reset,
            # even if the host has already replaced world/client. Do not emit
            # that old operation into the replacement stream.
            if self.storage_gold_pending is operation:
                self._storage_gold_result = result
                self._storage_gold_character = operation['character']
            context = operation['context']
            if (self.epoch != context[0] or self.client is not context[1]
                    or self.world is not context[2]
                    or operation['character'] != self._purchase_character()):
                return
        view = self.storage_gold_operation_view()
        if view is not None:
            self.emit('storage_gold_operation', operation=view)

    def _gold_current(self, operation):
        # Character drift is checked inside continuity, so it triggers recovery
        # of this connection instead of silently abandoning an active intent.
        return (operation is not None and self.storage_gold_pending is operation
                and self._storage_current(operation['context']))

    def _finish_storage_gold(self, operation, abnormal=False):
        if operation is None or self.storage_gold_pending is not operation:
            return
        if abnormal:
            operation['pure'].finish('unconfirmed')
        self._publish_storage_gold(operation)
        self.storage_gold_pending = None

    def invalidate_storage_phase(self):
        self._finish_storage_gold(self.storage_gold_pending, abnormal=True)
        return super().invalidate_storage_phase()

    def invalidate_storage_npc(self, key):
        operation = self.storage_gold_pending
        if self._gold_current(operation) and key == operation['metadata']['npc_key']:
            self._recover_storage(operation['context'], operation)
        return super().invalidate_storage_npc(key)

    def check_storage_idle(self):
        super().check_storage_idle()
        if self.storage_gold_pending is not None:
            raise ValueError('请等待仓库金币结果同步，不要重复存取')

    def _recover_storage(self, context, pending=None):
        operation = self.storage_gold_pending
        if operation is None:
            # Purchase owns its own opaque token; delegate before applying the
            # gold/read token filter, including full-68 and timeout recovery.
            return super()._recover_storage(context, pending)
        if pending is not None and pending is not operation and pending is not self.storage_pending:
            return False  # An expired read/other operation cannot revoke this owner.
        if pending is operation and operation is not None and not self._gold_current(operation):
            return False
        if (self._storage_current(context) and operation is not None
                and operation['context'] is context):
            self._finish_storage_gold(operation, abnormal=True)
            if pending is operation:
                pending = None
        return super()._recover_storage(context, pending)

    def _gold_assets(self):
        self._purchase_snapshot()
        # The production host projects stable pet ownership/origin/equipment
        # through this existing hook; dynamic pet HP/MP are deliberately absent.
        owner_current = getattr(self, '_owner_pet_current', None)
        if owner_current is not None and not owner_current():
            raise ValueError('请等待宠物资产完整同步')
        assets = deepcopy(self._storage_item_assets())
        if 'pets' not in assets:
            raise ValueError('金币存取需要完整稳定宠物资产投影')
        assets.pop('gold', None)
        return dict(inventory=deepcopy(self.world['inventory']), stable=assets)

    def _gold_preflight(self, obj, context):
        self._storage_target(context, self.storage_npc_key, self.storage_resource)
        self._gold_assets()
        state = self.storage_state
        if (self.storage_closed or self.storage_uncertain or state is None
                or not state.complete or state.catalog is None or state.catalog['unowned'] != 0
                or state.epoch != self.epoch or state.generation != self.storage_generation
                or state.npc_key != self.storage_npc_key or state.resource != self.storage_resource
                or obj['session_id'] != self.storage_session_id
                or obj['generation'] != self.storage_generation or obj['revision'] != state.revision
                or obj['expected_gold'] != self.world['player'].get('gold')
                or obj['expected_stored_gold'] != state.catalog['stored_gold']):
            raise ValueError('仓库目录或金币已变化，请重新确认')

    def _gold_stable(self, operation, event=None):
        self._storage_target(operation['context'], operation['metadata']['npc_key'],
                             operation['metadata']['npc_resource'])
        state, meta = self.storage_state, operation['metadata']
        public = operation['pure'].public()
        catalog = deepcopy(operation['catalog'])
        catalog['stored_gold'] = (public['expected_stored_gold_after']
                                 if public['stored_gold_observed'] else public['stored_gold_before'])
        revision = operation['revision']
        if event is not None and event.get('kind') == 'gold_update':
            # StorageSession has already applied this exact authoritative delta.
            # Permit only this one revision and balance, no unrelated drift.
            catalog['stored_gold'] = event['stored_gold']
            revision += 1
        if (operation['character'] != self._purchase_character()
                or self.storage_session_id != meta['session_id']
                or self.storage_generation != meta['generation']
                or self.storage_closed or self.storage_uncertain
                or state is not operation['state'] or not state.complete
                or state.epoch != meta['epoch'] or state.generation != meta['generation']
                or state.npc_key != meta['npc_key'] or state.resource != meta['npc_resource']
                or state.revision != revision or state.catalog != catalog
                or state.item_details != operation['details']
                or self._gold_assets() != operation['assets']):
            raise ValueError('仓库金币存取期间身份或资产已变化')

    def check_storage_gold_continuity(self):
        operation = self.storage_gold_pending
        if not self._gold_current(operation):
            return
        try:
            self._gold_stable(operation)
            public = operation['pure'].public()
            expected = public['expected_gold_after'] if public['gold_observed'] else public['gold_before']
            if self.world['player'].get('gold') != expected:
                raise ValueError('金币变化缺少当前BE证据')
        except (ValueError, NotImplementedError, KeyError, TypeError):
            self._recover_storage(operation['context'], operation)

    def observe_storage(self, body, t):
        operation = self.storage_gold_pending
        if self._gold_current(operation) and self.skill_rx_seq <= operation['last_rx']:
            return  # Exclude stale packets before parsing or state reduction.
        return super().observe_storage(body, t)

    def _gold_observation(self, operation, event=None, gold=None):
        if not self._gold_current(operation):
            return None
        if self.skill_rx_seq <= operation['last_rx']:
            return True
        try:
            if operation['barrier'] is None:
                raise ValueError('金币存取尚未实际发送')
            if self.storage_item_pending is not None or self.storage_purchase_pending is not None:
                raise ValueError('共享仓库回包归属不唯一')
            self._gold_stable(operation, event)
            if event is not None:
                if event.get('kind') not in ('gold_update', 'item_refusal'):
                    raise ValueError('金币存取期间收到不相关仓库回包')
                public = operation['pure'].public()
                expected = public['expected_gold_after'] if public['gold_observed'] else public['gold_before']
                if self.world['player'].get('gold') != expected:
                    raise ValueError('金币变化缺少当前BE证据')
                outcome = operation['pure'].observe_reply(event, self.skill_rx_seq)
            else:
                if type(gold) is not int or self.world['player'].get('gold') != gold:
                    raise ValueError('BE尚未应用到真实世界')
                outcome = operation['pure'].observe_gold(gold, self.skill_rx_seq)
            operation['last_rx'] = self.skill_rx_seq
            operation['revision'] = self.storage_state.revision
        except (ValueError, NotImplementedError, KeyError, TypeError):
            self._recover_storage(operation['context'], operation)
            return True
        if outcome is None:
            self._publish_storage_gold(operation)
        elif outcome in ('confirmed', 'rejected'):
            self._finish_storage_gold(operation)
        else:
            self._recover_storage(operation['context'], operation)
        return True

    def observe_storage_operation(self, event):
        operation = self.storage_gold_pending
        if operation is not None:
            # F8/05 is shared. Never let purchase/item consume a gold refusal.
            return self._gold_observation(operation, event=deepcopy(event))
        return super().observe_storage_operation(event)

    def observe_storage_gold(self, value):
        return self._gold_observation(self.storage_gold_pending, gold=value)

    async def transfer_storage_gold(self, obj):
        async with self.request_lock:
            if type(obj) is not dict or set(obj) != FIELDS:
                raise ValueError('无效仓库金币确认字段')
            obj = deepcopy(obj)
            for field in ('epoch', 'generation', 'revision'):
                _int(obj[field], 0, 2**53 - 1)
            for field in ('request_id', 'session_id'):
                _id(obj[field])
            if type(obj['direction']) is not str or obj['direction'] not in ('deposit', 'withdraw'):
                raise ValueError('无效仓库金币方向')
            _int(obj['amount'], 1, GOLD_CAP)
            _int(obj['expected_gold'], 0, GOLD_CAP)
            _int(obj['expected_stored_gold'], 0, GOLD_CAP)
            if obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化')
            cached = self.storage_gold_requests.get(obj['request_id'])
            if cached is not None:
                if cached['intent'] != obj or cached['character'] != self._purchase_character():
                    raise ValueError('金币存取编号已用于不同确认')
                return deepcopy(cached['result'])
            self.check_storage_idle()
            if len(self.storage_gold_requests) >= 256:
                raise ValueError('仓库金币请求已达上限，请重新入图')
            context = self._storage_context
            self._gold_preflight(obj, context)
            state = self.storage_state

            def model(barrier):
                return StorageGoldTransfer(obj['request_id'], obj['direction'], obj['amount'],
                    obj['expected_gold'], obj['expected_stored_gold'], barrier)

            receipt = dict(intent=obj, character=self._purchase_character())
            operation = dict(pure=model(self.skill_rx_seq), receipt=receipt, context=context,
                character=receipt['character'], state=state, catalog=deepcopy(state.catalog),
                details=deepcopy(state.item_details), assets=self._gold_assets(),
                barrier=None, last_rx=self.skill_rx_seq, revision=state.revision,
                metadata=dict(epoch=self.epoch, session_id=self.storage_session_id,
                    generation=self.storage_generation, revision=state.revision,
                    npc_key=self.storage_npc_key, npc_resource=self.storage_resource))
            self.storage_gold_requests[obj['request_id']] = receipt
            self.storage_gold_pending = operation
            self._publish_storage_gold(operation)

            def guard():
                if not self._gold_current(operation):
                    return False
                try:
                    super(StorageGoldSession, self).check_storage_idle()
                    self._gold_preflight(obj, context)
                    self._gold_stable(operation)
                except (ValueError, NotImplementedError, KeyError, TypeError):
                    return False
                operation['barrier'] = operation['last_rx'] = self.skill_rx_seq
                self._storage_last_rx = max(self._storage_last_rx, self.skill_rx_seq)
                operation['pure'] = model(self.skill_rx_seq)
                return True

            try:
                await asyncio.wait_for(context[1].send_guarded(storage_gold_request(
                    int(operation['metadata']['npc_key'][2:]),
                    1 if obj['direction'] == 'deposit' else 2, obj['amount']), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, ValueError, TimeoutError, asyncio.CancelledError) as error:
                if self._gold_current(operation):
                    self._recover_storage(context, operation)
                else:
                    self._finish_storage_gold(operation, abnormal=True)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._storage_current(context):
                # Seal only the old token, never abort or publish into a new owner.
                self._finish_storage_gold(operation, abnormal=True)
                return deepcopy(receipt['result'])

            async def expire():
                await asyncio.sleep(REPLY_TIMEOUT)
                if self._gold_current(operation):
                    self._recover_storage(context, operation)

            if self._gold_current(operation):
                self.task(expire())
            return deepcopy(receipt['result'])
