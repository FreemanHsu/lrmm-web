"""8/lv1..5 shared skill lifecycle; authoritative damage projected once.

Host calls continuity after reduction and capture_level after RX++ before
dispatch. Post-write continuity allows retaliation, growth and drops.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from fireball_intent import Fireball
from owner_motion_envelope import skill_range_snapshot
from owner_pet_positive_session import OwnerPetPositiveSession
from pet_summon_session import SAFE_INTEGER, strict_equal
from fireball_profiles import profile as family_profile, validated_profile
from skill_cast import skill_alarm, fireball_damage_alarm

SEND_TIMEOUT = REPLY_TIMEOUT = 3
PROFILE = family_profile()  # Compatibility for existing fixed-level callers.


class FireballSession(OwnerPetPositiveSession):
    def init_skill_session(self):
        super().init_skill_session()
        self._fireball_operation = None
        self._fireball_requests = {}
        self._fireball_history = None
        self._fireball_history_character = None
        self._fireball_uncertain = False

    def _fireball_profile(self):
        """Trusted current configuration only; disabled by default."""
        return None

    def fireball_capability_view(self):
        value = self._fireball_profile()
        try:
            value = validated_profile(value)
        except ValueError:
            return None
        world = self.world or {}
        rows = world.get('skills')
        if world.get('skills_snapshot_complete') is not True or type(rows) is not list:
            return None
        learned = [row for row in rows if type(row) is dict
                   and type(row.get('skill')) is int and row['skill'] == 8]
        if len(learned) != 1 or not strict_equal(learned[0].get('level'), value['level']):
            return None
        return value

    def reset_skill_entry(self):
        super().reset_skill_entry()
        self._fireball_requests = {}
        self._fireball_uncertain = False
        previous = self.world.get('skill_operation')
        if (previous and previous.get('kind') == 'fireball'
                and self._evasion_character() != self._fireball_history_character):
            self.world['skill_operation'] = None

    def check_skill_idle(self):
        if self._fireball_uncertain:
            raise ValueError('请等待火球术结果重新同步；不要重复提交')
        super().check_skill_idle()

    def _fireball_reused_id(self, obj):
        if type(obj) is dict and type(obj.get('request_id')) is str:
            request_id = obj['request_id']
            cached = self.skill_requests.get(request_id)
            if (cached and cached.get('kind') == 'fireball'
                    or self._fireball_history and self._fireball_history['request_id'] == request_id):
                raise ValueError('技能编号已用于不同确认或历史操作')

    async def cast_self_heal(self, obj):
        self._fireball_reused_id(obj)
        return await super().cast_self_heal(obj)

    async def cast_self_evasion(self, obj):
        self._fireball_reused_id(obj)
        return await super().cast_self_evasion(obj)

    async def cast_self_effect(self, obj):
        self._fireball_reused_id(obj)
        return await super().cast_self_effect(obj)

    async def cast_pet_heal(self, obj):
        self._fireball_reused_id(obj)
        return await super().cast_pet_heal(obj)

    def _fireball_active(self):
        operation = self._fireball_operation
        return (operation if operation is not None
                and self.skill_intent is operation['pure'] else None)

    def _fireball_owned(self, operation):
        return (self.skill_is_current(operation['context'])
                and self._evasion_character() == operation['character'])

    def _fireball_target(self, target):
        entity = (self.world or {}).get('entities', {}).get(target['key'])
        if (type(entity) is not dict or entity.get('kind') != 4
                or not strict_equal(entity.get('resource'), target['resource'])
                or not strict_equal(entity.get('entry_generation'), target['entry_generation'])
                or entity.get('key') != target['key']):
            raise ValueError('目标怪物已移除或换代，请重新选择')
        return entity

    def _fireball_current(self, operation):
        if not (self._fireball_owned(operation)
                and self.entry_generation == operation['generation']
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current()
                and strict_equal(self.world['player'].get('entity_id'), operation['entity_id'])
                and self.world.get('skills_snapshot_complete') is True
                and strict_equal(self.world.get('skills'), operation['frozen']['skills'])
                and strict_equal(self.fireball_capability_view(), operation['frozen']['profile'])):
            return False
        try:
            self._fireball_target(operation['intent']['target'])
        except ValueError:
            return False
        return True

    def _fireball_selection(self, obj, frozen=None):
        current = self._evasion_snapshot()
        current['profile'] = self.fireball_capability_view()
        if (current['profile'] is None or current['role']['stats'][11] != obj['expected']['mp']
                or current['profile']['level'] != obj['expected']['level']):
            raise ValueError('当前火球术等级、可信配置或MP已变化')
        entity = self._fireball_target(obj['target'])
        if (type(entity.get('hp')) is not int or not 0 < entity['hp'] <= 65535
                or type(entity.get('status')) is not int or entity['status'] == 1):
            raise ValueError('目标怪物当前不可用')
        if self.motion_proof is not True or self.motion_attack_tainted is not False:
            raise ValueError('请重新同步主人权威位置')
        owner = self.latest.get(0)
        if (type(owner) is not dict or owner.get('position_valid') is not True
                or type(owner.get('generation')) is not int or owner['generation'] != 0):
            raise ValueError('主人位置尚未完整同步')
        expected = obj['expected']
        cell = entity.get('cell')
        target = (cell if 'target' not in entity and 'deadline' not in entity
                  else entity.get('target'))
        for point in (cell, target):
            if (type(point) is not list or len(point) != 2
                    or any(type(v) is not int or not 0 <= v <= 255 for v in point)):
                raise ValueError('目标位置尚未完整同步')
        if 'target_motion_revision' in expected:
            revision = entity.get('motion_revision')
            if (type(revision) is not int or not 0 <= revision <= SAFE_INTEGER
                    or revision != expected['target_motion_revision']):
                raise ValueError('目标位置已变化，请重新选择')
        elif not strict_equal(cell, target) or not strict_equal(owner.get('cell'), owner.get('target')):
            # Legacy clients can only select stationary participants.
            raise ValueError('请等待主人与目标怪物停止移动')
        radius = current['profile']['max_distance']
        motion = skill_range_snapshot(self, owner, cell, target, radius)
        if motion['mode'] == 'reported_motion_envelope':
            if (expected.get('move_generation') != motion['command_generation']
                    or self.collision_move_token() is None):
                raise ValueError('移动命令已变化，请重新选择')
        elif 'move_generation' in expected:
            raise ValueError('主人位置已变化，请重新选择')
        # As for skill 9 the server checks current range and line of sight
        # when processing the cast (T975). For 8 require BOTH reported
        # endpoints in range of a stationary owner. Neither point is a
        # prediction of where the monster will be when the cast resolves.
        if cell != target and max(abs(a-b) for a, b in zip(owner['cell'], target)) > radius:
            raise ValueError('请等待目标进入火球术范围')
        current['owner_motion'] = motion
        positions = [deepcopy(owner['cell']), deepcopy(cell)]
        target_state = deepcopy(entity)
        # Local receive timing is diagnostic metadata, not monster state.
        # It is a fractional monotonic value in production, whereas the
        # shared strict JSON asset comparison deliberately rejects floats.
        # Keep every authoritative field (including generation and motion).
        target_state.pop('received_ms', None)
        # Partial effect observations are not an authoritative target preimage.
        target_state.pop('skill_observations', None)
        target_state.pop('area_skill_observations', None)
        target_state.pop('pet_skill_observations', None)
        current.update(positions=positions, target=target_state)
        from bridge import now
        if now() < self.skill_cooldown_until:
            raise ValueError('技能共享冷却尚未结束，请稍后再试')
        if frozen is not None and not strict_equal(current, frozen):
            raise ValueError('技能、角色、目标或资产已变化，请重新选择')
        return current

    def _publish_fireball(self, operation):
        result = dict(operation['pure'].public(), epoch=operation['context'][0],
                      started_ms=operation['started_ms'])
        operation['result'] = result
        operation['requests'][result['request_id']] = deepcopy(result)
        if self._fireball_owned(operation):
            self.world['skill_operation'] = deepcopy(result)
            self.emit('skill_operation', operation=deepcopy(result))

    def finish_skill(self, outcome):
        operation = self._fireball_active()
        if operation is None:
            return super().finish_skill(outcome)
        if outcome in ('unconfirmed', 'conflict'):
            operation['pure'].finish(outcome)
        self._publish_fireball(operation)
        self.last_skill_operation = deepcopy(operation['result'])
        self._fireball_history = deepcopy(operation['result'])
        self._fireball_history_character = operation['character']
        self._fireball_uncertain = operation['result']['status'] in ('unconfirmed', 'conflict')
        self.skill_intent = self.skill_context = None
        self._fireball_operation = None

    def _recover_fireball(self, operation):
        # Revoked owner/target closes our zone, never a replacement entry.
        if (not self._fireball_owned(operation)
                or self.entry_generation != operation['generation']):
            return
        self.set_phase('reconnecting', reason='Fireball requires authoritative resync')
        if self._fireball_owned(operation) and operation['context'][3] is not None:
            operation['context'][3].writer.transport.abort()

    def _fireball_outcome(self, operation, outcome):
        if outcome:
            self.finish_skill(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self._recover_fireball(operation)
        else:
            self._publish_fireball(operation)

    async def cast_fireball(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected', 'target'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected']) is not dict or set(obj['expected']) not in (
                        {'skill', 'level', 'mp'},
                        {'skill', 'level', 'mp', 'target_motion_revision'},
                        {'skill', 'level', 'mp', 'target_motion_revision', 'move_generation'})
                    or any(type(v) is not int for v in obj['expected'].values())
                    or obj['expected']['skill'] != 8 or family_profile(obj['expected']['level']) is None
                    or type(obj['target']) is not dict):
                raise ValueError('无效或过期的火球术确认字段')
            obj = deepcopy(obj)
            selected_profile = family_profile(obj['expected']['level'])
            def make_intent():
                return Fireball(obj['request_id'], obj['target'], obj['expected']['mp'], self.skill_rx_seq,
                                profile=selected_profile)
            pure = make_intent()  # Canonical target, range and MP checks.
            cached = self.skill_requests.get(obj['request_id'])
            if cached is not None:
                original = self._fireball_requests.get(obj['request_id'])
                if (cached.get('kind') != 'fireball' or original is None
                        or not strict_equal(original['intent'], obj)
                        or original['character'] != self._evasion_character()):
                    raise ValueError('技能编号已用于不同确认')
                return deepcopy(cached)
            for history in (getattr(self, '_owner_pet_positive_history', None), self._fireball_history, self._pet_heal_history,
                            self._evasion_history, self.last_skill_operation):
                if history and history['request_id'] == obj['request_id']:
                    raise ValueError('历史技能编号不能用于新的发送')
            if len(self.skill_requests) >= 256:
                raise ValueError('本次会话技能请求已达上限，请重新登录')
            self.check_skill_idle()
            frozen = self._fireball_selection(obj)
            selected_profile = deepcopy(frozen['profile'])
            pure = make_intent()  # Freeze the verified selection, never HTTP parameters.
            from bridge import now
            context = (self.epoch, self.client, self.world, self.client.zone)
            operation = dict(pure=pure, intent=obj, context=context, generation=self.entry_generation,
                owner_context=self.owner_pet_context, character=self._evasion_character(), frozen=frozen,
                entity_id=frozen['role']['entity_id'], sequence=self.skill_rx_seq, projected=False,
                write_started=False, started_ms=now(), requests=self.skill_requests, result=None)
            collision = (self.collision_move_token()
                         if frozen['owner_motion']['mode'] == 'reported_motion_envelope' else None)
            self._fireball_operation = operation
            self.skill_intent, self.skill_context, self.skill_started_ms = pure, context, operation['started_ms']
            self._fireball_requests[obj['request_id']] = dict(intent=obj, character=operation['character'])
            self._publish_fireball(operation)

            def guard():
                if not self._fireball_current(operation) or self._fireball_active() is not operation:
                    return False
                try:
                    if collision is not None and not self.collision_move_current(collision):
                        return False
                    self._fireball_selection(obj, frozen)
                    replacement = make_intent()
                except ValueError:
                    return False
                operation['pure'] = self.skill_intent = replacement
                operation['started_ms'] = self.skill_started_ms = now()
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                self._publish_fireball(operation)
                return True

            try:
                await asyncio.wait_for(context[1].send_fireball_guarded(
                    int(obj['target']['key'][2:]), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if self._fireball_active() is operation:
                    self.finish_skill('unconfirmed')
                    self._recover_fireball(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if self._fireball_active() is operation and not self._fireball_current(operation):
                self._fireball_outcome(operation, 'unconfirmed')
            if self._fireball_active() is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._fireball_active() is operation:
                        self._fireball_outcome(operation, 'unconfirmed')
                self.task(expire())
            return deepcopy(operation['result'])

    def _fireball_observing(self):
        operation = self._fireball_active()
        if operation is None:
            return None
        if not self._fireball_current(operation):
            self._fireball_outcome(operation, 'unconfirmed')
            return None
        if not operation['write_started'] or self.skill_rx_seq <= operation['sequence']:
            return None
        return operation

    def fireball_capture_level(self, packet):
        """Pure hint: do not consume RX or close stale operations here."""
        operation = self._fireball_active()
        if (operation is None or not operation['write_started']
                or self.skill_rx_seq <= operation['sequence'] or not self._fireball_current(operation)):
            return None
        try:
            alarm = skill_alarm(packet)
        except (ValueError, TypeError):
            return None
        if (alarm['caster_kind'] == 3 and alarm['target_kind'] == 4
                and alarm['target_id'] == int(operation['intent']['target']['key'][2:])
                and alarm['skill'] == 8 and alarm['raw_result'] == 1):
            return operation['frozen']['profile']['level']
        return None

    def observe_skill_stats(self, values):
        if self._fireball_active() is None:
            return super().observe_skill_stats(values)
        operation = self._fireball_observing()
        if operation is None:
            return
        try:
            outcome = operation['pure'].observe_owner_stats(values, self.skill_rx_seq)
            operation['sequence'] = self.skill_rx_seq
        except ValueError:
            outcome = 'conflict'
        self._fireball_outcome(operation, outcome)

    def observe_skill_alarm(self, packet):
        if self._fireball_active() is None:
            return super().observe_skill_alarm(packet)
        alarm = skill_alarm(packet)
        self.emit('skill_result', **alarm)
        operation = self._fireball_observing()
        if operation is None:
            return
        try:
            if self.fireball_capture_level(packet) is not None:
                entity = self._fireball_target(operation['intent']['target'])
                if type(entity.get('hp')) is not int or not 0 <= entity['hp'] <= 65535:
                    raise ValueError('Invalid current monster HP')
                alarm = fireball_damage_alarm(packet, operation['frozen']['profile']['level'])
            outcome = operation['pure'].observe_alarm(alarm, self.skill_rx_seq)
            result = operation['pure'].public()
            operation['sequence'] = self.skill_rx_seq
            if result.get('raw_result') in (0, 1, 14):
                self.skill_cooldown_until = max(self.skill_cooldown_until,
                    operation['started_ms'] + operation['frozen']['profile']['cooldown_ms'])
            if result['success_observed'] and not operation['projected']:
                entity = self._fireball_target(operation['intent']['target'])
                entity['hp'] = max(0, entity['hp'] - result['damage'])
                operation['projected'] = True
                self.emit('entity', entity=deepcopy(entity))
                self.emit('skill_damage', **deepcopy(result['target']), damage=result['damage'],
                          skill=8, level=result['level'], request_id=result['request_id'])
        except ValueError:
            outcome = 'conflict'
        self._fireball_outcome(operation, outcome)

    def check_fireball_continuity(self):
        operation = self._fireball_observing()
        if operation is None:
            return
        entity = self._fireball_target(operation['intent']['target'])
        if entity.get('status') == 1 and not operation['pure'].public()['death_observed']:
            outcome = operation['pure'].observe_target_state(
                entity['entry_generation'], 1, self.skill_rx_seq)
            operation['sequence'] = self.skill_rx_seq
            self._fireball_outcome(operation, outcome)
