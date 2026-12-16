"""Single browser disconnect after an ordinary synthesis dispatch.

Drop local HTTP and end the current SSE subscription. The gateway's original
zone connection and its independent evidence reducer remain untouched.
"""
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'gateway'))
from settings import gateway_lease
from standalone import StandaloneBridge, main


class InterruptedSynthesisReply(StandaloneBridge):
    fired = False

    async def api_post(self, path, obj):
        result = await super().api_post(path, obj)
        if (not self.fired and path == '/api/pets/synthesis/execute'
                and result['status'] == 'pending'
                and self.pet_synthesis_execution_pending is not None
                and self.pet_synthesis_execution_pending['write_started']
                and self.synthesis_journal.active is self.pet_synthesis_execution_pending
                and result['request_id'] == self.pet_synthesis_execution_pending['receipt']['result']['request_id']):
            self.fired = True
            listeners = tuple(self.listeners)
            for queue in listeners:
                self.listeners.discard(queue)
                while not queue.empty():
                    queue.get_nowait()
                queue.put_nowait(None)
            self.emit('fault', action='test_drop_synthesis_browser', streams=len(listeners))
            raise ConnectionAbortedError('Local synthesis response experiment')
        return result


if __name__ == '__main__':
    try:
        with gateway_lease():
            asyncio.run(main(InterruptedSynthesisReply))
    except KeyboardInterrupt:
        pass
