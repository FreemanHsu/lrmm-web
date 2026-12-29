"""Offline assertions for the two fresh-player item routes (standard rates)."""
from collections import Counter, defaultdict


LOW = {4367: 8, 4375: 4}
HIGH = {4375: 4, 4368: 8, 4370: 5}
FRUIT = {358, 359, 360}
PERSONAL = FRUIT | {357}
# Published spawn count, level, base XP, *paid* GP, old slots, additional rolls.
# A different monster in the same field, or the same kind in a different field,
# cannot stand in for any of these samples.
SOURCES = {
    ('003', 5):   (30, 1, 1, 10, [(8344, 10), (376, 100)], LOW),
    ('003', 85):  (20, 3, 2, 14, [], LOW),
    ('017', 244): (25, 5, 5, 18, [(8344, 10)], {**LOW, 5910: 5}),
    ('006', 249): (25, 15, 45, 38, [(262, 2), (242, 1)], {**HIGH, 358: 20, 359: 20, 360: 20}),
    ('023', 125): (20, 9, 17, 26, [(8344, 10)], {**LOW, 8178: 3}),
    ('023', 197): (20, 11, 25, 30, [(357, 50), (5917, 20)], HIGH),
}


def check_sources(catalog):
    sites = defaultdict(list)
    for site in catalog['encounters']:
        key = site['Zone'], site['Kind']
        if key not in SOURCES:
            continue
        _, level, xp, gp, old, added = SOURCES[key]
        assert (site['Level'], site['XP'], site['GP']*2) == (level, xp, gp)
        rows = list(map(tuple, site['Drops'] or ()))
        assert rows[:len(old)] == old, (key, rows)
        assert rows[len(old):] == list(added.items()), (key, rows)
        sites[key].append(tuple(site['Cell']))
    for key, spec in SOURCES.items():
        assert len(set(sites[key])) == len(sites[key]) == spec[0], key
    return sites


def base_xp(zone, kind, lowest):
    _, level, base, *_ = SOURCES[zone, kind]
    xp = base * 2
    if zone == '017' and lowest <= 5:
        xp = min(xp, [0, 2, 12, 26, 55, 110][lowest])
    if zone == '003' and lowest == 1:
        xp = min(xp, 2)
    if lowest <= 3:
        return xp
    # These routes stay within the first band. Amber ball is the only
    # authored hunt among them. Its small base never reaches either cap.
    assert lowest <= 20
    percentage = 32 if lowest <= 9 else 50
    xp = (xp*percentage + 99)//100
    if lowest <= 9:
        xp = min(xp, 8)
    elif kind != 5:
        xp = min(xp, max(1, level*level//8)*2)
    penalty = max(10, 100 - 15*max(0, lowest-level-4))
    return (xp*penalty + 99)//100


def portion(total, roster, cursor, cid):
    n, extra = divmod(total, len(roster))
    return n + ((roster.index(cid)-cursor) % len(roster) < extra)


def verify_strikes(fight):
    """Both 023 observers start at one full target and have no companions deployed."""
    kind = fight['kind']
    assert fight['zone']=='023' and kind in (197,125)
    assert bool(fight['group']) == (kind==125)
    possible_hp = {197:{52,53,54,56,57,59,60,61,62,63,64},
                   125:{41,42,44,45,46,47,48}}
    initial,hits,orders = fight['initial'],fight['hits'],fight['orders']
    assert set(initial)==set(hits)==set(fight['changes']) and len(hits)==2
    assert len(set(initial.values()))==1
    hp = next(iter(initial.values()))
    assert hp in possible_hp[kind]
    assert set(orders) <= set(hits) and all(not d['pet'] for d in fight['changes'].values())
    total = 0
    for cid, series in hits.items():
        if not series:
            continue
        assert cid in orders
        previous = orders[cid]
        for ver, amount in series:
            assert type(ver) is int and ver>previous and type(amount) is int and amount>0
            total += amount
            previous = ver
    assert total==hp, ('incomplete hit sum',kind,total,hp)
    credited = {cid for cid,d in fight['changes'].items() if d['gp'] or d['xp']}
    positive = {cid for cid,rows in hits.items() if rows}
    assert credited == set(fight['eligible']) and credited <= positive
    if kind==197:
        assert len(credited)==1 and len(orders)==2
    else:
        assert credited==positive
        assert len(orders)==(1 if fight['n']==1 else 2)


def verify_shares(fight, death):
    """The killer, eligible owners, loot owner and final picker are separate."""
    shares = death['shares']
    ids = shares[0]['members']
    changes = fight['changes']
    eligible = {cid for cid, row in changes.items() if row['xp'] or row['gp']}
    assert 1 <= len(eligible) <= 2
    assert set(ids) == eligible == {str(s['character_id']) for s in shares}
    assert len(shares) == len(ids) == len(eligible) and death['killer'] in eligible
    assert len({s['settled_at'] for s in shares}) == 1
    zone, kind = fight['zone'], fight['kind']
    _, level, _, gold, *_ = SOURCES[zone, kind]
    base = base_xp(zone, kind, min(changes[i]['level'] for i in eligible))
    amount = base*3//2 if len(eligible) == 2 else base
    cursor = shares[0]['share_cursor']
    for share in shares:
        cid = str(share['character_id'])
        assert share['kill_id'] == death['id'] == fight['kill']
        assert share['species'] == kind and share['members'] == ids
        assert share['share_cursor'] == cursor
        assert (share['team_id'], share['team_version'], share['mode']) == (
            fight['group'], fight['revision'], fight['mode'])
        if not fight['group']:
            assert len(ids) == 1 and cursor == 0
        if cid == death['killer']:
            assert share['version'] == death['version']
        assert (share['base_xp'], share['base_gp']) == (base, gold)
        assert not share['forfeit_gp'] and not share['forfeit_xp']
        gross = portion(amount, ids, cursor, cid)
        paid = portion(gold, ids, cursor, cid)
        pet = changes[cid]['pet']
        pool = gross//4 if pet else 0
        training = max(pool, 2 + 3*level*(level-1)//4)
        assert share['pet_xp'] == ({pet: training} if pet else {})
        assert (share['hero_xp'], share['gp']) == (gross-pool, paid)
        assert (changes[cid]['xp'], changes[cid]['gp']) == (gross-pool, paid)
    return eligible


def item_at(row, version, uid):
    change, = [e for e in row['items'] if (e['version'], e['item_id']) == (version, uid)]
    return change['prior'], change['current_state']


def verify_pick(drop, event, ledger):
    pickup = drop['picked']
    cid, kind = str(pickup['picked_by']), drop['kind']
    when, version = pickup['picked_at'], pickup['version']
    assert not drop['ground'] and drop['expires']-120000 <= when < drop['expires']
    assert (cid, version, kind, event['kill'], event['drop']) == (
        event['cid'], event['version'], event['kind'], drop['kill_id'], drop['drop_id'])
    assert (pickup['drop_id'], pickup['kill_id'], pickup['kind'], pickup['qty']) == (
        drop['drop_id'], drop['kill_id'], kind, 1)
    if cid != str(drop['owner_id']):
        assert event['race'] and when >= drop['protected_until']
    uid = event['item']
    if kind > 100000:
        origin, = [r for r in ledger[cid]['pets'] if r['version'] == version and r['prior'] is None]
        pet = origin['current_state']
        assert origin['pet_id'] == pet['id'] == uid
        assert pet['petrified'] and pet['place'] == 'pocket' and pet['kind']+100000 == kind
        return
    before, after = item_at(ledger[cid], version, uid)
    assert after['place'] == 'bag' and after['id'] == uid and after['kind'] == kind
    assert after.get('bound', False) == (kind in PERSONAL or kind == 8178)
    if before:
        assert dict(before, qty=before['qty']+1) == after
    else:
        assert after['qty'] == 1
    if kind == 8178:
        assert before is None and after['expires_at'] == when + 86400000
    else:
        assert 'expires_at' not in after


def verify_drops(fight, death, ledger, picks, seen):
    zone, kind = fight['zone'], fight['kind']
    _, _, _, _, old, added = SOURCES[zone, kind]
    allowed = set(dict(old)) | set(added) | {100000+kind}
    eligible = set(death['shares'][0]['members'])
    tick = death['shares'][0]['settled_at']
    actual = {}
    units = set()
    for d in death['drops']:
        uid, owner, value = d['drop_id'], str(d['owner_id']), d['kind']
        assert d['zone'] == zone and d['kill_id'] == death['id'] == fight['kill']
        assert uid and uid not in seen and owner in eligible and d['qty'] == 1
        seen.add(uid)
        personal = value in PERSONAL or value > 100000
        key = (value, owner if personal else '')
        assert value in allowed and key not in units, (zone, kind, value)
        units.add(key)
        assert d['protected_until'] == tick + (120000 if personal else 30000)
        assert d['expires'] == tick + 120000
        actual[uid] = dict(owner=owner, kind=value, qty=d['qty'], cell=[d['x'], d['y']],
                           protected=d['protected_until'], expires=d['expires'])
        assert bool(d['picked']) == (uid in picks)
        if uid in picks:
            verify_pick(d, picks[uid], ledger)
        else:
            assert d['ground'] or d['expires'] <= death['read_at']
    assert death['picks'] == sum(bool(d['picked']) for d in death['drops'])
    assert death['unclaimed'] == sum(d['ground'] for d in death['drops'])
    assert actual == fight['ground'], (death['id'], actual, fight['ground'])
    if kind == 5:
        assert (376, '') in units
    return Counter(v['kind'] for v in actual.values())


def verify_consumed(ledger, event):
    row = ledger[event['cid']]
    before, after = item_at(row, event['version'], event['item'])
    assert before['place'] == 'bag' and before['kind'] == event['kind']
    assert before['qty'] == event['prior']
    assert after == (dict(before, qty=before['qty']-1) if before['qty'] > 1 else None)


def verify_rotations(fights, deaths):
    """s18b forms exactly one continuous party for #125 after leaving #197."""
    cursors, drops = Counter(), Counter()
    for kill, fight in fights.items():
        team = fight['group']
        if not team:
            continue
        assert (fight['zone'], fight['kind']) == ('023', 125)
        first = deaths[kill]['shares'][0]
        assert first['share_cursor'] == cursors[team]
        cursors[team] += 1
        ids = first['members']
        # All ordinary units here are consumables, never gear or rarity draws.
        # Ground ids are opaque. Reconstruct their order from the source slots.
        for kind in (8344, 4367, 4375, 8178):
            for row in fight['ground'].values():
                if row['kind'] == kind:
                    assert row['owner'] == ids[drops[team] % len(ids)]
                    drops[team] += 1


def verify_barter(events, ledger):
    orders = [e for e in events if e['action']=='barter']
    if not orders:
        assert not any(r.get('trades') for r in ledger.values())
        return
    order, = orders
    a,b = order['actors']
    va,vb = order['versions']
    split, minted = order['split']
    old, forward, back = order['old_stack'], order['forward'], order['back']
    assert set(ledger) == {a,b} and len({old,split,minted,forward,back}) == 5
    versions = {a:va,b:vb}
    expected = {(a,b,4368,split,minted), (a,b,4367,forward,forward), (b,a,4376,back,back)}
    for cid,peer,gp,other in [(a,b,3,1),(b,a,1,3)]:
        row = ledger[cid]
        side, = row['trades']
        version = versions[cid]
        assert (side['id'],side['version'],side['peer'],side['peer_version'],side['gp'],side['other']) == (
            order['receipt'],version,peer,versions[peer],gp,other)
        assert len(side['moves']) == 3
        moves = set()
        for m in side['moves']:
            assert m['trade_id']==side['id'] and m['qty']==1 and m['category']=='item'
            moves.add((str(m['sender']),str(m['recipient']),m['kind'],m['source_id'],m['destination_id']))
        assert moves == expected
        assert {r['item_id'] for r in row['items'] if r['version']==version} == {
            forward, back, split if cid==a else minted}
        assert not any(r['version']==version for r in row['pets'])
        assert [(r['version'],r['delta']) for r in row['gp'] if r['reason']=='trade'] == [(version,other-gp)]
    previous = [r['current_state'] for r in ledger[b]['items'] if r['item_id']==old and r['version']<vb][-1]
    assert previous['kind']==4368 and previous['qty']==1 and not previous.get('bound')
    for owner,peer,kind,src,dst in expected:
        before, after = item_at(ledger[owner],versions[owner],src)
        receipt, incoming = item_at(ledger[peer],versions[peer],dst)
        assert before['kind']==kind and before['id']==src and not before.get('bound')
        assert incoming == dict(before,id=dst,qty=1,slot=incoming['slot'])
        if src == split:
            assert before['qty']==2 and after==dict(before,qty=1) and receipt is None
        else:
            assert before['qty']==1 and after is None
            assert receipt == dict(before,transfer_from=owner,trade_id=order['receipt'])


def verify_run(events, deaths, ledger):
    def select(action):
        return [e for e in events if e['action'] == action]

    fights = {e['kill']: e for e in select('quarry')}
    picks = {e['drop']: e for e in select('claimed')}
    assert len(picks) == len(select('claimed')) == sum(r['picks'] for r in ledger.values())
    assert len(fights) == len(select('quarry')) == len(deaths) == len({d['id'] for d in deaths})
    assert len(fights) == sum(r['kills'] for r in ledger.values()) > 0
    assert Counter(d['killer'] for d in deaths) == Counter({k:v['kills'] for k,v in ledger.items()})
    assert Counter(p['cid'] for p in picks.values()) == Counter({k:v['picks'] for k,v in ledger.items()})
    received = Counter()
    charged, xp, seen = defaultdict(Counter), Counter(), set()
    shared = 0
    for death in deaths:
        fight = fights[death['id']]
        ids = verify_shares(fight, death)
        shared += len(ids) == 2
        received.update(verify_drops(fight, death, ledger, picks, seen))
        for share in death['shares']:
            cid = str(share['character_id'])
            xp[cid] += share['hero_xp']
            charged[cid][share['version']] += share['gp']
    verify_rotations(fights, {d['id']:d for d in deaths})
    verify_barter(events, ledger)
    assert set(picks) <= seen
    for e in select('charge'):
        assert e['cid'] in ledger and e['delta'] and e['version'] not in charged[e['cid']]
        charged[e['cid']][e['version']] = e['delta']
    for e in select('consumed'):
        verify_consumed(ledger, e)
    for cid, row in ledger.items():
        grant, = [v for v,k in row['rewards'] if k=='gold']
        assert grant not in charged[cid]
        charged[cid][grant] = 1000
        assert {k for _,k in row['rewards']} >= {'equipment','supplies','gold','expedition'}
        assert len(row['gp']) == len(charged[cid])
        assert {v['version']: v['delta'] for v in row['gp']} == dict(charged[cid])
        bound = {e['version']:e['bound_delta'] for e in select('charge') if e['cid'] == cid}
        bound[grant] = 1000
        for gp in row['gp']:
            assert gp['bound_after'] - gp['bound_before'] == bound.get(gp['version'], 0)
        assert int(row['wallet']) == sum(charged[cid].values())
        assert int(row['experience']) == xp[cid]
    return dict(kills=len(deaths), shared=shared, generated=dict(received), picks=len(picks),
                claimed=dict(Counter(e['kind'] for e in picks.values())),
                hunts={f'{z}/{k}':n for (z,k),n in Counter((e['zone'],e['kind']) for e in fights.values()).items()},
                wallets={i:r['wallet'] for i,r in ledger.items()})
