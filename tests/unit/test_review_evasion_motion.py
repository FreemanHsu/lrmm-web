"""Synthetic traces and visible movement only. No browser or account access."""
import _paths
import unittest

from review_client_saves import Mismatch
from review_evasion_motion import STEP, TOWN, observed_move, trace


def sample(n=5):
    return dict(remote=True, seen=0, sounds=0, frames=61, ticks=list(range(41)),
                poses=list(range((n+1)//2)), steps=list(range(20)),
                active=list(range(n)), stopped=list(range(n,41)))


class MotionEvidence(unittest.TestCase):
    def test_requires_early_stop_and_continued_effect(self):
        self.assertEqual(trace(sample(), True), 5)
        self.assertEqual(trace(dict(sample(2), remote=False, seen=1), False), 2)
        for override in (sample(0), sample(30), dict(seen=1), dict(sounds=1), dict(remote=False),
                         dict(active=[0,1,4]), dict(stopped=[5,6]), dict(ticks=list(range(40))),
                         dict(steps=list(range(19))), dict(poses=[0,1,2,3]), dict(frames=39)):
            with self.subTest(keys=tuple(override)), self.assertRaises(Mismatch):
                trace(dict(sample(), **override), True)

    def test_motion_must_be_same_actor_before_effect_ends(self):
        def event(n):
            return dict(id=n,bridge_ms=n*100)
        moved = dict(key='3:8', entry_generation=3, cell=TOWN, target=STEP, status=0)
        update = dict(event(3), type='entity', entity=moved)

        def check_rows(rows):
            observed_move(rows, event(1), event(5), moved['key'], 3)

        check_rows([update, dict(update,entity=dict(moved,key='0:8'))])
        lost = dict(event(2),type='entity_removed',key=moved['key'])
        for rows in ([],[lost],[lost,update],[update,update],[dict(update,id=6)],
                     [dict(update,id=0)],[dict(update,bridge_ms=600)]):
            with self.assertRaises(Mismatch):
                check_rows(rows)
        for patch in (dict(key='3:9'),dict(entry_generation=4),dict(status=1),
                      dict(target=TOWN),dict(cell=STEP)):
            with self.subTest(patch=patch), self.assertRaises(Mismatch):
                check_rows([dict(update,entity=dict(moved,**patch))])
