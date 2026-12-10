"""Synthetic controllable streams only: no socket, service or actual native traffic."""
import asyncio
from copy import deepcopy
import json
import struct
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'gateway'))
from native_passive_relay import relay_streams
from native_vitals_observer import NativeVitalsObserver
from protocol import frame


SECRET = 'SYNTHETIC_AUTH_DO_NOT_LOG'


class Reader:
    def __init__(self, *chunks):
        self.queue = asyncio.Queue()
        for chunk in chunks:
            self.queue.put_nowait(chunk)
        self.cancelled = False

    async def read(self, size):
        assert size == 65536
        try:
            item = await self.queue.get()
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        if isinstance(item, BaseException):
            raise item
        return item


class Writer:
    def __init__(self, name, log, *, eof=True, fail=None, block=None):
        self.name, self.log, self.eof, self.fail, self.block = name, log, eof, fail, block
        self.data = []
        self.closed = False
        self.half_closed = asyncio.Event()
        self.wait_started = asyncio.Event()
        self.wait_cancelled = False
        self.drain_started = asyncio.Event()
        self.drain_cancelled = False

    def write(self, data):
        self.log.append((self.name, 'write', data))
        if self.fail == 'write':
            raise OSError(SECRET)
        self.data.append(data)

    async def drain(self):
        self.log.append((self.name, 'drain'))
        self.drain_started.set()
        if self.fail == 'drain':
            raise OSError(SECRET)
        if self.block == 'drain' or self.block == 'half_close' and self.half_closed.is_set():
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                self.drain_cancelled = True
                raise
        await asyncio.sleep(0)
        self.log.append((self.name, 'drained'))

    def can_write_eof(self):
        if self.fail == 'can_write_eof':
            raise OSError(SECRET)
        return self.eof

    def write_eof(self):
        self.log.append((self.name, 'write_eof'))
        if self.fail == 'write_eof':
            raise OSError(SECRET)
        self.half_closed.set()

    def close(self):
        self.log.append((self.name, 'close'))
        self.closed = True
        if self.fail == 'close':
            raise OSError(SECRET)

    async def wait_closed(self):
        self.wait_started.set()
        self.log.append((self.name, 'wait_closed'))
        if self.fail == 'wait_closed':
            raise OSError(SECRET)
        if self.block == 'wait_closed':
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                self.wait_cancelled = True
                raise
        await asyncio.sleep(0)


class Observer:
    def __init__(self, log, fail=None):
        self.log, self.fail = log, fail
        self.seen = []
        self.finished = []
        self.times = []

    def feed(self, direction, data, at_ms):
        self.log.append(('observer', direction, data))
        self.seen.append((direction, data)); self.times.append(at_ms)
        if self.fail == 'feed':
            raise ValueError(SECRET)
        if self.fail == 'cancel_feed':
            raise asyncio.CancelledError(SECRET)
        if self.fail == 'shape':
            return SECRET
        return [dict(type='frame', direction=direction, bytes=len(data), at_ms=at_ms)]

    def finish(self, direction, at_ms):
        self.finished.append(direction); self.times.append(at_ms)
        if self.fail == 'finish' and direction == 'tx':
            raise ValueError(SECRET)
        return [dict(type='finished', direction=direction, residual_bytes=1, at_ms=at_ms)]

    def summary(self):
        if self.fail == 'summary':
            raise ValueError(SECRET)
        return dict(complete=False, early_anchor=False,
                    directions={d: dict(finished=d in self.finished, residual_bytes=1) for d in ('tx', 'rx')})


class RelayTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.log, self.events = [], []
        self.observer = Observer(self.log)
        self.clock = lambda: asyncio.get_running_loop().time() * 1000

    async def asyncTearDown(self):
        await asyncio.sleep(0)
        self.assertFalse([t for t in asyncio.all_tasks() if t is not asyncio.current_task()])

    async def run_relay(self, cr, sr, cw=None, sw=None, **kw):
        cw = cw or Writer('client', self.log)
        sw = sw or Writer('server', self.log)
        kwargs = dict(observer=self.observer, emit=self.events.append, clock=self.clock,
                      grace_seconds=.02, close_seconds=.02)
        kwargs.update(kw)
        result = await relay_streams(cr, cw, sr, sw, **kwargs)
        self.assertTrue(cw.closed and sw.closed)
        self.assertNotIn(SECRET, json.dumps(result) + json.dumps(self.events))
        self.assertNotIn('save_ack', json.dumps(result))
        return result, cw, sw

    async def test_bidirectional_fragments_forward_before_observer_and_counts(self):
        tx = [SECRET.encode(), b'\x00', b'xyz']
        rx = [b'challenge+firstBC', b'\x01', b'lastBD']
        result, cw, sw = await self.run_relay(Reader(*tx, b''), Reader(*rx, b''))
        self.assertEqual(sw.data, tx); self.assertEqual(cw.data, rx)
        for direction, chunks, writer in [('tx', tx, 'server'), ('rx', rx, 'client')]:
            self.assertEqual([data for d, data in self.observer.seen if d == direction], chunks)
            for data in chunks:
                at = self.log.index(('observer', direction, data))
                write = self.log.index((writer, 'write', data))
                self.assertGreater(at, write)
                self.assertNotIn((writer, 'drain'), self.log[write:at])
            self.assertEqual(result['directions'][direction]['bytes'], sum(map(len, chunks)))
            self.assertEqual(result['directions'][direction]['chunks'], len(chunks))
        self.assertEqual(result['last_sequence'], 6)
        self.assertTrue(result['normal_transport_close'])
        self.assertFalse(result['forced_cancel'])
        self.assertEqual(result['termination'], 'both_eof')
        self.assertEqual(self.observer.finished, ['tx', 'rx'])
        self.assertEqual(self.observer.times, sorted(self.observer.times))
        self.assertEqual(self.events[-1]['type'], 'relay_closed')
        self.assertEqual(result['observation']['summary']['directions']['rx']['residual_bytes'], 1)

    async def test_native_reply_before_challenge_drain_retains_first_bc(self):
        challenge = frame(b'\x65', 17, 93)
        body = struct.pack('<BB14HB', 0xbc, 1, *range(14), 0)
        first_bc = frame(body, 17, 93)
        reply = frame(SECRET.encode(), 17, 93)
        cr, sr = Reader(), Reader(challenge, first_bc, b'')
        tx_drained = asyncio.Event()
        cw, sw = Writer('client', self.log), Writer('server', self.log)
        original_write = cw.write

        def deliver(data):
            original_write(data)
            if data == challenge:
                cr.queue.put_nowait(reply)
                cr.queue.put_nowait(b'')

        async def rx_drain():
            await tx_drained.wait()

        async def tx_drain():
            tx_drained.set()

        cw.write, cw.drain, sw.drain = deliver, rx_drain, tx_drain
        result, _, _ = await self.run_relay(cr, sr, cw, sw, observer=NativeVitalsObserver())
        self.assertEqual(cw.data, [challenge, first_bc])
        self.assertEqual(sw.data, [reply])
        self.assertTrue(result['normal_transport_close'])
        self.assertTrue(result['observation']['summary']['complete'])
        self.assertEqual([e['data'] for e in self.events if e['type'] == 'vitals'], [body.hex()])
        self.assertNotIn(reply.hex(), json.dumps(self.events))

    async def test_observed_frame_with_failed_drain_is_not_counted_as_forwarded(self):
        challenge = frame(b'\x65', 17, 93)
        body = struct.pack('<BB14HB', 0xbc, 1, *range(14), 0)
        chunk = challenge + frame(body, 17, 93)
        cw = Writer('client', self.log, fail='drain')
        result, _, _ = await self.run_relay(Reader(), Reader(chunk), cw,
                                          observer=NativeVitalsObserver())
        self.assertEqual([e['data'] for e in self.events if e['type'] == 'vitals'], [body.hex()])
        self.assertEqual(result['directions']['rx']['bytes'], 0)
        self.assertEqual(result['directions']['rx']['chunks'], 0)
        self.assertEqual(result['directions']['rx']['stop'], 'drain_error')
        self.assertFalse(result['normal_transport_close'])

    async def test_one_eof_retains_reverse_tail_before_finishing_observer(self):
        cr, sr = Reader(b''), Reader()
        cw, sw = Writer('client', self.log), Writer('server', self.log)
        task = asyncio.create_task(self.run_relay(cr, sr, cw, sw))
        await sw.half_closed.wait()
        self.assertEqual(self.observer.finished, [])
        sr.queue.put_nowait(b'tailBC'); sr.queue.put_nowait(b'tailBD'); sr.queue.put_nowait(b'')
        result, _, _ = await task
        self.assertEqual(cw.data, [b'tailBC', b'tailBD'])
        self.assertTrue(result['normal_transport_close'])

    async def test_eof_without_half_close_support_and_grace_timeout(self):
        for tail in (True, False):
            with self.subTest(tail=tail):
                sr = Reader(b'tail', b'') if tail else Reader()
                result, _, _ = await self.run_relay(Reader(b''), sr,
                                                   sw=Writer('server', self.log, eof=False))
                self.assertEqual(result['directions']['tx']['half_close'], 'unsupported')
                self.assertEqual(result['normal_transport_close'], tail)
                if not tail:
                    self.assertEqual(result['termination'], 'grace_timeout')
                    self.assertFalse(result['directions']['rx']['eof'])
                    self.assertEqual(result['directions']['rx']['stop'], 'forced_cancel')
                    self.assertTrue(sr.cancelled and result['forced_cancel'])

    async def test_read_write_drain_errors_and_read_timeout_do_not_log_exception(self):
        for stage in ('read', 'read_timeout', 'write', 'drain'):
            with self.subTest(stage=stage):
                cr = Reader(TimeoutError(SECRET) if stage == 'read_timeout' else OSError(SECRET)) if stage.startswith('read') else Reader(b'x')
                result, _, _ = await self.run_relay(cr, Reader(), sw=Writer('server', self.log, fail=stage))
                self.assertEqual(result['directions']['tx']['stop'], stage if stage.endswith('timeout') else stage+'_error')
                self.assertFalse(result['normal_transport_close'])
                self.assertEqual(result['directions']['tx']['bytes'], 0)
                self.assertEqual(result['termination'], 'direction_error')

    async def test_half_close_error_timeout_are_not_normal(self):
        for failure in ('can_write_eof', 'write_eof', 'half_close'):
            with self.subTest(failure=failure):
                sw = Writer('server', self.log, fail=failure, block=failure)
                result, _, _ = await self.run_relay(Reader(b''), Reader(b''), sw=sw)
                self.assertTrue(result['directions']['tx']['eof'])
                self.assertFalse(result['normal_transport_close'])
                self.assertEqual(result['directions']['tx']['stop'], 'half_close_timeout' if failure == 'half_close' else 'half_close_error')

    async def test_observer_errors_disable_recording_but_not_forwarding(self):
        for failure in ('feed', 'cancel_feed', 'shape', 'finish', 'summary'):
            with self.subTest(failure=failure):
                self.observer = Observer(self.log, failure)
                result, cw, sw = await self.run_relay(Reader(b'a', b'b', b''), Reader(b'c', b''))
                self.assertEqual(sw.data, [b'a', b'b']); self.assertEqual(cw.data, [b'c'])
                self.assertTrue(result['normal_transport_close'])
                self.assertTrue(result['observation']['stopped'])
                self.assertEqual(self.observer.finished, ['tx', 'rx'])

    async def test_emit_failure_once_and_final_emit_failure_return_incomplete(self):
        for final in (False, True):
            seen = []
            def emit(event):
                seen.append(deepcopy(event))
                if not final or event['type'] == 'relay_closed':
                    raise ValueError(SECRET)
            result, cw, sw = await self.run_relay(Reader(b'a', b'b', b''), Reader(b'c', b''), emit=emit)
            self.assertEqual(sw.data, [b'a', b'b']); self.assertEqual(cw.data, [b'c'])
            self.assertTrue(result['normal_transport_close'])
            self.assertEqual(result['observation']['failure'], 'emit_error')
            if not final:self.assertEqual(len(seen), 1)

    async def test_close_and_wait_closed_failures_are_independent(self):
        for failure in ('close', 'wait_closed', 'timeout'):
            with self.subTest(failure=failure):
                cw = Writer('client', self.log, fail=failure,
                            block='wait_closed' if failure == 'timeout' else None)
                result, _, sw = await self.run_relay(Reader(b''), Reader(b''), cw=cw)
                self.assertFalse(result['normal_transport_close'])
                self.assertEqual(result['writers']['server']['wait_closed'], 'ok')
                self.assertTrue(sw.closed and cw.wait_started.is_set())
                if failure == 'timeout':self.assertTrue(cw.wait_cancelled)
                for row in result['writers'].values():
                    self.assertTrue(row['close_started'] and row['wait_closed_started'])

    async def test_cancel_during_read_drain_and_repeated_cleanup_cancellation(self):
        for location in ('read', 'drain', 'cleanup'):
            with self.subTest(location=location):
                cr, sr = Reader(), Reader()
                cw = Writer('client', self.log, block='wait_closed' if location == 'cleanup' else None)
                sw = Writer('server', self.log, block='drain' if location == 'drain' else None)
                if location == 'drain':cr.queue.put_nowait(b'x')
                task = asyncio.create_task(relay_streams(cr,cw,sr,sw,observer=self.observer,
                    emit=self.events.append,clock=self.clock,grace_seconds=.02,close_seconds=.02))
                if location == 'drain':await sw.drain_started.wait()
                else:await asyncio.sleep(0)
                task.cancel()
                if location == 'cleanup':
                    await cw.wait_started.wait(); task.cancel()
                with self.assertRaises(asyncio.CancelledError):await task
                self.assertTrue(cw.closed and sw.closed)
                final = self.events[-1]
                self.assertEqual(final['type'], 'relay_closed')
                self.assertEqual(final['termination'], 'cancelled')
                self.assertFalse(final['normal_transport_close'])
                self.assertTrue(final['forced_cancel'])
                if location == 'drain':self.assertTrue(sw.drain_cancelled)
                if location == 'cleanup':self.assertTrue(cw.wait_cancelled)

    async def test_bad_clock_stops_observation_only(self):
        for clock in (lambda: True, lambda: float('nan'), lambda: -1,
                      iter([2, 1]).__next__, lambda: (_ for _ in ()).throw(ValueError(SECRET))):
            with self.subTest(clock=clock):
                result, _, sw = await self.run_relay(Reader(b'a', b'b', b''), Reader(b''),clock=clock)
                self.assertEqual(sw.data, [b'a', b'b'])
                self.assertTrue(result['normal_transport_close'])
                self.assertEqual(result['observation']['failure'], 'clock_error')

    async def test_timeout_parameters_rejected_before_touching_streams(self):
        for key, maximum in [('grace_seconds',30), ('close_seconds',10)]:
            for value in (True, 0, -1, float('inf'), float('nan'), maximum+.1, 10**1000, '1', None):
                with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                    await relay_streams(None,None,None,None,observer=None,emit=None,clock=None,**{key:value})


if __name__ == '__main__':
    unittest.main()
