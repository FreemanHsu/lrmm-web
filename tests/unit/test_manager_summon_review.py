"""T149 independent offline review; fabricated packets and no sockets."""
import _paths
import asyncio
import struct
import unittest
from unittest.mock import patch

import client as transport
from test_client_selfheal import ScriptedConnection


class ManagerCleanupReviewTests(unittest.IsolatedAsyncioTestCase):
    async def test_timeout_or_cancel_closes_manager_despite_login_close_wait(self):
        original_timeout = asyncio.timeout
        for mode in ('timeout', 'cancel'):
            with self.subTest(mode=mode):
                c = transport.GameClient(lambda *args: None, lambda *args: None,
                                         lambda *args: None)
                servers = (b'\x16\x01\x01' + b'Fake'.ljust(17, b'\0') +
                           struct.pack('<HB', 0, 1) + b'127.0.0.1'.ljust(16, b'\0') +
                           struct.pack('<H', 21286))
                login = ScriptedConnection('login', [b'\x0b', servers,
                                           b'\x1cFAKEKEY!'], c.trace)
                manager = ScriptedConnection('manager', [b'\0\1',
                    b'\x02\x01\x00Synthetic\0' + bytes(15)], c.trace)
                query = asyncio.Event()
                gate = asyncio.Event()
                send = manager.send

                async def send_and_stall_close(body, *args, **kwargs):
                    await send(body, *args, **kwargs)
                    if body == b'\x03':
                        login.writer.close_gate = gate
                        query.set()

                manager.send = send_and_stall_close

                async def open_channel(port, index, role, trace):
                    self.assertIn(role, ('login', 'manager'))
                    return login if role == 'login' else manager

                with patch.object(transport, 'account', return_value=(
                        1.0, b'fake-user', b'fake-password', 'Synthetic')), \
                     patch.object(transport.Connection, 'open', side_effect=open_channel), \
                     patch.object(transport, 'CLOSE_TIMEOUT_SECONDS', 0.01), \
                     patch.object(transport.asyncio, 'timeout', side_effect=lambda delay:
                                  original_timeout(0.02 if mode == 'timeout' and delay == 30 else delay)):
                    task = asyncio.create_task(c.creation_templates())
                    try:
                        await asyncio.wait_for(query.wait(), 1)
                        if mode == 'cancel':
                            task.cancel()
                        # Scheduling allowance beyond both explicit test limits:
                        # operation 20ms and close wait 10ms, with no real sockets.
                        await asyncio.sleep(0.06)
                        self.assertTrue(manager.writer.closed,
                            'Manager must be closed even while login wait_closed stalls')
                        self.assertTrue(task.done(),
                            'Operation cleanup must have a finite completion boundary')
                        self.assertFalse(c._connecting)
                        self.assertTrue(c._close_wait_incomplete)
                        expected = TimeoutError if mode == 'timeout' else asyncio.CancelledError
                        with self.assertRaises(expected):
                            await task
                    finally:
                        gate.set()
                        await asyncio.gather(task, return_exceptions=True)
                        await c.close()


if __name__ == '__main__':
    unittest.main()
