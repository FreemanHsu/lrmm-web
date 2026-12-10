"""Fixed owner4/lv1..6 and owner9/10 lv1..5 shared skill lifecycle.

Host routes entry/removal/phase/45 and checks continuity after reduction.
Only controlled current own99 starts observations; no timer or damage writes.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from monster_stun_intent import MonsterStun
from owner_weaken_intent import OwnerWeaken
from owner_bind_intent import OwnerBind
from owner_bind_profiles import profile as bind_profile, validated_profile as validated_bind_profile
from owner_weaken_profiles import profile as weaken_profile, validated_profile as validated_weaken_profile
from owner_cleanse_session import OwnerCleanseSession
from pet_summon_session import SAFE_INTEGER, strict_equal
from monster_stun_profiles import profile as family_profile, validated_profile
from skill_cast import skill_alarm
from skill_effects import skill_effects
from monster_skill_observations import MonsterSkillObservations
from owner_motion_envelope import motion_envelope

SEND_TIMEOUT = REPLY_TIMEOUT = 3
PROFILE = family_profile()  # Compatibility for existing fixed-level callers.
_FAMILIES = {
    4: ('monster_stun', family_profile, validated_profile, MonsterStun),
    9: ('owner_weaken', weaken_profile, validated_weaken_profile, OwnerWeaken),
    10: ('owner_bind', bind_profile, validated_bind_profile, OwnerBind),
}
_KINDS = tuple(row[0] for row in _FAMILIES.values())


class MonsterStunSession(OwnerCleanseSession):
    def init_skill_session(self):
        super().init_skill_session()
        self._monster_stun_operation = None
        self._monster_stun_requests = {}
        self._monster_stun_history = None
        self._monster_stun_history_character = None
        self._monster_observations = {}
        self._monster_observation_context = None
        self._monster_observation_generation = None
        self._monster_stun_uncertain = False

    def _monster_stun_profile(self):
        """Trusted current configuration only; disabled by default."""
        return None

    def _owner_weaken_profile(self):
        """Trusted current deployment only; original candidates do not enable it."""
        return None

    def _owner_bind_profile(self):
        """Disabled unless the host verifies deployment and fresh learned level."""
        return None

    def monster_stun_capability_view(self):
        return self._monster_target_capability(4)

    def owner_weaken_capability_view(self):
        return self._monster_target_capability(9)

    def owner_bind_capability_view(self):
        return self._monster_target_capability(10)

    def _monster_target_capability(self, skill):
        if type(skill) is not int or skill not in _FAMILIES:
            return None
        kind, _, validate, _ = _FAMILIES[skill]
        value = getattr(self, '_' + kind + '_profile')()
        try:
            value = validate(value)
        except ValueError:
            return None
        world = self.world or {}
        rows = world.get('skills')
        if world.get('skills_snapshot_complete') is not True or type(rows) is not list:
            return None
        learned = [row for row in rows if type(row) is dict
                   and type(row.get('skill')) is int and row['skill'] == skill]
        if len(learned) != 1 or not strict_equal(learned[0].get('level'), value['level']):
            return None
        return value

    def reset_skill_entry(self):
        super().reset_skill_entry()
        self._monster_stun_requests = {}
        self._monster_stun_uncertain = False
        self._monster_observations = {}
        self._monster_observation_context = (self.epoch, self.client, self.world, getattr(self.client, 'zone', None))
        self._monster_observation_generation = self.entry_generation
        for entity in self.world.get('entities', {}).values():
            self.reset_monster_observation(entity)
        previous = self.world.get('skill_operation')
        if (previous and previous.get('kind') in _KINDS
                and self._evasion_character() != self._monster_stun_history_character):
            self.world['skill_operation'] = None

    def check_skill_idle(self):
        if self._monster_stun_uncertain:
            raise ValueError('请等待角色目标技能结果重新同步；不要重复提交')
        super().check_skill_idle()

    def _monster_stun_reused_id(self, obj):
        if type(obj) is dict and type(obj.get('request_id')) is str:
            request_id = obj['request_id']
            cached = self.skill_requests.get(request_id)
            if (cached and cached.get('kind') in _KINDS
                    or self._monster_stun_history and self._monster_stun_history['request_id'] == request_id):
                raise ValueError('技能编号已用于不同确认或历史操作')

    async def cast_self_heal(self, obj):
        self._monster_stun_reused_id(obj)
        return await super().cast_self_heal(obj)

    async def cast_self_evasion(self, obj):
        self._monster_stun_reused_id(obj)
        return await super().cast_self_evasion(obj)

    async def cast_self_effect(self, obj):
        self._monster_stun_reused_id(obj)
        return await super().cast_self_effect(obj)

    async def cast_pet_heal(self, obj):
        self._monster_stun_reused_id(obj)
        return await super().cast_pet_heal(obj)

    async def cast_fireball(self, obj):
        self._monster_stun_reused_id(obj)
        return await super().cast_fireball(obj)

    def _monster_stun_active(self):
        operation = self._monster_stun_operation
        return (operation if operation is not None
                and self.skill_intent is operation['pure'] else None)

    def _monster_stun_owned(self, operation):
        return (self.skill_is_current(operation['context'])
                and self._evasion_character() == operation['character'])

    def _monster_stun_target(self, target):
        entity = (self.world or {}).get('entities', {}).get(target['key'])
        if (type(entity) is not dict or entity.get('kind') != 4
                or not strict_equal(entity.get('resource'), target['resource'])
                or not strict_equal(entity.get('entry_generation'), target['entry_generation'])
                or entity.get('key') != target['key']):
            raise ValueError('目标怪物已移除或换代，请重新选择')
        return entity

    def _monster_stun_current(self, operation):
        if not (self._monster_stun_owned(operation)
                and self.entry_generation == operation['generation']
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current()
                and self.world['player'].get('entity_id') == operation['entity_id']
                and self.world.get('skills_snapshot_complete') is True
                and strict_equal(self.world.get('skills'), operation['frozen']['skills'])
                and strict_equal(self._monster_target_capability(operation['intent']['expected']['skill']),
                                 operation['frozen']['profile'])):
            return False
        try:
            entity = self._monster_stun_target(operation['intent']['target'])
            if self._current_monster_observation(entity) is None:
                return False
        except ValueError:
            return False
        return True

    def _monster_stun_selection(self, obj, frozen=None):
        current = self._evasion_snapshot()
        skill = obj['expected']['skill']
        current['profile'] = self._monster_target_capability(skill)
        if (current['profile'] is None or current['role']['stats'][11] != obj['expected']['mp']
                or current['profile']['level'] != obj['expected']['level']):
            raise ValueError('当前角色目标技能等级、可信配置或MP已变化')
        entity = self._monster_stun_target(obj['target'])
        if (type(entity.get('hp')) is not int or not 0 < entity['hp'] <= 65535
                or type(entity.get('status')) is not int or entity['status'] == 1):
            raise ValueError('目标怪物当前不可用')
        if self.motion_proof is not True or self.motion_attack_tainted is not False:
            raise ValueError('请重新同步主人权威位置')
        owner = self.latest.get(0)
        if (type(owner) is not dict or owner.get('position_valid') is not True
                or type(owner.get('generation')) is not int or owner['generation'] != 0):
            raise ValueError('主人位置尚未完整同步')
        cell=entity.get('cell')
        target_cell=(cell if 'target'not in entity and 'deadline'not in entity else entity.get('target'))
        def cell_ok(value):
            return (type(value) is list and len(value) == 2
                    and all(type(v) is int and 0 <= v <= 255 for v in value))
        if skill == 9:
            if (not cell_ok(cell) or not cell_ok(target_cell)
                    or type(entity.get('motion_revision')) is not int
                    or not 0 <= entity['motion_revision'] <= SAFE_INTEGER
                    or entity['motion_revision'] != obj['expected']['target_motion_revision']):
                raise ValueError('目标位置记录已变化或不完整，请重新选择')
        elif not cell_ok(cell) or not strict_equal(cell, target_cell):
            raise ValueError('请等待目标怪物停止移动')
        owner_cell=owner.get('cell');owner_target=owner.get('target')
        if (type(owner_cell)is not list or len(owner_cell)!=2 or any(type(v)is not int or not 0<=v<=255 for v in owner_cell)):
            raise ValueError('主人位置尚未完整同步')
        proof=getattr(self,'owner_motion_state',lambda:None)()
        motion=dict(mode='reported_stationary',motion_revision=owner.get('motion_revision'),
                    command_generation=(proof or {}).get('generation'))
        if not strict_equal(owner_cell,owner_target):
            # Only skill9 adds a reported moving target, with a stationary owner.
            # Keep T970's existing owner envelope for stationary targets.
            if not strict_equal(cell, target_cell):
                raise ValueError('移动目标需要主人权威静止位置')
            collision=(self.world or {}).get('map_collision') or {}
            if (not proof or proof.get('confirmed')is not True or proof.get('epoch')!=self.epoch
                    or proof.get('entry_generation')!=self.entry_generation
                    or proof.get('motion_revision')!=owner.get('motion_revision')
                    or not strict_equal(proof.get('target'),owner_target)
                    or collision.get('status')!='active' or collision.get('epoch')!=self.epoch
                    or collision.get('entry_generation')!=self.entry_generation
                    or collision.get('map')!=self.world['map']):
                raise ValueError('请等待当前主人移动命令与位置确认')
            envelope=motion_envelope(owner,cell,self.flags,self.attrs,self.width,self.height)
            if envelope is None:raise ValueError('当前报告剩余运动范围尚未全部进入8格内图区域')
            motion.update(mode=envelope.mode,command=deepcopy(proof),collision_revision=collision.get('revision'),
                          collision_hash=collision.get('map_sha256'),target=deepcopy(owner_target),
                          native_score=envelope.native_score,bound=envelope.bound,checked_cells=envelope.checked_cells)
        elif max(abs(a-b)for a,b in zip(owner_cell,cell))>current['profile']['max_distance']:
            raise ValueError('目标怪物超出技能距离')
        positions=[deepcopy(owner_cell),deepcopy(cell)]
        current['owner_motion']=motion
        # The received target revision binds selection to the final write,
        # not server AI queued motion or the later MP/99 receipt identity.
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
        observation = self._current_monster_observation(entity)
        if observation is None:
            raise ValueError('目标怪物观察会话已变化，请重新同步')
        if skill in observation.public()['active_skills']:
            raise ValueError('已观察到该技能活动，请等待服务器确认结束')
        current.update(positions=positions, target=target_state)
        from bridge import now
        if now() < self.skill_cooldown_until:
            raise ValueError('技能共享冷却尚未结束，请稍后再试')
        if frozen is not None and not strict_equal(current, frozen):
            raise ValueError('技能、角色、目标或资产已变化，请重新选择')
        return current

    def _publish_monster_stun(self, operation):
        result = dict(operation['pure'].public(), epoch=operation['context'][0],
                      started_ms=operation['started_ms'])
        operation['result'] = result
        operation['requests'][result['request_id']] = deepcopy(result)
        if self._monster_stun_owned(operation):
            self.world['skill_operation'] = deepcopy(result)
            self.emit('skill_operation', operation=deepcopy(result))

    def finish_skill(self, outcome):
        operation = self._monster_stun_active()
        if operation is None:
            return super().finish_skill(outcome)
        if outcome in ('unconfirmed', 'conflict'):
            operation['pure'].finish(outcome)
        self._publish_monster_stun(operation)
        self.last_skill_operation = deepcopy(operation['result'])
        self._monster_stun_history = deepcopy(operation['result'])
        self._monster_stun_history_character = operation['character']
        self._monster_stun_uncertain = operation['result']['status'] in ('unconfirmed', 'conflict')
        self.skill_intent = self.skill_context = None
        self._monster_stun_operation = None

    def _recover_monster_stun(self, operation):
        # Revoked owner/target closes our zone, never a replacement entry.
        if (not self._monster_stun_owned(operation)
                or self.entry_generation != operation['generation']):
            return
        self.set_phase('reconnecting', reason='Character target skill requires authoritative resync')
        if self._monster_stun_owned(operation) and operation['context'][3] is not None:
            operation['context'][3].writer.transport.abort()

    def _monster_stun_outcome(self, operation, outcome):
        if outcome:
            self.finish_skill(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self._recover_monster_stun(operation)
        else:
            self._publish_monster_stun(operation)

    async def cast_monster_stun(self, obj):
        return await self._cast_monster_target(obj, 4)

    async def cast_owner_weaken(self, obj):
        return await self._cast_monster_target(obj, 9)

    async def cast_owner_bind(self, obj):
        return await self._cast_monster_target(obj, 10)

    async def _cast_monster_target(self, obj, skill):
        # Only explicitly registered public routes choose this internal family.
        if type(skill) is not int or skill not in _FAMILIES:
            raise ValueError('Unsupported owner monster skill')
        kind, family, _, intent_type = _FAMILIES[skill]
        expected_keys = {'skill', 'level', 'mp'}
        if skill == 9:
            expected_keys.add('target_motion_revision')
        async with self.request_lock:
            self._owner_snatcher_reused_id(obj)
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected', 'target'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected']) is not dict or set(obj['expected']) != expected_keys
                    or any(type(v) is not int for v in obj['expected'].values())
                    or skill == 9 and not 0 <= obj['expected']['target_motion_revision'] <= SAFE_INTEGER
                    or obj['expected']['skill'] != skill or family(obj['expected']['level']) is None
                    or type(obj['target']) is not dict):
                raise ValueError('无效或过期的角色目标技能确认字段')
            obj = deepcopy(obj)
            selected_profile = family(obj['expected']['level'])
            def make_intent():
                return intent_type(obj['request_id'], obj['target'], obj['expected']['mp'], self.skill_rx_seq,
                                profile=selected_profile)
            pure = make_intent()  # Canonical target, range and MP checks.
            cached = self.skill_requests.get(obj['request_id'])
            if cached is not None:
                original = self._monster_stun_requests.get(obj['request_id'])
                if (cached.get('kind') != kind or original is None
                        or not strict_equal(original['intent'], obj)
                        or original['character'] != self._evasion_character()):
                    raise ValueError('技能编号已用于不同确认')
                return deepcopy(cached)
            for history in (getattr(self, '_owner_pet_positive_history', None), getattr(self, '_area_damage_history', None),
                            getattr(self, '_area_heal_history', None),
                            getattr(self, '_area_stun_history', None),
                            self._monster_stun_history, self._fireball_history, self._pet_heal_history,
                            self._evasion_history, self.last_skill_operation):
                if history and history['request_id'] == obj['request_id']:
                    raise ValueError('历史技能编号不能用于新的发送')
            if len(self.skill_requests) >= 256:
                raise ValueError('本次会话技能请求已达上限，请重新登录')
            self.check_skill_idle()
            frozen = self._monster_stun_selection(obj)
            selected_profile = deepcopy(frozen['profile'])
            pure = make_intent()  # Freeze the verified selection, never HTTP parameters.
            from bridge import now
            context = (self.epoch, self.client, self.world, self.client.zone)
            operation = dict(pure=pure, intent=obj, context=context, generation=self.entry_generation,
                owner_context=self.owner_pet_context, character=self._evasion_character(), frozen=frozen,
                entity_id=frozen['role']['entity_id'], sequence=self.skill_rx_seq, projected=False,
                write_started=False, started_ms=now(), requests=self.skill_requests, result=None,
                motion_collision=(self.collision_move_token() if frozen['owner_motion']['mode']=='reported_motion_envelope' else None))
            self._monster_stun_operation = operation
            self.skill_intent, self.skill_context, self.skill_started_ms = pure, context, operation['started_ms']
            self._monster_stun_requests[obj['request_id']] = dict(intent=obj, character=operation['character'])
            self._publish_monster_stun(operation)

            def guard():
                if not self._monster_stun_current(operation) or self._monster_stun_active() is not operation:
                    return False
                try:
                    if (operation['frozen']['owner_motion']['mode']=='reported_motion_envelope'
                            and not self.collision_move_current(operation['motion_collision'])):return False
                    self._monster_stun_selection(obj, frozen)
                    replacement = make_intent()
                except ValueError:
                    return False
                operation['pure'] = self.skill_intent = replacement
                operation['started_ms'] = self.skill_started_ms = now()
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                self._publish_monster_stun(operation)
                return True

            try:
                send = getattr(context[1], 'send_' + kind + '_guarded')
                await asyncio.wait_for(send(int(obj['target']['key'][2:]), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if self._monster_stun_active() is operation:
                    self.finish_skill('unconfirmed')
                    self._recover_monster_stun(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if self._monster_stun_active() is operation and not self._monster_stun_current(operation):
                self._monster_stun_outcome(operation, 'unconfirmed')
            if self._monster_stun_active() is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._monster_stun_active() is operation:
                        self._monster_stun_outcome(operation, 'unconfirmed')
                self.task(expire())
            return deepcopy(operation['result'])

    def _monster_stun_observing(self):
        operation = self._monster_stun_active()
        if operation is None:
            return None
        if not self._monster_stun_current(operation):
            self._monster_stun_outcome(operation, 'unconfirmed')
            return None
        if not operation['write_started'] or self.skill_rx_seq <= operation['sequence']:
            return None
        return operation

    def observe_skill_stats(self, values):
        if self._monster_stun_active() is None:
            return super().observe_skill_stats(values)
        operation = self._monster_stun_observing()
        if operation is None:
            return
        try:
            outcome = operation['pure'].observe_owner_stats(values, self.skill_rx_seq)
            operation['sequence'] = self.skill_rx_seq
        except ValueError:
            outcome = 'conflict'
        self._monster_stun_outcome(operation, outcome)

    def observe_skill_alarm(self, packet):
        if self._monster_stun_active() is None:
            return super().observe_skill_alarm(packet)
        alarm = skill_alarm(packet)
        self.emit('skill_result', **alarm)
        operation = self._monster_stun_observing()
        if operation is None:
            return
        try:
            outcome = operation['pure'].observe_alarm(alarm, self.skill_rx_seq)
            result = operation['pure'].public()
            operation['sequence'] = self.skill_rx_seq
            if result.get('raw_result') in (0, 1, 14):
                self.skill_cooldown_until = max(self.skill_cooldown_until,
                    operation['started_ms'] + operation['frozen']['profile']['cooldown_ms'])
            if result['success_observed'] and not operation['projected']:
                entity = self._monster_stun_target(operation['intent']['target'])
                observation = self._current_monster_observation(entity)
                if observation is None:
                    raise ValueError('Monster observation context changed')
                # Death terminates presentation, but same-generation 99/MP
                # can still complete the pending receipt without resurrection.
                if entity.get('status') != 1:
                    observation.observe_success(result['level'], self.skill_rx_seq, skill=result['skill'])
                    self._publish_monster_observation(entity, observation)
                operation['projected'] = True
        except ValueError:
            outcome = 'conflict'
        self._monster_stun_outcome(operation, outcome)

    def check_monster_stun_continuity(self):
        operation = self._monster_stun_observing()
        if operation is None:
            return
        entity = self._monster_stun_target(operation['intent']['target'])
        if entity.get('status') == 1 and not operation['pure'].public()['death_observed']:
            outcome = operation['pure'].observe_target_state(
                entity['entry_generation'], 1, self.skill_rx_seq)
            operation['sequence'] = self.skill_rx_seq
            self._monster_stun_outcome(operation, outcome)

    def _monster_observations_current(self):
        return (self.skill_is_current(self._monster_observation_context)
                and self.entry_generation == self._monster_observation_generation)

    def reset_monster_observation(self, entity):
        """A real 6A/B/C creates a fresh unknown observation, never an ACK."""
        if entity.get('kind') != 4:
            return
        target = {k: entity[k] for k in ('key', 'resource', 'entry_generation')}
        try:
            observation = MonsterSkillObservations(self.epoch, target)
        except ValueError:
            # Existing visibility supports wider 6C IDs than this fixed98
            # target subset. Preserve the entity without enabling its skill.
            self._monster_observations.pop(entity['key'], None)
            entity.pop('skill_observations', None)
            return
        self._monster_observations[entity['key']] = observation
        entity['skill_observations'] = observation.public()

    def remove_monster_observation(self, key):
        self._monster_observations.pop(key, None)

    def _current_monster_observation(self, entity):
        if not self._monster_observations_current():
            return None
        observation = self._monster_observations.get(entity['key'])
        target = {k: entity.get(k) for k in ('key', 'resource', 'entry_generation')}
        if observation is None or not strict_equal(observation.public()['target'], target):
            return None
        return observation

    def _publish_monster_observation(self, entity, observation):
        entity['skill_observations'] = observation.public()
        self.emit('entity', entity=deepcopy(entity))

    def invalidate_monster_observations(self):
        self._monster_observation_context = None
        for key, entity in (self.world or {}).get('entities', {}).items():
            observation = self._monster_observations.get(key)
            target = {k: entity.get(k) for k in ('key', 'resource', 'entry_generation')}
            if (entity.get('kind') == 4 and observation is not None
                    and strict_equal(observation.public()['target'], target)):
                observation.invalidate()
                self._publish_monster_observation(entity, observation)
        self._monster_observations = {}

    def invalidate_monster_observation(self, entity):
        observation = self._current_monster_observation(entity)
        if observation is not None:
            observation.invalidate()
            entity['skill_observations'] = observation.public()

    def observe_monster_skill_end(self, body):
        event = skill_effects(body)
        if event['kind'] != 4 or not self._monster_observations_current():
            return
        entity = self.world.get('entities', {}).get(f"4:{event['entity']}")
        if entity is None:
            return
        observation = self._current_monster_observation(entity)
        if observation is None:
            return
        try:
            observation.observe_end(event, self.skill_rx_seq)
        except ValueError:
            # Unknown action never starts an effect or supplies a cast ACK.
            observation.invalidate()
        if entity.get('status') == 1:
            observation.invalidate()
        self._publish_monster_observation(entity, observation)
