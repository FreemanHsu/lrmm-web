"""No service imports. Run with assertions enabled."""
import re


def group_name(s):
    if not re.fullmatch(r'limits(?:[1-9][0-9]*)?|high(?:18|19)',s):
        raise ValueError('expected fresh limits group or dedicated high18/high19')
    return s


def elapsed(expiry,sent,released,cmd,offer):
    assert 0<expiry-sent<9000 and 0<released-expiry and released-sent<11000
    assert cmd['quote']==offer['quote'] and cmd['quote'].startswith(str(expiry)+'.')
    assert offer['expires']==expiry and cmd['npc']==offer['npc']
    if cmd['action']=='buy':
        assert cmd['npc']=='8111' and cmd['price']=='940'
        assert cmd['lines']==[dict(slot=0,qty=47,price='20')]
    else:
        assert cmd['npc']=='57' and cmd['action']=='craft' and cmd['target']=='201'
        assert cmd['price']=='102' and cmd['confirm'] and cmd['asset_version']==offer['version']
    return dict(sent_before=expiry-sent,released_after=released-expiry)


def shelf(zone,offer,rows):
    npc,cell={'057':('57',[89,110]),'111':('8111',[133,114])}[zone]
    assert offer['map']==zone and offer['near'] and offer['npc']==npc and offer['cell']==cell
    frozen=sorted((v['slot'],v['kind'],int(v['price'])) for v in offer['lines'])
    assert len(frozen)==62 and len({v[0] for v in frozen})==62
    assert frozen[:4]==[(0,8344,20),(1,8345,20),(2,431,30),(3,8344,25)]
    assert sorted(tuple(map(int,v)) for v in rows)==frozen
    return frozen


def quality(q,choices):
    assert len(q['craft'])==len(choices)==310
    names=['普通','优秀','稀有','史诗','传说']
    kinds=set()
    assert set(q['craft'])=={key for key,_ in choices}
    for key,text in choices:
        rank=q['items'][key]['quality']
        assert 1<=rank<=5 and text.endswith(' · '+names[rank-1])
        kinds.add(rank)
    assert kinds==set(range(1,6))
