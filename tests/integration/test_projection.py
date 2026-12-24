import unittest
from tests.integration.audit import projected_limits, projected_traits


class Projection(unittest.TestCase):
    def test_individual(self):
        self.assertEqual(dict(projected_limits(dict(kind=2,iv=-7),1)), dict(hp=48,mp=19))
        self.assertEqual(dict(projected_limits(dict(kind=85,iv=4),3)), dict(hp=63,mp=24))
        self.assertEqual(dict(projected_limits(dict(kind=2,iv=3),1)), dict(hp=51,mp=20))

    def test_historical_and_owner_cap(self):
        self.assertEqual(dict(projected_limits(dict(kind=85),22)), dict(hp=176,mp=62))
        self.assertEqual(dict(projected_limits(dict(kind=113,iv=8),22)), dict(hp=190,mp=65))
        with self.assertRaises(AssertionError):
            dict(projected_limits(dict(kind=113,iv=9),22))

    def test_roster_traits(self):
        self.assertEqual(projected_traits(dict(kind=2,iv=-8),100),
                         dict(role='疗养', affinity='舔伤', core_rate=80, core_pity=15, power_bonus=-2))
        self.assertEqual(projected_traits(dict(kind=2,iv=-8),3)['power_bonus'],0)
        fused=projected_traits(dict(kind=53),3)
        self.assertEqual((fused['core_rate'],fused['core_pity']),(0,0))
