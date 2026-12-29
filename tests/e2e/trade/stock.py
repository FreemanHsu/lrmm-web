"""Account for wild supplies separately from the two exact trade offers."""
from collections import Counter

MEDICINES = {4367, 4375}


def wild_stacks(game, kills, *, auto):
    assert game['auto'] is auto and game['economy']['vault'] == []
    free = [v for v in game['bag'] if not v.get('bound')]
    if not auto:
        assert not free
    assert 2 <= kills <= 15
    # Fewer than 999 kills, no prior stock and no splitting. Each kind
    # can occupy only one stack, even after several successful pickups.
    assert len({x['kind'] for x in free}) == len(free)
    assert all(x['kind'] in MEDICINES and x['id'] and 0 < x['qty'] <= kills for x in free)
    return free


def deposited(before, after, item, request, receipt):
    g, h = before['game'], after['game']
    a, b = g['economy'], h['economy']
    assert request['action'] == 'deposit' and request['npc'] == '84'
    assert request['quote'] and request['contact_revision'] > 0
    assert request['target'] == item['id'] and request['amount'] == item['qty']
    assert item in g['bag'] and item['kind'] in MEDICINES and not item.get('bound')
    assert request['request_id'] == receipt['request_id']
    assert request['asset_version'] == g['version'] == receipt['version'] - 1 == h['version'] - 1
    assert before['player']['gold'] == after['player']['gold']
    for key in ('bank', 'bound_gold', 'bound_bank', 'gear', 'medicine_ready'):
        assert a[key] == b[key], key
    for key in ('auto', 'grants'):
        assert g[key] == h[key], key
    assert g['pets']['list'] == h['pets']['list']
    assert h['bag'] == [v for v in g['bag'] if v['id'] != item['id']]
    stored = {k: v for k, v in item.items() if k != 'name'}
    stored['slot'] = len(a['vault'])
    assert b['vault'] == a['vault'] + [stored]
    return dict(version=h['version'], item=stored, from_slot=item['slot'])


def verify_stock(ids, hunt, cores, ledger, deaths):
    """Join the credited wild drop, pickup, asset delta and observed deposit."""
    a, b, c = ids
    row = ledger[a]
    assert row['kills'] == hunt['kills'] and ledger[b]['kills'] == 2 and ledger[c]['kills'] == 0
    assert ledger[b]['picks'] == ledger[c]['picks'] == 0
    assert len(deaths) == len({d['id'] for d in deaths}) == hunt['kills'] + 2
    assert Counter((d['killer'], d['shares'][0]['species']) for d in deaths) == {
        (a, 85): hunt['kills'], (b, 149): 1, (b, 201): 1}
    pickups, drops = {}, set()
    for d in deaths:
        assert len(d['shares']) == 1 and d['shares'][0]['members'] == [d['killer']]
        assert d['picks'] == (len(d['drops']) if d['killer'] == a else 0)
        for x in d['drops']:
            assert x['id'] not in drops and x['owner'] == d['killer'] and x['zone'] == '003'
            drops.add(x['id'])
            if d['killer'] == b:
                assert x['picked_by'] is None
                continue
            assert x['picked_by'] == a and x['picked_kill'] == d['id'] and not x['on_ground']
            assert x['picked_at'] < x['expires'] and x['picked_qty'] == x['qty'] == 1
            assert x['picked_kind'] == x['kind'] and x['kind'] in MEDICINES | {100085}
            version = x['picked_version']
            assert version not in pickups
            pickups[version] = x['kind']
    moves = hunt['stored']
    assert row['state']['vault'] == [m['item'] for m in moves]
    assert ledger[b]['state']['vault'] == ledger[c]['state']['vault'] == []
    assert len(pickups) == row['picks'] == len(cores) + sum(m['item']['qty'] for m in moves)
    for move in moves:
        item = move['item']
        entries = [e for e in row['items'] if e['item_id'] == item['id']]
        assert len(entries) == item['qty'] + 1
        prior = None
        for n, entry in enumerate(entries[:-1], 1):
            assert pickups.pop(entry['version'], None) == item['kind']
            assert entry['prior'] == prior
            prior = dict(item, qty=n, slot=move['from_slot'], place='bag')
            assert entry['current_state'] == prior
        last = entries[-1]
        assert last['version'] == move['version'] and last['prior'] == prior
        assert last['current_state'] == dict(item, place='vault')
        assert not any(g['version'] == last['version'] for g in row['gp'])
    for core in cores:
        births = [e for e in row['pets'] if e['pet_id'] == core and e['prior'] is None]
        assert len(births) == 1 and births[0]['current_state']['kind'] == 85
        assert pickups.pop(births[0]['version'], None) == 100085
    assert not pickups
