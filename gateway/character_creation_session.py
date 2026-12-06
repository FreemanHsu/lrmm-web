"""Owner-scoped creation adapter; transport remains the sole Manager reader.

Request IDs are retained in memory. The optional fixed-path journal guards
ambiguous outcomes across restarts; listed still does not establish DB saving.
"""
import asyncio
from copy import deepcopy

from character_creation_request import build_creation_intent
from character_name_policy import load_policy


def _ambiguous(state):
    return (state is not None and state.get('sent') is True
            and (state.get('status') in ('pending', 'unconfirmed')
                 or (state.get('status') == 'created_unverified'
                     and state.get('listed') is not True)))


class CreationNotSubmitted(ValueError):
    """Pure validation failed before reserving a Manager or sending05."""


class CharacterCreationSession:
    def init_character_creation(self, creation_policy, creation_journal=None):
        self.creation_policy = creation_policy
        self.creation_operation = None
        self.creation_previous = None
        self.creation_last_result = None
        self.creation_unavailable = False
        self._creation_journal = None
        self._creation_owner = None
        self._creation_request_ids = set()
        if creation_journal is not None:
            from character_creation_journal import CreationJournal
            try:
                self._creation_journal = CreationJournal(creation_journal)
                previous = self._creation_journal.public()
                if previous is not None:
                    # Persisted watermarks prevent an old browser identity from
                    # becoming current again after a gateway restart.
                    self.epoch = max(self.epoch, previous['epoch'])
                    self._character_selection_serial = max(self._character_selection_serial, previous['selection_id'])
                    self._creation_request_ids.add(previous['request_id'])
                    self._remember_creation_unknown(previous)
                    if previous['status'] == 'created_unverified' and previous['listed']:
                        self.creation_last_result = deepcopy(previous)
            except (OSError, ValueError):
                # A damaged creation record cannot stop ordinary character
                # selection. It does prevent new creation until reconciled.
                self.creation_unavailable = True

    def creation_summary(self):
        return dict(creation_previous=deepcopy(self.creation_previous),
                    creation_last_result=deepcopy(self.creation_last_result),
                    creation_unavailable=self.creation_unavailable)


    def _creation_current(self, owner):
        context = owner['context']
        return (self._creation_owner is owner
                and self._character_selection_current(context)
                and not context[4].done())

    def _creation_write_guard(self, owner):
        return (self._creation_current(owner)
                and self._creation_templates is owner['templates']
                and self._creation_templates == owner['template_snapshot']
                and self._creation_templates['status'] == 'ready'
                and owner['context'][3] == owner['characters'])

    def _remember_creation_unknown(self, state):
        if _ambiguous(state) and self.creation_previous is None:
            previous = deepcopy(state)
            if previous['status'] == 'pending':
                previous['status'] = 'unconfirmed'
            self.creation_previous = previous

    def _creation_changed(self, owner, state):
        # queue() publishes synchronously, before it returns its command.
        self._creation_request_ids.add(owner['request_id'])
        if not self._creation_current(owner):
            return
        if self._creation_journal is not None:
            try:
                # queued and pending are durable before Connection.write;
                # any exception aborts the coordinator and prevents that write.
                self._creation_journal.record(state)
            except (OSError, ValueError):
                self.creation_unavailable = True
                raise
        owner['state'] = deepcopy(state)
        self.creation_operation = deepcopy(state)
        if state.get('status') == 'unconfirmed' or state.get('phase') in ('failed', 'closed'):
            self._remember_creation_unknown(state)
        selection = deepcopy(self.character_selection)
        if selection is not None:
            selection['creation_operation'] = deepcopy(state)
            selection.update(self.creation_summary())
            self.character_selection = selection
            self.emit('character_selection', selection=deepcopy(selection))

    def invalidate_character_creation(self):
        owner = self._creation_owner
        if owner is not None:
            command = owner['command']
            state = command.public() if command is not None else owner['state']
            self._remember_creation_unknown(state)
            if state is not None and state.get('status') == 'created_unverified' and state.get('listed') is True:
                self.creation_last_result = deepcopy(state)
        self._creation_owner = None
        self.creation_operation = None
        # The caller invalidates selection next. Never close/cancel its reader,
        # command, HTTP waiters, or a replacement selection from this method.

    def creation_blocks_selection(self, context):
        owner = self._creation_owner
        if owner is None or owner['context'] is not context:
            return False
        state = owner['state']
        if state is None:
            return True
        # Even a matching new 02 must replace the old selection before choosing.
        return state.get('status') not in ('name_taken', 'slot_occupied', 'cancelled')

    async def create_character(self, obj):
        async with self.request_lock:
            context = self._character_selection_context
            if (not self._character_selection_current(context) or context[4].done()):
                raise ValueError('角色创建会话已变化或已提交选角')
            templates = self._creation_templates
            if templates is None or templates.get('status') != 'ready':
                raise ValueError('角色创建需要当前Manager的完整模板')
            if self.creation_unavailable:
                raise CreationNotSubmitted('创建记录暂不可用，请先核对本地记录')
            if self.creation_previous is not None:
                raise ValueError('此前创建结果未明，不能再次创建，请先核对原结果')
            if self._creation_owner is not None:
                raise ValueError('此Manager已接受创建意图，不能重复创建')
            if type(obj) is dict and type(obj.get('request_id')) is str and obj['request_id'] in self._creation_request_ids:
                raise ValueError('角色创建请求身份已使用，不能重发')
            try:
                policy = load_policy(self.creation_policy)
                intent = build_creation_intent(obj, epoch=context[0], selection_id=context[2],
                                               characters=context[3],
                                               templates=templates['templates'], policy=policy)
            except ValueError as error:
                raise CreationNotSubmitted(str(error)) from None
            request_id = intent.public()['request_id']
            if request_id in self._creation_request_ids:
                raise ValueError('角色创建请求身份已使用，不能重发')
            owner = dict(context=context, command=None, state=None, request_id=request_id,
                         templates=templates, template_snapshot=deepcopy(templates),
                         characters=deepcopy(context[3]))
            self._creation_owner = owner
            try:
                command = context[1].queue_selection_creation(
                    intent, on_change=lambda state: self._creation_changed(owner, state),
                    guard=lambda: self._creation_write_guard(owner))
            except BaseException:
                if owner['state'] is None and self._creation_owner is owner:
                    self._creation_owner = None
                raise
            owner['command'] = command
            self._creation_request_ids.add(request_id)
            waiter = asyncio.create_task(command.wait(intent, context[0], context[2]))
            waiter.add_done_callback(lambda done: None if done.cancelled() else done.exception())
        # Losing the HTTP connection cannot cancel the Manager-owned intention.
        result = await asyncio.shield(waiter)
        async with self.request_lock:
            if not self._creation_current(owner) or owner['command'] is not command:
                raise ValueError('角色创建结果属于此前选角，请同步当前状态')
            return deepcopy(result)
