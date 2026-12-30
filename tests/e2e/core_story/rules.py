"""Independent publication and arithmetic checks for the single-player trial."""
from bisect import bisect_right
import json
from pathlib import Path

from tests.e2e.campaign.maps import ZONES, walk

ROOT = Path(__file__).resolve().parents[3]
XP = (0, 14, 54, 139, 290, 530, 889, 1400, 2100, 3028, 4402, 6550, 9422,
      13104, 17757, 23569, 30753, 39848, 51299, 65136, 81751)
TARGET = XP[19] - 8000
STEPS = [(138, 'start'), (143, 'start'), (145, 'start'), (145, 'finish'),
         (143, 'finish'), (138, 'finish'), (139, 'start'), (139, 'finish'),
         (144, 'start'), (144, 'finish'), (109, 'start'), (109, 'finish')]
# Person, zone, printed foot, reachable tile, dialogue pages, story switch.
MEET = {
    138: (250, '057', [70, 151], [70, 148], (5, 1), (291, 292)),
    139: (250, '057', [70, 151], [70, 148], (2, 1), (293, 294)),
    143: (248, '057', [145, 192], [143, 190], (4, 1), (316, 317)),
    144: (248, '057', [145, 192], [143, 190], (3, 1), (318, 319)),
    109: (215, '057', [92, 196], [95, 194], (2, 1), (1021, 47)),
}
COURIER = {
    'start': (206, '059', [91, 112], [88, 115], (3, 1), (301, 332)),
    'finish': (205, '063', [189, 80], [191, 77], (3, 1), (301, 332)),
}
AWARDS = {138: 600, 139: 8000, 143: 600, 144: 8100, 109: 0, 145: 8000}
EXCHANGE = {143: 61, 109: 29}
RANDOM = {224: '运动猫', 241: '木偶人', 212: '变异拳击兔', 210: '变异博士鹰', 251: '亘马立奥'}
ITEMS = {
    (145, 'start'): (4423, 1), (145, 'finish'): (4423, -1),
    (138, 'finish'): (4417, 1), (143, 'finish'): (4435, 1),
    (139, 'finish'): (4418, -10), (144, 'finish'): (4436, -1),
}
# Zone, number of anchors, level, published XP, credited GP, possible table drops.
FIELDS = {
    101: ('025', 40, 18, 240, 80, [[4418, 60]]),
    61: ('023', 12, 9, 17, 26, [[8344, 10], [4367, 8], [4375, 4]]),
    29: ('002', 45, 20, 200, 50, [[262, 2], [242, 1], [180, 25]]),
    497: ('015', 5, 24, 835, 38, [[262, 2], [242, 1], [8624, 45], [4436, 20]]),
}
GOODS = {101: 4418, 61: 100061, 497: 4436}
CORE_ODDS = {101: [40, 25], 61: [40, 25], 29: [40, 25], 497: [35, 30]}
LIMIT = {101: 50, 61: 25, 29: 240, 497: 5}
CAMP = (164, 180)
LEGS = [
    ('057', '003', '017', '059', '023', '014', '025', '063', '025', '014', '023'),
    # Avoid cutting through the active #208 corridor at the north exit of 006.
    ('057', '003', '017', '059', '023', '014', '025', '063', '002', '063', '025', '015'),
]
# Portal selection always uses the first matching published destination.
GATES = [(a, b) for leg in LEGS for a, b in zip(leg, leg[1:])]


def same(actual, expected):
    """Never accept a boolean flag in place of an integer or a missing key."""
    assert json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), (actual, expected)


def desk(q, mode):
    return COURIER[mode] if q == 145 else MEET[q]


def required(q, mode):
    return EXCHANGE.get(q) if mode == 'finish' else None


def awarded(q, mode):
    if mode == 'finish':
        return {139: {101}, 144: {29}, 109: set(RANDOM)}.get(q, set())
    return set()


def gain(kind, level):
    """No partner XP. 29 has a hunt row. 101 and 61 take the tutorial cap."""
    assert 12 <= level < 20
    if kind == 497:
        # route.go caps every Lv21+ monster to 10% of the owner's budget.
        budget = (XP[level] - XP[level-1]) // (2 * (18 + level//5))
        return (max(1, budget * 2 // 10) + 1) // 2
    _, _, enemy, base, *_ = FIELDS[kind]
    reward = base if kind == 29 else min(base, 2 * (enemy * enemy // 8))
    percent = max(10, 100 - 15 * max(0, level - enemy - 4))
    return (reward * percent + 99) // 100


def level(xp):
    assert 0 <= xp < XP[-1]
    return bisect_right(XP, xp)


def advance(qs, flags, grants, q, mode):
    phase = ('start', 'finish').index(mode)
    flag = str(desk(q, mode)[-1][phase])
    key = str(q)
    assert qs.get(key, 0) == phase and flag not in flags and 'quest:' + key not in grants
    if q in (139, 144):
        assert qs.get(str(q-1)) == 2
    unlocked = {'quest:' + key: True} if phase else {}
    return ({**qs, key: phase+1}, {**flags, flag: 1}, {**grants, **unlocked})


def sources(root=ROOT):
    c = json.loads((root/'server/content/v010.json').read_bytes())['catalog']
    stations = {n['person']: n for n in c['story']['stations']}
    quests = {q['id']: q for q in c['quests']}
    for q, mode in STEPS:
        who, zone, foot, stand, pages, _ = desk(q, mode)
        s = stations[who]
        same([s['map'], s['cell'], s['stand']], [zone, foot, stand])
        t, = [t for t in s['topics'] if t['id'] == q]
        assert len(t[mode]) == pages[int(mode == 'finish')] and quests[q]['xp'] == AWARDS[q]
        walk(zone, *stand)
    assert quests[109]['level'] == quests[144]['level'] == 20
    assert quests[144]['core'] == 29 and quests[139]['core'] == 101
    assert quests[144]['materials'][1] == [[4436, 1]] and quests[139]['materials'][1] == [[4418, 10]]
    assert CORE_ODDS.keys() == FIELDS.keys()
    for kind, odds in CORE_ODDS.items():
        same(c['companions']['cores'][str(kind)], odds)
    assert all(c['companions']['pets'][str(k)][0] == name for k, name in RANDOM.items())
    sites = {}
    for k, (zone, n, lev, xp, gp, drops) in FIELDS.items():
        rows = [r for r in c['encounters'] if (r['Zone'], r['Kind']) == (zone, k)]
        points = [tuple(r['Cell']) for r in rows]
        assert len(set(points)) == len(points) == n
        for r in rows:
            same([r['Level'], r['XP'], 2*r['GP'], r['Drops'], r['Boss']], [lev, xp, gp, drops, False])
        sites[zone, k] = points
    assert CAMP in sites['015', 497]
    # Only this one anchor is visible from camp even with eight tiles of drift.
    assert all(home == CAMP or max(abs(x-y) for x,y in zip(CAMP, home)) > 16+8
               for home in sites['015', 497])
    sample, = [r for r in c['pace']['habitats'] if r['Zone'] == '015' and r['Kind'] == 497]
    same([sample[k] for k in ('Aggro', 'Attempts', 'Interval', 'RareSeconds')], [False, 5, 10, 0])
    for a, b in GATES:
        arrival = gate(a, b)
        assert arrival['map'] == b
        walk(b, *arrival['cell'])
    same(gate('025', '015'), dict(map='015', cell=[164, 205], layer=103))
    # The western 063 gate is shorter but exposes the hero to a hostile patrol.
    guards = {(r['Zone'], r['Kind']): r['Sight'] for r in c['pace']['habitats'] if r['Aggro']}
    assert not {z for z, _ in guards} & {a for a, _ in GATES}
    assert {k: r for (z, k), r in guards.items() if z == '015'} == {210: 5, 212: 5}
    anchors = [tuple(r['Cell']) for r in c['encounters'] if r['Zone'] == '015' and
               (r['Zone'], r['Kind']) in guards]
    assert len(anchors) == 30
    for y in range(172, 206):
        for x in (range(156, 173) if y <= 188 else (164,)):
            walk('015', x, y)
            assert min(max(abs(x-i), abs(y-j)) for i, j in anchors) > 5 + 4
    return sites


def gate(a, b):
    return next(p['arrival'] for p in ZONES[a]['portals'] if p['to'] == b)


def ensure_limit(kind, attempt, hits, obtained):
    """The fifth miss can't occur while a personal material is still needed."""
    assert 1 <= attempt <= LIMIT[kind]
    if kind in GOODS:
        assert not obtained or attempt - hits <= (25 if kind == 61 else 5)
        assert obtained or attempt - hits < (25 if kind == 61 else 5)
