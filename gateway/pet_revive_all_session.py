"""Bounded C7 adapter: complete pocket set, conservative budget, no retry.

The existing dispatcher applies real assets first. Only the pure model binds
individual BE/A4 pairs; reconnect snapshots never complete an old receipt.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from pet_revive_payment_session import PetRevivePaymentSession
from pet_summon_session import SAFE_INTEGER, strict_equal

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class PetReviveAllSession(PetRevivePaymentSession):
    def init_pet_revive_session(self):
        self.pet_revive_all_pending = None
        self.pet_revive_all_requests = {}
        self.pet_revive_all_operation = None
        self.last_pet_revive_all_operation = None
        self._last_pet_revive_all_character = None
        super().init_pet_revive_session()

    def reset_pet_revive_entry(self):
        self.invalidate_pet_revive_payment()
        self.pet_revive_all_requests = {}
        previous = self.last_pet_revive_all_operation
        character = self.world['player'].get('name')
        self.pet_revive_all_operation = (
            {**deepcopy(previous), 'prior_session': True}
            if previous and type(character) is str and character
            and character == self._last_pet_revive_all_character else None)
        super().reset_pet_revive_entry()

    def check_pet_revive_idle(self):
        if self.pet_revive_all_pending is not None:
            raise ValueError('请等待全体宠物复活结果同步；不要重复提交')
        super().check_pet_revive_idle()

    def _pet_revive_shared_id(self, obj, *, bulk):
        own, other = ((self.pet_revive_all_requests, self.pet_revive_payment_requests)
                      if bulk else (self.pet_revive_payment_requests, self.pet_revive_all_requests))
        request_id = obj['request_id']
        if request_id in other:
            raise ValueError('复活编号已用于另一种复活确认')
        # Called under request_lock, also by the final guard after reservation.
        if request_id not in own and len(own) + len(other) >= 256:
            raise ValueError('本次入图复活请求已达上限，请重新登录')

    def _pet_revive_payment_selection(self, obj, frozen=None):
        # The inherited one path acquires request_lock before this hook. A
        # pre-super async override would leave a race for the last ID/slot.
        self._pet_revive_shared_id(obj, bulk=False)
        return super()._pet_revive_payment_selection(obj, frozen)

    def _pet_revive_all_snapshot(self):
        self._pet_revive_ready()
        if type(self.owner_pets) is not PetLifecycle:
            raise ValueError('缺少完整宠物来源')
        snapshot = self.owner_pets.snapshot()
        if (snapshot['retired'] or not strict_equal(snapshot, snapshot)
                or not strict_equal(_rows(snapshot['records']), self.world['pets'])):
            raise ValueError('宠物完整状态不一致，请重新同步')
        return snapshot

    def _pet_revive_all_candidates(self):
        snapshot = self._pet_revive_all_snapshot()
        service, _ = self._pet_revive_payment_service()
        gold = self._pet_revive_gold()
        prices, targets = {}, []
        # Capture this provider only for this calculation; never cache a price
        # across a provider replacement, current service or entry generation.
        provider = self._pet_revive_quote
        for slot in range(20):
            record = snapshot['records'].get(f'1:{slot}')
            if record is None:
                continue
            projection = record['projection']
            view = projection['view']
            if (type(record['generation']) is not int or not 0 < record['generation'] <= SAFE_INTEGER
                    or type(view['storage']) is not int or view['storage'] != 1
                    or type(view['slot']) is not int or view['slot'] != slot
                    or type(view['variant']) is not int or view['variant'] not in (0, 1)
                    or projection['stats_current'] is not True
                    or type(view['level']) is not int or not 0 <= view['level'] <= 65535
                    or type(view['equipment_slots']) is not int or not 0 <= view['equipment_slots'] <= 3):
                raise ValueError('全体复活需要全部口袋完整且状态已知')
            if view['variant'] == 0:
                continue
            level = view['level']
            if level not in prices:
                values = []
                for tax in range(256):
                    price = provider(level, tax)
                    if (type(price) is not dict or set(price) != {'fee', 'price_profile'}
                            or type(price['fee']) is not int or not 0 <= price['fee'] <= 0xffffffff
                            or type(price['price_profile']) is not str or not price['price_profile'].strip()
                            or values and price['price_profile'] != values[0]['price_profile']):
                        raise ValueError('全体复活最高费用尚未核实')
                    values.append(deepcopy(price))
                prices[level] = {**values[service['tax_ratio_raw']],
                                 'maximum_fee': max(price['fee'] for price in values)}
            targets.append(dict(pocket_slot=slot, source_generation=record['generation'],
                                level=level, **prices[level]))
        total = sum(row['fee'] for row in targets)
        maximum = sum(row['maximum_fee'] for row in targets)
        if (not targets or max(total, maximum) > 0xffffffff
                or len({row['price_profile'] for row in targets}) != 1):
            raise ValueError('全体复活候选或费用总额无效')
        return snapshot, dict(profile_id='pet-revive-all-verified-v1', targets=targets,
                              quoted_total=total, maximum_total_fee=maximum,
                              gold_before=gold, affordable=gold >= maximum)

    def pet_revive_service_view(self):
        state = super().pet_revive_service_view()
        state['bulk_quote'] = None
        if self.pet_revive_all_pending is not None:
            state['quotes'] = []
        elif self.pet_revive_payment_pending is None and state['service'] is not None:
            try:
                _, state['bulk_quote'] = self._pet_revive_all_candidates()
            except (ValueError, KeyError, TypeError, AttributeError):
                pass  # Incomplete bulk evidence cannot break the read-only query.
        return state

    def pet_revive_all_operation_view(self):
        result = self.pet_revive_all_operation
        return (deepcopy(result) if result and
                (result['epoch'] == self.epoch or result.get('prior_session') is True) else None)

    def pet_revive_all_operations_view(self):
        return [deepcopy(receipt['result']) for receipt in self.pet_revive_all_requests.values()
                if receipt['result']['epoch'] == self.epoch]

    def _publish_pet_revive_all(self, operation):
        if self._pet_revive_payment_current(operation):
            self.pet_revive_all_operation = deepcopy(operation['receipt']['result'])
            if self.pet_revive_all_operation['status'] != 'pending':
                self.last_pet_revive_all_operation = deepcopy(self.pet_revive_all_operation)
                self._last_pet_revive_all_character = operation['character']
            self.emit('pet_revive_all_operation', operation=deepcopy(self.pet_revive_all_operation))

    def finish_pet_revive_all(self, operation):
        if operation['receipt']['result']['status'] != 'pending':
            return
        operation['pure'].finish_unconfirmed()
        operation['receipt']['result'] = operation['pure'].public()
        self._publish_pet_revive_all(operation)
        if self.pet_revive_all_pending is operation:
            self.pet_revive_all_pending = None

    def invalidate_pet_revive_payment(self):
        operation = self.pet_revive_all_pending
        if operation is not None:
            self.finish_pet_revive_all(operation)
            # Scroll.reset calls this before All.reset, and a new66 may already
            # have replaced owner_context. Retain only the pending operation
            # removed by this synchronous lifecycle hook, without publishing to
            # the new entry. Old async finish callbacks never archive history.
            self.last_pet_revive_all_operation = deepcopy(operation['receipt']['result'])
            self._last_pet_revive_all_character = operation['character']
        super().invalidate_pet_revive_payment()

    def abort_pet_revive_payment(self):
        operation = self.pet_revive_all_pending
        if operation is not None:
            self.finish_pet_revive_all(operation)
            self._recover_pet_revive_payment(operation)
        super().abort_pet_revive_payment()

    def invalidate_pet_revive_npc(self, key):
        operation = self.pet_revive_all_pending
        if operation is not None and key == operation['key']:
            self.abort_pet_revive_payment()
        super().invalidate_pet_revive_npc(key)

    def observe_pet_revive_payment(self, body, before, after, gold_before, gold_after):
        operation = self.pet_revive_all_pending
        if self._pet_revive_payment_current(operation):
            if not operation['write_started'] or body[0] == 0x6e:
                self.abort_pet_revive_payment()
            else:
                try:
                    self._pet_revive_payment_service_continuity(operation)
                    status = operation['pure'].observe(
                        body, before, after, self.epoch, self.skill_rx_seq,
                        gold_before=gold_before, gold_after=gold_after)
                except ValueError:
                    self.abort_pet_revive_payment()
                else:
                    operation['observed_gold'] = gold_after
                    operation['observed_snapshot'] = after.snapshot()
                    result = operation['pure'].public()
                    changed = not strict_equal(result, operation['receipt']['result'])
                    operation['receipt']['result'] = result
                    if changed:
                        self._publish_pet_revive_all(operation)
                    if status:
                        self.pet_revive_all_pending = None
                        if status in ('conflict', 'unconfirmed'):
                            self._recover_pet_revive_payment(operation)
        super().observe_pet_revive_payment(body, before, after, gold_before, gold_after)

    def check_pet_revive_payment_continuity(self):
        operation = self.pet_revive_all_pending
        if self._pet_revive_payment_current(operation):
            try:
                if (self._pet_revive_gold() != operation['observed_gold']
                        or not strict_equal(self.owner_pets.snapshot(), operation['observed_snapshot'])):
                    raise ValueError('Unobserved bulk revive state change')
                self._pet_revive_payment_service_continuity(operation)
            except ValueError:
                self.abort_pet_revive_payment()
        super().check_pet_revive_payment_continuity()

    def _pet_revive_all_selection(self, obj, frozen=None):
        self._pet_revive_shared_id(obj, bulk=True)
        snapshot, quote = self._pet_revive_all_candidates()
        service, opened = self._pet_revive_payment_service()
        pockets = [self.world['pets'].get(f'1:{slot}') for slot in range(20)]
        if (not quote['affordable'] or not strict_equal(service, obj['expected_service'])
                or not strict_equal(pockets, obj['expected_pockets'])
                or not strict_equal(quote['targets'], obj['expected_quotes'])
                or quote['gold_before'] != obj['expected_gold']
                or quote['maximum_total_fee'] != obj['maximum_total_fee']
                or frozen is not None and (not strict_equal(snapshot, frozen['snapshot'])
                    or not strict_equal(quote, frozen['quote']))):
            raise ValueError('完整口袋、服务、最高费用或金币已变化，请重新选择')
        return snapshot, quote, opened

    async def revive_all_pets(self, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id', 'expected_service', 'expected_pockets',
                      'expected_quotes', 'expected_gold', 'maximum_total_fee'}
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('无效全体复活确认字段')
            if (type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or not self._owner_pet_current()
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected_service']) is not dict
                    or type(obj['expected_pockets']) is not list or len(obj['expected_pockets']) != 20
                    or type(obj['expected_quotes']) is not list or not strict_equal(obj, obj)
                    or any(type(obj[key]) is not int or not 0 <= obj[key] <= 0xffffffff
                           for key in ('expected_gold', 'maximum_total_fee'))):
                raise ValueError('无效或过期的全体复活身份')
            self._pet_revive_shared_id(obj, bulk=True)
            cached = self.pet_revive_all_requests.get(obj['request_id'])
            if cached is not None:
                if not strict_equal(cached['intent'], obj):
                    raise ValueError('全体复活编号已用于不同确认')
                return deepcopy(cached['result'])
            self.check_shop_idle()
            self._pet_revive_other_idle()
            obj = deepcopy(obj)
            snapshot, quote, opened = self._pet_revive_all_selection(obj)

            def prepare():
                from pet_revive_all_intent import PetReviveAllIntent
                return PetReviveAllIntent(
                    obj['request_id'], self.owner_pets,
                    expected_pockets=[snapshot['records'].get(f'1:{slot}') for slot in range(20)],
                    service=self.pet_revive_flow.service, expected_service=obj['expected_service'],
                    quotes=quote['targets'], maximum_total_fee=quote['maximum_total_fee'],
                    gold=obj['expected_gold'], sequence=self.skill_rx_seq)

            pure = prepare()
            receipt = dict(intent=deepcopy(obj), result=pure.public())
            operation = dict(pure=pure, receipt=receipt, write_started=False,
                             context=self._pet_revive_context, owner_context=self.owner_pet_context,
                             snapshot=snapshot, quote=quote, observed_snapshot=deepcopy(snapshot),
                             observed_gold=obj['expected_gold'], character=self.world['player'].get('name'),
                             key=opened['key'], entity=opened['entity'], cell=opened['cell'])
            self.pet_revive_all_requests[obj['request_id']] = receipt
            self.pet_revive_all_pending = operation
            self._publish_pet_revive_all(operation)
            self.publish_pet_revive_quotes()

            def guard():
                if (not self._pet_revive_payment_current(operation)
                        or self.pet_revive_all_pending is not operation):
                    return False
                try:
                    # Exclude only this reservation; one/query and scroll still
                    # cannot acquire the shared economic lane before this write.
                    super(PetReviveAllSession, self).check_pet_revive_idle()
                    if getattr(self, 'pet_revive_scroll_pending', None) is not None:
                        raise ValueError('请等待宠物复活卷轴结果同步')
                    self._pet_revive_other_idle()
                    self._pet_revive_all_selection(receipt['intent'], operation)
                    operation['pure'] = prepare()
                except ValueError:
                    return False
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self.finish_pet_revive_all(operation)
                    self._recover_pet_revive_payment(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._pet_revive_payment_current(operation):
                self.finish_pet_revive_all(operation)
            if self.pet_revive_all_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if receipt['result']['status'] == 'pending':
                        self.finish_pet_revive_all(operation)
                        self._recover_pet_revive_payment(operation)
                self.task(expire())
            return deepcopy(receipt['result'])
