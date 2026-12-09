"""Bounded warehouse reads; F8 has no native request/NPC correlation.

The host resets on complete 66, invalidates every non-online phase, dispatches
only packets from its current client, and owns shared-action/policy hooks.
No economic request, inventory mutation or automatic resend exists here.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from movement_guard import reported_near
from storage import (storage_event, storage_item_request, storage_list_request,
                     storage_quote_request, storage_pet_request)
from storage_pet import decode_storage_pet, matches_summary
from storage_state import StorageState


def _id(value):
    if type(value) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value) is None:
        raise ValueError('无效仓库请求编号')


def _int(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('无效仓库整数参数')


class StorageSession:
    def init_storage_session(self):
        self.storage_requests = {}
        self.storage_pending = None
        self.storage_state = None
        self.storage_quote = None
        self.storage_session_id = None
        self.storage_generation = 0
        self.storage_npc_key = self.storage_resource = None
        self.storage_uncertain = False
        self.storage_closed = True
        self._storage_context = None
        self._storage_last_rx = self.skill_rx_seq

    def reset_storage_entry(self):
        self.init_storage_session()
        self._storage_context = (self.epoch, self.client, self.world,
                                 getattr(self.client, 'zone', None), self.entry_generation)
        self._publish_storage()

    def _storage_current(self, context):
        return (context is not None and self._storage_context is context
                and self.epoch == context[0] and self.client is context[1]
                and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3]
                and self.entry_generation == context[4])

    def _storage_policy(self, resource, mapid):
        return False

    def check_storage_shared_idle(self):
        raise NotImplementedError('Warehouse shared-action guard requires its host')

    def observe_storage_operation(self, event):
        """After state reduction; non-None means an economic owner handled it."""
        return None

    def storage_session_view(self):
        return deepcopy(dict(session_id=self.storage_session_id,
            generation=self.storage_generation, npc_key=self.storage_npc_key,
            resource=self.storage_resource,
            state=self.storage_state.public() if self.storage_state else None,
            pending=self.storage_pending, quote=self.storage_quote,
            uncertain=self.storage_uncertain, closed=self.storage_closed))

    def _publish_storage(self, result=None):
        self.emit('storage_session', state=self.storage_session_view(), result=deepcopy(result))

    def _storage_hide(self, reason='closed'):
        self.storage_closed = True
        self.storage_quote = None
        if self.storage_state is not None:
            self.storage_state.invalidate(reason)
        if self.storage_pending is not None:
            self.storage_pending['closed'] = True

    def _storage_finish(self, status):
        pending = self.storage_pending
        if pending is None:
            return None
        result = self.storage_requests[pending['request_id']]['result']
        result['status'] = status
        self.storage_pending = None
        return deepcopy(result)

    def invalidate_storage_phase(self):
        result = self._storage_finish('unconfirmed')
        self._storage_hide('disconnected')
        self.storage_uncertain = True
        self._storage_context = None
        self._publish_storage(result)

    def check_storage_idle(self):
        if self.storage_pending is not None or self.storage_uncertain:
            raise ValueError('请等待仓库重新同步')

    def _recover_storage(self, context, pending=None):
        # Timers belong to an exact request object, never a reused ID/new entry.
        if not self._storage_current(context):
            return False
        if pending is not None and self.storage_pending is not pending:
            return False
        result = self._storage_finish('unconfirmed')
        self._storage_hide('disconnected')
        self.storage_uncertain = True
        self._publish_storage(result)
        self.set_phase('reconnecting', reason='Storage read requires authoritative resync')
        # set_phase may synchronously install a different owner/zone.
        if (self.epoch == context[0] and self.client is context[1]
                and self.world is context[2] and getattr(self.client, 'zone', None) is context[3]
                and context[3] is not None):
            context[3].writer.transport.abort()
        return True

    def invalidate_storage_npc(self, key):
        if key != self.storage_npc_key or not self._storage_current(self._storage_context):
            return
        if self.storage_pending is not None:
            self._recover_storage(self._storage_context, self.storage_pending)
        else:
            self._storage_hide()
            self._publish_storage()

    def _storage_target(self, context, key, resource):
        if (not self._storage_current(context) or not self.ready
                or getattr(self, 'phase', None) != 'online' or not self.world):
            raise ValueError('请等待重新入图')
        entity = self.world.get('entities', {}).get(key)
        if (not entity or type(entity.get('kind')) is not int or entity['kind'] != 5
                or type(entity.get('id')) is not int or entity['id'] != int(key[2:])
                or type(entity.get('resource')) is not int or entity['resource'] != resource):
            raise ValueError('仓库NPC已离开或身份已变化')
        if self._storage_policy(resource, self.world.get('map')) is not True:
            raise ValueError('此仓库尚未完成当前地图服务核验')
        cell = entity.get('cell')
        if (not isinstance(cell, (list, tuple)) or len(cell) != 2
                or any(type(n) is not int for n in cell)
                or not 0 <= cell[0] < self.width or not 0 <= cell[1] < self.height
                or not self.motion_proof or self.motion_attack_tainted
                or not reported_near(self.latest.get(0), cell, 16,
                                     self.flags, self.width, self.height)):
            raise ValueError('请靠近仓库并等待服务器位置确认')
        self.check_storage_shared_idle()

    def _storage_detail(self, obj):
        state = self.storage_state
        if (self.storage_closed or state is None or not state.complete
                or obj['session_id'] != self.storage_session_id
                or obj['generation'] != self.storage_generation
                or obj['revision'] != state.revision):
            raise ValueError('仓库目录已变化，请重新选择')
        item = state.catalog['items'].get(str(obj['slot']))
        if item is None or {k: item[k] for k in ('item', 'count')} != obj['expected']:
            raise ValueError('仓库物品摘要已变化')
        return item

    def _storage_pet_detail(self, obj):
        state = self.storage_state
        if (self.storage_closed or state is None or not state.complete
                or obj['session_id'] != self.storage_session_id
                or obj['generation'] != self.storage_generation
                or obj['revision'] != state.revision):
            raise ValueError('仓库目录已变化，请重新选择')
        pet = state.catalog['pets'].get(str(obj['slot']))
        expected = obj['expected']
        if (pet is None or type(expected) is not dict or set(expected) != set(pet)
                or any(type(expected[k]) is not type(v) or expected[k] != v for k,v in pet.items())):
            raise ValueError('仓库宠物摘要已变化')
        return pet

    def observe_storage(self, body, t):
        context = self._storage_context
        if not self._storage_current(context) or self.skill_rx_seq <= self._storage_last_rx:
            return
        self._storage_last_rx = self.skill_rx_seq
        pending = self.storage_pending
        if (pending is not None and pending['rx_barrier'] is not None
                and self.skill_rx_seq <= pending['rx_barrier']):
            return
        try:
            event = storage_event(body)
        except ValueError:
            self._recover_storage(context)
            raise
        if event['kind'] == 'closed':
            self._storage_hide()
            result = self._storage_finish('closed')
            self.observe_storage_operation(deepcopy(event))
            self._publish_storage(result)
            return
        if pending is not None:
            floor = pending['rx_barrier']
            if floor is not None and self.skill_rx_seq <= floor:
                return  # Already observed before the actual write.
            if floor is None:
                self._recover_storage(context, pending)
                return
            try:
                self._storage_target(context, pending['npc_key'], pending['resource'])
            except (ValueError, NotImplementedError):
                self._recover_storage(context, pending)
                return
        kind = event['kind']
        if pending is not None:
            expected_kind = {'open': 'list', 'quote': 'quote', 'detail': 'item_detail',
                             'pet_detail': 'pet_detail'}[pending['action']]
            valid = kind == expected_kind
            if valid and kind == 'item_detail':
                obj = self.storage_requests[pending['request_id']]['body']
                valid = (event['slot'] == obj['slot']
                    and {k: event['item'][k] for k in ('item', 'count')} == obj['expected'])
                if not pending['closed']:
                    try:
                        self._storage_detail(obj)
                    except ValueError:
                        valid = False
            elif valid and kind == 'pet_detail':
                obj = self.storage_requests[pending['request_id']]['body']
                try:
                    record = decode_storage_pet(event['record_hex'], expected_storage=2,
                                                expected_slot=obj['slot'])
                    valid = (event['slot'] == obj['slot'] and matches_summary(record, obj['expected']))
                    if not pending['closed']:
                        self._storage_pet_detail(obj)
                except ValueError:
                    valid = False
            if not valid:
                if (kind in ('item_update', 'item_remove', 'pet_update', 'pet_remove', 'gold_update')
                        and self.storage_state is not None and not self.storage_closed):
                    self.storage_state.observe(event, epoch=self.epoch,
                                               generation=self.storage_generation)
                self.observe_storage_operation(deepcopy(event))
                self._recover_storage(context, pending)
                return
            if not pending['closed']:
                if kind == 'quote':
                    self.storage_quote = {k: event[k] for k in ('current_state', 'price')}
                    self.storage_quote['request_id'] = pending['request_id']
                else:
                    self.storage_state.observe(event, epoch=self.epoch,
                        generation=self.storage_generation,
                        detail_revision=pending.get('revision'))
            result = self._storage_finish('closed' if pending['closed'] else 'received')
            self.observe_storage_operation(deepcopy(event))
            self._publish_storage(result)
            return
        # Asset deltas are authoritative observations, never economic success.
        delta = kind in ('item_update', 'item_remove', 'pet_update', 'pet_remove', 'gold_update')
        changed = False
        if delta and self.storage_state is not None and not self.storage_closed:
            changed = self.storage_state.observe(event, epoch=self.epoch,
                                                  generation=self.storage_generation)
        handled = self.observe_storage_operation(deepcopy(event))
        if handled is None and not changed:
            self._recover_storage(context)
        else:
            self._publish_storage()

    async def storage_action(self, path, obj):
        async with self.request_lock:
            action = path.removeprefix('/api/storage/')
            fields = {
                'open': {'epoch', 'request_id', 'npc_key', 'expected_resource'},
                'quote': {'epoch', 'request_id', 'npc_key', 'expected_resource'},
                'close': {'epoch', 'session_id'},
                'detail': {'epoch', 'request_id', 'session_id', 'generation', 'revision', 'slot', 'expected'},
                'pet_detail': {'epoch', 'request_id', 'session_id', 'generation', 'revision', 'slot', 'expected'},
            }
            if (path != '/api/storage/' + action or action not in fields
                    or type(obj) is not dict or set(obj) != fields[action]):
                raise ValueError('无效仓库操作或字段')
            obj = deepcopy(obj)
            _int(obj['epoch'], 0, 2**53-1)
            if obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化')
            if action == 'close':
                _id(obj['session_id'])
                if obj['session_id'] != self.storage_session_id:
                    raise ValueError('旧仓库窗口已失效')
                self._storage_hide()
                self._publish_storage()
                return {'closed': True, 'session_id': self.storage_session_id}
            _id(obj['request_id'])
            if action in ('open', 'quote'):
                key, resource = obj['npc_key'], obj['expected_resource']
                if type(key) is not str or re.fullmatch(r'5:(0|[1-9][0-9]?)', key) is None:
                    raise ValueError('无效仓库NPC身份')
                _int(int(key[2:]), 0, 63)
                _int(resource, 1, 65535)
            else:
                _id(obj['session_id'])
                for field in ('generation', 'revision'):
                    _int(obj[field], 0, 2**53-1)
                _int(obj['slot'], 0, 59)
                if action == 'detail':
                    if type(obj['expected']) is not dict or set(obj['expected']) != {'item', 'count'}:
                        raise ValueError('无效仓库物品摘要')
                    for value in obj['expected'].values():
                        _int(value, 1, 65535)
                elif type(obj['expected']) is not dict:
                    raise ValueError('无效仓库宠物摘要')
                key, resource = self.storage_npc_key, self.storage_resource
            request_id = obj['request_id']
            previous = self.storage_requests.get(request_id)
            if previous is not None:
                if previous['action'] != action or previous['body'] != obj:
                    raise ValueError('仓库请求编号不能用于不同意图')
                return deepcopy(previous['result'])
            self.check_storage_idle()
            if len(self.storage_requests) >= 256:
                raise ValueError('仓库请求数量已达上限，请重新入图')
            context = self._storage_context
            if action == 'detail':
                self._storage_detail(obj)
            elif action == 'pet_detail':
                self._storage_pet_detail(obj)
            self._storage_target(context, key, resource)
            if (action == 'open' or (action == 'quote' and
                    (self.storage_closed or self.storage_session_id is None
                     or key != self.storage_npc_key or resource != self.storage_resource))):
                self._storage_hide()
                self.storage_generation += 1
                self.storage_session_id = request_id
                self.storage_npc_key, self.storage_resource = key, resource
                self.storage_state = StorageState(self.epoch, self.storage_generation, key, resource)
                self.storage_quote = None
                self.storage_closed = False
            if action == 'quote':
                self.storage_quote = None
            payload = (storage_list_request(int(key[2:])) if action == 'open' else
                       storage_quote_request(int(key[2:])) if action == 'quote' else
                       storage_pet_request(int(key[2:]), 3, obj['slot']) if action == 'pet_detail' else
                       storage_item_request(int(key[2:]), 3, obj['slot'], obj['expected']['count']))
            result = dict(request_id=request_id, action=action, status='pending',
                          session_id=self.storage_session_id, generation=self.storage_generation)
            self.storage_requests[request_id] = dict(action=action, body=deepcopy(obj), result=result)
            pending = dict(result, npc_key=key, resource=resource, closed=False,
                           rx_barrier=None, revision=obj.get('revision'))
            self.storage_pending = pending
            self._publish_storage(result)

            def guard():
                if self.storage_pending is not pending or pending['closed']:
                    return False
                try:
                    self._storage_target(context, key, resource)
                    if action == 'detail':
                        self._storage_detail(obj)
                    elif action == 'pet_detail':
                        self._storage_pet_detail(obj)
                except (ValueError, NotImplementedError):
                    return False
                pending['rx_barrier'] = self.skill_rx_seq
                return True

            try:
                await asyncio.wait_for(context[1].send_guarded(payload, guard), 3)
            except (OSError, ProtocolError, ValueError, TimeoutError, asyncio.CancelledError) as error:
                recovered = self._recover_storage(context, pending)
                if isinstance(error, asyncio.CancelledError):
                    raise
                if ((not recovered and not self._storage_current(context))
                        or self.epoch != context[0] or self.client is not context[1]
                        or self.world is not context[2]
                        or getattr(self.client, 'zone', None) is not context[3]):
                    raise ValueError('旧仓库请求已失效，不会重发') from error
                return deepcopy(result)
            if not self._storage_current(context):
                raise ValueError('旧仓库请求已失效，不会重发')

            async def expire():
                await asyncio.sleep(3)
                self._recover_storage(context, pending)

            if self.storage_pending is pending:
                self.task(expire())
            return deepcopy(result)
