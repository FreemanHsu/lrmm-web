import unittest
from .checks import COMMON, PLAYERS, group, mapping, sequence


def bar(actor, trained=True):
    _, career, skill, _, name, cost = PLAYERS[actor]
    rows = []
    for i, key in enumerate(COMMON+[career, 'advanced']):
        label, mp = (name, cost) if key == skill else (key, 12)
        active = trained and key == skill
        rows.append(dict(key=key, name=label, mp=mp, level=int(active), disabled=not active,
                         id='quick-'+key, title=f'{label} · {mp} MP',
                         caption=(str(i+1)+' ' if i<9 else '')+label))
    return rows


class SwitchKeys(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(group('switchkeys1'), 'switchkeys1')
        for value in ['switchkeys0','other1','switchkeys1/','switchkeys']:
            with self.assertRaises(ValueError):
                group(value)

    def test_profiles(self):
        for actor in 'ABA':
            for trained in [False, True]:
                mapping(actor, bar(actor, trained), trained)

    def test_stale(self):
        for i, update in [(8,dict(key='renewal')), (1,dict(level=0)), (4,dict(disabled=False)),
                          (4,dict(caption='2 战意')), (9,dict(key='renewal')), (2,dict(id='quick-heal'))]:
            rows = bar('A')
            rows[i].update(update)
            with self.assertRaises(AssertionError):
                mapping('A', rows, True)
        with self.assertRaises(AssertionError):
            mapping('B', bar('A'), True)

    def test_commands(self):
        expected = [('A','grant','gold'), ('A','learn','heal'), ('A','cast','heal'),
                    ('B','grant','gold'), ('B','learn','focus'), ('B','cast','focus'), ('A','cast','heal')]
        rows = [dict(actor=x, action=y, value=z, request_id=str(i)) for i,(x,y,z) in enumerate(expected)]
        sequence(rows)
        for tail in [[], [rows[2]], [dict(rows[-1],value='focus')], rows[-2:]]:
            with self.assertRaises(AssertionError):
                sequence(rows[:-1]+tail)
