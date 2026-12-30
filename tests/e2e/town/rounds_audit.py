"""Rebuild the six-city circuit from static prices, public UI facts and immutable journal rows."""
from collections import Counter

from tests.e2e.town import checks


# These counts include appended rows. Their separate classification is mandatory.
SHOPS = {
    '057': {57: (66, 1), 33: (82, 32), 10: (64, 4), 80: (62, 0), 90: (44, 14),
            32: (123, 3), 9: (46, 2), 91: (18, 1), 77: (81, 0)},
    '111': {56: (18, 0), 66: (21, 11)},
    '067': {61: (18, 7), 82: (38, 0), 34: (32, 8), 14: (32, 16), 55: (24, 0)},
    '059': {58: (57, 19), 11: (40, 8), 29: (40, 20), 52: (30, 6)},
    '063': {13: (40, 0), 31: (40, 8), 54: (30, 0), 60: (14, 10)},
    '060': {12: (40, 16), 30: (40, 12), 53: (30, 0), 59: (14, 10)},
}
LOCAL = {9: 2, 10: 4, 32: 3}
CITIES = {i: z for z, merchants in SHOPS.items() for i in merchants}
MERCHANTS = tuple(CITIES)
# slot, kind, price, quantity. The repeated 4366 on the 059 shelf is deliberate.
BUY = {
    33: (31, 250, 250, 1), 90: (5, 4368, 35, 1), 32: (120, 806, 100, 1),
    9: (44, 434, 60, 1), 66: (1, 807, 100, 1), 61: (4, 4368, 35, 1),
    58: (41, 4366, 7, 12), 60: (4, 4366, 7, 1), 59: (4, 4366, 7, 1),
}
# Use a real slot even when the account cannot afford the least expensive line.
EXPENSIVE = {
    10: (60, 8368, 1250), 34: (9, 6179, 7250), 14: (8, 6185, 7250),
    11: (0, 191, 2500), 29: (0, 231, 1250), 52: (0, 271, 1875),
    31: (6, 244, 2000), 12: (2, 198, 5000), 30: (3, 246, 3250),
}
TUBES = {57: 62, 91: 13}
EMPTY = {80, 77, 56, 82, 55, 13, 54, 53}
WORK = {77, 80, 56, 55, 13, 54, 53}
MAKERS = {48: '057', 49: '059', 50: '067'}
SELL = {8345: 5, 8344: 5, 4366: 1}
# Sell 10 bound MP and 6 HP from starter supplies, then 12 from the 059 order.
RESALE = dict(zip(MERCHANTS, [8345]*10 + [8344]*6 + [4366]*12))
BOOKS = {
    17: ('057', 0, '2+85'), 16: ('057', -1, '194+213'), 25: ('111', -2, '29+208'),
    21: ('067', -3, '197+193'), 18: ('059', -4, '208+213'),
    20: ('063', -5, '69+137'), 19: ('060', -6, '219+113'),
}
HOME_ORDER = [(75, '111'), (3, '057'), (7, '067'), (2, '057'), (4, '059'), (6, '063'), (5, '060')]
CELLS = {'057': [91, 110], '111': [131, 112], '067': [137, 104], '059': [143, 140],
         '063': [105, 115], '060': [87, 127]}
HOMES = {z: dict(map=z, cell=cell, layer=254) for z, cell in CELLS.items()}
VAULTS = {'057': 84, '111': 89, '067': 88, '059': 85, '063': 87, '060': 86}
TRANSIT = [
    ('journey', 'guide:283', '057', '111', [131, 114]),
    ('travel', 'travel', '111', '057', [91, 110]),
    ('journey', 'guide:283', '057', '091', [135, 130]),
    ('journey', 'guide:282', '091', '067', [137, 104]),
]


def offer(i):
    if i in BUY:
        return 'paid', BUY[i]
    if i in TUBES:
        return 'tube', (TUBES[i], 5415, 25, 1)
    if i in EXPENSIVE:
        return 'insufficient', (*EXPENSIVE[i], 1)
    assert i in EMPTY
    return 'catalog', None


def outcome(i):
    decision, pick = offer(i)
    return dict(npc=f'merchant:{i}', city=CITIES[i], decision=decision, pick=list(pick) if pick else [])


def source_check(people, catalog):
    shop_ids = {n['id'] for n in people.values()
                if n['map'] in SHOPS and n['target'].startswith('merchant:')}
    assert len(shop_ids) == 28 and shop_ids == set(MERCHANTS)
    assert len(BUY)+len(EXPENSIVE)+len(TUBES)+len(EMPTY) == len(set(BUY)|set(EXPENSIVE)|set(TUBES)|EMPTY) == 28
    assert catalog['homes'] == HOMES
    for i, zone in HOME_ORDER:
        assert people[f'home:{i}']['map'] == zone
    for i, (zone, _, _) in BOOKS.items():
        assert people[f'mixer:{i}']['map'] == zone
    for i, zone in MAKERS.items():
        assert people[f'maker:{i}']['map'] == zone
    for zone, i in VAULTS.items():
        if i != 84:
            assert people[f'clerk:{i}']['map'] == zone
    for i in MERCHANTS:
        n = people[f'merchant:{i}']
        assert n['map'] == CITIES[i]
        assert n['branches'] == ['buy', 'sell'] + (['workshop'] if i in WORK else [])
        lines = n['lines']
        assert (len(lines), sum(l['price'] > 0 for l in lines)) == SHOPS[CITIES[i]][i]
        assert sum(bool(l.get('local')) for l in lines) == LOCAL.get(i, 0)
        decision, pick = offer(i)
        if not pick:
            assert not any(l['price'] for l in lines)
            continue
        slot, kind, cost, qty = pick
        assert (lines[slot]['slot'], lines[slot]['kind'], lines[slot]['price']) == (slot, kind, cost)
        assert qty <= catalog['market']['items'][str(kind)]['limit']
        if decision == 'insufficient':
            assert min(l['price'] for l in lines if l['price']) == cost > 1000
    for kind, gp in SELL.items():
        assert catalog['market']['items'][str(kind)]['sell'] == str(gp)


def market_row(row, order, i):
    """A single immutable cash and stack movement, including the instance prior and remainder."""
    ver, op = order['version'], order['operation']
    assert op in ('buy', 'sell') and order['npc'] == order['speaker'] == f'merchant:{i}'
    line, = order['lines']
    movement, = checks.changes(row['items'], ver)
    old, new = movement['prior'], movement['current_state']
    gp, = checks.changes(row['gp'], ver)
    assert gp['reason'] == op and gp['bank_delta'] == 0
    assert gp['balance_before'] == gp['bound_before'] and gp['balance_after'] == gp['bound_after']
    if op == 'buy':
        slot, kind, price, qty = BUY[i]
        assert line == dict(slot=slot, kind=kind, price=str(price), qty=qty)
        assert new['kind'] == kind and new['bound'] and new['place'] == 'bag'
        assert new['id'] == movement['item_id']
        if old:
            assert new == dict(old, qty=old['qty']+qty)
        else:
            assert new['qty'] == qty
        delta = -qty*price
    else:
        kind = RESALE[i]
        price = SELL[kind]
        assert old['kind'] == kind and old['bound'] and old['place'] == 'bag'
        assert old['id'] == movement['item_id'] and old['qty'] > 0
        assert line == dict(slot=old['slot'], id=old['id'], kind=kind, price=str(price), qty=1)
        assert new == (dict(old, qty=old['qty']-1) if old['qty'] > 1 else None)
        delta = price
    assert gp['delta'] == delta == gp['balance_after'] - gp['balance_before']
    assert order['total'] == abs(delta)
    return delta


def service_orders(events, row):
    """One active counter per actor. Never infer an authorization from price or position."""
    orders, ids, desk, highest = [], set(), None, 0
    receipts = dict(row['operations'])
    for e in events:
        if e['action'] not in ('desk', 'ended', 'write'):
            continue
        assert e['cid'] == row['id']
        if e['action'] == 'ended':
            assert e['seq'] > e['revision']
            desk = None
        elif e['action'] == 'desk':
            assert e['near'] and e['revision'] > highest
            highest, desk = e['revision'], e
        else:
            assert desk and e['speaker'] == desk['target'] and e['revision'] == highest
            op, v = e['operation'], e['version']
            branch = 'to:' + e['destination'] if op == 'journey' else checks.BRANCH[op]
            assert desk['branch'] == branch
            if 'npc' in e:
                assert e['speaker'] == ('storage' if e['npc'] == '84' else e['npc'])
            assert v not in ids and v > 0 and receipts[v] == e['result']
            ids.add(v)
            orders.append(e)
    return orders


def verify_shelves(events):
    grids = [e for e in events if e['action'] == 'grid']
    results = [e for e in events if e['action'] == 'counter outcome']
    assert len(grids) == len(results) == len(MERCHANTS) == 28
    for i, grid, result in zip(MERCHANTS, grids, results):
        count, paid = SHOPS[CITIES[i]][i]
        assert grid['npc'] == f'merchant:{i}'
        assert (grid['length'], grid['paid'], grid['local']) == (count, paid, LOCAL.get(i, 0))
        assert all(result[k] == value for k, value in outcome(i).items())
    assert (sum(e['length'] for e in grids), sum(e['paid'] for e in grids)) == (1184, 208)
    assert Counter(e['decision'] for e in results) == dict(paid=9, catalog=8, tube=2, insufficient=9)


def verify_transit(row, orders, events):
    homes = [e for e in orders if e['operation'] == 'set_home']
    assert [(e['speaker'], e['destination']) for e in homes] == [(f'home:{i}', z) for i, z in HOME_ORDER]
    uses = [e for e in events if e['action'] == 'consumed']
    assert [e['kind'] for e in uses] == [8593, 8593, 8593, 431, 8593, 8593, 8593, 8593]
    assert [e['prior'] for e in uses if e['kind'] == 8593] == list(range(99, 92, -1))
    assert len({e['item'] for e in uses if e['kind'] == 8593}) == 1
    returns = [e for e in events if e['action'] == 'home reached']
    assert len(returns) == len(homes) == 7
    for (i, z), found, op, use in zip(HOME_ORDER, returns, homes, [e for e in uses if e['kind'] == 8593]):
        assert found['by'] == i and found['where'] == HOMES[z] and found['home'] == HOMES[z]
        assert op['version']+1 == found['version'] == use['version']
    trips = [e for e in orders if e['operation'] in ('journey', 'travel')]
    assert len(row['adventure']) == len(trips) == len(TRANSIT)
    for record, e, (op, target, src, dst, cell) in zip(row['adventure'], trips, TRANSIT):
        assert e['speaker'] == target and e['version'] == record['version']
        assert e['operation'] == record['reason'] == op
        assert record['origin'] == src and record['destination'] == e['destination'] == dst
        assert [record['cell_x'], record['cell_y']] == cell
        assert int(record['xp']) == 0 and record['prior'] == record['current_state']
    assert (row['map'], row['cell'], row['entry_layer']) == ('060', CELLS['060'], 254)
    assert row['state']['home'] == '060'


def verify(events, ledger, start, book):
    row, = ledger.values()
    assert not row['kills'] and not row['picks'] and not row['pets']
    assert row['level'] == 1 and int(row['experience']) == 0
    assert row['state']['bound_gold'] == 414 and int(row['wallet']) == 414
    assert not row['state']['vault'] and not int(row['bank']) and not row['state'].get('bound_bank')
    checks.verify_money(events, ledger, [])
    verify_shelves(events)
    orders = service_orders(events, row)
    verify_transit(row, orders, events)
    counts = Counter(e['operation'] for e in orders)
    assert counts == dict(buy=9, sell=28, bank_in=5, bank_out=5, deposit=5, withdraw=5,
                          pet_read=7, set_home=7, journey=3, travel=1)
    versions = [e['version'] for e in events if e['action'] in ('write', 'consumed')]
    assert versions == list(range(start+1, row['receipts']+1))
    expected_deals = [(op, i) for i in MERCHANTS for op in (('buy', 'sell') if i in BUY else ('sell',))]
    trades = [e for e in orders if e['operation'] in ('buy', 'sell')]
    gross = Counter()
    for e, (op, i) in zip(trades, expected_deals):
        assert e['operation'] == op
        gross[op] += market_row(row, e, i)
    assert gross == dict(buy=-678, sell=92)
    moves = [e for e in orders if e['operation'] in ('deposit', 'withdraw', 'bank_in', 'bank_out')]
    expected_moves = []
    for i in VAULTS.values():
        target = '84' if i == 84 else f'clerk:{i}'
        if i != 84:
            expected_moves.extend([(target, 'withdraw'), (target, 'bank_out')])
        if i != 86:
            expected_moves.extend([(target, 'deposit'), (target, 'bank_in')])
    assert [(e['npc'], e['operation']) for e in moves] == expected_moves
    for e in moves:
        checks.verify_storage(row, e)
        if e['operation'] in ('deposit', 'withdraw'):
            assert (e['item'], e['kind'], e['amount']) == (book, 3316, 1)
        else:
            assert e['amount'] == 13
    for e in orders:
        if e['operation'] in ('pet_read', 'set_home', 'journey', 'travel'):
            assert not checks.changes(row['gp'], e['version']) and not checks.changes(row['items'], e['version'])
    read = [(e['speaker'], e['page']) for e in orders if e['operation'] == 'pet_read']
    assert read == [(f'mixer:{i}', v[1]) for i, v in BOOKS.items()]
    assert row['state']['recipe_dex'] == {v[2]: True for v in BOOKS.values()}
    workshops = [e['npc'] for e in events if e['action'] == 'workshop quote']
    assert Counter(workshops) == Counter([f'maker:{i}' for i in MAKERS] + [f'merchant:{i}' for i in WORK])
    return dict(operations=dict(counts), trade_gp=dict(gross), shops=28, slots=1184, quoted=208,
                archives=5, workshops=len(workshops), home_changes=7, wallet=414, receipts=row['receipts'])
