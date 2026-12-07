"""T362/T364 offline transport regression: memory streams, no accounts or sockets."""
import _paths
import asyncio
import unittest
from unittest.mock import patch

import client as transport
from protocol import frame, MAX_FRAME
from test_client_selfheal import MemoryWriter, ScriptedConnection


class StreamWriter(MemoryWriter):
    def __init__(self, reader):
        super().__init__()
        self.reader = reader
        self.heartbeat_error = None
        self.heartbeat_gate = None
        self.heartbeat_started = asyncio.Event()
        self.last_empty = False

    def write(self, raw):
        self.last_empty = raw[:2] == b'\0\0'
        if self.last_empty:
            self.heartbeat_started.set()
            if self.heartbeat_error:
                raise self.heartbeat_error
        super().write(raw)

    async def drain(self):
        if self.last_empty and self.heartbeat_gate is not None:
            await self.heartbeat_gate.wait()

    def close(self):
        super().close()
        self.reader.feed_eof()


class ObservedConnection(transport.Connection):
    def __init__(self):
        reader = asyncio.StreamReader()
        self.events = []
        super().__init__(reader, StreamWriter(reader), 29, 'zone',
                         lambda *event: self.events.append(event))
        self.read_modes = []
        self.readers = 0
        self.max_readers = 0
        self.cancelled_readers = 0

    async def recv(self, timeout=15, *, idle=False):
        self.read_modes.append((timeout, idle))
        self.readers += 1
        self.max_readers = max(self.readers, self.max_readers)
        try:
            return await super().recv(timeout, idle=idle)
        except asyncio.CancelledError:
            self.cancelled_readers += 1
            raise
        finally:
            self.readers -= 1

    def feed(self, body):
        self.reader.feed_data(frame(body, 1, self.mix))


class IdleConnectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_idle_survives_quiet_budget_then_decodes_frame(self):
        connection = ObservedConnection()
        read = asyncio.create_task(connection.recv(.02, idle=True))
        try:
            for _ in range(3):
                await connection.send(b'')
                await asyncio.sleep(.015)
            self.assertFalse(read.done())
            connection.feed(b'\x66')
            self.assertEqual((await asyncio.wait_for(read, .5))[0], b'\x66')
            self.assertEqual(connection.events[:3], [('send', 'zone', None, 0)] * 3)
        finally:
            read.cancel()
            await asyncio.gather(read, return_exceptions=True)

    async def test_default_handshake_still_times_out_when_quiet(self):
        with self.assertRaises(TimeoutError):
            await ObservedConnection().recv(.01)

    async def test_empty_inbound_frame_completes_idle_receive(self):
        connection = ObservedConnection()
        connection.feed(b'')
        self.assertEqual((await connection.recv(.02, idle=True))[0], b'')
        self.assertEqual(connection.events, [('receive', 'zone', None, 0)])

    async def test_eof_during_idle_or_partial_frame_propagates(self):
        for partial in (b'', b'\1', b'\1\0\1'):
            with self.subTest(partial_size=len(partial)):
                connection = ObservedConnection()
                connection.reader.feed_data(partial)
                connection.reader.feed_eof()
                with self.assertRaises(asyncio.IncompleteReadError):
                    await connection.recv(.02, idle=True)

    async def test_first_byte_starts_deadline_for_partial_header_and_body(self):
        for partial in (b'\1', b'\1\0\1'):
            with self.subTest(partial_size=len(partial)):
                connection = ObservedConnection()
                connection.reader.feed_data(partial)
                with self.assertRaises(TimeoutError):
                    await connection.recv(.01, idle=True)

    async def test_remaining_header_and_body_share_one_deadline(self):
        connection = ObservedConnection()
        raw = frame(b'\x66', 1, connection.mix)
        connection.reader.feed_data(raw[:1])
        async def finish_slowly():
            await asyncio.sleep(.03)
            connection.reader.feed_data(raw[1:3])
            await asyncio.sleep(.03)
            connection.reader.feed_data(raw[3:])
        feeder = asyncio.create_task(finish_slowly())
        try:
            with self.assertRaises(TimeoutError):
                await connection.recv(.05, idle=True)
        finally:
            feeder.cancel()
            await asyncio.gather(feeder, return_exceptions=True)

    async def test_oversized_frame_still_rejected(self):
        connection = ObservedConnection()
        connection.reader.feed_data((MAX_FRAME + 1).to_bytes(2, 'little') + b'\1')
        with self.assertRaises(transport.ProtocolError):
            await connection.recv(.02, idle=True)


class IdleSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tasks = []
        self.clients = []
        for name, value in [('ZONE_RECEIVE_TIMEOUT_SECONDS', .03),
                            ('HEARTBEAT_INTERVAL_SECONDS', .005),
                            ('HEARTBEAT_SEND_TIMEOUT_SECONDS', .015)]:
            p = patch.object(transport, name, value)
            p.start()
            self.addCleanup(p.stop)

    async def asyncTearDown(self):
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        for client in self.clients:
            await client.close()

    async def launch(self, *, ready=True, zones=None, heartbeat=None):
        zones = zones or [ObservedConnection()]
        opened = iter(zones)
        received = asyncio.Queue()
        async def packet(body, when):
            if body == b'\x66' and ready:
                await client.send_guarded(b'\x69', lambda: True)
            await received.put(body)
        client = transport.GameClient(packet, lambda *a: None, lambda *a: None, 'Synthetic')
        client.characters = [{'slot': 0, 'name': 'Synthetic'}]
        self.clients.append(client)
        manager = ScriptedConnection('manager', [b'\x06\0' + bytes(4)
                     + (20167).to_bytes(2, 'little') + b'\x1dFAKE'], lambda *a: None)
        async def authenticate():
            return manager, b'FAKE', b'synthetic'
        async def open_zone(*args):
            connection = next(opened)
            client.connections.append(connection)
            return connection
        client._authenticate_manager = authenticate
        client._open = open_zone
        if heartbeat is not None:
            client.heartbeat = heartbeat
        for zone in zones:
            zone.feed(b'\x65')
            zone.feed(b'\x66')
        task = asyncio.create_task(client.connect())
        self.tasks.append(task)
        self.assertEqual(await asyncio.wait_for(received.get(), .5), b'\x66')
        return client, zones[0], task, received

    async def test_online_quiet_with_real_heartbeat_stays_alive(self):
        client, zone, task, _ = await self.launch()
        await asyncio.sleep(.08)
        self.assertFalse(task.done())
        self.assertIs(client._idle_ready_zone, zone)
        self.assertGreaterEqual(zone.events.count(('send', 'zone', None, 0)), 3)
        self.assertEqual(zone.max_readers, 1)
        self.assertEqual(zone.read_modes[-1], (.03, True))

    async def test_pre_69_initialization_keeps_receive_deadline(self):
        client, zone, task, _ = await self.launch(ready=False)
        with self.assertRaises(TimeoutError):
            await asyncio.wait_for(task, .5)
        self.assertIsNone(client._idle_ready_zone)
        self.assertFalse(any(idle for _, idle in zone.read_modes))

    async def test_heartbeat_send_failure_propagates_and_cancels_reader(self):
        zone = ObservedConnection()
        zone.writer.heartbeat_error = OSError('synthetic heartbeat failure')
        _, _, task, _ = await self.launch(zones=[zone])
        with self.assertRaises(OSError):
            await asyncio.wait_for(task, .5)
        self.assertEqual(zone.readers, 0)
        self.assertEqual(zone.cancelled_readers, 1)

    async def test_heartbeat_drain_deadline_propagates_and_cancels_reader(self):
        zone = ObservedConnection()
        zone.writer.heartbeat_gate = asyncio.Event()
        _, _, task, _ = await self.launch(zones=[zone])
        with self.assertRaises(TimeoutError):
            await asyncio.wait_for(task, .5)
        self.assertEqual(zone.readers, 0)
        self.assertEqual(zone.cancelled_readers, 1)

    async def test_heartbeat_lock_wait_is_bounded_without_writing(self):
        _, zone, task, _ = await self.launch()
        await zone.lock.acquire()
        before = len(zone.writer.frames)
        try:
            with self.assertRaises(TimeoutError):
                await asyncio.wait_for(task, .5)
            self.assertEqual(len(zone.writer.frames), before)
            self.assertEqual(zone.readers, 0)
        finally:
            zone.lock.release()

    async def test_unexpected_heartbeat_return_fails_closed(self):
        async def heartbeat(zone):
            await asyncio.sleep(.01)
        _, zone, task, _ = await self.launch(heartbeat=heartbeat)
        with self.assertRaisesRegex(transport.ProtocolError, 'heartbeat stopped'):
            await asyncio.wait_for(task, .5)
        self.assertEqual(zone.readers, 0)

    async def test_eof_closes_reader_and_stops_heartbeat(self):
        _, zone, task, _ = await self.launch()
        zone.reader.feed_eof()
        with self.assertRaises(asyncio.IncompleteReadError):
            await asyncio.wait_for(task, .5)
        count = len(zone.writer.frames)
        await asyncio.sleep(.015)
        self.assertEqual(len(zone.writer.frames), count)
        self.assertEqual(zone.readers, 0)

    async def test_partial_frame_timeout_ends_session_without_second_reader(self):
        _, zone, task, _ = await self.launch()
        await asyncio.sleep(0)
        modes = len(zone.read_modes)
        zone.reader.feed_data(b'\1\0\1')
        with self.assertRaises(TimeoutError):
            await asyncio.wait_for(task, .5)
        self.assertEqual(len(zone.read_modes), modes)
        self.assertEqual(zone.readers, 0)

    async def test_handoff_cancels_old_heartbeat_and_resets_readiness(self):
        old, new = ObservedConnection(), ObservedConnection()
        client, _, task, received = await self.launch(zones=[old, new])
        old.writer.heartbeat_gate = asyncio.Event()
        await asyncio.wait_for(old.writer.heartbeat_started.wait(), .5)
        old.feed(b'\xb1\1' + bytes(4) + (20168).to_bytes(2, 'little') + b'\x1dNEXT')
        self.assertEqual((await asyncio.wait_for(received.get(), .5))[0], 0xb1)
        self.assertEqual(await asyncio.wait_for(received.get(), .5), b'\x66')
        await asyncio.sleep(.04)
        self.assertFalse(task.done())
        self.assertTrue(old.writer.closed)
        self.assertEqual(old.readers, 0)
        self.assertIs(client._idle_ready_zone, new)
        self.assertEqual(new.read_modes[:2], [(15, False), (.03, False)])
        self.assertEqual(new.read_modes[-1], (.03, True))
        old_count = len(old.writer.frames)
        await asyncio.sleep(.02)
        self.assertEqual(len(old.writer.frames), old_count)
        self.assertEqual(old.max_readers, 1)
        self.assertEqual(new.max_readers, 1)

    async def test_owner_cancellation_joins_reader_and_heartbeat(self):
        client, zone, task, _ = await self.launch()
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(zone.readers, 0)
        self.assertIsNone(client._idle_ready_zone)
        count = len(zone.writer.frames)
        await asyncio.sleep(.015)
        self.assertEqual(len(zone.writer.frames), count)

    async def test_close_revokes_readiness_and_wakes_reader(self):
        client, zone, task, _ = await self.launch()
        await client.close()
        self.assertIsNone(client._idle_ready_zone)
        with self.assertRaises((asyncio.IncompleteReadError, transport.ProtocolError)):
            await asyncio.wait_for(task, .5)
        self.assertEqual(zone.readers, 0)

    async def test_stale_zone_heartbeat_guard_prevents_write(self):
        client, old, task, _ = await self.launch()
        client.zone = ObservedConnection()
        before = len(old.writer.frames)
        with self.assertRaises(transport.ProtocolError):
            await asyncio.wait_for(task, .5)
        self.assertEqual(len(old.writer.frames), before)
        self.assertEqual(old.readers, 0)

    async def test_69_failed_or_replaced_during_drain_does_not_mark_ready(self):
        for mode in ('reject', 'error', 'replace', 'close', 'cancel'):
            with self.subTest(mode=mode):
                zone = ObservedConnection()
                client = transport.GameClient(None, None, None)
                client.zone = zone
                self.clients.append(client)
                async def drain():
                    if mode == 'error':
                        raise OSError('synthetic')
                    if mode == 'cancel':
                        raise asyncio.CancelledError()
                    if mode == 'replace':
                        client.zone = ObservedConnection()
                    if mode == 'close':
                        client._closed = True
                with patch.object(zone.writer, 'drain', drain):
                    if mode in ('reject', 'error', 'cancel'):
                        error = {'reject': transport.ProtocolError, 'error': OSError,
                                 'cancel': asyncio.CancelledError}[mode]
                        with self.assertRaises(error):
                            await client.send_guarded(b'\x69', lambda: mode != 'reject')
                    else:
                        await client.send_guarded(b'\x69', lambda: True)
                self.assertIsNone(client._idle_ready_zone)


if __name__ == '__main__':
    unittest.main()
