"""T257 independent regression vectors; all state/HTTP/browser/journal are mocks."""
import _paths
import copy
import unittest
from unittest.mock import patch

import test_starter_reward_observe_harness as harness


class ObserverSourceReviewTests(unittest.TestCase):
    def run_driver(self, **kwargs):
        return harness.DriverTests().run_driver(**kwargs)

    def test_forbidden_packet_after_screenshot_blocks_normal_logout_path(self):
        original = harness.p.Run.state

        def read(run):
            state = original(run)
            if run.stage == 'logout' and state.get('phase') == 'online':
                state = copy.deepcopy(state)
                state['packet_counts']['zone:send:166'] = 1
            return state

        with patch.object(harness.p.Run, 'state', read):
            code, report, paths, _, reads = self.run_driver()
        self.assertEqual(code, 1, report)
        self.assertEqual(report['status'], 'failed')
        self.assertEqual(paths, ['/api/login', '/api/characters/select', '/api/logout'])
        self.assertTrue(report['ended_offline'])
        self.assertEqual(len(reads), 1)
        self.assertNotIn('journal_evidence', report)

    def test_forbidden_packet_first_visible_after_close_cannot_pass_or_reclose(self):
        original = harness.p.Run.state

        def read(run):
            state = original(run)
            if run.stage == 'logout' and state.get('phase') == 'offline':
                state = copy.deepcopy(state)
                state['packet_counts']['zone:send:166'] = 1
            return state

        with patch.object(harness.p.Run, 'state', read):
            code, report, paths, _, reads = self.run_driver()
        self.assertEqual(code, 1, report)
        self.assertTrue(report['ended_offline'])
        self.assertNotIn('root_action_required', report)
        self.assertEqual(paths, ['/api/login', '/api/characters/select', '/api/logout'])
        self.assertEqual(len(reads), 1)
        self.assertNotIn('journal_evidence', report)

    def test_initial_journal_from_future_epoch_never_logs_in(self):
        original = harness.evidence

        def evidence(*args, **kwargs):
            initial, final, current = original(*args, **kwargs)
            initial['epoch_high_water'] = 99
            return initial, final, current

        with patch.object(harness, 'evidence', evidence):
            code, report, paths, events, reads = self.run_driver(historical=True)
        self.assertEqual(code, 1, report)
        self.assertEqual(paths, [])
        self.assertNotIn('browser', events)
        self.assertEqual(len(reads), 1)

    def test_historical_reentry_does_not_admit_stale_final_journal(self):
        original = harness.evidence

        def evidence(*args, **kwargs):
            initial, final, current = original(*args, **kwargs)
            # This is structurally valid: historical snapshot is epoch 12.
            # It cannot attest the current epoch 14 session's offline 15.
            final['epoch_high_water'] = 13
            return initial, final, current

        with patch.object(harness, 'evidence', evidence):
            code, report, paths, _, reads = self.run_driver(historical=True)
        self.assertEqual(code, 1, report)
        self.assertTrue(report['ended_offline'])
        self.assertEqual(paths, ['/api/login', '/api/characters/select', '/api/logout'])
        self.assertEqual(len(reads), 2)
        self.assertNotIn('journal_evidence', report)

    def test_matching_epochs_without_revision_advance_are_rejected(self):
        original = harness.evidence

        def evidence(*args, **kwargs):
            initial, final, current = original(*args, **kwargs)
            initial['revision'] = final['revision'] = 5
            return initial, final, current

        with patch.object(harness, 'evidence', evidence):
            code, report, paths, _, reads = self.run_driver(historical=True)
        self.assertEqual(code, 1, report)
        self.assertTrue(report['ended_offline'])
        self.assertEqual(paths, ['/api/login', '/api/characters/select', '/api/logout'])
        self.assertEqual(len(reads), 2)
        self.assertNotIn('journal_evidence', report)


if __name__ == '__main__':
    unittest.main()
