"""Offline field checks against published encounters and deliberately altered receipts."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tests.e2e.story import wild


def pearls():
    events, moves, deaths = [], [], []
    for i, kind in enumerate((149, 201, 252)):
        version, k = i*3+3, 354+i
        kill, uid, item = f'kill-{i}', f'drop-{i}', f'item-{i}'
        ground = {uid: dict(owner='9', kind=k, qty=1, cell=[3, 7], protected=120100, expires=120100)}
        events.append(dict(action='story hunt', cid='9', kill=kill, ground=ground, zone='003',
                           kind=kind, n=1, gp=14, xp=2, level=1, version=version, order=version-1))
        events.append(dict(action='claimed', race=False, drop=uid, cid='9', kill=kill, kind=k,
                           item=item, version=version+1))
        share = dict(character_id=9, members=['9'], kill_id=kill, species=kind, version=version,
                     forfeit_gp=0, forfeit_xp=0, pet_xp={}, team_id='', team_version=0, share_cursor=0,
                     gp=14, base_gp=14, base_xp=2, hero_xp=2, settled_at=100)
        picked = dict(kill_id=kill, drop_id=uid, kind=k, qty=1, version=version+1,
                      picked_by=9, picked_at=500)
        drop = dict(kill_id=kill, drop_id=uid, kind=k, qty=1, zone='003', owner_id=9, x=3, y=7,
                    protected_until=120100, expires=120100, ground=False, picked=picked)
        deaths.append(dict(id=kill, killer='9', version=version, picks=1, unclaimed=0,
                           shares=[share], drops=[drop]))
        moves.append(dict(version=version+1, item_id=item, prior=None,
                          current_state=dict(id=item, place='bag', kind=k, qty=1, bound=True)))
    return events, dict(id='9', items=moves, kills=3, picks=3, experience='6'), deaths


class Field(unittest.TestCase):
    def test_sites(self):
        self.assertEqual(len(wild.sites()), 7)
        self.assertEqual(wild.passage(), 143)
        self.assertEqual(wild.earned(244, 13), (1, 2))
        self.assertEqual(wild.earned(244, 14), (2, 10))
        self.assertEqual(wild.earned(197, 54), (3, 50))
        self.assertEqual(wild.earned(249, 139), (4, 8))

    def test_patrol(self):
        homes = wild.sites()['006', 194]
        self.assertEqual(len(homes), 8)
        visible = dict(north=(100, 89), east=(166, 90), coast=(79, 90), far=(89, 121))
        self.assertEqual(wild.closest((100, 90), visible), 'coast')
        visible['coast'] = (79, 89)
        self.assertEqual(wild.closest((100, 90), visible), 'far')
        del visible['far']
        self.assertIsNone(wild.closest((100, 90), visible))

    def test_receipts(self):
        base = pearls()
        self.assertEqual(wild.verify_hunts(*base, True), {354: 'item-0', 355: 'item-1', 356: 'item-2'})
        for f in [
            lambda e, r, d: d[0]['drops'][0].update(owner_id=8),
            lambda e, r, d: d[0]['drops'][0]['picked'].update(picked_by=8),
            lambda e, r, d: d[0]['drops'][0]['picked'].update(picked_at=120100),
            lambda e, r, d: d[0]['drops'][0].update(protected_until=30100),
            lambda e, r, d: d[0]['shares'][0].update(species=201),
            lambda e, r, d: r['items'][1]['current_state'].update(bound=False),
            lambda e, r, d: r['items'][2]['current_state'].update(kind=355),
            lambda e, r, d: e[1].update(kill='kill-1'),
            lambda e, r, d: e[3].update(item='item-0'),
            lambda e, r, d: e.pop(),
            lambda e, r, d: r.update(experience='8'),
        ]:
            test = deepcopy(base)
            f(*test)
            with self.subTest(line=f.__code__.co_firstlineno), self.assertRaises(AssertionError):
                wild.verify_hunts(*test, True)


if __name__ == '__main__':
    unittest.main()
