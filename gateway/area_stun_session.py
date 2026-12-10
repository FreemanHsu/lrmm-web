"""Fixed skill11/lv1 shared lifecycle and independent server success reports.

Host routes entry/removal/phase/45 and checks continuity after reduction.
Only current own95 supplies reports; no effect timer or damage writes.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from area_stun_intent import AreaStun
from monster_stun_session import MonsterStunSession
from pet_summon_session import SAFE_INTEGER, strict_equal
from area_stun_profiles import profile as family_profile, validated_profile
from skill_cast import skill_alarm
from skill_effects import skill_effects
from area_stun_observations import AreaStunObservations
from area_skill import area_stun_result

SEND_TIMEOUT = REPLY_TIMEOUT = 3
PROFILE = family_profile()  # Compatibility for existing fixed-level callers.


class AreaStunSession(MonsterStunSession):
    def init_skill_session(self):
        super().init_skill_session()
        self._area_stun_operation = None
        self._area_stun_requests = {}
        self._area_stun_history = None
        self._area_stun_history_character = None
        self._area_observations = {}
        self._area_stun_uncertain = False

    def _area_stun_profile(self):
        """Trusted current configuration only; disabled by default."""
        return None

    def area_stun_capability_view(self):
        value = self._area_stun_profile()
        try:
            value = validated_profile(value)
        except ValueError:
            return None
        world = self.world or {}
        rows = world.get('skills')
        if world.get('skills_snapshot_complete') is not True or type(rows) is not list:
            return None
        learned = [row for row in rows if type(row) is dict
                   and type(row.get('skill')) is int and row['skill'] == 11]
        if len(learned) != 1 or not strict_equal(learned[0].get('level'), value['level']):
            return None
        return value

    def reset_skill_entry(self):
        # Super resets the shared observation context and calls our entry hook.
        self._area_observations = {}
        super().reset_skill_entry()
        self._area_stun_requests = {}
        self._area_stun_uncertain = False
        previous = self.world.get('skill_operation')
        if (previous and previous.get('kind') == 'area_stun'
                and self._evasion_character() != self._area_stun_history_character):
            self.world['skill_operation'] = None

    def check_skill_idle(self):
        if self._area_stun_uncertain:
            raise ValueError('请等待群体昏迷术结果重新同步；不要重复提交')
        super().check_skill_idle()

    def _area_stun_reused_id(self, obj):
        if type(obj) is dict and type(obj.get('request_id')) is str:
            request_id = obj['request_id']
            cached = self.skill_requests.get(request_id)
            if (cached and cached.get('kind') == 'area_stun'
                    or self._area_stun_history and self._area_stun_history['request_id'] == request_id):
                raise ValueError('技能编号已用于不同确认或历史操作')

    async def cast_self_heal(self, obj):
        self._area_stun_reused_id(obj)
        return await super().cast_self_heal(obj)

    async def cast_self_evasion(self, obj):
        self._area_stun_reused_id(obj)
        return await super().cast_self_evasion(obj)

    async def cast_self_effect(self, obj):
        self._area_stun_reused_id(obj)
        return await super().cast_self_effect(obj)

    async def cast_pet_heal(self, obj):
        self._area_stun_reused_id(obj)
        return await super().cast_pet_heal(obj)

    async def cast_fireball(self, obj):
        self._area_stun_reused_id(obj)
        return await super().cast_fireball(obj)

    async def cast_monster_stun(self, obj):
        self._area_stun_reused_id(obj)
        return await super().cast_monster_stun(obj)

    def _area_stun_active(self):
        operation = self._area_stun_operation
        return (operation if operation is not None
                and self.skill_intent is operation['pure'] else None)

    def _area_stun_owned(self, operation):
        return (self.skill_is_current(operation['context'])
                and self._evasion_character() == operation['character'])

    def _area_stun_target(self, target):
        entity = (self.world or {}).get('entities', {}).get(target['key'])
        if (type(entity) is not dict or entity.get('kind') != 4
                or not strict_equal(entity.get('resource'), target['resource'])
                or not strict_equal(entity.get('entry_generation'), target['entry_generation'])
                or entity.get('key') != target['key']):
            raise ValueError('目标怪物已移除或换代，请重新选择')
        return entity

    def _area_stun_current(self, operation):
        if not (self._area_stun_owned(operation)
                and self.entry_generation == operation['generation']
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current()
                and self.world['player'].get('entity_id') == operation['entity_id']
                and self.world.get('skills_snapshot_complete') is True
                and strict_equal(self.world.get('skills'), operation['frozen']['skills'])
                and strict_equal(self.area_stun_capability_view(), operation['frozen']['profile'])):
            return False
        try:
            entity = self._area_stun_target(operation['intent']['target'])
            if self._current_area_observation(entity) is None:
                return False
        except ValueError:
            return False
        return True

    def _area_stun_selection(self, obj, frozen=None):
        current = self._evasion_snapshot()
        current['profile'] = self.area_stun_capability_view()
        if (current['profile'] is None or current['role']['stats'][11] != obj['expected']['mp']
                or current['profile']['level'] != obj['expected']['level']):
            raise ValueError('当前群体昏迷术等级、可信配置或MP已变化')
        entity = self._area_stun_target(obj['target'])
        if (type(entity.get('hp')) is not int or not 0 < entity['hp'] <= 65535
                or type(entity.get('status')) is not int or entity['status'] == 1):
            raise ValueError('目标怪物当前不可用')
        if self.motion_proof is not True or self.motion_attack_tainted is not False:
            raise ValueError('请重新同步主人权威位置')
        owner = self.latest.get(0)
        if (type(owner) is not dict or owner.get('position_valid') is not True
                or type(owner.get('generation')) is not int or owner['generation'] != 0):
            raise ValueError('主人位置尚未完整同步')
        positions = []
        for actor in (owner, entity):
            cell = actor.get('cell')
            # Static6A/6B entry has neither target nor deadline. A moving
            # record missing its target is never treated as stationary.
            target_cell = (cell if actor is entity and 'target' not in actor
                           and 'deadline' not in actor else actor.get('target'))
            if (type(cell) is not list or len(cell) != 2
                    or any(type(v) is not int or not 0 <= v <= 255 for v in cell)
                    or not strict_equal(cell, target_cell)):
                raise ValueError('请等待主人与目标怪物停止移动')
            positions.append(deepcopy(cell))
        if max(abs(a-b) for a, b in zip(*positions)) > current['profile']['max_distance']:
            raise ValueError('目标怪物超出群体昏迷术距离')
        target_state = deepcopy(entity)
        # Local receive timing is diagnostic metadata, not monster state.
        # It is a fractional monotonic value in production, whereas the
        # shared strict JSON asset comparison deliberately rejects floats.
        # Keep every authoritative field (including generation and motion).
        # Partial observation state is independent of the target preimage.
        target_state.pop('received_ms', None)
        target_state.pop('skill_observations', None)
        target_state.pop('area_skill_observations', None)
        target_state.pop('pet_skill_observations', None)
        observation = self._current_area_observation(entity)
        if observation is None:
            raise ValueError('目标怪物观察会话已变化，请重新同步')
        single = self._current_monster_observation(entity)
        if (observation.public()['reported_success']
                or single is not None and 4 in single.public()['active_skills']):
            raise ValueError('已观察到同效果成功指示，请等待服务器确认结束')
        current.update(positions=positions, target=target_state)
        from bridge import now
        if now() < self.skill_cooldown_until:
            raise ValueError('技能共享冷却尚未结束，请稍后再试')
        if frozen is not None and not strict_equal(current, frozen):
            raise ValueError('技能、角色、目标或资产已变化，请重新选择')
        return current

    def _publish_area_stun(self, operation):
        result = dict(operation['pure'].public(), epoch=operation['context'][0],
                      started_ms=operation['started_ms'])
        for row in result['results']:
            row['target'] = self._area_result_target(operation, row)
        operation['result'] = result
        operation['requests'][result['request_id']] = deepcopy(result)
        if self._area_stun_owned(operation):
            self.world['skill_operation'] = deepcopy(result)
            self.emit('skill_operation', operation=deepcopy(result))

    def finish_skill(self, outcome):
        operation = self._area_stun_active()
        if operation is None:
            return super().finish_skill(outcome)
        if outcome in ('unconfirmed', 'conflict'):
            operation['pure'].finish(outcome)
        self._publish_area_stun(operation)
        self.last_skill_operation = deepcopy(operation['result'])
        self._area_stun_history = deepcopy(operation['result'])
        self._area_stun_history_character = operation['character']
        self._area_stun_uncertain = operation['result']['status'] in ('unconfirmed', 'conflict')
        self.skill_intent = self.skill_context = None
        self._area_stun_operation = None

    def _recover_area_stun(self, operation):
        # Revoked owner/target closes our zone, never a replacement entry.
        if (not self._area_stun_owned(operation)
                or self.entry_generation != operation['generation']):
            return
        self.set_phase('reconnecting', reason='AreaStun requires authoritative resync')
        if self._area_stun_owned(operation) and operation['context'][3] is not None:
            operation['context'][3].writer.transport.abort()

    def _area_stun_outcome(self, operation, outcome):
        if outcome:
            self.finish_skill(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self._recover_area_stun(operation)
        else:
            self._publish_area_stun(operation)

    async def cast_area_stun(self, obj):
        async with self.request_lock:
            self._owner_snatcher_reused_id(obj)
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected', 'target'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected']) is not dict or set(obj['expected']) != {'skill', 'level', 'mp'}
                    or any(type(v) is not int for v in obj['expected'].values())
                    or obj['expected']['skill'] != 11 or family_profile(obj['expected']['level']) is None
                    or type(obj['target']) is not dict):
                raise ValueError('无效或过期的群体昏迷术确认字段')
            obj = deepcopy(obj)
            selected_profile = family_profile(obj['expected']['level'])
            def make_intent():
                return AreaStun(obj['request_id'], obj['target'], obj['expected']['mp'], self.skill_rx_seq,
                                source_id=(self.world or {}).get('player', {}).get('entity_id'),
                                profile=selected_profile)
            pure = make_intent()  # Canonical target, range and MP checks.
            cached = self.skill_requests.get(obj['request_id'])
            if cached is not None:
                original = self._area_stun_requests.get(obj['request_id'])
                if (cached.get('kind') != 'area_stun' or original is None
                        or not strict_equal(original['intent'], obj)
                        or original['character'] != self._evasion_character()):
                    raise ValueError('技能编号已用于不同确认')
                return deepcopy(cached)
            for history in (getattr(self, '_owner_pet_positive_history', None), self._area_stun_history, self._monster_stun_history, self._fireball_history, self._pet_heal_history,
                            self._evasion_history, self.last_skill_operation):
                if history and history['request_id'] == obj['request_id']:
                    raise ValueError('历史技能编号不能用于新的发送')
            if len(self.skill_requests) >= 256:
                raise ValueError('本次会话技能请求已达上限，请重新登录')
            self.check_skill_idle()
            frozen = self._area_stun_selection(obj)
            selected_profile = deepcopy(frozen['profile'])
            pure = make_intent()  # Freeze the verified selection, never HTTP parameters.
            from bridge import now
            context = (self.epoch, self.client, self.world, self.client.zone)
            operation = dict(pure=pure, intent=obj, context=context, generation=self.entry_generation,
                owner_context=self.owner_pet_context, character=self._evasion_character(), frozen=frozen,
                entity_id=frozen['role']['entity_id'], sequence=self.skill_rx_seq, projected=False,
                write_started=False, started_ms=now(), requests=self.skill_requests, result=None, targets={})
            self._area_stun_operation = operation
            self.skill_intent, self.skill_context, self.skill_started_ms = pure, context, operation['started_ms']
            self._area_stun_requests[obj['request_id']] = dict(intent=obj, character=operation['character'])
            self._publish_area_stun(operation)

            def guard():
                if not self._area_stun_current(operation) or self._area_stun_active() is not operation:
                    return False
                try:
                    self._area_stun_selection(obj, frozen)
                    replacement = make_intent()
                except ValueError:
                    return False
                operation['pure'] = self.skill_intent = replacement
                operation['started_ms'] = self.skill_started_ms = now()
                operation['sequence'] = self.skill_rx_seq
                operation['targets'] = self._freeze_area_targets()
                operation['write_started'] = True
                self._publish_area_stun(operation)
                return True

            try:
                await asyncio.wait_for(context[1].send_area_stun_guarded(
                    int(obj['target']['key'][2:]), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if self._area_stun_active() is operation:
                    self.finish_skill('unconfirmed')
                    self._recover_area_stun(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if self._area_stun_active() is operation and not self._area_stun_current(operation):
                self._area_stun_outcome(operation, 'unconfirmed')
            if self._area_stun_active() is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._area_stun_active() is operation:
                        self._area_stun_outcome(operation, 'unconfirmed')
                self.task(expire())
            return deepcopy(operation['result'])

    def _area_stun_observing(self):
        operation = self._area_stun_active()
        if operation is None:
            return None
        if not self._area_stun_current(operation):
            self._area_stun_outcome(operation, 'unconfirmed')
            return None
        if not operation['write_started'] or self.skill_rx_seq <= operation['sequence']:
            return None
        return operation

    def observe_skill_stats(self, values):
        if self._area_stun_active() is None:
            return super().observe_skill_stats(values)
        operation = self._area_stun_observing()
        if operation is None:
            return
        try:
            outcome = operation['pure'].observe_owner_stats(values, self.skill_rx_seq)
            operation['sequence'] = self.skill_rx_seq
        except ValueError:
            outcome = 'conflict'
        self._area_stun_outcome(operation, outcome)

    def observe_skill_alarm(self, packet):
        if self._area_stun_active() is None:
            return super().observe_skill_alarm(packet)
        operation = self._area_stun_observing()
        if operation is None:
            return
        try:
            alarm = skill_alarm(packet)
            self.emit('skill_result', **alarm)
            outcome = operation['pure'].observe_alarm(alarm, self.skill_rx_seq)
            operation['sequence'] = self.skill_rx_seq
            if operation['pure'].public().get('raw_result') in (0, 1, 14):
                self._area_stun_cooldown(operation)
        except ValueError:
            outcome = 'unconfirmed'
        self._area_stun_outcome(operation, outcome)

    def _area_stun_cooldown(self, operation):
        self.skill_cooldown_until = max(self.skill_cooldown_until,
            operation['started_ms'] + operation['frozen']['profile']['cooldown_ms'])

    def _freeze_area_targets(self):
        targets = {}
        for key, entity in self.world.get('entities', {}).items():
            if type(entity) is dict and entity.get('kind') == 4 and entity.get('key') == key:
                observation = self._current_area_observation(entity)
                if observation is not None:
                    targets[key] = observation.public()['target']
        return targets

    def _area_result_target(self, operation, row):
        if row['kind'] != 4 or not self._area_stun_current(operation):
            return None
        target = operation['targets'].get(f"4:{row['id']}")
        if target is None:
            return None
        try:
            entity = self._area_stun_target(target)
        except ValueError:
            return None
        return deepcopy(target) if self._current_area_observation(entity) is not None else None

    def observe_area_stun_result(self, body):
        # Keep the operation locally: MP may already be latched and the
        # second proof clears the shared pending slot when finished below.
        operation = self._area_stun_observing()
        if operation is None:
            return
        try:
            parsed = area_stun_result(body)
            outcome = operation['pure'].observe_area(parsed, self.skill_rx_seq)
            operation['sequence'] = self.skill_rx_seq
            result = operation['pure'].public()
            if result['area_observed']:
                self._area_stun_cooldown(operation)
            if (result['area_observed'] and outcome not in ('unconfirmed', 'conflict')
                    and not operation['projected']):
                for row in result['results']:
                    target = self._area_result_target(operation, row)
                    if target is None:
                        continue
                    entity = self._area_stun_target(target)
                    observation = self._current_area_observation(entity)
                    if entity.get('status') != 1:
                        observation.observe_report(row['raw_result'], self.skill_rx_seq)
                        self._publish_area_observation(entity, observation)
                operation['projected'] = True
        except ValueError:
            outcome = 'unconfirmed'
        self._area_stun_outcome(operation, outcome)

    def check_area_stun_continuity(self):
        # Context/center loss closes the operation even without a new result.
        self._area_stun_observing()

    def reset_monster_observation(self, entity):
        super().reset_monster_observation(entity)
        if entity.get('kind') != 4:
            return
        target = {key: entity.get(key) for key in ('key', 'resource', 'entry_generation')}
        try:
            observation = AreaStunObservations(self.epoch, target)
        except ValueError:
            self._area_observations.pop(entity['key'], None)
            entity.pop('area_skill_observations', None)
            return
        self._area_observations[entity['key']] = observation
        entity['area_skill_observations'] = observation.public()

    def remove_monster_observation(self, key):
        super().remove_monster_observation(key)
        self._area_observations.pop(key, None)

    def _current_area_observation(self, entity):
        if not self._monster_observations_current():
            return None
        observation = self._area_observations.get(entity['key'])
        target = {key: entity.get(key) for key in ('key', 'resource', 'entry_generation')}
        if observation is None or not strict_equal(observation.public()['target'], target):
            return None
        return observation

    def _publish_area_observation(self, entity, observation):
        entity['area_skill_observations'] = observation.public()
        self.emit('entity', entity=deepcopy(entity))

    def invalidate_monster_observations(self):
        super().invalidate_monster_observations()
        for key, entity in (self.world or {}).get('entities', {}).items():
            observation = self._area_observations.get(key)
            target = {k: entity.get(k) for k in ('key', 'resource', 'entry_generation')}
            if (entity.get('kind') == 4 and observation is not None
                    and strict_equal(observation.public()['target'], target)):
                observation.invalidate()
                self._publish_area_observation(entity, observation)
        self._area_observations = {}

    def invalidate_monster_observation(self, entity):
        super().invalidate_monster_observation(entity)
        observation = self._current_area_observation(entity)
        if observation is not None:
            observation.invalidate()
            entity['area_skill_observations'] = observation.public()

    def observe_monster_skill_end(self, body):
        super().observe_monster_skill_end(body)
        event = skill_effects(body)
        if event['kind'] != 4 or not self._monster_observations_current():
            return
        entity = self.world.get('entities', {}).get(f"4:{event['entity']}")
        if entity is None:
            return
        observation = self._current_area_observation(entity)
        if observation is None:
            return
        try:
            observation.observe_end(event, self.skill_rx_seq)
        except ValueError:
            observation.invalidate()
        if entity.get('status') == 1:
            observation.invalidate()
        self._publish_area_observation(entity, observation)
