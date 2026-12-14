"""Reviewed quest adapters; no packet projection or inferred rewards.

The host projects every packet first, then calls the existing learning hooks.
Those hooks delegate to their parent and to this adapter. Old client callbacks
must already be filtered by the host. Recovery aborts only the captured zone.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from movement_guard import reported_near
from npc import npc_request
from player_growth import player_growth_notice
from pet_summon_session import SAFE_INTEGER, strict_equal
from quest_action_profile import PROFILES, profile, intent, menu_allowed, check_belle_menu
from quest_goddess import PROFILES as GODDESS_PROFILES, check_menu as goddess_menu
from quest_guild import HERO_FIELDS
from quest_guild_hunt import project_reward, roster_preimage
from quest_guild_tracks import TRACKS, PET_DELIVERY, SILENT_ACCEPT, source_pet, project_removal
from quest_guild_late import OBJECTS, EXPERIENCE, check_menu as late_menu
from quest_level_reward import requires_levels
from quest_state import parse_quest_update
from skills import skill_points
from skill_learning_session import SkillLearningSession

SEND_TIMEOUT = REPLY_TIMEOUT = 3
FIELDS = {'epoch', 'request_id', 'npc_key', 'expected_resource', 'revision', 'action', 'expected'}
CHOICES = {'accept': 6, 'submit': 12}  # Historical task1 imports remain compatible.
BOUND_MENUS = {250: check_belle_menu, **{resource: goddess_menu for resource in GODDESS_PROFILES},
               **{resource: late_menu for resource in (*OBJECTS, *TRACKS)}}
DELIVERY_NPCS = {250, *OBJECTS, *TRACKS}


class QuestActionSession(SkillLearningSession):
    quest_action_journal = None  # Pure hosts have no persistent runtime.

    def check_quest_recovery(self):
        journal = self.quest_action_journal
        if journal is None or not journal.slots and not journal.failed:
            return []
        return journal.check(self._bound_quest_identity())

    def init_shop_purchase(self):
        self.quest_action_pending = None
        self.quest_action_requests = {}
        self.quest_action_operation = None
        self._quest_action_history = None
        self._quest_action_character = None
        self._quest_action_context = None
        self._quest_action_uncertain = False
        self._quest_action_watch = None
        self._quest_action_menu = None
        self._quest_action_menu_request = None
        self._quest_action_last_view = None
        super().init_shop_purchase()

    def _quest_action_owned(self, context):
        return (context is not None and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3])

    def _quest_action_current(self, context):
        return (self._quest_action_owned(context) and self._quest_action_context is context
                and self.entry_generation == context[4] and self.dialog_session is context[5])

    def _quest_action_operation_current(self, operation):
        return (operation is not None and self._quest_action_current(operation['context'])
                and self.owner_pet_context is operation['owner_context'] and self._owner_pet_current())

    def reset_shop_purchase_entry(self):
        self.invalidate_quest_action()
        super().reset_shop_purchase_entry()
        self._quest_action_uncertain = False
        self._quest_action_context = (self.epoch, self.client, self.world,
            getattr(self.client, 'zone', None), self.entry_generation, self.dialog_session)
        if self.quest_action_journal is not None and self.quest_action_journal.slots:
            # Never expose another character's receipt, even at the same slot.
            try:
                character = self._bound_quest_identity()
                previous = self.quest_action_journal.previous(character)
            except (KeyError, TypeError, ValueError):
                self._quest_action_history = self._quest_action_character = None
            else:
                if previous is not None:
                    self._quest_action_history = previous
                    self._quest_action_character = character
        self.quest_action_operation = (
            dict(deepcopy(self._quest_action_history), prior_session=True)
            if self._quest_action_history is not None
            and self._learning_character() == self._quest_action_character else None)

    def invalidate_shop_purchase(self):
        self.invalidate_quest_action()
        super().invalidate_shop_purchase()

    def invalidate_quest_action(self):
        operation = self.quest_action_pending
        if operation is not None:
            self._finish_quest_action(operation, 'unconfirmed')
            # Phase revocation can precede this hook. Preserve the sealed receipt
            # in its old world and history, never publish it into a new world.
            if self._quest_action_owned(operation['context']):
                self.quest_action_operation = deepcopy(operation['receipt']['result'])
                self._publish_quest_action()
            if self.quest_action_pending is operation:
                self._quest_action_history = deepcopy(operation['receipt']['result'])
                self._quest_action_character = operation['character']
                self.quest_action_pending = None
        self._quest_action_context = None
        self._quest_action_watch = None
        self._quest_action_menu = self._quest_action_menu_request = None

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        if self.quest_action_pending is not None or self._quest_action_uncertain:
            raise ValueError('请等待任务操作重新同步；不要重复提交')

    def _quest_action_other_idle(self, operation=None):
        super().check_shop_purchase_idle()
        self._learning_other_idle(operation)
        self.check_storage_idle()

    def _quest_action_entity(self, key, frozen=None):
        entity = self.world['entities'].get(key)
        if (type(key) is not str or type(entity) is not dict
                or type(entity.get('id')) is not int or not 0 <= entity['id'] <= 63
                or key != f"5:{entity['id']}" or type(entity.get('kind')) is not int
                or entity['kind'] != 5 or type(entity.get('resource')) is not int
                or self.world.get('map') != profile(entity['resource'])['map']):
            raise ValueError('当前任务NPC身份不符')
        cell = entity.get('cell')
        if (type(cell) is not list or len(cell) != 2
                or any(type(n) is not int or not 0 <= n <= 255 for n in cell)
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or not reported_near(self.latest.get(0), cell, 16, self.flags, self.width, self.height)
                or frozen is not None and (entity is not frozen['entity'] or cell != frozen['cell']
                    or entity['resource'] != frozen['resource'])):
            raise ValueError('请靠近任务NPC并等待服务器位置确认')
        return entity

    def _quest_action_snapshot(self, operation=None):
        if (not self._quest_action_current(self._quest_action_context)
                or not self._quest_current() or self.world.get('quests_snapshot_complete') is not True):
            raise ValueError('请等待当前任务列表完整同步')
        snapshot = self._skill_allocation_ready()
        self._quest_action_other_idle(operation)
        return dict(snapshot=deepcopy(snapshot), inventory=deepcopy(self.world['inventory']),
                    role=deepcopy(self.world['player']), skills=deepcopy(self.world['skills']),
                    points=self.world['skill_points'], entry_map=self.world['map'],
                    quests=deepcopy(self.world['quests']))

    def _bound_quest_identity(self):
        selected = getattr(self.client, 'character', None)
        slot, name, kind = self._learning_character()
        if (type(selected) is not dict or type(slot) is not int or not 0 <= slot <= 2
                or type(kind) is not int or type(selected.get('type')) is not int
                or selected['type'] != kind or selected.get('name') != name):
            raise ValueError('请等待当前角色身份同步')
        return slot, name, kind

    def _check_quest_menu(self, menu, choice, quests):
        check = BOUND_MENUS[menu['resource']]
        if menu['resource'] == 248:
            check(menu, choice, quests, name=self._bound_quest_identity()[1])
        else:
            check(menu, choice, quests)

    def _quest_action_candidate(self):
        if self.quest_action_pending is not None or self._quest_action_uncertain:
            raise ValueError('任务仍未确认')
        history = self.check_quest_recovery()
        frozen = self._quest_action_snapshot()
        flow = self.dialog_session
        menu = flow.dialog
        if (flow.pending is not None or flow.uncertain or type(menu) is not dict
                or type(menu.get('revision')) is not int or menu['revision'] < 1
                or menu['revision'] != flow.revision or type(menu.get('resource')) is not int
                or type(menu.get('npc')) is not int or type(menu.get('options')) is not list):
            raise ValueError('请重新打开当前任务NPC菜单')
        spec = profile(menu['resource'], frozen['quests'])
        if not menu_allowed(menu['resource'], self.world):
            raise ValueError('当前任务阶段尚未开放此操作')
        choices = [row['id'] for row in menu['options']
                   if type(row) is dict and type(row.get('id')) is int and row['id'] in spec['choices'].values()]
        if len(choices) != 1:
            raise ValueError('当前菜单没有唯一任务操作')
        binding = self._quest_action_menu
        if (binding is None or binding['context'] is not self._quest_action_context
                or binding['menu'] is not menu):
            raise ValueError('任务菜单所属NPC已变化')
        key = f"5:{menu['npc']}"
        entity = self._quest_action_entity(key, binding)
        action = next(action for action, choice in spec['choices'].items() if choice == choices[0])
        expected = dict(quests=frozen['quests'], gold=frozen['role']['gold'], inventory=frozen['inventory'])
        if spec['quest'] in (1,2) and any(h['quest']==spec['quest'] and h['status']=='confirmed'
                and (h['action']==action or h['action']=='submit') for h in history):
            raise ValueError('已有任务确认记录，请核对任务与背包')
        if menu['resource'] in BOUND_MENUS:
            self._check_quest_menu(menu, binding['request']['choice'], frozen['quests'])
            character = self._bound_quest_identity()
            # Keep a may-have-written latch even if a new entry shows a stale
            # preimage. A new request ID or a replaced menu cannot retry it.
            stone_sent = False
            records = history if self.quest_action_journal is not None else (
                previous['result'] for previous in self.quest_action_requests.values()
                if previous['character']==character and previous['result']['write_started'])
            for old in records:
                # The stone has no wire reply. Only Belle's explicit negative
                # check can permit another reading after a possible write.
                if old['action'] == 'inspect':
                    if 138 <= spec['quest'] < 141 or spec['quest'] == 141 and action == 'accept':
                        raise ValueError('石碑阅读后任务记录倒退')
                    stone_sent = True
                    continue
                if old['status'] == 'rejected':
                    if old['quest'] == 141 and old['action'] == 'submit':
                        stone_sent = False
                    continue
                same = old['quest'] == spec['quest']
                prerequisite = (104 <= old['quest'] < spec['quest'] <= 106
                                or 138 <= old['quest'] < spec['quest'] <= 142
                                or (old['quest'], spec['quest']) in ((132, 133), (143, 144)))
                if (spec['quest'], old['quest']) in ((132, 133), (143, 144)):
                    raise ValueError('任务记录顺序倒退')
                if 104 <= spec['quest'] < old['quest'] <= 106:
                    raise ValueError('女神的祝福任务记录倒退，请先核对当前任务')
                if 138 <= spec['quest'] < old['quest'] <= 142:
                    raise ValueError('勇士工会任务记录倒退，请先核对当前任务')
                if same and old['quest'] == 139 and old['action'] == 'submit':
                    raise ValueError('本角色已有第二阶段交付记录，请核对任务和奖励')
                if same and old['quest'] in (132, 133, 140, 141, 142, 143, 144, 145) and (old['action'] == 'submit' or
                        action == 'accept' and old['action'] == 'gather'):
                    raise ValueError('任务记录倒退，请先核对当前任务')
                if ((same and old['action'] == action and action != 'gather')
                        or (same or prerequisite) and old['status'] != 'confirmed'):
                    raise ValueError('已有任务提交记录，请核对任务与背包')
            if action == 'inspect' and stone_sent:
                raise ValueError('石碑阅读已发送，请先向贝乐核对')
            expected['hero'] = {k: frozen['role'][k] for k in HERO_FIELDS}
            if (action == 'submit' and spec['quest'] in EXPERIENCE
                    and requires_levels(expected['hero'], EXPERIENCE[spec['quest']])):
                expected['growth'] = dict(free_points=frozen['role']['free_points'],
                                          base_experience=frozen['role']['base_experience'],
                                          skill_points=frozen['points'])
            if menu['resource'] == 207:
                expected['role_type'] = character[2]
            if spec['quest'] in PET_DELIVERY and action == 'submit':
                if spec['quest'] == 143:
                    expected['source'] = source_pet(frozen['snapshot'])
                expected['roster'] = roster_preimage(frozen['snapshot'])
                if not strict_equal(self.world.get('pet_roster_revision'), frozen['snapshot']['revision']):
                    raise ValueError('请等待宠物口袋同步')
        intent(menu['resource'], 'candidate', action, expected, npc=entity['id'], sequence=self.skill_rx_seq)
        return dict(epoch=self.epoch, npc_key=key, expected_resource=menu['resource'],
                    revision=menu['revision'], action=action, expected=expected), frozen, entity

    def _quest_receipt_owner(self, character):
        if self.quest_action_journal is None or not self.quest_action_journal.slots:
            return self._learning_character() == character
        try:
            return self._bound_quest_identity() == character
        except (TypeError, KeyError, ValueError):
            return False

    def quest_action_view(self):
        try:
            candidate = self._quest_action_candidate()[0]
        except (ValueError, KeyError, TypeError):
            candidate = None
        result = self.quest_action_operation
        if result is not None and (not self._quest_receipt_owner(self._quest_action_character)
                or result['epoch'] != self.epoch and result.get('prior_session') is not True):
            result = None
        return deepcopy(dict(candidate=candidate, operation=result))

    def _publish_quest_action(self):
        state = self.quest_action_view()
        if not strict_equal(state, self._quest_action_last_view):
            self._quest_action_last_view = deepcopy(state)
            self.emit('quest_action', state=state)

    def _quest_action_public(self, operation):
        return dict(operation['pure'].public(), epoch=operation['context'][0],
                    npc_key=operation['request']['npc_key'], revision=operation['request']['revision'],
                    write_started=operation['write_started'])

    def _update_quest_action(self, operation):
        result = self._quest_action_public(operation)
        if operation['write_started'] and self.quest_action_journal is not None:
            try:
                self.quest_action_journal.record(operation,result)
            except ValueError:
                # An older on-disk reservation still bars another attempt.
                # Do not turn a persistence fault into a success notification.
                self.quest_action_journal.failed = True
                if result['status']!='pending':
                    result['status'] = 'unconfirmed'
        operation['receipt']['result'] = result
        if self._quest_action_operation_current(operation):
            self.quest_action_operation = deepcopy(operation['receipt']['result'])
            self._quest_action_character = operation['character']
            self._publish_quest_action()

    def _finish_quest_action(self, operation, status):
        if operation['receipt']['result']['status'] != 'pending':
            return
        if status in ('conflict', 'unconfirmed'):
            operation['pure'].finish(status)
        self._update_quest_action(operation)
        status = operation['receipt']['result']['status']
        if self.quest_action_pending is operation and self._quest_action_owned(operation['context']):
            self._quest_action_history = deepcopy(operation['receipt']['result'])
            self._quest_action_character = operation['character']
            self.quest_action_pending = None
            self._quest_action_uncertain = status not in ('confirmed', 'rejected', 'sent')
            self._quest_action_watch = operation if status in ('confirmed', 'rejected') else None
            self._publish_quest_action()

    def _recover_quest_action(self, operation):
        if not self._quest_action_operation_current(operation):
            return
        context = operation['context']
        self._quest_action_uncertain = True
        self.set_phase('reconnecting', reason='Quest action requires authoritative resync')
        if self._quest_action_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    async def quest_action(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != FIELDS
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['revision']) is not int
                    or not 1 <= obj['revision'] <= SAFE_INTEGER
                    or type(obj['expected_resource']) is not int or obj['expected_resource'] not in PROFILES
                    or type(obj['action']) is not str or obj['action'] not in (*CHOICES, 'gather', 'inspect')
                    or type(obj['npc_key']) is not str or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None):
                raise ValueError('无效或过期的任务确认字段')
            obj = deepcopy(obj)
            cached = self.quest_action_requests.get(obj['request_id'])
            if cached is not None:
                if (not strict_equal(cached['intent'], obj)
                        or not self._quest_receipt_owner(cached['character'])):
                    raise ValueError('任务编号已用于不同确认')
                return deepcopy(cached['result'])
            if not self._quest_action_current(self._quest_action_context):
                raise ValueError('请等待重新入图')
            if (self._quest_action_history is not None
                    and self._quest_action_history['request_id'] == obj['request_id']):
                raise ValueError('历史任务编号不能重新发送')
            if len(self.quest_action_requests) >= 256:
                raise ValueError('本会话任务请求已达上限')
            if self.quest_action_journal is not None:
                self.quest_action_journal.check_request(obj['request_id'])
            self.check_shop_idle()
            candidate, frozen, entity = self._quest_action_candidate()
            if not strict_equal(candidate, {k: v for k, v in obj.items() if k != 'request_id'}):
                raise ValueError('任务菜单或完整资产已变化，请重新选择')
            # Keep the server-selected stage for every receipt, even as a
            # successful 138 delivery changes the current log to stage two.
            spec = profile(obj['expected_resource'], frozen['quests'])
            pure = intent(obj['expected_resource'], obj['request_id'], obj['action'], obj['expected'],
                                     npc=entity['id'], sequence=self.skill_rx_seq)
            flow = self.dialog_session
            result, send = flow.request(obj['request_id'], entity['id'], obj['expected_resource'],
                                        spec['choices'][obj['action']], obj['revision'])
            if not send:
                raise ValueError('NPC编号已使用，请重新选择')
            receipt = dict(intent=deepcopy(obj), result=None, character=self._learning_character())
            operation = dict(frozen, pure=pure, request=obj, receipt=receipt, quest=spec['quest'],
                context=self._quest_action_context, owner_context=self.owner_pet_context,
                character=self._learning_character(), entity=entity, cell=list(entity['cell']),
                resource=obj['expected_resource'], dialog_request=deepcopy(result),
                write_started=False, sequence=self.skill_rx_seq, dialog_result=None,
                observed_quests=deepcopy(frozen['quests']))
            receipt['result'] = self._quest_action_public(operation)
            self.quest_action_pending = operation
            self.quest_action_requests[obj['request_id']] = receipt
            self._update_quest_action(operation)
            self.publish_dialog(result)

            def guard():
                if (operation['write_started'] or not self._quest_action_operation_current(operation)
                        or self.quest_action_pending is not operation):
                    return False
                try:
                    actual = self._quest_action_snapshot(operation)
                    if any(not strict_equal(actual[k], operation[k]) for k in actual):
                        raise ValueError('Quest preimage changed')
                    self._quest_action_entity(obj['npc_key'], operation)
                    if operation['resource'] in BOUND_MENUS and self._bound_quest_identity() != operation['character']:
                        raise ValueError('Quest character changed')
                    if (operation['quest'] in PET_DELIVERY and obj['action'] == 'submit'
                            and not strict_equal(self.world.get('pet_roster_revision'), actual['snapshot']['revision'])):
                        raise ValueError('Guild hunt roster changed')
                    if (not strict_equal(flow.pending, dict(result, closed=False))
                            or flow.revision != obj['revision']
                            or not strict_equal(flow.requests.get(obj['request_id']), result)
                            or flow.pending.get('request_id') != obj['request_id']):
                        raise ValueError('Quest menu changed before write')
                    operation['pure'] = intent(obj['expected_resource'], obj['request_id'], obj['action'],
                        obj['expected'], npc=entity['id'], sequence=self.skill_rx_seq)
                    if self.quest_action_journal is not None:
                        if self._bound_quest_identity()!=operation['character']:
                            raise ValueError('Quest character changed')
                        self.quest_action_journal.reserve(operation)
                except (ValueError, KeyError, TypeError):
                    return False
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(
                    npc_request(entity['id'], spec['choices'][obj['action']]), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self._finish_quest_action(operation, 'unconfirmed')
                    self._recover_quest_action(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._quest_action_operation_current(operation):
                self._finish_quest_action(operation, 'unconfirmed')
            if self.quest_action_pending is operation and obj['action'] == 'inspect':
                # NPC268 PC30 -> 35 returns no values. Never synthesize an A7
                # or a quest update. Keep the one-shot history across entries.
                try:
                    if not operation['write_started']:
                        raise ValueError('Missing stone write marker')
                    self._quest_action_continuity(operation, operation['observed_quests'])
                except (ValueError, KeyError, TypeError):
                    self._finish_quest_action(operation, 'unconfirmed')
                    self._recover_quest_action(operation)
                else:
                    flow.requests[obj['request_id']] = dict(result, status='sent')
                    flow.pending = None
                    flow.close()
                    self._finish_quest_action(operation, operation['pure'].finish('sent'))
                    self.publish_dialog()
            if (self.quest_action_pending is operation
                    and self._quest_action_operation_current(operation)):
                self._update_quest_action(operation)
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if (self._quest_action_operation_current(operation)
                            and receipt['result']['status'] == 'pending'):
                        self._finish_quest_action(operation, 'unconfirmed')
                        self._recover_quest_action(operation)
                self.task(expire())
            return deepcopy(receipt['result'])

    def observe_quest_action_dialog(self, result=None):
        operation = self.quest_action_pending
        if (not self._quest_action_operation_current(operation) or result is None
                or result.get('request_id') != operation['request']['request_id']):
            self._observe_quest_action_menu(result)
            self._publish_quest_action()
            return
        flow = operation['context'][5]
        authoritative = flow.requests.get(result['request_id'])
        if (operation['write_started'] and result.get('status') in ('received', 'closed')
                and strict_equal(authoritative, result) and flow.pending is None
                and result.get('npc') == operation['entity']['id'] and result.get('resource') == operation['request']['expected_resource']
                and result.get('choice') == operation['dialog_request']['choice']
                and result.get('requested_revision') == operation['request']['revision']
                and flow.revision >= operation['request']['revision'] + 1):
            operation['dialog_result'] = (self.skill_rx_seq, authoritative, deepcopy(result))
        elif result.get('status') == 'unconfirmed' and strict_equal(authoritative, result):
            self._finish_quest_action(operation, 'unconfirmed')
            self._recover_quest_action(operation)

    def _observe_quest_action_menu(self, result):
        """Bind the actual read request/reply to its original visible NPC object."""
        flow = self.dialog_session
        if not self._quest_action_current(self._quest_action_context):
            self._quest_action_menu = self._quest_action_menu_request = None
            return
        if result is None:
            if flow.dialog is None:
                self._quest_action_menu = None
            return
        try:
            if (result.get('choice') not in profile(result.get('resource'), self.world.get('quests'))['reads']
                    or not menu_allowed(result.get('resource'), self.world)
                    or not strict_equal(flow.requests.get(result['request_id']), result)):
                raise ValueError('Unowned quest read menu')
            if result.get('status') == 'pending':
                entity = self._quest_action_entity(f"5:{result['npc']}")
                if entity['resource'] != result['resource']:
                    raise ValueError('Quest resource changed')
                if result['resource'] in DELIVERY_NPCS and result['choice'] != 1:
                    prior = self._quest_action_menu
                    if (prior is None or prior['context'] is not self._quest_action_context
                            or prior['entity'] is not entity or prior['cell'] != entity['cell']
                            or prior['resource'] != result['resource'] or prior['menu']['revision'] != result['requested_revision']
                            or prior['menu']['options'][0]['id'] != result['choice']):
                        raise ValueError('Noncontiguous guild quest read')
                self._quest_action_menu = None
                self._quest_action_menu_request = dict(context=self._quest_action_context,
                    entity=entity, cell=list(entity['cell']), request=deepcopy(result),
                    resource=result['resource'], revision=flow.revision)
            elif result.get('status') == 'received':
                read = self._quest_action_menu_request
                menu = flow.dialog
                if (read is None or read['context'] is not self._quest_action_context
                        or not strict_equal(dict(read['request'], status='received'), result)
                        or menu is None or menu['request_id'] != result['request_id']
                        or menu['revision'] != flow.revision or flow.revision != read['revision'] + 1):
                    raise ValueError('Noncurrent quest menu reply')
                self._quest_action_entity(f"5:{result['npc']}", read)
                if result['resource'] in BOUND_MENUS:
                    self._check_quest_menu(menu, result['choice'], self.world['quests'])
                self._quest_action_menu = dict(read, menu=menu)
                self._quest_action_menu_request = None
            else:
                raise ValueError('Closed quest read menu')
        except (ValueError, KeyError, TypeError):
            self._quest_action_menu = self._quest_action_menu_request = None

    def _quest_action_continuity(self, operation, quests, *, inventory=None, experience=None, reward_snapshot=None,
                                 level_projection=None):
        actual = self._quest_action_snapshot(operation)
        self._quest_action_entity(operation['request']['npc_key'], operation)
        if inventory is None:
            inventory = operation['pure'].inventory() if operation['resource'] in DELIVERY_NPCS or operation['resource'] == 251 else operation['inventory']
        role, points = level_projection or operation.get('level_projection', (operation['role'], operation['points']))
        if operation['resource'] in BOUND_MENUS and self._bound_quest_identity() != operation['character']:
            raise ValueError('Quest character changed')
        if operation['resource'] in DELIVERY_NPCS:
            role = dict(role, experience=operation['pure'].experience if experience is None else experience)
            if (operation['quest'] in SILENT_ACCEPT and operation['request']['action'] == 'accept'
                    or operation['request']['action'] == 'inspect'):
                # This branch never returns A7. Until the actual log update,
                # keep the same dialog reservation (even if hidden locally).
                flow, request = operation['context'][5], operation['dialog_request']
                if (not strict_equal(flow.requests.get(request['request_id']), request)
                        or not any(strict_equal(flow.pending, dict(request, closed=closed))
                                   for closed in (False, True))):
                    raise ValueError('Guild quest dialog reservation changed')
        expected_fields = dict(quests=quests, inventory=inventory, role=role, points=points)
        if operation['quest'] in PET_DELIVERY and operation['request']['action'] == 'submit':
            if not strict_equal(self.world.get('pet_roster_revision'), actual['snapshot']['revision']):
                raise ValueError('Guild hunt roster revision changed')
            expected_fields['snapshot'] = reward_snapshot or operation.get('reward_snapshot', operation['snapshot'])
        for key, value in actual.items():
            expected = expected_fields.get(key, operation[key])
            if not strict_equal(value, expected):
                raise ValueError('Unexpected quest asset or owner change')

    def observe_quest_action(self, body, t):
        operation = self.quest_action_pending
        if (not self._quest_action_operation_current(operation) or not operation['write_started']
                or type(t) is not int or t <= operation['sequence']):
            self._observe_quest_action_terminal(body, t)
            self._publish_quest_action()
            return
        try:
            if not isinstance(body, (bytes, bytearray)) or not body:
                raise ValueError('Invalid quest observation')
            quests = deepcopy(operation['observed_quests'])
            if body[0] == 0x42:
                row = parse_quest_update(body)
                if row != {'quest': operation['quest'], 'state': 1 if operation['request']['action'] == 'accept' else 2}:
                    raise ValueError('Unexpected quest transition')
                quests[str(row['quest'])] = row['state']
            # Check complete applied state BEFORE a model observe can confirm.
            # Models with rewards or costs independently replay the applied
            # fields against this exact packet. Freeze every other field.
            applied = {}
            if operation['resource'] in DELIVERY_NPCS or operation['resource'] == 251:
                applied['inventory'] = deepcopy(self.world['inventory'])
            if operation['resource'] in DELIVERY_NPCS:
                applied['experience'] = self.world['player']['experience']
            reward_snapshot = None
            if (body[0] in (0x67, 0x91) and operation['quest'] in PET_DELIVERY
                    and operation['request']['action'] == 'submit'):
                if 'reward_snapshot' in operation:
                    raise ValueError('Multiple guild reward pets')
                if operation['quest'] == 143:
                    reward_snapshot = project_removal(operation['snapshot'], body, t)
                else:
                    reward_snapshot = project_reward(operation['snapshot'], body, t, operation['quest'])
            level_projection = None
            if body[0] in (0xb8, 0x46) and 'growth' in operation['request']['expected']:
                role, points = operation.get('level_projection', (operation['role'], operation['points']))
                if body[0] == 0xb8:
                    notice = player_growth_notice(body)
                    if not notice:
                        raise ValueError('Unexpected pet level')
                    role = dict(role, **notice)
                else:
                    points = skill_points(body)
                level_projection = role, points
            self._quest_action_continuity(operation, quests, reward_snapshot=reward_snapshot,
                                          level_projection=level_projection, **applied)
            if reward_snapshot is not None and body[0] == 0x67:
                applied['pet_projection'] = reward_snapshot['records'][f'1:{body[2]}']['projection']
            if body[0] == 0xa7:
                token = operation['dialog_result']
                flow = operation['context'][5]
                if (token is None or token[0] != t
                        or flow.requests.get(operation['request']['request_id']) is not token[1]
                        or not strict_equal(token[1], token[2])):
                    raise ValueError('Unattributed quest dialog')
            outcome = operation['pure'].observe(body, sequence=t, **applied)
        except (ValueError, KeyError, TypeError):
            self._finish_quest_action(operation, 'conflict')
            self._recover_quest_action(operation)
            return
        operation.update(sequence=t, observed_quests=quests)
        if level_projection is not None:
            operation['level_projection'] = level_projection
        if reward_snapshot is not None:
            operation['reward_snapshot'] = reward_snapshot
        if outcome is not None:
            # These selectors return no values after StartQuest. Settle only
            # the reserved request checked above, without manufacturing A7.
            silent = (outcome == 'confirmed' and operation['quest'] in SILENT_ACCEPT
                      and operation['request']['action'] == 'accept')
            if silent:
                flow, request = operation['context'][5], operation['dialog_request']
                flow.requests[request['request_id']] = dict(request, status='quest_log')
                flow.pending = None
                flow.close()
            self._finish_quest_action(operation, outcome)
            if silent:
                self.publish_dialog()
            if outcome in ('conflict', 'unconfirmed'):
                self._recover_quest_action(operation)
        else:
            self._update_quest_action(operation)

    def _observe_quest_action_terminal(self, body, t):
        # Stable receipts never suppress the host's authoritative projection.
        # Keep a small target-log watch after a known refusal/success. Other
        # normal post-operation assets are free to change (e.g. bead pickup).
        operation = self._quest_action_watch
        if (not self._quest_action_operation_current(operation) or type(t) is not int
                or t <= operation['sequence'] or not isinstance(body, (bytes, bytearray))
                or not body or body[0] != 0x42):
            return
        try:
            row = parse_quest_update(body)
            quest = str(operation['quest'])
            if str(row['quest']) != quest:
                return
            if not strict_equal(self.world['quests'].get(quest), operation['observed_quests'].get(quest)):
                raise ValueError('Late contradictory quest update')
        except (ValueError, KeyError, TypeError):
            self._recover_quest_action(operation)

    def check_quest_action_continuity(self):
        operation = self.quest_action_pending
        if not self._quest_action_operation_current(operation) or not operation['write_started']:
            return
        try:
            self._quest_action_continuity(operation, operation['observed_quests'])
        except (ValueError, KeyError, TypeError):
            self._finish_quest_action(operation, 'conflict')
            self._recover_quest_action(operation)

    def observe_skill_learning_dialog(self, result=None):
        super().observe_skill_learning_dialog(result)
        self.observe_quest_action_dialog(result)

    def observe_skill_learning(self, body, t):
        super().observe_skill_learning(body, t)
        self.observe_quest_action(body, t)

    def check_skill_learning_continuity(self):
        super().check_skill_learning_continuity()
        self.check_quest_action_continuity()
