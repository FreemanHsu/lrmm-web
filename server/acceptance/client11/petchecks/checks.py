"""Assertions shared by the browser run and offline negative tests."""


def roster(rows):
    indexed={v['id']:v for v in rows}
    assert len(rows)==len(indexed)==len({(v['place'],v['slot']) for v in rows})
    return indexed


def transfer(before,after,uid,place,slot):
    first=roster(before)
    chosen=first[uid]
    assert (chosen['place'],chosen['slot'])!=(place,slot)
    other=next((v for v in before if (v['place'],v['slot'])==(place,slot)),None)
    if other:
        first[other['id']]=dict(other,place=chosen['place'],slot=chosen['slot'])
    first[uid]=dict(chosen,place=place,slot=slot)
    assert roster(after)==first
    return other and other['id']


def vitals(v,detail,card):
    level,hp,cap,mp,maxmp=(v.get('effective_'+k,v[k]) for k in ('level','hp','max_hp','mp','max_mp'))
    actual=f'实际 Lv.{v["level"]}'
    assert f'{actual} · 经验 {v["xp"]}/{v["next_xp"]}' in detail
    assert f'有效 Lv.{level} · HP {hp}/{cap}　MP {mp}/{maxmp}' in detail
    iv=v.get('iv',0)
    assert f'{v["role"]} · {v["affinity"]} · 成长 {("+" if iv>0 else "")}{iv}%' in detail
    if v['place']=='team':
        assert card[0].startswith('宠'+str(v['slot']+1)+' ') and card[0].endswith(f' Lv.{level}')
        assert card[1:]==[f'HP {hp} / {cap}',f'MP {mp} / {maxmp}',f'{actual} {v["xp"]} / {v["next_xp"]}']
    else:
        assert card is None


def materials(offer,step):
    assert step in (0,1) and offer['kind']==201 and offer['next']==step
    assert not offer['code'] and offer['chance']==100
    assert offer['fee']==(102,12)[step] and offer['needs']==([[5407,2],[376,1]],[[5407,1]])[step]
    assert offer['stats']==[7+step,1,0,0,0,0]


def moved(start,end,item,src,dst):
    def items(g):
        e=g['economy']
        return [(loc,v) for loc,rows in [('bag',g['bag']),('vault',e['vault']),('gear',e['gear'].values())]
                for v in rows if v['id']==item['id']]
    old,new=items(start),items(end)
    assert len(old)==len(new)==1
    source,a=old[0]
    target,b=new[0]
    assert source==src and target==dst and a==item
    # gameView decorates bag rows only. Gear and vault contain raw store.Item.
    def stored(loc,row):
        raw=dict(row)
        if loc=='bag':
            assert raw['kind']==201 and raw.pop('name',None)=='狩猎拳套'
        else:
            assert 'name' not in raw
        return raw
    assert stored(dst,b)==dict(stored(src,a),slot=b['slot'])
    assert b['slot']==-1 if dst=='gear' else 0<=b['slot']<80
    assert end['version']==start['version']+1
    return b
