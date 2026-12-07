"""Lock-boundary transport tests; synthetic identities, no sockets or account reads."""
import _paths
import asyncio
import traceback
import unittest

import client as transport
from protocol import crypt


class MemoryWriter:
    def __init__(self):
        self.frames = []
        self.closed = False
        self.draining = asyncio.Event()
        self.drain_gate = None
        self.error = None

    def write(self, frame):
        if self.error is not None:
            raise self.error
        if self.closed:
            raise OSError('Synthetic closed writer')
        self.frames.append(frame)

    async def drain(self):
        self.draining.set()
        if self.drain_gate is not None:
            await self.drain_gate.wait()

    def close(self):
        self.closed = True

    async def wait_closed(self):
        pass


class GuardedTransportTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.trace = []
        self.client = transport.GameClient(None, None, lambda *event: self.trace.append(event))
        self.zone = self.connection()
        self.client.zone = self.zone
        self.client.connections = [self.zone]
        self.identity = b'FAKE!'
        self.client._self_heal_identity = self.identity
        self.client._self_heal_zone = self.zone
        self.payload = bytes([0x83, 1, 2, 1, 0, 0])

    def connection(self):
        connection = transport.Connection(None, MemoryWriter(), 0, 'zone', self.client.trace)
        connection.chain = b'OLD!'
        connection.envelope = b'ENV!!'
        return connection

    async def queued(self, coroutine):
        await self.zone.lock.acquire()
        task = asyncio.create_task(coroutine)
        self.addAsyncCleanup(self.cancel_task, task)
        await asyncio.sleep(0)
        self.assertFalse(task.done())
        self.assert_untouched()
        return task

    async def cancel_task(self, task):
        if self.zone.lock.locked():
            self.zone.lock.release()
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    def assert_untouched(self):
        self.assertEqual(self.zone.writer.frames, [])
        self.assertEqual(self.zone.chain, b'OLD!')
        self.assertEqual(self.zone.envelope, b'ENV!!')
        self.assertEqual(self.trace, [])

    async def reject_queued(self, coroutine, mutate):
        task = await self.queued(coroutine)
        mutate()
        self.zone.lock.release()
        with self.assertRaises(transport.ProtocolError) as caught:
            await task
        self.assert_untouched()
        return caught.exception

    async def test_connection_guard_runs_inside_lock_before_mutation(self):
        calls = []

        def guard():
            self.assertTrue(self.zone.lock.locked())
            self.assert_untouched()
            calls.append(True)
            return False

        task = await self.queued(self.zone.send(self.payload, True, guard))
        self.assertEqual(calls, [])
        self.zone.lock.release()
        with self.assertRaisesRegex(transport.ProtocolError, '^Send context is no longer current$'):
            await task
        self.assertEqual(calls, [True])
        self.assert_untouched()

    async def test_default_connection_send_remains_compatible(self):
        await self.zone.send(self.payload, True)
        self.assertEqual(len(self.zone.writer.frames), 1)

    async def test_default_game_send_rejects_replaced_zone(self):
        replacement = self.connection()
        await self.reject_queued(self.client.send(self.payload),
                                 lambda: setattr(self.client, 'zone', replacement))
        self.assertEqual(replacement.writer.frames, [])

    async def test_default_game_send_rejects_close_while_queued(self):
        task = await self.queued(self.client.send(self.payload))
        await self.client.close()
        self.zone.lock.release()
        with self.assertRaises(transport.ProtocolError):
            await task
        self.assert_untouched()

    async def test_game_guard_rejects_changed_owner_while_queued(self):
        owner = [True]
        await self.reject_queued(self.client.send_guarded(self.payload, lambda: owner[0]),
                                 lambda: owner.__setitem__(0, False))

    async def test_guarded_game_send_also_rejects_replaced_zone(self):
        await self.reject_queued(self.client.send_guarded(self.payload, lambda: True),
                                 lambda: setattr(self.client, 'zone', self.connection()))

    async def test_valid_guarded_game_send_writes_once(self):
        task = await self.queued(self.client.send_guarded(self.payload, lambda: True))
        self.zone.lock.release()
        await task
        self.assertEqual(len(self.zone.writer.frames), 1)
        wire = self.zone.writer.frames[0]
        self.assertEqual(crypt(wire[3:], wire[2], self.zone.mix)[4:], b'ENV!!' + self.payload)
        self.assertEqual(self.trace, [('send', 'zone', 0x83, 6)])

    async def test_closed_or_missing_zone_rejects_without_write(self):
        self.client._closed = True
        with self.assertRaises(transport.ProtocolError):
            await self.client.send(self.payload)
        self.client._closed = False
        self.client.zone = None
        with self.assertRaises(transport.ProtocolError):
            await self.client.send_guarded(self.payload, lambda: True)
        self.assert_untouched()

    async def test_self_heal_default_rejects_zone_replacement(self):
        await self.reject_queued(self.client.send_self_heal(22),
                                 lambda: setattr(self.client, 'zone', self.connection()))

    async def test_fixed_evasion_uses_own_identity_and_correct_skill(self):
        await self.client.send_self_evasion_guarded(22, lambda: True)
        self.assertEqual(len(self.zone.writer.frames),1)
        wire=self.zone.writer.frames[0]
        self.assertEqual(crypt(wire[3:],wire[2],self.zone.mix)[4:],
                         b'ENV!!'+bytes.fromhex('980301031600')+self.identity)

    async def test_evasion_rejects_identity_change_under_actual_write_lock(self):
        await self.reject_queued(self.client.send_self_evasion_guarded(22, lambda: True),
                                 lambda: setattr(self.client,'_self_heal_identity',b'OTHER'))

    async def test_evasion_private_payload_error_is_sanitized(self):
        self.zone.writer.error=RuntimeError(repr(transport.self_evasion_request(22,self.identity)))
        with self.assertRaises(transport.ProtocolError) as caught:
            await self.client.send_self_evasion_guarded(22,lambda:True)
        self.assertEqual(str(caught.exception),'Self-evasion send failed')
        self.assertIsNone(caught.exception.__context__)

    async def test_self_heal_rejects_identity_replacement_on_same_zone(self):
        await self.reject_queued(self.client.send_self_heal_guarded(22, lambda: True),
                                 lambda: setattr(self.client, '_self_heal_identity', b'OTHER'))

    async def test_self_heal_rejects_revoked_identity_zone(self):
        await self.reject_queued(self.client.send_self_heal_guarded(22, lambda: True),
                                 lambda: setattr(self.client, '_self_heal_zone', None))

    async def test_self_heal_rejects_close_while_queued(self):
        task = await self.queued(self.client.send_self_heal_guarded(22, lambda: True))
        await self.client.close()
        self.zone.lock.release()
        with self.assertRaises(transport.ProtocolError):
            await task
        self.assert_untouched()

    async def test_self_heal_rejects_changed_owner(self):
        owner = [True]
        error = await self.reject_queued(self.client.send_self_heal_guarded(22, lambda: owner[0]),
                                        lambda: owner.__setitem__(0, False))
        self.assert_sanitized(error)

    def assert_sanitized(self, error):
        self.assertIsNone(error.__context__)
        self.assertIsNone(error.__cause__)
        formatted = ''.join(traceback.format_exception(error))
        self.assertNotIn(repr(self.identity), formatted)
        self.assertNotIn(repr(transport.self_heal_request(22, self.identity)), formatted)

    async def test_self_heal_guard_error_is_sanitized(self):
        def guard():
            raise RuntimeError(repr(transport.self_heal_request(22, self.identity)))

        with self.assertRaisesRegex(transport.ProtocolError, '^Self-heal send failed$') as caught:
            await self.client.send_self_heal_guarded(22, guard)
        self.assert_sanitized(caught.exception)
        self.assert_untouched()

    async def test_self_heal_writer_error_is_sanitized(self):
        self.zone.writer.error = RuntimeError(repr(transport.self_heal_request(22, self.identity)))
        with self.assertRaisesRegex(transport.ProtocolError, '^Self-heal send failed$') as caught:
            await self.client.send_self_heal_guarded(22, lambda: True)
        self.assert_sanitized(caught.exception)
        self.assertEqual(self.zone.writer.frames, [])
        self.assertEqual(self.trace, [])

    async def test_valid_guarded_self_heal_writes_once_with_private_identity(self):
        await self.client.send_self_heal_guarded(22, lambda: True)
        self.assertEqual(len(self.zone.writer.frames), 1)
        wire = self.zone.writer.frames[0]
        expected = transport.self_heal_request(22, self.identity)
        self.assertEqual(crypt(wire[3:], wire[2], self.zone.mix)[4:], b'ENV!!' + expected)
        self.assertEqual(self.trace, [('send', 'zone', 0x98, 11)])

    async def test_cancel_before_lock_acquisition_does_not_write(self):
        task = await self.queued(self.client.send_guarded(self.payload, lambda: True))
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assert_untouched()

    async def test_cancel_during_drain_cannot_undo_written_frame(self):
        self.zone.writer.drain_gate = asyncio.Event()
        task = asyncio.create_task(self.client.send_guarded(self.payload, lambda: True))
        self.addAsyncCleanup(self.cancel_task, task)
        await self.zone.writer.draining.wait()
        self.client.zone = self.connection()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(len(self.zone.writer.frames), 1)
        self.assertEqual(self.trace, [])
        self.assertEqual(self.client.zone.writer.frames, [])

    async def test_self_heal_cancel_during_drain_is_sanitized_and_not_retried(self):
        self.zone.writer.drain_gate = asyncio.Event()
        task = asyncio.create_task(self.client.send_self_heal_guarded(22, lambda: True))
        self.addAsyncCleanup(self.cancel_task, task)
        await self.zone.writer.draining.wait()
        task.cancel(repr(transport.self_heal_request(22, self.identity)))
        with self.assertRaises(asyncio.CancelledError) as caught:
            await task
        self.assert_sanitized(caught.exception)
        self.assertEqual(caught.exception.args, ())
        self.assertEqual(len(self.zone.writer.frames), 1)
        self.assertEqual(self.trace, [])


if __name__ == '__main__':
    unittest.main()
