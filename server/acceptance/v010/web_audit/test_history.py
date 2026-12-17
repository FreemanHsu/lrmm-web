"""Compatibility is limited to null and absent empty counters."""
import unittest

from server.acceptance.audit import adventure_record


class HistoryTests(unittest.TestCase):
    def test_material_counter(self):
        old = {'quests': {}}
        empty = dict(old, material_miss={})
        self.assertEqual(adventure_record(old), empty)
        self.assertEqual(adventure_record(dict(old, material_miss=None)), empty)
        self.assertNotIn('material_miss', old)
        self.assertNotEqual(adventure_record(dict(old, material_miss={'201': 4})), empty)
        for value in ([], False, 0, ''):
            with self.assertRaises(AssertionError):
                adventure_record(dict(old, material_miss=value))
