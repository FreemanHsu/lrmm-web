"""Passive relay for already-owned streams; no connections, files or protocol writes.

Callbacks are synchronous. Stream awaits must cooperate with cancellation, as
asyncio StreamReader/StreamWriter do. Transport closure is not a persistence ACK.
"""
import asyncio
from copy import deepcopy
from math import isfinite


CHUNK_SIZE = 65536


def _seconds(value, maximum):
    try:
        valid = type(value) in (int, float) and 0 < value <= maximum and isfinite(value)
    except (OverflowError, ValueError):
        valid = False
    if not valid:
        raise ValueError('Invalid bounded relay timeout')
    return value


async def relay_streams(client_reader, client_writer, server_reader, server_writer,
                        *, observer, emit, clock, grace_seconds=3.0, close_seconds=2.0):
    """Write unchanged bytes, observe synchronously, then await transport drain.

    Observation proves write acceptance only. Successful forwarding counters are
    updated after drain; a captured frame cannot establish delivery or saving.
    EOF starts a bounded reverse-tail interval. Cancellation joins owned tasks,
    closes both writers and attempts the final event, then propagates cancellation.
    Observer/emit failures stop recording only; their exception text is discarded.
    """
    grace_seconds = _seconds(grace_seconds, 30)
    close_seconds = _seconds(close_seconds, 10)
    directions = {d: dict(chunks=0, bytes=0, last_sequence=0, eof=False,
                          stop=None, half_close='not_started') for d in ('tx', 'rx')}
    recording = dict(stopped=False, failure=None, summary=None)
    last_clock = None
    sequence = 0
    termination = None
    forced_cancel = False
    cancelled = False

    def stop_recording(reason):
        if not recording['stopped']:
            recording.update(stopped=True, failure=reason)

    def timestamp():
        nonlocal last_clock
        try:
            value = clock()
            if (type(value) not in (int, float) or not isfinite(value) or value < 0
                    or last_clock is not None and value < last_clock):
                raise ValueError('Invalid observation clock')
            last_clock = value
        except (Exception, asyncio.CancelledError):
            stop_recording('clock_error')
        return last_clock

    def publish(event):
        if recording['stopped']:
            return
        try:
            emit(deepcopy(event))
        except (Exception, asyncio.CancelledError):
            stop_recording('emit_error')

    def metadata(kind, **fields):
        at_ms = timestamp() if not recording['stopped'] else last_clock
        publish(dict(type=kind, at_ms=at_ms, **fields))

    def observe(direction, data):
        if recording['stopped']:
            return
        at_ms = timestamp()
        if recording['stopped']:
            return
        try:
            events = observer.feed(direction, data, at_ms)
            if type(events) is not list or any(type(e) is not dict for e in events):
                raise ValueError('Invalid observer output')
        except (Exception, asyncio.CancelledError):
            stop_recording('observer_feed_error')
            return
        for event in events:
            publish(event)

    async def pump(direction, reader, writer):
        nonlocal sequence
        state = directions[direction]
        stage = 'read'
        try:
            while True:
                stage = 'read'
                data = await reader.read(CHUNK_SIZE)
                if not data:
                    state.update(eof=True, stop='eof')
                    metadata('relay_eof', direction=direction)
                    stage = 'half_close'
                    if writer.can_write_eof():
                        state['half_close'] = 'started'
                        writer.write_eof()
                        await asyncio.wait_for(writer.drain(), close_seconds)
                        state['half_close'] = 'ok'
                    else:
                        state['half_close'] = 'unsupported'
                    return
                stage = 'write'
                writer.write(data)
                # Observe before yielding: the peer can answer a written
                # challenge while this direction's drain is still pending.
                # Never buffer for an observer frame or inspect TX contents.
                observe(direction, data)
                stage = 'drain'
                await writer.drain()
                sequence += 1
                state['chunks'] += 1
                state['bytes'] += len(data)
                state['last_sequence'] = sequence
        except asyncio.CancelledError:
            if state['stop'] is None:
                state['stop'] = 'forced_cancel'
            if state['half_close'] == 'started':
                state['half_close'] = 'cancelled'
            raise
        except Exception as error:
            reason = stage + ('_timeout' if isinstance(error, TimeoutError) else '_error')
            state['stop'] = reason
            if stage == 'half_close':
                state['half_close'] = 'timeout' if isinstance(error, TimeoutError) else 'error'
            metadata('relay_direction_error', direction=direction, reason=reason)

    async def close_writer(name, writer):
        status = dict(close_started=True, close='started',
                      wait_closed_started=False, wait_closed='not_started')
        metadata('relay_writer_close_started', writer=name)
        try:
            writer.close()
            status['close'] = 'ok'
        except (Exception, asyncio.CancelledError):
            status['close'] = 'error'
        status['wait_closed_started'] = True
        status['wait_closed'] = 'started'
        metadata('relay_writer_wait_started', writer=name)
        try:
            await asyncio.wait_for(writer.wait_closed(), close_seconds)
            status['wait_closed'] = 'ok'
        except asyncio.CancelledError:
            status['wait_closed'] = 'cancelled'
        except TimeoutError:
            status['wait_closed'] = 'timeout'
        except Exception:
            status['wait_closed'] = 'error'
        metadata('relay_writer_closed', writer=name, **status)
        return status

    tasks = [asyncio.create_task(pump('tx', client_reader, server_writer), name='native-relay-tx'),
             asyncio.create_task(pump('rx', server_reader, client_writer), name='native-relay-rx')]

    async def cleanup():
        nonlocal forced_cancel
        for task in tasks:
            if not task.done():
                forced_cancel = True
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        # Finish only after BOTH pumps stop: a one-sided EOF must not clear the
        # reverse direction's decoder while its legitimate tail is still read.
        for direction in ('tx', 'rx'):
            at_ms = timestamp() if not recording['stopped'] else last_clock
            try:
                events = observer.finish(direction, at_ms if at_ms is not None else 0)
                if type(events) is not list or any(type(e) is not dict for e in events):
                    raise ValueError('Invalid observer output')
            except (Exception, asyncio.CancelledError):
                stop_recording('observer_finish_error')
            else:
                for event in events:
                    publish(event)
        try:
            summary = observer.summary()
            if type(summary) is not dict:
                raise ValueError('Invalid observer summary')
            recording['summary'] = deepcopy(summary)
        except (Exception, asyncio.CancelledError):
            stop_recording('observer_summary_error')
        client_close, server_close = await asyncio.gather(
            close_writer('client', client_writer), close_writer('server', server_writer))
        writers = dict(client=client_close, server=server_close)
        normal = (not cancelled and not forced_cancel
                  and all(d['eof'] and d['stop'] == 'eof' for d in directions.values())
                  and all(w['close'] == w['wait_closed'] == 'ok' for w in writers.values()))
        result = dict(type='relay_closed', termination=termination,
                      directions=deepcopy(directions), writers=writers,
                      last_sequence=sequence, forced_cancel=forced_cancel,
                      normal_transport_close=normal, observation=deepcopy(recording))
        metadata('relay_closed', **{k: v for k, v in result.items() if k != 'type'})
        # The final emit can fail too. The returned facts must retain that loss;
        # on cancellation no return is possible and no saved evidence is claimed.
        result['observation'] = deepcopy(recording)
        return result

    try:
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        if any(d['stop'] not in (None, 'eof') for d in directions.values()):
            termination = 'direction_error'
        elif pending:
            _, pending = await asyncio.wait(pending, timeout=grace_seconds)
            if pending:
                termination = 'grace_timeout'
            elif any(d['stop'] != 'eof' for d in directions.values()):
                termination = 'direction_error'
            else:
                termination = 'both_eof'
        else:
            termination = 'both_eof'
    except asyncio.CancelledError:
        cancelled = True
        termination = 'cancelled'
    finally:
        cleaning = asyncio.create_task(cleanup(), name='native-relay-cleanup')
        while not cleaning.done():
            try:
                await asyncio.shield(cleaning)
            except asyncio.CancelledError:
                cancelled = True
                termination = 'cancelled'
                forced_cancel = True
        result = cleaning.result()
    if cancelled:
        raise asyncio.CancelledError
    return result
