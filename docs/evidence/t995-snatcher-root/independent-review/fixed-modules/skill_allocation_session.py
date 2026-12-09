"""Bounded existing-skill SP allocation; authoritative 46/47, never optimistic.

The production dispatcher must call observe_skill_allocation after every successful
packet projection and check_skill_allocation_continuity afterwards. No retry/refund.
"""
import asyncio
from copy import copy, deepcopy
import re

from client import ProtocolError
from growth_session import GrowthSession
from owner_pet_session import _rows
from pet_revive_scroll import _inventory
from shop_sale_session import REQUIRED
from skill_allocation import allocation_request, allocation_result
from skills import skill_points
from skill_allocation import SkillAllocationIntent
from pet_summon_session import SAFE_INTEGER, strict_equal

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class SkillAllocationSession(GrowthSession):
    def init_shop_purchase(self):
        self.skill_allocation_pending = None
        self.skill_allocation_requests = {}
        self.skill_allocation_operation = None
        self.last_skill_allocation_operation = None
        self._last_skill_allocation_character = None
        self._skill_allocation_context = None
        self._skill_allocation_uncertain = False
        super().init_shop_purchase()

    def reset_shop_purchase_entry(self):
        self.invalidate_skill_allocation()
        super().reset_shop_purchase_entry()
        self.skill_allocation_requests = {}
        previous = self.last_skill_allocation_operation
        character = self.world['player'].get('name')
        self.skill_allocation_operation = (
            dict(deepcopy(previous), prior_session=True)
            if previous and type(character) is str and character
            and character == self._last_skill_allocation_character else None)
        self._skill_allocation_uncertain = False
        self._skill_allocation_context = (self.epoch, self.client, self.world,
                                           getattr(self.client, 'zone', None), self.entry_generation)

    def _skill_allocation_owned(self, context):
        return (context is not None and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3])

    def _skill_allocation_current(self, context):
        return (self._skill_allocation_owned(context) and self._skill_allocation_context is context
                and self.entry_generation == context[4])

    def _skill_allocation_operation_current(self, operation):
        return (operation is not None and self._skill_allocation_current(operation['context'])
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def invalidate_shop_purchase(self):
        self.invalidate_skill_allocation()
        super().invalidate_shop_purchase()

    def invalidate_skill_allocation(self):
        operation = self.skill_allocation_pending
        if operation is not None:
            self._finish_skill_allocation(operation)
            # set_phase revokes the owner/generation before this lifecycle hook.
            if (self._skill_allocation_owned(operation['context'])
                    and not strict_equal(self.skill_allocation_operation, operation['receipt']['result'])):
                self.skill_allocation_operation = deepcopy(operation['receipt']['result'])
                self.emit('skill_allocation_operation', operation=deepcopy(self.skill_allocation_operation))
            if self.skill_allocation_pending is operation:
                # A map transition may already have replaced epoch/world before
                # this lifecycle hook. Retain the revoked active request as
                # history, without publishing it into the new entry. Identity
                # of the pending pointer prevents an old callback replacing a
                # newer request; reset exposes history only to the same hero.
                self.last_skill_allocation_operation = deepcopy(operation['receipt']['result'])
                self._last_skill_allocation_character = operation['character']
                self.skill_allocation_pending = None
        self._skill_allocation_context = None

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        if self.skill_allocation_pending is not None or self._skill_allocation_uncertain:
            raise ValueError('请等待加点结果重新同步；不要重复提交')

    def _skill_allocation_other_idle(self):
        # Include growth/equipment reservations and all existing shared gates.
        # Bypass only this allocation reservation; never recurse into the public gate.
        super().check_shop_purchase_idle()
        self._growth_other_idle()

    def skill_allocation_operation_view(self):
        result = self.skill_allocation_operation
        return (deepcopy(result) if result and
                (result['epoch'] == self.epoch or result.get('prior_session') is True) else None)

    def skill_allocation_operations_view(self):
        return [deepcopy(receipt['result']) for receipt in self.skill_allocation_requests.values()
                if receipt['result']['epoch'] == self.epoch]

    def _skill_allocation_public(self, operation):
        return dict(operation['pure'].public(), epoch=operation['context'][0])

    def _publish_skill_allocation(self, operation):
        if self._skill_allocation_operation_current(operation):
            self.skill_allocation_operation = deepcopy(operation['receipt']['result'])
            self.emit('skill_allocation_operation', operation=deepcopy(self.skill_allocation_operation))

    def _finish_skill_allocation(self, operation, status='unconfirmed'):
        if operation['receipt']['result']['status'] != 'pending':
            return
        if status in ('conflict', 'unconfirmed'):
            operation['pure'].finish(status)
        operation['receipt']['result'] = self._skill_allocation_public(operation)
        self._publish_skill_allocation(operation)
        if self.skill_allocation_pending is operation and self._skill_allocation_owned(operation['context']):
            self.last_skill_allocation_operation = deepcopy(operation['receipt']['result'])
            self._last_skill_allocation_character = operation['character']
            self.skill_allocation_pending = None
            if status not in ('confirmed', 'rejected'):
                self._skill_allocation_uncertain = True

    def _recover_skill_allocation(self, operation):
        if not self._skill_allocation_operation_current(operation):
            return
        context = operation['context']
        self.set_phase('reconnecting', reason='Skill allocation requires authoritative resync')
        if self._skill_allocation_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    def _skill_allocation_profile(self, skill):
        """Trusted internal configuration hook; never supplied by HTTP."""
        return None

    def _skill_allocation_ready(self):
        # The original SP function has no alive, MP, hero-level, distance gate.
        w = self.world
        if (not self._skill_allocation_current(self._skill_allocation_context)
                or self.phase != 'online' or self.ready is not True
                or self.loaded is not True or not w
                or self.pet_snapshot.complete is not True or not self._owner_pet_current()
                or w.get('pets_snapshot_complete') is not True
                or w.get('skills_snapshot_complete') is not True
                or not REQUIRED.issubset(self.seen)):
            raise ValueError('请等待角色、技能、背包与宠物完整同步')
        gc = self.gold_context
        gold = w['player'].get('gold')
        if (gc is None or gc[0] != self.epoch or gc[1] is not self.client or gc[2] is not w
                or type(gold) is not int or not 0 <= gold <= 4200000000):
            raise ValueError('请等待当前金币同步')
        _inventory(w['inventory'])
        snapshot = self.owner_pets.snapshot()
        if snapshot['retired'] or not strict_equal(_rows(snapshot['records']), w['pets']):
            raise ValueError('宠物完整状态不一致，请重新同步')
        rows, seen = w.get('skills'), set()
        if type(rows) is not list or len(rows) > 32:
            raise ValueError('技能完整状态不一致，请重新同步')
        for row in rows:
            if (type(row) is not dict or set(row) != {'skill', 'level', 'allocated_sp'}
                    or type(row['skill']) is not int or not 1 <= row['skill'] <= 31
                    or row['skill'] in seen or type(row['level']) is not int
                    or not 0 <= row['level'] <= 9 or type(row['allocated_sp']) is not int
                    or not 0 <= row['allocated_sp'] <= 65535):
                raise ValueError('技能完整状态不一致，请重新同步')
            seen.add(row['skill'])
        points = w.get('skill_points')
        if type(points) is not int or not 0 <= points <= 65535:
            raise ValueError('请等待可用SP同步')
        return snapshot

    def _skill_allocation_selection(self, obj, frozen=None):
        snapshot = self._skill_allocation_ready()
        self._skill_allocation_other_idle()
        w = self.world
        row = next((row for row in w['skills'] if row['skill'] == obj['skill']), None)
        if row is None or not strict_equal(
                dict(level=row['level'], allocated_sp=row['allocated_sp'],
                     skill_points=w['skill_points']), obj['expected']):
            raise ValueError('当前已学技能或SP已变化，请重新选择')
        result = dict(snapshot=snapshot, inventory=deepcopy(w['inventory']),
                      role=deepcopy(w['player']), skills=deepcopy(w['skills']),
                      points=w['skill_points'], entry_map=w['map'],
                      profile=deepcopy(self._skill_allocation_profile(obj['skill'])))
        if frozen is not None and any(not strict_equal(result[k], frozen[k]) for k in result):
            raise ValueError('技能、角色、物品或宠物状态已变化，请重新选择')
        return result

    async def allocate_skill_points(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'skill', 'points', 'expected'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None):
                raise ValueError('无效或过期的加点确认字段')
            obj = deepcopy(obj)
            # Pure validation is deliberately also applied to cached requests.
            allocation_request(obj['skill'], obj['points'])
            pure = SkillAllocationIntent(obj['request_id'], obj['skill'], obj['points'], obj['expected'],
                self._skill_allocation_profile(obj['skill']), sequence=self.skill_rx_seq)
            if not self._skill_allocation_current(self._skill_allocation_context):
                raise ValueError('请等待重新入图')
            cached = self.skill_allocation_requests.get(obj['request_id'])
            if cached is not None:
                if not strict_equal(cached['intent'], obj):
                    raise ValueError('加点编号已用于不同确认')
                return deepcopy(cached['result'])
            if len(self.skill_allocation_requests) >= 256:
                raise ValueError('本次入图加点请求已达上限，请重新登录')
            self.check_shop_idle()
            frozen = self._skill_allocation_selection(obj)
            receipt = dict(intent=deepcopy(obj), result=None)
            operation = dict(frozen, pure=pure, receipt=receipt,
                context=self._skill_allocation_context, owner_context=self.owner_pet_context,
                character=self.world['player'].get('name'), write_started=False,
                observed_role=deepcopy(frozen['role']), observed_pets=copy(self.owner_pets),
                observed_skills=deepcopy(frozen['skills']), observed_points=frozen['points'],
                sequence=self.skill_rx_seq)
            receipt['result'] = self._skill_allocation_public(operation)
            self.skill_allocation_pending = operation
            self.skill_allocation_requests[obj['request_id']] = receipt
            self._publish_skill_allocation(operation)

            def guard():
                if not self._skill_allocation_operation_current(operation) or self.skill_allocation_pending is not operation:
                    return False
                try:
                    self._skill_allocation_selection(obj, operation)
                    operation['pure'] = SkillAllocationIntent(obj['request_id'], obj['skill'],
                        obj['points'], obj['expected'], operation['profile'], sequence=self.skill_rx_seq)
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
                    self._finish_skill_allocation(operation)
                    self._recover_skill_allocation(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._skill_allocation_operation_current(operation):
                self._finish_skill_allocation(operation)
            if self.skill_allocation_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if (self._skill_allocation_operation_current(operation)
                            and receipt['result']['status'] == 'pending'):
                        self._finish_skill_allocation(operation)
                        self._recover_skill_allocation(operation)
                self.task(expire())
            return deepcopy(receipt['result'])

    def observe_skill_allocation(self, body, sequence):
        operation = self.skill_allocation_pending
        if not self._skill_allocation_operation_current(operation) or not operation['write_started']:
            return
        if type(sequence) is not int or sequence <= operation['sequence']:
            return
        try:
            snapshot = self._skill_allocation_ready()
            self._skill_allocation_other_idle()
            if not isinstance(body, (bytes, bytearray)) or not body:
                raise ValueError('Invalid skill allocation observation packet')
            if (body[0] in (0x49, 0x4a)
                    or body[0] in (0xb6, 0xb8) and (len(body) < 2 or body[1] == 3)):
                raise ValueError('Concurrent skill or player growth notification')
            role = (self._equipment_expected_role(operation, body)
                    if body[0] in (0xbc, 0xbd) else deepcopy(operation['observed_role']))
            pets = copy(operation['observed_pets'])
            if body[0] in (0xbc, 0xbd) and len(body) > 1 and body[1] < 3:
                pets.apply(body, self.epoch, sequence)
            rows = deepcopy(operation['observed_skills'])
            points = operation['observed_points']
            if body[0] == 0x46:
                points = skill_points(body)
            elif body[0] == 0x47:
                result = allocation_result(body)
                replacements = {row['skill']: row for row in result['success']}
                if not replacements.keys() <= {row['skill'] for row in rows}:
                    raise ValueError('Unlearned skill in allocation response')
                rows = [deepcopy(replacements.get(row['skill'], row)) for row in rows]
            if (not strict_equal(role, self.world['player'])
                    or not strict_equal(pets.snapshot(), snapshot)
                    or not strict_equal(operation['inventory'], self.world['inventory'])
                    or not strict_equal(rows, self.world['skills'])
                    or not strict_equal(points, self.world['skill_points'])
                    or not strict_equal(operation['entry_map'], self.world['map'])):
                raise ValueError('Unexpected skill allocation asset or owner change')
            outcome = operation['pure'].observe(body, sequence=sequence)
        except ValueError:
            outcome = 'conflict'
        else:
            operation.update(observed_role=role, observed_pets=pets, sequence=sequence,
                             observed_skills=rows, observed_points=points)
        if outcome in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            self._finish_skill_allocation(operation, outcome)
            if outcome not in ('confirmed', 'rejected'):
                self._recover_skill_allocation(operation)
        else:
            operation['receipt']['result'] = self._skill_allocation_public(operation)
            self._publish_skill_allocation(operation)

    def check_skill_allocation_continuity(self):
        operation = self.skill_allocation_pending
        if not self._skill_allocation_operation_current(operation) or not operation['write_started']:
            return
        try:
            snapshot = self._skill_allocation_ready()
            self._skill_allocation_other_idle()
            if (not strict_equal(snapshot, operation['observed_pets'].snapshot())
                    or not strict_equal(self.world['player'], operation['observed_role'])
                    or not strict_equal(self.world['inventory'], operation['inventory'])
                    or not strict_equal(self.world['skills'], operation['observed_skills'])
                    or not strict_equal(self.world['skill_points'], operation['observed_points'])
                    or not strict_equal(self.world['map'], operation['entry_map'])):
                raise ValueError('Unobserved skill allocation state change')
        except ValueError:
            self._finish_skill_allocation(operation, 'conflict')
            self._recover_skill_allocation(operation)
