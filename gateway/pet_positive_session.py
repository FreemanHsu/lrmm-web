"""Fixed pet18 -> owner/self/other-own-pet; host owns authoritative reduction.

Initialize after PetTargetSession and SkillEffectSession. Route accepted BC/BD
with before/after lifecycles, 45 AFTER owner effects, 99 after RX increment,
and combat BEFORE ordinary reduction. Check continuity after every packet.
The host supplies independently verified current configuration and the narrow
private sender. This module neither encodes identity nor projects gameplay state.
"""
import asyncio
from copy import copy, deepcopy

from bridge import now
from client import ProtocolError
from pet_control import parse_pet_control
from pet_lifecycle import PetLifecycle
from pet_positive_skill import (PetPositiveCast, PetPositiveSelfCast, PetPositiveOtherCast,
                                profile, self_profile, other_profile, caster_variant)
from pet_summon_session import strict_equal
from pet_target_session import _cell
from pet_target_skill import _integer, _SAFE_INTEGER
from skill_cast import skill_alarm
from skill_effects import skill_effects, reduce_skill_effects, SelfSkillEffects

SEND_TIMEOUT = REPLY_TIMEOUT = 3


def _cast_type(target):
    # Constructors strictly validate the selected shape before any reservation.
    if type(target) is dict and set(target) == {
            'kind', 'id', 'entry_generation', 'generation', 'resource', 'level'}:
        return PetPositiveOtherCast
    return (PetPositiveSelfCast if type(target) is dict
            and type(target.get('kind')) is int and 0 <= target['kind'] <= 2
            else PetPositiveCast)


class PetPositiveSession:
    def init_pet_positive(self):
        self._pet_positive_pending = None
        self._pet_positive_requests = {}
        self._pet_positive_guard_owner = None
        self._pet_positive_last = None
        self._pet_positive_state_last = None

    def _pet_positive_profile(self, caster):
        """Host overrides ONLY after independent current fixed-row verification."""
        return None

    def _pet_positive_verified_profile(self, caster):
        expected = profile(caster)
        if expected is None or not strict_equal(self._pet_positive_profile(caster), expected):
            raise ValueError('当前宠物正向技能配置尚未核定')
        return expected

    def _pet_positive_pet(self, caster):
        # PetTargetSession._pet_target_pet deliberately accepts only negative
        # profiles. Keep this fixed positive validation local, not generic.
        self._pet_positive_verified_profile(caster)
        if not self._pet_target_complete():
            raise ValueError('请等待当前出战宠物完整同步')
        if self._pet_target_cd_key(caster) in self._pet_target_attack_history:
            raise ValueError('该宠物参加过普通战斗，请重新同步后再手动施放')
        key = f"0:{caster['slot']}"
        record = self.owner_pets.snapshot()['records'].get(key)
        row = self.world.get('pets', {}).get(key)
        if record is None or type(row) is not dict:
            raise ValueError('出战宠物已移除')
        projection, generation = record['projection'], record['generation']
        view = projection['view']
        stats = view.get('stats')
        if (not _integer(generation, 1, _SAFE_INTEGER)
                or not strict_equal(generation, caster['generation'])
                or not strict_equal(row.get('generation'), generation)
                or any(not strict_equal(row.get(k), v) for k, v in view.items())
                or projection['stats_current'] is not True or row.get('stats_current') is not True
                or not strict_equal(view.get('storage'), 0)
                or not strict_equal(view.get('slot'), caster['slot'])
                or not strict_equal(view.get('resource'), 278)
                or not strict_equal(view.get('level'), 35)
                or not strict_equal(view.get('variant'), caster_variant(caster))
                or type(stats) is not list or len(stats) != 14
                or any(not _integer(v, 0, 65535) for v in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or not strict_equal(view.get('hp'), stats[10])
                or not strict_equal(view.get('max_hp'), stats[12])
                or view.get('status') == 1):
            raise ValueError('宠物身份、等级或完整属性已变化')
        return view

    def _pet_positive_effects(self):
        state = self._skill_effect_state
        context = self._skill_effect_context
        p = self.world['player']
        rows = p.get('effects')
        valid_rows = (type(rows) is list and all(type(row) is dict
            and set(row) == {'kind', 'slot'}
            and all(_integer(row[k], 0, 255) for k in row) for row in rows))
        slots = {row['slot']: row['kind'] for row in rows} if valid_rows else {}
        if (context is None or context[0] != self.epoch or context[1] is not self.client
                or context[2] is not self.world or context[3] is not self.client.zone
                or not isinstance(state, SelfSkillEffects) or not state.complete
                or state.epoch != self.epoch or state.entity != p.get('entity_id')
                or not strict_equal(state.public(), self.world.get('skill_effects'))
                or not valid_rows or not strict_equal(
                    [dict(skill=slots[slot], effect=slot) for slot in sorted(slots)],
                    state.public()['effects'])):
            raise ValueError('请等待当前主人持续效果完整同步')
        return state

    def _pet_positive_other_target(self, caster, slot):
        """Current target identity from its own accepted lifecycle, no skill gate."""
        if not _integer(slot, 0, 2) or slot == caster['slot'] or not self._pet_target_complete():
            raise ValueError('请选择另一只当前出战宠物')
        key = f'0:{slot}'
        record = self.owner_pets.snapshot()['records'].get(key)
        row = self.world.get('pets', {}).get(key)
        if record is None or type(row) is not dict:
            raise ValueError('目标出战宠物已移除')
        projection, generation = record['projection'], record['generation']
        view = projection['view']
        stats = view.get('stats')
        if (not _integer(generation, 1, _SAFE_INTEGER)
                or not strict_equal(row.get('generation'), generation)
                or any(not strict_equal(row.get(k), v) for k, v in view.items())
                or projection['stats_current'] is not True or row.get('stats_current') is not True
                or not strict_equal(view.get('storage'), 0)
                or not strict_equal(view.get('slot'), slot)
                or not _integer(view.get('resource'), 0, 65535)
                or not _integer(view.get('level'), 1, 65535)
                or not strict_equal(view.get('variant'), 0)
                or type(stats) is not list or len(stats) != 14
                or any(not _integer(v, 0, 65535) for v in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or not strict_equal(view.get('hp'), stats[10])
                or not strict_equal(view.get('max_hp'), stats[12]) or view.get('status') == 1
                or self._pet_target_cd_key(dict(slot=slot, generation=generation))
                   in self._pet_target_attack_history):
            raise ValueError('目标宠物身份或完整存活属性已变化')
        owner = self.world['player'].get('entity_id')
        if not _integer(owner, 0, 1023) or not _integer(self.entry_generation, 1, _SAFE_INTEGER):
            raise ValueError('当前主人或入图身份尚未同步')
        return dict(kind=slot, id=owner, entry_generation=self.entry_generation,
                    generation=generation, resource=view['resource'], level=view['level'])

    def _pet_positive_selection(self, obj, *, written=False):
        pet = self._pet_positive_pet(obj['caster'])
        selected = self._pet_positive_verified_profile(obj['caster'])
        p, target = self.world['player'], obj['target']
        cast_type = _cast_type(target)
        is_self = cast_type is PetPositiveSelfCast
        is_other = cast_type is PetPositiveOtherCast
        expected_target = dict(kind=3, id=p.get('entity_id'), entry_generation=self.entry_generation)
        if is_self:
            expected_target.update(kind=obj['caster']['slot'], generation=obj['caster']['generation'])
            selected = self_profile(obj['caster'])
        elif is_other:
            expected_target = self._pet_positive_other_target(obj['caster'], target['kind'])
            selected = other_profile(obj['caster'])
        stats = p.get('stats')
        if (type(stats) is not list or len(stats) != 14
                or any(not _integer(v, 0, 65535) for v in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or not strict_equal(p.get('hp'), stats[10])
                or not strict_equal(p.get('max_hp'), stats[12]) or p.get('status') == 1
                or type(p.get('name')) is not str or not p['name']
                or not _integer(p.get('entity_id'), 0, 1023)
                or not strict_equal(target, expected_target)
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or self.pending is not None or self.world['combat']['target']):
            raise ValueError('请等待当前主人存活且停止战斗与移动')
        effects = None
        if not is_self and not is_other:
            effects = self._pet_positive_effects()
            occupant = dict(effects.active).get(5)
            if not written and occupant is not None:
                raise ValueError('当前主人效果槽5已占用')
            if written and occupant not in (None, 18):
                raise ValueError('主人效果槽5归属已变化')
        if not written and pet['stats'][11] < selected['mp_cost']:
            raise ValueError('当前宠物MP不足16')
        positions = []
        actors = [(0, 0), (obj['caster']['slot'] + 1, obj['caster']['generation'])]
        if is_other:
            actors.append((target['kind'] + 1, target['generation']))
        for slot, generation in actors:
            actor = self.latest.get(slot, {})
            if (not strict_equal(actor.get('generation'), generation)
                    or actor.get('position_valid') is not True or not _cell(actor.get('cell'))
                    or (is_self or is_other) and actor.get('position_requires_resync') is True
                    or not strict_equal(actor['cell'], actor.get('target'))):
                raise ValueError('请等待主人与施法宠物的权威静止位置')
            positions.append(deepcopy(actor['cell']))
        if is_other and max(abs(a - b) for a, b in zip(positions[1], positions[2])) > selected['max_distance']:
            raise ValueError('目标宠物超出施法宠物技能距离')
        if not is_self and not is_other and max(abs(a - b) for a, b in zip(*positions)) > selected['max_distance']:
            raise ValueError('主人超出宠物技能距离')
        if not written and now() < self._pet_target_cooldowns.get(self._pet_target_cd_key(obj['caster']), 0):
            raise ValueError('请等待本次宠物施放冷却结束')
        frozen = dict(character=p['name'], entity=p['entity_id'], positions=positions,
            skills=deepcopy(self.world.get('skills')), caster=deepcopy(obj['caster']),
            target=deepcopy(target), profile=selected, max_mp=pet['stats'][13])
        return frozen, pet['stats'][11], effects

    def pet_positive_capability_view(self):
        casters, self_casters, other_pet_casters = [], [], []
        if self._pet_target_complete():
            for slot in range(3):
                row = self.world.get('pets', {}).get(f'0:{slot}', {})
                caster = {k: row.get(k) for k in ('slot', 'generation', 'resource', 'level')}
                try:
                    self._pet_positive_pet(caster)
                except ValueError:
                    continue
                cooldown = self._pet_target_cooldowns.get(self._pet_target_cd_key(caster), 0)
                self_casters.append(dict(caster=caster, profile=self_profile(caster), cooldown_until=cooldown))
                targets = []
                for target_slot in range(3):
                    try:
                        targets.append(self._pet_positive_other_target(caster, target_slot))
                    except ValueError:
                        continue
                if targets:
                    other_pet_casters.append(dict(caster=caster, profile=other_profile(caster),
                                                  cooldown_until=cooldown, targets=targets))
                try:
                    # Owner effects are not evidence about the pet's effect slot.
                    self._pet_positive_effects()
                except ValueError:
                    continue
                casters.append(dict(caster=caster, profile=profile(caster), cooldown_until=cooldown))
        return deepcopy({'casters': casters, 'self_casters': self_casters,
                         'other_pet_casters': other_pet_casters})

    def _pet_positive_view(self, operation):
        result = dict(operation['pure'].public(), epoch=operation['context'][0],
            started_ms=operation['started_ms'], write_started_ms=operation['write_started_ms'],
            cooldown_until=operation['cooldown_until'])
        if operation['prior_session'] or not self._pet_target_current(operation['context']):
            result['prior_session'] = True
        return result

    def pet_positive_operation_view(self):
        operation = self._pet_positive_pending
        if operation is None or operation['character'] != self._pet_target_character():
            return None
        return self._pet_positive_view(operation)

    def _publish_pet_positive(self):
        operation = self.pet_positive_operation_view()
        if operation != self._pet_positive_last:
            self._pet_positive_last = deepcopy(operation)
            self.emit('pet_positive_operation', operation=deepcopy(operation))
        state = dict(capabilities=self.pet_positive_capability_view(), operation=operation)
        if state != self._pet_positive_state_last:
            self._pet_positive_state_last = deepcopy(state)
            self.emit('pet_positive_state', **deepcopy(state))

    def _pet_positive_active(self):
        operation = self._pet_positive_pending
        return operation if operation is not None and operation['pure'].public()['status'] == 'pending' else None

    def check_pet_positive_idle(self):
        operation = self._pet_positive_pending
        if (operation is not None and operation is not self._pet_positive_guard_owner
                and (self._pet_positive_active() is not None or operation['uncertain'])):
            raise ValueError('请等待宠物正向技能结果与完整状态同步，不要重复提交')

    def _pet_positive_other_idle(self, operation=None):
        self._pet_positive_guard_owner = operation
        try:
            self.check_pet_positive_idle()
            self._pet_target_other_idle()
        finally:
            self._pet_positive_guard_owner = None

    def _pet_positive_finish(self, operation):
        if operation is not self._pet_positive_active():
            return False
        operation['pure'].finish()
        operation['uncertain'] = True
        self._publish_pet_positive()
        return True

    def _pet_positive_recover(self, operation):
        if (operation is not self._pet_positive_pending or not operation['uncertain']
                or operation['recovery_started'] or not self._pet_target_current(operation['context'])):
            return
        operation['recovery_started'] = True
        client, zone = operation['context'][1], operation['context'][3]
        self.set_phase('reconnecting', reason='Pet positive skill requires authoritative resync')
        if self.client is client and getattr(client, 'zone', None) is zone and zone is not None:
            zone.writer.transport.abort()

    def _pet_positive_outcome(self, operation):
        operation['uncertain'] = operation['pure'].public()['status'] == 'unconfirmed'
        self._publish_pet_positive()
        if operation['uncertain']:
            self._pet_positive_recover(operation)

    def pet_positive_phase(self, phase):
        if phase != 'online' and self._pet_positive_pending is not None:
            self._pet_positive_pending['prior_session'] = True
            self._pet_positive_finish(self._pet_positive_pending)
            self._publish_pet_positive()

    def pet_positive_entry(self):
        # The host's pet_target_entry owns the shared CD/attack-history reset.
        if self._pet_positive_pending is not None:
            self._pet_positive_pending['prior_session'] = True
            self._pet_positive_finish(self._pet_positive_pending)
        self._publish_pet_positive()

    def pet_positive_ready(self):
        operation = self._pet_positive_pending
        if (self._pet_target_complete() and operation is not None and operation['prior_session']
                and not self._pet_target_current(operation['context'])):
            operation['uncertain'] = False
        self._publish_pet_positive()

    def check_pet_positive_continuity(self):
        operation = self._pet_positive_active()
        if operation is None:
            return
        valid = (not operation['prior_session'] and self._pet_target_current(operation['context'])
                 and self.owner_pet_context is operation['owner_context'])
        if valid:
            try:
                current, _, _ = self._pet_positive_selection(operation['intent'], written=operation['write_started'])
                valid = strict_equal(current, operation['frozen'])
            except ValueError:
                valid = False
        if not valid and self._pet_positive_finish(operation):
            self._pet_positive_recover(operation)

    def pet_positive_combat(self, source=None):
        # Host also invokes pet_target_combat(source), which records the shared
        # own-pet attack history. Any combat loses a pending attribution window.
        operation = self._pet_positive_active()
        if operation is not None and self._pet_positive_finish(operation):
            self._pet_positive_recover(operation)

    def _pet_positive_observing(self):
        self.check_pet_positive_continuity()
        operation = self._pet_positive_active()
        return (operation if operation is not None and operation['write_started']
                and self.skill_rx_seq > operation['observed_seq'] else None)

    def observe_pet_positive_alarm(self, body):
        operation = self._pet_positive_observing()
        if operation is not None:
            try:
                operation['pure'].observe_alarm(skill_alarm(body), self.skill_rx_seq)
                operation['observed_seq'] = self.skill_rx_seq
            except ValueError:
                self._pet_positive_finish(operation)
            self._pet_positive_outcome(operation)

    def observe_pet_positive_owner(self, body, before, after):
        operation = self._pet_positive_observing()
        if operation is not None and isinstance(body, (bytes, bytearray)) and body and body[0] in (0xbc, 0xbd):
            try:
                if (not isinstance(before, PetLifecycle) or not isinstance(after, PetLifecycle)
                        or not strict_equal(after.snapshot(), self.owner_pets.snapshot())
                        or after.snapshot()['last_sequence'] != self.skill_rx_seq):
                    raise ValueError('Missing accepted pet reduction')
                parsed = parse_pet_control(body)
                candidate = copy(before)
                candidate.apply(body, self.epoch, self.skill_rx_seq)
                if not strict_equal(candidate.snapshot(), after.snapshot()):
                    raise ValueError('Packet does not match accepted pet reduction')
                slot = parsed['active_slot']
                if slot == operation['intent']['caster']['slot']:
                    previous = before.snapshot()['records'].get(f'0:{slot}')
                    if previous is None or previous['generation'] != operation['intent']['caster']['generation']:
                        raise ValueError('Pet generation changed before observation')
                if (isinstance(operation['pure'], PetPositiveOtherCast)
                        and slot == operation['intent']['target']['kind']):
                    previous = before.snapshot()['records'].get(f'0:{slot}')
                    if previous is None or previous['generation'] != operation['intent']['target']['generation']:
                        raise ValueError('Target pet generation changed before observation')
                values = (dict(enumerate(parsed['stats'])) if parsed['opcode'] == 0xbc
                          else {parsed['index']: parsed['value']})
                operation['pure'].observe_stats(slot, values, self.skill_rx_seq)
                operation['observed_seq'] = self.skill_rx_seq
            except ValueError:
                self._pet_positive_finish(operation)
            self._pet_positive_outcome(operation)
        self._publish_pet_positive()

    def _pet_positive_end_notice(self, body):
        # 45 has a slot, not a generation or request ID. Relay an observation
        # only while the same self caster is still present. Never fill a receipt.
        op = self._pet_positive_pending
        if (op is None or op.get('end_notice') or op['prior_session']
                or type(op['pure']) is not PetPositiveSelfCast
                or not self._pet_target_current(op['context'])
                or op['owner_context'] is not self.owner_pet_context
                or not self._pet_target_complete()):
            return
        result = self.pet_positive_operation_view()
        if not result or result['status']!='result_observed':
            return
        caster, target = result['caster'], result['target']
        if (target['id']!=self.world['player'].get('entity_id')
                or target['entry_generation']!=self.entry_generation):
            return
        try:
            event = skill_effects(body)
            if event!=dict(kind=caster['slot'],entity=target['id'],action=1,
                           effects=[dict(skill=18,effect=5)]):
                return
            self._pet_positive_pet(caster)
        except ValueError:
            return
        op['end_notice'] = True
        self.emit('pet_effect_end',entry_generation=self.entry_generation,
                  owner_id=target['id'],slot=caster['slot'],pet_generation=caster['generation'],
                  skill=18,effect=5)

    def observe_pet_positive_effect(self, body):
        """After the normal owner reducer; never mutate or restore effects."""
        self._pet_positive_end_notice(body)
        operation = self._pet_positive_observing()
        if operation is not None:
            try:
                event = skill_effects(body)
                if not isinstance(operation['pure'], PetPositiveSelfCast):
                    expected = reduce_skill_effects(operation['effects'], event, epoch=self.epoch)
                    if not strict_equal(expected.public(), self._pet_positive_effects().public()):
                        raise ValueError('Missing accepted owner effect reduction')
                    operation['effects'] = self._skill_effect_state
                operation['pure'].observe_effect(event, self.skill_rx_seq)
                operation['observed_seq'] = self.skill_rx_seq
            except ValueError:
                self._pet_positive_finish(operation)
            self._pet_positive_outcome(operation)
        self._publish_pet_positive()

    async def _pet_positive_expire(self, operation):
        await asyncio.sleep(REPLY_TIMEOUT)
        if self._pet_positive_finish(operation):
            self._pet_positive_recover(operation)

    async def cast_pet_positive(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'caster', 'target', 'expected'}
                    or not _integer(obj['epoch'], 0, _SAFE_INTEGER)):
                raise ValueError('无效宠物正向技能请求')
            selected = profile(obj['caster'])
            if (selected is None or not strict_equal(obj['expected'],
                    {k: selected[k] for k in ('skill', 'level', 'mp_cost')})):
                raise ValueError('宠物正向技能能力已变化')
            cast_type = _cast_type(obj['target'])
            cast_type(obj['request_id'], obj['caster'], obj['target'], 16, 16, 0)
            if (getattr(self, '_owner_pet_positive_history', None) or {}).get('request_id') == obj['request_id']:
                raise ValueError('历史技能编号不能用于新的发送')
            cached = self._pet_positive_requests.get(obj['request_id'])
            if cached is not None:
                if (not strict_equal(cached['intent'], obj) or cached['prior_session']
                        or not self._pet_target_current(cached['context'])
                        or cached['character'] != self._pet_target_character()):
                    raise ValueError('历史或不同语义操作编号不能重新使用')
                return self._pet_positive_view(cached)
            if (obj['request_id'] in self._pet_target_requests
                    or obj['request_id'] in getattr(self, 'skill_requests', {})):
                raise ValueError('其他技能操作编号不能重新使用')
            if obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化，请重新选择')
            obj = deepcopy(obj)
            frozen, mp, effects = self._pet_positive_selection(obj)
            self._pet_positive_other_idle()
            if len(self._pet_positive_requests) >= 256:
                raise ValueError('操作记录已达上限，请重新建立会话')
            operation = dict(pure=cast_type(obj['request_id'], obj['caster'], obj['target'],
                mp, frozen['max_mp'], self.skill_rx_seq), intent=obj, frozen=frozen,
                character=frozen['character'], context=self._pet_target_context(),
                owner_context=self.owner_pet_context, effects=effects,
                write_started=False, write_started_ms=None, rx_floor=None, observed_seq=None,
                started_ms=now(), cooldown_until=0, prior_session=False, uncertain=False,
                recovery_started=False)
            self._pet_positive_pending = operation
            self._pet_positive_requests[obj['request_id']] = operation
            self._publish_pet_positive()

            def guard():
                if (operation is not self._pet_positive_active() or operation['prior_session']
                        or operation['write_started'] or not self._pet_target_current(operation['context'])
                        or self.owner_pet_context is not operation['owner_context']):
                    return False
                try:
                    current, _, _ = self._pet_positive_selection(obj)
                    if not strict_equal(current, frozen):
                        return False
                    self._pet_positive_other_idle(operation)
                except ValueError:
                    return False
                return True

            def on_write_started():
                if not guard():
                    raise ProtocolError('Pet positive write context changed')
                _, write_mp, write_effects = self._pet_positive_selection(obj)
                operation['pure'] = cast_type(obj['request_id'], obj['caster'], obj['target'],
                    write_mp, frozen['max_mp'], self.skill_rx_seq)
                operation.update(write_started=True, write_started_ms=now(),
                                 rx_floor=self.skill_rx_seq, observed_seq=self.skill_rx_seq, effects=write_effects)
                operation['cooldown_until'] = operation['write_started_ms'] + selected['cooldown_ms']
                self._pet_target_cooldowns[self._pet_target_cd_key(obj['caster'])] = operation['cooldown_until']
                self._publish_pet_positive()

            try:
                client = operation['context'][1]
                args = (obj['target']['id'], obj['caster']['slot'])
                if cast_type is PetPositiveOtherCast:
                    sender = client.send_pet_positive_other
                    args += (obj['target']['kind'],)
                else:
                    sender = (client.send_pet_positive_self if cast_type is PetPositiveSelfCast
                              else client.send_pet_positive)
                await asyncio.wait_for(sender(
                    *args, guard=guard,
                    on_write_started=on_write_started), SEND_TIMEOUT)
            except (Exception, asyncio.CancelledError) as error:
                if self._pet_positive_finish(operation):
                    self._pet_positive_recover(operation)
                if not isinstance(error, (OSError, ProtocolError, TimeoutError)):
                    raise
            if not operation['write_started'] and self._pet_positive_finish(operation):
                self._pet_positive_recover(operation)
            self.check_pet_positive_continuity()
            if operation is self._pet_positive_active():
                self.task(self._pet_positive_expire(operation))
            return self._pet_positive_view(operation)
