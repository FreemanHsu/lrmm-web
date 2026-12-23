"""Evidence checks for one ordinary combatant and one non-participating viewer."""
import re


def group_name(group):
    if not re.fullmatch('combatcheck(?:[1-9][0-9]*)?',group):
        raise ValueError('expected combatcheck or combatcheckN')
    return group


def state(s):
    w=s['world']
    g=w['game']
    h=w['player']
    return dict(v=g['version'],map=w['map'],hp=h['stats']['hp'],mp=h['stats']['mp'],
                limit=g['max_hp'],mana_limit=g['max_mp'],rest=g['rest'],target=g['target'],
                cast=g['skills'].get('casting',''),message=g['message'],
                pet={r['id']:[r['hp'],r['max_hp']] for r in w['pets'] or []},
                pet_mp={r['id']:r['mp'] for r in g['pets']['list'] or [] if r['place']=='team'},
                stock={r['id']:[r['kind'],r['qty']] for r in g['bag'] if r['kind'] in (4338,8344)})


def public(s,cid):
    w=s['world']
    peer=(w['entities'] or {}).get(cid)
    if not peer:
        return None
    assert not {'bag','gold','stats','mp','skills','receipts','experience','quests','game'} & peer.keys()
    return dict(map=w['map'],hp=peer['hp'],limit=peer['max_hp'],
                pet={r['id']:[r['hp'],r['max_hp']] for r in peer['pets'] or []})


def check_heal(a,b,key,first,last,pet=None):
    assert key in ('heal','chorus') and not a['rest'] and not b['rest']
    assert not a['target'] and not b['target'] and not b['cast']
    for own,seen in ((a,first),(b,last)):
        assert all(own[k]==seen[k] for k in ('map','hp','limit','pet'))
    assert a['limit']==b['limit'] and a['mp']-b['mp']==(6 if key=='heal' else 10)
    delta=min(a['limit']-a['hp'],30 if key=='heal' else 20)
    assert b['hp']==a['hp']+delta and f'自身 +{delta} HP' in b['message']
    pet_delta=0
    if key=='chorus':
        hp,cap=a['pet'][pet]
        pet_delta=min(cap-hp,20)
        assert hp>0 and b['pet'][pet]==[hp+pet_delta,cap]
        assert f'宠1 +{pet_delta} HP' in b['message']
    return delta,pet_delta


def stat(old,new,key,ack):
    a,b=old['world'],new['world']
    stats=dict(a['player']['stats'])
    stats[key]+=1
    assert b['player']['stats']==stats
    assert b['game']['points']==a['game']['points']-1
    assert a['game']['version']+1==b['game']['version']==ack['version']
    assert ack['replayed'] and ack['result']=='属性提升 1 点'
    before=a['game']['economy']['effective']
    after=b['game']['economy']['effective']
    assert after==dict(before,**{key:before[key]+1})


def effect(text):
    if '正在施放' in text:
        return 'unknown'
    if '抵挡了火球术' in text:
        return 'resisted'
    if '火球术落空' in text:
        return 'miss'
    if re.search(r'火球术 · [^·]*? -[1-9][0-9]*',text):
        return 'hit'
    if '中断' in text:
        return 'interrupted'
    return 'unknown'


def automatic(cmd,ack,before,after):
    assert cmd['mode']=='auto' and ack['request_id']==cmd['request_id']
    assert before['v']==cmd['asset_version'] and after['v']==before['v']+1==ack['version']
    assert before['target'] and before['map']==after['map'] and not before['rest']
    if cmd['action']=='cast':
        pet=cmd['other']
        assert cmd['key']=='bite' and cmd['target']==before['target']
        assert after['cast']=='bite' and before['mp']==after['mp']
        assert after['pet_mp'][pet]==before['pet_mp'][pet]-4
        return 'bite'
    assert cmd['action']=='use' and 0<before['hp']*5<before['limit']*2
    uid=cmd['target']
    stock=dict(before['stock'])
    kind,n=stock.pop(uid)
    assert kind==(4338 if any(v[0]==4338 for v in before['stock'].values()) else 8344)
    if n>1:
        stock[uid]=[kind,n-1]
    assert stock==after['stock']
    gain=min(before['limit']-before['hp'],300 if kind==4338 else 60)
    assert after['hp']==before['hp']+gain and ack['result']==f'恢复 {gain} HP'
    return str(kind)


def hit(text,hp,remaining,observer):
    result=effect(text)
    if result in ('miss','resisted','hit'):
        assert remaining==observer
        if result=='hit':
            n=int(re.search(r'火球术 · [^·]*? -([1-9][0-9]*)',text)[1])
            assert remaining==hp-n
        else:
            assert remaining==hp
    return result
