"""T158 offline harness guards. No browser, process, config, HTTP, game or SQL."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'browser/test_character_selection_live.py'


def load():
    spec = importlib.util.spec_from_file_location('character_selection_live_pure', SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load()


def waiting():
    return dict(mode='standalone', phase='selecting', connected=True, ready=False, epoch=17, retry=3,
        world=None, latest=[], packet_counts={f'manager:{d}:{op}': 1 for d in ('send', 'receive') for op in (0, 2)},
        character_selection=dict(epoch=17, selection_id=5, status='waiting', characters=[dict(probe.TARGET,
            stats=[10, 20, 30], pets=[], token='SECRET', password='SECRET', tail='SECRET')]),
        transport=dict(manager_login_result=1, zone_connections=0, token='SECRET', zone_port='SECRET'),
        token='SECRET', characters=[{'name': 'SECRET'}], url='SECRET')


def body():
    return dict(epoch=17, selection_id=5, slot=0, name='arlen1707')


class CharacterSelectionLiveHarnessTests(unittest.TestCase):
    def test_import_inert(self):
        with patch('socket.socket', side_effect=AssertionError('network forbidden')), \
             patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
             patch('subprocess.check_output', side_effect=AssertionError('process forbidden')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('source forbidden')), \
             patch.dict(sys.modules, {'playwright.sync_api': None}):
            self.assertEqual(load().ORIGIN, 'http://127.0.0.1:18800')

    def test_missing_or_mismatched_optins_never_reach_network(self):
        options = [[], ['--exclusive-root-lease'], ['--allow-selection-login'],
            ['--exclusive-root-lease', '--allow-selection-login', '--output', 'var/unused'],
            ['--exclusive-root-lease', '--allow-selection-login', '--output', 'var/unused',
             '--loaded-source-digest', 'wrong'],
            ['--print-source-digest', '--allow-selection-login']]
        for args in options:
            with self.subTest(args=args), patch.object(probe, 'hashes', return_value={}), \
                 patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
                 patch('subprocess.check_output', side_effect=AssertionError('process forbidden')), \
                 patch('sys.stderr', new_callable=io.StringIO), self.assertRaises(SystemExit) as failure:
                probe.main(args)
            self.assertEqual(failure.exception.code, 2)

    def test_existing_session_preflight_never_launches_chrome_or_logs_out(self):
        class ReadOnlyOpener:
            def __init__(self):
                self.urls = []

            def open(self, url, timeout):
                self.urls.append(url)
                return io.BytesIO(json.dumps(waiting()).encode())

        opener = ReadOnlyOpener()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / 'var').mkdir()
            with patch.object(probe.helper, 'ROOT', root), \
                 patch.object(probe, 'hashes', return_value={}), \
                 patch.object(probe, 'commit', return_value='frozen'), \
                 patch.object(probe, 'historical_assets', return_value={}), \
                 patch.object(probe.helper, 'static_paths', return_value={'/'}), \
                 patch('urllib.request.build_opener', return_value=opener), \
                 patch('socket.socket', side_effect=AssertionError('network forbidden')), \
                 patch.dict(sys.modules, {'playwright.sync_api': None}), \
                 patch('sys.stdout', new_callable=io.StringIO):
                result = probe.main(['--exclusive-root-lease', '--allow-selection-login',
                    '--loaded-source-digest', probe.digest({}), '--output', 'var/refusal'])
            report = json.loads((root / 'var/refusal/report.json').read_text())
        self.assertEqual(result, 1)
        self.assertEqual(opener.urls, [probe.ORIGIN + '/api/state'])
        self.assertEqual(report['requests'], [])
        self.assertEqual(report['status'], 'failed')
        self.assertNotIn('SECRET', json.dumps(report))

    def test_print_digest_offline(self):
        with patch.object(probe, 'hashes', return_value={'file': 'sha'}), \
             patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
             patch('subprocess.check_output', side_effect=AssertionError('process forbidden')), \
             patch('sys.stdout', new_callable=io.StringIO) as output:
            self.assertEqual(probe.main(['--print-source-digest']), 0)
        self.assertEqual(output.getvalue().strip(), probe.digest({'file': 'sha'}))

    def test_sources_include_actual_helper_gateway_ui_and_static_reference(self):
        source = probe.hashes()  # Local bytes only, no imports of gateway/config.
        for path in ('gateway/character_selection_session.py', 'gateway/client.py', 'gateway/standalone.py',
                     'web/character-selection-ui.js', 'web/index.html', 'web/live-connection.js',
                     'tests/browser/test_character_selection_live.py', 'tests/browser/test_owner_pet_live.py',
                     'docs/evidence/t154-normal-login-live-02/report.json'):
            self.assertIn(path, source)
        self.assertEqual(probe.digest(probe.historical_assets()), probe.BASELINE_DIGEST)

    def test_source_or_commit_drift_fails(self):
        for source, head in [({'a': 'changed'}, 'head'), ({'a': 'sha'}, 'other')]:
            with patch.object(probe, 'hashes', return_value=source), patch.object(probe, 'commit', return_value=head), \
                 self.assertRaises(AssertionError):
                probe.unchanged({'a': 'sha'}, 'head')

    def test_output_no_overwrite_escape_or_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / 'var').mkdir()
            (root / 'var/existing').mkdir()
            (root / 'var/escape').symlink_to(root.parent, target_is_directory=True)
            with patch.object(probe.helper, 'ROOT', root):
                for value in ('var', '.', '../outside', '/tmp/outside', 'var/existing', 'var/escape/outside'):
                    with self.subTest(value=value), self.assertRaises(AssertionError):
                        probe.fresh_output(value)
                self.assertEqual(probe.fresh_output('var/new'), root / 'var/new')
                self.assertFalse((root / 'var/new').exists())

    def test_send_gate_accepts_only_stage_bound_exact_intents(self):
        allow = lambda path, stage, owned, value, expected=None: probe.permitted_request(
            'POST', probe.ORIGIN + path, set(), stage, owned, value, expected)
        self.assertTrue(allow('/api/login', 'login_first', False, {'select_character': True}))
        self.assertTrue(allow('/api/login', 'login_second', False, {'select_character': True}))
        self.assertFalse(allow('/api/logout', 'cancel_first', True, {}))
        cancel = {'epoch': 17, 'selection_id': 5}
        for stage in ('cancel_first', 'stale_cancel'):
            self.assertTrue(allow('/api/characters/cancel', stage, True, cancel, cancel))
            for value in ({}, body(), {**cancel, 'epoch': True}, {**cancel, 'selection_id': 4}):
                self.assertFalse(allow('/api/characters/cancel', stage, True, value, cancel))
        self.assertTrue(allow('/api/logout', 'logout_final', True, {}))
        self.assertTrue(allow('/api/logout', 'cleanup', True, {}))
        for stage in ('stale_selection', 'select_current'):
            self.assertTrue(allow('/api/characters/select', stage, True, body(), body()))
        for value in ({}, [], {'select_character': 1}, {'select_character': False},
                      {'select_character': True, 'token': 'SECRET'}):
            self.assertFalse(allow('/api/login', 'login_first', False, value))
        for stage in ('preflight', 'reload_refresh', 'stale_selection', 'select_current', 'cleanup'):
            self.assertFalse(allow('/api/login', stage, False, {'select_character': True}))
        self.assertFalse(allow('/api/login', 'login_first', True, {'select_character': True}))
        self.assertFalse(allow('/api/logout', 'cleanup', False, {}))
        self.assertFalse(allow('/api/logout', 'cleanup', True, {'epoch': 17}))
        for change in ({'epoch': True}, {'selection_id': True}, {'slot': False}, {'slot': 1},
                       {'name': 'SECRET'}, {'other': 0}, {'epoch': 18}):
            self.assertFalse(allow('/api/characters/select', 'select_current', True, {**body(), **change}, body()))
        self.assertFalse(allow('/api/characters/select', 'reload_refresh', True, body(), body()))
        self.assertFalse(allow('/api/characters/select', 'select_current', True, body()))

    def test_read_gate_fixed_origin_no_queries_redirects_remote_websocket(self):
        for path in ('/', '/index.html', '/api/config', '/api/state', '/api/events'):
            self.assertTrue(probe.permitted_request('GET', probe.ORIGIN + path, {'/', '/index.html'}, 'preflight', False))
        for path in ('/api/move', '/api/pet/summon', '/api/fault', '/api/login', '/api/characters/select',
                     '/api/state?token=SECRET', '/api/events#SECRET', '/%61pi/state', '/unknown'):
            self.assertFalse(probe.permitted_request('GET', probe.ORIGIN + path, set(), 'preflight', False))
        for origin in ('https://127.0.0.1:18800', 'http://localhost:18800', 'http://127.0.0.1:18801',
                       'http://user@127.0.0.1:18800', 'http://example.org', 'ws://127.0.0.1:18800'):
            self.assertFalse(probe.permitted_request('GET', origin + '/api/state', set(), 'preflight', False))
        with self.assertRaises(RuntimeError):
            probe.helper.NoRedirect().redirect_request(None, None, 302, '', {}, 'http://example.org')

    def test_waiting_strict_target_auth_retry_empty_world_and_phase(self):
        self.assertEqual(probe.validate_waiting(waiting(), 17, 3), body())
        for mutation in [lambda s: s.update(phase='online'), lambda s: s.update(world={}),
                lambda s: s.update(latest=[{}]), lambda s: s.update(retry=4), lambda s: s.update(epoch=18),
                lambda s: s.update(ready=True), lambda s: s['transport'].update(manager_login_result=0),
                lambda s: s['transport'].update(manager_login_result=True),
                lambda s: s['transport'].update(zone_connections=1),
                lambda s: s['character_selection'].update(status='submitted'),
                lambda s: s['character_selection']['characters'][0].update(slot=1),
                lambda s: s['character_selection']['characters'][0].update(name='someone_else'),
                lambda s: s['character_selection']['characters'][0].update(level=199),
                lambda s: s['character_selection']['characters'].append(dict(probe.TARGET))]:
            state = waiting()
            mutation(state)
            with self.assertRaises(AssertionError):
                probe.validate_waiting(state, 17, 3)

    def test_manager_and_zone_send_audit(self):
        counts = waiting()['packet_counts']
        probe.audit_packets(counts)
        selected = {**counts, 'manager:send:6': 1, 'manager:receive:6': 1, 'zone:send:100': 1, 'zone:send:105': 1}
        probe.audit_packets(selected, selected=True)
        for opcode in range(256):
            if opcode not in (0, 2):
                with self.subTest(manager=opcode), self.assertRaises(AssertionError):
                    probe.audit_packets({**counts, f'manager:send:{opcode}': 1})
            if opcode not in (100, 105):
                with self.subTest(zone=opcode), self.assertRaises(AssertionError):
                    probe.audit_packets({**selected, f'zone:send:{opcode}': 1}, selected=True)
        for extra in ({'zone:receive:101': 1}, {'manager:send:0': 2}, {'manager:receive:2': 2}):
            with self.assertRaises(AssertionError):
                probe.audit_packets({**counts, **extra})
        with self.assertRaises(AssertionError):
            probe.audit_packets({**selected, 'manager:send:6': 2}, selected=True)

    def test_secret_redaction_and_non_target_names_never_persist(self):
        state = waiting()
        state['character_selection']['characters'].append(dict(slot=1, type=2, level=3, name='SECRET'))
        original = copy.deepcopy(state)
        public = probe.public_state(state)
        self.assertEqual(state, original)
        self.assertNotIn('SECRET', json.dumps(public))
        self.assertEqual(public['character_selection']['characters'][1], dict(slot=1, type=2, level=3))
        for error in (ValueError('SECRET http://secret'), AssertionError('SECRET')):
            self.assertNotIn('SECRET', json.dumps(probe.safe_error(error)))

    def test_cleanup_ownership_cannot_follow_changed_epoch_retry_or_mode(self):
        self.assertTrue(probe.owned_context(waiting(), 17, 3))
        for change in ({'epoch': 18}, {'retry': 4}, {'mode': 'legacy'}, {'epoch': True}, {'retry': True}):
            self.assertFalse(probe.owned_context({**waiting(), **change}, 17, 3))

    def test_closure_requires_actual_complete_matching_attempt_and_roles(self):
        state = waiting()
        state.update(phase='offline', ready=False, connected=False, epoch=18, character_selection=None)
        state['transport']['last_close'] = dict(epoch=17, complete=True, roles=['login', 'manager'], token='SECRET')
        probe.validate_closed(state, 17, False)
        self.assertNotIn('SECRET', json.dumps(probe.public_state(state)))
        for change in ({'epoch': 16}, {'complete': False}, {'complete': 1}, {'roles': ['login']},
                       {'roles': ['login', 'manager', 'zone']}, {'roles': ['login', 'manager', 'SECRET']}):
            altered = copy.deepcopy(state)
            altered['transport']['last_close'].update(change)
            with self.assertRaises(AssertionError):
                probe.validate_closed(altered, 17, False)
        state['transport']['last_close']['roles'].append('zone')
        probe.validate_closed(state, 17, True)

    def test_t154_stable_asset_fields_protect_real_baseline(self):
        original = probe.historical_assets()
        for section, key, field in [('pets', '0:0', 'resource'), ('pets', '1:0', 'slot')]:
            changed = copy.deepcopy(original)
            changed[section][key][field] += 1
            self.assertNotEqual(probe.digest(changed), probe.BASELINE_DIGEST)
        changed = copy.deepcopy(original)
        changed['gold'] -= 100
        self.assertNotEqual(probe.digest(changed), probe.BASELINE_DIGEST)
        changed = copy.deepcopy(original)
        item = next(iter(changed['inventory']['pocket'].values()))
        item['count'] += 1
        self.assertNotEqual(probe.digest(changed), probe.BASELINE_DIGEST)


if __name__ == '__main__':
    unittest.main()
