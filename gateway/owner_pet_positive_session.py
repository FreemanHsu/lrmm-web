"""Fixed owner2/lv7 or owner7/lv5 -> own active pet; shared owner reservation.

The host wires the private sender and successful owner-pet before/after hook,
then calls continuity after each packet. No pet effect state is inferred.
"""
import asyncio
from copy import copy, deepcopy
import re

from bridge import now
from client import ProtocolError
from owner_pet_positive_intent import (OwnerPetPositive, PROFILE,
                                       owner_pet_positive_profile)
from pet_control import parse_pet_control
from pet_heal_session import PetHealSession
from pet_lifecycle import PetLifecycle
from pet_summon_session import SAFE_INTEGER, strict_equal
from skill_cast import skill_alarm

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class OwnerPetPositiveSession(PetHealSession):
    def init_skill_session(self):
        super().init_skill_session()
        self._owner_pet_positive_operation = None
        self._owner_pet_positive_requests = {}
        self._owner_pet_positive_history = None
        self._owner_pet_positive_history_character = None
        self._owner_pet_positive_uncertain = False

    def _owner_pet_positive_profile(self):
        """Trusted provider only; no static fallback or HTTP profile."""
        return None

    def owner_pet_positive_capability_view(self):
        value = self._owner_pet_positive_profile()
        return deepcopy(value) if strict_equal(value, PROFILE) else None

    def _owner_pet_positive_profiles(self):
        """Legacy hosts remain opt-in for their original single provider only."""
        value = self._owner_pet_positive_profile()
        return [] if value is None else [value]

    def owner_pet_positive_capabilities_view(self):
        values = self._owner_pet_positive_profiles()
        if type(values) is not list or len(values) > 2:
            return []
        result, previous = [], -1
        order = ((2, 7), (7, 5))
        for value in values:
            if type(value) is not dict:
                return []
            profile = owner_pet_positive_profile(value.get('skill'), value.get('level'))
            if profile is None or not strict_equal(value, profile):
                return []
            index = order.index((profile['skill'], profile['level']))
            if index <= previous:
                return []
            result.append(deepcopy(profile))
            previous = index
        return result

    def reset_skill_entry(self):
        super().reset_skill_entry()
        self._owner_pet_positive_requests = {}
        self._owner_pet_positive_uncertain = False
        previous = self.world.get('skill_operation')
        if (previous and previous.get('kind') == 'owner_pet_positive'
                and self._evasion_character() != self._owner_pet_positive_history_character):
            self.world['skill_operation'] = None

    def check_skill_idle(self):
        if self._owner_pet_positive_uncertain:
            raise ValueError('请等待主人对宠物技能结果重新同步；不要重复提交')
        super().check_skill_idle()

    def _opp_active(self):
        operation = self._owner_pet_positive_operation
        return (operation if operation is not None
                and self.skill_intent is operation['pure'] else None)

    def _opp_owned(self, operation):
        return (self.skill_is_current(operation['context'])
                and self._evasion_character() == operation['character'])

    def _opp_current(self, operation):
        return (self._opp_owned(operation)
                and self.entry_generation == operation['generation']
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def _opp_snapshot(self, target, *, skill=2, level=7):
        # This barrier excludes other businesses, not our shared reservation.
        # Do not call the heal selection or self effect-slot availability gate.
        current = self._evasion_snapshot()
        current['profile'] = next((value for value in self.owner_pet_positive_capabilities_view()
                                   if (value['skill'], value['level']) == (skill, level)), None)
        if current['profile'] is None:
            raise ValueError('当前主人对宠物技能配置尚未核验')
        if (not strict_equal(current['role']['entity_id'], target['id'])
                or not strict_equal(self.entry_generation, target['entry_generation'])):
            raise ValueError('目标主人或入图代次已变化')
        record = current['snapshot']['records'].get(f"0:{target['kind']}")
        if record is None or not strict_equal(record['generation'], target['generation']):
            raise ValueError('目标宠物已移除或换代')
        projection = record['projection']
        view, stats = projection['view'], projection['view']['stats']
        if (projection['stats_current'] is not True
                or not strict_equal(view['resource'], target['resource'])
                or not strict_equal(view['level'], target['level'])
                or not strict_equal(view['storage'], 0)
                or not strict_equal(view['slot'], target['kind'])
                or not strict_equal(view['variant'], 0)
                or type(stats) is not list or len(stats) != 14
                or any(type(v) is not int or not 0 <= v <= 65535 for v in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or view.get('status', 0) != 0 or view['hp'] != stats[10]
                or view['max_hp'] != stats[12]):
            raise ValueError('目标宠物完整属性或存活状态不符')
        learned = [row for row in current['skills'] if row['skill'] == current['profile']['skill']]
        if len(learned) != 1 or not strict_equal(learned[0]['level'], current['profile']['level']):
            raise ValueError('尚未学会所选等级的主人对宠物技能')
        current['positions'] = self._pet_heal_positions(
            dict(slot=target['kind'], generation=target['generation']))
        if any(self.latest[slot].get('position_requires_resync') is True
               for slot in (0, target['kind'] + 1)):
            raise ValueError('请先同步主人与目标宠物位置')
        return current

    def _opp_selection(self, obj, frozen=None):
        current = self._opp_snapshot(obj['target'], skill=obj['expected']['skill'],
                                     level=obj['expected']['level'])
        if current['role']['stats'][11] != obj['expected']['mp']:
            raise ValueError('主人MP已变化，请重新选择')
        if now() < self.skill_cooldown_until:
            raise ValueError('主人技能共享冷却尚未结束')
        if frozen is not None and not strict_equal(current, frozen):
            raise ValueError('主人、宠物、位置或完整资产已变化')
        return current

    def _opp_consistent(self, operation, role=None, pets=None):
        if not self._opp_current(operation):
            raise ValueError('主人对宠物技能归属已变化')
        current = self._opp_snapshot(operation['intent']['target'],
                skill=operation['intent']['expected']['skill'],
                level=operation['intent']['expected']['level'])
        expected = dict(operation['frozen'],
                        role=operation['role'] if role is None else role,
                        snapshot=operation['pets'] if pets is None else pets)
        if not strict_equal(current, expected):
            raise ValueError('技能期间出现未归属的角色、技能、位置或资产变化')

    def _publish_opp(self, operation):
        result = dict(operation['pure'].public(), epoch=operation['context'][0],
                      started_ms=operation['started_ms'])
        operation['result'] = result
        operation['requests'][result['request_id']] = deepcopy(result)
        if self._opp_owned(operation):
            self.world['skill_operation'] = deepcopy(result)
            self.emit('skill_operation', operation=deepcopy(result))

    def finish_skill(self, outcome):
        operation = self._opp_active()
        if operation is None:
            return super().finish_skill(outcome)
        if outcome in ('unconfirmed', 'conflict'):
            operation['pure'].finish(outcome)
        self._publish_opp(operation)
        self.last_skill_operation = deepcopy(operation['result'])
        self._owner_pet_positive_history = deepcopy(operation['result'])
        self._owner_pet_positive_history_character = operation['character']
        self._owner_pet_positive_uncertain = operation['result']['status'] in ('unconfirmed', 'conflict')
        self.skill_intent = self.skill_context = None
        self._owner_pet_positive_operation = None

    def _recover_opp(self, operation):
        # A replaced owner context can require recovery, a new entry cannot.
        if (not self._opp_owned(operation)
                or self.entry_generation != operation['generation']):
            return
        self.set_phase('reconnecting', reason='Owner pet skill requires authoritative resync')
        if self._opp_owned(operation) and operation['context'][3] is not None:
            operation['context'][3].writer.transport.abort()

    def _opp_outcome(self, operation, outcome):
        if outcome:
            self.finish_skill(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self._recover_opp(operation)
        else:
            self._publish_opp(operation)

    async def cast_owner_pet_positive(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected', 'target'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected']) is not dict
                    or set(obj['expected']) != {'skill', 'level', 'mp'}
                    or any(type(v) is not int for v in obj['expected'].values())
                    or not 0 <= obj['expected']['mp'] <= 65535):
                raise ValueError('无效或过期的主人对宠物技能确认字段')
            profile = owner_pet_positive_profile(obj['expected']['skill'], obj['expected']['level'])
            if profile is None or obj['expected']['mp'] < profile['mp_cost']:
                raise ValueError('无效的主人对宠物技能或MP前像')
            obj = deepcopy(obj)
            # Pure validation owns the exact six target keys and numeric bounds.
            OwnerPetPositive(obj['request_id'], obj['target'], self.skill_rx_seq,
                             mp=obj['expected']['mp'], max_mp=65535,
                             skill=profile['skill'], level=profile['level'])
            rid = obj['request_id']
            if (rid in getattr(self, '_pet_target_requests', {})
                    or rid in getattr(self, '_pet_positive_requests', {})):
                raise ValueError('技能编号已用于宠物技能')
            cached = self.skill_requests.get(rid)
            if cached is not None:
                original = self._owner_pet_positive_requests.get(rid)
                if (cached.get('kind') != 'owner_pet_positive' or original is None
                        or not strict_equal(original['intent'], obj)
                        or original['character'] != self._evasion_character()):
                    raise ValueError('技能编号已用于不同确认')
                return deepcopy(cached)
            for history in (self._owner_pet_positive_history, self._pet_heal_history,
                            self._evasion_history, self.last_skill_operation):
                if history and history['request_id'] == rid:
                    raise ValueError('历史技能编号不能用于新的发送')
            if len(self.skill_requests) >= 256:
                raise ValueError('本次会话技能请求已达上限')
            self.check_skill_idle()
            frozen = self._opp_selection(obj)

            def make_intent():
                return OwnerPetPositive(rid, obj['target'], self.skill_rx_seq,
                    mp=obj['expected']['mp'], max_mp=frozen['role']['stats'][13],
                    skill=frozen['profile']['skill'], level=frozen['profile']['level'])

            pure = make_intent()
            context = (self.epoch, self.client, self.world, self.client.zone)
            operation = dict(pure=pure, intent=obj, context=context, generation=self.entry_generation,
                owner_context=self.owner_pet_context, character=self._evasion_character(), frozen=frozen,
                role=deepcopy(frozen['role']), pets=deepcopy(frozen['snapshot']), sequence=self.skill_rx_seq,
                write_started=False, started_ms=now(), requests=self.skill_requests, result=None)
            self._owner_pet_positive_operation = operation
            self.skill_intent, self.skill_context = pure, context
            self.skill_started_ms = operation['started_ms']
            self._owner_pet_positive_requests[rid] = dict(intent=obj, character=operation['character'])
            self._publish_opp(operation)

            def guard():
                if (self._opp_active() is not operation or not self._opp_current(operation)
                        or operation['write_started']):
                    return False
                try:
                    self._opp_selection(obj, frozen)
                except ValueError:
                    return False
                return True

            def written():
                # Private sender invokes after guard under Connection.lock,
                # synchronously before framing/write; a reservation has no CD.
                operation['pure'] = self.skill_intent = make_intent()
                operation['started_ms'] = self.skill_started_ms = now()
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                self.skill_cooldown_until = max(self.skill_cooldown_until,
                    operation['started_ms'] + frozen['profile']['cooldown_ms'])
                self._publish_opp(operation)

            sender_options = {}
            if (profile['skill'], profile['level']) != (2, 7):
                sender_options = dict(skill=profile['skill'], level=profile['level'])
            try:
                await asyncio.wait_for(context[1].send_owner_pet_positive_guarded(
                    frozen['role']['entity_id'], obj['target']['kind'], guard,
                    on_write_started=written, **sender_options), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if self._opp_active() is operation:
                    self.finish_skill('unconfirmed')
                    self._recover_opp(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if self._opp_active() is operation and not self._opp_current(operation):
                self.finish_skill('unconfirmed')
            if self._opp_active() is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._opp_active() is operation:
                        self.finish_skill('unconfirmed')
                        self._recover_opp(operation)
                self.task(expire())
            return deepcopy(operation['result'])

    def _opp_observing(self):
        operation = self._opp_active()
        if operation is None:
            return None
        if not self._opp_current(operation):
            self._opp_outcome(operation, 'unconfirmed')
            return None
        if not operation['write_started'] or self.skill_rx_seq <= operation['sequence']:
            return None
        return operation

    def observe_skill_stats(self, values):
        if self._opp_active() is None:
            return super().observe_skill_stats(values)
        operation = self._opp_observing()
        if operation is None:
            return
        try:
            if (type(values) is not dict or any(type(k) is not int or not 0 <= k < 14
                    or type(v) is not int or not 0 <= v <= 65535 for k, v in values.items())):
                raise ValueError('Invalid owner stat observation')
            role = deepcopy(operation['role'])
            for key, value in values.items():
                if (key not in (10, 11) and role['stats'][key] != value
                        or key == 10 and value < role['stats'][key]):
                    raise ValueError('Unexpected owner stat change')
                role['stats'][key] = value
                if key == 10:
                    role['hp'] = value
            self._opp_consistent(operation, role=role)
            outcome = operation['pure'].observe_stats(values, self.skill_rx_seq)
            operation.update(role=role, sequence=self.skill_rx_seq)
        except ValueError:
            outcome = 'conflict'
        self._opp_outcome(operation, outcome)

    def observe_skill_alarm(self, packet):
        if self._opp_active() is None:
            return super().observe_skill_alarm(packet)
        alarm = skill_alarm(packet)
        self.emit('skill_result', **alarm)
        operation = self._opp_observing()
        if operation is None:
            return
        try:
            self._opp_consistent(operation)
            outcome = operation['pure'].observe_alarm(alarm, self.skill_rx_seq)
            operation['sequence'] = self.skill_rx_seq
        except ValueError:
            outcome = 'conflict'
        self._opp_outcome(operation, outcome)

    def observe_owner_pet_positive_owner(self, body, before, after):
        operation = self._opp_observing()
        if operation is None:
            return
        try:
            if (not isinstance(before, PetLifecycle) or not isinstance(after, PetLifecycle)
                    or not strict_equal(before.snapshot(), operation['pets'])
                    or not strict_equal(after.snapshot(), self.owner_pets.snapshot())
                    or after.snapshot()['last_sequence'] != self.skill_rx_seq):
                raise ValueError('Missing or stale owner pet observation')
            self._opp_snapshot(operation['intent']['target'],
                skill=operation['intent']['expected']['skill'],
                level=operation['intent']['expected']['level'])
            parsed = parse_pet_control(body)
            if parsed['opcode'] not in (0xbc, 0xbd):
                raise ValueError('Unexpected owner pet lifecycle change')
            previous = before.snapshot()['records'].get(f"0:{parsed['active_slot']}")
            if previous is None:
                raise ValueError('Missing live pet source')
            old = previous['projection']['view']
            values = (dict(enumerate(parsed['stats'])) if parsed['opcode'] == 0xbc
                      else {parsed['index']: parsed['value']})
            if (any((v < old['stats'][k] if k in (10, 11) else v != old['stats'][k])
                    for k, v in values.items())
                    or parsed['opcode'] == 0xbc and parsed['synergy'] != old['synergy']):
                raise ValueError('Unexpected pet stat change')
            if (values.get(10, old['stats'][10]) > old['stats'][12]
                    or values.get(11, old['stats'][11]) > old['stats'][13]):
                raise ValueError('Pet vital exceeds current maximum')
            candidate = copy(before)
            candidate.apply(body, self.epoch, self.skill_rx_seq)
            pets = candidate.snapshot()
            if not strict_equal(pets, after.snapshot()):
                raise ValueError('Pet packet does not match full applied state')
            self._opp_consistent(operation, pets=pets)
            outcome = operation['pure'].observe_other(self.skill_rx_seq)
            operation.update(pets=pets, sequence=self.skill_rx_seq)
        except ValueError:
            outcome = 'conflict'
        self._opp_outcome(operation, outcome)

    def check_owner_pet_positive_continuity(self):
        operation = self._opp_active()
        if operation is None:
            return
        if not self._opp_current(operation):
            self._opp_outcome(operation, 'unconfirmed')
            return
        if not operation['write_started']:
            return
        try:
            self._opp_consistent(operation)
            outcome = operation['pure'].observe_other(self.skill_rx_seq)
            operation['sequence'] = max(operation['sequence'], self.skill_rx_seq)
        except ValueError:
            outcome = 'conflict'
        self._opp_outcome(operation, outcome)
