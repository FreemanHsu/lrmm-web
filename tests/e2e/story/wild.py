"""Published 003/017/023/006 rolls and the all-clear 067 → 031 footpath."""
from collections import Counter
import json
from pathlib import Path

from tests.e2e.campaign import safe_walk
from tests.e2e.story.rules import FRUIT, PEARLS, same


ROOT = Path(__file__).resolve().parents[3]
# Map, count, level, XP, paid GP, ordinary and personal slots. The personal
# chance is per eligible kill. A guarantee is a ground item, never a pickup.
LOW = [(4367, 8), (4375, 4)]
HIGH = [(4375, 4), (4368, 8), (4370, 5)]
MATERIALS = {149: (354,), 201: (355,), 252: (356,), 197: (357,), 249: FRUIT, 194: (362,)}
SITES = {
    149: ('003', 15, 3, 2, 14, [(354, 45)] + LOW),
    201: ('003', 20, 3, 2, 14, [(355, 45)] + LOW),
    252: ('003', 15, 3, 2, 14, [(356, 45)] + LOW),
    244: ('017', 25, 5, 5, 18, [(8344, 10)] + LOW + [(5910, 5)]),
    197: ('023', 20, 11, 25, 30, [(357, 50), (5917, 20)] + HIGH),
    249: ('006', 25, 15, 45, 38, [(262, 2), (242, 1)] + HIGH + [(k, 20) for k in FRUIT]),
    194: ('006', 25, 15, 45, 38, [(262, 2), (242, 1)] + HIGH + [(362, 25)]),
}
# A direct walk to Eva crosses several aggressive patrols. Each leg here
# admits the ideal octile cost and the *entire* rectangle is free of risk.
EVA = [(220, 146), (154, 150), (151, 153), (110, 155), (104, 166),
       (103, 167), (99, 171), (92, 187), (93, 188)]


def passage():
    ground, risk = safe_walk.field('031')
    sight, rows = safe_walk.patrols()
    same(sight['031'], {264: 5, 267: 5})
    guards = Counter(r['Kind'] for r in rows if r['Zone'] == '031' and r['Kind'] in sight['031'])
    assert guards == {264: 25, 267: 25}
    steps = 0
    for a, b in zip(EVA, EVA[1:]):
        steps += safe_walk.distance(a, b)
        (xmin, xmax), (ymin, ymax) = (sorted(axis) for axis in zip(a, b))
        for x in range(xmin, xmax+1):
            for y in range(ymin, ymax+1):
                assert (x, y) in ground and not risk.get((x, y)), (a, b, x, y)
    assert steps == 143
    return steps


def southern(cell):
    return cell[1] >= 90 and cell[0] <= 165


def closest(origin, seen):
    return min((k for k, cell in seen.items() if southern(cell)),
               key=lambda k: safe_walk.distance(origin, seen[k]), default=None)


def sites():
    catalog = json.loads((ROOT/'server/content/v010.json').read_bytes())['catalog']
    homes = {}
    for kind, (zone, n, level, base, gp, drops) in SITES.items():
        rows = [r for r in catalog['encounters'] if (r['Zone'], r['Kind']) == (zone, kind)]
        points = [tuple(r['Cell']) for r in rows]
        assert len(points) == len(set(points)) == n
        for r in rows:
            same([r['Level'], r['XP'], r['GP']*2, r['Drops'], r['Boss']], [level, base, gp, drops, False])
        if zone == '006':
            # The north is inhabited by aggressive #208. Keep both fights
            # on the south coast, even if a different instance is nearer.
            points = [cell for cell in points if southern(cell)]
            assert points
        homes[zone, kind] = points
    return homes


def earned(kind, xp):
    # No party, pet or other damage. XP caps apply before the next level.
    level = 1 + sum(xp >= t for t in (14, 54, 139, 290, 530))
    zone, _, _, base, *_ = SITES[kind]
    assert level <= 5
    if zone == '003':
        assert level <= 2
        points = 2 if level == 1 else 4
    elif kind == 244:
        assert level <= 2
        points = 2 if level == 1 else 10
    elif level == 3:
        points = base*2
    else:
        assert level >= 4
        points = 8
    return level, points


def prove_pickup(row, d, e):
    # Existing item-suite helpers do not classify the legacy pearls or
    # harmonica as bound. Verify all eight quest-only drops explicitly.
    pickup = d['picked']
    assert pickup and not d['ground'] and e['race'] is False
    uid, cid, version, kind = e['item'], e['cid'], e['version'], d['kind']
    assert d['expires']-120000 <= pickup['picked_at'] < d['expires']
    same([pickup[k] for k in ('drop_id', 'kill_id', 'kind', 'qty', 'version')],
         [e['drop'], e['kill'], e['kind'], 1, version])
    assert str(pickup['picked_by']) == str(d['owner_id']) == cid == row['id']
    m, = [r for r in row['items'] if r['version'] == version]
    assert m['item_id'] == uid and m['prior'] is None
    item = m['current_state']
    same([item['id'], item['kind'], item['qty'], item['bound'], item['place']], [uid, kind, 1, True, 'bag'])
    assert not item.get('expires_at')


def verify_hunts(events, row, deaths, early):
    fights = [e for e in events if e['action'] == 'story hunt']
    picks = {e['drop']: e for e in events if e['action'] == 'claimed'}
    by_death = {d['id']: d for d in deaths}
    assert len(fights) == row['kills'] == len(deaths) == len(by_death) == len({e['kill'] for e in fights})
    assert len(picks) == row['picks'] == sum(e['action'] == 'claimed' for e in events)
    cid, xp = row['id'], 0
    held, seen, totals = {}, set(), Counter()
    for f in fights:
        kind, kill = f['kind'], f['kill']
        zone, _, _, _, gp, drops = SITES[kind]
        if zone == '006':
            assert f['approach'][1] >= 75 and southern(f['approach'])
        totals[kind] += 1
        assert f['n'] == totals[kind] <= (8 if kind == 244 else 5)
        d = by_death[kill]
        s, = d['shares']
        assert d['killer'] == f['cid'] == cid == str(s['character_id'])
        assert s['members'] == [cid] and s['species'] == kind and s['kill_id'] == kill
        assert d['version'] == s['version'] == f['version'] >= f['order']
        assert not s['forfeit_gp'] and not s['forfeit_xp'] and not s['pet_xp']
        assert not s['team_id'] and not s['team_version'] and not s['share_cursor']
        assert s['gp'] == s['base_gp'] == f['gp'] == gp
        level, reward = earned(kind, xp)
        assert f['level'] == level and s['hero_xp'] == s['base_xp'] == f['xp'] == reward
        xp += reward
        assert d['unclaimed'] == sum(t['ground'] for t in d['drops'])
        assert d['picks'] == sum(bool(t['picked']) for t in d['drops'])
        assert len(d['drops']) == len(f['ground']) == len({t['kind'] for t in d['drops']})
        for t in d['drops']:
            uid, k = t['drop_id'], t['kind']
            assert uid not in seen and uid and t['kill_id'] == kill and t['qty'] == 1
            seen.add(uid)
            assert k in set(dict(drops)) | {100000+kind}
            assert str(t['owner_id']) == cid and t['zone'] == f['zone'] == zone
            private = k in MATERIALS.get(kind, ()) or k > 100000
            assert t['protected_until'] == s['settled_at'] + (120000 if private else 30000)
            assert t['expires'] == s['settled_at'] + 120000
            same(f['ground'][uid], dict(owner=cid, kind=k, qty=1, cell=[t['x'], t['y']],
                                        protected=t['protected_until'], expires=t['expires']))
            if k in MATERIALS.get(kind, ()):
                assert k not in held and uid in picks
                prove_pickup(row, t, picks[uid])
                held[k] = picks[uid]['item']
            else:
                assert not t['picked'] and (t['ground'] or t['expires'] <= d['read_at'])
        if totals[kind] == 5:
            assert set(MATERIALS.get(kind, ())) <= held.keys()
    wanted = set(PEARLS) if early else {*PEARLS, 357, *FRUIT, 362}
    assert held.keys() == wanted and len(set(held.values())) == len(picks) == len(wanted)
    sequence = [149, 201, 252] if early else [149, 201, 252, 244, 197, 249, 194]
    assert [e['kind'] for e in fights] == [k for k in sequence for _ in range(totals[k])]
    assert picks.keys() <= seen and int(row['experience']) == xp
    return held
