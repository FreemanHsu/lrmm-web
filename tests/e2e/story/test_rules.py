"""Offline false positives for the Chrome story journal. No runtime, DB or test credentials."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tests.e2e.story import rules


class Progress(unittest.TestCase):
    def test_tree(self):
        progress = {}, {}, {}
        for q, mode in [(1, 'start'), (1, 'finish'), (3, 'start'), (2, 'start'), (2, 'finish')]:
            progress = rules.stage(*progress, q, mode)
        states, flags, awards = progress
        self.assertNotIn('10', flags)
        with self.assertRaises(AssertionError):
            rules.stage(*progress, 2, 'finish')
        with self.assertRaises(AssertionError):
            rules.stage(*progress, 3, 'finish')
        asked = rules.stage(*progress, 2, 'step')
        self.assertEqual(asked, (states, dict(flags, **{'10': 1}), awards))
        with self.assertRaises(AssertionError):
            rules.stage(*asked, 2, 'step')
        new = rules.stage(*asked, 3, 'finish')
        self.assertEqual(new[0], {'1': 2, '2': 2, '3': 2})
        self.assertEqual(new[1]['11'], 1)
        self.assertEqual(len(new[2]), 3)

    def test_parcels(self):
        src = dict(id='only', qty=1, bound=True, kind=4423, name='box', slot=0)
        rules.delta({}, {'only': src}, 145, 'start')
        rules.delta({'only': src}, {}, 145, 'finish')
        for changed in [dict(kind=4422), dict(slot=78), dict(qty=True), dict(bound=1), dict(expires_at=8)]:
            with self.subTest(changed=changed), self.assertRaises(AssertionError):
                rules.delta({}, {'only': dict(src, **changed)}, 145, 'start')

    def test_ledger(self):
        old = dict(flags={'301': 1}, quests={'145': 1}, skills={}, material_miss=None)
        new = dict(old, flags={'301': 1, '332': 1}, quests={'145': 2})
        entry = dict(version=3, origin='063', destination='063', cell_x=191, cell_y=77, xp='8000',
                     reason='quest_finish', prior=old, current_state=new)
        order = dict(number=145, mode='finish', version=3, result='done', zone='063',
                     cell=[191, 77], xp=8000, operation='quest_finish')
        item = dict(id='one', kind=4423, qty=1, place='bag', bound=True, slot=0)
        move = dict(version=3, item_id='one', prior=item, current_state=None)
        ledger = dict(operations=[[3, 'done']], adventure=[entry], items=[move], rewards=[[3, 'quest:145']],
                      gp=[], pets=[], pet_progress=[])
        self.assertEqual(rules.quest_event(ledger, order), [move])
        for change in [
            dict(operations=[[3, 'other']]), dict(rewards=[[3, 'quest:139']]), dict(gp=[dict(version=3)]),
            dict(items=[]), dict(items=[dict(move, prior=dict(item, kind=4422))]),
            dict(adventure=[dict(entry, xp=0)]), dict(adventure=[dict(entry, cell_y=76)]),
            dict(adventure=[dict(entry, current_state=dict(new, flags={'301': 1, '332': True}))]),
        ]:
            changed = dict(deepcopy(ledger), **change)
            with self.subTest(change=change), self.assertRaises(AssertionError):
                rules.quest_event(changed, order)


if __name__ == '__main__':
    unittest.main()
