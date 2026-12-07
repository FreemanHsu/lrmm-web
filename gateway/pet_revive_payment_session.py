"""Bounded single-pet 9F payment; only actual BE then owner A4 confirm.

The default price provider deliberately has no quote. A separately verified
server-side implementation may override it; HTTP amounts are only preimages.
No retry, refund, invented pet record, or persistence inference is made here.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from owner_pet_session import _rows
from pet_revive_intent import PetReviveIntent, _service
from pet_revive_session import PetReviveSession
from pet_summon_session import SAFE_INTEGER, strict_equal

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class PetRevivePaymentSession(PetReviveSession):
    def init_pet_revive_session(self):
        self.pet_revive_payment_pending = None
        self.pet_revive_payment_requests = {}
        self.pet_revive_operation = None
        self.last_pet_revive_operation = None
        self._last_pet_revive_character = None
        super().init_pet_revive_session()

    def reset_pet_revive_entry(self):
        self.invalidate_pet_revive_payment()
        self.pet_revive_payment_requests = {}
        character = self.world['player'].get('name')
        previous = self.last_pet_revive_operation
        self.pet_revive_operation = (
            {**deepcopy(previous), 'prior_session': True}
            if previous and type(character) is str and character
            and character == self._last_pet_revive_character else None)
        super().reset_pet_revive_entry()

    def _pet_revive_quote(self, level, tax):
        """Return verified {fee: u32, price_profile: nonempty str}, or None."""
        return None

    def _pet_revive_payment_current(self, operation):
        return (operation is not None
                and self._pet_revive_is_current(operation['context'])
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def check_pet_revive_idle(self):
        if self.pet_revive_payment_pending is not None:
            raise ValueError('请等待宠物复活付款结果同步；不要重复提交')
        super().check_pet_revive_idle()

    def _pet_revive_gold(self):
        context = self.gold_context
        if (context is None or self.epoch != context[0]
                or self.client is not context[1] or self.world is not context[2]):
            raise ValueError('请等待当前金币同步')
        gold = self.world['player'].get('gold')
        if type(gold) is not int or not 0 <= gold <= 0xffffffff:
            raise ValueError('金币状态无效')
        return gold

    def _pet_revive_payment_service(self):
        if not self._pet_revive_is_current(self._pet_revive_context):
            raise ValueError('请等待当前恢复服务同步')
        flow, opened = self.pet_revive_flow, self._pet_revive_operation
        service = flow.service
        _service(service)
        if (flow.pending is not None or flow.uncertain or opened is None
                or opened['request_id'] != service['request_id']
                or not opened['write_started']):
            raise ValueError('恢复服务已失效，请重新读取')
        self._pet_revive_entity(opened['key'], service['npc'], service['resource'], opened)
        return service, opened

    def _pet_revive_candidates(self):
        self._pet_revive_ready()
        service, _ = self._pet_revive_payment_service()
        gold = self._pet_revive_gold()
        snapshot = self.owner_pets.snapshot()
        if snapshot['retired'] or not strict_equal(_rows(snapshot['records']), self.world['pets']):
            raise ValueError('宠物完整状态不一致，请重新同步')
        quotes = []
        for slot in range(20):
            record = snapshot['records'].get(f'1:{slot}')
            if record is None:
                continue
            view, projection = record['projection']['view'], record['projection']
            if (type(record['generation']) is not int or not 0 < record['generation'] <= SAFE_INTEGER
                    or type(view['variant']) is not int or view['variant'] != 1
                    or projection['stats_current'] is not True
                    or type(view['level']) is not int or not 0 <= view['level'] <= 65535
                    or type(view['equipment_slots']) is not int or not 0 <= view['equipment_slots'] <= 3):
                continue
            quote = self._pet_revive_quote(view['level'], service['tax_ratio_raw'])
            if (type(quote) is not dict or set(quote) != {'fee', 'price_profile'}
                    or type(quote['fee']) is not int or not 0 <= quote['fee'] <= 0xffffffff
                    or type(quote['price_profile']) is not str or not quote['price_profile'].strip()):
                continue
            quotes.append({'pocket_slot': slot, 'source_generation': record['generation'],
                           'level': view['level'], **quote, 'affordable': quote['fee'] <= gold})
        return snapshot, quotes

    def pet_revive_service_view(self):
        state = super().pet_revive_service_view()
        if self.pet_revive_payment_pending is None and state['service'] is not None:
            try:
                _, state['quotes'] = self._pet_revive_candidates()
            except (ValueError, KeyError, TypeError, AttributeError):
                # Missing/incomplete evidence disables price projection only.
                # It cannot break the established read-only service query.
                pass
        return state

    def publish_pet_revive_quotes(self):
        state = self.pet_revive_service_view()
        if not strict_equal(state, getattr(self, '_pet_revive_last_view', None)):
            self._publish_pet_revive()

    def pet_revive_operation_view(self):
        result = self.pet_revive_operation
        return deepcopy(result) if result and (result['epoch'] == self.epoch or result.get('prior_session') is True) else None

    def pet_revive_operations_view(self):
        # Recover a missed terminal receipt even when another tab has since
        # started a newer operation. Never expose private intent/source data.
        return [deepcopy(receipt['result'])
                for receipt in self.pet_revive_payment_requests.values()
                if receipt['result']['epoch'] == self.epoch]

    def _publish_pet_revive_payment(self, operation):
        if self._pet_revive_payment_current(operation):
            self.pet_revive_operation = deepcopy(operation['receipt']['result'])
            if self.pet_revive_operation['status'] != 'pending':
                self.last_pet_revive_operation = deepcopy(self.pet_revive_operation)
                self._last_pet_revive_character = operation['character']
            self.emit('pet_revive_operation', operation=deepcopy(self.pet_revive_operation))

    def finish_pet_revive_payment(self, operation, status='unconfirmed'):
        receipt = operation['receipt']
        if receipt['result']['status'] != 'pending':
            return
        if status == 'unconfirmed':
            status = operation['pure'].finish_unconfirmed()
        receipt['result']['status'] = status
        self._publish_pet_revive_payment(operation)
        if self.pet_revive_payment_pending is operation:
            self.pet_revive_payment_pending = None

    def invalidate_pet_revive_payment(self):
        if self.pet_revive_payment_pending is not None:
            self.finish_pet_revive_payment(self.pet_revive_payment_pending)

    def _recover_pet_revive_payment(self, operation):
        if not self._pet_revive_payment_current(operation):
            return
        context = operation['context']
        self.set_phase('reconnecting', reason='Pet revive payment requires authoritative resync')
        # Phase intentionally invalidates entry ownership. Only the captured
        # client/world/zone may be closed; never a replacement connection.
        if self._pet_revive_owned(context):
            context[4].writer.transport.abort()

    def abort_pet_revive_payment(self):
        operation = self.pet_revive_payment_pending
        if operation is not None:
            self.finish_pet_revive_payment(operation)
            self._recover_pet_revive_payment(operation)

    def invalidate_pet_revive_npc(self, key):
        operation = self.pet_revive_payment_pending
        if operation is not None and key == operation['key']:
            self.abort_pet_revive_payment()
        super().invalidate_pet_revive_npc(key)

    def observe_pet_revive_payment(self, body, before, after, gold_before, gold_after):
        operation = self.pet_revive_payment_pending
        if not self._pet_revive_payment_current(operation):
            return
        if not operation['write_started'] or body[0] == 0x6e:
            self.abort_pet_revive_payment()
            return
        try:
            self._pet_revive_payment_service_continuity(operation)
            status = operation['pure'].observe(
                body, before, after, self.epoch, self.skill_rx_seq,
                gold_before=gold_before, gold_after=gold_after)
        except ValueError:
            self.abort_pet_revive_payment()
            return
        operation['observed_gold'] = gold_after
        if status:
            self.finish_pet_revive_payment(operation, status)
            if status == 'conflict':
                self._recover_pet_revive_payment(operation)

    def _pet_revive_payment_service_continuity(self, operation):
        service = operation['receipt']['intent']['expected_service']
        flow = self.pet_revive_flow
        if (flow.pending is not None or flow.uncertain
                or flow.service is not None and not strict_equal(flow.service, service)):
            raise ValueError('Pet revive service changed during payment')
        # A local close leaves service=None and only hides the window. It is
        # allowed after write; replacing/removing the real NPC is never allowed.
        self._pet_revive_entity(operation['key'], service['npc'], service['resource'], operation)

    def check_pet_revive_payment_continuity(self):
        operation = self.pet_revive_payment_pending
        if not self._pet_revive_payment_current(operation):
            return
        try:
            if self._pet_revive_gold() != operation['observed_gold']:
                raise ValueError('Unobserved balance change')
            self._pet_revive_payment_service_continuity(operation)
        except ValueError:
            self.abort_pet_revive_payment()

    def _pet_revive_payment_selection(self, obj, frozen=None):
        snapshot, quotes = self._pet_revive_candidates()
        service, opened = self._pet_revive_payment_service()
        quote = next((row for row in quotes if row['pocket_slot'] == obj['pocket_slot']), None)
        if (quote is None or not quote['affordable']
                or not strict_equal(service, obj['expected_service'])
                or not strict_equal(self.world['pets'].get(f"1:{obj['pocket_slot']}"), obj['expected_source'])
                or quote['fee'] != obj['expected_fee'] or self._pet_revive_gold() != obj['expected_gold']
                or frozen is not None and (not strict_equal(snapshot, frozen['snapshot'])
                    or not strict_equal(quote, frozen['quote']))):
            raise ValueError('宠物、服务、可信费用或金币已变化，请重新选择')
        return snapshot, quote, opened

    async def revive_one_pet(self, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id', 'pocket_slot', 'expected_source',
                      'expected_service', 'expected_fee', 'expected_gold'}
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('无效单只复活确认字段')
            if (type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or not self._owner_pet_current()
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['pocket_slot']) is not int or not 0 <= obj['pocket_slot'] < 20
                    or type(obj['expected_source']) is not dict
                    or type(obj['expected_service']) is not dict
                    or not strict_equal(obj, obj)
                    or any(type(obj[k]) is not int or not 0 <= obj[k] <= 0xffffffff
                           for k in ('expected_fee', 'expected_gold'))):
                raise ValueError('无效或过期的单只复活身份')
            cached = self.pet_revive_payment_requests.get(obj['request_id'])
            if cached is not None:
                if not strict_equal(cached['intent'], obj):
                    raise ValueError('复活付款编号已用于不同确认')
                return deepcopy(cached['result'])
            if len(self.pet_revive_payment_requests) >= 256:
                raise ValueError('本次入图复活付款请求已达上限，请重新登录')
            self.check_shop_idle()
            self._pet_revive_other_idle()
            obj = deepcopy(obj)
            snapshot, quote, opened = self._pet_revive_payment_selection(obj)
            def prepare():
                return PetReviveIntent(obj['request_id'], obj['pocket_slot'], self.owner_pets,
                    expected_source=snapshot['records'][f"1:{obj['pocket_slot']}"],
                    service=self.pet_revive_flow.service, expected_service=obj['expected_service'],
                    fee=quote['fee'], gold=obj['expected_gold'], sequence=self.skill_rx_seq)
            pure = prepare()
            receipt = {'intent': deepcopy(obj), 'result': {**pure.public(), 'status': 'pending'}}
            operation = {'pure': pure, 'receipt': receipt, 'write_started': False,
                         'context': self._pet_revive_context, 'owner_context': self.owner_pet_context,
                         'snapshot': snapshot, 'quote': quote, 'observed_gold': obj['expected_gold'],
                         'character': self.world['player'].get('name'),
                         'key': opened['key'], 'entity': opened['entity'], 'cell': opened['cell']}
            self.pet_revive_payment_requests[obj['request_id']] = receipt
            self.pet_revive_payment_pending = operation
            self._publish_pet_revive_payment(operation)
            self.publish_pet_revive_quotes()

            def guard():
                if (not self._pet_revive_payment_current(operation)
                        or self.pet_revive_payment_pending is not operation):
                    return False
                try:
                    self._pet_revive_other_idle()
                    self._pet_revive_payment_selection(receipt['intent'], operation)
                    operation['pure'] = prepare()  # Current RX floor, under write lock.
                except ValueError:
                    return False
                operation['write_started'] = True
                return True
            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self.finish_pet_revive_payment(operation)
                    self._recover_pet_revive_payment(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._pet_revive_payment_current(operation):
                self.finish_pet_revive_payment(operation)
            if self.pet_revive_payment_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if receipt['result']['status'] == 'pending':
                        self.finish_pet_revive_payment(operation)
                        self._recover_pet_revive_payment(operation)
                self.task(expire())
            return deepcopy(receipt['result'])
