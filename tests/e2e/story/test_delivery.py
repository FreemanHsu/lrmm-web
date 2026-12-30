"""Account-only falsifications. These are not browser evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tests.e2e.story import delivery, journal


class Delivery(unittest.TestCase):
    def test_identity(self):
        box = dict(id='one', qty=1, kind=4423, bound=True, place='bag', slot=79)
        held = dict(box, place='vault', slot=0)
        moves = [[dict(version=3, item_id='one', prior=None, current_state=box)],
                 [dict(version=6, item_id='one', prior=box, current_state=None)]]
        records = [dict(version=4, operation='deposit', item='one', amount=1, kind=4423, slot=0),
                   dict(version=5, operation='withdraw', item='one', amount=1, kind=4423, slot=79)]
        items = [moves[0][0], dict(version=4, item_id='one', prior=box, current_state=held),
                 dict(version=5, item_id='one', prior=held, current_state=box), moves[1][0]]
        row = dict(items=items, gp=[], pets=[])
        self.assertEqual(delivery.parcel(row, moves, records, True), 'one')
        for key, value in [('id', 'other'), ('kind', 4422), ('bound', False), ('qty', True)]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                broken = deepcopy(row)
                broken['items'][2]['current_state'] = dict(box, **{key: value})
                delivery.parcel(broken, moves, records, True)
        with self.assertRaises(AssertionError):
            delivery.parcel(row, moves, [], True)

    def test_revision(self):
        place = dict(cid='9', zone='059', cell=[88, 115])
        desk = dict(place, action='desk', target=delivery.START, near=True)
        review = dict(place, action='story review', speaker=delivery.START, number=145, mode='start',
                      version=8, foot=[91, 112], revisions=[2, 3, 4], pages=1)
        order = dict(place, action='story order', number=145, mode='start', speaker=delivery.START,
                     version=9, revision=4)
        calls = [dict(desk, branch='page1', revision=3), dict(desk, branch='start', revision=4),
                 review, order]
        self.assertEqual(journal.interactions(calls, '9'), [review])
        for index, patch in [(0, dict(branch='page2')), (1, dict(near=False)), (2, dict(revisions=[1, 1, 4])),
                             (3, dict(revision=3)), (3, dict(speaker=delivery.END)), (3, dict(version=8))]:
            with self.subTest(index=index, patch=patch), self.assertRaises(AssertionError):
                broken = deepcopy(calls)
                broken[index].update(patch)
                journal.interactions(broken, '9')

    def test_capacity(self):
        base = dict(id='pile', kind=8593, qty=99, bound=True, place='bag', slot=0)
        items = [dict(item_id='pile', version=10, prior=None, current_state=base)]
        for v in range(11, 86):
            merge = v == 85
            uid = str(11 if merge else v)
            single = dict(base, id=uid, slot=int(uid)-10, qty=1)
            pile = dict(base, qty=base['qty'] + (1 if merge else -1))
            items += [dict(version=v, item_id='pile', prior=base, current_state=pile),
                      dict(version=v, item_id=uid, prior=single if merge else None,
                           current_state=None if merge else single)]
            base = pile
        delivery.capacity({'items': items}, 86, 84)
        broken = deepcopy(items)
        broken[43]['current_state']['qty'] += 1
        with self.assertRaises(AssertionError):
            delivery.capacity({'items': broken}, 86, 84)


if __name__ == '__main__':
    unittest.main()
