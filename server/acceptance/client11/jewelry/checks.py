"""K12 identity and attribute checks for the fixed catalogue."""

SPEC={270:('ring','普通戒指','str'),290:('bracelet','皮质手镯','aim')}


def offer_ok(offer,kind):
    assert offer['kind']==kind and not offer['code'] and offer['chance']==100
    assert offer['needs']==[[5405,2]] and offer['fee']==51 and offer['next']==0
    assert offer['stats']==[int(kind==270),0,int(kind==290),0,0,0]


def equip(before,after,uid):
    gear=before['economy']['gear'] or {}
    bag={v['id']:v for v in before['bag']}
    assert len(bag)==len(before['bag'])
    item=dict(bag.pop(uid))
    part,name,stat=SPEC[item['kind']]
    assert item.pop('name')==name and item['qty']==1 and 0<=item['slot']<80
    old=gear.get(part)
    if old:
        assert old['kind']==item['kind'] and old['id'] not in bag and old['id']!=uid
        bag[old['id']]=dict(old,name=name,slot=item['slot'])
    assert sorted(bag.values(),key=lambda v:v['slot'])==sorted(after['bag'],key=lambda v:v['slot'])
    assert after['economy']['gear']==dict(gear,**{part:dict(item,slot=-1)})
    assert after['version']==before['version']+1
    stats=dict(before['economy']['effective'])
    if not old:
        stats[stat]+=1
    assert after['economy']['effective']==stats
    return old and old['id']
