"""Offline HTTP + SSE disconnect replay. No listener, account or game connection."""
import asyncio
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'unit'))
import _paths
import bridge
from interrupt_synthesis_reply import InterruptedSynthesisReply
import test_pet_synthesis_execution_dispatch as fixture
import test_standalone
from pet_synthesis_journal import SynthesisJournal


class Response:
    def __init__(self):
        self.body = bytearray()
        self.started = asyncio.Event()
        self.closed = False

    def write(self, part):
        self.body.extend(part)
        self.started.set()

    async def drain(self):
        await asyncio.sleep(0)

    def close(self):
        self.closed = True


class Recovery(unittest.IsolatedAsyncioTestCase):
    base = fixture.SynthesisExecutionDispatchTests
    open = base.open
    query = base.query
    execute_intent = base.execute_intent
    success_assets = base.success_assets
    asyncTearDown = base.asyncTearDown

    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', InterruptedSynthesisReply):
            await self.base.asyncSetUp(self)
        self.saved = Path(self.tmp.name).resolve()/'runtime'/'pet-synthesis-journal.json'

    def request(self, method, path, data=None):
        reader = asyncio.StreamReader()
        body = b'' if data is None else json.dumps(data, separators=(',',':')).encode()
        headers = [f'{method} /api/{path} HTTP/1.1', f'Host: 127.0.0.1:{bridge.HTTP_PORT}',
                   f'X-Bridge-Token: {self.b.token}', f'Content-Length: {len(body)}', '', '']
        reader.feed_data('\r\n'.join(headers).encode()+body)
        return reader

    async def disconnect(self):
        stream, post = Response(), Response()
        events = asyncio.create_task(self.b.http(self.request('GET','events'), stream))
        self.addAsyncCleanup(self.stop, events)
        await asyncio.wait_for(stream.started.wait(), 2)
        self.assertIn(b'text/event-stream', stream.body)
        self.assertEqual(len(self.b.listeners), 1)
        await self.b.http(self.request('POST', 'pets/synthesis/execute', self.execute_intent()), post)
        await asyncio.wait_for(events, 2)
        self.assertTrue(post.closed and stream.closed and self.b.fired)
        self.assertEqual(post.body, b'')
        self.assertFalse(self.b.listeners)
        self.assertFalse(self.aborted)
        self.assertEqual(SynthesisJournal(self.saved).slots['0']['receipt']['status'], 'pending')
        self.assertEqual(sum(payload[0] == 0xa0 for payload in self.sent), 1)

    async def stop(self, task):
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    async def test_lost_http_and_sse_keep_zone_evidence(self):
        await self.disconnect()
        await self.success_assets()
        await self.b.on_packet(fixture.a3(), 126)
        get = Response()
        await self.b.http(self.request('GET','state'), get)
        state = json.loads(get.body.split(b'\r\n\r\n', 1)[1])
        confirmed = SynthesisJournal(self.saved).slots['0']['receipt']
        self.assertEqual(state['pet_synthesis_operation'], confirmed)
        self.assertEqual((confirmed['status'],confirmed['outcome']), ('confirmed','success'))
        self.assertEqual(state['world']['player']['gold'], 6000)
        self.assertEqual(sum(payload[0] == 0xa0 for payload in self.sent), 1)

    async def test_paid_failure_after_disconnect_is_not_a_refusal(self):
        await self.disconnect()
        for packet in (fixture.pet(0, level=17, dead=True), fixture.pet(1, level=17, sex=1, dead=True),
                       fixture.be(6000), fixture.a3(0, experience=14)):
            await self.b.on_packet(packet, 125)
        journal = SynthesisJournal(self.saved)
        record = journal.slots['0']['receipt']
        self.assertEqual((record['status'], record['outcome']), ('confirmed', 'failure'))
        self.assertIsNone(journal.recovery(self.b))
        self.assertEqual(record['synthesis_techniques_after'][1], 14)
        self.assertEqual(self.b.world['player']['gold'], 6000)
        self.assertEqual([self.b.world['pets'][slot]['variant'] for slot in ('1:0','1:1')], [1,1])
        self.assertEqual(sum(payload[0] == 0xa0 for payload in self.sent), 1)

    async def test_tax_refusal_after_disconnect_preserves_assets(self):
        await self.disconnect()
        await self.b.on_packet(bytes.fromhex('a30000'), 125)
        journal = SynthesisJournal(self.saved)
        row = journal.slots['0']
        record = row['receipt']
        self.assertEqual((record['status'], record['outcome']), ('rejected', 'tax_rejected'))
        self.assertIsNone(journal.recovery(self.b))
        self.assertEqual(row['pets'], self.b.world['pets'])
        self.assertEqual(row['assets'], self.b._pet_synthesis_assets())
        self.assertEqual(sum(payload[0] == 0xa0 for payload in self.sent), 1)

    async def test_additional_zone_loss_after_debit_preserves_uncertainty(self):
        await self.disconnect()
        await self.success_assets()
        self.b.set_phase('reconnecting')
        record = SynthesisJournal(self.saved).slots['0']['receipt']
        self.assertTrue(record['evidence']['gold_observed'])
        self.assertEqual(record['status'], 'unconfirmed')
        restart = InterruptedSynthesisReply()
        restart.world = self.b.world
        restart.client = self.b.client
        self.assertEqual(restart.pet_synthesis_service_view()['recovery']['status'], 'unknown')
        self.assertEqual(sum(payload[0] == 0xa0 for payload in self.sent), 1)


if __name__ == '__main__':
    unittest.main()
