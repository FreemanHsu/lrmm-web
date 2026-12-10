"""Fixed 6/lv5 character -> own active pet; one shared skill reservation.

Host hooks: successful OwnerPetSession before/after apply, own stats/99,
packet-end continuity, and existing skill init/reset/invalidation hooks.
The private GameClient sender owns identity bytes and its actual write lock.
"""
import asyncio
from copy import copy, deepcopy
import re

from client import ProtocolError
from pet_control import parse_pet_control
from pet_heal_intent import PetHeal
from pet_lifecycle import PetLifecycle
from pet_summon_session import SAFE_INTEGER, strict_equal
from self_evasion_session import SelfEvasionSession
from skill_cast import skill_alarm

SEND_TIMEOUT = REPLY_TIMEOUT = 3
PROFILE = dict(skill=6, level=5, target='own_active_pet', mp_cost=70,
               max_distance=8, cooldown_ms=4000)


class PetHealSession(SelfEvasionSession):
    def init_skill_session(self):
        super().init_skill_session()
        self._pet_heal_operation = None
        self._pet_heal_requests = {}
        self._pet_heal_history = None
        self._pet_heal_history_character = None
        self._pet_heal_uncertain = False

    def _pet_heal_profile(self):
        """Trusted current configuration hook; disabled unless exactly proven."""
        return None

    def pet_heal_capability_view(self):
        value = self._pet_heal_profile()
        return deepcopy(value) if strict_equal(value, PROFILE) else None

    def reset_skill_entry(self):
        super().reset_skill_entry()
        self._pet_heal_requests = {}
        self._pet_heal_uncertain = False
        previous = self.world.get('skill_operation')
        if (previous and previous.get('kind') == 'pet_heal'
                and self._evasion_character() != self._pet_heal_history_character):
            self.world['skill_operation'] = None

    def check_skill_idle(self):
        if self._pet_heal_uncertain:
            raise ValueError('请等待宠物治愈结果重新同步；不要重复提交')
        super().check_skill_idle()

    def _pet_heal_active(self):
        operation = self._pet_heal_operation
        return (operation if operation is not None
                and self.skill_intent is operation['pure'] else None)

    def _pet_heal_owned(self, operation):
        return (self.skill_is_current(operation['context'])
                and self._evasion_character() == operation['character'])

    def _pet_heal_current(self, operation):
        return (self._pet_heal_owned(operation)
                and self.entry_generation == operation['generation']
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def _pet_heal_reused_id(self, obj):
        if type(obj) is dict and type(obj.get('request_id')) is str:
            request_id = obj['request_id']
            cached = self.skill_requests.get(request_id)
            if (cached and cached.get('kind') == 'pet_heal'
                    or self._pet_heal_history and self._pet_heal_history['request_id'] == request_id):
                raise ValueError('技能编号已用于不同确认或历史操作')

    async def cast_self_heal(self, obj):
        self._pet_heal_reused_id(obj)
        result = await super().cast_self_heal(obj)
        if result['kind'] != 'self_heal':
            raise ValueError('技能编号已用于不同确认')
        return result

    async def cast_self_evasion(self, obj):
        self._pet_heal_reused_id(obj)
        return await super().cast_self_evasion(obj)

    async def cast_self_effect(self, obj):
        self._pet_heal_reused_id(obj)
        return await super().cast_self_effect(obj)

    def _pet_heal_positions(self, target):
        if self.motion_proof is not True or self.motion_attack_tainted is not False:
            raise ValueError('请重新同步主人与宠物的权威位置')
        positions = []
        for slot, generation in ((0, 0), (target['slot'] + 1, target['generation'])):
            actor = self.latest.get(slot)
            if (type(actor) is not dict or type(actor.get('generation')) is not int
                    or actor['generation'] != generation or actor.get('position_valid') is not True
                    or type(actor.get('cell')) is not list or len(actor['cell']) != 2
                    or any(type(v) is not int or not 0 <= v <= 255 for v in actor['cell'])
                    or not strict_equal(actor['cell'], actor.get('target'))):
                raise ValueError('请等待主人与目标宠物停止移动并同步位置')
            positions.append(deepcopy(actor['cell']))
        if max(abs(a - b) for a, b in zip(*positions)) > 8:
            raise ValueError('目标宠物超出治愈距离，请重新选择')
        return positions

    def _pet_heal_snapshot(self, target, max_hp):
        # Complete entry barrier and business guard, bypassing only our skill
        # reservation. This also checks current role identity and effects.
        current = self._evasion_snapshot()
        current['profile'] = self.pet_heal_capability_view()
        if current['profile'] is None:
            raise ValueError('当前宠物治愈配置尚未核验')
        record = current['snapshot']['records'].get(f"0:{target['slot']}")
        if record is None or record['generation'] != target['generation']:
            raise ValueError('目标宠物已移除或换代，请重新选择')
        projection = record['projection']
        view, stats = projection['view'], projection['view']['stats']
        if (projection['stats_current'] is not True or view['resource'] != target['resource']
                or view['storage'] != 0 or view['slot'] != target['slot']
                or type(stats) is not list or len(stats) != 14
                or any(type(v) is not int or not 0 <= v <= 65535 for v in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or view.get('status') == 1 or view['hp'] != stats[10]
                or view['max_hp'] != stats[12] or stats[12] != max_hp):
            raise ValueError('目标宠物生命或完整属性已变化，请重新同步')
        if not any(row['skill'] == 6 and row['level'] == 5 for row in current['skills']):
            raise ValueError('尚未学会5级治愈术')
        current['positions'] = self._pet_heal_positions(target)
        return current

    def _pet_heal_selection(self, obj, frozen=None):
        expected, target = obj['expected'], obj['target']
        current = self._pet_heal_snapshot(target, expected['max_hp'])
        view = current['snapshot']['records'][f"0:{target['slot']}"]['projection']['view']
        if current['role']['stats'][11] != expected['mp'] or view['hp'] != expected['hp']:
            raise ValueError('主人MP或目标宠物HP已变化，请重新选择')
        from bridge import now
        if now() < self.skill_cooldown_until:
            raise ValueError('技能共享冷却尚未结束，请稍后再试')
        if frozen is not None and not strict_equal(current, frozen):
            raise ValueError('技能、角色、位置或资产已变化，请重新选择')
        return current

    def _pet_heal_consistent(self, operation, role=None, pets=None):
        if not self._pet_heal_current(operation):
            raise ValueError('宠物治愈会话归属已变化')
        obj = operation['intent']
        current = self._pet_heal_snapshot(obj['target'], obj['expected']['max_hp'])
        expected = dict(operation['frozen'],
                        role=operation['role'] if role is None else role,
                        snapshot=operation['pets'] if pets is None else pets)
        if not strict_equal(current, expected):
            raise ValueError('宠物治愈期间出现未归属的角色、技能、位置或资产变化')

    def _publish_pet_heal(self, operation):
        result = dict(operation['pure'].public(), epoch=operation['context'][0],
                      started_ms=operation['started_ms'])
        operation['result'] = result
        operation['requests'][result['request_id']] = deepcopy(result)
        if self._pet_heal_owned(operation):
            self.world['skill_operation'] = deepcopy(result)
            self.emit('skill_operation', operation=deepcopy(result))

    def finish_skill(self, outcome):
        operation = self._pet_heal_active()
        if operation is None:
            return super().finish_skill(outcome)
        if outcome in ('unconfirmed', 'conflict'):
            operation['pure'].finish(outcome)
        self._publish_pet_heal(operation)
        self.last_skill_operation = deepcopy(operation['result'])
        self._pet_heal_history = deepcopy(operation['result'])
        self._pet_heal_history_character = operation['character']
        self._pet_heal_uncertain = operation['result']['status'] in ('unconfirmed', 'conflict')
        self.skill_intent = self.skill_context = None
        self._pet_heal_operation = None

    def invalidate_skill(self):
        # The common lifecycle already calls this on every non-online phase.
        super().invalidate_skill()

    def _recover_pet_heal(self, operation):
        # Revoked owner context still requires closing our bound zone. A new
        # entry/client/world must never be interrupted by this operation.
        if (not self._pet_heal_owned(operation)
                or self.entry_generation != operation['generation']):
            return
        self.set_phase('reconnecting', reason='Pet heal requires authoritative resync')
        if self._pet_heal_owned(operation) and operation['context'][3] is not None:
            operation['context'][3].writer.transport.abort()

    def _pet_heal_outcome(self, operation, outcome):
        if outcome:
            self.finish_skill(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self._recover_pet_heal(operation)
        else:
            self._publish_pet_heal(operation)

    async def cast_pet_heal(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected', 'target'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected']) is not dict
                    or set(obj['expected']) != {'skill', 'level', 'mp', 'hp', 'max_hp'}
                    or any(type(v) is not int for v in obj['expected'].values())
                    or obj['expected']['skill'] != 6 or obj['expected']['level'] != 5
                    or not 70 <= obj['expected']['mp'] <= 65535
                    or not 0 < obj['expected']['hp'] <= obj['expected']['max_hp'] <= 65535
                    or type(obj['target']) is not dict or set(obj['target']) != {'slot', 'generation', 'resource'}
                    or any(type(v) is not int for v in obj['target'].values())
                    or not 0 <= obj['target']['slot'] <= 2
                    or not 1 <= obj['target']['generation'] <= SAFE_INTEGER
                    or not 1 <= obj['target']['resource'] <= 65535):
                raise ValueError('无效或过期的宠物治愈确认字段')
            obj = deepcopy(obj)
            cached = self.skill_requests.get(obj['request_id'])
            if cached is not None:
                original = self._pet_heal_requests.get(obj['request_id'])
                if (cached.get('kind') != 'pet_heal' or original is None
                        or not strict_equal(original['intent'], obj)
                        or original['character'] != self._evasion_character()):
                    raise ValueError('技能编号已用于不同确认')
                return deepcopy(cached)
            for history in (getattr(self, '_owner_pet_positive_history', None), self._pet_heal_history, self._evasion_history, self.last_skill_operation):
                if history and history['request_id'] == obj['request_id']:
                    raise ValueError('历史技能编号不能用于新的发送')
            if len(self.skill_requests) >= 256:
                raise ValueError('本次会话技能请求已达上限，请重新登录')
            self.check_skill_idle()
            frozen = self._pet_heal_selection(obj)
            from bridge import now
            target, expected = obj['target'], obj['expected']

            def make_intent():
                return PetHeal(obj['request_id'], frozen['role']['entity_id'],
                    target['slot'], target['generation'], target['resource'],
                    expected['mp'], expected['hp'], expected['max_hp'], self.skill_rx_seq)

            pure = make_intent()
            context = (self.epoch, self.client, self.world, self.client.zone)
            operation = dict(pure=pure, intent=obj, context=context, generation=self.entry_generation,
                owner_context=self.owner_pet_context, character=self._evasion_character(), frozen=frozen,
                role=deepcopy(frozen['role']), pets=deepcopy(frozen['snapshot']), sequence=self.skill_rx_seq,
                write_started=False, started_ms=now(), requests=self.skill_requests, result=None)
            self._pet_heal_operation = operation
            self.skill_intent, self.skill_context, self.skill_started_ms = pure, context, operation['started_ms']
            self._pet_heal_requests[obj['request_id']] = dict(intent=obj, character=operation['character'])
            self._publish_pet_heal(operation)

            def guard():
                if not self._pet_heal_current(operation) or self._pet_heal_active() is not operation:
                    return False
                try:
                    self._pet_heal_selection(obj, frozen)
                    replacement = make_intent()
                except ValueError:
                    return False
                operation['pure'] = self.skill_intent = replacement
                operation['started_ms'] = self.skill_started_ms = now()
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                self._publish_pet_heal(operation)
                return True

            try:
                await asyncio.wait_for(context[1].send_pet_heal_guarded(
                    frozen['role']['entity_id'], target['slot'], guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if self._pet_heal_active() is operation:
                    self.finish_skill('unconfirmed')
                    self._recover_pet_heal(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if self._pet_heal_active() is operation and not self._pet_heal_current(operation):
                self.finish_skill('unconfirmed')
            if self._pet_heal_active() is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._pet_heal_active() is operation:
                        self.finish_skill('unconfirmed')
                        self._recover_pet_heal(operation)
                self.task(expire())
            return deepcopy(operation['result'])

    def _pet_heal_observing(self):
        operation = self._pet_heal_active()
        if operation is None:
            return None
        if not self._pet_heal_current(operation):
            self._pet_heal_outcome(operation, 'unconfirmed')
            return None
        if not operation['write_started'] or self.skill_rx_seq <= operation['sequence']:
            return None
        return operation

    def observe_skill_stats(self, values):
        if self._pet_heal_active() is None:
            return super().observe_skill_stats(values)
        operation = self._pet_heal_observing()
        if operation is None:
            return
        try:
            if (type(values) is not dict or any(type(k) is not int or not 0 <= k < 14
                    or type(v) is not int or not 0 <= v <= 65535 for k, v in values.items())):
                raise ValueError('Invalid owner stat observation')
            role = deepcopy(operation['role'])
            for key, value in values.items():
                if key not in (10, 11) and role['stats'][key] != value:
                    raise ValueError('Unexpected owner stat change')
                role['stats'][key] = value
                if key == 10:
                    role['hp'] = value
            self._pet_heal_consistent(operation, role=role)
            owner_mp = {11: values[11]} if 11 in values else {}
            outcome = operation['pure'].observe_owner_stats(owner_mp, self.skill_rx_seq)
            operation.update(role=role, sequence=self.skill_rx_seq)
        except ValueError:
            outcome = 'conflict'
        self._pet_heal_outcome(operation, outcome)

    def observe_skill_alarm(self, packet):
        if self._pet_heal_active() is None:
            return super().observe_skill_alarm(packet)
        alarm = skill_alarm(packet)
        self.emit('skill_result', **alarm)
        operation = self._pet_heal_observing()
        if operation is None:
            return
        try:
            self._pet_heal_consistent(operation)
            outcome = operation['pure'].observe_alarm(alarm, self.skill_rx_seq)
            result = operation['pure'].public()
            if result.get('raw_result') in (0, 1, 14):
                self.skill_cooldown_until = max(self.skill_cooldown_until,
                    operation['started_ms'] + PROFILE['cooldown_ms'])
            operation['sequence'] = self.skill_rx_seq
        except ValueError:
            outcome = 'conflict'
        self._pet_heal_outcome(operation, outcome)

    def observe_pet_heal_owner(self, body, before, after):
        operation = self._pet_heal_observing()
        if operation is None:
            return
        try:
            if (not isinstance(before, PetLifecycle) or not isinstance(after, PetLifecycle)
                    or not strict_equal(before.snapshot(), operation['pets'])
                    or not strict_equal(after.snapshot(), self.owner_pets.snapshot())
                    or after.snapshot()['last_sequence'] != self.skill_rx_seq):
                raise ValueError('Missing or stale owner pet observation')
            # Check life/generation before considering any purported HP ACK.
            obj = operation['intent']
            self._pet_heal_snapshot(obj['target'], obj['expected']['max_hp'])
            parsed = parse_pet_control(body)
            if parsed['opcode'] not in (0xbc, 0xbd):
                raise ValueError('Unexpected owner pet lifecycle change')
            slot = parsed['active_slot']
            key = f'0:{slot}'
            previous = before.snapshot()['records'].get(key)
            if previous is None:
                raise ValueError('Missing live pet stat source')
            values = (dict(enumerate(parsed['stats'])) if parsed['opcode'] == 0xbc
                      else {parsed['index']: parsed['value']})
            old_view = previous['projection']['view']
            if (any(k not in (10, 11) and old_view['stats'][k] != v for k, v in values.items())
                    or parsed['opcode'] == 0xbc and parsed['synergy'] != old_view['synergy']):
                raise ValueError('Unexpected pet stat change')
            candidate = copy(before)
            candidate.apply(body, self.epoch, self.skill_rx_seq)
            pets = candidate.snapshot()
            if not strict_equal(pets, after.snapshot()):
                raise ValueError('Owner pet packet does not match applied state')
            self._pet_heal_consistent(operation, pets=pets)
            outcome = operation['pure'].observe_pet_stats(slot, previous['generation'], values, self.skill_rx_seq)
            operation.update(pets=pets, sequence=self.skill_rx_seq)
        except ValueError:
            outcome = 'conflict'
        self._pet_heal_outcome(operation, outcome)

    def check_pet_heal_continuity(self):
        operation = self._pet_heal_active()
        if operation is None:
            return
        if not self._pet_heal_current(operation):
            self._pet_heal_outcome(operation, 'unconfirmed')
            return
        if not operation['write_started']:
            return
        try:
            self._pet_heal_consistent(operation)
        except ValueError:
            self._pet_heal_outcome(operation, 'conflict')
