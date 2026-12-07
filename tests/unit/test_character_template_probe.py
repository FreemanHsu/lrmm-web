"""T150 offline helpers only: every connection, state and result is synthetic."""
import _paths
import asyncio
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import probe_character_templates as probe


class Writer:
    def __init__(self):
        self.closing = False
    def close(self):
        self.closing = True
    def is_closing(self):
        return self.closing


class Connection:
    def __init__(self, role, trace):
        self.role, self.trace = role, trace
        self.writer = Writer()
        self.writes = []
        self.close_calls = 0
    async def send(self, payload, wrapped=False, guard=None):
        if guard is not None and not guard():
            raise RuntimeError('synthetic secret must not escape')
        self.writes.append(payload)
        self.trace('send', self.role, payload[0], len(payload))
    async def close(self):
        self.close_calls += 1
        self.writer.closing = True


class Client:
    def __init__(self, packet=None, phase=None, trace=None):
        self._closed = False
        self._close_wait_incomplete = False
        self.connections = []
        self.trace = trace or (lambda *args: None)
        self.phase = phase or (lambda *args: None)
        self.on_login_status = None
    async def _open(self, port, index, role):
        conn = Connection(role, self.trace)
        self.connections.append(conn)
        return conn
    async def close(self):
        self._closed = True
        for conn in self.connections:
            await conn.close()
    async def creation_templates(self):
        try:
            self.phase('login')
            login = await self._open(22005, 100, 'login')
            for body in (b'\x0a' + bytes(4), b'\x15' + bytes(54), b'\x1b\0'):
                await login.send(body)
            await login.close()
            self.phase('characters')
            manager = await self._open(21286, 29, 'manager')
            self.on_login_status({'stage': 'manager_auth', 'shape': 'valid', 'result': 2})
            for body in (bytes(45), b'\x02', b'\x03'):
                await manager.send(body, True)
            self.trace('receive', 'manager', 3, 28)
            return synthetic_result()
        finally:
            await self.close()


def synthetic_result():
    return {'templates': [dict(type=t, str=1, dex=2, aim=3, luck=4, points=5,
                              raw_tail='TAIL-SECRET') for t in (13, 2)],
            'characters': [dict(slot=7, type=255, level=65535, name='NAME-SECRET',
                                stats='STATS-SECRET')],
            'manager_login_result': 2, 'auth': 'AUTH-SECRET'}


class ProbeHelpers(unittest.TestCase):
    def test_import_and_digest_are_offline_and_do_not_import_client_or_settings(self):
        code = '''import sys
sys.path.insert(0, 'tools')
def forbidden(event, args):
    if event.startswith('socket.'): raise AssertionError('network forbidden')
sys.addaudithook(forbidden)
import probe_character_templates as p
assert 'client' not in sys.modules and 'settings' not in sys.modules
assert p.main(['--print-source-digest']) == 0
assert 'client' not in sys.modules and 'settings' not in sys.modules
'''
        result = subprocess.run([sys.executable, '-B', '-c', code], cwd=probe.ROOT,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r'^[a-f0-9]{64}\n$')

    def test_digest_deterministic_and_changes_with_source(self):
        self.assertEqual(probe.source_digest({'b': '2', 'a': '1'}), probe.source_digest({'a': '1', 'b': '2'}))
        self.assertNotEqual(probe.source_digest({'a': '1'}), probe.source_digest({'a': '2'}))
        hashes = probe.source_hashes()
        self.assertIn('gateway/client.py', hashes)
        self.assertIn('gateway/character_creation.py', hashes)
        self.assertIn('tools/probe_character_templates.py', hashes)
        self.assertTrue(all((k.startswith('gateway/') and k.endswith('.py'))
                            or k == 'tools/probe_character_templates.py' for k in hashes))

    def test_digest_reads_python_sources_not_local_configuration(self):
        # A source module may legitimately contain "configuration" in its name.
        # Verify actual reads, including a forbidden adjacent config sentinel.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            (root / 'gateway').mkdir()
            (root / 'tools').mkdir()
            source = root / 'gateway/starter_reward_configuration.py'
            source.write_text('# Public source, no credentials\n')
            script = root / 'tools/probe_character_templates.py'
            script.write_text('# Probe source\n')
            for path in (root / 'config.local.json', root / 'gateway/config.local.json'):
                path.write_text('MUST-NOT-BE-READ')
            allowed = {source, script}
            reads = []
            original = Path.read_bytes
            def guarded(path):
                self.assertIn(path, allowed)
                reads.append(path)
                return original(path)
            with patch.object(probe, 'ROOT', root), patch.object(probe, '__file__', str(script)), \
                    patch.object(Path, 'read_bytes', guarded):
                hashes = probe.source_hashes()
            self.assertEqual(set(reads), allowed)
            self.assertEqual(set(hashes), {'gateway/starter_reward_configuration.py',
                                         'tools/probe_character_templates.py'})

    def test_arguments_fail_before_any_network_without_echoing_secrets(self):
        for args in ([], ['--exclusive-root-lease'], ['--unknown=SECRET'],
                     ['--source-digest', 'SECRET'], ['--print-source-digest', '--output', 'SECRET'],
                     ['--exclusive-root-lease', '--read-only-templates', '--source-digest', 'wrong', '--output', 'var/x']):
            with self.subTest(args=args), patch.object(probe, 'gateway_state', side_effect=AssertionError), \
                    patch.object(probe, 'run_client', side_effect=AssertionError), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(probe.main(args), 1)
                self.assertNotIn('SECRET', output.getvalue())
                self.assertEqual(json.loads(output.getvalue())['error'], {'reason': 'arguments'})

    def test_fresh_output_existing_and_symlink_paths_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(probe, 'ROOT', Path(tmp).resolve()):
            root = Path(tmp).resolve()
            (root / 'var').mkdir()
            (root / 'var/existing').mkdir()
            (root / 'var/link').symlink_to(root / 'var/existing')
            (root / 'var/dangling').symlink_to(root / 'var/missing')
            for name in ('var', '../outside', 'var/existing', 'var/link/new', 'var/dangling'):
                with self.subTest(name=name), self.assertRaises(probe.ProbeFailure):
                    probe.fresh_output(name)
            self.assertEqual(probe.fresh_output('var/new/nested'), root / 'var/new/nested')
            (root / 'var').rename(root / 'real-var')
            (root / 'var').symlink_to(root / 'real-var')
            with self.assertRaises(probe.ProbeFailure):
                probe.fresh_output('var/new')

    def test_result_whitelist_keeps_wire_order_and_type(self):
        value = probe.public_result(synthetic_result())
        self.assertEqual([r['type'] for r in value['templates']], [13, 2])
        self.assertEqual(value['characters'], [dict(slot=7, type=255, level=65535)])
        self.assertEqual(value['occupied_slots'], [7])
        self.assertEqual(value['character_count'], 1)
        self.assertNotIn('SECRET', json.dumps(value))
        for row in value['templates']:
            self.assertEqual(set(row), {'type', 'str', 'dex', 'aim', 'luck', 'points'})
        value['templates'][0]['type'] = 1
        self.assertEqual(synthetic_result()['templates'][0]['type'], 13)

    def test_notice_summary_drops_entries_and_rejects_bad_metadata(self):
        raw = synthetic_result()
        raw['manager_notices'] = [dict(kind='guild_mark_list', gms_num=2, more=False,
                                      entry_count=1, entries='UNNEEDED-DATA')]
        result = probe.public_result(raw)
        self.assertEqual(result['manager_notices'], [dict(kind='guild_mark_list', gms_num=2,
                                                        more=False, entry_count=1)])
        self.assertNotIn('UNNEEDED', json.dumps(result))
        for field, value in (('gms_num', True), ('more', 0), ('entry_count', 601), ('kind', 'unknown')):
            bad = synthetic_result()
            bad['manager_notices'] = [{**raw['manager_notices'][0], field: value}]
            with self.assertRaises(probe.ProbeFailure): probe.public_result(bad)

    def test_result_rejects_invalid_values_without_partial_output(self):
        for field, value in (('type', 16), ('points', 'SECRET'), ('luck', True)):
            raw = synthetic_result()
            raw['templates'][-1][field] = value
            with self.assertRaises(probe.ProbeFailure):
                probe.public_result(raw)
        for value in ('SECRET', 77, True):
            with self.assertRaises(probe.ProbeFailure):
                probe.manager_result(value)

    def test_external_error_text_and_traceback_are_never_recorded(self):
        self.assertEqual(probe.safe_error(RuntimeError('AUTH-SECRET')), {'type': 'RuntimeError'})
        self.assertEqual(probe.safe_error(probe.ProbeFailure('AUTH-SECRET')), {'reason': 'public_result'})

    def test_http_is_fixed_get_without_proxy_or_redirect(self):
        class Response:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): return json.dumps(dict(mode='standalone', phase='offline', connected=False,
                                                   ready=False, epoch=7, token='SECRET')).encode()
        requests = []
        def build(*handlers):
            self.assertEqual(handlers[0].proxies, {})
            self.assertIsInstance(handlers[1], probe.NoRedirect)
            return types.SimpleNamespace(open=lambda req, timeout: (requests.append(req), Response())[1])
        with patch.object(probe.urllib.request, 'build_opener', side_effect=build):
            state = probe.gateway_state()
        self.assertEqual(requests[0].full_url, 'http://127.0.0.1:18800/api/state')
        self.assertEqual(requests[0].get_method(), 'GET')
        self.assertIsNone(requests[0].data)
        self.assertNotIn('SECRET', json.dumps(state))
        with self.assertRaises(probe.ProbeFailure):
            probe.NoRedirect().redirect_request(None, None, 302, 'SECRET', {}, 'http://secret')

    def test_main_preflight_order_final_state_source_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(probe, 'ROOT', Path(tmp).resolve()), \
                patch.object(probe, 'source_hashes', return_value={'source': 'synthetic'}), \
                patch.object(probe, 'commit', return_value='a' * 40):
            events = []
            state = dict(mode='standalone', phase='offline', connected=False, ready=False, epoch=4)
            def get_state():
                events.append('state')
                return state.copy()
            async def run(report, guard):
                events.append('client')
                report.update(probe.public_result(synthetic_result()))
            args = ['--exclusive-root-lease', '--read-only-templates', '--source-digest',
                    probe.source_digest({'source': 'synthetic'}), '--output', 'var/probe']
            with patch.object(probe, 'gateway_state', side_effect=get_state), \
                    patch.object(probe, 'run_client', side_effect=run), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(probe.main(args), 0)
                original = (Path(tmp) / 'var/probe/report.json').read_bytes()
                self.assertEqual(probe.main(args), 1)
                self.assertEqual((Path(tmp) / 'var/probe/report.json').read_bytes(), original)
            self.assertEqual(events, ['state', 'client', 'state'])
            self.assertNotIn(b'SECRET', original)
            report = json.loads(original)
            self.assertTrue(report['gateway_unchanged'] and report['source_stable'])

    def test_main_refuses_nonoffline_without_importing_or_running_client(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(probe, 'ROOT', Path(tmp).resolve()), \
                patch.object(probe, 'source_hashes', return_value={}), \
                patch.object(probe, 'commit', return_value='a' * 40), \
                patch.object(probe, 'gateway_state', side_effect=probe.ProbeFailure('offline')), \
                patch.object(probe, 'run_client') as client, contextlib.redirect_stdout(io.StringIO()):
            args = ['--exclusive-root-lease', '--read-only-templates', '--source-digest',
                    probe.source_digest({}), '--output', 'var/probe']
            self.assertEqual(probe.main(args), 1)
            client.assert_not_called()
            report = json.loads((Path(tmp) / 'var/probe/report.json').read_text())
            self.assertFalse(report['gateway_unchanged'])


    def test_main_detects_source_or_epoch_drift_and_sanitizes_failure(self):
        for mode in ('source', 'epoch', 'exception'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp, \
                    patch.object(probe, 'ROOT', Path(tmp).resolve()), \
                    patch.object(probe, 'commit', return_value='a' * 40), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                state = dict(mode='standalone', phase='offline', connected=False, ready=False, epoch=4)
                after = {**state, 'epoch': 5} if mode == 'epoch' else state.copy()
                sources = [{}, {}, {'changed': 'synthetic'} if mode == 'source' else {}]
                async def run(report, guard):
                    if mode == 'exception':
                        raise RuntimeError('AUTH-SECRET')
                args = ['--exclusive-root-lease', '--read-only-templates', '--source-digest',
                        probe.source_digest({}), '--output', 'var/probe']
                with patch.object(probe, 'source_hashes', side_effect=sources), \
                        patch.object(probe, 'gateway_state', side_effect=[state, after]), \
                        patch.object(probe, 'run_client', side_effect=run):
                    self.assertEqual(probe.main(args), 1)
                report_text = (Path(tmp) / 'var/probe/report.json').read_text()
                self.assertNotIn('SECRET', report_text + output.getvalue())
                report = json.loads(report_text)
                expected = {'source': {'reason': 'source_changed'}, 'epoch': {'reason': 'epoch_changed'},
                            'exception': {'type': 'RuntimeError'}}[mode]
                self.assertTrue(any(all(error.get(k) == v for k, v in expected.items())
                                    for error in report['errors']))

    def test_preflight_source_drift_never_runs_client(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(probe, 'ROOT', Path(tmp).resolve()), \
                patch.object(probe, 'commit', return_value='a' * 40), \
                patch.object(probe, 'source_hashes', side_effect=[{}, {'change': 'synthetic'}, {}]), \
                patch.object(probe, 'gateway_state', return_value=dict(mode='standalone', phase='offline',
                             connected=False, ready=False, epoch=4)), \
                patch.object(probe, 'run_client') as client, contextlib.redirect_stdout(io.StringIO()):
            args = ['--exclusive-root-lease', '--read-only-templates', '--source-digest',
                    probe.source_digest({}), '--output', 'var/probe']
            self.assertEqual(probe.main(args), 1)
            client.assert_not_called()


class ProbeGuards(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.guard = probe.Guard()
        self.client = Client(trace=self.guard.trace)
        self.guard.install(self.client)

    async def test_endpoint_counterexamples_fail_before_open(self):
        for args in ((20167, 29, 'zone'), (21286, 29, 'zone'), (22005, 29, 'manager'),
                     (21287, 29, 'manager'), (21286, 100, 'manager')):
            with self.assertRaises(probe.ProbeFailure):
                await self.client._open(*args)
        self.assertEqual(self.client.connections, [])
        await self.client._open(22005, 100, 'login')
        with self.assertRaises(probe.ProbeFailure):
            await self.client._open(22005, 100, 'login')
        self.assertEqual(len(self.client.connections), 1)

    async def test_every_forbidden_opcode_and_bad_query_length_blocked_before_send(self):
        manager = await self.client._open(21286, 29, 'manager')
        for opcode in range(256):
            if opcode in (0, 2, 3): continue
            with self.assertRaises(probe.ProbeFailure):
                await manager.send(bytes([opcode]), True)
        for payload in (b'', b'\x02\0', b'\x03\0', b'\x02' * 45, bytearray(b'\x03')):
            with self.assertRaises(probe.ProbeFailure):
                await manager.send(payload, True)
        self.assertEqual(manager.writes, [])
        await manager.send(bytes(45), True)
        await manager.send(b'\x02', True)
        for payload in (b'\x02', bytes(45)):
            with self.assertRaises(probe.ProbeFailure):
                await manager.send(payload, True)
        await manager.send(b'\x03', True)
        with self.assertRaises(probe.ProbeFailure):
            await manager.send(b'\x03', True)
        self.assertEqual(manager.writes, [bytes(45), b'\x02', b'\x03'])

    async def test_login_opcode_guard_and_downstream_guard_preserved(self):
        login = await self.client._open(22005, 100, 'login')
        for payload in (b'\x05', b'\x06', b'\x0a', b'\x15' + bytes(54)):
            with self.assertRaises(probe.ProbeFailure):
                await login.send(payload)
        with self.assertRaises(RuntimeError):
            await login.send(b'\x0a' + bytes(4), guard=lambda: False)
        self.assertEqual(login.writes, [])
        with self.assertRaises(probe.ProbeFailure):
            await login.send(b'\x0a' + bytes(4))

    async def test_trace_contains_only_metadata(self):
        self.guard.trace('receive', 'manager', 3, 28)
        self.guard.trace('receive', 'manager', 3, 28)
        self.assertEqual(self.guard.evidence()['opcode_counts'],
                         [dict(role='manager', direction='receive', opcode=3, length=28, count=2)])
        for values in (('receive', 'zone', 3, 28), ('receive', 'manager', 'SECRET', 28)):
            with self.assertRaises(probe.ProbeFailure):
                self.guard.trace(*values)

    async def test_run_client_double_cleanup_and_sanitized_report(self):
        report = {'errors': []}
        with patch.dict(sys.modules, {'client': types.SimpleNamespace(GameClient=Client)}):
            await probe.run_client(report, self.guard)
        self.assertNotIn('SECRET', json.dumps(report))
        self.assertIs(report['close_wait_incomplete'], False)
        self.assertTrue(all(c['close_returned'] and c['writer_is_closing'] for c in report['connections']))
        self.assertTrue(all(c.close_calls >= 3 for c in self.guard.owned))
        self.assertEqual(report['manager_results'], [dict(stage='manager_auth', shape='valid', result=2)])
        self.assertEqual(report['phases'], ['login', 'characters'])

    async def test_failure_closes_every_owned_connection_even_when_client_close_raises(self):
        class Failing(Client):
            async def creation_templates(self):
                await self._open(22005, 100, 'login')
                await self._open(21286, 29, 'manager')
                raise RuntimeError('SECRET')
            async def close(self):
                raise OSError('SECRET')
        report = {'errors': []}
        with patch.dict(sys.modules, {'client': types.SimpleNamespace(GameClient=Failing)}):
            with self.assertRaises(RuntimeError):
                await probe.run_client(report, self.guard)
        self.assertTrue(all(c.writer.is_closing() for c in self.guard.owned))
        self.assertEqual(report['errors'], [{'stage': 'client_close', 'type': 'OSError'}])
        self.assertNotIn('SECRET', json.dumps(report))


    async def test_sticky_client_incomplete_close_flag_rejects_success(self):
        class Incomplete(Client):
            async def close(self):
                await super().close()
                self._close_wait_incomplete = True
        report = {'errors': []}
        with patch.dict(sys.modules, {'client': types.SimpleNamespace(GameClient=Incomplete)}):
            with self.assertRaises(probe.ProbeFailure) as error:
                await probe.run_client(report, self.guard)
        self.assertEqual(error.exception.reason, 'closure')
        self.assertTrue(report['close_wait_incomplete'])

    async def test_hanging_cleanup_is_bounded_and_all_writers_revoked(self):
        class Hanging(Client):
            async def creation_templates(self):
                first = await self._open(22005, 100, 'login')
                await self._open(21286, 29, 'manager')
                async def hang():
                    await asyncio.Future()
                first.close = hang
                raise RuntimeError('SECRET')
            async def close(self):
                await asyncio.Future()
        report = {'errors': []}
        with patch.dict(sys.modules, {'client': types.SimpleNamespace(GameClient=Hanging)}), \
                patch.object(probe, 'CLEANUP_TIMEOUT_SECONDS', .01):
            with self.assertRaises(RuntimeError):
                await asyncio.wait_for(probe.run_client(report, self.guard), 1)
        self.assertTrue(all(c.writer.is_closing() for c in self.guard.owned))
        self.assertTrue(any(e.get('type') == 'TimeoutError' for e in report['errors']))
        self.assertFalse(report['connections'][0]['close_returned'])
        self.assertTrue(report['connections'][1]['close_returned'])
        self.assertNotIn('SECRET', json.dumps(report))


if __name__ == '__main__':
    unittest.main()
