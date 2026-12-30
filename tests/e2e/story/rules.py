"""Independent expectations for the two unseeded story walks. No browser imports."""
from collections import Counter
import json


SHARED = {1, 2, 104, 105, 106, 138, 139}
NEW = [3, 4, 5, 6, 7, 109, 132, 133, 140, 141, 142, 143, 144, 145]
# NPC, map, real foot and a reachable approach. A projected stand is not proof
# that we spoke to the right person, especially at the two overlapping old trees.
PLACES = {
    210: ('057', [163, 89], [160, 92]),
    251: ('017', [125, 87], [128, 84]),
    266: ('031', [96, 191], [93, 188]),
    206: ('059', [91, 112], [88, 115]),
    205: ('063', [189, 80], [191, 77]),
}
# Fixed dialogue counts, independent of the current server projection. These
# five tested faces include one legacy greeting shared by both routes at Debi.
PAGES = {
    (145, 206): {'start': 3},
    (145, 205): {'finish': 1},
    (2, 251): {'start': 3, 'finish': 1, 'step': 2, 'look': 1},
    (3, 210): {'start': 3, 'finish': 1},
    (4, 266): {'start': 3, 'finish': 1},
}
# (flags added, units removed, units given). 1 only checks the pearls.
PEARLS, FRUIT = (354, 355, 356), (358, 359, 360)
EFFECTS = {
    (1, 'start'): ((1000,), (), ()),
    (1, 'finish'): ((7, 8), (), ()),
    (2, 'start'): ((1001,), PEARLS, ()),
    (2, 'finish'): ((9,), (357,), ()),
    (2, 'step'): ((10,), (), ()),
    (3, 'start'): ((1002,), (), ()),
    (3, 'finish'): ((11,), FRUIT, ()),
    (4, 'start'): ((1003,), (), ()),
    (4, 'finish'): ((12,), (362,), (361,)),
    (145, 'start'): ((301,), (), (4423,)),
    (145, 'finish'): ((332,), (4423,), ()),
}


def same(a, b):
    """Treat true/1, 0/false, null/missing and 1.0/1 as different evidence."""
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True), (a, b)


def meeting(q, person, mode):
    assert (q, person) in PAGES and mode in PAGES[q, person]
    target = f'story:{q}:{person}'
    return [target, 'quest:1' if person == 210 else target, PAGES[q, person][mode]]


def projection(game):
    q = game['quests']
    rows = {r['id']: r for r in q['rows']}
    ids = list(rows)
    assert len(ids) == len(q['rows']) == 94 and ids[-len(NEW):] == NEW
    assert SHARED <= rows.keys() and not {107, 146} & rows.keys()
    for k, row in rows.items():
        assert type(k) is int
        expected = 'shared' if k in SHARED else 'story' if k in NEW else 'local'
        assert row['origin'] == expected
        same(row['state'], q['states'].get(str(k), 0))
    return rows


def stage(states, flags, grants, number, mode):
    """Apply a single permitted advance to copies. Never infer progress from loot."""
    added, _, _ = EFFECTS[number, mode]
    key = str(number)
    before = {'start': 0, 'finish': 1, 'step': 2}[mode]
    same(states.get(key, 0), before)
    reward = 'quest:' + key
    assert (reward in grants) == (mode == 'step')
    if mode == 'step':
        assert number == 2
        same(flags.get('9'), 1)
    if (number, mode) in ((3, 'finish'), (4, 'finish')):
        same(flags.get(str(number + 7)), 1)
    if (number, mode) == (2, 'start'):
        same([states.get('1'), flags.get('8')], [2, 1])
    assert all(str(k) not in flags for k in added)
    return (dict(states, **{key: min(2, before+1)}),
            dict(flags, **{str(k): 1 for k in added}),
            dict(grants, **({reward: True} if mode == 'finish' else {})))


def delta(before, after, number, mode):
    """Compare individual bag instances, including preserved pearls and the single box."""
    _, take, give = EFFECTS[number, mode]
    expected = dict(before)
    if (number, mode) == (1, 'finish'):
        assert set(PEARLS) <= {r['kind'] for r in before.values()}
    for kind in take:
        src = min((r for r in expected.values() if r['kind'] == kind), key=lambda r: r['slot'])
        uid = src['id']
        if src['qty'] > 1:
            expected[uid] = dict(src, qty=src['qty']-1)
        else:
            del expected[uid]
    if give:
        uid, = after.keys() - before.keys()
        assert uid
        k, = give
        slot = min(set(range(80)) - {r['slot'] for r in expected.values()})
        row = after[uid]
        assert row.get('name') and row.get('bound') is True and not row.get('expires_at')
        same([row['id'], row['slot'], row['kind'], row['qty']], [uid, slot, k, 1])
        expected[uid] = row
    same(expected, after)


def quest_event(row, order):
    """Verify one gameplay receipt against the durable journal and physical item moves."""
    q, mode, ver = order['number'], order['mode'], order['version']
    assert type(q) is type(ver) is int and ver > 0
    assert order['operation'] == 'quest_' + mode
    assert dict(row['operations'])[ver] == order['result'] and order['result']
    a, = [e for e in row['adventure'] if e['version'] == ver]
    assert a['origin'] == a['destination'] == order['zone']
    same([a['cell_x'], a['cell_y']], order['cell'])
    assert a['reason'] == order['operation'] and int(a['xp']) == order['xp']
    b, c = a['prior'], a['current_state']
    grants = {value: True for v, value in row['rewards'] if v < ver}
    qs, flags, _ = stage(b['quests'], b['flags'], grants, q, mode)
    same(dict(b, quests=qs, flags=flags), c)
    same([value for v, value in row['rewards'] if v == ver],
         ['quest:' + str(q)] if mode == 'finish' else [])
    assert not any(x['version'] == ver for key in ('gp', 'pets', 'pet_progress') for x in row[key])
    _, take, give = EFFECTS[q, mode]
    moves = [x for x in row['items'] if x['version'] == ver]
    assert len(moves) == len(take) + len(give)
    removed, granted = Counter(), Counter()
    for move in moves:
        src, dst = move['prior'], move['current_state']
        item = src or dst
        assert item['id'] == move['item_id'] and item['place'] == 'bag'
        assert type(item['qty']) is int and item['qty'] > 0
        if src:
            same(dst, dict(src, qty=src['qty']-1) if src['qty'] > 1 else None)
            removed[src['kind']] += 1
        else:
            assert dst['qty'] == 1 and dst['bound'] is True and not dst.get('expires_at')
            granted[dst['kind']] += 1
    assert removed == Counter(take) and granted == Counter(give)
    return moves
