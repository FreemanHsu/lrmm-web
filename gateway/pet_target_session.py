"""Bounded manual pet target-family session, independent of the owner's skill cooldown.

The host owns normal login/entry, accepted owner reduction and packet routing.
Initialize once; route 7B/7C through combat() BEFORE ordinary reduction, owner
BC/BD after accepted reduction, and check continuity after packet reduction.
No receipt projects stats; only the normal reducers may change the world.
"""
import asyncio
from copy import copy, deepcopy

from bridge import now
from client import ProtocolError
from pet_control import parse_pet_control
from pet_lifecycle import PetLifecycle
from pet_summon_session import strict_equal
from pet_target_skill import PetTargetCast, profile, caster_variant, _integer, _SAFE_INTEGER
from skill_cast import skill_alarm
from skill_effects import skill_effects
from pet_stun_observations import PetStunObservations

SEND_TIMEOUT = REPLY_TIMEOUT = 3


def _cell(value):
    return (type(value) is list and len(value) == 2
            and all(_integer(v, 0, 255) for v in value))


class PetTargetSession:
    def init_pet_target(self):
        self._pet_stun_observations = {}
        self._pet_target_pending = None
        self._pet_target_requests = {}
        self._pet_target_cooldowns = {}
        self._pet_target_attack_history = set()
        self._pet_target_guard_owner = None
        self._pet_target_last = None
        self._pet_target_state_last = None

    def _pet_target_context(self):
        return (self.epoch, self.client, self.world,
                getattr(self.client, 'zone', None), self.entry_generation)

    def _pet_target_current(self, context):
        return (context is not None and type(self.epoch) is int
                and type(self.entry_generation) is int and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3]
                and self.entry_generation == context[4])

    def _pet_target_character(self):
        return (self.world or {}).get('player', {}).get('name')

    def _pet_target_complete(self):
        w = self.world
        return (self.ready is True and self.loaded is True and self.phase == 'online'
                and type(w) is dict and self.client is not None
                and getattr(self.client, 'zone', None) is not None and 0x68 in self.seen
                and w.get('pets_snapshot_complete') is True
                and w.get('skills_snapshot_complete') is True
                and self._owner_pet_current() and isinstance(self.owner_pets, PetLifecycle))

    def _pet_target_pet(self, caster):
        if profile(caster) is None or not self._pet_target_complete():
            raise ValueError('请等待当前出战宠物完整同步')
        if self._pet_target_cd_key(caster) in self._pet_target_attack_history:
            raise ValueError('该宠物参加过普通战斗，请重新同步后再手动施放')
        key = f"0:{caster['slot']}"
        record = self.owner_pets.snapshot()['records'].get(key)
        row = self.world.get('pets', {}).get(key)
        if record is None or type(row) is not dict:
            raise ValueError('出战宠物已移除')
        projection, generation = record['projection'], record['generation']
        view, stats = projection['view'], projection['view']['stats']
        # The accepted lifecycle and public projection must agree. Origin and
        # projection metadata are not gameplay identity and are never frozen.
        if (not _integer(generation, 1, _SAFE_INTEGER)
                or generation != caster['generation']
                or not strict_equal(row.get('generation'), generation)
                or any(not strict_equal(row.get(k), v) for k, v in view.items())
                or projection['stats_current'] is not True or row.get('stats_current') is not True
                or not strict_equal(view.get('storage'), 0)
                or not strict_equal(view.get('slot'), caster['slot'])
                or not strict_equal(view.get('resource'), caster['resource'])
                or not strict_equal(view.get('level'), caster['level'])
                or not strict_equal(view.get('variant'), caster_variant(caster))
                or type(stats) is not list or len(stats) != 14
                or any(not _integer(v, 0, 65535) for v in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or not strict_equal(view.get('hp'), stats[10])
                or not strict_equal(view.get('max_hp'), stats[12])
                or view.get('status') == 1):
            raise ValueError('宠物身份、等级或完整属性已变化')
        return view

    def _pet_target_cd_key(self, caster):
        return (self.epoch, self.entry_generation, caster['slot'], caster['generation'])

    def pet_target_capability_view(self):
        casters = []
        if self._pet_target_complete():
            for slot in range(3):
                row = self.world.get('pets', {}).get(f'0:{slot}', {})
                caster = {k: row.get(k) for k in ('slot', 'generation', 'resource', 'level')}
                try:
                    self._pet_target_pet(caster)
                except ValueError:
                    continue
                casters.append(dict(caster=caster, profile=profile(caster),
                    cooldown_until=self._pet_target_cooldowns.get(self._pet_target_cd_key(caster), 0)))
        return deepcopy({'casters': casters})

    def _pet_target_view(self, operation):
        result = dict(operation['pure'].public(), epoch=operation['context'][0],
                      started_ms=operation['started_ms'], cooldown_until=operation['cooldown_until'])
        if operation['prior_session'] or not self._pet_target_current(operation['context']):
            result['prior_session'] = True
        return result

    def pet_target_operation_view(self):
        operation = self._pet_target_pending
        if operation is None or operation['character'] != self._pet_target_character():
            return None
        return self._pet_target_view(operation)

    def _publish_pet_target(self):
        operation = self.pet_target_operation_view()
        if operation != self._pet_target_last:
            self._pet_target_last = deepcopy(operation)
            self.emit('pet_target_operation', operation=deepcopy(operation))
        state = dict(capabilities=self.pet_target_capability_view(), operation=operation)
        if state != self._pet_target_state_last:
            self._pet_target_state_last = deepcopy(state)
            self.emit('pet_target_state', **deepcopy(state))

    def _pet_target_active(self):
        operation = self._pet_target_pending
        return operation if operation is not None and operation['pure'].public()['status'] == 'pending' else None

    def check_pet_target_idle(self):
        operation = self._pet_target_pending
        if (operation is not None and operation is not self._pet_target_guard_owner
                and (self._pet_target_active() is not None or operation['uncertain'])):
            raise ValueError('请等待宠物技能结果与完整状态同步，不要重复提交')

    def _pet_target_other_idle(self, operation=None):
        self._pet_target_guard_owner = operation
        try:
            self.check_pet_target_idle()
            self.check_skill_idle()
            self.check_shop_idle()
        finally:
            self._pet_target_guard_owner = None
        if (self.inventory_intent is not None or self.world['pickup_pending']
                or self.pending is not None or self.world['combat']['target']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _pet_target_selection(self, obj, *, written=False):
        pet = self._pet_target_pet(obj['caster'])
        p = self.world['player']
        if (not _integer(p.get('hp'), 1, 65535)
                or not _integer(p.get('max_hp'), p['hp'], 65535)
                or p.get('status') == 1 or type(p.get('name')) is not str or not p['name']
                or not _integer(p.get('entity_id'), 0, 8191)
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or self.pending is not None or self.world['combat']['target']):
            raise ValueError('请等待角色存活且停止战斗与移动')
        selected = profile(obj['caster'])
        if not written and pet['stats'][11] < selected['mp_cost']:
            raise ValueError(f"当前宠物MP不足{selected['mp_cost']}")
        target = obj['target']
        key = f"4:{target['id']}"
        entity = self.world.get('entities', {}).get(key)
        if (type(entity) is not dict or entity.get('key') != key
                or not strict_equal(entity.get('kind'), 4)
                or not strict_equal(entity.get('id'), target['id'])
                or not strict_equal(entity.get('entry_generation'), target['generation'])
                or not strict_equal(entity.get('resource'), target['resource'])
                or not _integer(entity.get('hp'), 0 if written else 1, 65535)
                or not _integer(entity.get('status'), 0, 255)
                or not written and entity['status'] == 1):
            raise ValueError('目标怪物已移除、换代或不可用')
        positions = []
        for slot, generation in ((0, 0), (obj['caster']['slot'] + 1, obj['caster']['generation'])):
            actor = self.latest.get(slot, {})
            if (not strict_equal(actor.get('generation'), generation)
                    or actor.get('position_valid') is not True or not _cell(actor.get('cell'))
                    or not strict_equal(actor['cell'], actor.get('target'))):
                raise ValueError('请等待主人与施法宠物的权威静止位置')
            positions.append(deepcopy(actor['cell']))
        target_cell = (entity.get('cell') if 'target' not in entity and 'deadline' not in entity
                       else entity.get('target'))
        if not _cell(entity.get('cell')) or not strict_equal(entity['cell'], target_cell):
            raise ValueError('请等待目标怪物停止移动')
        positions.append(deepcopy(entity['cell']))
        if max(abs(a-b) for a, b in zip(positions[1], positions[2])) > selected['max_distance']:
            raise ValueError('目标怪物超出宠物技能距离')
        if not written and now() < self._pet_target_cooldowns.get(self._pet_target_cd_key(obj['caster']), 0):
            raise ValueError('请等待本次宠物施放冷却结束')
        return dict(character=p['name'], entity=p['entity_id'], positions=positions,
                    skills=deepcopy(self.world.get('skills')), caster=deepcopy(obj['caster']),
                    target=deepcopy(target)), pet['stats'][11]

    def _pet_target_finish(self, operation):
        if operation is not self._pet_target_active():
            return False
        operation['pure'].finish()
        operation['uncertain'] = True
        self._publish_pet_target()
        return True

    def _pet_target_recover(self, operation):
        if (operation is not self._pet_target_pending or not operation['uncertain']
                or operation['recovery_started'] or not self._pet_target_current(operation['context'])):
            return
        operation['recovery_started'] = True
        client, zone = operation['context'][1], operation['context'][3]
        self.set_phase('reconnecting', reason='Pet skill requires authoritative resync')
        if self.client is client and getattr(client, 'zone', None) is zone and zone is not None:
            zone.writer.transport.abort()

    def _pet_target_outcome(self, operation):
        operation['uncertain'] = operation['pure'].public()['status'] == 'unconfirmed'
        self._publish_pet_target()
        if operation['uncertain']:
            self._pet_target_recover(operation)

    def pet_target_phase(self, phase):
        if phase != 'online':
            self._clear_pet_stun_observations()
        if phase != 'online' and self._pet_target_pending is not None:
            self._pet_target_pending['prior_session'] = True
            self._pet_target_finish(self._pet_target_pending)
            self._publish_pet_target()

    def pet_target_entry(self):
        self._clear_pet_stun_observations()
        if self._pet_target_pending is not None:
            self._pet_target_pending['prior_session'] = True
            self._pet_target_finish(self._pet_target_pending)
        self._pet_target_cooldowns.clear()
        self._pet_target_attack_history.clear()
        self._publish_pet_target()

    def pet_target_ready(self):
        operation = self._pet_target_pending
        if (self._pet_target_complete() and operation is not None and operation['prior_session']
                and not self._pet_target_current(operation['context'])):
            operation['uncertain'] = False
        self._publish_pet_target()

    def check_pet_target_continuity(self):
        self._retain_pet_stun_observations()
        operation = self._pet_target_active()
        if operation is None:
            return
        valid = (not operation['prior_session'] and self._pet_target_current(operation['context'])
                 and self.owner_pet_context is operation['owner_context'])
        if valid:
            try:
                current, _ = self._pet_target_selection(operation['intent'], written=operation['write_started'])
                valid = strict_equal(current, operation['frozen'])
            except ValueError:
                valid = False
        if not valid and self._pet_target_finish(operation):
            self._pet_target_recover(operation)

    def pet_target_attack(self, slot):
        """Host calls after an actual own-pet ordinary-attack write succeeds."""
        if not _integer(slot, 0, 2) or not self._owner_pet_current():
            return
        row = (self.world or {}).get('pets', {}).get(f'0:{slot}', {})
        if _integer(row.get('generation'), 1, _SAFE_INTEGER):
            self._pet_target_attack_history.add(self._pet_target_cd_key(
                {'slot': slot, 'generation': row['generation']}))
        self.check_pet_target_continuity()
        self._publish_pet_target()

    def pet_target_combat(self, source=None):
        # Source comes only from the host's strict attack_event parser. Other
        # players' combat invalidates a pending attribution window, but does
        # not permanently disable an idle pet's manual capability.
        owner = (self.world or {}).get('player', {}).get('entity_id')
        for slot in range(3):
            if source == f'{slot}:{owner}':
                self.pet_target_attack(slot)
                break
        operation = self._pet_target_active()
        if operation is not None and self._pet_target_finish(operation):
            self._pet_target_recover(operation)

    def _pet_target_observing(self):
        self.check_pet_target_continuity()
        operation = self._pet_target_active()
        return (operation if operation is not None and operation['write_started']
                and self.skill_rx_seq > operation['rx_floor'] else None)

    def observe_pet_target_alarm(self, body):
        parsed = skill_alarm(body)
        operation = self._pet_target_observing()
        if operation is not None:
            before = operation['pure'].public()
            operation['pure'].observe_alarm(parsed, self.skill_rx_seq)
            result = operation['pure'].public()
            if (result['skill'] == 15 and not before['result_observed']
                    and result['result_observed'] and result['raw_result'] == 1):
                self._observe_pet_stun_success(operation)
            self._pet_target_outcome(operation)

    def _publish_pet_stun(self, entity, observation):
        entity['pet_skill_observations'] = observation.public()
        self.emit('entity', entity=deepcopy(entity))

    def _clear_pet_stun_observations(self):
        for entity in (self.world or {}).get('entities', {}).values():
            if 'pet_skill_observations' in entity:
                entity.pop('pet_skill_observations')
                self.emit('entity', entity=deepcopy(entity))
        self._pet_stun_observations.clear()

    def _retain_pet_stun_observations(self):
        for key, (context, observation) in list(self._pet_stun_observations.items()):
            entity = (self.world or {}).get('entities', {}).get(key)
            target = {k: (entity or {}).get(k) for k in ('key', 'resource', 'entry_generation')}
            if (self.phase != 'online' or not self._pet_target_current(context)
                    or not strict_equal(target, observation.public()['target'])):
                self._pet_stun_observations.pop(key)
                if entity is not None and 'pet_skill_observations' in entity:
                    entity.pop('pet_skill_observations')
                    self.emit('entity', entity=deepcopy(entity))
            elif entity.get('status') == 1 or entity.get('hp') == 0:
                before = observation.public()
                observation.invalidate()
                if observation.public() != before:
                    self._publish_pet_stun(entity, observation)

    def _observe_pet_stun_success(self, operation):
        # Called only for the first matched, post-write success99. MP and
        # duplicate alarms cannot start or restart this partial observation.
        target = operation['intent']['target']
        key = f"4:{target['id']}"
        entity = self.world['entities'][key]
        if entity.get('status') == 1 or entity.get('hp') == 0:
            return
        row = self._pet_stun_observations.get(key)
        if row is None:
            observation = PetStunObservations(self.epoch,
                {k: entity[k] for k in ('key', 'resource', 'entry_generation')})
            self._pet_stun_observations[key] = (operation['context'], observation)
        else:
            observation = row[1]
        observation.observe_success(self.skill_rx_seq)
        self._publish_pet_stun(entity, observation)

    def observe_pet_target_effect(self, body):
        """Host routes current 45; it never contributes to the request's ACK."""
        event = skill_effects(body)
        self._retain_pet_stun_observations()
        key = f"4:{event['entity']}"
        row = self._pet_stun_observations.get(key) if event['kind'] == 4 else None
        if row is None:
            return
        observation = row[1]
        entity = self.world['entities'][key]
        observation.observe_end(event, self.skill_rx_seq)
        if entity.get('status') == 1 or entity.get('hp') == 0:
            observation.invalidate()
        self._publish_pet_stun(entity, observation)

    def observe_pet_target_owner(self, body, before, after):
        operation = self._pet_target_observing()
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
                values = (dict(enumerate(parsed['stats'])) if parsed['opcode'] == 0xbc
                          else {parsed['index']: parsed['value']})
                operation['pure'].observe_stats(slot, values, self.skill_rx_seq)
            except ValueError:
                self._pet_target_finish(operation)
            self._pet_target_outcome(operation)
        self._publish_pet_target()

    async def _pet_target_expire(self, operation):
        await asyncio.sleep(REPLY_TIMEOUT)
        if self._pet_target_finish(operation):
            self._pet_target_recover(operation)

    async def cast_pet_target(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'caster', 'target', 'expected'}
                    or not _integer(obj['epoch'], 0, _SAFE_INTEGER)):
                raise ValueError('无效宠物技能请求')
            selected = profile(obj['caster'])
            if (selected is None or not strict_equal(obj['expected'],
                    {k: selected[k] for k in ('skill', 'level', 'mp_cost')})):
                raise ValueError('宠物技能能力已变化')
            # Pure validation enforces the complete bounded public identity and ID.
            PetTargetCast(obj['request_id'], obj['caster'], obj['target'], selected['mp_cost'], 0)
            if (obj['request_id'] in getattr(self, 'skill_requests', {})
                    or obj['request_id'] in getattr(self, '_pet_positive_requests', {})):
                raise ValueError('其他技能操作编号不能重新使用')
            if (getattr(self, '_owner_pet_positive_history', None) or {}).get('request_id') == obj['request_id']:
                raise ValueError('历史技能编号不能用于新的发送')
            cached = self._pet_target_requests.get(obj['request_id'])
            if cached is not None:
                if (not strict_equal(cached['intent'], obj) or cached['prior_session']
                        or not self._pet_target_current(cached['context'])
                        or cached['character'] != self._pet_target_character()):
                    raise ValueError('历史或不同语义操作编号不能重新使用')
                return self._pet_target_view(cached)
            if obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化，请重新选择')
            obj = deepcopy(obj)
            frozen, mp = self._pet_target_selection(obj)
            self._pet_target_other_idle()
            if len(self._pet_target_requests) >= 256:
                raise ValueError('操作记录已达上限，请重新建立会话')
            operation = dict(pure=PetTargetCast(obj['request_id'], obj['caster'], obj['target'], mp, self.skill_rx_seq),
                intent=obj, frozen=frozen, character=frozen['character'], context=self._pet_target_context(),
                owner_context=self.owner_pet_context, write_started=False, rx_floor=None,
                started_ms=now(), cooldown_until=0, prior_session=False, uncertain=False, recovery_started=False)
            self._pet_target_pending = operation
            self._pet_target_requests[obj['request_id']] = operation
            self._publish_pet_target()

            def guard():
                if (operation is not self._pet_target_active() or operation['prior_session']
                        or not self._pet_target_current(operation['context'])
                        or self.owner_pet_context is not operation['owner_context']):
                    return False
                try:
                    current, write_mp = self._pet_target_selection(obj)
                    if not strict_equal(current, frozen):
                        return False
                    self._pet_target_other_idle(operation)
                except ValueError:
                    return False
                operation['pure'] = PetTargetCast(obj['request_id'], obj['caster'], obj['target'], write_mp, self.skill_rx_seq)
                operation.update(write_started=True, rx_floor=self.skill_rx_seq,
                                 started_ms=now())
                operation['cooldown_until'] = operation['started_ms'] + selected['cooldown_ms']
                self._pet_target_cooldowns[self._pet_target_cd_key(obj['caster'])] = operation['cooldown_until']
                self._publish_pet_target()
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_pet_target_guarded(
                    obj['caster']['slot'], obj['target']['id'], guard, skill=selected['skill']), SEND_TIMEOUT)
            except (Exception, asyncio.CancelledError) as error:
                if self._pet_target_finish(operation):
                    self._pet_target_recover(operation)
                if not isinstance(error, (OSError, ProtocolError, TimeoutError)):
                    raise
            self.check_pet_target_continuity()
            if operation is self._pet_target_active():
                self.task(self._pet_target_expire(operation))
            return self._pet_target_view(operation)
