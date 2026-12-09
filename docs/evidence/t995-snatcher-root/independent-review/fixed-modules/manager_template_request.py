"""A read-only 03 request owned by one live Manager selection loop.

The loop is the sole socket reader. Cancelling an HTTP waiter never cancels
that reader or reissues 03. No creation request is encoded here.
"""
import asyncio
import copy

from character_creation import parse_creation_templates


class ManagerTemplateRequest:
    def __init__(self):
        self.active = True
        self.wake = asyncio.Event()
        self.future = None
        self.sent = False
        self.result = None

    @property
    def pending(self):
        return self.future is not None and not self.future.done()

    async def get(self):
        if not self.active:
            raise ValueError('角色选择连接已结束')
        if self.result is not None:
            return copy.deepcopy(self.result)
        if self.future is None:
            self.future = asyncio.get_running_loop().create_future()
            self.wake.set()
        # Multiple local consumers share one read-only request. A cancelled
        # HTTP handler cannot discard the already sent protocol response.
        return copy.deepcopy(await asyncio.shield(self.future))

    def accept(self, body):
        if not self.active or not self.sent or not self.pending:
            raise ValueError('未请求或重复的角色模板响应')
        result = parse_creation_templates(body)
        self.result = result
        self.future.set_result(copy.deepcopy(result))

    def close(self):
        self.active = False
        self.wake.set()
        if self.pending:
            self.future.cancel()
