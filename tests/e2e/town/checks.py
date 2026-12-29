"""Independent receipt checks for two new-account town routes, at standard rates."""
from collections import Counter

from tests.e2e.items.checks import verify_consumed, verify_pick


# Slot numbers are zero based. The #90 pink merchant also hosts the previous
# Web store ("57"), which must never be interchangeable with merchant:57.
GOODS = {
    '57': {66: (4368, 35)},
    '58': {5: (1330, 100)},
    'merchant:9': {44: (434, 60), 45: (1330, 100)},
    'merchant:10': {60: (8368, 1250)},
    'merchant:32': {120: (806, 100)},
    'merchant:33': {31: (250, 250)},
    'merchant:57': {62: (5415, 25)},
    'merchant:58': {5: (808, 100), 12: (4366, 7), 24: (5415, 25),
                    41: (4366, 7), 52: (5415, 25)},
    'merchant:59': {4: (4366, 7)},
    'merchant:60': {4: (4366, 7)},
    'merchant:61': {4: (4368, 35)},
    'merchant:68': {6: (4366, 7)},
    'merchant:90': {5: (4368, 35), 8: (8618, 450), 9: (8620, 650),
                    10: (4376, 50), 32: (806, 100), 35: (806, 100)},
    'merchant:91': {13: (5415, 25)},
}
SELL = {4376: 5, 5415: 4}
DEFAULT = dict(map='057', cell=[91, 110], layer=254)
SNOW = dict(map='111', cell=[131, 112], layer=254)
BRANCH = {
    'buy': 'buy', 'sell': 'sell', 'deposit': 'storage', 'withdraw': 'storage',
    'bank_in': 'storage', 'bank_out': 'storage', 'pet_vault': 'storage', 'pet_pocket': 'storage',
    'pet_revive': 'pet', 'pet_mix': 'pet', 'pet_read': 'pet', 'craft': 'workshop',
    'quest_start': 'quest', 'quest_finish': 'quest', 'travel': 'travel', 'set_home': 'home',
}


def price(npc, slot, kind):
    expected, cost = GOODS[npc][slot]
    assert kind == expected, (npc, slot, kind)
    return cost


def changes(rows, version):
    return [r for r in rows if r['version'] == version]


def verify_route(row, orders, phase):
    """Match each UI trip to exactly one move. A home change itself never moves."""
    assert phase in ('snow', 'route')
    route = [
        ('journey', '057', '111', [131, 114]), ('travel', '111', '057', [91, 110]),
        ('travel', '057', '091', [135, 130]), ('travel', '091', '238', [93, 99]),
    ]
    if phase == 'route':
        route.extend([('travel', '111', '057', [91, 110]), ('journey', '057', '091', [135, 130]),
                      ('journey', '091', '067', [137, 104])])
    trips = [e for e in orders if e['operation'] in ('journey', 'travel')]
    assert len(trips) == len(route) == len(row['adventure'])
    for e, record, (op, src, dst, cell) in zip(trips, row['adventure'], route):
        assert e['version'] == record['version']
        assert e['operation'] == record['reason'] == op
        assert record['origin'] == src and record['destination'] == e['destination'] == dst
        assert [record['cell_x'], record['cell_y']] == cell
        assert int(record['xp']) == 0 and record['prior'] == record['current_state']
        assert not changes(row['items'], e['version']) and not changes(row['pets'], e['version'])
        charges = changes(row['gp'], e['version'])
        assert [c['delta'] for c in charges] == ([-40] if op == 'travel' and src == '057' else [])


def line_delta(rows, version):
    """Net quantities by location, kind and binding. Retain instance checks separately."""
    delta = Counter()
    for r in changes(rows, version):
        for field, sign in (('prior', -1), ('current_state', 1)):
            value = r[field]
            if value:
                assert r['item_id'] == value['id'] and value['qty'] > 0
                delta[value['place'], value['kind'], value.get('bound', False)] += sign * value['qty']
    return {k: v for k, v in delta.items() if v}


def verify_market(row, order):
    ver, npc = order['version'], order['npc']
    payment, = changes(row['gp'], ver)
    purchase = order['operation'] == 'buy'
    assert purchase or order['operation'] == 'sell'
    assert payment['reason'] == order['operation'] and not payment['bank_delta']
    expected, slots, total, bound = Counter(), set(), 0, 0
    lines = order['lines']
    assert lines and len(lines) <= 80
    free = payment['balance_before'] - payment['bound_before']
    uses_bound = purchase and order['total'] > free
    for line in lines:
        slot, kind, qty = line['slot'], line['kind'], line['qty']
        assert slot not in slots and type(qty) is int and 0 < qty <= 999
        slots.add(slot)
        if purchase:
            cost = price(npc, slot, kind)
            assert kind != 5415 or not uses_bound
            expected['bag', kind, uses_bound] += qty
        else:
            assert npc.startswith('merchant:') and npc not in ('merchant:62', 'merchant:68')
            cost = SELL[kind]
            item, = [i for i in changes(row['items'], ver) if i['item_id'] == line['id']]
            before = item['prior']
            assert (before['slot'], before['kind']) == (slot, kind)
            assert before['place'] == 'bag' and before['qty'] >= qty
            remaining = before['qty'] - qty
            assert item['current_state'] == (dict(before, qty=remaining) if remaining else None)
            was_bound = before.get('bound', False)
            expected['bag', kind, was_bound] -= qty
            bound += qty * cost if was_bound else 0
        assert line['price'] == str(cost)
        total += qty * cost
    assert total == order['total'] and total <= 4294967295
    if uses_bound:
        bound = -min(total, payment['bound_before'])
    assert payment['delta'] == (-total if purchase else total)
    assert payment['bound_after'] - payment['bound_before'] == bound
    assert line_delta(row['items'], ver) == dict(expected)
    assert not changes(row['pets'], ver)


def verify_storage(row, e):
    ver, op = e['version'], e['operation']
    amount = e['amount']
    assert amount > 0 and not changes(row['pets'], ver)
    if op in ('bank_in', 'bank_out'):
        flow = amount if op == 'bank_out' else -amount
        gp, = changes(row['gp'], ver)
        assert gp['reason'] == op and (gp['delta'], gp['bank_delta']) == (flow, -flow)
        assert gp['bound_after'] - gp['bound_before'] == flow
        assert gp['bound_bank_after'] - gp['bound_bank_before'] == -flow
        assert not changes(row['items'], ver)
        return
    assert op in ('deposit', 'withdraw') and not changes(row['gp'], ver)
    src, dest = ('bag', 'vault') if op == 'deposit' else ('vault', 'bag')
    # Only whole stacks to an empty destination of this kind on these routes.
    move, = changes(row['items'], ver)
    old, new = move['prior'], move['current_state']
    assert move['item_id'] == old['id'] == e['item']
    assert old['place'] == src and old['qty'] == amount and old['kind'] == e['kind']
    assert new == dict(old, place=dest, slot=e['slot'])


def verify_contacts(events, ledger):
    """Join each observed write to its own near contact. Never use a peer's revision."""
    current = {}
    seen = set()
    counts = Counter()
    for e in events:
        if e['action'] not in ('desk', 'write', 'ended'):
            continue
        cid = e['cid']
        assert cid in ledger
        if e['action'] == 'ended':
            current.pop(cid, None)
            continue
        if e['action'] == 'desk':
            assert e['revision'] > 0 and e['target'] and e['branch']
            current[cid] = e
            continue
        op, v = e['operation'], e['version']
        assert (cid, v) not in seen and v > 0
        seen.add((cid, v))
        desk = current[cid]
        assert desk['near'] and desk['revision'] == e['revision']
        branch = 'to:' + e['destination'] if op == 'journey' else BRANCH[op]
        assert desk['branch'] == branch and desk['target'] == e['speaker']
        if 'npc' in e:
            target = {'57': 'shop', '58': 'shop', '84': 'storage'}.get(e['npc'], e['npc'])
            assert target == e['speaker']
        row = ledger[cid]
        assert dict(row['operations'])[v] == e['result']
        if op in ('buy', 'sell'):
            verify_market(row, e)
        elif op in ('deposit', 'withdraw', 'bank_in', 'bank_out'):
            verify_storage(row, e)
        elif op in ('pet_vault', 'pet_pocket'):
            move, = changes(row['pets'], v)
            dest = 'vault' if op == 'pet_vault' else 'pocket'
            assert move['pet_id'] == e['item'] and move['prior']['place'] != dest
            assert move['current_state'] == dict(move['prior'], place=dest, slot=0)
            assert not changes(row['items'], v) and not changes(row['gp'], v)
        counts[op] += 1
    return dict(counts)


def verify_fights(events, ledger, deaths, a, b):
    fights = [e for e in events if e['action'] == 'hunt']
    picks = [e for e in events if e['action'] == 'claimed']
    by_enemy = {e['kill']: e for e in fights}
    by_drop = {e['drop']: e for e in picks}
    assert len(fights) == len(by_enemy) == len(deaths) == len({d['id'] for d in deaths})
    assert len(picks) == len(by_drop) == 5
    assert Counter(e['kind'] for e in picks) == {100002: 1, 100085: 1, 376: 3}
    assert Counter(e['cid'] for e in picks) == {k: r['picks'] for k, r in ledger.items()}
    assert Counter(e['cid'] for e in fights) == {k: r['kills'] for k, r in ledger.items()}
    observed = Counter(e['kind'] for e in fights)
    assert 1 <= observed[2] <= 15 and 1 <= observed[85] <= 15 and observed[5] == 20
    assert [e['kind'] for e in fights] == [2]*observed[2] + [85]*observed[85] + [5]*20
    xp, seen = Counter(), set()
    for death in deaths:
        f = by_enemy[death['id']]
        cid, kind = f['cid'], f['kind']
        assert cid == (b if kind == 5 else a)
        s, = death['shares']
        assert death['killer'] == cid == str(s['character_id'])
        assert s['members'] == [cid] and s['species'] == kind and s['kill_id'] == f['kill']
        assert death['version'] == s['version'] == f['version'] >= f['order']
        assert not s['forfeit_gp'] and not s['forfeit_xp'] and not s['pet_xp']
        assert not s['team_id'] and not s['team_version'] and not s['share_cursor']
        assert s['gp'] == s['base_gp'] == (14 if kind == 85 else 10)
        assert s['hero_xp'] == s['base_xp'] == f['xp'] > 0
        xp[cid] += f['xp']
        gp, = changes(ledger[cid]['gp'], f['version'])
        assert gp['delta'] == s['gp'] and gp['bound_before'] == gp['bound_after']
        drops = death['drops']
        assert len(drops) == len({d['kind'] for d in drops}) == len(f['ground'])
        assert death['picks'] == sum(bool(d['picked']) for d in drops)
        assert death['unclaimed'] == sum(d['ground'] for d in drops)
        allowed = {4367, 4375, 100000 + kind}
        if kind == 5:
            allowed.update((376, 8344))
            assert any(d['kind'] == 376 for d in drops)
        for d in drops:
            uid, value, tick = d['drop_id'], d['kind'], s['settled_at']
            assert uid and uid not in seen and d['kill_id'] == death['id']
            seen.add(uid)
            assert d['zone'] == '003' and str(d['owner_id']) == cid and value in allowed
            assert d['qty'] == 1 and d['expires'] == tick + 120000
            assert d['protected_until'] == tick + (120000 if value > 100000 else 30000)
            assert f['ground'][uid] == dict(owner=cid, kind=value, qty=1, cell=[d['x'], d['y']],
                                           protected=d['protected_until'], expires=d['expires'])
            assert bool(d['picked']) == (uid in by_drop)
            if uid in by_drop:
                assert by_drop[uid]['cid'] == cid
                verify_pick(d, by_drop[uid], ledger)
            else:
                assert d['ground'] or d['expires'] <= death['read_at']
    assert set(by_drop) <= seen
    assert int(ledger[a]['experience']) == xp[a]
    assert int(ledger[b]['experience']) == xp[b] + 12
    return dict(observed)


def verify_writes(row, orders):
    """The new recipe uses free GP and no book. No attempt may bind either parent."""
    revivals = [e for e in orders if e['operation'] == 'pet_revive']
    attempts = [e for e in orders if e['operation'] == 'pet_mix']
    assert len(revivals) == 2 and 1 <= len(attempts) <= 3
    assert {e['speaker'] for e in revivals} == {'mixer:16', 'mixer:17'}
    parents = [e['item'] for e in revivals]
    for kind, e in zip((2, 85), revivals):
        v = e['version']
        awake, = changes(row['pets'], v)
        assert awake['prior']['kind'] == kind and awake['prior']['petrified']
        assert awake['pet_id'] == awake['current_state']['id'] == e['item']
        assert not awake['current_state'].get('petrified') and awake['current_state']['hp'] > 0
        assert not awake['current_state'].get('bound') and not changes(row['items'], v)
        charge, = changes(row['gp'], v)
        assert charge['delta'] == -30 and charge['bound_before'] == charge['bound_after']
    assert len(row['techniques']) == len(attempts)
    for n, e in enumerate(attempts, 1):
        v, success = e['version'], n == len(attempts)
        assert e['turn'] == n and e['parents'] == parents and e['success'] is success
        assert ('合成成功' if success else '合成失败') in e['result'] and '消耗合成之书' not in e['result']
        assert (e['rate'] == 10000) == (n == 3) and (n != 1 or e['rate'] == 4000)
        fee, = changes(row['gp'], v)
        assert fee['delta'] == (-100 if n == 1 else -25)
        assert fee['bound_after'] == fee['bound_before'] and not changes(row['items'], v)
        step = row['techniques'][n-1]
        assert step['version'] == v and sum(step['after'].values()) == n + int(success)
        pets = changes(row['pets'], v)
        if not success:
            assert not pets
            continue
        assert len(pets) == 3
        assert {p['pet_id'] for p in pets if not p['current_state']} == set(parents)
        gained, = [p['current_state'] for p in pets if not p['prior']]
        assert gained['id'] == e['product'] and gained['kind'] == 53
        assert not gained.get('bound') and gained['place'] == 'pocket'


def verify_shoes(row, orders):
    craft, = [e for e in orders if e['operation'] == 'craft']
    finish, = [e for e in orders if e['operation'] == 'quest_finish']
    assert craft['speaker'] == 'maker:48' and finish['speaker'] == 'quest:401'
    assert line_delta(row['items'], craft['version']) == {
        ('bag', 376, False): -2, ('bag', 250, False): 1,
    }
    fee, = changes(row['gp'], craft['version'])
    assert fee['delta'] == -51 and fee['bound_before'] == fee['bound_after']
    assert line_delta(row['items'], finish['version']) == {('bag', 376, False): -1}
    reward, = [r for r in row['rewards'] if r[1] == 'quest:401']
    assert reward[0] == finish['version'] and row['state']['quests']['401'] == 2
    shoes = [i for i in row['state']['bag'] if i['kind'] == 250]
    assert len(shoes) == len({i['id'] for i in shoes}) == 2
    assert {i.get('bound', False) for i in shoes} == {True, False}


def verify_money(events, ledger, deaths):
    """Account for the entire GP history, including the opening and each kill."""
    for cid, row in ledger.items():
        assert not row.get('trades') and not row.get('opening')
        rewards = [r for _, r in row['rewards']]
        assert {'equipment', 'supplies', 'gold', 'expedition'} <= set(rewards)
        first, = [v for v, k in row['rewards'] if k == 'gold']
        expected = {first: (1000, 1000)}
        for d in deaths:
            s, = d['shares']
            if str(s['character_id']) == cid:
                assert s['version'] not in expected
                expected[s['version']] = (s['gp'], 0)
        gp = {g['version']: g for g in row['gp']}
        for e in events:
            if e.get('cid') != cid:
                continue
            if e['action'] == 'consumed':
                verify_consumed(ledger, e)
            if e['action'] != 'charge':
                continue
            v = e['version']
            assert v not in expected and e['delta']
            expected[v] = (e['delta'], e['bound_delta'])
            assert (gp[v]['balance_after'], gp[v]['bound_after']) == (e['wallet'], e['bound'])
        assert len(gp) == len(row['gp']) == len(expected)
        assert expected == {v: (g['delta'], g['bound_after']-g['bound_before']) for v, g in gp.items()}
        assert int(row['wallet']) == sum(delta for delta, _ in expected.values())


def verify_revival(fee, row, observed):
    assert fee['version'] == observed['version']
    assert observed['origin'] == '238' and observed['arrival'] == SNOW
    assert observed['kind'] == 384 and not row['kills']
    before, after = fee['wallet_before'], fee['wallet_after']
    assert before == observed['before'] and after == observed['after']
    assert fee['fee'] == before - after == min(30, before//2) == 30
    changes_gp = [g for g in row['gp'] if g['reason'] == 'revival']
    gp, = changes_gp
    assert gp['version'] == fee['version']
    assert (gp['balance_before'], gp['balance_after']) == (before, after)
    assert gp['bound_after'] == after and gp['bound_before'] == before
    assert not changes(row['items'], fee['version']) and not changes(row['pets'], fee['version'])
    assert '复活' in dict(row['operations'])[fee['version']]
