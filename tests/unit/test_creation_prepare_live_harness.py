"""T175 pure mock guard/exception checks. No actual HTTP/config/Chrome/process/game/SQL."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

SOURCE = Path(__file__).resolve().parents[1] / 'browser/test_character_creation_prepare_live.py'


def load():
    spec = importlib.util.spec_from_file_location('t175_pure_harness', SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load()


def waiting(prepared=False):
    counts = {f'manager:{d}:{op}': 1 for d in ('send', 'receive') for op in (0, 2)}
    counts['manager:receive:9'] = 2
    counts['manager:receive:7'] = 1
    value = dict(epoch=17, selection_id=5, status='waiting', characters=[dict(probe.TARGET,
        stats=[4, 4, 4], status=0, status_time=0, pets=[], tail='SECRET')])
    if prepared:
        counts.update({'manager:send:3': 1, 'manager:receive:3': 1})
        value['creation_templates'] = {'status': 'ready', 'templates': copy.deepcopy(probe.TEMPLATES)}
    return dict(mode='standalone', phase='selecting', connected=True, ready=False, epoch=17, retry=3,
        world=None, latest=[], packet_counts=counts, character_selection=value,
        transport=dict(manager_login_result=1, zone_connections=0, token='SECRET'), token='SECRET')


def closed(complete=True):
    state = waiting(True)
    state.update(epoch=18, phase='offline', connected=False, ready=False, character_selection=None)
    state['transport']['last_close'] = dict(epoch=17, complete=complete, roles=['login', 'manager'])
    return state


class FakeOpener:
    def __init__(self, current=None):
        self.current = current or waiting()
        self.calls = []

    def open(self, request, timeout):
        path = request if isinstance(request, str) else request.full_url
        method = 'GET' if isinstance(request, str) else request.method
        self.calls.append((method, path))
        if path.endswith('/api/config'):
            return io.BytesIO(b'{"token":"SECRET"}')
        if method == 'POST':
            if request.data != b'{}' or path != probe.ORIGIN + '/api/logout':
                raise AssertionError('Non-logout mock mutation')
            self.current = closed()
            return io.BytesIO(b'{}')
        return io.BytesIO(json.dumps(self.current).encode())


class CreationPrepareHarnessTests(unittest.TestCase):
    def test_import_is_inert(self):
        with patch('socket.socket', side_effect=AssertionError('network forbidden')), \
             patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
             patch('subprocess.check_output', side_effect=AssertionError('process forbidden')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('source forbidden')), \
             patch.dict(sys.modules, {'playwright.sync_api': None}):
            self.assertEqual(load().ORIGIN, 'http://127.0.0.1:18800')

    def test_missing_optins_block_before_http_or_process(self):
        options = [[], ['--exclusive-root-lease'], ['--allow-template-preparation'],
            ['--exclusive-root-lease', '--allow-template-preparation', '--output', 'var/unused'],
            ['--exclusive-root-lease', '--allow-template-preparation', '--output', 'var/unused', '--loaded-source-digest', 'wrong'],
            ['--print-source-digest', '--allow-template-preparation'], ['--allow-selection-login']]
        for args in options:
            with self.subTest(args=args), patch.object(probe, 'hashes', return_value={}), \
                 patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
                 patch('subprocess.check_output', side_effect=AssertionError('process forbidden')), \
                 patch('sys.stderr', new_callable=io.StringIO), self.assertRaises(SystemExit) as failure:
                probe.main(args)
            self.assertEqual(failure.exception.code, 2)

    def test_digest_mode_offline(self):
        with patch.object(probe, 'hashes', return_value={'file': 'sha'}), \
             patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
             patch('subprocess.check_output', side_effect=AssertionError('process forbidden')), \
             patch('sys.stdout', new_callable=io.StringIO) as out:
            self.assertEqual(probe.main(['--print-source-digest']), 0)
        self.assertEqual(out.getvalue().strip(), probe.digest({'file': 'sha'}))

    def test_source_and_head_drift_fail(self):
        for current, head in [({'file': 'other'}, 'head'), ({'file': 'sha'}, 'other')]:
            with patch.object(probe, 'hashes', return_value=current), patch.object(probe, 'commit', return_value=head), \
                 self.assertRaises(probe.helper.HarnessFailure):
                probe.unchanged({'file': 'sha'}, 'head')

    def test_source_collection_covers_actual_helpers_and_generated_assets(self):
        # Local repository bytes only; no gateway imports, original source or config.
        hashes = probe.hashes()
        for name in ('gateway/client.py', 'gateway/manager_notifications.py', 'gateway/manager_template_request.py',
                     'gateway/character_creation.py', 'gateway/character_selection_session.py',
                     'web/world-player.js', 'web/character-creation-ui.js', 'web/live-connection.js',
                     'tests/browser/test_character_selection_live.py', 'tests/browser/test_owner_pet_live.py',
                     'tests/browser/test_character_creation_prepare_live.py',
                     'web/character-creation/type0-head8569-rgb565.png',
                     'web/character-creation/character-creation-preview.json',
                     'docs/evidence/t154-normal-login-live-02/report.json'):
            self.assertIn(name, hashes)
        self.assertTrue(any(name.startswith('web/character-name-policy/') for name in hashes))
        self.assertEqual(len(probe.preview_candidates()), 12)
        self.assertEqual(probe.digest(probe.selection.historical_assets()), probe.BASELINE_DIGEST)

    def test_fresh_output_rejects_overwrite_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / 'var/existing').mkdir(parents=True)
            (root / 'var/link').symlink_to(root.parent, target_is_directory=True)
            with patch.object(probe.helper, 'ROOT', root):
                for value in ('var', '.', '../escape', '/tmp/escape', 'var/existing', 'var/link/escape'):
                    with self.subTest(value=value), self.assertRaises(probe.helper.HarnessFailure):
                        probe.fresh_output(value)
                self.assertEqual(probe.fresh_output('var/new'), root / 'var/new')

    def test_exact_post_bodies_stage_ownership_no_create_delete_cancel(self):
        identity = {'epoch': 17, 'selection_id': 5}
        chosen = {**identity, 'slot': 0, 'name': 'arlen1707'}
        allow = lambda path, stage, owned, body, expected=None: probe.permitted_request(
            'POST', probe.ORIGIN + path, set(), stage, owned, body, expected)
        self.assertTrue(allow('/api/login', 'login', False, {'select_character': True}))
        self.assertTrue(allow('/api/characters/templates', 'templates', True, identity, identity))
        self.assertTrue(allow('/api/characters/select', 'select', True, chosen, chosen))
        for stage in ('logout', 'cleanup'):
            self.assertTrue(allow('/api/logout', stage, True, {}))
        for stage in ('preflight', 'reload_attach', 'local_draft', 'templates', 'select', 'cleanup'):
            self.assertFalse(allow('/api/login', stage, False, {'select_character': True}))
        for path in ('/api/characters/create', '/api/characters/delete', '/api/characters/cancel', '/api/move',
                     '/api/buy', '/api/pet/summon', '/api/attack', '/api/fault'):
            for stage in ('templates', 'select', 'cleanup'):
                self.assertFalse(allow(path, stage, True, identity, identity))
        for change in ({'epoch': True}, {'selection_id': False}, {'epoch': 18}, {'extra': 'SECRET'}):
            self.assertFalse(allow('/api/characters/templates', 'templates', True, {**identity, **change}, identity))
        for change in ({'slot': False}, {'slot': 1}, {'name': 'SECRET'}, {'epoch': True}, {'selection_id': 6}):
            self.assertFalse(allow('/api/characters/select', 'select', True, {**chosen, **change}, chosen))
        for body in ({}, {'select_character': 1}, {'select_character': True, 'token': 'SECRET'}):
            self.assertFalse(allow('/api/login', 'login', False, body))
        self.assertFalse(allow('/api/login', 'login', True, {'select_character': True}))
        self.assertFalse(allow('/api/logout', 'cleanup', False, {}))
        self.assertFalse(allow('/api/logout', 'cleanup', True, identity))
        self.assertFalse(allow('/api/characters/templates', 'reload_attach', True, identity, identity))
        self.assertFalse(allow('/api/characters/templates', 'templates', True, identity))

    def test_fixed_get_no_remote_queries_websocket_unknown_api(self):
        for path in ('/', '/index.html', '/api/state', '/api/config', '/api/events'):
            self.assertTrue(probe.permitted_request('GET', probe.ORIGIN + path, {'/', '/index.html'}, 'preflight', False))
        for path in ('/api/characters/templates', '/api/login', '/unknown', '/api/state?token=SECRET',
                     '/api/events#SECRET', '/%61pi/state'):
            self.assertFalse(probe.permitted_request('GET', probe.ORIGIN + path, set(), 'preflight', False))
        for origin in ('http://localhost:18800', 'https://127.0.0.1:18800', 'http://127.0.0.1:18801',
                       'http://user@127.0.0.1:18800', 'http://remote.invalid', 'ws://127.0.0.1:18800'):
            self.assertFalse(probe.permitted_request('GET', origin + '/api/state', set(), 'preflight', False))
        with self.assertRaises(RuntimeError):
            probe.helper.NoRedirect().redirect_request(None, None, 302, '', {}, 'http://remote.invalid')

    def test_templates_exact_integer_rows_no_tails_or_default_fallback(self):
        value = waiting(True)['character_selection']['creation_templates']
        self.assertEqual(probe.templates(value), probe.TEMPLATES)
        for mutation in (lambda x: x.update(status='loading'), lambda x: x.update(raw='SECRET'),
                         lambda x: x['templates'].pop(), lambda x: x['templates'].reverse(),
                         lambda x: x['templates'][0].update(str=True), lambda x: x['templates'][0].update(points=4),
                         lambda x: x['templates'][1].update(type=0), lambda x: x['templates'][0].update(tail='SECRET')):
            bad = copy.deepcopy(value)
            mutation(bad)
            with self.assertRaises(probe.helper.HarnessFailure):
                probe.templates(bad)
        for bad in (None, {}, []):
            with self.assertRaises(probe.helper.HarnessFailure):
                probe.templates(bad)

    def test_waiting_exact_full_list_identity_auth_retry_and_zero_zone(self):
        first, ready = waiting(), waiting(True)
        roster = first['character_selection']['characters']
        choice = probe.validate_waiting(first, 17, 3)
        self.assertEqual(probe.validate_waiting(ready, 17, 3, True, roster), choice)
        for change in (lambda s: s.update(retry=4), lambda s: s.update(epoch=18), lambda s: s.update(world={}),
                       lambda s: s.update(latest=[{}]), lambda s: s.update(ready=True),
                       lambda s: s['transport'].update(manager_login_result=0),
                       lambda s: s['transport'].update(manager_login_result=True),
                       lambda s: s['transport'].update(zone_connections=1),
                       lambda s: s['character_selection']['characters'][0].update(name='SECRET2'),
                       lambda s: s['character_selection']['characters'][0].update(stats=[5, 4, 4]),
                       lambda s: s['character_selection']['characters'].append(dict(probe.TARGET)),
                       lambda s: s['character_selection'].update(status='submitted')):
            bad = copy.deepcopy(ready)
            change(bad)
            with self.assertRaises(probe.helper.HarnessFailure):
                probe.validate_waiting(bad, 17, 3, True, roster)
        with self.assertRaises(probe.helper.HarnessFailure):
            probe.validate_waiting(ready, 17, 3)  # No preexisting03/cache accepted.

    def test_opcode_audit_exact00_02_03_06_never04_05(self):
        before, ready = waiting()['packet_counts'], waiting(True)['packet_counts']
        probe.audit_packets(before)
        probe.audit_packets(ready, prepared=True)
        online = {**ready, 'manager:send:6': 1, 'manager:receive:6': 1, 'zone:send:100': 1, 'zone:send:105': 1}
        probe.audit_packets(online, prepared=True, selected=True)
        for opcode in range(256):
            if opcode not in (0, 2, 3, 6):
                with self.subTest(manager=opcode), self.assertRaises(probe.helper.HarnessFailure):
                    probe.audit_packets({**online, f'manager:send:{opcode}': 1}, True, True)
            if opcode not in (100, 105):
                with self.subTest(zone=opcode), self.assertRaises(probe.helper.HarnessFailure):
                    probe.audit_packets({**online, f'zone:send:{opcode}': 1}, True, True)
        for change in ({'manager:receive:7': 0}, {'manager:receive:7': 2}, {'manager:receive:5': 1}, {'manager:receive:4': 1}, {'manager:receive:9': 65},
                       {'manager:send:3': 2}, {'manager:receive:3': 0}, {'manager:receive:2': 2},
                       {'manager:receive:0': True}, {'manager:receive:88': 1}, {'zone:receive:101': 1}):
            with self.subTest(change=change), self.assertRaises(probe.helper.HarnessFailure):
                probe.audit_packets({**ready, **change}, True)

    def test_historical_t158_manager07_profile(self):
        report = json.loads((probe.ROOT / 'docs/evidence/t158-character-selection-live-01/report.json').read_text())
        row = next(row for row in report['steps'] if row['step'] == 'first_waiting')
        probe.audit_packets(row['packet_counts'])

    def test_redaction_discards_auth_and_unknown_original_list_fields(self):
        state = waiting(True)
        before = copy.deepcopy(state)
        self.assertNotIn('SECRET', json.dumps(probe.public_state(state)))
        self.assertEqual(state, before)
        for error in (ValueError('SECRET URL'), AssertionError('SECRET')):
            self.assertNotIn('SECRET', json.dumps(probe.safe_error(error)))

    def test_cleanup_only_owned_context_rechecked_before_post(self):
        opener = FakeOpener()
        self.assertTrue(probe.cleanup_owned(opener, lambda: opener.current, 17, 3)['complete'])
        self.assertEqual(opener.calls, [('GET', probe.ORIGIN + '/api/config'), ('POST', probe.ORIGIN + '/api/logout')])
        for change in ({'epoch': 18}, {'retry': 4}, {'mode': 'legacy'}, {'epoch': True}):
            opener = FakeOpener({**waiting(), **change})
            with self.assertRaises(probe.helper.HarnessFailure):
                probe.cleanup_owned(opener, lambda: opener.current, 17, 3)
            self.assertEqual(opener.calls, [])
        opener = FakeOpener()
        states = iter([waiting(), {**waiting(), 'epoch': 19}])
        with self.assertRaises(probe.helper.HarnessFailure):
            probe.cleanup_owned(opener, lambda: next(states), 17, 3)
        self.assertEqual(opener.calls, [('GET', probe.ORIGIN + '/api/config')])

    def test_cleanup_offline_requires_matching_complete_close(self):
        opener = FakeOpener(closed())
        probe.cleanup_owned(opener, lambda: opener.current, 17, 3)
        self.assertEqual(opener.calls, [])
        for change in (lambda s: s['transport'].pop('last_close'),
                       lambda s: s['transport']['last_close'].update(complete=False),
                       lambda s: s['transport']['last_close'].update(epoch=16),
                       lambda s: s['transport']['last_close'].update(roles=['login', 'login']),
                       lambda s: s.update(epoch=20), lambda s: s.update(retry=4)):
            bad = closed()
            change(bad)
            opener = FakeOpener(bad)
            with self.assertRaises(probe.helper.HarnessFailure):
                probe.cleanup_owned(opener, lambda: opener.current, 17, 3)
            self.assertEqual(opener.calls, [])

    def run_mock_main(self, opener, fake_playwright=None, drift=False):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / 'var').mkdir()
            with patch.object(probe.helper, 'ROOT', root), patch.object(probe, 'hashes', side_effect=[{}, {'drift': 'yes'}] if drift else None, return_value={}), \
                 patch.object(probe, 'commit', return_value='frozen'), \
                 patch.object(probe.selection, 'historical_assets', return_value={}), \
                 patch.object(probe, 'preview_candidates', return_value=[]), \
                 patch.object(probe.helper, 'static_paths', return_value={'/'}), \
                 patch('urllib.request.build_opener', return_value=opener), \
                 patch('socket.socket', side_effect=AssertionError('real network forbidden')), \
                 patch('subprocess.check_output', side_effect=AssertionError('real process forbidden')), \
                 patch.dict(sys.modules, {'playwright.sync_api': fake_playwright}), \
                 patch('sys.stdout', new_callable=io.StringIO):
                result = probe.main(['--exclusive-root-lease', '--allow-template-preparation',
                    '--loaded-source-digest', probe.digest({}), '--output', 'var/mock'])
            report = json.loads((root / 'var/mock/report.json').read_text())
        self.assertEqual(result, 1)
        self.assertEqual(report['status'], 'failed')
        self.assertNotIn('SECRET', json.dumps(report))
        return report

    def test_existing_session_refused_before_chrome_config_or_mutation(self):
        opener = FakeOpener()
        report = self.run_mock_main(opener)
        self.assertEqual(opener.calls, [('GET', probe.ORIGIN + '/api/state')])
        self.assertEqual(report['requests'], [])
        self.assertFalse(report['complete_close'])

    def test_main_final_source_drift_retains_failure(self):
        report = self.run_mock_main(FakeOpener(), drift=True)
        self.assertFalse(report['source_hashes_stable'])

    def test_main_after_dispatched_login_exception_cleans_only_own_context(self):
        # Real guard closure is exercised; browser/HTTP/process are entirely mocked.
        for replacement in (None, {'epoch': 99}, {'retry': 4}, {'mode': 'legacy'}, 'incomplete'):
            with self.subTest(replacement=replacement):
                initial = closed()
                initial.update(epoch=16)
                opener = FakeOpener(initial)
                context, page, browser, playwright = Mock(), Mock(), Mock(), Mock()
                callbacks = {}
                context.route.side_effect = lambda pattern, callback: callbacks.update(guard=callback)
                context.new_page.return_value = page
                browser.new_context.return_value = context
                playwright.chromium.launch.return_value = browser
                browser.version = 'MOCK'
                page.evaluate.return_value = True
                def click_login():
                    request = types.SimpleNamespace(method='POST', url=probe.ORIGIN + '/api/login',
                                                    post_data_json={'select_character': True})
                    route = Mock(request=request)
                    callbacks['guard'](route)
                    self.assertEqual(route.continue_.call_count, 1)
                    opener.current = waiting()
                    if isinstance(replacement, dict):
                        opener.current.update(replacement)
                    elif replacement == 'incomplete':
                        opener.current = closed(False)
                    raise ValueError('SECRET external browser exception')
                page.locator.return_value.click.side_effect = click_login
                fake_module = types.SimpleNamespace(sync_playwright=lambda: types.SimpleNamespace(start=lambda: playwright))
                report = self.run_mock_main(opener, fake_module)
                self.assertEqual(report['failed_stage'], 'login')
                self.assertEqual(browser.close.call_count, 1)
                self.assertEqual(playwright.stop.call_count, 1)
                mutations = [r for r in opener.calls if r[0] == 'POST']
                if replacement is None:
                    self.assertEqual(mutations, [('POST', probe.ORIGIN + '/api/logout')])
                    self.assertTrue(report['complete_close'])
                    self.assertTrue(report['ended_offline'])
                else:
                    self.assertEqual(mutations, [])
                    self.assertFalse(report['complete_close'])
                    self.assertTrue(report['root_action_required'])


if __name__ == '__main__':
    unittest.main()
