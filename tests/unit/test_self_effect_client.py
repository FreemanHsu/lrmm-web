"""Synthetic private identity/transport checks for bounded family98."""
import _paths
import asyncio
import unittest

import client as transport
import test_client_selfheal as fixture
from skill_cast import self_effect_request


class SelfEffectCodecTests(unittest.TestCase):
    def test_bounded_private_wire_shape_and_invalid_arguments(self):
        for skill in (1, 2, 3, 7, 28, 29):
            self.assertEqual(self_effect_request(22, b'FAKE!', skill),
                             bytes([0x98, 3, skill, 3, 22, 0])+b'FAKE!')
        for skill in (True, 1.0, None, 0, 4, 5, 6, 8, 31, 256):
            with self.subTest(skill=skill), self.assertRaises(ValueError):
                self_effect_request(22, b'FAKE!', skill)
        for entity in (True, 22.0, -1, 1024):
            with self.assertRaises(ValueError):
                self_effect_request(entity, b'FAKE!', 7)
        for identity in (None, b'', b'FOUR', b'SIX!!!', bytearray(b'FAKE!')):
            with self.assertRaises(ValueError):
                self_effect_request(22, identity, 7)


class SelfEffectClientTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixture.ClientSelfHealTests.asyncSetUp
    asyncTearDown = fixture.ClientSelfHealTests.asyncTearDown
    open = fixture.ClientSelfHealTests.open
    new_client = fixture.ClientSelfHealTests.new_client
    launch = fixture.ClientSelfHealTests.launch
    heals = fixture.ClientSelfHealTests.heals

    async def test_each_skill_uses_only_current_client_private_identity(self):
        first, one, _, _ = await self.launch(uid=b'ONE!', slot=2)
        second, two, _, _ = await self.launch(uid=b'TWO!', slot=1)
        for skill in (1, 2, 3, 7, 28, 29):
            await first.send_self_effect_guarded(22, skill, lambda: True)
            await second.send_self_effect_guarded(23, skill, lambda: True)
        self.assertEqual(self.heals(one), [self_effect_request(22, b'ONE!\x02', skill) for skill in (1, 2, 3, 7, 28, 29)])
        self.assertEqual(self.heals(two), [self_effect_request(23, b'TWO!\x01', skill) for skill in (1, 2, 3, 7, 28, 29)])
        self.assertNotIn('ONE!', repr(self.trace))
        self.assertNotIn('TWO!', repr(self.trace))

    async def test_unready_closed_and_nonfamily_send_zero_skill_attempts(self):
        client, zone, _, received = await self.launch(ready=False)
        with self.assertRaises(transport.ProtocolError):
            await client.send_self_effect_guarded(22, 7, lambda: True)
        zone.incoming.put_nowait(b'\x66')
        await asyncio.wait_for(received.get(), 1)
        for skill in (True, 1.0, 4, 5, 6, 8):
            with self.assertRaises(ValueError):
                await client.send_self_effect_guarded(22, skill, lambda: True)
        await client.close()
        with self.assertRaises(transport.ProtocolError):
            await client.send_self_effect_guarded(22, 7, lambda: True)
        self.assertEqual(self.heals(zone), [])

    async def test_actual_connection_lock_rechecks_guard(self):
        client, zone, _, _ = await self.launch()
        frames = len(zone.writer.frames)
        await zone.lock.acquire()
        allowed = True
        sending = asyncio.create_task(client.send_self_effect_guarded(22, 7, lambda: allowed))
        await asyncio.wait_for(zone.heal_started.wait(), 1)
        allowed = False
        zone.lock.release()
        with self.assertRaises(transport.ProtocolError):
            await sending
        self.assertEqual(len(zone.writer.frames), frames)

    async def test_waiting_send_cannot_follow_replacement_socket_or_identity(self):
        client, zone, _, _ = await self.launch()
        frames = len(zone.writer.frames)
        zone.heal_gate = asyncio.Event()
        sending = asyncio.create_task(client.send_self_effect_guarded(22, 7, lambda: True))
        await asyncio.wait_for(zone.heal_started.wait(), 1)
        replacement = fixture.ScriptedConnection('zone', [], client.trace)
        client.zone = replacement
        client._self_heal_zone = replacement
        client._self_heal_identity = b'NEWID'
        zone.heal_gate.set()
        with self.assertRaisesRegex(transport.ProtocolError, '^Self-effect send failed$') as error:
            await sending
        self.assertIsNone(error.exception.__context__)
        self.assertEqual(len(zone.writer.frames), frames)
        self.assertEqual(self.heals(replacement), [])
        self.assertEqual(len(self.heals(zone)), 1)

    async def test_error_identity_sanitized_and_never_retried(self):
        client, zone, _, _ = await self.launch()
        zone.heal_error = RuntimeError(repr(client._self_heal_identity))
        with self.assertRaisesRegex(transport.ProtocolError, '^Self-effect send failed$') as error:
            await client.send_self_effect_guarded(22, 3, lambda: True)
        self.assertIsNone(error.exception.__context__)
        self.assertIsNone(error.exception.__cause__)
        self.assertEqual(len(self.heals(zone)), 1)

    async def test_cancelled_send_propagates_without_retry(self):
        client, zone, _, _ = await self.launch()
        zone.heal_gate = asyncio.Event()
        sending = asyncio.create_task(client.send_self_effect_guarded(22, 2, lambda: True))
        await asyncio.wait_for(zone.heal_started.wait(), 1)
        sending.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await sending
        self.assertEqual(len(self.heals(zone)), 1)


if __name__ == '__main__':
    unittest.main()
