"""T305 independent offline boundaries; synthetic state and transport only."""
import hashlib
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import test_pet_pocket_swap_live_driver as fixtures
import test_created_character_entry_harness as lobby_fixture

p = fixtures.p


class SwapDriverReviewTests(unittest.TestCase):
    # Reuse builders and forbidden-IO fences, not the original test methods.
    setUp = fixtures.DriverTests.setUp
    run_fixture = fixtures.DriverTests.run_fixture
    route = fixtures.DriverTests.route
    execute = fixtures.DriverTests.execute

    def waiting(self):
        state = lobby_fixture.waiting()
        state['epoch'] = state['character_selection']['epoch'] = 7
        state['character_selection']['selection_id'] = 1
        return state

    def test_initial_closed_proof_precedes_journal_and_browser(self):
        for change in ('epoch', 'retry', 'roles', 'attempt', 'incomplete', 'world'):
            with self.subTest(change=change):
                run = self.run_fixture()
                run.owned, run.epoch, run.baseline, run.stage = False, None, None, 'preflight'
                state = fixtures.f.closed(6, 5)
                if change == 'epoch': state['epoch'] = 8
                elif change == 'retry': state['retry'] = 1
                elif change == 'roles': state['transport']['last_close']['roles'].reverse()
                elif change == 'attempt': state['transport']['last_close']['epoch'] = 3
                elif change == 'incomplete': state['transport']['last_close']['complete'] = False
                else: state['world'] = {}
                run.opener.opener.state = state
                run.journal = Mock(side_effect=AssertionError('journal must not be read'))
                self.assertEqual(self.execute(run), 1)
                run.journal.assert_not_called()
                self.assertIsNone(run.browser)
                self.assertEqual(run.opener.opener.posts, [])

    def test_live_lobby_revalidated_in_select_guard_without_mocking_validator(self):
        for change in (None, 'old_tail', 'new_name', 'new_type', 'selection'):
            with self.subTest(change=change):
                run = self.run_fixture()
                run.stage, run.baseline, run.old_hash = 'select', None, lobby_fixture.OLD_HASH
                run.budget.used.discard('/api/characters/select')
                state = self.waiting()
                self.assertEqual(p.reentry.lobby(state, 7, run.old_hash), fixtures.ID)
                rows = state['character_selection']['characters']
                if change == 'old_tail': rows[0]['opaque_added'] = 'changed'
                elif change == 'new_name': rows[1]['name'] = 'different'
                elif change == 'new_type': rows[1]['type'] = True
                elif change == 'selection': state['character_selection']['selection_id'] = 2
                run.opener.opener.state = state
                route = self.route(run, dict(fixtures.ID, slot=1, name='1707120701'), path='/api/characters/select')
                if change is None:
                    route.continue_.assert_called_once()
                else:
                    route.continue_.assert_not_called()
                    route.abort.assert_called_once()
                    self.assertNotIn('/api/characters/select', run.budget.used)

    def test_cleanup_lobby_change_after_config_never_cancels(self):
        run = self.run_fixture()
        run.close_observation = (7, 7, 0)
        run.opener.opener.state = self.waiting()
        changed = p.copy(run.opener.opener.state)
        changed['character_selection']['selection_id'] = 2
        run.opener.opener.after_config = changed
        with self.assertRaises(AssertionError): run.cleanup()
        self.assertEqual(run.opener.opener.posts, [])
        self.assertNotIn('close', run.budget.used)

    def test_cleanup_zone_regression_or_post_config_expansion_is_not_adopted(self):
        for when, old, new in (('first', 1, 0), ('config', 1, 0), ('config', 0, 1)):
            with self.subTest(when=when, old=old, new=new):
                run = self.run_fixture()
                run.close_observation = (7, 7, old)
                run.opener.opener.state['transport']['zone_connections'] = old
                changed = p.copy(run.opener.opener.state)
                changed['transport']['zone_connections'] = new
                if when == 'first': run.opener.opener.state = changed
                else: run.opener.opener.after_config = changed
                with self.assertRaises(AssertionError): run.cleanup()
                self.assertEqual(run.opener.opener.posts, [])
                self.assertNotIn('close', run.budget.used)
        run = self.run_fixture()
        run.close_observation = (7, 7, 0)
        run.cleanup()  # Same owned attempt expanded before capturing its close.
        self.assertTrue(run.report['ended_offline'])
        self.assertEqual(run.opener.opener.posts, [p.ORIGIN+'/api/logout'])

    def test_unknown_login_forward_consumes_ownership_and_only_closes_own_attempt(self):
        run = self.run_fixture()
        run.stage, run.owned, run.baseline, run.identity = 'login', False, None, None
        run.close_observation = None
        run.budget = p.Budget()
        run.opener.opener.state = fixtures.f.closed(6, 5)
        run.initial_operation = {'immutable': 'original'}
        run.journal = Mock(return_value=(run.initial_operation, 'synthetic'))
        route = Mock(request=SimpleNamespace(method='POST', url=p.ORIGIN+'/api/login',
                                            post_data_json={'select_character': True}))
        route.continue_.side_effect = OSError('synthetic unknown delivery')
        run.guard(route)
        self.assertTrue(run.owned)
        self.assertEqual(run.budget.used, {'/api/login'})
        retry = self.route(run, {'select_character': True}, path='/api/login')
        retry.continue_.assert_not_called()
        run.opener.opener.state = fixtures.online()
        run.cleanup()
        self.assertEqual(run.opener.opener.posts, [p.ORIGIN+'/api/logout'])
        self.assertEqual(run.budget.used, {'/api/login', 'close'})
        self.assertEqual([r['path'] for r in run.report['requests']], ['/api/login', '/api/logout'])

    def test_late_http_pending_is_evidence_only_and_wrong_receipts_fail(self):
        run = self.run_fixture()
        self.route(run).continue_.assert_called_once()
        after = fixtures.swapped()
        run.opener.opener.state = after
        run.report['after_public'] = p.reward.public_snapshot(after)
        run.inspect(after)
        before_report = p.copy(run.report['after_public'])
        for change in (None, 'request_id', 'epoch', 'target_generation', 'extra'):
            receipt = p.copy(after['world']['pet_operation'])
            receipt['status'] = 'pending'
            if change == 'request_id': receipt[change] = 'old-operation'
            elif change in ('epoch', 'target_generation'): receipt[change] += 1
            elif change == 'extra': receipt[change] = True
            errors = len(run.report['errors'])
            raw = json.dumps(receipt).encode()
            run.response(SimpleNamespace(url=p.ORIGIN+p.MOVE, status=200, body=lambda:raw))
            self.assertEqual(len(run.report['errors']), errors + int(change is not None))
            self.assertEqual(run.report['after_public'], before_report)
            self.assertEqual(run.state()['world']['pet_operation']['status'], 'confirmed')
        self.assertEqual(len(run.report['requests']), 1)
        self.route(run).continue_.assert_not_called()

    def test_http_confirmation_never_substitutes_for_world_dual_evidence(self):
        run = self.run_fixture()
        self.route(run)
        raw = json.dumps(fixtures.swapped()['world']['pet_operation']).encode()
        run.response(SimpleNamespace(url=p.ORIGIN+p.MOVE, status=200, body=lambda:raw))
        for state in (fixtures.online(), fixtures.swapped(True)):
            with self.subTest(partial=state['world']['pet_operation'] is not None):
                state['world']['pet_operation'] = fixtures.swapped()['world']['pet_operation']
                state['packet_counts'] = fixtures.swapped()['packet_counts']
                with self.assertRaises(AssertionError):
                    p.confirmed(state, run.baseline, run.move_intent, run.counts_before)

    def test_frozen_source_drift_stops_before_state_and_dispatch(self):
        run = self.run_fixture()
        run.state = Mock(side_effect=AssertionError('state must not be read'))
        with patch.object(p, 'unchanged', side_effect=AssertionError('source drift')):
            route = self.route(run)
        route.continue_.assert_not_called()
        run.state.assert_not_called()
        self.assertNotIn(p.MOVE, run.budget.used)

    def test_historical_source_envelope_rejects_drift_before_git(self):
        source = {'synthetic': hashlib.sha256(b'old').hexdigest()}
        for change in ('end', 'digest', 'commit'):
            report = dict(source_sha256_start=source, source_sha256_end=source,
                          source_commit_attested=p.SAVE_COMMIT, source_digest=p.digest(source))
            report[{'end':'source_sha256_end', 'digest':'source_digest',
                    'commit':'source_commit_attested'}[change]] = {} if change == 'end' else 'wrong'
            with self.subTest(change=change), patch.object(p.observe.subprocess, 'check_output') as git:
                with self.assertRaises(AssertionError): p.historical_save_sources(report)
                git.assert_not_called()


if __name__ == '__main__':
    unittest.main()
