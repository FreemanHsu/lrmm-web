"""T159 independent offline regressions; real framing over memory-only streams."""
import _paths
import asyncio
import struct
import unittest

import client as transport
from protocol import frame
from standalone import StandaloneBridge


class ReachedZone(Exception):
    pass


class ObservedReader(asyncio.StreamReader):
    def __init__(self):
        super().__init__()
        self.body_started = asyncio.Event()

    async def readexactly(self, size):
        if size == 5:
            self.body_started.set()
        return await super().readexactly(size)


class MemoryWriter:
    def __init__(self):
        self.writes = []
        self.after_send = lambda: None

    def write(self, data):
        self.writes.append(data)

    async def drain(self):
        self.after_send()

    def close(self):
        pass

    async def wait_closed(self):
        pass


class CharacterSelectionReviewTests(unittest.IsolatedAsyncioTestCase):
    async def test_scoped_cancel_null_cannot_become_unscoped_logout(self):
        """Build only in-memory fields, bypassing Bridge filesystem setup."""
        bridge = StandaloneBridge.__new__(StandaloneBridge)
        bridge.init_character_selection()
        bridge.request_lock = asyncio.Lock()
        bridge.desired = True
        bridge.epoch = 7
        bridge.runner = None
        bridge.set_phase = lambda phase: None
        bridge.init_inventory_history = lambda: None
        with self.assertRaises(ValueError):
            await bridge.api_post('/api/characters/cancel', None)
        self.assertTrue(bridge.desired)
        self.assertEqual(bridge.epoch, 7)

    async def test_choice_between_notice_header_and_body_preserves_frame(self):
        """A choice must not cancel half of the shared Manager receive frame."""
        await self.check_partial_frame(b'\x09\x15\x00\x00\x00', ReachedZone)

    async def test_unknown_notice_racing_choice_is_rejected_before_zone(self):
        """The handoff must keep the lobby's strict notification policy."""
        await self.check_partial_frame(b'\x05\x00\x00\x00\x00', (transport.ProtocolError, ValueError))

    async def check_partial_frame(self, body, expected):
        reader, writer = ObservedReader(), MemoryWriter()
        manager = transport.Connection(reader, writer, 29, 'manager', lambda *a: None)
        client = transport.GameClient(lambda *a: None, lambda *a: None, lambda *a: None)
        client.characters = [{'slot': 2, 'name': 'Synthetic'}]
        notice = frame(body, 7, manager.mix)
        response = frame(b'\x06\x00' + bytes(4) + struct.pack('<HB', 20167, 29) + b'TEST', 8, manager.mix)
        reader.feed_data(notice[:3])
        choice = asyncio.get_running_loop().create_future()

        async def selector(rows):
            return await choice

        async def authenticate():
            return manager, b'FAKE', b'fake-user'

        async def open_zone(*args):
            raise ReachedZone()

        client.character_selector = selector
        client._authenticate_manager = authenticate
        client._open = open_zone
        writer.after_send = lambda: reader.feed_data(notice[3:] + response)
        task = asyncio.create_task(client._connect())
        try:
            await asyncio.wait_for(reader.body_started.wait(), 1)
            choice.set_result({'slot': 2, 'name': 'Synthetic'})
            with self.assertRaises(expected) as result:
                await asyncio.wait_for(task, 1)
            if expected is not ReachedZone:
                self.assertNotIn('Oversized frame', str(result.exception))
            self.assertEqual(len(writer.writes), 1)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


if __name__ == '__main__':
    unittest.main()
