"""Fixed owner25: shared cast reservation and independent target45 evidence.

Call observe_owner_cleanse_effect(raw45) after the authoritative reducer and
check_owner_cleanse_continuity after every packet. No local HP/MP/effect writes.
"""
import asyncio
from copy import copy, deepcopy
import re
from client import ProtocolError
from owner_cleanse_codec import owner_cleanse_alarm
from owner_cleanse_intent import OwnerCleanse
from owner_cleanse_profiles import profile as family_profile, validated_profile
from owner_snatcher_session import OwnerSnatcherSession
from pet_summon_session import SAFE_INTEGER, strict_equal
from pet_control import parse_pet_control
from pet_lifecycle import PetLifecycle
from skill_cast import skill_alarm
from skill_effects import skill_effects

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class OwnerCleanseSession(OwnerSnatcherSession):
    def init_skill_session(self):
        super().init_skill_session()
        self._owner_cleanse_operation = None
        self._owner_cleanse_observation = None
        self._owner_cleanse_requests = {}
        self._owner_cleanse_history = None
        self._owner_cleanse_history_character = None
        self._owner_cleanse_uncertain = False

    def _owner_cleanse_profile(self):
        """Internal current-configuration provider; disabled by default."""
        return None

    def owner_cleanse_capability_view(self):
        try:
            value = validated_profile(self._owner_cleanse_profile())
        except ValueError:
            return None
        world = self.world or {}
        rows = world.get('skills')
        if world.get('skills_snapshot_complete') is not True or type(rows) is not list:
            return None
        learned = [r for r in rows if type(r) is dict
                   and type(r.get('skill')) is int and r['skill'] == 25]
        if len(learned) != 1 or not strict_equal(learned[0].get('level'), value['level']):
            return None
        return value

    def invalidate_skill(self):
        self._owner_cleanse_observation = None
        super().invalidate_skill()

    def reset_skill_entry(self):
        super().reset_skill_entry()
        self._owner_cleanse_observation = None
        self._owner_cleanse_requests = {}
        self._owner_cleanse_uncertain = False
        previous = self.world.get('skill_operation')
        if (previous and previous.get('kind') == 'owner_cleanse'
                and self._evasion_character() != self._owner_cleanse_history_character):
            self.world['skill_operation'] = None

    def check_skill_idle(self):
        if self._owner_cleanse_uncertain:
            raise ValueError('请等待解毒术结果重新同步；不要重复提交')
        super().check_skill_idle()

    def _owner_cleanse_reused_id(self, obj):
        if type(obj) is dict and type(obj.get('request_id')) is str:
            rid = obj['request_id']
            cached = self.skill_requests.get(rid)
            if (cached and cached.get('kind') == 'owner_cleanse'
                    or self._owner_cleanse_history and self._owner_cleanse_history['request_id'] == rid):
                raise ValueError('技能编号已用于不同确认或历史操作')

    def _owner_snatcher_reused_id(self, obj):
        # Lower and upper owner families all call this shared MRO hook.
        self._owner_cleanse_reused_id(obj)
        return super()._owner_snatcher_reused_id(obj)

    async def cast_owner_snatcher(self, obj):
        self._owner_cleanse_reused_id(obj)
        return await super().cast_owner_snatcher(obj)

    def _owner_cleanse_active(self):
        op = self._owner_cleanse_operation
        return op if op is not None and self.skill_intent is op['pure'] else None

    def _owner_cleanse_owned(self, op):
        return (self.skill_is_current(op['context'])
                and self._evasion_character() == op['character'])

    def _owner_cleanse_target(self, target, snapshot):
        if not strict_equal(target['id'], self.world['player'].get('entity_id')):
            raise ValueError('解毒目标主人身份已变化')
        if target['kind'] == 3:
            return
        record = snapshot['records'].get(f"0:{target['kind']}")
        if record is None or not strict_equal(record['generation'], target['generation']):
            raise ValueError('目标宠物已移除或换代')
        projection = record['projection']
        view = projection['view']
        stats = view.get('stats')
        if (projection['stats_current'] is not True
                or not strict_equal(view.get('resource'), target['resource'])
                or view.get('storage') != 0 or view.get('slot') != target['kind']
                or type(view.get('variant')) is not int or view['variant'] == 1
                or type(stats) is not list or len(stats) != 14
                or any(type(v) is not int or not 0 <= v <= 65535 for v in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or view.get('status') == 1 or view.get('hp') != stats[10]
                or view.get('max_hp') != stats[12]):
            raise ValueError('目标宠物生命、种类或完整属性不可用')

    def _owner_cleanse_snapshot(self, target):
        current = self._evasion_snapshot()
        current['profile'] = self.owner_cleanse_capability_view()
        if current['profile'] is None:
            raise ValueError('当前解毒术配置或唯一已学等级尚未核验')
        self._owner_cleanse_target(target, current['snapshot'])
        return current

    def _owner_cleanse_selection(self, obj, frozen=None):
        target, expected = obj['target'], obj['expected']
        current = self._owner_cleanse_snapshot(target)
        if (current['role']['stats'][11] != expected['mp']
                or current['profile']['level'] != expected['level']):
            raise ValueError('解毒术等级或主人MP已变化')
        if target['kind'] == 3:
            if any(r['effect'] == 10 for r in current['effects']['effects']):
                raise ValueError('本人效果10已占用，请等待权威结束')
            if self.motion_proof is not True or self.motion_attack_tainted is not False:
                raise ValueError('请重新同步主人权威位置')
            actor = self.latest.get(0)
            if (type(actor) is not dict or actor.get('position_valid') is not True
                    or not strict_equal(actor.get('generation'), 0)
                    or type(actor.get('cell')) is not list or len(actor['cell']) != 2
                    or any(type(v) is not int or not 0 <= v <= 255 for v in actor['cell'])
                    or not strict_equal(actor['cell'], actor.get('target'))):
                raise ValueError('请等待主人权威静止位置')
            current['positions'] = [deepcopy(actor['cell'])]
        else:
            current['positions'] = self._pet_heal_positions(
                dict(slot=target['kind'], generation=target['generation']))
        from bridge import now
        if now() < self.skill_cooldown_until:
            raise ValueError('技能共享冷却尚未结束')
        if frozen is not None and not strict_equal(current, frozen):
            raise ValueError('角色、目标、位置、技能或资产已变化')
        return current

    def _owner_cleanse_current(self, op, pets=None):
        if not (self._owner_cleanse_owned(op) and self.entry_generation == op['generation']
                and self.owner_pet_context is op['owner_context'] and self._owner_pet_current()):
            return False
        try:
            current = self._owner_cleanse_snapshot(op['intent']['target'])
        except ValueError:
            return False
        # Complete barriers and asset continuity remain mandatory. Authoritative
        # owner HP/MP/effects may evolve; no synthetic writes are performed here.
        expected = deepcopy(op['frozen'])
        expected.pop('positions')
        expected['snapshot'] = op['pets'] if pets is None else pets
        role = expected['role']
        role['stats'][10:12] = current['role']['stats'][10:12]
        role['hp'] = current['role']['hp']
        role['effects'] = deepcopy(current['role']['effects'])
        expected['effects'] = deepcopy(current['effects'])
        return strict_equal(current, expected)

    def _publish_owner_cleanse(self, op):
        result = dict(op['pure'].public(), epoch=op['context'][0], started_ms=op['started_ms'])
        op['result'] = result
        op['requests'][result['request_id']] = deepcopy(result)
        if self._owner_cleanse_owned(op):
            self.world['skill_operation'] = deepcopy(result)
            self.emit('skill_operation', operation=deepcopy(result))

    def _remember_owner_cleanse(self, op):
        self.last_skill_operation = deepcopy(op['result'])
        self._owner_cleanse_history = deepcopy(op['result'])
        self._owner_cleanse_history_character = op['character']

    def finish_skill(self, outcome):
        op = self._owner_cleanse_active()
        if op is None:
            return super().finish_skill(outcome)
        if outcome in ('unconfirmed', 'conflict'):
            op['pure'].finish(outcome)
        self._publish_owner_cleanse(op)
        self._remember_owner_cleanse(op)
        self._owner_cleanse_uncertain = op['result']['status'] in ('unconfirmed', 'conflict')
        self._owner_cleanse_observation = op if op['result']['status'] == 'confirmed' else None
        self.skill_intent = self.skill_context = None
        self._owner_cleanse_operation = None

    def _recover_owner_cleanse(self, op):
        if not self._owner_cleanse_owned(op) or self.entry_generation != op['generation']:
            return
        self.set_phase('reconnecting', reason='Owner cleanse requires authoritative resync')
        if self._owner_cleanse_owned(op) and op['context'][3] is not None:
            op['context'][3].writer.transport.abort()

    def _owner_cleanse_outcome(self, op, outcome):
        if outcome:
            self.finish_skill(outcome)
            if outcome in ('unconfirmed', 'conflict'):
                self._recover_owner_cleanse(op)
        else:
            self._publish_owner_cleanse(op)

    async def cast_owner_cleanse(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'expected', 'target'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['expected']) is not dict or set(obj['expected']) != {'skill', 'level', 'mp'}
                    or any(type(v) is not int for v in obj['expected'].values())
                    or obj['expected']['skill'] != 25 or family_profile(obj['expected']['level']) is None):
                raise ValueError('无效或过期的解毒术确认字段')
            obj = deepcopy(obj)
            selected_profile = family_profile(obj['expected']['level'])
            OwnerCleanse(obj['request_id'], obj['target'], obj['expected']['mp'],
                         self.skill_rx_seq, profile=selected_profile)
            cached = self.skill_requests.get(obj['request_id'])
            if cached is not None:
                original = self._owner_cleanse_requests.get(obj['request_id'])
                if (cached.get('kind') != 'owner_cleanse' or original is None
                        or not strict_equal(original['intent'], obj)
                        or original['character'] != self._evasion_character()):
                    raise ValueError('技能编号已用于不同确认')
                return deepcopy(cached)
            for name in ('_owner_pet_positive_history', '_owner_cleanse_history', '_owner_snatcher_history', '_pet_heal_history',
                         '_evasion_history', '_fireball_history', '_monster_stun_history',
                         '_area_stun_history', '_area_heal_history', '_area_damage_history',
                         'last_skill_operation'):
                history = getattr(self, name, None)
                if history and history['request_id'] == obj['request_id']:
                    raise ValueError('历史技能编号不能用于新的发送')
            if len(self.skill_requests) >= 256:
                raise ValueError('本次会话技能请求已达上限，请重新登录')
            self.check_skill_idle()
            frozen = self._owner_cleanse_selection(obj)
            selected_profile = frozen['profile']
            is_self = obj['target']['kind'] == 3
            expected_effects = ([r for r in frozen['effects']['effects'] if r['effect'] in (8, 15)]
                                if is_self else [])
            def make_intent():
                return OwnerCleanse(obj['request_id'], obj['target'], obj['expected']['mp'],
                    self.skill_rx_seq, profile=selected_profile, expected_effects=expected_effects,
                    effects_complete=is_self)
            from bridge import now
            pure = make_intent()
            context = (self.epoch, self.client, self.world, self.client.zone)
            op = dict(pure=pure, intent=obj, context=context, generation=self.entry_generation,
                      owner_context=self.owner_pet_context, character=self._evasion_character(),
                      frozen=frozen, pets=deepcopy(frozen['snapshot']),
                      sequence=self.skill_rx_seq, write_started=False, write_started_ms=None,
                      started_ms=now(), requests=self.skill_requests, result=None)
            self._owner_cleanse_observation = None
            self._owner_cleanse_operation = op
            self.skill_intent, self.skill_context, self.skill_started_ms = pure, context, op['started_ms']
            self._owner_cleanse_requests[obj['request_id']] = dict(intent=obj, character=op['character'])
            self._publish_owner_cleanse(op)
            def guard():
                if self._owner_cleanse_active() is not op or not self._owner_cleanse_current(op):
                    return False
                try:
                    self._owner_cleanse_selection(obj, frozen)
                    replacement = make_intent()
                except ValueError:
                    return False
                op['pure'] = self.skill_intent = replacement
                # Public receipt identity is already emitted at reservation.
                # Keep it immutable across lock wait and use the actual write
                # clock independently for cooldown and reply timing.
                op['write_started_ms'] = self.skill_started_ms = now()
                op['sequence'] = self.skill_rx_seq
                op['write_started'] = True
                self._publish_owner_cleanse(op)
                return True
            try:
                await asyncio.wait_for(context[1].send_owner_cleanse_guarded(
                    obj['target']['id'], obj['target']['kind'], guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if self._owner_cleanse_active() is op:
                    self._owner_cleanse_outcome(op, 'unconfirmed')
                if isinstance(error, asyncio.CancelledError):
                    raise
            if self._owner_cleanse_active() is op and not self._owner_cleanse_current(op):
                self._owner_cleanse_outcome(op, 'unconfirmed')
            if self._owner_cleanse_active() is op:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if self._owner_cleanse_active() is op:
                        self._owner_cleanse_outcome(op, 'unconfirmed')
                self.task(expire())
            return deepcopy(op['result'])

    def _owner_cleanse_observation_matches(self, op):
        receipt = (self.world or {}).get('skill_operation')
        return (self.skill_intent is None and type(receipt) is dict
                and receipt.get('kind') == 'owner_cleanse' and not receipt.get('prior_session')
                and receipt.get('request_id') == op['intent']['request_id']
                and strict_equal(receipt.get('target'), op['intent']['target'])
                and strict_equal(receipt.get('epoch'), op['context'][0]))

    def _owner_cleanse_observing(self):
        op = self._owner_cleanse_active()
        if op is None:
            op = self._owner_cleanse_observation
            if op is None:
                return None
            if (not self._owner_cleanse_observation_matches(op)
                    or not self._owner_cleanse_current(op)):
                self._owner_cleanse_observation = None
                return None
        elif not self._owner_cleanse_current(op):
            self._owner_cleanse_outcome(op, 'unconfirmed')
            return None
        if not op['write_started'] or self.skill_rx_seq <= op['sequence']:
            return None
        return op

    def observe_pet_heal_owner(self, body, before, after):
        """Reuse the existing post-reducer hook, without borrowing skill6 rules.

        Only a fully reproduced current BC/BD may advance the pet preimage.
        Pet HP/MP are continuity observations, never owner-MP cast evidence.
        Origin67, identities, equipment and all non-vital fields stay exact.
        """
        super().observe_pet_heal_owner(body, before, after)
        active = self._owner_cleanse_active()
        op = active or self._owner_cleanse_observation
        if op is None:
            return
        if active is None and not self._owner_cleanse_observation_matches(op):
            self._owner_cleanse_observation = None
            return
        if not op['write_started'] or self.skill_rx_seq <= op['sequence']:
            return
        try:
            if (not isinstance(before, PetLifecycle) or not isinstance(after, PetLifecycle)
                    or not strict_equal(before.snapshot(), op['pets'])
                    or not strict_equal(after.snapshot(), self.owner_pets.snapshot())
                    or after.snapshot()['last_sequence'] != self.skill_rx_seq):
                raise ValueError('Missing current owner pet packet evidence')
            parsed = parse_pet_control(body)
            if parsed['opcode'] not in (0xbc, 0xbd):
                raise ValueError('Unexpected pet lifecycle change')
            key = f"0:{parsed['active_slot']}"
            old = before.snapshot()['records'].get(key)
            new = after.snapshot()['records'].get(key)
            if old is None or new is None or not strict_equal(old['generation'], new['generation']):
                raise ValueError('Pet generation changed')
            values = (dict(enumerate(parsed['stats'])) if parsed['opcode'] == 0xbc
                      else {parsed['index']: parsed['value']})
            old_view = old['projection']['view']
            if (any(k not in (10, 11) and old_view['stats'][k] != v for k, v in values.items())
                    or parsed['opcode'] == 0xbc and parsed['synergy'] != old_view['synergy']):
                raise ValueError('Unexpected non-vital pet change')
            view, stats = new['projection']['view'], new['projection']['view']['stats']
            if (new['projection']['stats_current'] is not True
                    or type(view.get('variant')) is not int or view['variant'] == 1
                    or view.get('status') == 1 or len(stats) != 14
                    or any(type(v) is not int or not 0 <= v <= 65535 for v in stats)
                    or not 0 <= stats[10] <= stats[12] or not 0 <= stats[11] <= stats[13]
                    or view['hp'] != stats[10] or view['max_hp'] != stats[12]):
                raise ValueError('Invalid current pet vital state')
            candidate = copy(before)
            candidate.apply(body, self.epoch, self.skill_rx_seq)
            pets = candidate.snapshot()
            if (not strict_equal(pets, after.snapshot())
                    or not self._owner_cleanse_current(op, pets=pets)):
                raise ValueError('Pet packet or current cleanse context changed')
            op.update(pets=pets, sequence=self.skill_rx_seq)
        except ValueError:
            if active is op:
                self._owner_cleanse_outcome(op, 'unconfirmed')
            else:
                self._owner_cleanse_observation = None

    def observe_skill_stats(self, values):
        if self._owner_cleanse_active() is None:
            return super().observe_skill_stats(values)
        op = self._owner_cleanse_observing()
        if op is None:
            return
        try:
            outcome = op['pure'].observe_owner_stats(values, self.skill_rx_seq)
            op['sequence'] = self.skill_rx_seq
        except ValueError:
            outcome = 'conflict'
        self._owner_cleanse_outcome(op, outcome)

    def observe_skill_alarm(self, packet):
        if self._owner_cleanse_active() is None:
            return super().observe_skill_alarm(packet)
        alarm = skill_alarm(packet)
        self.emit('skill_result', **alarm)
        op = self._owner_cleanse_observing()
        if op is None:
            return
        try:
            alarm = owner_cleanse_alarm(packet)
        except ValueError:
            return  # Other families remain diagnostics only.
        try:
            outcome = op['pure'].observe_alarm(alarm, self.skill_rx_seq)
            op['sequence'] = self.skill_rx_seq
            if op['pure'].public().get('raw_result') in (0, 1, 14):
                self.skill_cooldown_until = max(self.skill_cooldown_until,
                    op['write_started_ms'] + op['frozen']['profile']['cooldown_ms'])
        except ValueError:
            outcome = 'conflict'
        self._owner_cleanse_outcome(op, outcome)

    def observe_owner_cleanse_effect(self, packet):
        """Raw45 includes pets whose owner-effect reducer returns None."""
        op = self._owner_cleanse_observing()
        if op is None:
            return
        try:
            event = skill_effects(packet)
            outcome = op['pure'].observe_effect_end(event, self.skill_rx_seq,
                                                   target=op['intent']['target'])
            op['sequence'] = self.skill_rx_seq
        except ValueError:
            if self._owner_cleanse_active() is op:
                self._owner_cleanse_outcome(op, 'conflict')
            else:
                self._owner_cleanse_observation = None
            return
        if self._owner_cleanse_active() is op:
            self._owner_cleanse_outcome(op, outcome)
        else:
            self._publish_owner_cleanse(op)
            self._remember_owner_cleanse(op)

    def check_owner_cleanse_continuity(self):
        self._owner_cleanse_observing()
