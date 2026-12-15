"""Pure settlement checks for Lv180 Chrome fixtures. No browser or database."""
from collections import Counter
import re

PLAN = ((1, 1), (2, 2), (3, 3), (6, 6), (6, 2))
RATE = (0, 100, 150, 195, 240, 275, 300)
BOSS = 1911
HP = (100 + 24 * 180) * 8


def portion(pool, n, index, cursor):
    return pool // n + int((index - cursor) % n < pool % n)


def verify(death, ids, active, team, before, after, opening, closing, base_xp, elapsed, offsets):
    """All actor IDs and individual pet IDs stay in memory. Publish seat numbers only."""
    n = len(ids)
    assert (n, active) in PLAN and len(set(ids)) == n
    assert set(before) == set(after) == set(ids)
    assert len(opening) == len(closing) == len(offsets) == n
    assert elapsed > 0 and offsets[0] == 0
    assert all(0 <= x < elapsed for x in offsets[:active]) and offsets[active:] == [None]*(n-active)
    assert (n > 1) == bool(team['id'])
    assert team['mode'] == 'round'
    expected = sorted(ids[:active])
    assert death['killer'] in expected
    rows = death['shares']
    assert len(rows) == active and len({r['settled_at'] for r in rows}) == 1
    assert len({r['share_cursor'] for r in rows}) == 1
    by_id = {str(r['character_id']): r for r in rows}
    assert sorted(by_id) == expected
    assert by_id[death['killer']]['version'] == death['version']
    pool = base_xp * RATE[active] // 100
    # Lv180 boss, ceil(51 x 150%) x standard GP rate 2.
    gp = 154
    drops = death['drops']
    assert len(drops) == len({d['id'] for d in drops}) == death['picks']
    assert death['unclaimed'] == 0
    pickup = Counter()
    kinds = Counter()
    for d in drops:
        owner = d['owner']
        assert owner in expected and owner == d['picked_by']
        assert d['zone'] == '094' and d['picked_kill'] == death['id'] and not d['on_ground']
        assert (d['picked_kind'], d['picked_qty']) == (d['kind'], d['qty'])
        assert by_id[owner]['settled_at'] <= d['picked_at'] < d['expires']
        assert by_id[owner]['version'] <= d['picked_version'] <= after[owner]['receipts']
        pickup[owner] += 1
        kinds[owner,d['kind']] += d['qty']
    assert sum(kinds[i,6301] for i in ids) == 1
    seats = []
    damage = []
    for k, cid in enumerate(ids):
        a,b = before[cid], after[cid]
        assert a['level'] == b['level'] == 180 and a['map'] == b['map'] == '094'
        assert tuple(opening[k]) == (int(a['experience']),int(a['wallet']))
        assert tuple(closing[k]) == (int(b['experience']),int(b['wallet']))
        dx, dg = [y-x for x,y in zip(opening[k], closing[k])]
        assert b['kills'] - a['kills'] == int(death['killer']==cid)
        assert b['picks'] - a['picks'] == pickup[cid]
        pet_total = 0
        # arena.describe logs raw damage before the last hit is capped to HP.
        hits = [int(value) for version,text in b['operations'] if a['receipts']<version
                for value in re.findall(r'沙耶少女(?:受到暴击)? -([1-9][0-9]*)',text)]
        assert bool(hits) == (k<active)
        damage.extend(hits)
        assert a['state']['bound_gold']==b['state']['bound_gold']
        for kind in (6301,8633):
            def qty(row):
                return sum(it['qty'] for it in row['state']['bag'] if it['kind']==kind)
            assert qty(b)-qty(a)==kinds[cid,kind]
        if k >= active:
            assert (dx,dg,pickup[cid]) == (0,0,0)
            for key in ('state','gp','items','pets','adventure','operations','rewards','pet_progress'):
                assert a[key] == b[key], key
        else:
            r = by_id[cid]
            assert r['species'] == BOSS and r['kill_id'] == death['id']
            assert r['team_id'] == team['id'] and r['team_version'] == team['version']
            assert r['members'] == expected and r['mode'] == 'round'
            assert r['base_xp'] == base_xp and r['base_gp'] == gp
            assert r['forfeit_xp'] == r['forfeit_gp'] == 0
            assert a['receipts'] < r['version'] <= b['receipts']
            assert [g['delta'] for g in b['gp'] if g['version']==r['version']] == [dg]
            i = expected.index(cid)
            share = portion(pool,active,i,r['share_cursor'])
            pet_total = share // 4
            assert dx == r['hero_xp'] == share - pet_total
            assert dg == r['gp'] == portion(gp,active,i,r['share_cursor'])
            assert kinds[cid,8633] == 1
            pets = sorted((p for p in a['state']['pets'] if p['place']=='team'),key=lambda p:p['slot'])
            assert [p['slot'] for p in pets] == [0,1,2]
            end = {p['id']:p for p in b['state']['pets'] if p['place']=='team'}
            assert set(end) == set(r['pet_xp']) == {p['id'] for p in pets}
            assert r['pet_cursor'] == a['state'].get('pet_cursor',0)
            for j,p in enumerate(pets):
                q = end[p['id']]
                assert p['level'] == q['level'] == 180 and min(p['hp'],q['hp']) > 0
                assert q['xp'] - p['xp'] == r['pet_xp'][p['id']] == portion(pet_total,3,j,r['pet_cursor'])
        seats.append(dict(seat=k+1, attacked=k<active, eligible=cid in by_id,
                          observed_s=round(elapsed,4), attack_offset_s=offsets[k],
                          attack_to_death_s=round(elapsed-offsets[k],4) if k<active else None,
                          effective_hits=len(hits),raw_hit_damage=sum(hits),
                          hero_xp=dx,pet_xp=pet_total,total_xp=dx+pet_total,gp=dg,
                          pickups=pickup[cid],crystals=kinds[cid,8633],gloves=kinds[cid,6301]))
    assert HP <= sum(damage) < HP + max(damage)
    totals = {k:sum(s[k] for s in seats) for k in ('hero_xp','pet_xp','total_xp','gp','pickups')}
    assert totals['total_xp'] == pool and totals['gp'] == gp
    return dict(contexts=n,party_members=n if n>1 else 0,attackers=active,eligible=len(rows),
                observed_s=round(elapsed,4),multiplier_percent=RATE[active],base_xp=base_xp,
                base_gp=gp,share_cursor=rows[0]['share_cursor'],totals=totals,seats=seats,
                per_active_per_second={k:round(totals[k]/active/elapsed,4)
                                       for k in ('hero_xp','pet_xp','total_xp','gp')})
