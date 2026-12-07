"""Offline client handshakes use fabricated accounts, identities and sockets."""
import _paths
import asyncio
import struct
import unittest
from unittest.mock import patch

import client as transport
from protocol import crypt


class MemoryWriter:
    def __init__(self):
        self.frames = []
        self.closed = False
        self.close_gate = None

    def write(self, frame):
        if self.closed:
            raise ConnectionError('Closed fake socket')
        self.frames.append(frame)

    async def drain(self):
        pass

    def close(self):
        self.closed = True

    async def wait_closed(self):
        if self.close_gate is not None:
            await self.close_gate.wait()


class ScriptedConnection(transport.Connection):
    def __init__(self, role, packets, trace):
        super().__init__(None, MemoryWriter(), 29, role, trace)
        self.incoming = asyncio.Queue()
        for packet in packets:
            self.incoming.put_nowait(packet)
        self.attempts = []
        self.auth_sent = asyncio.Event()
        self.heal_started = asyncio.Event()
        self.heal_gate = None
        self.heal_error = None

    async def recv(self, timeout=15, *, idle=False):
        packet = await self.incoming.get()
        if isinstance(packet, Exception):
            raise packet
        return packet, transport.now()

    async def send(self, payload, wrapped=False, guard=None):
        self.attempts.append((payload, wrapped))
        if payload[:1] == b'\x98':
            self.heal_started.set()
            if self.heal_gate is not None:
                await self.heal_gate.wait()
            if self.heal_error is not None:
                raise self.heal_error
        await super().send(payload, wrapped, guard=guard)
        if payload[:1] == b'\x64':
            self.auth_sent.set()


class ClientSelfHealTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.available = []
        self.clients = []
        self.tasks = []
        self.trace = []
        self.account_patch = patch.object(transport, 'account', return_value=(
            1.0, b'fake-user', b'fake-password', 'Synthetic'))
        self.open_patch = patch.object(transport.Connection, 'open', side_effect=self.open)
        self.account_patch.start()
        self.open_patch.start()

    async def asyncTearDown(self):
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        for client in self.clients:
            for connection in client.connections:
                connection.writer.close_gate = None
            await client.close()
        self.open_patch.stop()
        self.account_patch.stop()

    async def open(self, port, index, role, trace):
        connection = self.available.pop(0)
        self.assertEqual(connection.role, role)
        return connection

    def new_client(self):
        received = asyncio.Queue()

        async def on_packet(packet, when):
            await received.put(packet)

        client = transport.GameClient(on_packet, lambda phase: None,
                                      lambda *event: self.trace.append(event))
        self.clients.append(client)
        return client, received

    async def launch(self, uid=b'\x78\x56\x34\x12', slot=2, ready=True):
        client, received = self.new_client()
        trace = client.trace
        server_list = (b'\x16\x01\x01' + b'Fake'.ljust(17, b'\0') +
                       struct.pack('<HB', 0, 1) + b'127.0.0.1'.ljust(16, b'\0') +
                       struct.pack('<H', 21286))
        # Two characters ensure selection supplies slot, rather than list order.
        def character(which, name):
            return bytes([which]) + name + b'\0' + bytes(15)
        character_list = (b'\x02\x02' + character(0, b'Other') +
                          character(slot, b'Synthetic'))
        entry = b'\x06\0' + bytes(4) + struct.pack('<HB', 20167, 29) + b'TEST'
        login = ScriptedConnection('login', [b'\x0b', server_list,
                                            b'\x1c' + uid + b'FAKE'], trace)
        manager = ScriptedConnection('manager', [b'\0\x01', character_list, entry], trace)
        zone = ScriptedConnection('zone', [b'\x65'], trace)
        self.available.extend([login, manager, zone])
        task = asyncio.create_task(client.connect())
        self.tasks.append(task)
        await asyncio.wait_for(zone.auth_sent.wait(), 1)
        if ready:
            zone.incoming.put_nowait(b'\x66')
            self.assertEqual(await asyncio.wait_for(received.get(), 1), b'\x66')
        return client, zone, task, received

    def heals(self, zone):
        return [payload for payload, wrapped in zone.attempts if payload[:1] == b'\x98']

    async def test_private_identity_starts_empty_and_unready_rejects(self):
        client, _ = self.new_client()
        self.assertIsNone(client._self_heal_identity)
        with self.assertRaisesRegex(transport.ProtocolError, 'not ready'):
            await client.send_self_heal(22)
        client, zone, _, received = await self.launch(ready=False)
        self.assertIsNone(client._self_heal_identity)
        with self.assertRaisesRegex(transport.ProtocolError, 'not ready'):
            await client.send_self_heal(22)
        self.assertEqual(self.heals(zone), [])
        zone.incoming.put_nowait(b'\x66')
        await asyncio.wait_for(received.get(), 1)
        await client.send_self_heal(22)
        self.assertEqual(len(self.heals(zone)), 1)

    async def test_failed_authentication_never_publishes_identity(self):
        client, _ = self.new_client()
        login = ScriptedConnection('login', [b'\xff'], client.trace)
        self.available.append(login)
        with self.assertRaises(transport.LoginRejected):
            await client.connect()
        self.assertIsNone(client._self_heal_identity)
        with self.assertRaises(transport.ProtocolError):
            await client.send_self_heal(22)

    async def test_handshake_identity_exact_wire_and_trace_metadata(self):
        client, zone, _, _ = await self.launch()
        self.assertEqual(client._self_heal_identity, b'\x78\x56\x34\x12\x02')
        self.assertIs(type(client._self_heal_identity), bytes)
        # Public character records and mutable transport envelope are not sources.
        client.character['slot'] = 0
        zone.envelope = b'OTHER'
        await client.send_self_heal(22)
        expected = bytes.fromhex('9803060316007856341202')
        self.assertEqual(self.heals(zone), [expected])
        wire = zone.writer.frames[-1]
        decoded = crypt(wire[3:], wire[2], zone.mix)
        self.assertEqual(decoded[4:], b'OTHER' + expected)
        self.assertEqual(self.trace[-1], ('send', 'zone', 0x98, 11))
        self.assertTrue(all(len(event) == 4 and type(event[3]) is int for event in self.trace))

    async def test_distinct_clients_never_share_identity(self):
        first, first_zone, _, _ = await self.launch()
        second, second_zone, _, _ = await self.launch(b'\x11\x22\x33\x44', 1)
        await first.send_self_heal(22)
        await second.send_self_heal(23)
        self.assertEqual(self.heals(first_zone)[0][-5:], b'\x78\x56\x34\x12\x02')
        self.assertEqual(self.heals(second_zone)[0][-5:], b'\x11\x22\x33\x44\x01')
        await first.close()
        await second.send_self_heal(23)
        self.assertEqual(len(self.heals(second_zone)), 2)

    async def test_close_revokes_before_any_close_await(self):
        client, zone, _, _ = await self.launch()
        gate = asyncio.Event()
        client.connections[0].writer.close_gate = gate
        closing = asyncio.create_task(client.close())
        await asyncio.sleep(0)
        self.assertIsNone(client._self_heal_identity)
        self.assertIsNone(client._self_heal_zone)
        with self.assertRaises(transport.ProtocolError):
            await client.send_self_heal(22)
        gate.set()
        await closing
        self.assertEqual(self.heals(zone), [])

    async def test_failed_close_also_revokes_identity(self):
        client, zone, _, _ = await self.launch()
        with patch.object(client.connections[0], 'close', side_effect=OSError('Synthetic close failure')):
            with self.assertRaises(OSError):
                await client.close()
        self.assertIsNone(client._self_heal_identity)
        with self.assertRaises(transport.ProtocolError):
            await client.send_self_heal(22)
        self.assertEqual(self.heals(zone), [])

    async def test_missing_or_replaced_zone_rejects(self):
        client, zone, _, _ = await self.launch()
        for replacement in (None, ScriptedConnection('zone', [], client.trace)):
            client.zone = replacement
            with self.assertRaises(transport.ProtocolError):
                await client.send_self_heal(22)
        self.assertEqual(self.heals(zone), [])

    async def test_send_error_is_sanitized_and_never_retried(self):
        client, zone, _, _ = await self.launch()
        zone.heal_error = RuntimeError(repr(client._self_heal_identity))
        with self.assertRaisesRegex(transport.ProtocolError, '^Self-heal send failed$') as error:
            await client.send_self_heal(22)
        self.assertIsNone(error.exception.__context__)
        self.assertEqual(len(self.heals(zone)), 1)

    async def test_pending_send_never_switches_socket_or_identity(self):
        client, zone, _, _ = await self.launch()
        frames_before = len(zone.writer.frames)
        zone.heal_gate = asyncio.Event()
        sending = asyncio.create_task(client.send_self_heal(22))
        await asyncio.wait_for(zone.heal_started.wait(), 1)
        replacement = ScriptedConnection('zone', [], client.trace)
        client.zone = replacement
        client._self_heal_zone = replacement
        client._self_heal_identity = b'NEWID'
        zone.heal_gate.set()
        with self.assertRaisesRegex(transport.ProtocolError, 'Self-heal send failed'):
            await sending
        self.assertEqual(len(zone.writer.frames), frames_before)
        self.assertEqual(self.heals(zone), [bytes.fromhex('9803060316007856341202')])
        self.assertEqual(self.heals(replacement), [])

    async def test_close_while_send_waits_on_transport_lock_never_writes_new_zone(self):
        client, zone, _, _ = await self.launch()
        await zone.lock.acquire()
        sending = asyncio.create_task(client.send_self_heal(22))
        await asyncio.wait_for(zone.heal_started.wait(), 1)
        await client.close()
        replacement = ScriptedConnection('zone', [], client.trace)
        client.zone = replacement
        zone.lock.release()
        with self.assertRaisesRegex(transport.ProtocolError, 'Self-heal send failed'):
            await sending
        self.assertEqual(self.heals(replacement), [])
        self.assertEqual(len(self.heals(zone)), 1)

    async def test_cancelled_send_propagates_without_retry(self):
        client, zone, _, _ = await self.launch()
        zone.heal_gate = asyncio.Event()
        sending = asyncio.create_task(client.send_self_heal(22))
        await asyncio.wait_for(zone.heal_started.wait(), 1)
        sending.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await sending
        self.assertEqual(len(self.heals(zone)), 1)

    async def test_overlapping_connect_rejected_without_resetting_live_identity(self):
        client, zone, _, _ = await self.launch()
        with self.assertRaisesRegex(transport.ProtocolError, 'already active'):
            await client.connect()
        await client.send_self_heal(22)
        self.assertEqual(len(self.heals(zone)), 1)

    async def test_handoff_freezes_until_new_66_and_keeps_selected_identity(self):
        client, old_zone, _, received = await self.launch()
        new_zone = ScriptedConnection('zone', [b'\x65'], client.trace)
        self.available.append(new_zone)
        old_zone.incoming.put_nowait(b'\xb1\x01' + bytes(4) +
                                    struct.pack('<HB', 20168, 29) + b'NEXT')
        await asyncio.wait_for(new_zone.auth_sent.wait(), 1)
        await asyncio.wait_for(received.get(), 1)
        with self.assertRaises(transport.ProtocolError):
            await client.send_self_heal(22)
        new_zone.incoming.put_nowait(b'\x66')
        await asyncio.wait_for(received.get(), 1)
        await client.send_self_heal(23)
        self.assertEqual(self.heals(old_zone), [])
        self.assertEqual(self.heals(new_zone)[0], bytes.fromhex('9803060317007856341202'))
        self.assertTrue(old_zone.writer.closed)

    async def test_receive_failure_and_cancellation_revoke_identity(self):
        for failure in (RuntimeError('Synthetic read failure'), None):
            client, zone, task, _ = await self.launch()
            if failure is None:
                task.cancel()
            else:
                zone.incoming.put_nowait(failure)
            await asyncio.gather(task, return_exceptions=True)
            self.assertIsNone(client._self_heal_identity)
            with self.assertRaises(transport.ProtocolError):
                await client.send_self_heal(22)

    async def test_invalid_entity_rejected_without_send(self):
        client, zone, _, _ = await self.launch()
        for entity in (-1, 1024, True, 22.0, '22', None):
            with self.assertRaises(ValueError):
                await client.send_self_heal(entity)
        self.assertEqual(self.heals(zone), [])


if __name__ == '__main__':
    unittest.main()
