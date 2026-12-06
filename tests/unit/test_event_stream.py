"""Offline backpressure checks: slow pages must reconnect, never silently go stale."""
import _paths
import asyncio
import tempfile
import unittest
from pathlib import Path
from bridge import Bridge, HTTP_PORT


class EventStreamTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bridge = Bridge()
        self.bridge.log = Path(self.tmp.name) / 'events.ndjson'

    async def asyncTearDown(self):
        self.tmp.cleanup()

    async def test_overflow_closes_only_lagging_subscriber(self):
        slow = asyncio.Queue(maxsize=2)
        healthy = asyncio.Queue(maxsize=8)
        self.bridge.listeners.update((slow, healthy))
        for n in range(4):
            self.bridge.emit('inventory_delta', slot=n)
        self.assertNotIn(slow, self.bridge.listeners)
        self.assertIn(healthy, self.bridge.listeners)
        self.assertIsNone(slow.get_nowait())
        self.assertTrue(slow.empty())
        self.assertEqual([healthy.get_nowait()['slot'] for _ in range(4)], list(range(4)))

    async def test_http_stream_ends_after_overflow_instead_of_keepalive(self):
        reader = asyncio.StreamReader()
        reader.feed_data(f'GET /api/events HTTP/1.1\r\nHost: 127.0.0.1:{HTTP_PORT}\r\n\r\n'.encode())
        bridge = self.bridge

        class Writer:
            def __init__(self):
                self.data = bytearray()
                self.closed = False
                self.drains = 0

            def write(self, data):
                self.data.extend(data)

            async def drain(self):
                self.drains += 1
                if self.drains == 1:
                    for n in range(513):
                        bridge.emit('inventory_delta', slot=n % 80)

            def close(self):
                self.closed = True

        writer = Writer()
        await asyncio.wait_for(bridge.http(reader, writer), 1)
        self.assertTrue(writer.closed)
        self.assertEqual(bridge.listeners, set())
        self.assertIn(b'text/event-stream', writer.data)
        self.assertNotIn(b'keepalive', writer.data)
        self.assertNotIn(b'data:', writer.data)


    async def test_idle_browser_eof_releases_listener_without_heartbeat(self):
        reader = asyncio.StreamReader()
        reader.feed_data(f'GET /api/events HTTP/1.1\r\nHost: 127.0.0.1:{HTTP_PORT}\r\n\r\n'.encode())
        class Writer:
            closed = False
            def write(self, data): pass
            async def drain(self): pass
            def close(self): self.closed = True
        writer = Writer()
        task = asyncio.create_task(self.bridge.http(reader, writer))
        for _ in range(10):
            if self.bridge.listeners: break
            await asyncio.sleep(0)
        self.assertEqual(len(self.bridge.listeners), 1)
        reader.feed_eof()
        await asyncio.wait_for(task, 1)
        self.assertTrue(writer.closed)
        self.assertFalse(self.bridge.listeners)


if __name__ == '__main__':
    unittest.main()
