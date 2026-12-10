"""Skill12: shared reservation, actual95 membership and per-owned-target HP.

The session freezes owner/pet identities under the existing write lock. Only
successfully projected BC/BD can supply HP; fresh snapshots never supply ACKs.
"""
import asyncio
from copy import copy, deepcopy
import re

from client import ProtocolError
from area_stun_session import AreaStunSession
from area_heal_intent import AreaHeal
from area_heal_profiles import profile as family_profile, validated_profile
from area_heal_codec import area_heal_result
from pet_control import parse_pet_control
from pet_lifecycle import PetLifecycle
from pet_summon_session import SAFE_INTEGER, strict_equal
from skill_cast import skill_alarm

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class AreaHealSession(AreaStunSession):
    def init_skill_session(self):
        super().init_skill_session()
        self._area_heal_operation = None
        self._area_heal_requests = {}
        self._area_heal_history = None
        self._area_heal_history_character = None
        self._area_heal_uncertain = False

    def _area_heal_profile(self):
        return None

    def area_heal_capability_view(self):
        try:
            value = validated_profile(self._area_heal_profile())
        except ValueError:
            return None
        world = self.world or {}
        rows = world.get('skills')
        if world.get('skills_snapshot_complete') is not True or type(rows) is not list:
            return None
        learned = [r for r in rows if type(r) is dict and type(r.get('skill')) is int and r['skill'] == 12]
        return value if len(learned) == 1 and strict_equal(learned[0].get('level'), value['level']) else None

    def reset_skill_entry(self):
        super().reset_skill_entry()
        self._area_heal_requests = {}
        self._area_heal_uncertain = False
        previous = self.world.get('skill_operation')
        if (previous and previous.get('kind') == 'area_heal'
                and self._evasion_character() != self._area_heal_history_character):
            self.world['skill_operation'] = None

    def check_skill_idle(self):
        if self._area_heal_uncertain:
            raise ValueError('请等待群体治疗结果重新同步；不要重复提交')
        super().check_skill_idle()

    def _area_heal_reused_id(self, obj):
        if type(obj) is dict and type(obj.get('request_id')) is str:
            request_id = obj['request_id']
            cached = self.skill_requests.get(request_id)
            if (cached and cached.get('kind') == 'area_heal'
                    or self._area_heal_history and self._area_heal_history['request_id'] == request_id):
                raise ValueError('技能编号已用于不同确认或历史操作')

    async def cast_self_heal(self, obj):
        self._area_heal_reused_id(obj)
        return await super().cast_self_heal(obj)

    async def cast_self_evasion(self, obj):
        self._area_heal_reused_id(obj)
        return await super().cast_self_evasion(obj)

    async def cast_self_effect(self, obj):
        self._area_heal_reused_id(obj)
        return await super().cast_self_effect(obj)

    async def cast_pet_heal(self, obj):
        self._area_heal_reused_id(obj)
        return await super().cast_pet_heal(obj)

    async def cast_fireball(self, obj):
        self._area_heal_reused_id(obj)
        return await super().cast_fireball(obj)

    async def cast_monster_stun(self, obj):
        self._area_heal_reused_id(obj)
        return await super().cast_monster_stun(obj)

    async def cast_area_stun(self, obj):
        self._area_heal_reused_id(obj)
        return await super().cast_area_stun(obj)

    def _area_heal_active(self):
        op = self._area_heal_operation
        return op if op is not None and self.skill_intent is op['pure'] else None

    def _area_heal_owned(self, op):
        return self.skill_is_current(op['context']) and self._evasion_character() == op['character']

    def _area_heal_current(self, op):
        if not (self._area_heal_owned(op) and self.entry_generation == op['generation']
                and self.owner_pet_context is op['owner_context'] and self._owner_pet_current()):
            return False
        # Any frozen pet loss/replacement closes the operation, even if the
        # eventual95 has not yet disclosed whether that pet was a target.
        records = self.owner_pets.snapshot()['records']
        for target in op['targets']:
            if target['kind'] == 3:
                if self.world['player'].get('entity_id') != target['id']:
                    return False
            else:
                row = records.get(f"0:{target['kind']}")
                if (row is None or row['generation'] != target['generation']
                        or row['projection']['view']['resource'] != target['resource']):
                    return False
        return True

    def _area_heal_snapshot(self, target):
        current = self._evasion_snapshot()
        current['profile'] = self.area_heal_capability_view()
        if current['profile'] is None:
            raise ValueError('当前群体治疗等级或可信配置尚未同步')
        owner = current['role']['entity_id']
        if target['id'] != owner:
            raise ValueError('群体治疗中心必须属于当前主人')
        if target['kind'] < 3:
            record = current['snapshot']['records'].get(f"0:{target['kind']}")
            if record is None or record['generation'] != target['generation']:
                raise ValueError('中心宠物已移除或换代')
            p = record['projection']; view = p['view']; stats = view.get('stats')
            if (p['stats_current'] is not True or view['resource'] != target['resource']
                    or type(stats) is not list or len(stats) != 14
                    or any(type(v) is not int or not 0 <= v <= 65535 for v in stats)
                    or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                    or view.get('status') == 1 or view['hp'] != stats[10] or view['max_hp'] != stats[12]):
                raise ValueError('中心宠物完整生命状态不可用')
            current['positions'] = self._pet_heal_positions(dict(slot=target['kind'], generation=target['generation']))
        else:
            if self.motion_proof is not True or self.motion_attack_tainted is not False:
                raise ValueError('等待主人权威位置同步')
            actor = self.latest.get(0)
            if (type(actor) is not dict or actor.get('generation') != 0
                    or actor.get('position_valid') is not True or actor.get('position_requires_resync') is True
                    or type(actor.get('cell')) is not list or len(actor['cell']) != 2
                    or any(type(v) is not int or not 0 <= v <= 255 for v in actor['cell'])
                    or not strict_equal(actor['cell'], actor.get('target'))):
                raise ValueError('请等待主人停止移动并同步位置')
            current['positions'] = [deepcopy(actor['cell'])]
        return current

    def _area_heal_selection(self, obj, frozen=None):
        current = self._area_heal_snapshot(obj['target'])
        if (current['role']['stats'][11] != obj['expected']['mp']
                or current['profile']['level'] != obj['expected']['level']):
            raise ValueError('群体治疗等级或MP已变化，请重新选择')
        from bridge import now
        if now() < self.skill_cooldown_until:
            raise ValueError('技能共享冷却尚未结束')
        if frozen is not None and not strict_equal(current, frozen):
            raise ValueError('技能、位置、目标或资产已变化，请重新选择')
        return current

    @staticmethod
    def _area_heal_targets(frozen):
        role = frozen['role']; owner = role['entity_id']
        rows = [dict(kind=3, id=owner, generation=0, resource=0, hp=role['hp'], max_hp=role['max_hp'])]
        for slot in range(3):
            record = frozen['snapshot']['records'].get(f'0:{slot}')
            if record is None:
                continue
            p = record['projection']; view = p['view']; stats = view.get('stats')
            if (p['stats_current'] is not True or type(stats) is not list or len(stats) != 14
                    or any(type(v) is not int or not 0 <= v <= 65535 for v in stats)
                    or not 0 <= stats[10] <= stats[12] or stats[12] == 0
                    or view['hp'] != stats[10] or view['max_hp'] != stats[12]):
                raise ValueError('等待所有自有出战宠完整HP同步')
            rows.append(dict(kind=slot, id=owner, generation=record['generation'], resource=view['resource'],
                             hp=view['hp'], max_hp=view['max_hp']))
        return rows

    def _area_heal_consistent(self, op, role=None, pets=None):
        if not self._area_heal_current(op):
            raise ValueError('群体治疗归属已变化')
        current = self._area_heal_snapshot(op['intent']['target'])
        expected = dict(op['frozen'], role=op['role'] if role is None else role,
                        snapshot=op['pets'] if pets is None else pets)
        if not strict_equal(current, expected):
            raise ValueError('群体治疗期间出现未归属的状态变化')

    def _publish_area_heal(self, op):
        result = dict(op['pure'].public(), epoch=op['context'][0], started_ms=op['started_ms'])
        op['result'] = result
        op['requests'][result['request_id']] = deepcopy(result)
        if self._area_heal_owned(op):
            self.world['skill_operation'] = deepcopy(result)
            self.emit('skill_operation', operation=deepcopy(result))

    def finish_skill(self, outcome):
        op = self._area_heal_active()
        if op is None:
            return super().finish_skill(outcome)
        if outcome in ('unconfirmed', 'conflict'):
            op['pure'].finish(outcome)
        self._publish_area_heal(op)
        self.last_skill_operation = deepcopy(op['result'])
        self._area_heal_history = deepcopy(op['result'])
        self._area_heal_history_character = op['character']
        self._area_heal_uncertain = op['result']['status'] in ('unconfirmed', 'conflict')
        self.skill_intent = self.skill_context = self._area_heal_operation = None

    def _recover_area_heal(self, op):
        if not self._area_heal_owned(op) or self.entry_generation != op['generation']:
            return
        self.set_phase('reconnecting', reason='Area heal requires authoritative resync')
        if self._area_heal_owned(op) and op['context'][3] is not None:
            op['context'][3].writer.transport.abort()

    def _area_heal_outcome(self, op, outcome):
        if outcome:
            self.finish_skill(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self._recover_area_heal(op)
        else:
            self._publish_area_heal(op)

    async def cast_area_heal(self, obj):
        async with self.request_lock:
            self._owner_snatcher_reused_id(obj)
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected', 'target'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER or obj['epoch'] != self.epoch
                    or type(obj['request_id']) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected']) is not dict or set(obj['expected']) != {'skill', 'level', 'mp'}
                    or any(type(v) is not int for v in obj['expected'].values())
                    or obj['expected']['skill'] != 12 or family_profile(obj['expected']['level']) is None
                    or not family_profile(obj['expected']['level'])['mp_cost'] <= obj['expected']['mp'] <= 65535
                    or type(obj['target']) is not dict or set(obj['target']) != {'kind', 'id', 'generation', 'resource'}
                    or any(type(v) is not int for v in obj['target'].values())
                    or not 0 <= obj['target']['kind'] <= 3 or not 0 <= obj['target']['id'] <= 1023
                    or (obj['target']['kind'] == 3 and (obj['target']['generation'] != 0 or obj['target']['resource'] != 0))
                    or (obj['target']['kind'] < 3 and (not 1 <= obj['target']['generation'] <= SAFE_INTEGER
                                                     or not 1 <= obj['target']['resource'] <= 65535))):
                raise ValueError('无效或过期的群体治疗确认字段')
            obj = deepcopy(obj)
            cached = self.skill_requests.get(obj['request_id'])
            if cached is not None:
                original = self._area_heal_requests.get(obj['request_id'])
                if (cached.get('kind') != 'area_heal' or original is None
                        or not strict_equal(original['intent'], obj) or original['character'] != self._evasion_character()):
                    raise ValueError('技能编号已用于不同确认')
                return deepcopy(cached)
            for history in (getattr(self, '_owner_pet_positive_history', None), self._area_heal_history, self._area_stun_history, self._monster_stun_history,
                            self._fireball_history, self._pet_heal_history, self._evasion_history, self.last_skill_operation):
                if history and history['request_id'] == obj['request_id']:
                    raise ValueError('历史技能编号不能用于新的发送')
            if len(self.skill_requests) >= 256:
                raise ValueError('本次会话技能请求已达上限，请重新登录')
            self.check_skill_idle()
            frozen = self._area_heal_selection(obj)
            targets = self._area_heal_targets(frozen)
            def make_intent():
                return AreaHeal(obj['request_id'], obj['target'], obj['expected']['mp'], self.skill_rx_seq,
                    source_id=frozen['role']['entity_id'], owned_targets=targets, profile=frozen['profile'])
            pure = make_intent()
            from bridge import now
            context = (self.epoch, self.client, self.world, self.client.zone)
            op = dict(pure=pure, intent=obj, context=context, generation=self.entry_generation,
                owner_context=self.owner_pet_context, character=self._evasion_character(), frozen=frozen,
                role=deepcopy(frozen['role']), pets=deepcopy(frozen['snapshot']), targets=targets, sequence=self.skill_rx_seq,
                write_started=False, started_ms=now(), requests=self.skill_requests, result=None)
            self._area_heal_operation = op
            self.skill_intent, self.skill_context, self.skill_started_ms = pure, context, op['started_ms']
            self._area_heal_requests[obj['request_id']] = dict(intent=obj, character=op['character'])
            self._publish_area_heal(op)
            def guard():
                if not self._area_heal_current(op) or self._area_heal_active() is not op:
                    return False
                try:
                    self._area_heal_selection(obj, frozen)
                    replacement = make_intent()
                except ValueError:
                    return False
                op['pure'] = self.skill_intent = replacement
                op['started_ms'] = self.skill_started_ms = now()
                op['sequence'] = self.skill_rx_seq
                op['write_started'] = True
                self._publish_area_heal(op)
                return True
            try:
                await asyncio.wait_for(context[1].send_area_heal_guarded(
                    frozen['role']['entity_id'], obj['target']['kind'], guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if self._area_heal_active() is op:
                    self.finish_skill('unconfirmed'); self._recover_area_heal(op)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if self._area_heal_active() is op and not self._area_heal_current(op):
                self._area_heal_outcome(op, 'unconfirmed')
            if self._area_heal_active() is op:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._area_heal_active() is op:
                        self._area_heal_outcome(op, 'unconfirmed')
                self.task(expire())
            return deepcopy(op['result'])

    def _area_heal_observing(self):
        op = self._area_heal_active()
        if op is None:
            return None
        if not self._area_heal_current(op):
            self._area_heal_outcome(op, 'unconfirmed')
            return None
        return op if op['write_started'] and self.skill_rx_seq > op['sequence'] else None

    def observe_skill_stats(self, values):
        if self._area_heal_active() is None:
            return super().observe_skill_stats(values)
        op = self._area_heal_observing()
        if op is None:
            return
        try:
            role = deepcopy(op['role'])
            for key, value in values.items():
                if key not in (10, 11) and role['stats'][key] != value:
                    raise ValueError('Unexpected owner stat change')
                role['stats'][key] = value
                if key == 10:
                    role['hp'] = value
            self._area_heal_consistent(op, role=role)
            outcome = op['pure'].observe_owner_stats(values, self.skill_rx_seq)
            op.update(role=role, sequence=self.skill_rx_seq)
        except ValueError:
            outcome = 'conflict'
        self._area_heal_outcome(op, outcome)

    def observe_area_heal_owner(self, body, before, after):
        op = self._area_heal_observing()
        if op is None:
            return
        try:
            if (not isinstance(before, PetLifecycle) or not isinstance(after, PetLifecycle)
                    or not strict_equal(before.snapshot(), op['pets'])
                    or not strict_equal(after.snapshot(), self.owner_pets.snapshot())
                    or after.snapshot()['last_sequence'] != self.skill_rx_seq):
                raise ValueError('Missing owner pet projection')
            parsed = parse_pet_control(body)
            if parsed['opcode'] not in (0xbc, 0xbd):
                raise ValueError('Pet lifecycle changed')
            slot = parsed['active_slot']; previous = before.snapshot()['records'].get(f'0:{slot}')
            if previous is None:
                raise ValueError('Missing pet stat source')
            values = dict(enumerate(parsed['stats'])) if parsed['opcode'] == 0xbc else {parsed['index']: parsed['value']}
            old = previous['projection']['view']
            if (any(k not in (10, 11) and old['stats'][k] != v for k, v in values.items())
                    or parsed['opcode'] == 0xbc and parsed['synergy'] != old['synergy']):
                raise ValueError('Unexpected pet stat change')
            candidate = copy(before); candidate.apply(body, self.epoch, self.skill_rx_seq)
            pets = candidate.snapshot()
            if not strict_equal(pets, after.snapshot()):
                raise ValueError('Projection mismatch')
            self._area_heal_consistent(op, pets=pets)
            outcome = op['pure'].observe_pet_stats(slot, previous['generation'], values, self.skill_rx_seq)
            op.update(pets=pets, sequence=self.skill_rx_seq)
        except ValueError:
            outcome = 'conflict'
        self._area_heal_outcome(op, outcome)

    def _area_heal_cooldown(self, op):
        self.skill_cooldown_until = max(self.skill_cooldown_until,
            op['started_ms'] + op['frozen']['profile']['cooldown_ms'])

    def observe_area_heal_result(self, body):
        op = self._area_heal_observing()
        if op is None:
            return
        try:
            self._area_heal_consistent(op)
            outcome = op['pure'].observe_area(area_heal_result(body), self.skill_rx_seq)
            op['sequence'] = self.skill_rx_seq
            if op['pure'].public()['area_observed']:
                self._area_heal_cooldown(op)
        except ValueError:
            outcome = 'unconfirmed'
        self._area_heal_outcome(op, outcome)

    def observe_skill_alarm(self, body):
        if self._area_heal_active() is None:
            return super().observe_skill_alarm(body)
        op = self._area_heal_observing()
        if op is None:
            return
        try:
            self._area_heal_consistent(op)
            alarm = skill_alarm(body); self.emit('skill_result', **alarm)
            outcome = op['pure'].observe_alarm(alarm, self.skill_rx_seq)
            op['sequence'] = self.skill_rx_seq
            if op['pure'].public().get('raw_result') in (0, 1, 14):
                self._area_heal_cooldown(op)
        except ValueError:
            outcome = 'unconfirmed'
        self._area_heal_outcome(op, outcome)

    def check_area_heal_continuity(self):
        op = self._area_heal_active()
        if op is None:
            return
        if not self._area_heal_current(op):
            self._area_heal_outcome(op, 'unconfirmed')
        elif op['write_started']:
            try:
                self._area_heal_consistent(op)
            except ValueError:
                self._area_heal_outcome(op, 'conflict')
