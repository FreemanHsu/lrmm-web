"""Pocket-only owner moves share the existing pet operation reservation.

An empty target moves one whole pet; an occupied target exchanges two pets.
Confirmation comes only from the pure observer of received lifecycle updates.
No automatic retry, inventory intent, or inference from a later entry.
"""
from copy import deepcopy
import re

from owner_pet_session import _rows
from pet_pocket_move import PetPocketMove
from pet_recall_session import PetRecallSession
from pet_summon_session import SAFE_INTEGER, strict_equal


class PetPocketMoveSession(PetRecallSession):
    def _pet_pocket_move_selection(self, obj, expected_snapshot=None):
        snapshot = self.owner_pets.snapshot()
        source = snapshot['records'].get(f"1:{obj['source_slot']}")
        if (source is None or snapshot['retired']
                or not strict_equal(_rows(snapshot['records']), self.world['pets'])
                or not strict_equal(self.world['pets'].get(f"1:{obj['source_slot']}"), obj['expected_source'])
                or not strict_equal(self.world['pets'].get(f"1:{obj['target_slot']}"), obj['expected_target'])
                or expected_snapshot is not None and snapshot != expected_snapshot):
            raise ValueError('宠物或目标口袋槽已变化，请重新选择')
        return snapshot

    async def move_pocket_pet(self, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id', 'source_slot', 'target_slot',
                      'expected_source', 'expected_target'}
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('无效宠物口袋移动确认字段')
            if (type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or not self._owner_pet_current()
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or any(type(obj[k]) is not int or not 0 <= obj[k] < 20
                           for k in ('source_slot', 'target_slot'))
                    or obj['source_slot'] == obj['target_slot']
                    or type(obj['expected_source']) is not dict
                    or not strict_equal(obj['expected_source'], obj['expected_source'])
                    or obj['expected_target'] is not None and (
                        type(obj['expected_target']) is not dict
                        or not strict_equal(obj['expected_target'], obj['expected_target']))):
                raise ValueError('无效或过期的宠物口袋移动身份')
            cached = self.pet_summon_requests.get(obj['request_id'])
            if cached is not None:
                if not strict_equal(cached['intent'], obj):
                    raise ValueError('宠物操作编号已用于不同确认')
                return deepcopy(cached['result'])
            if len(self.pet_summon_requests) >= 256:
                raise ValueError('本次入图宠物操作请求已达上限')
            self.check_shop_idle()
            self._pet_summon_ready()
            self._pet_summon_other_idle()
            snapshot = self._pet_pocket_move_selection(obj)
            pure = PetPocketMove(obj['request_id'], obj['source_slot'], obj['target_slot'], self.owner_pets)
            receipt = {'intent': deepcopy(obj), 'result': {**pure.public(), 'status': 'pending'}}
            operation = {'pure': pure, 'receipt': receipt, 'write_started': False,
                         'observed_snapshot': snapshot,
                         'context': (self.epoch, self.client, self.world, self.client.zone,
                                     self.entry_generation, self.owner_pet_context)}
            self.pet_summon_requests[obj['request_id']] = receipt
            self.pet_summon_pending = self.pet_summon_last = operation
            self._publish_pet_summon(operation)
            return await self._send_pet_summon(
                operation, lambda: self._pet_pocket_move_selection(receipt['intent'], snapshot))

    def observe_pet_summon(self, body, before, after):
        operation = self.pet_summon_pending
        if (operation is None or not isinstance(operation['pure'], PetPocketMove)
                or not self.pet_summon_current(operation)):
            return super().observe_pet_summon(body, before, after)
        if before.snapshot() != operation['observed_snapshot']:
            self.finish_pet_summon(operation)
            self.recover_pet_summon(operation)
            return
        operation['observed_snapshot'] = after.snapshot()
        try:
            return super().observe_pet_summon(body, before, after)
        except ValueError:
            self.finish_pet_summon(operation)
            self.recover_pet_summon(operation)
