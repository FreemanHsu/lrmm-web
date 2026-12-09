"""Trusted ordinary/advanced NPC learning: one A6, authoritative 46/BE/49 and matching A7."""
import asyncio
from copy import copy, deepcopy
import re

from client import ProtocolError
from movement_guard import reported_near
from npc import npc_request
from pet_summon_session import SAFE_INTEGER, strict_equal
from shop import gold_update
from skill_allocation_session import SkillAllocationSession
from skill_learning import SkillLearningIntent, learned_skill
from skills import skill_points
from advanced_skill_learning_family import service as advanced_service

SEND_TIMEOUT = REPLY_TIMEOUT = 3
PATH = (1, 53, 72, 82, 121)
FIELDS = {'epoch', 'request_id', 'npc_key', 'expected_resource', 'revision', 'skill', 'expected'}


class SkillLearningSession(SkillAllocationSession):
    def init_shop_purchase(self):
        self.skill_learning_pending = None
        self.skill_learning_requests = {}
        self.skill_learning_operation = None
        self._skill_learning_history = None
        self._skill_learning_character = None
        self._skill_learning_context = None
        self._skill_learning_uncertain = False
        self._skill_learning_chain = None
        self._skill_learning_menu_request = None
        self._skill_learning_last_view = None
        super().init_shop_purchase()

    def _learning_character(self):
        player = (self.world or {}).get('player', {})
        selected = getattr(self.client, 'character', {}) or {}
        return (selected.get('slot'), player.get('name'), player.get('type'))

    def reset_shop_purchase_entry(self):
        self._invalidate_skill_learning()
        super().reset_shop_purchase_entry()
        self.skill_learning_requests = {}
        self._skill_learning_uncertain = False
        self._skill_learning_context = (self.epoch, self.client, self.world,
            getattr(self.client, 'zone', None), self.entry_generation, self.dialog_session)
        self.skill_learning_operation = (
            dict(deepcopy(self._skill_learning_history), prior_session=True)
            if self._skill_learning_history is not None
            and self._learning_character() == self._skill_learning_character else None)

    def invalidate_shop_purchase(self):
        self._invalidate_skill_learning()
        super().invalidate_shop_purchase()

    def _learning_owned(self, context):
        return (context is not None and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3])

    def _learning_current(self, context):
        return (self._learning_owned(context) and self._skill_learning_context is context
                and self.entry_generation == context[4] and self.dialog_session is context[5])

    def _learning_operation_current(self, operation):
        return (operation is not None and self._learning_current(operation['context'])
                and self.owner_pet_context is operation['owner_context'] and self._owner_pet_current())

    def _invalidate_skill_learning(self):
        operation = self.skill_learning_pending
        if operation is not None:
            self._finish_learning(operation, 'unconfirmed')
            # set_phase revokes owner readiness before calling this hook. The
            # old world's snapshot must still expose the sealed receipt.
            if self._learning_owned(operation['context']):
                self.skill_learning_operation = deepcopy(operation['receipt']['result'])
                self._publish_learning()
            # Entry may already have changed: retain this revoked receipt, but
            # never publish it into the replacement world or character.
            if self.skill_learning_pending is operation:
                self._skill_learning_history = deepcopy(operation['receipt']['result'])
                self._skill_learning_character = operation['character']
                self.skill_learning_pending = None
        self._skill_learning_context = None
        self._skill_learning_chain = None
        self._skill_learning_menu_request = None

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        if self.skill_learning_pending is not None or self._skill_learning_uncertain:
            raise ValueError('请等待技能学习结果重新同步；不要重复提交')

    def _learning_other_idle(self, operation=None):
        # Inherited economic reservations without recursion into our own gate.
        super().check_shop_purchase_idle()
        self.check_skill_idle()
        self.check_pet_summon_idle()
        self.check_pet_revive_idle()
        self.check_starter_reward_idle()
        flow = self.dialog_session
        own_pending = (operation is not None and flow is operation['context'][5]
                       and flow.pending is not None
                       and flow.pending['request_id'] == operation['request']['request_id'])
        if (self.shop_session.pending is not None or self.shop_session.uncertain
                or self.pending is not None or self.world['combat']['target']
                or self.inventory_intent is not None or self.world['pickup_pending']
                or flow.uncertain or flow.pending is not None and not own_pending):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _skill_learning_profile(self, skill):
        """Internal trusted provider; HTTP never supplies configuration."""
        return None

    def _skill_learning_paths(self):
        """Internal trusted menu provider; default preserves skill1 only."""
        return {1: PATH}

    def _learning_service(self, skill):
        # The internal provider's path/profile still grants the capability.
        # Ordinary267 and advanced256 have different final economic choices.
        advanced = advanced_service(skill)
        return (dict(resource=advanced['resource'], confirm=advanced['confirm_choice'])
                if advanced else dict(resource=267, confirm=201))

    def _learning_paths(self):
        paths = self._skill_learning_paths()
        if type(paths) is not dict:
            raise ValueError('Invalid trusted learning paths')
        for skill, path in paths.items():
            if (type(skill) is not int or not 1 <= skill <= 31
                    or type(path) is not tuple or len(path) < 2
                    or any(type(choice) is not int or not 1 <= choice <= 65535
                           or choice == self._learning_service(skill)['confirm'] for choice in path)
                    or path[0] != 1 or (path != advanced_service(skill)['path'] if skill in (9, 10) else path[-1] != 121)):
                raise ValueError('Invalid trusted learning path')
        return deepcopy(paths)

    def _learning_paths_current(self, paths):
        try:
            # Both sides are validated int -> tuple[int]; JSON strict_equal
            # intentionally does not accept these internal types.
            return paths == self._learning_paths()
        except ValueError:
            return False

    def _learning_binding(self):
        chain = self._skill_learning_chain
        if (chain is None or chain['context'] is not self._skill_learning_context
                or not self._learning_paths_current(chain['paths'])):
            raise ValueError('Learning path changed')
        # A shared prefix is not a skill choice. Only a unique, fully received
        # path can bind the trusted profile, irrespective of HTTP input.
        candidates = chain['candidates']
        if len(candidates) != 1:
            raise ValueError('Ambiguous learning path')
        skill, path = next(iter(candidates.items()))
        if chain['step'] != len(path):
            raise ValueError('Incomplete learning path')
        return skill, path

    def _check_learning_configuration(self, operation):
        skill = operation['pure'].public()['skill']
        if (not self._learning_paths_current(operation['learning_paths'])
                or not strict_equal(self._skill_learning_profile(skill), operation['profile'])):
            raise ValueError('Learning configuration changed')

    def _learning_entity(self, key, frozen=None):
        entity = self.world['entities'].get(key)
        if (type(key) is not str or type(entity) is not dict
                or type(entity.get('id')) is not int or not 0 <= entity['id'] <= 63
                or key != f"5:{entity['id']}" or type(entity.get('kind')) is not int
                or entity['kind'] != 5 or type(entity.get('resource')) is not int
                or entity['resource'] not in (267, 256) or self.world.get('map') != '057'):
            raise ValueError('当前学习NPC身份不符')
        cell = entity.get('cell')
        if (type(cell) is not list or len(cell) != 2
                or any(type(n) is not int or not 0 <= n <= 255 for n in cell)
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or not reported_near(self.latest.get(0), cell, 16, self.flags, self.width, self.height)
                or frozen is not None and (entity is not frozen['entity'] or cell != frozen['cell'] or entity['resource'] != frozen.get('resource'))):
            raise ValueError('请靠近技能NPC并等待服务器位置确认')
        return entity

    def _learning_snapshot(self, skill, operation=None):
        if not self._learning_current(self._skill_learning_context):
            raise ValueError('请等待重新入图')
        snapshot = self._skill_allocation_ready()
        self._learning_other_idle(operation)
        return dict(snapshot=snapshot, inventory=deepcopy(self.world['inventory']),
                    role=deepcopy(self.world['player']), skills=deepcopy(self.world['skills']),
                    points=self.world['skill_points'], entry_map=self.world['map'],
                    profile=deepcopy(self._skill_learning_profile(skill)))

    def _learning_candidate(self):
        if self.skill_learning_pending is not None or self._skill_learning_uncertain:
            raise ValueError('学习仍未确认')
        skill, path = self._learning_binding()
        service = self._learning_service(skill)
        frozen = self._learning_snapshot(skill)
        chain, flow = self._skill_learning_chain, self.dialog_session
        menu = flow.dialog
        if (chain is None or chain['context'] is not self._skill_learning_context
                or chain['step'] != len(path) or flow.pending is not None or flow.uncertain
                or type(menu) is not dict or menu['revision'] != chain['revision']
                or flow.revision != chain['revision'] or menu['npc'] != chain['npc']
                or menu['resource'] != service['resource'] or type(menu.get('options')) is not list
                or sum(type(row) is dict and type(row.get('id')) is int and row['id'] == service['confirm']
                       for row in menu['options']) != 1):
            raise ValueError('请按当前NPC原菜单选择技能')
        key = f"5:{chain['npc']}"
        entity = self._learning_entity(key, chain)
        expected = dict(gold=frozen['role']['gold'], skill_points=frozen['points'], skills=frozen['skills'])
        SkillLearningIntent('candidate', skill, expected, frozen['profile'], sequence=self.skill_rx_seq)
        candidate = dict(epoch=self.epoch, npc_key=key, expected_resource=service['resource'],
                         revision=menu['revision'], skill=skill, expected=expected,
                         cost=dict(gold=frozen['profile']['learning_gold'],
                                   skill_points=frozen['profile']['learning_sp']))
        return candidate, frozen, entity

    def skill_learning_view(self):
        try:
            candidate = self._learning_candidate()[0]
        except (ValueError, KeyError, TypeError):
            candidate = None
        result = self.skill_learning_operation
        if result is not None and (self._learning_character() != self._skill_learning_character
                or result['epoch'] != self.epoch and result.get('prior_session') is not True):
            result = None
        return deepcopy(dict(candidate=candidate, operation=result))

    def _publish_learning(self):
        state = self.skill_learning_view()
        if not strict_equal(state, self._skill_learning_last_view):
            self._skill_learning_last_view = deepcopy(state)
            self.emit('skill_learning', state=state)

    def observe_skill_learning_dialog(self, result=None):
        """Observe actual DialogSession transitions; never reconstruct history."""
        flow, chain = self.dialog_session, self._skill_learning_chain
        operation = self.skill_learning_pending
        if (self._learning_operation_current(operation) and result is not None
                and result.get('request_id') == operation['request']['request_id']):
            if (operation['write_started'] and result.get('status') in ('received', 'closed')
                    and strict_equal(flow.requests.get(result['request_id']), result)
                    and result.get('npc') == operation['entity']['id']
                    and result.get('resource') == operation['request']['expected_resource']
                    and result.get('choice') == self._learning_service(operation['request']['skill'])['confirm']
                    and result.get('requested_revision') == operation['request']['revision']
                    and flow.revision >= operation['request']['revision'] + 1
                    and flow.pending is None):
                operation['dialog_received'] = True
                self.check_skill_learning_continuity()
                if self.skill_learning_pending is operation:
                    self._maybe_finish_learning(operation)
            elif result.get('status') == 'unconfirmed':
                self._finish_learning(operation, 'unconfirmed')
                self._recover_learning(operation)
            self._publish_learning()
            return
        if not self._learning_current(self._skill_learning_context):
            self._skill_learning_chain = self._skill_learning_menu_request = None
            return
        if result is None:
            if flow.dialog is None and flow.pending is None:
                self._skill_learning_chain = self._skill_learning_menu_request = None
        elif result.get('status') == 'pending':
            self._skill_learning_menu_request = None
            try:
                if not strict_equal(flow.requests.get(result['request_id']), result):
                    raise ValueError('Unowned menu request')
                entity = self._learning_entity(f"5:{result['npc']}")
                choice = result['choice']
                if result['resource'] != entity['resource'] or flow.pending is None:
                    raise ValueError('Wrong NPC menu')
                if choice == 1 and result['requested_revision'] is None:
                    paths = self._learning_paths()
                    chain = dict(context=self._skill_learning_context, step=0,
                                 revision=flow.revision, npc=entity['id'], entity=entity, resource=entity['resource'],
                                 cell=list(entity['cell']), paths=paths, candidates={skill: path for skill, path in paths.items() if self._learning_service(skill)['resource'] == entity['resource']})
                elif (chain is None or chain['context'] is not self._skill_learning_context
                      or not self._learning_paths_current(chain['paths'])
                      or result['requested_revision'] != chain['revision']
                      or entity is not chain['entity'] or entity['cell'] != chain['cell']):
                    raise ValueError('Noncontiguous learning menu')
                candidates = {skill: path for skill, path in chain['candidates'].items()
                              if chain['step'] < len(path) and choice == path[chain['step']]}
                if not candidates:
                    raise ValueError('Noncontiguous learning menu')
                chain = dict(chain, candidates=candidates)
                self._skill_learning_chain = chain
                self._skill_learning_menu_request = deepcopy(result)
            except (ValueError, KeyError, TypeError):
                self._skill_learning_chain = None
        elif result.get('status') == 'received':
            request = self._skill_learning_menu_request
            if request is not None:
                expected = dict(request, status='received')
                menu = flow.dialog
                if (chain is not None and strict_equal(result, expected)
                        and self._learning_paths_current(chain['paths'])
                        and strict_equal(flow.requests.get(result['request_id']), result)
                        and menu is not None and menu['request_id'] == result['request_id']
                        and menu['revision'] == flow.revision == chain['revision'] + 1):
                    chain['step'] += 1
                    chain['revision'] = flow.revision
                else:
                    self._skill_learning_chain = None
                self._skill_learning_menu_request = None
        else:
            self._skill_learning_chain = self._skill_learning_menu_request = None
        self._publish_learning()

    def _learning_public(self, operation):
        result = operation['pure'].public()
        if result['status'] == 'confirmed' and not operation['dialog_received']:
            result['status'] = 'pending'
        if operation.get('terminal') is not None:
            result['status'] = operation['terminal']
        return dict(result, epoch=operation['context'][0],
                    npc_key=operation['request']['npc_key'], revision=operation['request']['revision'])

    def _update_learning(self, operation):
        operation['receipt']['result'] = self._learning_public(operation)
        if self._learning_operation_current(operation):
            self.skill_learning_operation = deepcopy(operation['receipt']['result'])
            self._skill_learning_character = operation['character']
            self._publish_learning()

    def _finish_learning(self, operation, status):
        if operation['receipt']['result']['status'] != 'pending':
            return
        if status != 'confirmed':
            operation['pure'].finish(status)
        operation['terminal'] = status
        self._update_learning(operation)
        if self.skill_learning_pending is operation and self._learning_owned(operation['context']):
            self._skill_learning_history = deepcopy(operation['receipt']['result'])
            self._skill_learning_character = operation['character']
            self.skill_learning_pending = None
            self._skill_learning_uncertain = status != 'confirmed'
            self._skill_learning_chain = self._skill_learning_menu_request = None

    def _maybe_finish_learning(self, operation):
        if operation['pure'].public()['status'] == 'confirmed' and operation['dialog_received']:
            self._finish_learning(operation, 'confirmed')
        else:
            self._update_learning(operation)

    def _recover_learning(self, operation):
        if not self._learning_operation_current(operation):
            return
        context = operation['context']
        self.set_phase('reconnecting', reason='Skill learning requires authoritative resync')
        if self._learning_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    async def skill_learning_action(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != FIELDS
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['revision']) is not int
                    or not 1 <= obj['revision'] <= SAFE_INTEGER
                    or type(obj['expected_resource']) is not int or obj['expected_resource'] not in (267, 256)
                    or type(obj['skill']) is not int or not 1 <= obj['skill'] <= 31
                    or type(obj['npc_key']) is not str or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None):
                raise ValueError('无效或过期的学习确认字段')
            obj = deepcopy(obj)
            cached = self.skill_learning_requests.get(obj['request_id'])
            if cached is not None:
                if (not strict_equal(cached['intent'], obj)
                        or cached['character'] != self._learning_character()):
                    raise ValueError('学习编号已用于不同确认')
                return deepcopy(cached['result'])
            if not self._learning_current(self._skill_learning_context):
                raise ValueError('请等待重新入图')
            if (self._skill_learning_history is not None
                    and self._skill_learning_history['request_id'] == obj['request_id']):
                raise ValueError('历史学习编号不能用于新的发送')
            if len(self.skill_learning_requests) >= 256:
                raise ValueError('本次入图学习请求已达上限')
            self.check_shop_idle()
            candidate, frozen, entity = self._learning_candidate()
            if not strict_equal({k: v for k, v in candidate.items() if k != 'cost'},
                                {k: v for k, v in obj.items() if k != 'request_id'}):
                raise ValueError('学习菜单、角色或费用已变化，请重新选择')
            skill, path = self._learning_binding()
            service = self._learning_service(skill)
            pure = SkillLearningIntent(obj['request_id'], skill, obj['expected'], frozen['profile'],
                                       sequence=self.skill_rx_seq)
            flow = self.dialog_session
            result, send = flow.request(obj['request_id'], entity['id'], service['resource'], service['confirm'], obj['revision'])
            if not send:
                raise ValueError('NPC编号已使用，请重新选择')
            receipt = dict(intent=deepcopy(obj), result=None, character=self._learning_character())
            operation = dict(frozen, pure=pure, request=obj, receipt=receipt,
                learning_paths=deepcopy(self._skill_learning_chain['paths']), learning_path=path,
                context=self._skill_learning_context, owner_context=self.owner_pet_context,
                character=self._learning_character(), entity=entity, resource=entity['resource'], cell=list(entity['cell']),
                write_started=False, dialog_received=False, terminal=None,
                observed_role=deepcopy(frozen['role']), observed_pets=copy(self.owner_pets),
                observed_skills=deepcopy(frozen['skills']), observed_points=frozen['points'],
                sequence=self.skill_rx_seq, dialog_request=deepcopy(result))
            receipt['result'] = self._learning_public(operation)
            self.skill_learning_pending = operation
            self.skill_learning_requests[obj['request_id']] = receipt
            self._update_learning(operation)
            self.publish_dialog(result)

            def guard():
                if not self._learning_operation_current(operation) or self.skill_learning_pending is not operation:
                    return False
                try:
                    self._check_learning_configuration(operation)
                    if self._learning_binding() != (skill, operation['learning_path']):
                        raise ValueError('Learning skill changed before write')
                    actual = self._learning_snapshot(skill, operation)
                    if any(not strict_equal(actual[k], operation[k]) for k in actual):
                        raise ValueError('Learning preimage changed')
                    self._learning_entity(obj['npc_key'], operation)
                    if (flow.pending is None or flow.pending.get('closed') is not False
                            or flow.revision != obj['revision']
                            or not strict_equal(flow.requests.get(obj['request_id']), result)
                            or self._skill_learning_chain is None
                            or self._skill_learning_chain['revision'] != obj['revision']
                            or self._skill_learning_chain['entity'] is not entity
                            or self._skill_learning_chain['npc'] != entity['id']):
                        raise ValueError('Learning menu changed before write')
                    operation['pure'] = SkillLearningIntent(obj['request_id'], skill, obj['expected'],
                        actual['profile'], sequence=self.skill_rx_seq)
                except ValueError:
                    return False
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(
                    npc_request(entity['id'], service['confirm']), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self._finish_learning(operation, 'unconfirmed')
                    self._recover_learning(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._learning_operation_current(operation):
                self._finish_learning(operation, 'unconfirmed')
            if self.skill_learning_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if (self._learning_operation_current(operation)
                            and receipt['result']['status'] == 'pending'):
                        self._finish_learning(operation, 'unconfirmed')
                        self._recover_learning(operation)
                self.task(expire())
            return deepcopy(receipt['result'])

    def observe_skill_learning(self, body, t):
        operation = self.skill_learning_pending
        if (not self._learning_operation_current(operation) or not operation['write_started']
                or type(t) is not int or t <= operation['sequence']):
            if operation is None:
                self._publish_learning()
            return
        try:
            self._check_learning_configuration(operation)
            snapshot = self._skill_allocation_ready()
            self._learning_other_idle(operation)
            self._learning_entity(operation['request']['npc_key'], operation)
            if not isinstance(body, (bytes, bytearray)) or not body:
                raise ValueError('Invalid learning observation')
            if (body[0] in (0x47, 0x4a)
                    or body[0] in (0xb6, 0xb8) and (len(body) < 2 or body[1] == 3)):
                raise ValueError('Concurrent skill or growth result')
            role = self._equipment_expected_role(operation, body)
            pets = copy(operation['observed_pets'])
            if body[0] in (0xbc, 0xbd) and len(body) > 1 and body[1] < 3:
                pets.apply(body, self.epoch, t)
            rows, points = deepcopy(operation['observed_skills']), operation['observed_points']
            if body[0] == 0xbe:
                role['gold'] = gold_update(body)
            elif body[0] == 0x46:
                points = skill_points(body)
            elif body[0] == 0x49:
                row = learned_skill(body)
                previous = next((r for r in rows if r['skill'] == row['skill']), None)
                if previous is None:
                    rows.append(row)
                elif not strict_equal(previous, row):
                    raise ValueError('Changed repeated learning row')
            if (not strict_equal(role, self.world['player'])
                    or not strict_equal(pets.snapshot(), snapshot)
                    or not strict_equal(operation['inventory'], self.world['inventory'])
                    or not strict_equal(rows, self.world['skills'])
                    or not strict_equal(points, self.world['skill_points'])
                    or not strict_equal(operation['entry_map'], self.world['map'])):
                raise ValueError('Unexpected learning asset or owner change')
            # Pure economic completion can precede A7; keep checking all assets.
            if operation['pure'].public()['status'] == 'confirmed':
                observed = operation['pure'].public()['observed']
                if (role['gold'] != observed['gold'] or points != observed['skill_points']
                        or body[0] == 0x49 and not strict_equal(row, observed['skill'])):
                    raise ValueError('Economic result reverted before A7')
                outcome = None
            else:
                outcome = operation['pure'].observe(body, sequence=t)
        except ValueError:
            self._finish_learning(operation, 'conflict')
            self._recover_learning(operation)
            return
        operation.update(observed_role=role, observed_pets=pets, observed_skills=rows,
                         observed_points=points, sequence=t)
        if outcome in ('conflict', 'unconfirmed'):
            self._finish_learning(operation, outcome)
            self._recover_learning(operation)
        else:
            self._maybe_finish_learning(operation)

    def check_skill_learning_continuity(self):
        operation = self.skill_learning_pending
        if not self._learning_operation_current(operation) or not operation['write_started']:
            return
        try:
            self._check_learning_configuration(operation)
            snapshot = self._skill_allocation_ready()
            self._learning_other_idle(operation)
            self._learning_entity(operation['request']['npc_key'], operation)
            if (not strict_equal(snapshot, operation['observed_pets'].snapshot())
                    or not strict_equal(self.world['player'], operation['observed_role'])
                    or not strict_equal(self.world['inventory'], operation['inventory'])
                    or not strict_equal(self.world['skills'], operation['observed_skills'])
                    or not strict_equal(self.world['skill_points'], operation['observed_points'])
                    or not strict_equal(self.world['map'], operation['entry_map'])):
                raise ValueError('Unobserved learning asset change')
        except ValueError:
            self._finish_learning(operation, 'conflict')
            self._recover_learning(operation)
