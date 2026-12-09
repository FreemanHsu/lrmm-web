"""Bounded ordinary-8115 session: one C3, actual A4 then 85, no retry.

The dispatcher supplies actual owner lifecycle and asset before/after states
after applying them to world, and checks continuity at every packet boundary.
Scroll receipts are independent of the NPC query and paid-revival contexts.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from owner_pet_session import _rows
from pet_revive_payment_session import PetRevivePaymentSession
from pet_revive_scroll import PetReviveScrollIntent
from pet_summon_session import SAFE_INTEGER, strict_equal

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class PetReviveScrollSession(PetRevivePaymentSession):
    def init_pet_revive_session(self):
        self.pet_revive_scroll_pending = None
        self.pet_revive_scroll_requests = {}
        self.pet_revive_scroll_operation = None
        self.last_pet_revive_scroll_operation = None
        self._last_pet_revive_scroll_character = None
        super().init_pet_revive_session()

    def reset_pet_revive_entry(self):
        self.invalidate_pet_revive_payment()
        self.pet_revive_scroll_requests = {}
        previous = self.last_pet_revive_scroll_operation
        character = self.world['player'].get('name')
        self.pet_revive_scroll_operation = (
            {**deepcopy(previous), 'prior_session': True}
            if previous and type(character) is str and character
            and character == self._last_pet_revive_scroll_character else None)
        super().reset_pet_revive_entry()

    def invalidate_pet_revive_payment(self):
        if self.pet_revive_scroll_pending is not None:
            self.finish_pet_revive_scroll(self.pet_revive_scroll_pending)
        super().invalidate_pet_revive_payment()

    def check_pet_revive_idle(self):
        if self.pet_revive_scroll_pending is not None:
            raise ValueError('请等待宠物复活卷轴结果同步；不要重复提交')
        super().check_pet_revive_idle()

    def _pet_revive_scroll_current(self, operation):
        return (operation is not None
                and self._pet_revive_is_current(operation['context'])
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def pet_revive_scroll_operation_view(self):
        result = self.pet_revive_scroll_operation
        return (deepcopy(result) if result and
                (result['epoch'] == self.epoch or result.get('prior_session') is True) else None)

    def pet_revive_scroll_operations_view(self):
        return [deepcopy(receipt['result'])
                for receipt in self.pet_revive_scroll_requests.values()
                if receipt['result']['epoch'] == self.epoch]

    def _publish_pet_revive_scroll(self, operation):
        if self._pet_revive_scroll_current(operation):
            self.pet_revive_scroll_operation = deepcopy(operation['receipt']['result'])
            if self.pet_revive_scroll_operation['status'] != 'pending':
                self.last_pet_revive_scroll_operation = deepcopy(self.pet_revive_scroll_operation)
                self._last_pet_revive_scroll_character = operation['character']
            self.emit('pet_revive_scroll_operation', operation=deepcopy(self.pet_revive_scroll_operation))

    def finish_pet_revive_scroll(self, operation, status='unconfirmed'):
        receipt = operation['receipt']
        if receipt['result']['status'] != 'pending':
            return
        if status == 'unconfirmed':
            status = operation['pure'].finish_unconfirmed()
        receipt['result']['status'] = status
        self._publish_pet_revive_scroll(operation)
        if self.pet_revive_scroll_pending is operation:
            self.pet_revive_scroll_pending = None

    def _recover_pet_revive_scroll(self, operation):
        if not self._pet_revive_scroll_current(operation):
            return
        context = operation['context']
        self.set_phase('reconnecting', reason='Pet revive scroll requires authoritative resync')
        if self._pet_revive_owned(context):
            context[4].writer.transport.abort()

    def abort_pet_revive_scroll(self):
        operation = self.pet_revive_scroll_pending
        if operation is not None:
            self.finish_pet_revive_scroll(operation)
            self._recover_pet_revive_scroll(operation)

    def _pet_revive_scroll_snapshot(self):
        self._pet_revive_ready()
        snapshot = self.owner_pets.snapshot()
        if snapshot['retired'] or not strict_equal(_rows(snapshot['records']), self.world['pets']):
            raise ValueError('宠物完整状态不一致，请重新同步')
        return snapshot

    def _pet_revive_scroll_role(self):
        # No private role/map flags are inferred. The server remains authoritative
        # about C3 eligibility; silence can only become unconfirmed plus recovery.
        return {key: deepcopy(value) for key, value in self.world['player'].items()
                if key != 'gold'}

    def _pet_revive_scroll_selection(self, obj, frozen=None):
        snapshot = self._pet_revive_scroll_snapshot()
        inventory = self.world['inventory']
        gold = self._pet_revive_gold()
        role = self._pet_revive_scroll_role()
        if (not strict_equal(self.world['pets'].get(f"1:{obj['pocket_slot']}"), obj['expected_source'])
                or not strict_equal(inventory['pocket'].get(str(obj['item_slot'])), obj['expected_item'])
                or gold != obj['expected_gold']
                or frozen is not None and (
                    not strict_equal(snapshot, frozen['snapshot'])
                    or not strict_equal(inventory, frozen['inventory'])
                    or not strict_equal(role, frozen['role']))):
            raise ValueError('卷轴、宠物或角色状态已变化，请重新选择')
        return snapshot, deepcopy(inventory), role

    def observe_pet_revive_scroll(self, body, before, after, gold_before, gold_after, *,
                                 inventory_before, inventory_after):
        operation = self.pet_revive_scroll_pending
        if not self._pet_revive_scroll_current(operation):
            return
        if not operation['write_started'] or body[0] == 0x6e:
            self.abort_pet_revive_scroll()
            return
        try:
            self._pet_revive_scroll_snapshot()
            if not strict_equal(self._pet_revive_scroll_role(), operation['role']):
                raise ValueError('Role changed during revive scroll')
            status = operation['pure'].observe(
                body, before, after, self.epoch, self.skill_rx_seq,
                inventory_before=inventory_before, inventory_after=inventory_after,
                gold_before=gold_before, gold_after=gold_after)
        except ValueError:
            self.abort_pet_revive_scroll()
            return
        operation['observed_inventory'] = deepcopy(inventory_after)
        operation['observed_gold'] = gold_after
        operation['observed_snapshot'] = after.snapshot()
        if status:
            self.finish_pet_revive_scroll(operation, status)
            if status in ('conflict', 'unconfirmed'):
                self._recover_pet_revive_scroll(operation)

    def check_pet_revive_scroll_continuity(self):
        operation = self.pet_revive_scroll_pending
        if not self._pet_revive_scroll_current(operation):
            return
        try:
            snapshot = self._pet_revive_scroll_snapshot()
            if (self._pet_revive_gold() != operation['observed_gold']
                    or not strict_equal(self.world['inventory'], operation['observed_inventory'])
                    or not strict_equal(snapshot, operation['observed_snapshot'])
                    or not strict_equal(self._pet_revive_scroll_role(), operation['role'])):
                raise ValueError('Unobserved revive scroll state change')
        except ValueError:
            self.abort_pet_revive_scroll()

    async def revive_pet_with_scroll(self, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id', 'item_slot', 'pocket_slot',
                      'expected_item', 'expected_source', 'expected_gold'}
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('无效宠物复活卷轴确认字段')
            if (type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or not self._owner_pet_current()
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['item_slot']) is not int or not 0 <= obj['item_slot'] < 80
                    or type(obj['pocket_slot']) is not int or not 0 <= obj['pocket_slot'] < 20
                    or type(obj['expected_item']) is not dict
                    or type(obj['expected_source']) is not dict
                    or type(obj['expected_gold']) is not int or not 0 <= obj['expected_gold'] <= 0xffffffff
                    or not strict_equal(obj, obj)):
                raise ValueError('无效或过期的宠物复活卷轴身份')
            cached = self.pet_revive_scroll_requests.get(obj['request_id'])
            if cached is not None:
                if not strict_equal(cached['intent'], obj):
                    raise ValueError('复活卷轴编号已用于不同确认')
                return deepcopy(cached['result'])
            if len(self.pet_revive_scroll_requests) >= 256:
                raise ValueError('本次入图复活卷轴请求已达上限，请重新登录')
            self.check_shop_idle()
            self._pet_revive_other_idle()
            obj = deepcopy(obj)
            snapshot, inventory, role = self._pet_revive_scroll_selection(obj)

            def prepare():
                return PetReviveScrollIntent(
                    obj['request_id'], obj['item_slot'], obj['pocket_slot'], self.owner_pets,
                    expected_item=obj['expected_item'],
                    expected_source=snapshot['records'][f"1:{obj['pocket_slot']}"],
                    inventory=inventory, gold=obj['expected_gold'], sequence=self.skill_rx_seq)

            pure = prepare()
            receipt = {'intent': deepcopy(obj), 'result': {**pure.public(), 'status': 'pending'}}
            operation = dict(pure=pure, receipt=receipt, write_started=False,
                             context=self._pet_revive_context, owner_context=self.owner_pet_context,
                             snapshot=snapshot, inventory=inventory, role=role,
                             observed_snapshot=deepcopy(snapshot), observed_inventory=deepcopy(inventory),
                             observed_gold=obj['expected_gold'], character=self.world['player'].get('name'))
            self.pet_revive_scroll_requests[obj['request_id']] = receipt
            self.pet_revive_scroll_pending = operation
            self._publish_pet_revive_scroll(operation)

            def guard():
                if (not self._pet_revive_scroll_current(operation)
                        or self.pet_revive_scroll_pending is not operation):
                    return False
                try:
                    # Check NPC query/payment and all other economic operations,
                    # without rejecting our own already-reserved scroll slot.
                    PetRevivePaymentSession.check_pet_revive_idle(self)
                    self._pet_revive_other_idle()
                    self._pet_revive_scroll_selection(receipt['intent'], operation)
                    operation['pure'] = prepare()  # Actual write-lock RX floor.
                except ValueError:
                    return False
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self.finish_pet_revive_scroll(operation)
                    self._recover_pet_revive_scroll(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._pet_revive_scroll_current(operation):
                self.finish_pet_revive_scroll(operation)
            if self.pet_revive_scroll_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if receipt['result']['status'] == 'pending':
                        self.finish_pet_revive_scroll(operation)
                        self._recover_pet_revive_scroll(operation)
                self.task(expire())
            return deepcopy(receipt['result'])
