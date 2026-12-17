"""Offline checks only. No actor, service, database or candidate."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from server.acceptance.client11.progression.main import RouteClock
from server.acceptance.client11.progression.verify import seed_assets, session, threshold
from server.acceptance.v010.play.timing import replay
from server.acceptance.v010.play.test_timing import row


def network():
    events = []
    for path, status in [('login',200), ('characters/select',202), ('logout',200)]:
        events.extend([dict(player='primary', path=path, event='request'),
                       dict(player='primary', path=path, event='response', status=status)])
    events.extend([dict(player='primary', path='events', event='response', status=200)]*3)
    events.append(dict(player='primary', path='game', event='request', epoch=5))
    return events


class Evidence(unittest.TestCase):
    def test_one_epoch(self):
        net = network()
        self.assertEqual(session(net,'primary',5,True), 3)
        for extra in [net[0], net[1], dict(net[-1], epoch=6), dict(net[-1], event='failed')]:
            with self.assertRaises(AssertionError):
                session(net+[extra], 'primary', 5, True)
        # Grouping peer is a separate identity.
        self.assertEqual(session(net+[dict(net[-1], player='guest', epoch=6)],'primary',5,True), 3)

    def test_reconnect(self):
        net = network()
        del net[-2]
        with self.assertRaises(AssertionError):
            session(net,'primary',5,True)

    def test_no_split_credit(self):
        quests = {1:2, 401:2}
        self.assertFalse(threshold('restored', 50, 7199.999, quests, 3))
        self.assertFalse(threshold('restored', 50, 7201, {1:2}, 3))
        self.assertTrue(threshold('restored', 7, 7200, quests, 1))

    def test_growth_gate(self):
        quests = {n:2 for n in (1, 2, 401, 138, 139, 201, 202)}
        self.assertFalse(threshold('lv50',49,40000,quests,3))
        self.assertFalse(threshold('lv50',50,40000,quests,2))
        self.assertTrue(threshold('lv50',50,14343,quests,3))
        for k in (1, 2, 3):
            self.assertFalse(threshold(f'sample{k}',2,310,quests,3))
            self.assertTrue(threshold(f'sample{k}',3,310,quests,3))

    def test_seed(self):
        seed = dict(hero=dict(template='0', map='057', gold='1000', level=1, experience='0'),
                    version=2, grants=dict(supplies=True,gold=True), bound=1000,
                    bag=[dict(kind=k,qty=q,bound=True) for k,q in [(8344,10),(8345,10),(431,1)]])
        seed_assets(seed)
        for field, value in [('bound',False),('kind',2),('qty',20)]:
            bad = deepcopy(seed)
            bad['bag'][0][field] = value
            with self.assertRaises(AssertionError):
                seed_assets(bad)

    def test_wait_excluded(self):
        with tempfile.TemporaryDirectory() as root:
            clock = RouteClock(Path(root))
            clock.begin('1')
            clock.phase = 'walk'
            clock.phase = None
            for t in (1,2):
                r = row(t, click=t)
                clock.receive(dict(doc=r['doc'],sample=r['sample'],at=r['at'], loss=0))
            clock.phase = 'select'
            self.assertEqual(clock.waits,1)
            clock.stop()
            self.assertEqual(replay(Path(root)),0)


if __name__=='__main__':
    unittest.main()
