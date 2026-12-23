"""Pure predicates for the two-seat Lv180 boss encounters."""
import re
from collections import Counter
from server.acceptance.v010.party6_check import BOSS, RATE, portion

PLAN={'healing':('full','expired','heal'),'range':('inside','outside','leave'),'travel':('offline','map')}


def separation(a,b):
    return max(abs(x-y) for x,y in zip(a,b,strict=True))


def eligibility(case,age,heal_age=None,distance=None):
    assert case in sum(PLAN.values(),())
    if case=='full':
        assert age is None
    elif case in ('expired','heal'):
        assert age>12
        if case=='heal':
            assert 0<heal_age<9
    else:
        assert 0<age<9
        if case in ('inside','outside'):
            assert distance==(16 if case=='inside' else 17)
    return case in ('heal','inside')


def treatment(case,old,new,msg):
    assert old['mp']==new['mp']+10 and old['cap']==new['cap']
    assert old['party']==new['party'] and old['party']
    assert old['cell']==old['peer_cell']==new['cell']==new['peer_cell']
    assert not old['target'] and not new['target']
    assert old['pets']==new['pets'] and len(old['pets'])==3
    assert all(hp==limit>0 for hp,limit in old['pets'].values())
    assert '生命合唱' in msg
    gain=int(re.search(r'自身 \+(\d+) HP',msg)[1])
    if case=='full':
        assert old['hp']==new['hp']==old['cap'] and gain==0
        assert 0<new['peer']<=old['peer']<old['peer_cap']
    else:
        assert case=='heal' and gain==min(20,old['cap']-old['hp'])>0
        assert new['hp']==old['hp']+gain
    return gain


def verify(death,ids,party,eligible,before,after,start,end,base):
    expected=sorted(ids if eligible else ids[:1])
    assert death['killer']==ids[0] and death['unclaimed']==0
    rows=death['shares']
    assert len(rows)==len(expected) and len({r['settled_at'] for r in rows})==1
    assert len({r['share_cursor'] for r in rows})==1
    shares={str(r['character_id']):r for r in rows}
    assert sorted(shares)==expected and shares[ids[0]]['version']==death['version']
    drops=Counter()
    assert len(death['drops'])==death['picks']==len({r['id'] for r in death['drops']})
    for item in death['drops']:
        owner=item['owner']
        assert owner in expected and item['picked_by']==owner and not item['on_ground']
        assert item['picked_kill']==death['id'] and item['zone']=='094'
        assert (item['kind'],item['qty'])==(item['picked_kind'],item['picked_qty'])
        assert shares[owner]['settled_at']<=item['picked_at']<item['expires']
        drops[owner,item['kind']]+=item['qty']
    assert sum(drops[i,6301] for i in ids)==1
    results=[]
    n=len(expected)
    for i,cid in enumerate(ids):
        a,b=before[cid],after[cid]
        for row,values in ((a,start[i]),(b,end[i])):
            assert (int(row['experience']),int(row['wallet']))==tuple(values)
        dx,dg=[y-x for x,y in zip(start[i],end[i])]
        assert b['kills']-a['kills']==int(i==0)
        assert b['picks']-a['picks']==sum(r['owner']==cid for r in death['drops'])
        for kind in (6301,8633):
            def count(row):
                return sum(v['qty'] for v in row['state']['bag'] if v['kind']==kind)
            assert count(b)-count(a)==drops[cid,kind]
        assert drops[cid,8633]==int(cid in expected)
        def pets(row):
            return {v['id']:v['xp'] for v in row['state']['pets'] if v['place']=='team'}
        p,q=pets(a),pets(b)
        assert len(p)==3 and p.keys()==q.keys()
        gained={k:q[k]-p[k] for k in p}
        if cid not in expected:
            assert not dx and not dg and p==q and a['gp']==b['gp']
        else:
            r=shares[cid]
            assert r['species']==BOSS and r['kill_id']==death['id']
            assert r['members']==expected and r['team_id']==party['id'] and r['mode']=='round'
            assert r['team_version']==party['version']
            assert r['base_gp']==154 and r['base_xp']==base and r['forfeit_gp']==r['forfeit_xp']==0
            pos=expected.index(cid)
            total=portion(base*RATE[n]//100,n,pos,r['share_cursor'])
            assert gained==r['pet_xp'] and sum(gained.values())==total//4
            assert dx==r['hero_xp']==total-total//4
            assert dg==r['gp']==portion(154,n,pos,r['share_cursor'])
            assert [g['delta'] for g in b['gp'] if g['version']==r['version']]==[dg]
        results.append(dict(hero=dx,gp=dg,pet=sum(gained.values()),eligible=cid in expected))
    return results
