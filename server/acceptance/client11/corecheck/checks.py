"""Independent expectations for standard rc6 amber encounters."""
from ..petchecks.checks import roster


def progress(g):
    return g['pets']['pity'].get('5',0)


def dex(g):
    rows=[v for v in g['pets']['dex']['pets'] if v['kind']==5]
    assert len(rows)<=1
    if rows:
        assert (rows[0]['core_rate'],rows[0]['core_pity'])==(40,25)
    return bool(rows)


def outcome(before,world):
    g=world['game']
    misses=progress(before)
    assert not g['auto'] and 0<=misses<25 and g['version']>before['version']
    assert dex(before)==dex(g)
    assert not (roster(g['pets']['list']).keys()-roster(before['pets']['list']).keys())
    drops=[v for v in world['drops'] if v['kind']==100005 and v['mine']]
    if not drops:
        assert progress(g)==misses+1<25
        return None
    drop,=drops
    assert '5' not in g['pets']['pity'] and drop['protected']==drop['expires']
    assert drop['qty']==1 and not drop['locked']
    return drop


def picked(before,after):
    a,b=(roster(g['pets']['list']) for g in (before,after))
    uid,=b.keys()-a.keys()
    assert b==dict(a,**{uid:b[uid]})
    assert after['version']==before['version']+1 and before['bag']==after['bag']
    assert before['pets']['pity']==after['pets']['pity'] and dex(after)
    assert len(after['pets']['dex']['pets'])==len(before['pets']['dex']['pets'])+int(not dex(before))
    taken={v['slot'] for v in a.values() if v['place']=='pocket'}
    assert taken!=set(range(20))
    row=b[uid]
    assert row['place']=='pocket' and row['slot']==min(set(range(20))-taken)
    assert row['kind']==5 and row['hp']==row['mp']==0 and not row.get('bound')
    return row


def reconcile(samples,rows,owner,team):
    assert len(samples)==len(rows) and len({r['kill'] for r in rows})==len(rows)
    misses=0
    for s,r in zip(samples,rows,strict=True):
        assert r['team']==team and r['members']==[owner] and r['species']==5
        assert s['attempt']==misses+1 and 1<=s['attempt']<=25
        misses=0 if s['drop'] else misses+1
        assert s['after']==misses<25 and r['drop']==s['drop']
        assert r['progress']==([s['attempt']-1,misses] if s['attempt']>1 or misses else None)
        if r['drop']:
            assert r['duration']==120000 and r['exclusive'] and r['zone']=='003'
        if s.get('egg'):
            assert r['picked']==owner and r['egg']==s['egg'] and r['request']==s['request']
        else:
            assert r['picked'] is None and r['egg'] is None


def sql(owner):
    assert owner.isascii() and owner.isdecimal()
    return f"""SELECT json_build_object('kill',k.kill_id,'team',k.team_id,'members',k.members,
        'species',k.species,'drop',d.drop_id,'zone',d.zone,'duration',d.expires-k.settled_at,
        'exclusive',d.expires=d.protected_until,'picked',p.picked_by::text,'egg',e.pet_id,
        'request',r.request_id,'progress',CASE WHEN l.version IS NOT NULL THEN json_build_array(
        COALESCE((l.pity_before->>'5')::int,0),COALESCE((l.pity_after->>'5')::int,0)) END)
        FROM kill_settlements k
        LEFT JOIN pet_progress_ledger l USING(character_id,version)
        LEFT JOIN settlement_drops d ON d.kill_id=k.kill_id AND d.owner_id=k.character_id AND d.kind=100005
        LEFT JOIN pickups p ON p.drop_id=d.drop_id
        LEFT JOIN pet_ledger e ON e.character_id=p.picked_by AND e.version=p.version AND e.prior IS NULL
        LEFT JOIN receipts r ON r.character_id=p.picked_by AND r.version=p.version AND r.kind='game'
        WHERE k.character_id={owner} ORDER BY k.version,k.ordinal"""
