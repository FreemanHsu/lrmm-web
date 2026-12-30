"""Reconcile the complete two-player fruit delivery, not just the 8000 XP balance."""
from tests.e2e.story import layout
from tests.e2e.story.journal import confirm, interactions, restarts, selected
from tests.e2e.story.rules import same
from tests.e2e.town import checks


ROUTE = [
    ['057', '003', [24, 182], 103], ['003', '017', [34, 136], 102],
    ['017', '059', [74, 229], 102], ['059', '023', [222, 64], 101],
    ['023', '014', [151, 221], 103], ['014', '025', [162, 225], 103],
    ['025', '063', [221, 188], 101],
]
START = 'story:145:206'
END = 'story:145:205'
PLAN = [[145, 'start', START], [145, 'finish', END]]
BASE = {'gold', 'equipment', 'supplies', 'expedition'}


def capacity(row, first, full):
    # Rebuild the opening stack, the 74 one-unit splits and the one merge.
    assert first == full + 2
    moves = [r for r in row['items'] if 0 < r['version'] <= full + 1 and
             (r['prior'] or r['current_state'])['kind'] == 8593]
    assert len(moves) == 151
    new = moves[0]
    dest = new['current_state']
    assert new['prior'] is None and dest['qty'] == 99 and dest['bound'] is True
    assert new['version'] == full - 74 and dest['place'] == 'bag'
    singles = {}
    for v in range(full - 73, full + 2):
        a, b = sorted(checks.changes(moves, v), key=lambda e: e['item_id'] != dest['id'])
        same(a['prior'], dest)
        merging = v > full
        dest = dict(dest, qty=dest['qty'] + (1 if merging else -1))
        same(a['current_state'], dest)
        uid = b['item_id']
        if merging:
            same(b['prior'], singles.pop(uid))
            assert b['current_state'] is None
        else:
            x = b['current_state']
            assert b['prior'] is None and uid not in singles
            same(x, dict(dest, id=uid, qty=1, slot=x['slot']))
            singles[uid] = x
    assert len(singles) == 73 and dest['qty'] == 26


def parcel(row, moves, storage, done):
    start, = moves[0]
    box = start['current_state']
    uid = start['item_id']
    assert box['id'] == uid and box['kind'] == 4423 and box['bound'] is True
    for e in storage:
        assert e['item'] == uid and e['amount'] == 1 and e['kind'] == 4423
        checks.verify_storage(row, e)
        m, = checks.changes(row['items'], e['version'])
        same(m['prior'], box)
        box = m['current_state']
    if done:
        last, = moves[1]
        assert last['item_id'] == uid and last['current_state'] is None
        same(last['prior'], box)
    else:
        held, = [x for x in row['state'][box['place']] if x['kind'] == 4423]
        same(dict(held, place=box['place']), box)
    changes = [e['version'] for e in row['items'] if (e['prior'] or e['current_state'])['kind'] == 4423]
    expected = [start['version']] + [e['version'] for e in storage]
    if done:
        expected.append(last['version'])
    same(changes, expected)
    return uid


def courier(events, row, save, i, done, phases):
    cid = row['id']
    assert cid == save['hero']['id']
    assert row['map'] == ('063' if done else '059') and row['entry_layer'] == (101 if done else 102)
    assert not row['pets'] and not row['pet_progress'] and not row['kills'] and not row['picks']
    a = row['state']
    same(a['quests'], {'145': 2 if done else 1})
    same(a['flags'], {'301': 1, '332': 1} if done else {'301': 1})
    same(a['quests'], save['quests'])
    same(a['flags'], save['flags'])
    assert not a.get('material_miss') and not a['skills'] and not a['auto']
    assert set(row['grants']) == BASE | ({'quest:145'} if done else set())
    same([row['level'], int(row['experience']), a['points'], save['skill_points']],
         [12, 8000, 33, 24] if done else [1, 0, 0, 2])
    same([row['stats']['hp'], row['stats']['mp']], [232, 105] if done else [100, 50])
    assert (row['wallet'], a['bound_gold'], row['bank']) == ('1000', 1000, '0')
    assert save['home'] == checks.DEFAULT and not a.get('home')
    assert len(a['bag']) == (79 if i == 0 else 6 + int(not done))
    assert len(a['vault']) == int(not done and i == 0)
    assert len(row['adventure']) == 1 + int(done)
    route = selected(events, cid, 'story gate')
    same([[e[k] for k in ('src', 'dest', 'cell', 'layer')] for e in route], ROUTE[:7 if done else 3])
    orders = selected(events, cid, 'story order')
    failures = selected(events, cid, 'story refused')
    same([[e['speaker'], e['code']] for e in failures],
         ([[START, 'FULL']] + ([[END, 'QUEST_MATERIAL']] if done else [])) if i == 0 else [])
    same([e['speaker'] for e in selected(events, cid, 'story cancelled')],
         [START] + ([END] if done and i == 0 else []))
    probes = selected(events, cid, 'story probe')
    expected = [['other courier', 'STALE_NPC'],
                ['wrong branch', 'NPC_REQUIRED'] if i else ['missing confirmation', 'CONFIRM_QUEST']]
    if done:
        expected.extend([['other courier', 'STALE_NPC'],
                         ['missing confirmation', 'CONFIRM_QUEST'] if i else ['wrong seller', 'NPC_REQUIRED']])
    same([[e['case'], e['code']] for e in probes], expected)
    visits = interactions(events, cid)
    assert len(visits) == 2 + int(done) * (1 if i else 2)
    same([e['state'] for e in selected(events, cid, 'story card')],
         ([] if i else [0]) + ([2] if done else []))
    moves = confirm(events, row, cid, PLAN[:1 + int(done)], len(phases))
    assert all(e['loss'] is (i == 0) for e in orders)
    assert [e['phase'] for e in selected(events, cid, 'story replay')] == phases
    storage = selected(events, cid, 'write')
    same([[e['operation'], e['npc']] for e in storage],
         ([] if i else [['deposit', 'clerk:85']] + ([['withdraw', 'clerk:87']] if done else [])))
    if not i:
        capacity(row, orders[0]['version'], failures[0]['version'])
        assert storage[0]['version'] == orders[0]['version']+1
        if done:
            assert failures[1]['version'] == storage[0]['version']
            assert orders[1]['version'] == storage[1]['version']+1 == storage[0]['version']+2
    assert row['receipts'] == max(e['version'] for e in orders + storage)
    return parcel(row, moves, storage, done)


def verify(events, saved, ledger, deaths, phase, *, cold):
    assert phase in ('enroute', 'final') and not deaths
    done = phase == 'final'
    phases = (['enroute'] if done else []) + ([phase] if cold else [])
    restarts(events, phases, 2)
    ids = [s['hero']['id'] for s in saved]
    assert set(ids) == set(ledger) and len(ids) == len(ledger) == 2
    layout.verify(events, ids[0], done)
    layout.directions(events, ids[0], done)
    checks.verify_money(events, ledger, [])
    same(checks.verify_contacts(events, ledger), {'deposit': 1, **({'withdraw': 1} if done else {})})
    parcels = [courier(events, ledger[cid], saved[i], i, done, phases) for i, cid in enumerate(ids)]
    assert parcels[0] != parcels[1]
    for i, cid in enumerate(ids):
        foreign = [e['sent'] for e in selected(events, cid, 'story probe') if e['case'] == 'other courier']
        own = [e['revision'] for e in selected(events, cid, 'story order')]
        assert len(own) == len(foreign) and all(x != y for x, y in zip(own, foreign))
        same(foreign, [e['revision'] for e in selected(events, ids[1-i], 'story order')])
    return dict(boxes=parcels, phases=phases, deliveries=2 if done else 0, kills=0,
                xp=[int(ledger[c]['experience']) for c in ids], receipts=[ledger[c]['receipts'] for c in ids])
