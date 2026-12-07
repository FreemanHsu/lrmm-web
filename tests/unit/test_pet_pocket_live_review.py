"""T294 independent offline boundaries; synthetic fixtures, no live entrypoint."""
import contextlib
import io
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import test_pet_pocket_move_live_harness as fixtures

p = fixtures.p


class PocketLiveReviewTests(unittest.TestCase):
    # Reuse only fixture construction and the same forbidden-IO fence, not tests.
    setUp = fixtures.HarnessTests.setUp
    run_fixture = fixtures.HarnessTests.run_fixture
    route = fixtures.HarnessTests.route

    def test_forward_exception_consumes_move_budget_without_retry(self):
        run = self.run_fixture()
        route = Mock(request=SimpleNamespace(method='POST', url=p.ORIGIN+p.MOVE,
                                            post_data_json=fixtures.body()))
        route.continue_.side_effect = OSError('synthetic unknown delivery')
        run.guard(route)
        self.assertIn(p.MOVE, run.budget.used)
        self.assertEqual(len(run.report['requests']), 1)
        route.abort.assert_called_once()
        retry = self.route(run)
        retry.continue_.assert_not_called()
        retry.abort.assert_called_once()
        self.assertEqual(len(run.report['requests']), 1)

    def test_move_origin_method_and_url_variants_never_read_state(self):
        for method, url in (
            ('GET', p.ORIGIN+p.MOVE), ('PUT', p.ORIGIN+p.MOVE),
            ('POST', p.ORIGIN+p.MOVE+'?retry=1'),
            ('POST', p.ORIGIN+p.MOVE+'#again'),
            ('POST', p.ORIGIN.replace('127.0.0.1', 'localhost')+p.MOVE),
            ('POST', 'https://127.0.0.1:18800'+p.MOVE),
        ):
            with self.subTest(method=method, url=url):
                run = self.run_fixture()
                run.state = Mock(side_effect=AssertionError('state must not be read'))
                route = Mock(request=SimpleNamespace(method=method, url=url,
                                                    post_data_json=fixtures.body()))
                run.guard(route)
                route.continue_.assert_not_called()
                run.state.assert_not_called()
                self.assertEqual(run.budget.used, set())

    def test_cleanup_rechecks_owner_after_config_before_dispatch(self):
        for change in ('epoch', 'retry', 'name'):
            with self.subTest(change=change):
                run = self.run_fixture()
                changed = fixtures.online()
                if change == 'name':
                    changed['world']['player']['name'] = 'different-character'
                else:
                    changed[change] += 1
                run.opener.opener.after_config = changed
                with self.assertRaises(AssertionError):
                    run.cleanup()
                self.assertEqual(run.opener.opener.posts, [])
                self.assertNotIn('close', run.budget.used)

    def test_cleanup_rechecks_selection_after_config(self):
        run = self.run_fixture()
        state = fixtures.online()
        state.update(phase='selecting', ready=False, world=None,
                     character_selection=dict(fixtures.ID, status='waiting'))
        state['transport']['zone_connections'] = 0
        run.opener.opener.state = state
        run.close_observation = (7, 7, 0)
        changed = p.copy(state)
        changed['character_selection']['selection_id'] += 1
        run.opener.opener.after_config = changed
        with self.assertRaises(AssertionError):
            run.cleanup()
        self.assertEqual(run.opener.opener.posts, [])

    def test_cancel_and_logout_share_one_close_budget_in_both_orders(self):
        for first, second in (('/api/logout', '/api/characters/cancel'),
                              ('/api/characters/cancel', '/api/logout')):
            with self.subTest(first=first):
                budget = p.Budget()
                budget.claim(first)
                with self.assertRaises(AssertionError):
                    budget.claim(second)
                self.assertEqual(budget.used, {'close'})

    def test_incomplete_close_remains_failed_and_never_sends_again(self):
        run = self.run_fixture()
        run.budget.used.add('close')
        state = fixtures.fixtures.closed()
        state['transport']['last_close']['roles'] = ['zone', 'manager', 'login']
        run.opener.opener.state = state
        run.normal = Mock(side_effect=RuntimeError('synthetic close uncertainty'))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run.execute(), 1)
        self.assertTrue(run.report['root_action_required'])
        self.assertFalse(run.report['ended_offline'])
        self.assertEqual(run.opener.opener.gets, [])
        self.assertEqual(run.opener.opener.posts, [])

    def test_confirmed_rejects_extra_receipt_fields_and_extra_receive_packets(self):
        before = p.initial_assets(fixtures.online(), 7)
        for change in ('extra_field', 'source_receive', 'target_receive'):
            with self.subTest(change=change):
                state = fixtures.moved()
                if change == 'extra_field':
                    state['world']['pet_operation']['unreviewed'] = True
                else:
                    opcode = '145' if change == 'source_receive' else '103'
                    state['packet_counts']['zone:receive:'+opcode] += 1
                with self.assertRaises(AssertionError):
                    p.confirmed(state, before, fixtures.body(), fixtures.online()['packet_counts'])


if __name__ == '__main__':
    unittest.main()
