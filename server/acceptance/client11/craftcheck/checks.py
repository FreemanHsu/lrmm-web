"""Checks for dedicated synthetic high seats and ordinary browser observations."""
import re

SEATS=('A0','B0','C0','A1','B1','C1')


def group(s):
    assert re.fullmatch('high[1-9][0-9]+',s)
    return s


def offer(g,x,y,n):
    assert n in range(3)
    p,=[p for p in g['pets']['previews'] if (p['main'],p['sub'])==(x,y)]
    assert x!=y and not any((v['main'],v['sub'])==(y,x) for v in g['pets']['previews'])
    assert p['allowed'] and p['kind']==53 and p['cost']==100 and p['bound']
    assert p['misses']==n and p['guaranteed']==(n==2) and p['prior_bound']==(n>0)
    assert g['pets']['mix_skill']==0 and p['chance']==(100 if n==2 else 80)
    return p


def outcome(old,new,ack,x,y,n):
    a=old['world']['game']
    b=new['world']['game']
    q=offer(a,x,y,n)
    assert ack['replayed'] and ack['version']==b['version']==a['version']+1
    assert old['epoch']==new['epoch'] and old['entry_generation']==new['entry_generation']
    wallet=int(old['world']['player']['gold'])
    assert wallet==a['economy']['bound_gold']==25000-100*n
    assert int(new['world']['player']['gold'])==b['economy']['bound_gold']==wallet-100
    assert b['bag']==a['bag'] and b['auto']==a['auto']
    before={v['id']:v for v in a['pets']['list']}
    after={v['id']:v for v in b['pets']['list']}
    assert len(before)==len(a['pets']['list'])==3 and len(after)==len(b['pets']['list'])
    if '失败' in ack['result']:
        assert n<2 and b['pets']['list']==a['pets']['list'] and b['pets']['dex']==a['pets']['dex']
        offer(b,x,y,n+1)
        return None
    assert '成功' in ack['result'] and b['pets']['mix_skill']==1
    assert before.keys()-after.keys()=={x,y}
    assert all(before[k]==after[k] for k in before.keys()&after.keys())
    uid,=after.keys()-before.keys()
    v=after[uid]
    assert v['kind']==53 and v['bound'] and v['place']=='pocket' and v['slot']==before[x]['slot']
    assert v['level']==q['level'] and v['bonus']==q['bonus'] and -8<=v.get('iv',0)<=8
    assert v['hp']==v['max_hp']>0 and v['mp']==v['max_mp']>0
    return uid
