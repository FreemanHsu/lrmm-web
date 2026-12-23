"""Offline predicates for slot two, recall and target replacement."""
import re


def group_name(name):
    if not re.fullmatch('castchange(?:[1-9][0-9]*)?',name):
        raise ValueError('expected castchange or castchangeN')
    return name


def view(state,cid):
    w=state['world']
    if w['map']!='003':
        return None
    own=w['player']['id']==cid
    if own:
        g=w['game']
        target='' if g['solo'] else g['target']
        pets=w['pets']
        hp=w['player']['stats']['hp']
    else:
        actor=(w['entities'] or {}).get(cid)
        if not actor:
            return None
        assert not {'game','mp','gold','stats','bag','skills','experience'} & actor.keys()
        target=actor['target_id']
        pets=actor['pets']
        hp=actor['hp']
    assert all(not {'mp','xp','gear','iv'} & r.keys() for r in pets or [])
    return dict(target=target,hp=hp,pet={r['id']:[r['target'],r['hp'],r['slot']] for r in pets or []},
                mobs={m['id']:m['hp'] for m in w['monsters'] or [] if m['kind']==2 and m['hp']>0})


def orders(a,b,uid,target,solo):
    assert a and a==b
    assert a['target']==('' if solo else target)
    assert list(a['pet'])==[uid]
    enemy,hp,slot=a['pet'][uid]
    assert hp>0 and slot==1 and enemy==target
    if target:
        assert target in a['mobs']


def recalled(old,new,body,reply,uid,enemy):
    assert (body['action'],body['key'],body['other'],body['target'])==('cast','bite',uid,enemy)
    assert not body.get('mode') and body['request_id']==reply['request_id']
    assert old['v']+1==reply['version']==new['v']-2
    assert old['place']=='team' and new['place']=='pocket'
    assert old['level']==new['level']==1 and old['mp']==new['mp']+4
    assert old['owner']==new['owner'] and new['remaining']>0
    assert '施法中断' in new['message'] and not new['casting']


def rebirth(rows,enemy,other):
    assert other!=enemy
    positions=[i for i,r in enumerate(rows) if enemy in r['mobs']]
    assert positions and all(other not in r['mobs'] for r in rows[:positions[-1]+1])
    tail=rows[positions[-1]+1:]
    assert tail and not tail[0]['mobs'] and tail[-1]['mobs']=={other:54}
    assert all(not r['target'] and not any(p[0] for p in r['pet'].values()) for r in tail)


def attackers(messages):
    hit=r'黑球球(?:受到暴击)? -[1-9][0-9]*'
    return dict(hero=any(re.match(hit,text) for text in messages),
                pet=any(re.search('宠2 · '+hit,text) for text in messages),
                hurt=any(re.search(r'黑球球攻击，宠2(?:受到暴击)? -[1-9][0-9]*',text) for text in messages))
