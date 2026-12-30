"""Offline counterexamples. Requires neither test credentials nor generated Web assets."""
import unittest

from tests.e2e.core_story import ledger, rules


class CoreStory(unittest.TestCase):
    def test_source_and_safe_gates(self):
        self.assertEqual(len(rules.GATES), 21)
        self.assertEqual(rules.gate('025', '015')['cell'], [164, 205])
        for a, b in rules.GATES:
            self.assertEqual(rules.gate(a, b)['map'], b)
        self.assertNotIn(('006', '002'), rules.GATES)
        self.assertNotIn(('063', '015'), rules.GATES)
        self.assertEqual(sum(s[1] for s in rules.FIELDS.values()), 102)

    def test_all_ordinary_route_bounds(self):
        self.assertEqual(rules.level(8000), 12)
        self.assertEqual(rules.gain(101, 12), 80)
        self.assertEqual(rules.gain(61, 13), 17)
        self.assertEqual(rules.gain(497, 19), 33)
        for hides in (10, 50):
            for bat in (1, 25):
                xp = 9200 + 80*hides + 17*bat
                self.assertLess(rules.level(xp), 15)
                n = 0
                while xp < rules.TARGET:
                    xp += rules.gain(29, rules.level(xp))
                    n += 1
                self.assertTrue(217 <= n <= 236)
                self.assertEqual(rules.level(xp), 19)
                self.assertEqual(rules.level(xp+8000), 20)
                self.assertEqual(rules.level(xp+8000+8100+5*33), 20)

    def test_personal_limits(self):
        rules.ensure_limit(61, 25, 0, True)
        rules.ensure_limit(101, 50, 45, True)
        rules.ensure_limit(497, 5, 0, True)
        for args in [(61, 25, 0, False), (101, 10, 4, True), (497, 5, 0, False), (497, 6, 0, True)]:
            with self.assertRaises(AssertionError):
                rules.ensure_limit(*args)

    def test_one_shared_state_and_only_five_outcomes(self):
        state = ({}, {}, {})
        for q, mode in rules.STEPS:
            state = rules.advance(*state, q, mode)
            with self.assertRaises(AssertionError):
                rules.advance(*state, q, mode)
        self.assertEqual(state[0], {str(k): 2 for k in rules.AWARDS})
        self.assertEqual(len(state[1]), 12)
        self.assertEqual(len(state[2]), 6)
        self.assertEqual({224, 241, 212, 210, 251}, rules.awarded(109, 'finish'))
        with self.assertRaises(AssertionError):
            rules.advance({}, {}, {}, 144, 'start')

    def test_individual_cannot_be_substituted_or_reused(self):
        v = dict(id='blue', kind=29, slot=1, place='pocket', origin='核心', bound=True,
                 petrified=True, gear={})
        ledger.core(v, 'blue', 29, 1)
        for change in [dict(id='other'), dict(slot=0), dict(petrified=False), dict(bound=False),
                       dict(origin='合成'), dict(protected=True), dict(gear={'id': 'belt'})]:
            with self.assertRaises(AssertionError):
                ledger.core(dict(v, **change), 'blue', 29, 1)


if __name__ == '__main__':
    unittest.main()
