"""Shared self timed-effect session (legacy evasion compatible): one write, MP/99/45 evidence, no local expiry.

The host supplies the trusted profile, guarded GameClient sender, complete66
reset, post-reducer45 callback and a continuity check after every packet.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from pet_summon_session import SAFE_INTEGER, strict_equal
from self_evasion_intent import SelfEffect, SelfEvasion
from self_effect_candidates import original_profile, effect_slot_available, SKILLS
from skill_cast import skill_alarm
from skill_effects import reduce_skill_effects
from skill_session import SkillSession

SEND_TIMEOUT = REPLY_TIMEOUT = 3
PROFILE = dict(skill=1, level=1, target='self', mp_cost=7, effect=1,
               cooldown_ms=5000, duration_ms=3000)


class SelfEvasionSession(SkillSession):
    def init_skill_session(self):
        super().init_skill_session()
        self._evasion_operation = None
        self._evasion_requests = {}
        self._evasion_history = None
        self._evasion_history_character = None
        self._evasion_uncertain = False

    def _evasion_profile(self):
        """Internal trusted provider; never accepted from HTTP."""
        return None

    def _self_effect_profile(self, skill, level):
        """Internal trusted current-configuration provider; default disabled."""
        return None

    def _self_effect_verified_profile(self, skill, level):
        candidate = original_profile(skill, level)
        if candidate is None:
            return None
        value = self._self_effect_profile(skill, level)
        return deepcopy(value) if strict_equal(value, candidate.session_parameters()) else None

    def self_effect_capability_view(self):
        # Configuration availability is not permission or proof of learning.
        profiles = []
        for skill in SKILLS:
            for level in range(1, 8):
                value = self._self_effect_verified_profile(skill, level)
                if value is not None:
                    profiles.append(value)
        return dict(profiles=profiles)

    def _evasion_verified_profile(self):
        value = self._evasion_profile()
        return deepcopy(value) if strict_equal(value, PROFILE) else None

    def evasion_capability_view(self):
        value = self._evasion_verified_profile()
        return ({key: value[key] for key in ('skill', 'level', 'target', 'mp_cost', 'cooldown_ms')}
                if value is not None else None)

    def _evasion_character(self):
        player = (self.world or {}).get('player', {})
        selected = getattr(self.client, 'character', {}) or {}
        return selected.get('slot'), player.get('name'), player.get('type')

    def reset_skill_entry(self):
        super().reset_skill_entry()
        self._evasion_requests = {}
        self._evasion_uncertain = False
        previous = self.world.get('skill_operation')
        if (previous and previous.get('kind') in ('self_evasion', 'self_effect')
                and self._evasion_character() != self._evasion_history_character):
            self.world['skill_operation'] = None

    def check_skill_idle(self):
        if self._evasion_uncertain:
            raise ValueError('请等待自用技能结果重新同步；不要重复提交')
        if self._evasion_active() is not None:
            raise ValueError('请等待自用技能结果同步')
        super().check_skill_idle()

    async def cast_self_heal(self, obj):
        # The original method caches by ID. Reject an evasion ID both before
        # and after waiting on its request lock; a competing evasion can fill
        # the cache while this call waits. The base never resends a cached ID.
        if type(obj) is dict and type(obj.get('request_id')) is str:
            cached = self.skill_requests.get(obj['request_id'])
            history = self._evasion_history
            if ((cached and cached.get('kind') in ('self_evasion', 'self_effect'))
                    or history and history['request_id'] == obj['request_id']):
                raise ValueError('技能编号已用于不同确认或历史操作')
        result = await super().cast_self_heal(obj)
        if result['kind'] != 'self_heal':
            raise ValueError('技能编号已用于不同确认')
        return result

    def _evasion_owned(self, operation):
        return (operation is not None and self.skill_is_current(operation['context'])
                and self._evasion_character() == operation['character'])

    def _evasion_current(self, operation):
        return (self._evasion_owned(operation)
                and self.entry_generation == operation['generation']
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def _evasion_active(self):
        operation = self._evasion_operation
        return (operation if operation is not None
                and self.skill_intent is operation['pure'] else None)

    def _evasion_other_idle(self):
        self.check_shop_idle()
        if (self.pending is not None or self.world['combat']['target']
                or self.inventory_intent is not None or self.world['pickup_pending']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _evasion_snapshot(self, skill=1, level=1, kind='self_evasion'):
        # Reuse the complete role/skills/SP/inventory/GP/owner-pet barrier,
        # without importing allocation's concurrent-operation reservation.
        snapshot = self._skill_allocation_ready()
        self._evasion_other_idle()
        player = self.world['player']
        # World actors use 13 bits. A 99 receipt limits only its target to
        # 10 bits, including self-targets. Keep those checks in each codec.
        if type(player.get('entity_id')) is not int or not 0 <= player['entity_id'] <= 8191:
            raise ValueError('请等待当前角色身份完整同步')
        stats = player.get('stats')
        if (type(stats) is not list or len(stats) != 14
                or any(type(value) is not int or not 0 <= value <= 65535 for value in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or player.get('status') == 1 or player.get('hp') != stats[10]
                or player.get('max_hp') != stats[12]):
            raise ValueError('角色生命或MP状态不一致，请重新同步')
        character = self._evasion_character()
        selected = getattr(self.client, 'character', {}) or {}
        if (type(character[0]) is not int or type(character[1]) is not str or not character[1]
                or type(character[2]) is not int
                or selected.get('name') != character[1] or selected.get('type') != character[2]):
            raise ValueError('当前角色身份尚未完整同步')
        effects = self._skill_effect_state
        rows = player.get('effects')
        valid_rows = (type(rows) is list and all(type(row) is dict
            and set(row) == {'kind', 'slot'}
            and all(type(row[k]) is int and 0 <= row[k] <= 255 for k in row) for row in rows))
        slots = {row['slot']: row['kind'] for row in rows} if valid_rows else {}
        if (effects is None or not effects.complete or effects.epoch != self.epoch
                or effects.entity != player.get('entity_id')
                or not strict_equal(effects.public(), self.world.get('skill_effects'))
                or not valid_rows or not strict_equal(
                    [dict(skill=slots[slot], effect=slot) for slot in sorted(slots)],
                    effects.public()['effects'])):
            raise ValueError('请等待当前角色持续效果完整同步')
        return dict(snapshot=snapshot, inventory=deepcopy(self.world['inventory']),
                    role=deepcopy(player), skills=deepcopy(self.world['skills']),
                    points=self.world['skill_points'], entry_map=self.world['map'],
                    effects=effects.public(), profile=(self._evasion_verified_profile() if kind == 'self_evasion'
                        else self._self_effect_verified_profile(skill, level)))

    def _evasion_selection(self, obj, frozen=None, kind='self_evasion'):
        skill, level = obj['expected']['skill'], obj['expected']['level']
        current = self._evasion_snapshot(skill, level, kind)
        if (current['profile'] is None
                or not any(row['skill'] == skill and row['level'] == level for row in current['skills'])
                or obj['expected']['mp'] != current['role']['stats'][11]
                or obj['expected']['mp'] < current['profile']['mp_cost']):
            raise ValueError('当前技能等级、可信配置或MP不满足自用条件，请重新选择')
        if kind == 'self_effect' and not effect_slot_available(
                original_profile(skill, level), current['effects']):
            raise ValueError('当前效果槽已占用；请等待服务器确认效果结束')
        from bridge import now
        if now() < self.skill_cooldown_until:
            raise ValueError('技能共享冷却尚未结束，请稍后再试')
        if frozen is not None and not strict_equal(current, frozen):
            raise ValueError('技能、角色、物品或宠物状态已变化，请重新选择')
        return current

    def _evasion_consistent(self, operation, role=None, effects=None):
        if not self._evasion_current(operation):
            raise ValueError('当前自用技能归属已变化')
        pure = operation['pure']
        current = self._evasion_snapshot(pure.skill, pure.level, pure.kind)
        expected = dict(operation['frozen'], role=operation['role'] if role is None else role,
                        effects=(operation['effects'] if effects is None else effects).public())
        if not strict_equal(current, expected):
            raise ValueError('自用技能期间角色、技能或资产出现未归属变化')

    def _publish_evasion(self, operation):
        result = dict(operation['pure'].public(), epoch=operation['context'][0],
                      started_ms=operation['started_ms'])
        operation['result'] = result
        operation['requests'][result['request_id']] = deepcopy(result)
        if self._evasion_owned(operation):
            self.world['skill_operation'] = deepcopy(result)
            self.emit('skill_operation', operation=deepcopy(result))

    def finish_skill(self, outcome):
        operation = self._evasion_active()
        if operation is None:
            return super().finish_skill(outcome)
        if outcome in ('unconfirmed', 'conflict'):
            operation['pure'].finish(outcome)
        self._publish_evasion(operation)
        self.last_skill_operation = deepcopy(operation['result'])
        self._evasion_history = deepcopy(operation['result'])
        self._evasion_history_character = operation['character']
        self._evasion_uncertain = operation['result']['status'] != 'confirmed'
        self.skill_intent = self.skill_context = None
        self._evasion_operation = None

    def _recover_evasion(self, operation):
        if not self._evasion_current(operation):
            return
        self.set_phase('reconnecting', reason='Self evasion requires authoritative resync')
        if self._evasion_owned(operation) and operation['context'][3] is not None:
            operation['context'][3].writer.transport.abort()

    def _evasion_outcome(self, operation, outcome):
        if outcome:
            self.finish_skill(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self._recover_evasion(operation)
        else:
            self._publish_evasion(operation)

    async def cast_self_evasion(self, obj):
        return await self._cast_self_effect(obj, kind='self_evasion')

    async def cast_self_effect(self, obj):
        return await self._cast_self_effect(obj, kind='self_effect')

    async def _cast_self_effect(self, obj, *, kind):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected']) is not dict or set(obj['expected']) != {'skill', 'level', 'mp'}
                    or any(type(obj['expected'][key]) is not int for key in obj['expected'])
                    or original_profile(obj['expected']['skill'], obj['expected']['level']) is None
                    or kind == 'self_evasion' and (obj['expected']['skill'], obj['expected']['level']) != (1, 1)
                    or not 0 <= obj['expected']['mp'] <= 65535):
                raise ValueError('无效或过期的自用技能确认字段')
            obj = deepcopy(obj)
            if (getattr(self, '_owner_pet_positive_history', None) or {}).get('request_id') == obj['request_id']:
                raise ValueError('历史技能编号不能用于新的发送')
            cached = self.skill_requests.get(obj['request_id'])
            if cached is not None:
                original = self._evasion_requests.get(obj['request_id'])
                if (cached.get('kind') != kind or original is None
                        or not strict_equal(original['intent'], obj)
                        or original['character'] != self._evasion_character()):
                    raise ValueError('技能编号已用于不同确认')
                return deepcopy(cached)
            if self._evasion_history and self._evasion_history['request_id'] == obj['request_id']:
                raise ValueError('历史自用技能编号不能用于新的发送')
            if len(self.skill_requests) >= 256:
                raise ValueError('本次会话技能请求已达上限，请重新登录')
            self.check_skill_idle()
            frozen = self._evasion_selection(obj, kind=kind)
            from bridge import now
            started = now()
            def make_intent():
                parameters = dict(mp=obj['expected']['mp'], max_mp=frozen['role']['stats'][13],
                                  cost=frozen['profile']['mp_cost'], effect=frozen['profile']['effect'])
                model = SelfEvasion if kind == 'self_evasion' else SelfEffect
                if kind == 'self_effect':
                    parameters.update(skill=obj['expected']['skill'], level=obj['expected']['level'])
                return model(obj['request_id'], frozen['role']['entity_id'], self.skill_rx_seq, **parameters)

            pure = make_intent()
            context = (self.epoch, self.client, self.world, self.client.zone)
            operation = dict(pure=pure, context=context, generation=self.entry_generation,
                owner_context=self.owner_pet_context, character=self._evasion_character(), frozen=frozen,
                role=deepcopy(frozen['role']), effects=self._skill_effect_state,
                write_started=False, started_ms=started, requests=self.skill_requests, result=None)
            self._evasion_operation = operation
            self.skill_intent, self.skill_context, self.skill_started_ms = pure, context, started
            self._evasion_requests[obj['request_id']] = dict(intent=obj, character=operation['character'])
            self._publish_evasion(operation)

            def guard():
                if not self._evasion_current(operation) or self._evasion_active() is not operation:
                    return False
                try:
                    self._evasion_selection(obj, frozen, kind=kind)
                    replacement = make_intent()
                except ValueError:
                    return False
                operation['pure'] = self.skill_intent = replacement
                operation['started_ms'] = self.skill_started_ms = now()
                operation['write_started'] = True
                self._publish_evasion(operation)
                return True

            try:
                send = (context[1].send_self_evasion_guarded(frozen['role']['entity_id'], guard)
                        if kind == 'self_evasion' else context[1].send_self_effect_guarded(
                            frozen['role']['entity_id'], frozen['profile']['skill'], guard))
                await asyncio.wait_for(send, SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if self._evasion_active() is operation:
                    self.finish_skill('unconfirmed')
                    self._recover_evasion(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if self._evasion_active() is operation and not self._evasion_current(operation):
                self.finish_skill('unconfirmed')
            if self._evasion_active() is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._evasion_current(operation) and self._evasion_active() is operation:
                        self.finish_skill('unconfirmed')
                        self._recover_evasion(operation)
                self.task(expire())
            return deepcopy(operation['result'])

    def observe_evasion_owner_budget(self, budget):
        """BC03 projection only; authoritative state, never cast evidence."""
        operation = self._evasion_active()
        if (operation is None or operation['pure'].skill != 29
                or not self._evasion_current(operation) or not operation['write_started']
                or self.skill_rx_seq <= operation['pure'].barrier):
            return
        if type(budget) is int and 0 <= budget <= 255:
            # Subsequent ordinary stats callback still compares every other
            # role/asset field; queued-before-write changes remain invalid.
            operation['role']['budget'] = budget

    def observe_skill_stats(self, values):
        operation = self._evasion_active()
        if operation is None:
            return super().observe_skill_stats(values)
        if (not self._evasion_current(operation) or not operation['write_started']
                or self.skill_rx_seq <= operation['pure'].barrier):
            return
        try:
            role = deepcopy(operation['role'])
            if (type(values) is not dict or any(type(k) is not int or not 0 <= k < 14
                    or type(v) is not int or not 0 <= v <= 65535 for k, v in values.items())):
                raise ValueError('Invalid own stats')
            for key, value in values.items():
                role['stats'][key] = value
                if key == 10: role['hp'] = value
                if key == 12: role['max_hp'] = value
            self._evasion_consistent(operation, role=role)
            outcome = operation['pure'].observe_stats(values, self.skill_rx_seq)
            operation['role'] = role
        except ValueError:
            outcome = 'conflict'
        self._evasion_outcome(operation, outcome)

    def observe_skill_alarm(self, packet):
        operation = self._evasion_active()
        if operation is None:
            return super().observe_skill_alarm(packet)
        alarm = skill_alarm(packet)
        self.emit('skill_result', **alarm)
        if (not self._evasion_current(operation) or not operation['write_started']
                or self.skill_rx_seq <= operation['pure'].barrier):
            return
        try:
            self._evasion_consistent(operation)
            if (operation['pure'].kind == 'self_evasion' and alarm['caster_kind'] == 3 and alarm['target_kind'] == 3
                    and alarm['target_id'] == operation['pure'].entity_id
                    and alarm['skill'] == 1 and alarm['raw_result'] == 1):
                # Original success writes this output; rejection tails remain
                # unread. Only archive a zero predicate for visual parity.
                self.emit('self_evasion_visual', request_id=operation['pure'].request_id,
                          skill=1, level=1, zero_value=packet[6:8] == b'\0\0')
            outcome = operation['pure'].observe_alarm(alarm, self.skill_rx_seq)
            if operation['pure'].success_observed:
                self.skill_cooldown_until = max(self.skill_cooldown_until,
                    operation['started_ms'] + operation['frozen']['profile']['cooldown_ms'])
        except ValueError:
            outcome = 'conflict'
        self._evasion_outcome(operation, outcome)

    def observe_evasion_effect(self, parsed45):
        operation = self._evasion_active()
        if (operation is None or not self._evasion_current(operation) or not operation['write_started']
                or self.skill_rx_seq <= operation['pure'].barrier or parsed45 is None):
            return
        try:
            effects = reduce_skill_effects(operation['effects'], parsed45, epoch=self.epoch)
            role = deepcopy(operation['role'])
            role['effects'] = [dict(kind=row['skill'], slot=row['effect'])
                               for row in effects.public()['effects']]
            self._evasion_consistent(operation, role=role, effects=effects)
            outcome = operation['pure'].observe_effect(parsed45, self.skill_rx_seq)
            operation.update(role=role, effects=effects)
        except ValueError:
            outcome = 'conflict'
        self._evasion_outcome(operation, outcome)

    def check_evasion_continuity(self):
        operation = self._evasion_active()
        if operation is None or not self._evasion_current(operation) or not operation['write_started']:
            return
        try:
            self._evasion_consistent(operation)
        except ValueError:
            self._evasion_outcome(operation, 'conflict')
