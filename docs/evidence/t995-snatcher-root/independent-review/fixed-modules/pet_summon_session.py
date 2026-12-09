"""One entry's ordinary pet summon, using only received owner transitions.

Receipts are independent of inventory intents; subclasses share this reservation
and receipt space. No retry or inference from a later entry is provided here.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from owner_pet_session import _rows
from pet_summon import PetSummon

SEND_TIMEOUT = 3
REPLY_TIMEOUT = 3
SAFE_INTEGER = 2 ** 53 - 1
REQUIRED = {0x66, 0x68, 0x4a, 0x46, 0x44, 0xce}


def strict_equal(a, b):
    """JSON structural equality without Python's bool/int/float coercion."""
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return (a.keys() == b.keys() and all(type(k) is str for k in a)
                and all(strict_equal(a[k], b[k]) for k in a))
    if type(a) is list:
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    if type(a) is int:
        return abs(a) <= SAFE_INTEGER and a == b
    return type(a) in (str, bool, type(None)) and a == b


class PetSummonSession:
    def init_pet_summon_session(self):
        self.pet_summon_pending = None
        self.pet_summon_requests = {}
        self.pet_summon_last = None

    def pet_summon_current(self, operation):
        if operation is None:
            return False
        c = operation['context']
        return (self.epoch == c[0] and self.client is c[1]
                and self.world is c[2] and getattr(self.client, 'zone', None) is c[3]
                and self.entry_generation == c[4]
                and self.owner_pet_context is c[5] and self._owner_pet_current())

    def check_pet_summon_idle(self):
        if self.pet_summon_pending is not None:
            kind = self.pet_summon_pending['receipt']['result']['kind']
            action = {'pet_summon': '召唤', 'pet_recall': '收回',
                      'pet_pocket_move': '口袋移动／交换'}.get(kind, '操作')
            raise ValueError(f'请等待宠物操作（{action}）结果同步；不要重复提交')

    def _publish_pet_summon(self, operation):
        if self.pet_summon_current(operation):
            result = deepcopy(operation['receipt']['result'])
            self.world['pet_operation'] = result
            self.emit('pet_operation', operation=deepcopy(result))

    def finish_pet_summon(self, operation, status='unconfirmed'):
        # Detached HTTP/timer callbacks may finalize their private receipt, but
        # never publish into a replacement world or label an old result new.
        receipt = operation['receipt']
        if receipt['result']['status'] != 'pending':
            return
        if status == 'unconfirmed':
            status = operation['pure'].finish_unconfirmed()
        receipt['result']['status'] = status
        self._publish_pet_summon(operation)
        if self.pet_summon_pending is operation:
            self.pet_summon_pending = None

    def invalidate_pet_summon(self):
        if self.pet_summon_pending is not None:
            self.finish_pet_summon(self.pet_summon_pending)

    def reset_pet_summon_entry(self):
        self.invalidate_pet_summon()
        self.pet_summon_requests = {}
        self.pet_summon_last = None
        self.world['pet_operation'] = None

    def recover_pet_summon(self, operation):
        if not self.pet_summon_current(operation):
            return
        zone = operation['context'][3]
        self.set_phase('reconnecting', reason='Pet operation requires authoritative resync')
        zone.writer.transport.abort()

    def observe_pet_summon(self, body, before, after):
        operation = self.pet_summon_pending
        # A late contradictory migration still changes the real containers.
        # Preserve the rejection receipt and recover, never promote it to ACK.
        if operation is None:
            previous = self.pet_summon_last
            if (previous and self.pet_summon_current(previous)
                    and previous['receipt']['result']['status'] == 'rejected'
                    and body[0] == 0x8f
                    and body[1] == previous['receipt']['intent']['pocket_slot']):
                self.recover_pet_summon(previous)
            return
        if not self.pet_summon_current(operation):
            return
        if not operation['write_started'] or body[0] == 0x6e:
            self.finish_pet_summon(operation)
            self.recover_pet_summon(operation)
            return
        status = operation['pure'].observe(body, before, after, self.epoch, self.skill_rx_seq)
        if status:
            self.finish_pet_summon(operation, status)
            if status == 'conflict':
                self.recover_pet_summon(operation)

    def _pet_summon_ready(self):
        w = self.world
        if (self.phase != 'online' or not self.ready or not self.loaded
                or not w or not self.client or not getattr(self.client, 'zone', None)
                or not self._owner_pet_current() or not self.pet_snapshot.complete
                or w.get('pets_snapshot_complete') is not True
                or w.get('skills_snapshot_complete') is not True
                or not REQUIRED.issubset(self.seen)):
            raise ValueError('请等待宠物和角色完整入图同步')
        hp, maximum = w['player'].get('hp'), w['player'].get('max_hp')
        if (type(hp) is not int or type(maximum) is not int
                or not 0 < hp <= maximum <= 65535 or w['player'].get('status') == 1):
            raise ValueError('角色生命状态未知或已死亡')

    def _pet_summon_other_idle(self):
        self.check_skill_idle()
        # Call the sibling gate directly via super: our own reservation is
        # already pending when this is repeated inside the transport lock.
        super().check_shop_idle()
        if (self.inventory_intent is not None or self.world['pickup_pending']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain
                or self.pending is not None or self.world['combat']['target']):
            raise ValueError('请先结束移动、战斗、物品或对话操作')

    def _pet_summon_selection(self, obj, source=None):
        snapshot = self.owner_pets.snapshot()
        key, target = f"1:{obj['pocket_slot']}", f"0:{obj['active_slot']}"
        record = snapshot['records'].get(key)
        rows = _rows(snapshot['records'])
        if (record is None or snapshot['retired'] or target in snapshot['records']
                or target in self.world['pets'] or obj['active_slot'] + 1 in self.latest
                or not strict_equal(self.world['pets'].get(key), obj['expected_source'])
                or not strict_equal(rows.get(key), obj['expected_source'])
                or source is not None and not strict_equal(source, record)):
            raise ValueError('宠物来源或出战槽已变化，请重新选择')
        view = record['projection']['view']
        if (type(record['generation']) is not int or not 0 < record['generation'] <= SAFE_INTEGER
                or view['variant'] != 0 or type(view['equipment_slots']) is not int
                or not 0 <= view['equipment_slots'] <= 3
                or type(view['hp']) is not int or not 0 <= view['hp'] <= 65535 or view.get('status') == 1):
            raise ValueError('仅支持普通状态且开放装备槽为0至3的口袋宠物')
        return record

    async def summon_pet(self, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id', 'pocket_slot', 'active_slot',
                      'expected_source', 'expected_target'}
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('无效宠物召唤确认字段')
            if (type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or not self._owner_pet_current()
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['pocket_slot']) is not int or not 0 <= obj['pocket_slot'] < 20
                    or type(obj['active_slot']) is not int or not 0 <= obj['active_slot'] < 3
                    or type(obj['expected_source']) is not dict
                    or not strict_equal(obj['expected_source'], obj['expected_source'])
                    or obj['expected_target'] is not None):
                raise ValueError('无效或过期的宠物召唤身份')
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
            source = self._pet_summon_selection(obj)
            pure = PetSummon(obj['request_id'], obj['pocket_slot'], obj['active_slot'], self.owner_pets)
            receipt = {'intent': deepcopy(obj), 'result': {**pure.public(), 'status': 'pending'}}
            operation = {'pure': pure, 'receipt': receipt, 'write_started': False,
                         'context': (self.epoch, self.client, self.world, self.client.zone,
                                     self.entry_generation, self.owner_pet_context)}
            self.pet_summon_requests[obj['request_id']] = receipt
            self.pet_summon_pending = self.pet_summon_last = operation
            self._publish_pet_summon(operation)

            return await self._send_pet_summon(
                operation, lambda: self._pet_summon_selection(receipt['intent'], source))

    async def _send_pet_summon(self, operation, selection_guard):
        """Shared bounded send; selection_guard is synchronous under zone.lock."""
        receipt, pure = operation['receipt'], operation['pure']
        def guard():
            if not self.pet_summon_current(operation) or self.pet_summon_pending is not operation:
                return False
            try:
                self._pet_summon_ready()
                self._pet_summon_other_idle()
                selection_guard()
            except ValueError:
                return False
            # No await from here through Connection framing/writer.write.
            operation['write_started'] = True
            return True

        try:
            await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload, guard), SEND_TIMEOUT)
        except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
            if receipt['result']['status'] == 'pending':
                self.finish_pet_summon(operation)
                self.recover_pet_summon(operation)
            if isinstance(error, asyncio.CancelledError):
                raise
        if not self.pet_summon_current(operation):
            self.finish_pet_summon(operation)
        if self.pet_summon_pending is operation:
            async def expire():
                await asyncio.sleep(REPLY_TIMEOUT)
                if receipt['result']['status'] == 'pending':
                    self.finish_pet_summon(operation)
                    self.recover_pet_summon(operation)
            self.task(expire())
        return deepcopy(receipt['result'])
