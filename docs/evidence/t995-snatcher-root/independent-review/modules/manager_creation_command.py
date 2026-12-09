"""One pure creation command for one Manager lifetime; no socket ownership.

The owner authorizes creation, checks the live lobby/draft/empty slot under its
request lock, calls mark_sending immediately before the actual write, and feeds
05 then a newly received, parsed 02 from its sole reader. No retry is possible
on this object, including after a known rejection. A new lobby is owner policy.
"""
import asyncio
from copy import deepcopy
import inspect

from character_creation_intent import CharacterCreationIntent


class ManagerCreationCommand:
    def __init__(self, epoch, selection_id, *, on_change=None):
        if (type(epoch) is not int or epoch < 0
                or type(selection_id) is not int or selection_id < 1):
            raise ValueError('无效创建命令会话')
        if (on_change is not None
                and (not callable(on_change) or inspect.iscoroutinefunction(on_change))):
            raise ValueError('创建状态回调必须为同步函数')
        self._epoch = epoch
        self._selection_id = selection_id
        self._on_change = on_change
        self._wake = asyncio.Event()
        self._intent = None
        self._snapshot = None
        self._future = None
        self._active = True
        self._sent = False
        self._phase = 'idle'
        self._notifying = False

    @property
    def wake(self):
        return self._wake

    @property
    def payload(self):
        return None if self._intent is None else self._intent.payload

    @property
    def active(self):
        return self._active

    @property
    def pending(self):
        return self._future is not None and not self._future.done()

    @property
    def sent(self):
        return self._sent

    @property
    def needs_list(self):
        return self._active and self._phase == 'awaiting_list'

    def public(self):
        """Independent state; created_unverified and listed never mean saved."""
        state = (deepcopy(self._snapshot) if self._snapshot is not None else
                 dict(epoch=self._epoch, selection_id=self._selection_id, status='idle'))
        if not self._sent and self._phase in ('closed', 'failed'):
            state['status'] = 'cancelled'
        state.update(phase=self._phase, sent=self._sent, active=self._active)
        return state

    def _context(self, epoch, selection_id):
        if (type(epoch) is not int or type(selection_id) is not int
                or epoch != self._epoch or selection_id != self._selection_id):
            raise ValueError('创建命令会话已变化')

    def _identity(self, intent, epoch, selection_id):
        # Stale callbacks cannot poison an otherwise current command/future.
        self._context(epoch, selection_id)
        if self._intent is None or intent is not self._intent:
            raise ValueError('创建意图不属于当前命令')
        if self._notifying:
            raise ValueError('创建回调不能重入命令')

    def _require_phase(self, phase):
        if self._notifying or not self._active or self._phase != phase:
            raise ValueError('创建命令响应或发送顺序无效')
        if self._intent.public() != self._snapshot:
            raise ValueError('创建意图已被命令外部改变')

    def _finish_unconfirmed(self):
        if self._intent is not None and self._sent:
            self._intent.finish_unconfirmed()
            self._snapshot = self._intent.public()

    def _fail(self, error):
        self._active = False
        self._wake.set()
        if self.pending:
            self._finish_unconfirmed()
            self._phase = 'failed'
            self._future.set_exception(error)
            return True
        return False

    def _publish(self):
        if self._on_change is None:
            return
        self._notifying = True
        try:
            returned = self._on_change(self.public())
            if inspect.isawaitable(returned):
                if inspect.iscoroutine(returned):
                    returned.close()
                raise ValueError('创建状态回调不能返回异步任务')
        finally:
            self._notifying = False

    def _changed(self):
        try:
            self._publish()
        except (Exception, asyncio.CancelledError) as error:
            # Do not recursively invoke the broken callback. Both the owner
            # and independent waiters receive this failure; no pending leak.
            self._fail(error)
            raise

    def queue(self, intent, epoch, selection_id):
        """Accept exactly one prepared original intent for this Manager."""
        self._context(epoch, selection_id)
        if not self._active or self._intent is not None or self._notifying:
            raise ValueError('此Manager已接受创建意图或已结束')
        if type(intent) is not CharacterCreationIntent:
            raise ValueError('创建命令需要已验证意图')
        snapshot = intent.public()
        if (snapshot['status'] != 'prepared' or snapshot['epoch'] != self._epoch
                or snapshot['selection_id'] != self._selection_id):
            raise ValueError('创建意图已提交或会话已变化')
        future = asyncio.get_running_loop().create_future()
        # Observe failures even if all HTTP waiters disappear. Awaiting still
        # raises the same exception; the private future is never exposed.
        future.add_done_callback(lambda done: None if done.cancelled() else done.exception())
        self._intent = intent
        self._snapshot = snapshot
        self._future = future
        self._phase = 'queued'
        self._wake.set()
        self._changed()

    async def wait(self, intent, epoch, selection_id):
        """HTTP cancellation/timeout affects only this shielded waiter."""
        self._identity(intent, epoch, selection_id)
        result = await asyncio.shield(self._future)
        self._identity(intent, epoch, selection_id)
        return deepcopy(result)

    def mark_sending(self, intent, epoch, selection_id):
        """Owner must perform live write guards before this synchronous call."""
        self._identity(intent, epoch, selection_id)
        try:
            self._require_phase('queued')
            self._intent.begin(epoch, selection_id)
            self._sent = True
            self._snapshot = self._intent.public()
            self._phase = 'awaiting_result'
            self._wake.clear()
            self._changed()
        except (Exception, asyncio.CancelledError) as error:
            if self._fail(error):
                self._changed()
            raise

    def accept_result(self, body, intent, epoch, selection_id):
        self._identity(intent, epoch, selection_id)
        try:
            self._require_phase('awaiting_result')
            outcome = self._intent.observe(body, epoch, selection_id)
            self._snapshot = self._intent.public()
            self._phase = 'awaiting_list' if outcome == 'created_unverified' else 'completed'
            self._changed()
            if self._phase == 'completed':
                self._future.set_result(self.public())
            return self.public()
        except (Exception, asyncio.CancelledError) as error:
            if self._fail(error):
                self._changed()
            raise

    def accept_list(self, rows, intent, epoch, selection_id):
        """Feed the complete subsequent 02, parsed by the owner's sole reader."""
        self._identity(intent, epoch, selection_id)
        try:
            self._require_phase('awaiting_list')
            matched = self._intent.observe_list(rows, epoch, selection_id)
            self._snapshot = self._intent.public()
            if not matched:
                raise ValueError('创建后02列表未包含原意图角色')
            self._phase = 'completed'
            self._changed()
            self._future.set_result(self.public())
            return self.public()
        except (Exception, asyncio.CancelledError) as error:
            if self._fail(error):
                self._changed()
            raise

    def close(self):
        """Owner close/cancellation: settle, never resend or cancel the future."""
        if self._notifying:
            raise ValueError('创建回调不能重入命令')
        if not self._active:
            return
        self._active = False
        self._wake.set()
        if self.pending:
            self._finish_unconfirmed()
            self._phase = 'closed'
            self._changed()
            self._future.set_result(self.public())
        elif self._intent is None:
            self._phase = 'closed'

    def timeout(self):
        """Owner deadline, distinct from an individual HTTP wait timeout."""
        if self._notifying:
            raise ValueError('创建回调不能重入命令')
        if self.pending:
            self._fail(TimeoutError('创建命令等待超时，不能重发'))
            self._changed()
