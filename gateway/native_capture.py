"""Opt-in passive native capture using the existing private VM port mapping.

No HTTP, credential loading, game commands, authentication or reconnect logic.
The operator must own the account and freshly verify the VM and upstreams before
starting this mode. A journal is exclusive, bounded and never contains TX bodies.
"""
import asyncio
import json
import os
import time

from native_passive_relay import relay_streams
from native_vitals_observer import NativeVitalsObserver

VM_HOST = '192.168.134.1'
VM_PEER = '192.168.134.128'
MAX_CONNECTIONS = 64
MAX_ACTIVE = 16
MAX_JOURNAL_BYTES = 16 * 1024 * 1024
FINAL_RESERVE = 4096


class CaptureJournal:
    """One new file, no overwrite; failure disables recording, not forwarding."""

    def __init__(self, path):
        self.fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        self.bytes = 0
        self.failure = None
        self.closed = False

    def _write(self, event, limit):
        data = (json.dumps(event, ensure_ascii=True, allow_nan=False,
                           separators=(',', ':')) + '\n').encode('ascii')
        if self.bytes + len(data) > limit:
            raise ValueError('journal_limit')
        view = memoryview(data)
        while view:
            n = os.write(self.fd, view)
            if n <= 0:
                raise OSError('journal_write')
            self.bytes += n
            view = view[n:]

    def emit(self, event):
        if self.failure or self.closed:
            raise ValueError('journal_unavailable')
        try:
            self._write(event, MAX_JOURNAL_BYTES - FINAL_RESERVE)
        except Exception:
            self.failure = 'journal_write_or_limit'
            raise ValueError('journal_unavailable') from None

    def finish(self, event):
        if self.closed:
            return
        try:
            self._write(dict(event, journal_failure=self.failure), MAX_JOURNAL_BYTES)
        except Exception:
            self.failure = 'journal_final_write'
        finally:
            self.closed = True
            try:
                os.close(self.fd)
            except OSError:
                self.failure = 'journal_close_error'


class OpaqueObserver:
    """Login/manager transport has no protocol inspection or payload output."""

    def feed(self, direction, data, at_ms):
        return []

    def finish(self, direction, at_ms):
        return []

    def summary(self):
        return dict(scope='opaque_transport_only', persistence='not_observed')


class PassiveCapture:
    def __init__(self, journal, ports):
        self.journal = journal
        self.ports = dict(ports)
        self.tasks = set()
        self.rejected_tasks = set()
        self.serial = 0
        self.stopping = False
        self.connections_completed = 0
        self.observation_failures = 0
        self.connection_errors = 0
        self.connections_cancelled = 0

    def emit(self, event):
        try:
            self.journal.emit(event)
        except Exception:
            # relay gets the exception so its returned facts record the loss.
            raise ValueError('journal_unavailable') from None

    def metadata(self, kind, **fields):
        try:
            self.emit(dict(type=kind, at_ms=time.monotonic_ns() / 1e6, **fields))
        except Exception:
            pass

    async def close_unrelayed(self, writer):
        try:
            writer.close()
        except Exception:
            pass
        try:
            await asyncio.wait_for(writer.wait_closed(), 2)
        except (Exception, asyncio.CancelledError):
            pass

    def accepted(self, reader, writer, port):
        # Synchronous callback: register before yielding or beginning shutdown.
        try:
            peer = writer.get_extra_info('peername')
            allowed = isinstance(peer, tuple) and len(peer) >= 1 and peer[0] == VM_PEER
        except Exception:
            allowed = False
        if (self.stopping or not allowed or
                self.serial >= MAX_CONNECTIONS or len(self.tasks) >= MAX_ACTIVE):
            # Reject without reading any bytes or opening an upstream.
            close_failed = False
            try:
                writer.close()
            except Exception:
                close_failed = True
            # Bound even the rejected peer cleanup; surplus sockets are closed
            # immediately but do not acquire unlimited wait_closed tasks.
            waiting = len(self.rejected_tasks) < MAX_ACTIVE
            if waiting:
                task = asyncio.create_task(self.close_unrelayed(writer))
                self.rejected_tasks.add(task)
                task.add_done_callback(self.rejected_tasks.discard)
            self.metadata('connection_rejected', port=port, wait_scheduled=waiting,
                          initial_close_failed=close_failed)
            return
        self.serial += 1
        task = asyncio.create_task(self.proxy(reader, writer, port, self.serial))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def proxy(self, reader, writer, port, connection_id):
        upstream = None
        delegated = False
        fields = dict(connection_id=connection_id, port=port)
        self.metadata('connection_opening', **fields)
        try:
            ur, upstream = await asyncio.wait_for(
                asyncio.open_connection('127.0.0.1', self.ports[port]), 5)
            observer = NativeVitalsObserver() if port in (20167, 20168) else OpaqueObserver()
            def emit(event):
                self.emit(dict(event, **fields))
            delegated = True
            result = await relay_streams(reader, writer, ur, upstream,
                                        observer=observer, emit=emit,
                                        clock=lambda: time.monotonic_ns() / 1e6)
            self.connections_completed += 1
            observation = result['observation']
            if (observation['stopped'] or
                    (observation['summary'] or {}).get('stopped')):
                self.observation_failures += 1
        except asyncio.CancelledError:
            self.connections_cancelled += 1
            self.metadata('connection_cancelled', **fields)
            raise
        except Exception:
            self.connection_errors += 1
            self.metadata('connection_error', reason='upstream_or_relay_error', **fields)
        finally:
            if not delegated:
                writers = [writer] + ([upstream] if upstream is not None else [])
                await asyncio.gather(*(self.close_unrelayed(w) for w in writers))

    async def serve(self):
        servers = []
        status = 'starting'
        try:
            for port in self.ports:
                server = await asyncio.start_server(
                    lambda r, w, p=port: self.accepted(r, w, p), VM_HOST, port)
                servers.append(server)
            status = 'listening'
            self.metadata('capture_listening', ports=list(self.ports))
            print('Passive native capture listening on private VM interface only.', flush=True)
            await asyncio.Event().wait()
        finally:
            self.stopping = True
            listener_close_failures = 0
            for server in servers:
                try:
                    server.close()
                except Exception:
                    listener_close_failures += 1
            async def cleanup():
                # Recent asyncio servers wait for accepted clients too. Close
                # owned streams before waiting for the server to become closed.
                owned = list(self.tasks)
                for task in owned:
                    task.cancel()
                await asyncio.gather(*owned, return_exceptions=True)
                await asyncio.gather(*list(self.rejected_tasks), return_exceptions=True)
                waits = await asyncio.gather(
                    *(asyncio.wait_for(s.wait_closed(), 2) for s in servers),
                    return_exceptions=True)
                self.journal.finish(dict(type='capture_stopped', prior_status=status,
                                         connections=self.serial,
                                         connections_completed=self.connections_completed,
                                         observation_failures=self.observation_failures,
                                         connection_errors=self.connection_errors,
                                         connections_cancelled=self.connections_cancelled,
                                         listener_close_failures=listener_close_failures,
                                         listener_wait_failures=sum(isinstance(x, BaseException) for x in waits),
                                         persistence='not_observed'))
            task = asyncio.create_task(cleanup())
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    continue
            task.result()


async def run_capture(path, ports):
    journal = CaptureJournal(path)
    capture = PassiveCapture(journal, ports)
    await capture.serve()
