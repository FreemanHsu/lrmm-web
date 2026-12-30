"""Correlate every kill and item, core or GP change against the new hero's signed-in run."""
from collections import Counter
from math import ceil

from tests.e2e.core_story import rules
from tests.e2e.core_story.rules import same
from tests.e2e.town.checks import changes, verify_money


def active(events, action):
    return [e for e in events if e['action'] == action]


def audit_drop(row, entry, drop, fight, claim):
    k, key = drop['kind'], drop['drop_id']
    species = fight['kind']
    allowed = set(dict(rules.FIELDS[species][-1]))
    # Core rolls are independent of the material table, including the 015 sample.
    assert rules.CORE_ODDS[species][0] > 0
    allowed.add(100000 + species)
    assert k in allowed and drop['kill_id'] == fight['kill']
    assert drop['zone'] == fight['zone'] and drop['qty'] == 1 and str(drop['owner_id']) == row['id']
    private = k > 100000 or k in (180, 4418, 4436, 8624)
    assert drop['protected_until'] == entry['settled_at'] + (120000 if private else 30000)
    assert drop['expires'] == entry['settled_at'] + 120000
    same(fight['ground'][key], dict(owner=row['id'], kind=k, qty=1, cell=[drop['x'], drop['y']],
                                    protected=drop['protected_until'], expires=drop['expires']))
    pick = drop['picked']
    if k != rules.GOODS.get(species):
        assert not pick and not claim  # Never add a wild #29 to this pocket.
        return
    assert claim and pick and not drop['ground'] and claim['race'] is False
    assert entry['settled_at'] <= pick['picked_at'] < drop['expires']
    assert str(pick['picked_by']) == claim['cid'] == row['id']
    same([pick[a] for a in ('drop_id', 'kill_id', 'kind', 'qty', 'version')],
         [key, claim['kill'], claim['kind'], 1, claim['version']])
    assert claim['kill'] == fight['kill'] and claim['kind'] == k and claim['version'] > entry['version']
    v, item = claim['version'], claim['item']
    if k == 100061:
        assert not changes(row['items'], v)
        m, = changes(row['pets'], v)
        assert m['pet_id'] == item and m['prior'] is None
        core(m['current_state'], item, 61, 0, False)
    else:
        assert not changes(row['pets'], v)
        m, = changes(row['items'], v)
        old, new = m['prior'], m['current_state']
        assert new['id'] == m['item_id'] == item and new['kind'] == k and new['place'] == 'bag'
        assert new['bound'] is True and not new.get('expires_at')
        if old:
            assert k == 4418
            same(new, dict(old, qty=old['qty']+1))
        else:
            assert new['qty'] == 1


def track_core(misses, kind, drops):
    key = str(kind)
    if 100000 + kind in drops:
        misses.pop(key, None)
    else:
        count = misses.get(key, 0) + 1
        assert count < rules.CORE_ODDS[kind][1]
        misses[key] = count


def sample_visits(events):
    visits = active(events, 'story camp')
    fights = [e for e in active(events, 'story hunt') if e['kind'] == 497]
    assert 1 <= len(visits) == len(fights) <= rules.LIMIT[497]
    seen = set()
    previous = 0
    for n, (v, f) in enumerate(zip(visits, fights), 1):
        assert v['zone'] == f['zone'] == '015' and v['layer'] == 103 and v['kind'] == 497
        assert v['n'] == f['n'] == n and v['cid'] == f['cid']
        assert v['enemy'] == f['kill'] and f['kill'] not in seen
        seen.add(f['kill'])
        assert v['anchor'] == v['cell'] == list(rules.CAMP)
        assert len(v['roam']) == 2 and max(abs(a-b) for a,b in zip(v['roam'], rules.CAMP)) <= 8
        assert 0 <= v['wait_ms'] <= min(120000, round(1000*f['seconds'])+1)
        assert v['hp'] > 0 and previous <= v['version'] < f['order'] <= f['version']
        assert v['t'] <= f['t']
        previous = f['version']


def hunts(events, row, deaths):
    observed = active(events, 'story hunt')
    sample_visits(events)
    claims = active(events, 'claimed')
    picks = {e['drop']: e for e in claims}
    assert len(claims) == len(picks) == row['picks'] == 12
    counts = Counter(e['kind'] for e in claims)
    same(dict(counts), {4418: 10, 100061: 1, 4436: 1})
    assert [e['kind'] for e in claims] == [4418]*10 + [100061, 4436]
    by_id = {d['id']: d for d in deaths}
    assert len(observed) == len(deaths) == len(by_id) == len({e['kill'] for e in observed}) == row['kills']
    seen, totals, since = set(), Counter(), Counter()
    misses = {}
    for f in observed:
        zone, kind = f['zone'], f['kind']
        totals[kind] += 1
        assert f['n'] == totals[kind] and f['seconds'] > 0 and f['hp'] > 0
        if kind == 497:
            assert max(abs(a-b) for a,b in zip(f['approach'], rules.CAMP)) <= 8
        d = by_id[f['kill']]
        s, = d['shares']
        assert zone == rules.FIELDS[kind][0] and s['species'] == kind and s['kill_id'] == f['kill']
        assert s['version'] == d['version'] == f['version'] >= f['order']
        assert d['killer'] == f['cid'] == str(s['character_id']) == row['id']
        assert s['members'] == [row['id']] and not s['team_id'] and not s['team_version']
        assert not s['share_cursor'] and not s['forfeit_gp'] and not s['forfeit_xp'] and not s['pet_xp']
        assert s['gp'] == s['base_gp'] == f['gp'] == rules.FIELDS[kind][4]
        assert s['hero_xp'] == s['base_xp'] == f['xp'] == rules.gain(kind, f['level'])
        assert d['picks'] == sum(bool(t['picked']) for t in d['drops'])
        assert d['unclaimed'] == sum(t['ground'] for t in d['drops'])
        kinds = {t['kind'] for t in d['drops']}
        assert len(kinds) == len(d['drops']) == len(f['ground'])
        for drop in d['drops']:
            uid = drop['drop_id']
            assert uid and uid not in seen
            seen.add(uid)
            audit_drop(row, s, drop, f, picks.get(uid))
            if not drop['picked']:
                assert drop['ground'] or drop['expires'] <= d['read_at']
        obtained = rules.GOODS.get(kind) in kinds
        rules.ensure_limit(kind, totals[kind], since[kind], obtained)
        if obtained:
            since[kind] = totals[kind]
        track_core(misses, kind, kinds)
    same(row['state']['pity'] or {}, misses)
    assert picks.keys() <= seen and set(totals) == set(rules.FIELDS)
    assert all(since[k] == totals[k] for k in rules.GOODS)
    same([e['kind'] for e in observed], [k for k in rules.FIELDS for _ in range(totals[k])])
    practice, = active(events, 'story practice')
    n = ceil((rules.TARGET - practice['start']) / 200)
    assert n == totals[29] == practice['count']
    assert practice['goal'] == rules.TARGET and practice['end'] == practice['start'] + n*200
    assert practice['start'] == 9200 + sum(e['xp'] for e in observed if e['kind'] in (61, 101))
    return totals


def core(pet, uid, kind, slot, bound=True):
    assert pet['id'] == uid and pet['kind'] == kind and pet['slot'] == slot
    assert pet['place'] == 'pocket' and pet['petrified'] and pet['origin'] == '核心'
    assert pet.get('bound', False) is bound and not pet.get('protected') and not pet['gear'].get('id')


def goods(row, e):
    q, mode, version = e['number'], e['mode'], e['version']
    changeset = changes(row['items'], version)
    delta = rules.ITEMS.get((q, mode))
    if delta:
        assert len(changeset) == 1
        m, = changeset
        kind, diff = delta
        old, new = m['prior'], m['current_state']
        assert (old is None) == (diff > 0) and (new is None) == (diff < 0)
        item = old or new
        assert item['place'] == 'bag' and item['bound'] is True and not item.get('expires_at')
        assert item['id'] == e['item'] == m['item_id'] and item['qty'] == abs(diff) and item['kind'] == kind
    else:
        assert not changeset and e['item'] is None
    pets = changes(row['pets'], version)
    used, received = rules.required(q, mode), rules.awarded(q, mode)
    assert len(pets) == int(bool(used)) + int(bool(received))
    assert bool(e['spent']) == bool(used) and bool(e['received']) == bool(received)
    if used:
        m, = [x for x in pets if x['prior']]
        assert m['pet_id'] == e['spent'] and m['current_state'] is None and e['label'] == 'story-confirm'
        core(m['prior'], e['spent'], used, int(q == 109), q == 109)
    if received:
        m, = [x for x in pets if x['current_state']]
        assert m['prior'] is None and m['pet_id'] == e['received'] and e['kind'] in received
        assert e['received'] != e['spent']
        assert e['slot'] == (0 if q == 139 else 1)
        core(m['current_state'], e['received'], e['kind'], e['slot'])


def storyline(events, row, cold):
    orders = active(events, 'story order')
    same([(e['number'], e['mode']) for e in orders], rules.STEPS)
    assert [e['version'] for e in orders] == sorted(set(e['version'] for e in orders))
    records = [v for v in row['adventure'] if v['reason'].startswith('quest_')]
    same([v['version'] for v in records], [e['version'] for e in orders])
    journal = dict(row['operations'])
    grants = {key: True for key in ('equipment', 'supplies', 'expedition', 'gold')}
    qs, flags, xp = {}, {}, 0
    for event in events:
        if event['action'] == 'story hunt':
            assert rules.level(xp) == event['level']
            xp += event['xp']
            assert xp == event['total']
        elif event['action'] == 'story order':
            q, mode = event['number'], event['mode']
            if mode == 'finish':
                xp += rules.AWARDS[q]
            assert xp == event['xp']
    assert int(row['experience']) == xp and rules.level(xp) == 20
    for e, r in zip(orders, records):
        q, mode, ver = e['number'], e['mode'], e['version']
        person, zone, _, stand, _, _ = rules.desk(q, mode)
        assert e['speaker'] == f'story:{q}:{person}' and e['operation'] == 'quest_'+mode == r['reason']
        assert e['result'] and e['result'] == journal[ver] and e['replay'] and e['conflict']
        assert e['cell'] == stand == [r['cell_x'], r['cell_y']] and int(r['xp']) == e['xp']
        assert e['zone'] == zone == r['destination'] == r['origin']
        assert not changes(row['gp'], ver)
        same([r['prior']['quests'], r['prior']['flags']], [qs, flags])
        qs, flags, grants = rules.advance(qs, flags, grants, q, mode)
        same(r['current_state'], dict(r['prior'], quests=qs, flags=flags))
        same([x for v, x in row['rewards'] if v == ver], ['quest:'+str(q)] if mode == 'finish' else [])
        goods(row, e)
    state = row['state']
    same([qs, flags], [state['quests'], state['flags']])
    assert set(row['grants']) == set(grants)
    same([e['code'] for e in active(events, 'UI refused')], ['LEVEL_LOW'])
    same([e['code'] for e in active(events, 'refused') if e['operation'] == 'quest_finish'],
         ['QUEST_PET', 'CONFIRM_QUEST'] * 2)
    early, = active(events, 'story underlevel')
    assert early['number'] == 144 and early['version'] == orders[4]['version']
    calls = active(events, 'story replay')
    assert len(calls) == (len(orders) if cold else 0)
    for e, r in zip(orders, calls):
        assert r['phase'] == 'final'
        for key in ('number', 'version', 'result', 'operation', 'cid', 'conflict', 'replay'):
            same(e[key], r[key])
    confirmed = [e for e in active(events, 'one receipt') if e['operation'].startswith('quest_')]
    same([(e['operation'], e['version'], e['replay']) for e in confirmed],
         [(e['operation'], e['version'], True) for e in orders])
    return orders


def chain(events, row, orders):
    first, last = active(events, 'story core')
    t, = active(events, 'story trial')
    a, b = row['state']['pets']
    assert len({t['bat'], t['rabbit'], t['dragon'], t['trial']}) == 4
    assert all(e['mismatch'] and e['back'] for e in (first, last))
    assert first['number'] == 143 and first['pet'] == t['bat'] == orders[4]['spent']
    assert last['number'] == 109 and last['pet'] == t['dragon'] == orders[9]['received'] == orders[11]['spent']
    assert orders[7]['received'] == t['rabbit'] and orders[11]['received'] == t['trial']
    assert first['slot'] == 0 and last['slot'] == 1 and not first['bound'] and last['bound']
    assert orders[2]['item'] == orders[3]['item'] and t['species'] == orders[11]['kind']
    assert rules.RANDOM[t['species']] in orders[11]['result']
    assert t['hides'] == orders[7]['item'] and t['sample'] == orders[9]['item']
    for v in active(events, 'claimed'):
        assert v['item'] == {4418: t['hides'], 4436: t['sample'], 100061: t['bat']}[v['kind']]
        if v['kind'] == 4436:
            assert orders[5]['version'] < v['version'] < orders[6]['version'] < orders[8]['version']
        else:
            assert orders[3]['version'] < v['version'] < orders[4]['version']
    assert len(row['pets']) == 6
    pocket = {v['id']: v for v in (a, b)}
    core(pocket[t['rabbit']], t['rabbit'], 101, 0)
    core(pocket[t['trial']], t['trial'], t['species'], 1)
    return t['species']


def controls(events, row, orders):
    reviews = active(events, 'story review')
    same([(e['number'], e['mode']) for e in reviews],
         rules.STEPS[:5] + [(144, 'start')] + rules.STEPS[5:])
    visits = active(events, 'desk')
    for i, e in enumerate(reviews):
        q, mode = e['number'], e['mode']
        who, zone, foot, cell, pages, _ = rules.desk(q, mode)
        assert e['speaker'] == f'story:{q}:{who}' and e['cid'] == row['id']
        assert e['initial'] == ('quest:138' if who == 250 else e['speaker'])
        assert e['zone'] == zone and e['foot'] == foot and e['cell'] == cell
        n = pages[int(mode == 'finish')]
        assert e['pages'] == n and len(e['revisions']) == n+2
        assert e['revisions'] == sorted(set(e['revisions']))
        for branch, v in zip([f'page{j+1}' for j in range(n)] + [mode], e['revisions'][1:]):
            d, = [r for r in visits if r['revision'] == v]
            assert d['target'] == e['speaker'] and d['branch'] == branch and d['near'] and d['cell'] == cell
        if i != 5:
            order = orders[i - int(i > 5)]
            assert order['revision'] == e['revisions'][-1] and order['version'] == e['version'] + 1
    gates = active(events, 'story gate')
    same([(v['src'], v['dest']) for v in gates], rules.GATES)
    for v in gates:
        same(dict(map=v['dest'], cell=v['cell'], layer=v['layer']), rules.gate(v['src'], v['dest']))
    same([v['origin'] for v in active(events, 'return')], ['023', '015'])


def supplies(events, row):
    s = row['state']
    paid = active(events, 'charge')
    same([[v['delta'], v['bound_delta']] for v in paid],
         [[-10, -10], [-20, -20], [-30, -30], [-800, 0]])
    same([(v['version'], v['fee']) for v in active(events, 'story learn')],
         [(v['version'], -v['delta']) for v in paid[:3]])
    kit, = active(events, 'story provision')
    assert kit['version'] == paid[-1]['version'] and kit['qty'] == 40 and kit['fee'] == 800
    desk, = [e for e in active(events, 'desk') if e['revision'] == kit['revision']]
    assert desk['target'] == 'shop' and desk['branch'] == 'buy' and desk['near']
    stock, = changes(row['items'], kit['version'])
    item = stock['current_state']
    assert not stock['prior'] and item['id'] == kit['item'] and item['kind'] == 8344
    assert item['qty'] == 40 and not item.get('bound')
    used = Counter(e['kind'] for e in active(events, 'consumed'))
    assert used[8593] == 2 and set(used) <= {8593, 8344, 8345}
    expected = Counter({8344: 50, 8345: 10, 431: 1, 8115: 10, 8593: 99, 3316: 1, 4417: 1, 4435: 1})
    actual = Counter()
    for m in s['bag']:
        assert m.get('bound', False) is (m['id'] != kit['item'])
        actual[m['kind']] += m['qty']
    assert actual + used == expected and not s['vault'] and not s['auto'] and s['bound_gold'] == 940
    return {str(k): n for k, n in used.items()}


def verify(events, saved, ledger, deaths, phase, *, cold):
    assert phase == 'final'
    row, = ledger.values()
    hero, = saved
    assert hero['hero']['id'] == row['id'] and hero['version'] == row['receipts']
    assert row['level'] == 20 and row['cell'] == [95, 194] and row['map'] == '057' and row['entry_layer'] == 254
    assert row['stats']['dex'] == 27 and row['stats']['aim'] == 14 and row['stats']['luck'] == 5
    assert row['stats']['str'] + row['state']['points'] == 6 + 3*19 - 31
    assert row['state']['skills'] == {'focus': 3} and hero['skill_points'] == 37
    assert hero['skills'] == row['state']['skills'] and hero['quests'] == row['state']['quests']
    assert hero['flags'] == row['state']['flags'] and not row['state'].get('home')
    verify_money(events, ledger, deaths)
    orders = storyline(events, row, cold)
    controls(events, row, orders)
    totals = hunts(events, row, deaths)
    winner = chain(events, row, orders)
    used = supplies(events, row)
    income = sum(v*rules.FIELDS[k][4] for k, v in totals.items())
    assert int(row['wallet']) == 1000 + income - 860
    return dict(level=20, xp=int(row['experience']), gains=income, starter=1000, purchases=800,
                lessons=60, wallet=int(row['wallet']), used=used, kills={str(k):v for k,v in totals.items()},
                species=winner, reward=rules.RANDOM[winner], picks=row['picks'], quests=len(orders),
                replayed=len(active(events, 'story replay')), receipts=row['receipts'])
