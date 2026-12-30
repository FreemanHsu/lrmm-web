"""Verify each chapter at the paid, flute and comb checkpoints."""
from collections import Counter

from tests.e2e.story import journal, wild
from tests.e2e.story.rules import FRUIT, PEARLS, same
from tests.e2e.town import checks


PLAN = [
    [1, 'start', 'quest:1'], [1, 'finish', 'quest:1'],
    [3, 'start', 'story:3:210'], [2, 'start', 'quest:2'],
    [2, 'finish', 'story:2:251'], [2, 'step', 'story:2:251'],
    [3, 'finish', 'story:3:210'], [4, 'start', 'story:4:266'], [4, 'finish', 'story:4:266'],
]
PHASES = ['paid', 'flute', 'final']
LIMITS = [4, 7, 9]
REFUSED = [
    [2, 'QUEST_MATERIAL'], [3, 'QUEST_PREREQUISITE'], [3, 'QUEST_MATERIAL'],
]


def transfer(row, events, cid, held, stage):
    moves = journal.selected(events, cid, 'write')
    expected = [] if stage == 0 else [['deposit', 'storage'], ['withdraw', 'storage']]
    trips = [('guide:283', '057', '091', [135, 130]), ('guide:282', '091', '067', [137, 104])]
    same([[e['operation'], e['speaker']] for e in moves],
         expected + ([['journey', t[0]] for t in trips] if stage == 2 else []))
    for move in moves[:2]:
        assert move['npc'] == '84' and move['kind'] == 358 and move['item'] == held[358]
        checks.verify_storage(row, move)
    journal_trips = [e for e in row['adventure'] if e['reason'] == 'journey']
    assert len(journal_trips) == (2 if stage == 2 else 0)
    for (who, src, dst, cell), order, e in zip(trips, moves[2:], journal_trips):
        assert order['speaker'] == who and order['destination'] == e['destination'] == dst
        assert e['version'] == order['version'] and e['origin'] == src
        same([e['cell_x'], e['cell_y']], cell)
        same(e['prior'], e['current_state'])
        assert not checks.changes(row['items'], e['version'])


def visits(events, cid, stage):
    reviews = journal.interactions(events, cid)
    assert len(reviews) == (1, 9, 11)[stage]
    denied = journal.selected(events, cid, 'story refused')
    same([[e['number'], e['code']] for e in denied], REFUSED if stage else [])
    cancelled = journal.selected(events, cid, 'story cancelled')
    assert len(cancelled) == (5 if stage else 0)
    assert {e['revision'] for e in denied} <= {e['revision'] for e in cancelled}
    same([[e['number'], e['state']] for e in journal.selected(events, cid, 'story card')],
         [[1, 0], [3, 2], [4, 2]][:stage+1])
    walk = journal.selected(events, cid, 'story walk')
    same([e['cell'] for e in walk], wild.EVA[1:] if stage == 2 else [])
    if stage:
        assert [(e['mode'], e['number']) for e in reviews] == [
            ('start', 3), ('finish', 2), ('finish', 2), ('finish', 3),
            ('step', 2), ('step', 2), ('look', 2), ('finish', 3), ('finish', 3),
        ] + ([('start', 4), ('finish', 4)] if stage == 2 else [])
        probe, = journal.selected(events, cid, 'story probe')
        assert probe['case'] == 'unconfirmed fruit' and probe['code'] == 'CONFIRM_QUEST'
    if stage == 2:
        reached, = journal.selected(events, cid, 'story reached')
        assert (reached['person'], reached['steps'], reached['layer']) == (266, 143, 101)


def terminal(player, row, stage):
    a, cid = row['state'], row['id']
    assert player['hero']['id'] == cid
    assert row['map'] == ('017', '057', '031')[stage]
    same(row['cell'], [[34, 136], [160, 92], [93, 188]][stage])
    assert row['entry_layer'] == (102, 254, 101)[stage]
    assert player['home'] == checks.DEFAULT and not a.get('home')
    assert not row['pets'] and not a['pets'] and not a.get('pet_dex') and not a.get('material_miss')
    same(a.get('recipe_dex', {}), {'193+177': True} if stage else {})
    same(a['quests'], [{'1': 2, '2': 1, '3': 1}, {'1': 2, '2': 2, '3': 2},
                       {'1': 2, '2': 2, '3': 2, '4': 2}][stage])
    flags = [1000, 7, 8, 1001, 1002] + ([9, 10, 11] if stage else []) + ([1003, 12] if stage == 2 else [])
    same(a['flags'], {str(k): 1 for k in flags})
    same([player['quests'], player['flags']], [a['quests'], a['flags']])
    assert set(row['grants']) == {'gold', 'equipment', 'supplies', 'expedition'} | {
        'quest:' + q for q, value in a['quests'].items() if value == 2}
    assert not a['skills'] and player['skill_points'] == row['level'] * 2 and a['bound_gold'] == 1000
    assert row['stats']['str'] - 6 + a['points'] == 3 * (row['level']-1)
    assert all(row['stats'][key] == 5 for key in ('aim', 'luck', 'dex'))
    assert not a['vault'] and not a['auto'] and row['bank'] == '0'
    assert all(item['bound'] is True for item in a['bag'])


def verify(events, saved, ledger, deaths, phase, *, cold):
    stage = PHASES.index(phase)
    player, = saved
    row, = ledger.values()
    cid = row['id']
    terminal(player, row, stage)
    held = wild.verify_hunts(events, row, deaths, early=stage == 0)
    visits(events, cid, stage)
    expected = PHASES[:stage + int(cold)]
    journal.restarts(events, expected, 1)
    replays = [name for name, n in zip(expected, (4, 3, 2)) for _ in range(n)]
    same([e['phase'] for e in journal.selected(events, cid, 'story replay')], replays)
    plan = PLAN[:LIMITS[stage]]
    moves = journal.confirm(events, row, cid, plan, len(replays))
    calls = journal.selected(events, cid, 'story order')
    same([e['loss'] for e in calls], [n in (3, 5) for n in range(len(plan))])
    fights = journal.selected(events, cid, 'story hunt')
    for e in calls:
        assert e['xp'] == sum(h['xp'] for h in fights if h['version'] < e['version'])
    assert {r['item_id'] for r in moves[3]} == {held[k] for k in PEARLS}
    if stage:
        assert moves[4][0]['item_id'] == held[357] and not moves[5]
        assert {r['item_id'] for r in moves[6]} == {held[k] for k in FRUIT}
    if stage == 2:
        assert {m['item_id'] for m in moves[8] if m['prior']} == {held[362]}
    checks.verify_money(events, ledger, deaths)
    operations = checks.verify_contacts(events, ledger)
    transfer(row, events, cid, held, stage)
    used = Counter(e['kind'] for e in journal.selected(events, cid, 'consumed'))
    assert set(used) <= {8344, 8593} and used[8593] == (3 if stage else 1)
    kit = {8344: 10, 8345: 10, 431: 1, 8115: 10, 8593: 99, 3316: 1}
    if stage:
        kit[362 if stage == 1 else 361] = 1
    expected_bag = {k: n-used[k] for k, n in kit.items() if n > used[k]}
    items = row['state']['bag']
    assert len(items) == len(expected_bag)
    assert {r['kind']: r['qty'] for r in items} == expected_bag
    if stage == 1:
        assert {r['id'] for r in items if r['kind'] == 362} == {held[362]}
    return dict(phases=expected, orders=len(plan), settled=len(deaths), pickups=row['picks'],
                level=row['level'], xp=int(row['experience']), wallet=int(row['wallet']),
                services=operations, flags=row['state']['flags'], receipts=row['receipts'])
