"""Bounded storage transfers using authoritative F8/85 evidence.

The host dispatches current-connection packets only, applies 85 before the
pocket hook, invalidates on replacement full 68, and projects the two views
into snapshots. This module never mutates inventory or retries a transfer.
"""
import asyncio
from copy import deepcopy

from client import ProtocolError
from gameplay import inventory_delta
from storage import storage_item_request
from storage_session import StorageSession, _id, _int
from storage_transfer import StorageTransfer, _records

SEND_TIMEOUT = REPLY_TIMEOUT = 3
FIELDS = {'epoch', 'request_id', 'session_id', 'generation', 'revision',
          'direction', 'source_slot', 'quantity', 'expected_source'}


class StorageItemSession(StorageSession):
    def init_storage_session(self):
        super().init_storage_session()
        self.storage_item_pending = None
        self.storage_item_requests = {}
        self.storage_item_operation = None
        self._storage_item_history = []
        self._storage_item_character = None

    def _storage_character(self):
        player = (self.world or {}).get('player', {})
        selected = getattr(self.client, 'character', {}) or {}
        name = player.get('name')
        slot = selected.get('slot')
        return ((slot, name, player.get('type'))
                if type(name) is str and name and selected.get('name') == name
                and type(slot) is int and 0 <= slot <= 255 else None)

    def reset_storage_entry(self):
        self._finish_storage_item('unconfirmed')
        history = deepcopy(self._storage_item_history)
        character = self._storage_item_character
        # Base reset invokes self.init_storage_session(), so preserve only
        # terminal receipts belonging to the exact selected character.
        super().reset_storage_entry()
        current = self._storage_character()
        if current is not None and current == character:
            self._storage_item_history = [dict(row, prior_session=True) for row in history]
            self._storage_item_character = character
            if history:
                self.storage_item_operation = deepcopy(self._storage_item_history[-1])

    def invalidate_storage_phase(self):
        self._finish_storage_item('unconfirmed')
        super().invalidate_storage_phase()

    def invalidate_storage_npc(self, key):
        operation = self.storage_item_pending
        if (operation is not None and key == operation['npc_key']
                and self._storage_current(operation['context'])):
            self._recover_storage_item(operation, 'unconfirmed')
            return
        super().invalidate_storage_npc(key)

    def check_storage_idle(self):
        super().check_storage_idle()
        if self.storage_item_pending is not None:
            raise ValueError('请等待仓库物品操作结果，不要重复存取')

    def _storage_item_policy(self, item_id):
        return False

    def _storage_stack_limit(self, item_id):
        """Internal trusted profile only; None retains the original path."""
        return None

    def storage_operation_view(self):
        return deepcopy(self.storage_item_operation)

    def storage_operations_view(self):
        rows = deepcopy(self._storage_item_history)
        if self.storage_item_pending is not None:
            rows.append(deepcopy(self.storage_item_operation))
        return rows

    def _publish_storage_item(self, operation):
        result = dict(operation['model'].public(), **operation['metadata'])
        operation['receipt']['result'] = deepcopy(result)
        context = operation['context']
        if (self.epoch == context[0] and self.client is context[1]
                and self.world is context[2] and self._storage_character() == operation['character']):
            self.storage_item_operation = deepcopy(result)
            self.emit('storage_operation', operation=deepcopy(result))
        return result

    def _finish_storage_item(self, status, operation=None):
        operation = operation or self.storage_item_pending
        if operation is None or self.storage_item_pending is not operation:
            return
        if status in ('unconfirmed', 'conflict'):
            operation['model'].finish(status)
        result = self._publish_storage_item(operation)
        self._storage_item_history.append(deepcopy(result))
        self._storage_item_history = self._storage_item_history[-256:]
        self._storage_item_character = operation['character']
        self.storage_item_pending = None

    def _recover_storage_item(self, operation, status='unconfirmed'):
        if self.storage_item_pending is not operation:
            return
        current = self._storage_current(operation['context'])
        self._finish_storage_item(status, operation)
        if current:
            self._recover_storage(operation['context'])

    def _recover_storage(self, context, pending=None):
        # An expired read timer cannot terminate a later economic reservation.
        if pending is not None and self.storage_pending is not pending:
            return False
        if self._storage_current(context):
            self._finish_storage_item('unconfirmed')
        return super()._recover_storage(context, pending)

    def _storage_item_before(self, obj):
        state = self.storage_state
        if (self.storage_closed or state is None or not state.complete
                or state.catalog is None or state.catalog['unowned'] != 0
                or obj['session_id'] != self.storage_session_id
                or obj['generation'] != self.storage_generation
                or obj['revision'] != state.revision
                or 0x68 not in getattr(self, 'seen', ())):
            raise ValueError('请等待完整背包和当前仓库目录重新同步')
        stored = state.item_details
        if set(stored) != set(state.catalog['items']):
            raise ValueError('请先读取所有仓库物品详情')
        for slot, row in stored.items():
            if {k: row[k] for k in ('slot', 'item', 'count')} != state.catalog['items'][slot]:
                raise ValueError('仓库详情已失效')
        pocket = self.world.get('inventory', {}).get('pocket')
        _records(pocket, 79)
        _records(stored, 59)
        source = (pocket if obj['direction'] == 'deposit' else stored).get(str(obj['source_slot']))
        if source != obj['expected_source']:
            raise ValueError('来源物品已变化，请重新选择')
        if self._storage_item_policy(source['item']) is not True:
            raise ValueError('此物品尚未完成原版可存资格核验')
        return pocket, stored, state.catalog['item_capacity']

    def _storage_item_assets(self):
        gold = self.world.get('player', {}).get('gold')
        _int(gold, 0, 4294967295)
        equipment = self.world.get('inventory', {}).get('equipment')
        _records(equipment, 14)
        return dict(gold=gold, equipment=equipment)

    def check_storage_item_continuity(self):
        """Host calls after every applied packet; HP/MP are not assets here."""
        operation = self.storage_item_pending
        if operation is None:
            return True
        if not self._storage_current(operation['context']):
            return False
        try:
            matches = self._storage_item_assets() == operation['assets']
        except (ValueError, KeyError, TypeError):
            matches = False
        if not matches:
            self._recover_storage_item(operation, 'conflict')
        return matches

    def _storage_item_observable(self, operation):
        if (operation is None or not self._storage_current(operation['context'])
                or self._storage_character() != operation['character']):
            return False
        if not operation['write_started']:
            self._recover_storage_item(operation)
            return False
        if self.skill_rx_seq <= operation['last_rx']:
            return False
        operation['last_rx'] = self.skill_rx_seq
        if not self.check_storage_item_continuity():
            return False
        try:
            self._storage_target(operation['context'], operation['npc_key'], operation['resource'])
        except (ValueError, NotImplementedError):
            self._recover_storage_item(operation)
            return False
        return True

    def _storage_item_outcome(self, operation, outcome):
        if outcome in ('unconfirmed', 'conflict'):
            self._recover_storage_item(operation, outcome)
        elif outcome:
            self._finish_storage_item(outcome, operation)
        else:
            self._publish_storage_item(operation)

    def observe_storage(self, body, t):
        operation = self.storage_item_pending
        if (operation is not None and self._storage_current(operation['context'])
                and self.skill_rx_seq <= operation['last_rx']):
            # The read-session barrier knows only read requests. Economic
            # barriers must also precede parsing and visible state reduction.
            return
        if operation is not None and not self.check_storage_item_continuity():
            return
        return super().observe_storage(body, t)

    def observe_storage_operation(self, event):
        operation = self.storage_item_pending
        if operation is None:
            return super().observe_storage_operation(event)
        if not self._storage_item_observable(operation):
            return True
        kind = event['kind']
        try:
            if kind in ('item_update', 'item_remove'):
                # The visible StorageState is invalidated by local close.
                # This private complete observer survives solely for receipts.
                state = operation['state']
                state.observe(event, epoch=operation['metadata']['epoch'],
                              generation=operation['metadata']['generation'])
                outcome = operation['model'].observe('store', state.item_details,
                    event['slot'], event['mode'], self.skill_rx_seq)
            elif kind == 'item_refusal':
                outcome = operation['model'].observe_refusal(event['raw_result'], self.skill_rx_seq)
            else:
                self._recover_storage_item(operation)
                return True
        except (ValueError, KeyError, TypeError):
            self._recover_storage_item(operation)
            return True
        self._storage_item_outcome(operation, outcome)
        return True

    def observe_storage_pocket(self, body):
        operation = self.storage_item_pending
        if not self._storage_item_observable(operation):
            return
        try:
            slot, item = inventory_delta(body)
            pocket = self.world['inventory']['pocket']
            if pocket.get(str(slot)) != item:
                raise ValueError('Pocket hook requires the applied packet')
            outcome = operation['model'].observe('pocket', pocket, slot,
                                                 body[2], self.skill_rx_seq)
        except (ValueError, KeyError, TypeError, IndexError):
            self._recover_storage_item(operation)
            return
        self._storage_item_outcome(operation, outcome)

    async def transfer_storage_item(self, obj):
        async with self.request_lock:
            if type(obj) is not dict or set(obj) != FIELDS:
                raise ValueError('无效仓库物品操作字段')
            obj = deepcopy(obj)
            for field in ('epoch', 'generation', 'revision'):
                _int(obj[field], 0, 2**53-1)
            if obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化')
            for field in ('request_id', 'session_id'):
                _id(obj[field])
            if type(obj['direction']) is not str or obj['direction'] not in ('deposit', 'withdraw'):
                raise ValueError('无效仓库存取方向')
            _int(obj['source_slot'], 0, 79 if obj['direction'] == 'deposit' else 59)
            _int(obj['quantity'], 1, 65535)
            _records({str(obj['source_slot']): obj['expected_source']},
                     79 if obj['direction'] == 'deposit' else 59)
            previous = self.storage_item_requests.get(obj['request_id'])
            if previous is not None:
                if previous['body'] != obj:
                    raise ValueError('仓库物品请求编号不能用于不同意图')
                return deepcopy(previous['result'])
            if len(self.storage_item_requests) >= 256:
                raise ValueError('仓库物品操作数量已达上限，请重新入图')
            self.check_storage_idle()
            context = self._storage_context
            key, resource = self.storage_npc_key, self.storage_resource
            self._storage_target(context, key, resource)
            before = self._storage_item_before(obj)
            assets = self._storage_item_assets()
            character = self._storage_character()
            if character is None:
                raise ValueError('角色身份尚未完整同步')
            stack_limit = self._storage_stack_limit(obj['expected_source']['item'])
            model = StorageTransfer(obj['request_id'], obj['direction'], obj['source_slot'],
                                    obj['quantity'], *before, self.skill_rx_seq, stack_limit=stack_limit)
            receipt = {'body': obj, 'result': None}
            operation = dict(model=model, receipt=receipt, context=context,
                character=character, npc_key=key, resource=resource,
                state=deepcopy(self.storage_state), before=deepcopy(before),
                assets=deepcopy(assets), stack_limit=stack_limit,
                write_started=False, last_rx=self.skill_rx_seq,
                metadata=dict(epoch=self.epoch, session_id=self.storage_session_id,
                              generation=self.storage_generation))
            self.storage_item_pending = operation
            self.storage_item_requests[obj['request_id']] = receipt
            self._publish_storage_item(operation)

            def guard():
                if self.storage_item_pending is not operation:
                    return False
                try:
                    self._storage_target(context, key, resource)
                    current_limit = self._storage_stack_limit(obj['expected_source']['item'])
                    if (type(current_limit) is not type(stack_limit) or current_limit != stack_limit
                            or self._storage_character() != character
                            or self._storage_item_before(obj) != operation['before']
                            or self._storage_item_assets() != operation['assets']):
                        return False
                except (ValueError, NotImplementedError):
                    return False
                # Instantiate at the real transport write barrier, not enqueue.
                operation['model'] = StorageTransfer(obj['request_id'], obj['direction'],
                    obj['source_slot'], obj['quantity'], *operation['before'], self.skill_rx_seq,
                    stack_limit=operation['stack_limit'])
                operation['write_started'] = True
                operation['last_rx'] = self.skill_rx_seq
                return True

            payload = storage_item_request(int(key[2:]),
                1 if obj['direction'] == 'deposit' else 2, obj['source_slot'], obj['quantity'])
            try:
                await asyncio.wait_for(context[1].send_guarded(payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, ValueError, TimeoutError, asyncio.CancelledError) as error:
                self._recover_storage_item(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._storage_current(context):
                # Recovery may intentionally revoke this context. The caller
                # still receives its sealed receipt; new worlds get no writes.
                if self.storage_item_pending is operation:
                    self._finish_storage_item('unconfirmed', operation)
                return deepcopy(receipt['result'])

            async def expire():
                await asyncio.sleep(REPLY_TIMEOUT)
                if self._storage_current(context):
                    self._recover_storage_item(operation)

            if self.storage_item_pending is operation:
                self.task(expire())
            return deepcopy(receipt['result'])
