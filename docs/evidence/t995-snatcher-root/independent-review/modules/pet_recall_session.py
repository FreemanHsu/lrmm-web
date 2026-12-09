"""Owner recall API, sharing summon's reservation, receipts and recovery hooks.

Only actual lifecycle transitions confirm 53 -> 8E -> complete 67. Neither a
sent 8C, notice 90 nor a later entry implies success or persistence.
"""
from copy import deepcopy
import re

from owner_pet_session import _rows
from pet_recall import PetRecall
from pet_summon_session import PetSummonSession, SAFE_INTEGER, strict_equal


class PetRecallSession(PetSummonSession):
    def _pet_recall_selection(self, obj, expected_snapshot=None):
        snapshot = self.owner_pets.snapshot()
        key = f"0:{obj['active_slot']}"
        record = snapshot['records'].get(key)
        actor = self.latest.get(obj['active_slot'] + 1)
        if (record is None or snapshot['retired']
                or not strict_equal(_rows(snapshot['records']), self.world['pets'])
                or not strict_equal(self.world['pets'].get(key), obj['expected_source'])
                or actor is None or actor.get('generation') != record['generation']
                or expected_snapshot is not None and snapshot != expected_snapshot):
            raise ValueError('宠物来源或首空口袋槽已变化，请重新选择')
        view = record['projection']['view']
        if (type(record['generation']) is not int or not 0 < record['generation'] <= SAFE_INTEGER
                or type(view['variant']) is not int or view['variant'] not in (0, 1)
                or type(view['equipment_slots']) is not int or not 0 <= view['equipment_slots'] <= 3):
            raise ValueError('仅支持状态0或1且开放装备槽为0至3的出战宠物')
        # The pure intent selects the first empty pocket. Compare this entire
        # snapshot again at write: source, target, every earlier occupant and
        # lifecycle revision, including a hidden occupy/remove cycle.
        return snapshot

    async def recall_pet(self, obj):
        async with self.request_lock:
            if type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'active_slot', 'expected_source'}:
                raise ValueError('无效宠物收回确认字段')
            if (type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or not self._owner_pet_current()
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['active_slot']) is not int or not 0 <= obj['active_slot'] < 3
                    or type(obj['expected_source']) is not dict
                    or not strict_equal(obj['expected_source'], obj['expected_source'])):
                raise ValueError('无效或过期的宠物收回身份')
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
            snapshot = self._pet_recall_selection(obj)
            pure = PetRecall(obj['request_id'], obj['active_slot'], self.owner_pets)
            receipt = {'intent': deepcopy(obj), 'result': {**pure.public(), 'status': 'pending'}}
            operation = {'pure': pure, 'receipt': receipt, 'write_started': False,
                         'observed_snapshot': snapshot,
                         'context': (self.epoch, self.client, self.world, self.client.zone,
                                     self.entry_generation, self.owner_pet_context)}
            self.pet_summon_requests[obj['request_id']] = receipt
            self.pet_summon_pending = self.pet_summon_last = operation
            self._publish_pet_summon(operation)
            return await self._send_pet_summon(
                operation, lambda: self._pet_recall_selection(receipt['intent'], snapshot))

    def observe_pet_summon(self, body, before, after):
        operation = self.pet_summon_pending
        if (operation is None or not isinstance(operation['pure'], PetRecall)
                or not self.pet_summon_current(operation)):
            return super().observe_pet_summon(body, before, after)
        # Every successful owner apply reaches this hook, not just ACK stages.
        # Missing observation or un-replayable evidence cannot be repaired by
        # a plausible later record. Preserve real state and recover our context.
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
