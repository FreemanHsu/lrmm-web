"""Capture composition with fake streams/listeners; never contacts the VM."""
import _paths
import asyncio
import json
import io
import os
from pathlib import Path
import stat
import runpy
import sys
import struct
import tempfile
import unittest
from unittest.mock import patch

import native_capture as module
from native_capture import CaptureJournal, PassiveCapture, VM_PEER
from protocol import frame


class Reader:
    def __init__(self, *chunks):
        self.q = asyncio.Queue()
        for chunk in chunks:
            self.q.put_nowait(chunk)

    async def read(self, size):
        return await self.q.get()


class Writer:
    def __init__(self, peer=VM_PEER, deliver=None):
        self.peer, self.deliver = peer, deliver
        self.data = []
        self.closed = self.waited = False

    def get_extra_info(self, key):
        return (self.peer, 12345) if key == 'peername' else None

    def write(self, data):
        self.data.append(data)
        if self.deliver:
            self.deliver(data)

    async def drain(self):
        await asyncio.sleep(0)

    def can_write_eof(self):
        return True

    def write_eof(self):
        pass

    def close(self):
        self.closed = True

    async def wait_closed(self):
        self.waited = True


class Journal:
    def __init__(self, fail=False):
        self.events = []
        self.final = None
        self.fail = fail

    def emit(self, event):
        if self.fail:
            raise OSError('SYNTHETIC-SECRET')
        self.events.append(event)

    def finish(self, event):
        self.final = event


class Listener:
    def __init__(self):
        self.closed = self.waited = False

    def close(self):
        self.closed = True

    async def wait_closed(self):
        self.waited = True


class JournalTests(unittest.TestCase):
    def test_explicit_empty_passive_path_never_falls_back_to_legacy_server(self):
        with patch.object(sys, 'argv', ['bridge.py', '--observe-vitals', '']):
            with patch.object(sys, 'stderr', io.StringIO()):
                with patch.object(module.asyncio, 'run') as run:
                    with self.assertRaises(SystemExit) as stopped:
                        runpy.run_path(str(Path(__file__).resolve().parents[2] / 'gateway/bridge.py'), run_name='__main__')
                    self.assertEqual(stopped.exception.code, 2)
                    run.assert_not_called()

    def test_exclusive_private_file_and_reserved_loss_summary(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'capture.ndjson'
            journal = CaptureJournal(path)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            with self.assertRaises(FileExistsError):
                CaptureJournal(path)
            with patch.object(module, 'MAX_JOURNAL_BYTES', 4600):
                journal.emit({'type': 'start'})
                with self.assertRaisesRegex(ValueError, '^journal_unavailable$'):
                    journal.emit({'type': 'test', 'data': 'x' * 1000})
                journal.finish({'type': 'capture_stopped'})
            rows = [json.loads(x) for x in path.read_text().splitlines()]
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[-1]['journal_failure'], 'journal_write_or_limit')
            self.assertTrue(journal.closed)
            self.assertLess(path.stat().st_size, 4600)

    def test_short_writes_and_io_error_text_do_not_enter_output(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'capture.ndjson'
            journal = CaptureJournal(path)
            write = os.write
            with patch.object(module.os, 'write', side_effect=lambda fd, data: write(fd, data[:3])):
                journal.emit({'type': 'short_write'})
            with patch.object(module.os, 'write', side_effect=OSError('SYNTHETIC-SECRET')):
                with self.assertRaisesRegex(ValueError, '^journal_unavailable$'):
                    journal.emit({'type': 'fails'})
            journal.finish({'type': 'capture_stopped'})
            self.assertNotIn('SYNTHETIC-SECRET', path.read_text())
            self.assertEqual(json.loads(path.read_text().splitlines()[0])['type'], 'short_write')


class CaptureTests(unittest.IsolatedAsyncioTestCase):
    async def asyncTearDown(self):
        await asyncio.sleep(0)
        self.assertFalse([t for t in asyncio.all_tasks() if t is not asyncio.current_task()])

    async def test_zone_instances_and_connection_ids_stay_separate(self):
        journal = Journal()
        capture = PassiveCapture(journal, {20167: 33167})
        for number, slot in ((1, 0), (2, 2)):
            challenge = frame(b'\x65', 17, 93)
            body = struct.pack('<BB14HB', 0xbc, slot, *range(14), 0)
            reply = frame(b'SYNTHETIC-SECRET', 17, 93)
            cr = Reader()
            def deliver(data):
                if data == challenge:
                    cr.q.put_nowait(reply)
                    cr.q.put_nowait(b'')
            cw, sw = Writer(deliver=deliver), Writer()
            sr = Reader(challenge, frame(body, 17, 93), b'')
            with patch.object(module.asyncio, 'open_connection', return_value=(sr, sw)) as connect:
                capture.accepted(cr, cw, 20167)
                await asyncio.gather(*list(capture.tasks))
                connect.assert_awaited_once_with('127.0.0.1', 33167)
            self.assertEqual(sw.data, [reply])
            self.assertTrue(cw.closed and cw.waited and sw.closed and sw.waited)
            records = [e for e in journal.events if e['type'] == 'vitals' and e['connection_id'] == number]
            self.assertEqual([e['data'] for e in records], [body.hex()])
        self.assertEqual(capture.connections_completed, 2)
        self.assertEqual(capture.observation_failures, 0)
        self.assertNotIn('SYNTHETIC-SECRET', json.dumps(journal.events))

    async def test_non_zone_opaque_even_for_invalid_frames(self):
        journal = Journal()
        capture = PassiveCapture(journal, {22005: 34005})
        cr, sr = Reader(b'SYNTHETIC-SECRET', b''), Reader(b'not a frame', b'')
        cw, sw = Writer(), Writer()
        with patch.object(module, 'NativeVitalsObserver', side_effect=AssertionError('not zone')):
            with patch.object(module.asyncio, 'open_connection', return_value=(sr, sw)):
                await capture.proxy(cr, cw, 22005, 1)
        self.assertEqual(sw.data, [b'SYNTHETIC-SECRET'])
        self.assertEqual(cw.data, [b'not a frame'])
        self.assertNotIn('SYNTHETIC-SECRET', json.dumps(journal.events))
        self.assertEqual(journal.events[-1]['observation']['summary']['scope'], 'opaque_transport_only')

    async def test_journal_failure_does_not_interrupt_forwarding(self):
        capture = PassiveCapture(Journal(fail=True), {22005: 34005})
        cw, sw = Writer(), Writer()
        with patch.object(module.asyncio, 'open_connection', return_value=(Reader(b'reply', b''), sw)):
            await capture.proxy(Reader(b'request', b''), cw, 22005, 1)
        self.assertEqual(cw.data, [b'reply'])
        self.assertEqual(sw.data, [b'request'])
        self.assertEqual(capture.observation_failures, 1)
        self.assertTrue(cw.waited and sw.waited)

    async def test_rejected_peers_and_limits_never_open_upstream(self):
        capture = PassiveCapture(Journal(), {22005: 34005})
        wrong, limit, stopping = Writer(peer='127.0.0.1'), Writer(), Writer()
        with patch.object(module.asyncio, 'open_connection') as connect:
            capture.accepted(Reader(), wrong, 22005)
            capture.serial = module.MAX_CONNECTIONS
            capture.accepted(Reader(), limit, 22005)
            capture.stopping = True
            capture.accepted(Reader(), stopping, 22005)
            await asyncio.gather(*list(capture.rejected_tasks))
            connect.assert_not_called()
        self.assertTrue(all(w.closed and w.waited for w in (wrong, limit, stopping)))

    async def test_upstream_failure_and_cancel_close_unrelayed_client(self):
        capture = PassiveCapture(Journal(), {22005: 34005})
        cw = Writer()
        with patch.object(module.asyncio, 'open_connection', side_effect=OSError('SYNTHETIC-SECRET')):
            await capture.proxy(Reader(), cw, 22005, 1)
        self.assertTrue(cw.closed and cw.waited)

        self.assertEqual(capture.connection_errors, 1)
        self.assertNotIn('SYNTHETIC-SECRET', json.dumps(capture.journal.events))
        entered = asyncio.Event()
        async def connect(*args):
            entered.set()
            await asyncio.Event().wait()
        cw = Writer()
        with patch.object(module.asyncio, 'open_connection', side_effect=connect):
            task = asyncio.create_task(capture.proxy(Reader(), cw, 22005, 2))
            await entered.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertTrue(cw.closed and cw.waited)

    async def test_rejection_close_and_peer_errors_are_sanitized(self):
        capture = PassiveCapture(Journal(), {22005: 34005})
        writer = Writer()
        def fail(*args):
            raise OSError('SYNTHETIC-SECRET')
        writer.get_extra_info = writer.close = fail
        with patch.object(module.asyncio, 'open_connection') as connect:
            capture.accepted(Reader(), writer, 22005)
            await asyncio.gather(*list(capture.rejected_tasks))
            connect.assert_not_called()
        self.assertTrue(writer.waited)
        self.assertTrue(capture.journal.events[-1]['initial_close_failed'])
        self.assertNotIn('SYNTHETIC-SECRET', json.dumps(capture.journal.events))

    async def test_partial_listener_failure_closes_prior_listener(self):
        capture = PassiveCapture(Journal(), {22005: 34005, 21286: 33286})
        listener = Listener()
        with patch.object(module.asyncio, 'start_server', side_effect=[listener, OSError('bind')]):
            with self.assertRaises(OSError):
                await capture.serve()
        self.assertTrue(listener.closed and listener.waited)
        self.assertEqual(capture.journal.final['prior_status'], 'starting')

    async def test_stop_collects_registered_connections_and_no_http_listener(self):
        journal = Journal()
        capture = PassiveCapture(journal, {22005: 34005, 20167: 33167})
        listeners, calls = [], []
        ready, connected = asyncio.Event(), asyncio.Event()
        cw, sw = Writer(), Writer()
        class WaitsForClients(Listener):
            async def wait_closed(inner):
                self.assertTrue(cw.closed and sw.closed,
                                'Accepted clients must close before server.wait_closed')
                await super().wait_closed()
        async def start(callback, host, port):
            calls.append((host, port))
            if port == 22005:
                callback(Reader(), cw)
            listener = WaitsForClients(); listeners.append(listener)
            if len(listeners) == 2:
                ready.set()
            return listener
        async def connect(*args):
            connected.set()
            return Reader(), sw
        with patch.object(module.asyncio, 'start_server', side_effect=start):
            with patch.object(module.asyncio, 'open_connection', side_effect=connect):
                task = asyncio.create_task(capture.serve())
                await ready.wait(); await connected.wait(); await asyncio.sleep(0)
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
        self.assertEqual(calls, [(module.VM_HOST, 22005), (module.VM_HOST, 20167)])
        self.assertTrue(all(s.closed and s.waited for s in listeners))
        self.assertTrue(cw.closed and cw.waited and sw.closed and sw.waited)
        self.assertEqual(journal.final['connections_cancelled'], 1)
        self.assertEqual(journal.final['persistence'], 'not_observed')
        self.assertEqual(journal.final['listener_wait_failures'], 0)

    async def test_one_listener_close_failure_does_not_skip_other_cleanup(self):
        capture = PassiveCapture(Journal(), {22005: 34005, 20167: 33167})
        good, bad = Listener(), Listener()
        def fail_close():
            raise OSError('SYNTHETIC-SECRET')
        bad.close = fail_close
        ready = asyncio.Event()
        async def start(callback, host, port):
            if port == 20167:
                ready.set()
                return good
            return bad
        with patch.object(module.asyncio, 'start_server', side_effect=start):
            task = asyncio.create_task(capture.serve())
            await ready.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertTrue(good.closed and good.waited and bad.waited)
        self.assertEqual(capture.journal.final['listener_close_failures'], 1)
        self.assertNotIn('SYNTHETIC-SECRET', json.dumps(capture.journal.final))
