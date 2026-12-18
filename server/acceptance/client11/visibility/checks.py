"""Pure visibility, combat and inventory predicates."""
import re


def group_name(value):
    if not re.fullmatch(r'visibility(?:[1-9][0-9]*)?',value):
        raise ValueError('expected visibility or visibilityN')
    return value


def pair(cell,monsters):
    choices=[]
    for m in monsters:
        d=max(abs(a-b) for a,b in zip(cell,m['cell']))
        if d<=5 and m['hp']>0 and m['state'] not in ('dead','return'):
            choices.append((d,m['hp'],m['id']))
    if len(choices)<2 or max(choices)[0]<3:
        return None
    a=max(choices)
    choices.remove(a)
    b=min(choices)
    assert a[2]!=b[2]
    return a[2],b[2]


def frame(s,cid,ids):
    w=s['world']
    own=w['player']['id']==cid
    actor=w['player'] if own else (w['entities'] or {}).get(cid)
    if actor is None or w['map']!='003':
        return None
    if not own:
        assert not {'gold','stats','game','skills','bag','mp','experience','receipts'} & actor.keys()
    pets=w['pets'] if own else actor['pets']
    return dict(target=w['game']['target'] if own else actor['target_id'],
                pet={r['id']:r['target'] for r in pets or []},
                hp=actor['stats']['hp'] if own else actor['hp'],cell=actor['cell'],
                mobs={m['id']:[m['hp'],m['state'],m['cell']] for m in w['monsters'] or [] if m['id'] in ids})


def check_pair(a,b,pet,target,ids):
    assert a and b and a['cell']==b['cell']
    for row in (a,b):
        assert row['target']==target and row['pet']=={pet:target}
        assert set(row['mobs'])==set(ids)
        assert all(hp>0 for hp,_,_ in row['mobs'].values())
    assert a['hp']==b['hp']
    assert all(a['mobs'][k][0]==b['mobs'][k][0] for k in ids)


def transition(events):
    assert [r[0] for r in events]==['hidden','visible']
    assert all(r[1] is True and r[2] is False for r in events)
    assert events[1][3]-events[0][3]>=500


def stock(s):
    w=s['world']
    g=w['game']
    return dict(v=g['version'],mp=w['player']['stats']['mp'],cap=g['max_mp'],
                pets=g['pets']['list'],stock={r['id']:r['qty'] for r in g['bag'] if r['kind']==8345})


def potion(before,after,body,result,uid):
    assert body['action']=='use' and body['target']==uid
    assert not any(body.get(k) for k in ('mode','other','key'))
    assert result['request_id']==body['request_id']
    assert body['asset_version']==before['v']==after['v']-1==result['version']-1
    assert before['pets']==after['pets']
    assert before['mp']+6==after['mp']==before['cap']==after['cap']
    assert result['result']=='恢复 6 MP'
    assert before['stock']=={uid:10} and after['stock']=={uid:9}


def commands(rows,ids):
    assert [(r['action'],r.get('target') or '') for r in rows]==[
        ('attack',ids[0]),('attack',ids[1]),('stop','')]
    assert len({r['request_id'] for r in rows})==3 and all(not r.get('mode') for r in rows)


def stopped(rows,y):
    start=next(i for i,r in enumerate(rows) if r['target']==y)
    stop=next(i for i,r in enumerate(rows) if i>start and r['target']!=y)
    assert all(not r['target'] and not any(r['pet'].values()) for r in rows[stop:])
