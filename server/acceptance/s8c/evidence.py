"""Check the durable allocation against three independent UI balances."""
def verify(death, kind, ids, before, after, eligible, group, rare=0):
    assert death['killer'] in eligible
    shares = death['shares']
    assert len(shares) == len(eligible)
    assert {str(s['character_id']) for s in shares} == eligible
    assert len({s['settled_at'] for s in shares}) == 1
    assert len({(s['base_xp'],s['base_gp'],s['team_version']) for s in shares}) == 1
    total = 0
    for row in shares:
        actor = str(row['character_id'])
        assert row['kill_id'] == death['id'] and row['species'] == kind
        assert row['team_id'] == group and row['mode'] == 'round'
        assert set(row['members']) == eligible and not row['forfeit_gp']
        i = ids.index(actor)
        dx, dg = [a-b for a,b in zip(after[i],before[i])]
        assert (dx,dg) == (row['hero_xp'],row['gp'])
        pets = row['pet_xp'] or {}
        pool = sum(pets.values())
        if pets:
            assert len(pets)==3 and pool==(dx+pool)//4
            assert max(pets.values()) - min(pets.values()) <= 1
        total += dx+pool
    assert total == shares[0]['base_xp'] * (150 if len(eligible)==2 else 100)//100
    assert sum(s['gp'] for s in shares)==shares[0]['base_gp']
    for i,cid in enumerate(ids):
        if cid not in eligible:
            assert before[i] == after[i]
    drops = death['drops']
    assert death['unclaimed']==0 and death['picks']==len(drops)
    assert len({d['id'] for d in drops}) == len(drops)
    for d in drops:
        assert d['owner'] in eligible and d['picked_by']==d['owner']
        assert d['picked_kill']==death['id'] and not d['on_ground']
        assert d['picked_at'] < d['expires'] and (d['picked_kind'],d['picked_qty'])==(d['kind'],d['qty'])
    if rare:
        item, = [d for d in drops if d['kind']==rare]
        assert item['qty']==1
        return item['owner']
