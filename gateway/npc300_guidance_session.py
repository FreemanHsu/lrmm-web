"""NPC300 finite guidance session; no projection, policy or inferred rewards.

The host projects every packet first, then calls the existing learning hooks.
Those hooks delegate to their parent and to this adapter. Old client callbacks
must already be filtered by the host. Recovery aborts only the captured zone.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from movement_guard import reported_near
from pet_summon_session import SAFE_INTEGER, strict_equal
from npc300_guidance import GuidanceIntent, request
from quest_handoff_session import QuestHandoffSession
from quest_state import parse_quest_update

SEND_TIMEOUT = REPLY_TIMEOUT = 3
FIELDS = {'epoch', 'request_id', 'npc_key', 'expected_resource', 'revision', 'action', 'expected'}
CHOICES = {'check_passage': 2, 'ask_guidance': 32}


class NPC300GuidanceSession(QuestHandoffSession):
    def init_shop_purchase(self):
        self.npc300_guidance_pending = None
        self.npc300_guidance_requests = {}
        self.npc300_guidance_operation = None
        self._npc300_guidance_history = None
        self._npc300_guidance_character = None
        self._npc300_guidance_context = None
        self._npc300_guidance_uncertain = False
        self._npc300_guidance_watch = None
        self._npc300_guidance_menu = None
        self._npc300_guidance_menu_request = None
        self._npc300_guidance_last_view = None
        self._npc300_idle_owner = None
        super().init_shop_purchase()

    def _npc300_guidance_owned(self, context):
        return (context is not None and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3])

    def _npc300_guidance_current(self, context):
        return (self._npc300_guidance_owned(context) and self._npc300_guidance_context is context
                and self.entry_generation == context[4] and self.dialog_session is context[5])

    def _npc300_guidance_operation_current(self, operation):
        return (operation is not None and self._npc300_guidance_current(operation['context'])
                and self.owner_pet_context is operation['owner_context'] and self._owner_pet_current()
                and self._learning_character() == operation['character'])

    def reset_shop_purchase_entry(self):
        self.invalidate_npc300_guidance()
        super().reset_shop_purchase_entry()
        self._npc300_guidance_uncertain = False
        self._npc300_guidance_context = (self.epoch, self.client, self.world,
            getattr(self.client, 'zone', None), self.entry_generation, self.dialog_session)
        self.npc300_guidance_operation = (
            dict(deepcopy(self._npc300_guidance_history), prior_session=True)
            if self._npc300_guidance_history is not None
            and self._learning_character() == self._npc300_guidance_character else None)

    def invalidate_shop_purchase(self):
        self.invalidate_npc300_guidance()
        super().invalidate_shop_purchase()

    def invalidate_npc300_guidance(self):
        operation = self.npc300_guidance_pending
        if operation is not None:
            self._finish_npc300_guidance(operation, 'unconfirmed')
            # Phase revocation can precede this hook. Preserve the sealed receipt
            # in its old world and history, never publish it into a new world.
            if self._npc300_guidance_owned(operation['context']):
                self.npc300_guidance_operation = deepcopy(operation['receipt']['result'])
                self._publish_npc300_guidance()
            if self.npc300_guidance_pending is operation:
                self._npc300_guidance_history = deepcopy(operation['receipt']['result'])
                self._npc300_guidance_character = operation['character']
                self.npc300_guidance_pending = None
        self._npc300_guidance_context = None
        self._npc300_guidance_watch = None
        self._npc300_guidance_menu = self._npc300_guidance_menu_request = None

    def invalidate_npc300_guidance_npc(self, key):
        """Host calls before its generic dialog-empty early return on removal."""
        operation = self.npc300_guidance_pending
        if operation is not None and operation['request']['npc_key'] == key:
            self._finish_npc300_guidance(operation, 'unconfirmed')
            self._recover_npc300_guidance(operation)
        for attr in ('_npc300_guidance_menu', '_npc300_guidance_menu_request'):
            binding = getattr(self, attr)
            if binding is not None and key == f"5:{binding['entity']['id']}":
                setattr(self, attr, None)
        self._publish_npc300_guidance()

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        if self._npc300_guidance_uncertain or (self.npc300_guidance_pending is not None
                and self._npc300_idle_owner is not self.npc300_guidance_pending):
            raise ValueError('请等待卡勒尼咨询结果重新同步；不要重复提交')

    def check_skill_idle(self):
        super().check_skill_idle()
        if self._npc300_guidance_uncertain or (self.npc300_guidance_pending is not None
                and self._npc300_idle_owner is not self.npc300_guidance_pending):
            raise ValueError('请等待卡勒尼咨询结果重新同步')

    def _npc300_guidance_entity(self, key, frozen=None):
        entity = self.world['entities'].get(key)
        if (type(key) is not str or type(entity) is not dict
                or type(entity.get('id')) is not int or not 0 <= entity['id'] <= 63
                or key != f"5:{entity['id']}" or type(entity.get('kind')) is not int
                or entity['kind'] != 5 or type(entity.get('resource')) is not int
                or entity['resource'] != 300 or self.world.get('map') != '113'):
            raise ValueError('请选择113当前可见的卡勒尼')
        cell = entity.get('cell')
        if (type(cell) is not list or len(cell) != 2
                or any(type(n) is not int or not 0 <= n <= 255 for n in cell)
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or not reported_near(self.latest.get(0), cell, 16, self.flags, self.width, self.height)
                or frozen is not None and (entity is not frozen['entity'] or cell != frozen['cell'])):
            raise ValueError('请靠近卡勒尼并等待服务器位置确认')
        return entity

    def _npc300_guidance_snapshot(self, operation=None):
        if not self._npc300_guidance_current(self._npc300_guidance_context):
            raise ValueError('请等待当前咨询会话同步')
        # Exempt only this exact owner synchronously around inherited gates.
        prior_owner = self._npc300_idle_owner
        self._npc300_idle_owner = operation
        try:
            self.check_shop_idle()
            frozen = self._quest_action_snapshot(operation)
            self.check_storage_idle()
        finally:
            self._npc300_idle_owner = prior_owner
        owner, motion = self.world['player'], self.latest.get(0)
        if (self.world.get('map') != '113' or type(owner.get('hp')) is not int
                or owner['hp'] <= 0 or type(owner.get('status', 0)) is not int
                or owner.get('status', 0) != 0 or type(motion) is not dict
                or motion.get('position_valid') is not True
                or type(motion.get('cell')) is not list or len(motion['cell']) != 2
                or any(type(v) is not int or not 0 <= v <= 255 for v in motion['cell'])
                or motion.get('cell') != motion.get('target')
                or motion.get('position_requires_resync', False) is not False
                or self.motion_proof is not True or self.motion_attack_tainted is not False):
            raise ValueError('请等待存活角色在卡勒尼附近静止同步')
        frozen['position'] = deepcopy(motion['cell'])
        return frozen

    def _npc300_binding_valid(self, binding, *, operation=None):
        if (binding is None or binding['context'] is not self._npc300_guidance_context
                or not self._npc300_guidance_current(binding['context'])
                or binding['owner_context'] is not self.owner_pet_context
                or binding['character'] != self._learning_character()):
            raise ValueError('咨询菜单所属角色或代次已变化')
        self._npc300_guidance_entity(f"5:{binding['entity']['id']}", binding)
        actual = self._npc300_guidance_snapshot(operation)
        if not strict_equal(actual, binding['frozen']):
            raise ValueError('咨询菜单完整前像已变化')
        return actual

    def _npc300_guidance_candidate(self):
        if self.npc300_guidance_pending is not None or self._npc300_guidance_uncertain:
            raise ValueError('咨询仍未确认')
        binding = self._npc300_guidance_menu
        try:
            frozen = self._npc300_binding_valid(binding)
            flow, menu = self.dialog_session, self.dialog_session.dialog
            if (flow.pending is not None or flow.uncertain or type(menu) is not dict
                    or menu is not binding['menu'] or not strict_equal(menu, binding['menu_copy'])
                    or type(menu.get('revision')) is not int or menu['revision'] < 1
                    or menu['revision'] != flow.revision or menu.get('resource') != 300
                    or type(menu.get('options')) is not list):
                raise ValueError('请重新打开卡勒尼当前菜单')
            choice = 2 if binding['request']['choice'] == 1 else 32
            if len(menu['options']) != 1 or menu['options'][0].get('id') != choice:
                raise ValueError('当前菜单没有唯一咨询操作')
            action = next(action for action, value in CHOICES.items() if value == choice)
            entity = self._npc300_guidance_entity(f"5:{menu['npc']}", binding)
            expected = dict(quests=frozen['quests'], gold=frozen['role']['gold'], inventory=frozen['inventory'])
            GuidanceIntent('candidate', action, expected, npc=entity['id'], sequence=self.skill_rx_seq)
            return dict(epoch=self.epoch, npc_key=f"5:{entity['id']}", expected_resource=300,
                        revision=menu['revision'], action=action, expected=expected), frozen, entity
        except (ValueError, KeyError, TypeError):
            # An observed ABA cannot revive a candidate when values revert.
            self._npc300_guidance_menu = None
            raise

    def npc300_guidance_view(self):
        try:
            candidate = self._npc300_guidance_candidate()[0]
        except (ValueError, KeyError, TypeError):
            candidate = None
        result = self.npc300_guidance_operation
        if result is not None and (self._learning_character() != self._npc300_guidance_character
                or result['epoch'] != self.epoch and result.get('prior_session') is not True):
            result = None
        return deepcopy(dict(candidate=candidate, operation=result))

    def _publish_npc300_guidance(self):
        state = self.npc300_guidance_view()
        if not strict_equal(state, self._npc300_guidance_last_view):
            self._npc300_guidance_last_view = deepcopy(state)
            self.emit('npc300_guidance', state=state)

    def _npc300_guidance_public(self, operation):
        return dict(operation['pure'].public(), epoch=operation['context'][0],
                    npc_key=operation['request']['npc_key'], revision=operation['request']['revision'],
                    write_started=operation['write_started'])

    def _update_npc300_guidance(self, operation):
        operation['receipt']['result'] = self._npc300_guidance_public(operation)
        if self._npc300_guidance_operation_current(operation):
            self.npc300_guidance_operation = deepcopy(operation['receipt']['result'])
            self._npc300_guidance_character = operation['character']
            self._publish_npc300_guidance()

    def _finish_npc300_guidance(self, operation, status):
        if operation['receipt']['result']['status'] != 'pending':
            return
        if status in ('conflict', 'unconfirmed'):
            operation['pure'].finish(status)
        self._update_npc300_guidance(operation)
        if self.npc300_guidance_pending is operation and self._npc300_guidance_owned(operation['context']):
            self.npc300_guidance_operation = deepcopy(operation['receipt']['result'])
            self._npc300_guidance_history = deepcopy(operation['receipt']['result'])
            self._npc300_guidance_character = operation['character']
            self.npc300_guidance_pending = None
            self._npc300_guidance_uncertain = status not in ('confirmed', 'reply_observed')
            self._npc300_guidance_watch = operation if status in ('confirmed', 'reply_observed') else None
            self._publish_npc300_guidance()

    def _recover_npc300_guidance(self, operation):
        context = operation['context']
        if (not self._npc300_guidance_current(context)
                or self.npc300_guidance_operation is None
                or self.npc300_guidance_operation['request_id'] != operation['request']['request_id']):
            return
        self._npc300_guidance_uncertain = True
        self.set_phase('reconnecting', reason='NPC300 guidance requires authoritative resync')
        if self._npc300_guidance_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    async def npc300_guidance_action(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != FIELDS
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['revision']) is not int
                    or not 1 <= obj['revision'] <= SAFE_INTEGER
                    or type(obj['expected_resource']) is not int or obj['expected_resource'] != 300
                    or type(obj['action']) is not str or obj['action'] not in CHOICES
                    or type(obj['npc_key']) is not str or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None):
                raise ValueError('无效或过期的任务确认字段')
            obj = deepcopy(obj)
            cached = self.npc300_guidance_requests.get(obj['request_id'])
            if cached is not None:
                if (not strict_equal(cached['intent'], obj)
                        or cached['character'] != self._learning_character()):
                    raise ValueError('任务编号已用于不同确认')
                return deepcopy(cached['result'])
            if not self._npc300_guidance_current(self._npc300_guidance_context):
                raise ValueError('请等待重新入图')
            if (self._npc300_guidance_history is not None
                    and self._npc300_guidance_history['request_id'] == obj['request_id']):
                raise ValueError('历史任务编号不能重新发送')
            if len(self.npc300_guidance_requests) >= 256:
                raise ValueError('本会话任务请求已达上限')
            self.check_shop_idle()
            candidate, frozen, entity = self._npc300_guidance_candidate()
            if not strict_equal(candidate, {k: v for k, v in obj.items() if k != 'request_id'}):
                raise ValueError('任务菜单或完整资产已变化，请重新选择')
            pure = GuidanceIntent(obj['request_id'], obj['action'], obj['expected'],
                                     npc=entity['id'], sequence=self.skill_rx_seq)
            flow = self.dialog_session
            result, send = flow.request(obj['request_id'], entity['id'], obj['expected_resource'],
                                        CHOICES[obj['action']], obj['revision'])
            if not send:
                raise ValueError('NPC编号已使用，请重新选择')
            receipt = dict(intent=deepcopy(obj), result=None, character=self._learning_character())
            operation = dict(frozen, pure=pure, request=obj, receipt=receipt,
                context=self._npc300_guidance_context, owner_context=self.owner_pet_context,
                character=self._learning_character(), entity=entity, cell=list(entity['cell']),
                write_started=False, sequence=self.skill_rx_seq, dialog_result=None,
                observed_quests=deepcopy(frozen['quests']),
                menu_binding=self._npc300_guidance_menu,
                flow_pending=flow.pending, flow_request=flow.requests[obj['request_id']])
            receipt['result'] = self._npc300_guidance_public(operation)
            self._npc300_guidance_menu = None
            self.npc300_guidance_pending = operation
            self.npc300_guidance_requests[obj['request_id']] = receipt
            self._update_npc300_guidance(operation)
            self.publish_dialog(result)

            def guard():
                if (operation['write_started'] or not self._npc300_guidance_operation_current(operation)
                        or self.npc300_guidance_pending is not operation):
                    return False
                try:
                    actual = self._npc300_guidance_snapshot(operation)
                    if any(not strict_equal(actual[k], operation[k]) for k in actual):
                        raise ValueError('Quest preimage changed')
                    self._npc300_guidance_entity(obj['npc_key'], operation)
                    if (flow.pending is None or flow.pending.get('closed') is not False
                            or flow.revision != obj['revision']
                            or not strict_equal(flow.requests.get(obj['request_id']), result)
                            or flow.pending.get('request_id') != obj['request_id']):
                        raise ValueError('Quest menu changed before write')
                    binding = operation['menu_binding']
                    if (flow.pending is not operation['flow_pending']
                            or flow.requests.get(obj['request_id']) is not operation['flow_request']
                            or binding['owner_context'] is not self.owner_pet_context
                            or binding['character'] != self._learning_character()
                            or not strict_equal(binding['menu'], binding['menu_copy'])):
                        raise ValueError('Guidance menu ownership changed')
                    if not pure.mark_write_started(sequence=self.skill_rx_seq):
                        raise ValueError('Guidance write reservation already consumed')
                except (ValueError, KeyError, TypeError):
                    return False
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                self._npc300_guidance_watch = None
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(
                    request(entity['id'], obj['action']), guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self._finish_npc300_guidance(operation, 'unconfirmed')
                    self._recover_npc300_guidance(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._npc300_guidance_operation_current(operation):
                self._finish_npc300_guidance(operation, 'unconfirmed')
            if (self.npc300_guidance_pending is operation
                    and self._npc300_guidance_operation_current(operation)):
                self._update_npc300_guidance(operation)
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if (self._npc300_guidance_operation_current(operation)
                            and receipt['result']['status'] == 'pending'):
                        self._finish_npc300_guidance(operation, 'unconfirmed')
                        self._recover_npc300_guidance(operation)
                self.task(expire())
            return deepcopy(receipt['result'])

    def observe_npc300_guidance_dialog(self, result=None):
        operation = self.npc300_guidance_pending
        if (not self._npc300_guidance_operation_current(operation) or result is None
                or result.get('request_id') != operation['request']['request_id']):
            self._observe_npc300_guidance_menu(result)
            self._publish_npc300_guidance()
            return
        flow = operation['context'][5]
        authoritative = flow.requests.get(result['request_id'])
        if (operation['write_started'] and result.get('status') in ('received', 'closed')
                and strict_equal(authoritative, result) and flow.pending is None
                and result.get('npc') == operation['entity']['id'] and result.get('resource') == operation['request']['expected_resource']
                and result.get('choice') == CHOICES[operation['request']['action']]
                and result.get('requested_revision') == operation['request']['revision']
                and ((result['status'] == 'received'
                      and flow.revision == operation['request']['revision'] + 1
                      and operation['flow_pending'].get('closed') is False)
                     or (result['status'] == 'closed'
                         and flow.revision >= operation['request']['revision'] + 2
                         and operation['flow_pending'].get('closed') is True))):
            operation['dialog_result'] = (self.skill_rx_seq, authoritative, deepcopy(result))
        elif result.get('status') == 'unconfirmed' and strict_equal(authoritative, result):
            self._finish_npc300_guidance(operation, 'unconfirmed')
            self._recover_npc300_guidance(operation)

    def _observe_npc300_guidance_menu(self, result):
        """Bind actual read1->2 or current read12->32 request/reply pairs."""
        flow = self.dialog_session
        if not self._npc300_guidance_current(self._npc300_guidance_context):
            self._npc300_guidance_menu = self._npc300_guidance_menu_request = None
            return
        if result is None:
            if flow.dialog is None:
                self._npc300_guidance_menu = None
            return
        try:
            if (result.get('choice') not in (1, 12) or result.get('resource') != 300
                    or not strict_equal(flow.requests.get(result['request_id']), result)):
                raise ValueError('Unowned guidance read')
            if result.get('status') == 'pending':
                if (flow.pending is None or flow.pending['request_id'] != result['request_id']
                        or result['choice'] == 1 and result['requested_revision'] is not None
                        or result['choice'] == 12 and result['requested_revision'] != flow.revision):
                    raise ValueError('Invalid current guidance read')
                entity = self._npc300_guidance_entity(f"5:{result['npc']}")
                read = dict(context=self._npc300_guidance_context, owner_context=self.owner_pet_context,
                    character=self._learning_character(), entity=entity, cell=list(entity['cell']),
                    request=deepcopy(result), revision=flow.revision)
                read['frozen'] = self._npc300_guidance_snapshot(read)
                self._npc300_guidance_menu = None
                self._npc300_guidance_menu_request = read
            elif result.get('status') == 'received':
                read, menu = self._npc300_guidance_menu_request, flow.dialog
                if (read is None or not strict_equal(dict(read['request'], status='received'), result)
                        or menu is None or menu['request_id'] != result['request_id']
                        or menu['revision'] != flow.revision or flow.revision != read['revision'] + 1):
                    raise ValueError('Noncurrent guidance menu reply')
                self._npc300_binding_valid(read)
                self._npc300_guidance_menu = dict(read, menu=menu, menu_copy=deepcopy(menu))
                self._npc300_guidance_menu_request = None
            else:
                raise ValueError('Closed guidance read')
        except (ValueError, KeyError, TypeError):
            self._npc300_guidance_menu = self._npc300_guidance_menu_request = None

    def _npc300_guidance_continuity(self, operation, quests):
        actual = self._npc300_guidance_snapshot(operation)
        self._npc300_guidance_entity(operation['request']['npc_key'], operation)
        for key, value in actual.items():
            if not strict_equal(value, quests if key == 'quests' else operation[key]):
                raise ValueError('Unexpected guidance asset or owner change')

    def observe_npc300_guidance(self, body, t):
        operation = self.npc300_guidance_pending
        if (not self._npc300_guidance_operation_current(operation) or not operation['write_started']
                or type(t) is not int or t <= operation['sequence']):
            self._observe_npc300_guidance_terminal(body, t)
            self._publish_npc300_guidance()
            return
        failure = 'unconfirmed'
        try:
            if not isinstance(body, (bytes, bytearray)) or not body:
                raise ValueError('Invalid guidance observation')
            # A new full table never provides an ACK for the captured write.
            if body[0] == 0x43:
                self._finish_npc300_guidance(operation, 'unconfirmed')
                self._recover_npc300_guidance(operation)
                return
            quests = deepcopy(operation['observed_quests'])
            if body[0] == 0x42:
                row = parse_quest_update(body)
                failure = 'conflict'
                key, before = str(row['quest']), operation['quests']
                allowed = ({q: 2 for q in ('165', '167') if before.get(q) == 1}
                    if operation['request']['action'] == 'check_passage'
                    else {'165': 1} if before.get('165') != 1 else {})
                if key not in allowed or row['state'] != allowed[key]:
                    raise ValueError('Unexpected guidance transition')
                quests[key] = row['state']
            # Only this actual 42 advances the expected applied table.
            failure = 'conflict'
            self._npc300_guidance_continuity(operation, quests)
            if body[0] == 0xa7:
                token, flow = operation['dialog_result'], operation['context'][5]
                if (token is None or token[0] != t
                        or flow.requests.get(operation['request']['request_id']) is not token[1]
                        or not strict_equal(token[1], token[2])):
                    raise ValueError('Unattributed guidance dialog')
            # The pure parser rejects malformed fresh input atomically. It
            # cannot provide evidence; seal uncertainty rather than infer it.
            failure = 'unconfirmed'
            outcome = operation['pure'].observe(body, sequence=t)
        except (ValueError, KeyError, TypeError):
            self._finish_npc300_guidance(operation, failure)
            self._recover_npc300_guidance(operation)
            return
        operation.update(sequence=t, observed_quests=quests)
        if outcome is not None:
            self._finish_npc300_guidance(operation, outcome)
            if outcome in ('conflict', 'unconfirmed'):
                self._recover_npc300_guidance(operation)
        else:
            self._update_npc300_guidance(operation)

    def _observe_npc300_guidance_terminal(self, body, t):
        # Read1/read12 cannot alter these targets. Keep this watch through those
        # menus; only the next validated write's actual guard retires it.
        operation = self._npc300_guidance_watch
        if (not self._npc300_guidance_operation_current(operation) or type(t) is not int
                or t <= operation['sequence'] or not isinstance(body, (bytes, bytearray))
                or not body or body[0] != 0x42):
            return
        try:
            row = parse_quest_update(body)
            targets = ('165', '167') if operation['request']['action'] == 'check_passage' else ('165',)
            key = str(row['quest'])
            if key not in targets:
                return
            if (not strict_equal(row['state'], operation['observed_quests'].get(key))
                    or not strict_equal(self.world['quests'].get(key), operation['observed_quests'].get(key))):
                raise ValueError('Late contradictory guidance update')
        except (ValueError, KeyError, TypeError):
            self._recover_npc300_guidance(operation)

    def check_npc300_guidance_continuity(self):
        operation = self.npc300_guidance_pending
        if operation is not None and self._npc300_guidance_current(operation['context']):
            try:
                if not self._npc300_guidance_operation_current(operation):
                    raise ValueError('Guidance owner identity changed')
                self._npc300_guidance_continuity(operation, operation['observed_quests'])
            except (ValueError, KeyError, TypeError):
                # Also revoke changes observed while send_guarded is queued,
                # before actual write: reverting later must not revive it.
                self._finish_npc300_guidance(operation,
                    'conflict' if operation['write_started'] else 'unconfirmed')
                self._recover_npc300_guidance(operation)
        # Persistently revoke an observed pre-write ABA.
        for attr in ('_npc300_guidance_menu', '_npc300_guidance_menu_request'):
            binding = getattr(self, attr)
            if binding is not None:
                try:
                    self._npc300_binding_valid(binding, operation=binding if attr.endswith('_request') else None)
                except (ValueError, KeyError, TypeError):
                    setattr(self, attr, None)
        self._publish_npc300_guidance()

    def observe_skill_learning_dialog(self, result=None):
        super().observe_skill_learning_dialog(result)
        self.observe_npc300_guidance_dialog(result)

    def observe_skill_learning(self, body, t):
        super().observe_skill_learning(body, t)
        self.observe_npc300_guidance(body, t)

    def check_skill_learning_continuity(self):
        super().check_skill_learning_continuity()
        self.check_npc300_guidance_continuity()
