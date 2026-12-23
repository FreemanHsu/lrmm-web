"""Synthetic checks only. No browser, network, credentials or files."""
import unittest

from server.acceptance.client11.compat import actor


class ActorTest(unittest.TestCase):
    def setUp(self):
        self.seed = dict(ids=['1', '2'], names=['甲', '乙'], before=[dict(experience='0', wallet='1000')])
        self.opened = dict(phase='open', id='one', history=[], sides=[dict(character_id=k) for k in '21'])
        self.opened['self'] = '1'
        self.hero = dict(id='1', name='甲', map='003', experience='8', gold='1003')
        self.earned = dict(xp=8, gp=1003)

    def test_only_open_with_b(self):
        actor._check_open(self.opened, self.seed['ids'])
        for changes in [dict(phase='invited'), dict(history=['settled']), {'self': '2'},
                        dict(sides=[dict(character_id='1'), dict(character_id='3')])]:
            with self.subTest(changes=changes), self.assertRaises(AssertionError):
                actor._check_open(self.opened | changes, self.seed['ids'])

    def test_exact_persisted_assets(self):
        for drops in [None, [], [dict(mine=False)]]:
            actor._check_refresh(dict(player=self.hero, drops=drops), self.seed, self.earned)
        for changes in [dict(id='2'), dict(name='乙'), dict(map='057'),
                        dict(experience='7'), dict(gold='1002')]:
            with self.subTest(changes=changes), self.assertRaises(AssertionError):
                actor._check_refresh(dict(player=self.hero | changes, drops=[]), self.seed, self.earned)

    def test_unchanged_meter_or_pending_pickup(self):
        for xp, gp, drops in [(0, 1003, []), (8, 1000, []), (8, 1003, [dict(mine=True)])]:
            hero = dict(self.hero, experience=str(xp), gold=str(gp))
            with self.subTest(xp=xp, gp=gp), self.assertRaises(AssertionError):
                actor._check_refresh(dict(player=hero, drops=drops), self.seed, dict(xp=xp, gp=gp))


if __name__ == '__main__':
    unittest.main()
