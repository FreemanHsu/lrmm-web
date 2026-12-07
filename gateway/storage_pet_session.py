"""Cooperative pet transfer mixin before Gold/Purchase/Item/Storage.

The host supplies actual post-reduction owner hooks and per-packet continuity,
recovering on every full 68 replacement before accepting later evidence.
No world writes, retries or fake catalog.
"""
import asyncio
from copy import copy, deepcopy

from client import ProtocolError
from owner_pet_session import _rows
from pet_summon_session import strict_equal
from pet_view import PetView
from storage import storage_pet_request
from storage_pet import StoragePetTransfer, decode_storage_pet, matches_summary
from storage_session import _id, _int
from storage_transfer import _records

SEND_TIMEOUT = REPLY_TIMEOUT = 3
FIELDS = {'epoch', 'request_id', 'session_id', 'generation', 'revision',
          'direction', 'source_slot', 'expected_source'}
ERRORS = (ValueError, NotImplementedError, KeyError, TypeError, AttributeError)
REQUIRED = {0x66, 0x68, 0x4a, 0x46, 0x44, 0xce}


def _owner_assets(snapshot):
    """Full pocket versions; existing stable ownership projection for active pets."""
    result = {}
    for key, row in snapshot['records'].items():
        projection = row['projection']
        if projection['view']['storage'] == 1:
            result[key] = deepcopy(row)
        else:
            result[key] = dict(generation=row['generation'], origin=deepcopy(projection['origin']),
                view={name: deepcopy(projection['view'].get(name)) for name in
                      ('resource', 'storage', 'slot', 'variant', 'equipment_slots',
                       'equipment_items', 'equipment_durations')})
    return result


class StoragePetSession:
    def init_storage_session(self):
        super().init_storage_session()
        self.storage_pet_pending = None
        self.storage_pet_requests = {}
        self._storage_pet_result = None
        self._storage_pet_character = None

    def _storage_pet_policy(self, resource):
        """Host supplies only the trusted, bounded server configuration."""
        return None

    def reset_storage_entry(self):
        self._finish_storage_pet(self.storage_pet_pending, abnormal=True)
        previous, character = deepcopy(self._storage_pet_result), self._storage_pet_character
        super().reset_storage_entry()
        if character is not None and character == self._purchase_character() and previous:
            self._storage_pet_result = dict(previous, prior_session=True)
            self._storage_pet_character = character
        self._publish_storage_pet()

    def clear_storage_pet_history(self):
        """Host calls after successful logout/offline, still under request_lock.

        Standalone owns logout itself; a mixin override would be shadowed.
        Failed selection guards and reconnects must not call this helper.
        """
        self.storage_pet_pending = None
        self.storage_pet_requests = {}
        self._storage_pet_result = None
        self._storage_pet_character = None

    def storage_pet_operation_view(self):
        result = self._storage_pet_result
        if (self._storage_pet_character != self._purchase_character()
                or result is not None and result['epoch'] != self.epoch
                and result.get('prior_session') is not True):
            return None
        return deepcopy(result)

    def storage_pet_operations_view(self):
        character = self._purchase_character()
        return [deepcopy(row['result']) for row in self.storage_pet_requests.values()
                if row['character'] == character and row['result']['epoch'] == self.epoch]

    def _publish_storage_pet(self, operation=None):
        if operation is not None:
            result = dict(operation['pure'].public(), **operation['metadata'])
            operation['receipt']['result'] = deepcopy(result)
            if self.storage_pet_pending is operation:
                self._storage_pet_result = result
                self._storage_pet_character = operation['character']
            context = operation['context']
            if (self.epoch != context[0] or self.client is not context[1]
                    or self.world is not context[2]
                    or operation['character'] != self._purchase_character()):
                return
        view = self.storage_pet_operation_view()
        if view is not None:
            self.emit('storage_pet_operation', operation=view)

    def _pet_storage_current(self, operation):
        return (operation is not None and self.storage_pet_pending is operation
                and self._storage_current(operation['context']))

    def _finish_storage_pet(self, operation, abnormal=False):
        if operation is None or self.storage_pet_pending is not operation:
            return
        if abnormal:
            operation['pure'].finish('unconfirmed')
        self._publish_storage_pet(operation)
        self.storage_pet_pending = None

    def invalidate_storage_phase(self):
        self._finish_storage_pet(self.storage_pet_pending, abnormal=True)
        return super().invalidate_storage_phase()

    def invalidate_storage_npc(self, key):
        operation = self.storage_pet_pending
        if self._pet_storage_current(operation) and key == operation['metadata']['npc_key']:
            self._recover_storage(operation['context'], operation)
        return super().invalidate_storage_npc(key)

    def check_storage_idle(self):
        super().check_storage_idle()
        if self.storage_pet_pending is not None:
            raise ValueError('请等待仓库宠物结果同步，不要重复存取')

    def _recover_storage(self, context, pending=None):
        operation = self.storage_pet_pending
        if operation is None:
            # Opaque gold/purchase/read tokens belong to the next mixin.
            return super()._recover_storage(context, pending)
        if pending is not None and pending is not operation and pending is not self.storage_pending:
            return False
        if pending is operation and not self._pet_storage_current(operation):
            return False
        if self._storage_current(context) and operation['context'] is context:
            self._finish_storage_pet(operation, abnormal=True)
            if pending is operation:
                pending = None
        return super()._recover_storage(context, pending)

    def _pet_storage_owner(self):
        self._purchase_snapshot()
        if (not REQUIRED.issubset(self.seen) or not self._owner_pet_current()
                or self.pet_snapshot.complete is not True):
            raise ValueError('请等待宠物、技能与背包完整同步')
        snapshot = self.owner_pets.snapshot()
        if (snapshot['epoch'] != self.epoch or snapshot['retired']
                or not strict_equal(_rows(snapshot['records']), self.world.get('pets'))):
            raise ValueError('宠物真实归属与显示状态不一致')
        return snapshot

    def _pet_storage_assets(self):
        inventory = self.world['inventory']
        _records(inventory['pocket'], 79)
        _records(inventory['equipment'], 14)
        gold, points = self.world['player'].get('gold'), self.world.get('skill_points')
        _int(gold, 0, 4200000000)
        _int(points, 0, 65535)
        if (type(self.world.get('skills')) is not list or type(self.world.get('quests')) is not dict
                or self.world.get('quests_snapshot_complete') is not True):
            raise ValueError('请等待技能和任务资产同步')
        return deepcopy(dict(inventory=inventory, gold=gold, skills=self.world['skills'],
                             points=points, quests=self.world['quests'],
                             quests_complete=self.world.get('quests_snapshot_complete'), map=self.world['map']))

    def _pet_storage_profile(self, record, direction):
        profile = self._storage_pet_policy(record['resource'])
        if (type(profile) is not dict or set(profile) != {'duration_type', 'duration', 'restrict_type'}
                or any(type(value) is not int for value in profile.values())
                or profile['duration_type'] != 0 or profile['duration'] != 0
                or not 0 <= profile['restrict_type'] <= 0xffffffff
                or direction == 'deposit' and profile['restrict_type'] & 8):
            raise ValueError('此宠物尚未完成当前普通存取资格核验')
        return deepcopy(profile)

    def _pet_storage_preflight(self, obj, context):
        self._storage_target(context, self.storage_npc_key, self.storage_resource)
        snapshot = self._pet_storage_owner()
        self._pet_storage_assets()
        state = self.storage_state
        if (self.storage_closed or self.storage_uncertain or state is None or not state.complete
                or state.catalog is None or state.catalog['unowned'] != 0
                or state.epoch != self.epoch or state.generation != self.storage_generation
                or state.npc_key != self.storage_npc_key or state.resource != self.storage_resource
                or obj['session_id'] != self.storage_session_id
                or obj['generation'] != self.storage_generation or obj['revision'] != state.revision):
            raise ValueError('仓库目录已变化，请重新确认')
        pocket = {}
        for key, row in snapshot['records'].items():
            view, origin = row['projection']['view'], row['projection']['origin']
            if view['storage'] == 1:
                decode_storage_pet(origin['record_hex'], expected_storage=1, expected_slot=view['slot'])
                pocket[str(view['slot'])] = origin['record_hex']
        slot = obj['source_slot']
        if obj['direction'] == 'deposit':
            row = self.world['pets'].get(f'1:{slot}')
            if row is None:
                raise ValueError('来源口袋宠物已变化')
            expected = {key: row.get(key) for key in ('record_hex', 'generation', 'projection_revision')}
            # Derived revival/conversion cannot masquerade as its old raw 67.
            if type(row.get('record_hex')) is not str:
                raise ValueError('来源宠物需要新的完整原始记录')
            original = PetView.from_packet(b'\x67' + bytes.fromhex(row['record_hex'])).public()
            if not strict_equal(snapshot['records'][f'1:{slot}']['projection'], original):
                raise ValueError('来源宠物需要新的完整原始记录')
        else:
            row = state.pet_details.get(str(slot))
            if row is None or not matches_summary(row, state.catalog['pets'].get(str(slot))):
                raise ValueError('请先读取当前仓库宠物详情')
            expected = {key: row[key] for key in ('record_hex', 'raw_hash')}
        if not strict_equal(expected, obj['expected_source']):
            raise ValueError('来源宠物原文或版本已变化')
        source = decode_storage_pet(expected['record_hex'],
            expected_storage=1 if obj['direction'] == 'deposit' else 2, expected_slot=slot)
        profile = self._pet_storage_profile(source, obj['direction'])
        return pocket, [int(key) for key in state.catalog['pets']], state.catalog['pet_capacity'], profile

    def _pet_storage_stable(self, operation, *, event=None, owner=None):
        try:
            self._check_pet_storage_stable(operation, event=event, owner=owner)
        except ERRORS:
            # Actual post-write contradictions differ from silence/disconnect.
            if operation['barrier'] is not None and not self.storage_closed and not self.storage_uncertain:
                operation['pure'].finish('conflict')
            raise

    def _check_pet_storage_stable(self, operation, *, event=None, owner=None):
        meta, state = operation['metadata'], self.storage_state
        self._storage_target(operation['context'], meta['npc_key'], meta['npc_resource'])
        current_owner = self._pet_storage_owner()
        expected_state = deepcopy(operation['observed_state'])
        if event is not None and event.get('kind') in ('pet_update', 'pet_remove'):
            # Real StorageSession already invalidated. Never synthesize F809.
            expected_state.update(complete=False, item_details={}, pet_details={},
                                  invalid_reason=event['kind'], revision=expected_state['revision'] + 1)
        if (operation['character'] != self._purchase_character()
                or self.storage_session_id != meta['session_id']
                or self.storage_generation != meta['generation'] or self.storage_closed
                or self.storage_uncertain or state is not operation['state']
                or not strict_equal(state.public(), expected_state)
                or not strict_equal(self._pet_storage_assets(), operation['assets'])
                or not strict_equal(_owner_assets(current_owner),
                                    operation['owner'] if owner is None else owner)):
            raise ValueError('仓库宠物存取期间身份或资产已变化')

    def check_storage_pet_continuity(self):
        operation = self.storage_pet_pending
        if not self._pet_storage_current(operation):
            return
        try:
            self._pet_storage_stable(operation)
        except ERRORS:
            self._recover_storage(operation['context'], operation)

    def observe_storage(self, body, t):
        operation = self.storage_pet_pending
        if self._pet_storage_current(operation) and self.skill_rx_seq <= operation['last_rx']:
            return
        return super().observe_storage(body, t)

    def _pet_storage_observable(self, operation):
        if not self._pet_storage_current(operation):
            return False
        if self.skill_rx_seq <= operation['last_rx']:
            return False
        if operation['barrier'] is None or any(getattr(self, name) is not None for name in
                ('storage_pending', 'storage_gold_pending', 'storage_purchase_pending', 'storage_item_pending')):
            raise ValueError('仓库宠物回包缺少唯一已发送归属')
        return True

    def _pet_storage_outcome(self, operation, outcome):
        if outcome in ('confirmed', 'rejected'):
            self._finish_storage_pet(operation)
        elif outcome is not None:
            self._recover_storage(operation['context'], operation)
        else:
            self._publish_storage_pet(operation)

    def observe_storage_operation(self, event):
        operation = self.storage_pet_pending
        if operation is None:
            return super().observe_storage_operation(event)
        try:
            if not self._pet_storage_observable(operation):
                return True
            self._pet_storage_stable(operation, event=event)
            outcome = operation['pure'].observe_storage(event, self.skill_rx_seq)
            operation['last_rx'] = self.skill_rx_seq
            operation['observed_state'] = self.storage_state.public()
        except ERRORS:
            self._recover_storage(operation['context'], operation)
            return True
        self._pet_storage_outcome(operation, outcome)
        return True

    def observe_storage_pet_owner(self, body, before, after):
        operation = self.storage_pet_pending
        if operation is None:
            return
        try:
            if not self._pet_storage_observable(operation):
                return
            if not isinstance(body, (bytes, bytearray)) or not body or body[0] not in (0x67, 0x91):
                # Natural active-pet HP/MP is permitted by stable continuity.
                self._pet_storage_stable(operation)
                return
            prior, current = before.snapshot(), after.snapshot()
            if (after is not self.owner_pets or before is after
                    or prior['epoch'] != self.epoch or current['last_sequence'] != self.skill_rx_seq
                    or prior['last_sequence'] is not None and prior['last_sequence'] >= self.skill_rx_seq
                    or not strict_equal(_owner_assets(prior), operation['owner'])):
                raise ValueError('宠物事件未经过当前真实owner归约')
            replay = copy(before)
            replay.apply(body, self.epoch, self.skill_rx_seq)
            if not strict_equal(replay.snapshot(), current):
                raise ValueError('宠物事件和实际归约不一致')
            self._pet_storage_stable(operation, owner=_owner_assets(current))
            if body[0] == 0x67:
                record = decode_storage_pet(bytes(body[1:]).hex(), expected_storage=1)
                kind, slot, raw = 'entry', record['slot'], record['record_hex']
            else:
                if len(body) != 2:
                    raise ValueError('无效口袋移除事件')
                kind, slot, raw = 'remove', body[1], None
            outcome = operation['pure'].observe_owner(kind, slot, raw, self.skill_rx_seq)
            operation['owner'] = _owner_assets(current)
            operation['last_rx'] = self.skill_rx_seq
        except ERRORS:
            self._recover_storage(operation['context'], operation)
            return
        self._pet_storage_outcome(operation, outcome)

    async def transfer_storage_pet(self, obj):
        async with self.request_lock:
            if type(obj) is not dict or set(obj) != FIELDS:
                raise ValueError('无效仓库宠物确认字段')
            obj = deepcopy(obj)
            for field in ('epoch', 'generation', 'revision'):
                _int(obj[field], 0, 2**53 - 1)
            for field in ('request_id', 'session_id'):
                _id(obj[field])
            if type(obj['direction']) is not str or obj['direction'] not in ('deposit', 'withdraw'):
                raise ValueError('无效仓库宠物方向')
            _int(obj['source_slot'], 0, 19 if obj['direction'] == 'deposit' else 59)
            expected = obj['expected_source']
            keys = ({'record_hex', 'generation', 'projection_revision'} if obj['direction'] == 'deposit'
                    else {'record_hex', 'raw_hash'})
            if type(expected) is not dict or set(expected) != keys:
                raise ValueError('必须确认完整当前宠物来源')
            decode_storage_pet(expected['record_hex'],
                expected_storage=1 if obj['direction'] == 'deposit' else 2, expected_slot=obj['source_slot'])
            if obj['direction'] == 'deposit':
                _int(expected['generation'], 1, 2**53 - 1)
                _int(expected['projection_revision'], 0, 2**53 - 1)
            elif (type(expected['raw_hash']) is not str or expected['raw_hash'] !=
                  decode_storage_pet(expected['record_hex'])['raw_hash']):
                raise ValueError('仓库宠物原文校验已变化')
            if obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化')
            cached = self.storage_pet_requests.get(obj['request_id'])
            if cached is not None:
                if not strict_equal(cached['intent'], obj) or cached['character'] != self._purchase_character():
                    raise ValueError('宠物存取编号已用于不同确认')
                return deepcopy(cached['result'])
            self.check_storage_idle()
            if len(self.storage_pet_requests) >= 256:
                raise ValueError('仓库宠物请求已达上限，请重新入图')
            context = self._storage_context
            pocket, slots, capacity, profile = self._pet_storage_preflight(obj, context)

            def model(barrier):
                return StoragePetTransfer(obj['request_id'], obj['direction'], obj['source_slot'],
                    expected['record_hex'], pocket, slots, capacity, barrier)

            receipt = dict(intent=obj, character=self._purchase_character())
            operation = dict(pure=model(self.skill_rx_seq), receipt=receipt, context=context,
                character=receipt['character'], state=self.storage_state,
                observed_state=self.storage_state.public(), assets=self._pet_storage_assets(),
                owner=_owner_assets(self._pet_storage_owner()), profile=profile,
                barrier=None, last_rx=self.skill_rx_seq,
                metadata=dict(epoch=self.epoch, session_id=self.storage_session_id,
                    generation=self.storage_generation, revision=self.storage_state.revision,
                    npc_key=self.storage_npc_key, npc_resource=self.storage_resource))
            self.storage_pet_requests[obj['request_id']] = receipt
            self.storage_pet_pending = operation
            self._publish_storage_pet(operation)

            def guard():
                if not self._pet_storage_current(operation):
                    return False
                try:
                    super(StoragePetSession, self).check_storage_idle()
                    current = self._pet_storage_preflight(obj, context)
                    if not strict_equal(list(current), [pocket, slots, capacity, profile]):
                        return False
                    self._pet_storage_stable(operation)
                except ERRORS:
                    return False
                operation['barrier'] = operation['last_rx'] = self.skill_rx_seq
                self._storage_last_rx = max(self._storage_last_rx, self.skill_rx_seq)
                operation['pure'] = model(self.skill_rx_seq)
                return True

            try:
                await asyncio.wait_for(context[1].send_guarded(storage_pet_request(
                    int(operation['metadata']['npc_key'][2:]),
                    1 if obj['direction'] == 'deposit' else 2, obj['source_slot']), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, ValueError, TimeoutError, asyncio.CancelledError) as error:
                if self._pet_storage_current(operation):
                    self._recover_storage(context, operation)
                else:
                    self._finish_storage_pet(operation, abnormal=True)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._storage_current(context):
                self._finish_storage_pet(operation, abnormal=True)
                return deepcopy(receipt['result'])

            async def expire():
                await asyncio.sleep(REPLY_TIMEOUT)
                if self._pet_storage_current(operation):
                    self._recover_storage(context, operation)

            if self._pet_storage_current(operation):
                self.task(expire())
            return deepcopy(receipt['result'])
