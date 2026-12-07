"""T556 pure driver checks; no server, Chrome, original resources or live state."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1]/'browser/test_service_npc_art_offline.py'


def load():
    with patch.object(sys, 'path', [str(PATH.parent), *sys.path]):
        spec = importlib.util.spec_from_file_location('t556_driver', PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


probe = load()


class ServiceNpcBrowserDriverTests(unittest.TestCase):
    def test_import_and_help_are_inert(self):
        with patch('socket.socket', side_effect=AssertionError('No socket')), \
             patch('subprocess.Popen', side_effect=AssertionError('No process')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('No asset read')), \
             patch.object(Path, 'mkdir', side_effect=AssertionError('No output')), \
             patch.dict(sys.modules, {'playwright.sync_api': None}), \
             contextlib.redirect_stdout(io.StringIO()):
            driver = load()
            with self.assertRaises(SystemExit) as result:
                driver.main(['--help'])
            self.assertEqual(result.exception.code, 0)

    def test_exact_ina_lengths_and_uneven_npc90_frame_dwell(self):
        a, b = probe.source_cases()
        self.assertEqual((a['resource'], a['cycle_ms'], len(a['frames'])), (84, 3800, 4))
        self.assertEqual((b['resource'], b['cycle_ms'], len(b['frames'])), (90, 4150, 8))
        self.assertEqual(a['ina_frames'], [i//4 for i in range(16)])
        self.assertEqual(b['ina_frames'], [0, 0]+[i for i in range(1, 8) for _ in range(3)])
        for case in (a, b):
            checks = {v['elapsed']: v for v in case['checks']}
            for repeat in range(3):
                for step, expected in enumerate(case['ina_frames']):
                    edge = repeat*case['cycle_ms']+step*50
                    self.assertEqual(checks[edge]['source_frame'], expected)
                    self.assertEqual(checks[edge]['source_step'], step)
                    self.assertFalse(checks[edge]['loop_hold'])
                    if edge > 0:
                        self.assertIn(edge-1, checks)
                    self.assertIn(edge+1, checks)
            self.assertEqual({v['source_frame'] for v in case['checks']}, set(range(len(case['frames']))))
        checks = {v['elapsed']: v for v in b['checks']}
        for time, expected in ((99, 0), (100, 1), (249, 1), (250, 2), (999, 6), (1000, 7),
                               (1149, 7), (1150, 0), (4149, 0), (4150, 0), (4249, 0), (4250, 1)):
            self.assertEqual(checks[time]['source_frame'], expected, time)

    def test_reset_hold_and_three_cycle_boundaries(self):
        for case in probe.source_cases():
            checks = {v['elapsed']: v for v in case['checks']}
            active = len(case['ina_frames'])*50
            for repeat in range(3):
                start = repeat*case['cycle_ms']
                self.assertEqual(checks[start+active-1]['source_frame'], len(case['frames'])-1)
                for time in (start+active, start+active+1, start+active+1500, start+case['cycle_ms']-1):
                    self.assertTrue(checks[time]['loop_hold'])
                    self.assertEqual(checks[time]['source_frame'], 0)
                self.assertFalse(checks[start+case['cycle_ms']]['loop_hold'])

    def test_frozen_evidence_change_fails_before_decode(self):
        with patch.object(probe, 'sha', return_value='wrong'), \
             patch.object(Path, 'read_text', side_effect=AssertionError('No changed evidence read')):
            with self.assertRaisesRegex(ValueError, 'Frozen T555'):
                probe.source_cases()

    def test_fresh_output_blocks_existing_other_task_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root/'var/t556-service-npc-browser-existing').mkdir(parents=True)
            (root/'var/link').symlink_to(root.parent, target_is_directory=True)
            with patch.object(probe, 'ROOT', root):
                for name in ('var/t556-service-npc-browser-existing', 'var/t267-npc-browser-new',
                             'var/link/t556-service-npc-browser-new', '../t556-service-npc-browser-new', '.'):
                    with self.assertRaises(ValueError):
                        probe.fresh_output(name)
                self.assertEqual(probe.fresh_output('var/t556-service-npc-browser-new'),
                                 root/'var/t556-service-npc-browser-new')

    def test_reuses_static_isolation_without_replacing_helpers(self):
        helper = sys.modules['test_hair_avatar_offline']
        self.assertIs(probe.request_kind, helper.request_kind)
        self.assertIs(probe.static_files, helper.static_files)
        origin = 'http://127.0.0.1:39556'
        allowed = {'/npc/84.png', '/api/state'}
        self.assertEqual(probe.request_kind('GET', origin+'/npc/84.png', origin, allowed), 'static')
        for method, url in [('POST', origin+'/npc/84.png'), ('GET', origin+'/api/state'),
                            ('GET', 'http://127.0.0.1:18800/npc/84.png'), ('GET', origin+'/npc/84.png?q=1')]:
            self.assertEqual(probe.request_kind(method, url, origin, allowed), 'blocked')

    def test_cli_rejects_live_and_arbitrary_urls_without_launch(self):
        with patch('socket.socket', side_effect=AssertionError('No socket')), \
             patch.object(Path, 'mkdir', side_effect=AssertionError('No output')), \
             contextlib.redirect_stderr(io.StringIO()):
            for args in (['--live'], ['--url', 'http://127.0.0.1:18800'], ['--output', 'var/wrong-prefix']):
                with self.assertRaises(SystemExit) as result:
                    probe.main(args)
                self.assertEqual(result.exception.code, 2)

    def test_preflight_failure_preserved_and_no_server_or_browser_started(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            with patch.object(probe, 'ROOT', root), \
                 patch.object(probe, 'source_hashes', return_value={'source': 'stable'}), \
                 patch.object(probe, 'source_cases', side_effect=ValueError('original failure sentinel')), \
                 patch('socket.socket', side_effect=AssertionError('No socket')), \
                 patch('subprocess.Popen', side_effect=AssertionError('No process')), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(probe.run('var/t556-service-npc-browser-failure'), 1)
            report = json.loads((root/'var/t556-service-npc-browser-failure/report.json').read_text())
            self.assertEqual(report['failures'][0]['message'], 'original failure sentinel')
            self.assertEqual(report['failures'][0]['stage'], 'preflight')
            self.assertFalse(report['actual_browser'])
            self.assertFalse(report['actual_game_server'])
            self.assertTrue(report['synthetic'])
            self.assertTrue(report['source_hashes_stable'])
            self.assertEqual(set(report['cleanup'].values()), {'not_started'})
            self.assertEqual(report['screenshot_sha256'], {})

    def test_source_stability_failure_does_not_overwrite_original_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            with patch.object(probe, 'ROOT', root), \
                 patch.object(probe, 'source_hashes', side_effect=[{'source': 'start'}, {'source': 'end'}]), \
                 patch.object(probe, 'source_cases', side_effect=ValueError('first failure')), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(probe.run('var/t556-service-npc-browser-changed'), 1)
            report = json.loads((root/'var/t556-service-npc-browser-changed/report.json').read_text())
            self.assertEqual([f['stage'] for f in report['failures']], ['preflight', 'source_stability'])
            self.assertEqual(report['failures'][0]['message'], 'first failure')
            self.assertFalse(report['source_hashes_stable'])

    def test_server_cleanup_after_playwright_start_failure_without_real_io(self):
        class FakeServer:
            server_port = 39556
            shutdown_called = closed = False

            def serve_forever(self):
                raise AssertionError('Fake thread must not execute target')

            def shutdown(self):
                self.shutdown_called = True

            def server_close(self):
                self.closed = True

        class FakeThread:
            alive = False

            def __init__(self, **kwargs):
                pass

            def start(self):
                self.alive = True

            def is_alive(self):
                return self.alive

            def join(self, timeout):
                self.alive = False

        def start_failed():
            raise RuntimeError('playwright unavailable sentinel')

        server = FakeServer()
        api = SimpleNamespace(sync_playwright=lambda: SimpleNamespace(start=start_failed))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            with patch.object(probe, 'ROOT', root), \
                 patch.object(probe, 'source_hashes', return_value={'source': 'stable'}), \
                 patch.object(probe, 'source_cases', return_value=[]), \
                 patch.object(probe, 'static_files', return_value=[]), \
                 patch.object(probe.http.server, 'ThreadingHTTPServer', return_value=server), \
                 patch.object(probe.threading, 'Thread', FakeThread), \
                 patch.dict(sys.modules, {'playwright.sync_api': api}), \
                 patch('socket.socket', side_effect=AssertionError('No socket')), \
                 patch('subprocess.Popen', side_effect=AssertionError('No process')), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(probe.run('var/t556-service-npc-browser-start-failed'), 1)
            report = json.loads((root/'var/t556-service-npc-browser-start-failed/report.json').read_text())
            self.assertTrue(server.shutdown_called)
            self.assertTrue(server.closed)
            self.assertEqual(report['cleanup'], dict(server='closed', browser='not_started', playwright='not_started'))
            self.assertEqual(report['failures'][0]['message'], 'playwright unavailable sentinel')
            self.assertEqual(report['failures'][0]['stage'], 'playwright_start')


if __name__ == '__main__':
    unittest.main()
