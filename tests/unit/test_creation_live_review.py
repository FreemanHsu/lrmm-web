"""T188 independent adversarial review. Only synthetic state and temp output.

Never invokes Chrome, a socket, Git, SQL, the live journal or original assets.
The T186 fixtures are reused as transport fakes; assertions and mutations here
exercise the real T186 orchestration and its last-moment guards.
"""
from contextlib import ExitStack
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    't188_fixture', Path(__file__).with_name('test_creation_live_harness.py'))
fixture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fixture)
probe = fixture.probe


class ReviewSimulation(fixture.BrowserSimulation):
    def __init__(self, *, before_create=None, body_change=None, sse_change=None,
                 delayed_http=False, duplicate=False):
        super().__init__('success')
        self.before_create = before_create
        self.body_change = body_change
        self.sse_change = sse_change
        self.delayed_http = delayed_http
        self.duplicate = duplicate
        self.pending_http = False
        self.evaluations = 0

    def evaluate(self, *args):
        self.evaluations += 1
        # Initial screenshot, fixed draft assertion, then draft screenshot.
        # Change authoritative state after UI preparation, before route dispatch.
        if self.evaluations == 3 and self.before_create:
            self.before_create(self.current)
        return True

    def dispatch(self, path, body):
        if path.endswith('/create') and self.body_change:
            body = copy.deepcopy(body)
            self.body_change(body)
        super().dispatch(path, body)

    def deliver(self, path, body):
        if path.endswith('/create'):
            callback = self.handlers['Network.eventSourceMessageReceived']
            def observed(event):
                value = json.loads(event['data'])
                if self.sse_change:
                    value = self.sse_change(value)
                if value is not None:
                    callback({'data': json.dumps(value)})
            self.handlers['Network.eventSourceMessageReceived'] = observed
            super().deliver(path, body)
            self.handlers['Network.eventSourceMessageReceived'] = callback
            if self.duplicate:
                self.duplicate = False
                self.dispatch(path, body)
        else:
            super().deliver(path, body)

    def emit_response(self, path, status=200):
        if path.endswith('/create') and self.delayed_http:
            self.pending_http = True
            return
        super().emit_response(path, status)

    def wait_for_function(self, expression, **kwargs):
        super().wait_for_function(expression, **kwargs)
        if self.pending_http and '!characterCreationUI.createFlight' in expression:
            self.pending_http = False
            super().emit_response('/api/characters/create', 409)


class CreationLiveReviewTests(unittest.TestCase):
    def run_mock(self, sim=None, *, preflight_failure=False, journal_appears=False,
                 journal_changes=False):
        sim = sim or ReviewSimulation()
        sources = {'synthetic-source': 'offline'}
        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            out = Path(directory).resolve() / 'result'
            patches = [
                patch('socket.socket', side_effect=AssertionError('No network')),
                patch('subprocess.Popen', side_effect=AssertionError('No process')),
                patch.object(probe, 'hashes', return_value=sources),
                patch.object(probe.selection, 'commit', return_value='offline-head'),
                patch.object(probe.helper, 'fresh_output', return_value=out),
                patch.object(probe.helper, 'static_paths', return_value={'/'}),
                patch.object(probe, 'read_regular', return_value=b'{}'),
                patch('urllib.request.build_opener', return_value=sim),
                patch.dict('sys.modules', {'playwright.sync_api': types.SimpleNamespace(
                    sync_playwright=lambda: sim)}),
                patch('sys.stdout', new_callable=io.StringIO),
            ]
            for item in patches:
                stack.enter_context(item)
            failure = probe.helper.HarnessFailure('Synthetic last-moment refusal')
            preflight = stack.enter_context(patch.object(probe, 'validate_preflight',
                side_effect=[{'synthetic': True}, failure] if preflight_failure else None,
                return_value={'synthetic': True}))
            absent = stack.enter_context(patch.object(probe, 'journal_absent',
                side_effect=[None, failure] if journal_appears else None))
            journal = {'sha256': 'synthetic', 'record': fixture.completed()}
            stack.enter_context(patch.object(probe, 'verify_journal',
                side_effect=[journal, {**journal, 'sha256': 'changed'}]
                if journal_changes else None, return_value=journal))
            result = probe.main(['--exclusive-root-lease', '--allow-single-test-character',
                '--loaded-source-digest', probe.digest(sources),
                '--slot-preflight', str(probe.ROOT / 'var/t188-never-read.json'),
                '--output', str(out)])
            report = json.loads((out / 'report.json').read_text())
            self.assertNotIn('SECRET', json.dumps(report))
            self.assertNotIn('/api/characters/select', sim.posts)
            self.assertLessEqual(sim.posts.count('/api/characters/create'), 1)
            self.assertLessEqual(sim.posts.count('/api/login'), 2)
            return result, report, sim, preflight.call_count, absent.call_count

    def assert_first_round_failure(self, outcome, creates):
        result, report, sim, *_ = outcome
        self.assertEqual(result, 1, report)
        self.assertEqual(report['status'], 'failed')
        self.assertEqual(sim.posts.count('/api/login'), 1)
        self.assertEqual(sim.posts.count('/api/characters/create'), creates)
        self.assertNotIn('relogin_listed', report)

    def test_reviewed_tool_bytes_are_frozen(self):
        self.assertEqual(hashlib.sha256(fixture.SOURCE.read_bytes()).hexdigest(),
            'dba2b745e665533d7bfbe4eae39e284fc13f0a50f4e9f4d60cf58e1aaa10180c')

    def test_last_moment_lobby_changes_prevent_create(self):
        mutations = {
            'epoch': lambda s: s.update(epoch=18),
            'retry': lambda s: s.update(retry=1),
            'pet': lambda s: s['character_selection']['characters'][0]['pets'][0].update(resource=9),
            'slot_occupied': lambda s: s['character_selection']['characters'].append(dict(probe.NEW)),
            'template': lambda s: s['character_selection']['creation_templates']['templates'][0].update(points=6),
            'extra_05': lambda s: s['packet_counts'].update({'manager:send:5': 1}),
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                outcome = self.run_mock(ReviewSimulation(before_create=mutation))
                self.assert_first_round_failure(outcome, creates=0)
                if name in ('epoch', 'retry'):
                    self.assertTrue(outcome[1]['root_action_required'])
                    self.assertEqual(outcome[2].posts.count('/api/characters/cancel'), 0)

    def test_last_moment_t167_recheck_prevents_create(self):
        outcome = self.run_mock(preflight_failure=True)
        self.assert_first_round_failure(outcome, creates=0)
        self.assertEqual(outcome[3], 2)

    def test_journal_appearing_after_start_prevents_create(self):
        outcome = self.run_mock(journal_appears=True)
        self.assert_first_round_failure(outcome, creates=0)
        self.assertEqual(outcome[4], 2)

    def test_incorrect_actual_ui_request_never_reaches_transport(self):
        for field, value in (('slot', 0), ('epoch', 16), ('name', 'SECRET'),
                             ('head', 23017), ('type', 1)):
            with self.subTest(field=field):
                sim = ReviewSimulation(body_change=lambda b, k=field, v=value: b.update({k: v}))
                self.assert_first_round_failure(self.run_mock(sim), creates=0)

    def test_state_and_http_success_without_sse_cannot_pass_or_relogin(self):
        self.assert_first_round_failure(self.run_mock(
            ReviewSimulation(sse_change=lambda value: None)), creates=1)

    def test_old_epoch_or_old_selection_sse_cannot_substitute(self):
        def old_epoch(value):
            value['epoch'] -= 1
            return value
        def old_selection(value):
            value['selection']['selection_id'] = fixture.IDENTITY['selection_id']
            return value
        for mutation in (old_epoch, old_selection):
            with self.subTest(mutation=mutation.__name__):
                self.assert_first_round_failure(self.run_mock(
                    ReviewSimulation(sse_change=mutation)), creates=1)

    def test_sse_wrong_request_or_unlisted_result_cannot_pass(self):
        def wrong_request(value):
            value['selection']['creation_last_result']['request_id'] = 'other'
            return value
        def unlisted(value):
            value['selection']['creation_last_result']['listed'] = False
            return value
        for mutation in (wrong_request, unlisted):
            with self.subTest(mutation=mutation.__name__):
                self.assert_first_round_failure(self.run_mock(
                    ReviewSimulation(sse_change=mutation)), creates=1)

    def test_second_create_attempt_is_aborted_and_never_relogs(self):
        self.assert_first_round_failure(self.run_mock(
            ReviewSimulation(duplicate=True)), creates=1)

    def test_new_sse_before_old_http_409_is_supported(self):
        result, report, sim, *_ = self.run_mock(ReviewSimulation(delayed_http=True))
        self.assertEqual(result, 0, report)
        self.assertTrue(report['creation_http']['old_context_409_expected'])
        self.assertTrue(report['relogin_listed'])
        self.assertTrue(sim.second_login_after_disconnect)
        self.assertEqual(sim.disconnect_finished_waits, 2)

    def test_relogin_journal_change_fails_without_extra_creation(self):
        result, report, sim, *_ = self.run_mock(journal_changes=True)
        self.assertEqual(result, 1)
        self.assertEqual(sim.posts.count('/api/login'), 2)
        self.assertEqual(sim.posts.count('/api/characters/create'), 1)
        self.assertNotIn('relogin_listed', report)
        self.assertTrue(report['ended_offline'])

    def test_cleanup_rechecks_identity_after_token_fetch(self):
        current = fixture.waiting()
        replacement = copy.deepcopy(current)
        replacement['character_selection']['selection_id'] += 1
        states = iter((current, replacement))
        opener = fixture.FakeOpener(current)
        with self.assertRaises(AssertionError):
            probe.cleanup_owned(opener, lambda: next(states), 17, probe.Once(), 1, lambda _: None)
        self.assertEqual([item[0] for item in opener.calls], ['GET'])


if __name__ == '__main__':
    unittest.main()
