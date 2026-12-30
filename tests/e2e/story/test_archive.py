"""Receipt substitutions that a balance-only comparison could miss."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tests.e2e.story import archive


class Exports(unittest.TestCase):
    def test_witness(self):
        paid = dict(operation='quest_start', version=7, replay=True, loss=True)
        failed = dict(operation='quest_start', version=6, code='FULL')
        events = [dict(failed, action='UI refused'), dict(failed, action='story refused'),
                  dict(action='refused', operation='quest_start', version=6, code='STALE_NPC'), dict(action='story cancelled', version=6),
                  dict(paid, action='one receipt'), dict(paid, action='story order')]
        archive.witnesses(events)
        for i in range(len(events)):
            with self.subTest(omitted=i), self.assertRaises(AssertionError):
                archive.witnesses(events[:i]+events[i+1:])
        for patch in [dict(version=True), dict(loss=1), dict(operation='quest_finish')]:
            with self.subTest(change=patch), self.assertRaises(AssertionError):
                archive.witnesses(events[:-1]+[dict(events[-1], **patch)])

    def test_ground(self):
        drop = dict(ground=True, expires=4000, picked=None)
        before = [dict(read_at=3000, drops=[drop], unclaimed=1)]
        after = [dict(read_at=4000, drops=[dict(drop, ground=False)], unclaimed=0)]
        archive.grounds(before, after)
        for patch in [dict(expires=3000), dict(picked={'kind': 354})]:
            changed = deepcopy(after)
            changed[0]['drops'][0].update(patch)
            with self.subTest(change=patch), self.assertRaises(AssertionError):
                archive.grounds(before, changed)
        with self.assertRaises(AssertionError):
            archive.grounds(before, [dict(after[0], read_at=3999)])

    def test_restart(self):
        saved = [dict(hero=dict(id='9'), version=8)]
        events = [dict(action='story shutdown', phase='paid', versions=[8]),
                  dict(action='story replay', phase='paid', cid='9'),
                  dict(action='story restored', phase='paid', versions=[8])]
        self.assertEqual(archive.terminal(events, 'paid', saved), [])
        for index, change in [(0, dict(versions=[9])), (1, dict(cid='8')), (1, dict(phase='final'))]:
            changed = deepcopy(events)
            changed[index].update(change)
            with self.subTest(index=index, change=change), self.assertRaises(AssertionError):
                archive.terminal(changed, 'paid', saved)


if __name__ == '__main__':
    unittest.main()
