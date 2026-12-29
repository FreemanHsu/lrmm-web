"""Exercise the boundary before the first target is selected."""
import unittest
from unittest.mock import Mock

from tests.e2e.combat.targets import select_target


class PatrolTarget(unittest.TestCase):
    def setUp(self):
        self.record = Mock()
        self.page = Mock()
        self.snapshot = self.page.wait_for_function.return_value
        self.rows = [['a', '变异邦迪 8 格'], ['b', '变异邦迪 2 格']]
        self.snapshot.json_value.return_value = self.rows

    def test_empty_first_frame(self):
        self.assertEqual('b', select_target(self.page, 208, None, [], self.record))
        self.assertEqual(self.page.wait_for_function.call_args.kwargs, dict(arg='208', timeout=16000))
        self.snapshot.dispose.assert_called_once_with()
        self.record.assert_called_once_with('patrol visible again', kind=208, count=2)
        self.page.locator.assert_not_called()

    def test_normal_path(self):
        self.assertEqual('b', select_target(self.page, 208, None, self.rows, self.record))
        self.page.wait_for_function.assert_not_called()
        self.assertEqual('a', select_target(self.page, 208, 'a', self.rows, self.record))
        self.record.assert_not_called()

    def test_existing_identity_cannot_change(self):
        for rows in ([], self.rows):
            with self.assertRaises(AssertionError):
                select_target(self.page, 208, 'other', rows, self.record)
        self.page.wait_for_function.assert_not_called()

    def test_timeout_fails(self):
        self.page.wait_for_function.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            select_target(self.page, 208, None, [], self.record)

    def test_invalid_observation_fails(self):
        for rows in ([], [['', '变异邦迪 2 格']], [['b', '']]):
            self.snapshot.json_value.return_value = rows
            with self.assertRaises(AssertionError):
                select_target(self.page, 208, None, [], self.record)
        self.assertEqual(self.snapshot.dispose.call_count, 3)
