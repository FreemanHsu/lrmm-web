"""Bounded single-point character growth; authoritative BC, never optimistic.

The production dispatcher must call observe_growth after every successful
packet projection and check_growth_continuity afterwards. No retry/refund.
"""
import asyncio
from copy import copy, deepcopy
import re

from client import ProtocolError
from pet_equipment_session import PetEquipmentSession
from growth_intent import GrowthIntent
from pet_summon_session import SAFE_INTEGER, strict_equal

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class GrowthSession(PetEquipmentSession):
    def init_shop_purchase(self):
        self.growth_pending = None
        self.growth_requests = {}
        self.growth_operation = None
        self.last_growth_operation = None
        self._last_growth_character = None
        self._growth_context = None
        self._growth_uncertain = False
        super().init_shop_purchase()

    def reset_shop_purchase_entry(self):
        self.invalidate_growth()
        super().reset_shop_purchase_entry()
        self.growth_requests = {}
        previous = self.last_growth_operation
        character = self.world['player'].get('name')
        self.growth_operation = (
            dict(deepcopy(previous), prior_session=True)
            if previous and type(character) is str and character
            and character == self._last_growth_character else None)
        self._growth_uncertain = False
        self._growth_context = (self.epoch, self.client, self.world,
                                getattr(self.client, 'zone', None), self.entry_generation)

    def _growth_owned(self, context):
        return (context is not None and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3])

    def _growth_current(self, context):
        return (self._growth_owned(context) and self._growth_context is context
                and self.entry_generation == context[4])

    def _growth_operation_current(self, operation):
        return (operation is not None and self._growth_current(operation['context'])
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def invalidate_shop_purchase(self):
        self.invalidate_growth()
        super().invalidate_shop_purchase()

    def invalidate_growth(self):
        operation = self.growth_pending
        if operation is not None:
            self._finish_growth(operation)
            # set_phase revokes the owner/generation before this lifecycle hook.
            if (self._growth_owned(operation['context'])
                    and not strict_equal(self.growth_operation, operation['receipt']['result'])):
                self.growth_operation = deepcopy(operation['receipt']['result'])
                self.emit('growth_operation', operation=deepcopy(self.growth_operation))
            if self.growth_pending is operation:
                # A map transition may already have replaced epoch/world before
                # this lifecycle hook. Retain the revoked active request as
                # history, without publishing it into the new entry. Identity
                # of the pending pointer prevents an old callback replacing a
                # newer request; reset exposes history only to the same hero.
                self.last_growth_operation = deepcopy(operation['receipt']['result'])
                self._last_growth_character = operation['character']
                self.growth_pending = None
        self._growth_context = None

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        if self.growth_pending is not None or self._growth_uncertain:
            raise ValueError('请等待加点结果重新同步；不要重复提交')

    def _growth_other_idle(self):
        # Include equipment's own reservation, then its other shared gates.
        # Bypass only our growth reservation; never call the recursive public gate.
        super().check_shop_purchase_idle()
        self._equipment_other_idle()

    def growth_operation_view(self):
        result = self.growth_operation
        return (deepcopy(result) if result and
                (result['epoch'] == self.epoch or result.get('prior_session') is True) else None)

    def growth_operations_view(self):
        return [deepcopy(receipt['result']) for receipt in self.growth_requests.values()
                if receipt['result']['epoch'] == self.epoch]

    def _growth_public(self, operation):
        return dict(operation['pure'].public(), epoch=operation['context'][0])

    def _publish_growth(self, operation):
        if self._growth_operation_current(operation):
            self.growth_operation = deepcopy(operation['receipt']['result'])
            self.emit('growth_operation', operation=deepcopy(self.growth_operation))

    def _finish_growth(self, operation, status='unconfirmed'):
        if operation['receipt']['result']['status'] != 'pending':
            return
        if status in ('conflict', 'unconfirmed'):
            operation['pure'].finish(status)
        operation['receipt']['result'] = self._growth_public(operation)
        self._publish_growth(operation)
        if self.growth_pending is operation and self._growth_owned(operation['context']):
            self.last_growth_operation = deepcopy(operation['receipt']['result'])
            self._last_growth_character = operation['character']
            self.growth_pending = None
            if status != 'confirmed':
                self._growth_uncertain = True

    def _recover_growth(self, operation):
        if not self._growth_operation_current(operation):
            return
        context = operation['context']
        self.set_phase('reconnecting', reason='Growth requires authoritative resync')
        if self._growth_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    def _growth_ready(self):
        if not self._growth_current(self._growth_context):
            raise ValueError('请等待重新入图')
        # BB has no position parameter. Attack revokes spatial proof, not the
        # right to allocate stats. Preserve complete assets/alive/owner checks;
        # _growth_other_idle rejects active movement/combat and pending actions.
        return self._sale_ready()

    def _growth_selection(self, obj, frozen=None):
        if not self._growth_current(self._growth_context):
            raise ValueError('请等待重新入图')
        snapshot = self._growth_ready()
        self._growth_other_idle()
        player = self.world['player']
        expected = {key: player.get(key) for key in ('level', 'free_points', 'stats')}
        if not strict_equal(expected, obj['expected']):
            raise ValueError('角色属性已变化，请重新选择')
        result = dict(snapshot=snapshot, inventory=deepcopy(self.world['inventory']),
                      role=deepcopy(player))
        if frozen is not None and any(not strict_equal(result[k], frozen[k]) for k in result):
            raise ValueError('角色、物品或宠物状态已变化，请重新选择')
        return result

    async def allocate_player_stat(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'attribute', 'expected'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None):
                raise ValueError('无效或过期的加点确认字段')
            obj = deepcopy(obj)
            # Pure validation is deliberately also applied to cached requests.
            pure = GrowthIntent(obj['request_id'], obj['attribute'], obj['expected'],
                                sequence=self.skill_rx_seq)
            if not self._growth_current(self._growth_context):
                raise ValueError('请等待重新入图')
            cached = self.growth_requests.get(obj['request_id'])
            if cached is not None:
                if not strict_equal(cached['intent'], obj):
                    raise ValueError('加点编号已用于不同确认')
                return deepcopy(cached['result'])
            if len(self.growth_requests) >= 256:
                raise ValueError('本次入图加点请求已达上限，请重新登录')
            self.check_shop_idle()
            frozen = self._growth_selection(obj)
            receipt = dict(intent=deepcopy(obj), result=None)
            operation = dict(frozen, pure=pure, receipt=receipt,
                context=self._growth_context, owner_context=self.owner_pet_context,
                character=self.world['player'].get('name'), write_started=False,
                observed_role=deepcopy(frozen['role']), observed_pets=copy(self.owner_pets),
                sequence=self.skill_rx_seq)
            receipt['result'] = self._growth_public(operation)
            self.growth_pending = operation
            self.growth_requests[obj['request_id']] = receipt
            self._publish_growth(operation)

            def guard():
                if not self._growth_operation_current(operation) or self.growth_pending is not operation:
                    return False
                try:
                    self._growth_selection(obj, operation)
                    operation['pure'] = GrowthIntent(obj['request_id'], obj['attribute'],
                                                    obj['expected'], sequence=self.skill_rx_seq)
                except ValueError:
                    return False
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                return True

            try:
                # GameClient delegates to current zone.send; guard executes under
                # Connection.lock before framing, encryption state or any bytes.
                await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self._finish_growth(operation)
                    self._recover_growth(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._growth_operation_current(operation):
                self._finish_growth(operation)
            if self.growth_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if (self._growth_operation_current(operation)
                            and receipt['result']['status'] == 'pending'):
                        self._finish_growth(operation)
                        self._recover_growth(operation)
                self.task(expire())
            return deepcopy(receipt['result'])

    def observe_growth(self, body, sequence):
        operation = self.growth_pending
        if not self._growth_operation_current(operation) or not operation['write_started']:
            return
        if type(sequence) is not int or sequence <= operation['sequence']:
            return
        try:
            snapshot = self._growth_ready()
            self._growth_other_idle()
            if not isinstance(body, (bytes, bytearray)) or not body:
                raise ValueError('Invalid growth observation packet')
            # T404: XP/level/free-point refreshes are a distinct growth path,
            # including same-value XP or same-level B8. Never claim their BC
            # belongs to this single-point window. Projection remains applied.
            if body[0] in (0xb6, 0xb8) and (len(body) < 2 or body[1] == 3):
                raise ValueError('Concurrent player growth notification')
            # Only BC/BD may evolve the role in this window, never an equipment
            # appearance or other identity change. Replay, rather than predict +1.
            role = (self._equipment_expected_role(operation, body)
                    if body[0] in (0xbc, 0xbd) else deepcopy(operation['observed_role']))
            pets = copy(operation['observed_pets'])
            if body[0] in (0xbc, 0xbd) and len(body) > 1 and body[1] < 3:
                pets.apply(body, self.epoch, sequence)
            if (not strict_equal(role, self.world['player'])
                    or not strict_equal(pets.snapshot(), snapshot)
                    or not strict_equal(operation['inventory'], self.world['inventory'])):
                raise ValueError('Unexpected growth asset or owner change')
            outcome = operation['pure'].observe(body, sequence=sequence, level=self.world['player']['level'])
        except ValueError:
            outcome = 'conflict'
        else:
            operation.update(observed_role=role, observed_pets=pets, sequence=sequence)
        if outcome in ('confirmed', 'conflict', 'unconfirmed'):
            self._finish_growth(operation, outcome)
            if outcome != 'confirmed':
                self._recover_growth(operation)
        else:
            operation['receipt']['result'] = self._growth_public(operation)
            self._publish_growth(operation)

    def check_growth_continuity(self):
        operation = self.growth_pending
        if not self._growth_operation_current(operation) or not operation['write_started']:
            return
        try:
            snapshot = self._growth_ready()
            self._growth_other_idle()
            if (not strict_equal(snapshot, operation['observed_pets'].snapshot())
                    or not strict_equal(self.world['player'], operation['observed_role'])
                    or not strict_equal(self.world['inventory'], operation['inventory'])):
                raise ValueError('Unobserved growth state change')
        except ValueError:
            self._finish_growth(operation, 'conflict')
            self._recover_growth(operation)
