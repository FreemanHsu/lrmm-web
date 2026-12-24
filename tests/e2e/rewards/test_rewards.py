import unittest
from tests.e2e.rewards.browser import owl_base


class StandardOwl(unittest.TestCase):
    def test_lowest_eligible_hero_before_kill(self):
        before=[(138,80),(139,80),(0,0)]
        self.assertEqual(owl_base(before,[0,1]),48)
        self.assertEqual(owl_base(before,[1]),8)
        self.assertEqual(owl_base([(144,80),(144,80),(0,0)],[0,1]),8)
        with self.assertRaises(AssertionError):
            owl_base([(290,100)],[0])
