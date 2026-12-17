"""Pure checks. Wallet and bank totals each include their bound subset."""
from collections import Counter
import re

HP, MP, BELT = 8344, 8345, 1330
SHELF = {0:(HP,20), 1:(MP,20), 3:(HP,25), 5:(BELT,100)}


def game(s):
    return s['world']['game']


def funds(s):
    e = game(s)['economy']
    g,b,t,u = (int(s['world']['player']['gold']),e['bound_gold'],int(e['bank']),e['bound_bank'])
    assert 0 <= b <= g and 0 <= u <= t
    return g,b,t,u


def bank(f, direction, qty):
    g,b,t,u = f
    assert direction in ('in','out') and 0 < qty <= (g if direction=='in' else t)
    moved = min(qty,b) if direction=='in' else -min(qty,u)
    delta = qty if direction=='in' else -qty
    return g-delta,b-moved,t+delta,u+moved


def buy(f, order):
    g,b,t,u = f
    assert order and all(1<=n<=999 for n in order.values())
    rows = [dict(slot=i,qty=n,price=str(SHELF[i][1])) for i,n in sorted(order.items())]
    total = sum(n*SHELF[i][1] for i,n in order.items())
    assert total <= g
    bound = total > g-b
    return rows,total,bound,(g-total,max(0,b-total) if bound else b,t,u)


def items(s, vault=False):
    rows = game(s)['economy']['vault'] if vault else game(s)['bag']
    assert len(rows)==len({r['slot'] for r in rows})==len({r['id'] for r in rows})<=80
    counts = Counter()
    for row in rows:
        assert 0<=row['slot']<80 and row['qty']>0
        counts[row['kind'],row.get('bound',False)] += row['qty']
    return counts


def ready(s):
    g,b,t,u = funds(s)
    pots = sum(n for (kind,_),n in items(s).items() if kind in (HP,MP))
    # Belt already worn. Free cart costs 65, sale returns 10 and removes two.
    # Four GP will be in storage. Keep a cushion after both purchases.
    return (not t and g-b>=100 and b>=10 and game(s)['points']>=4 and
            g-65+10-4 >= 20*(80-pots-1)+110)


def refill(s):
    g,b,t,u = funds(s)
    n = sum(v for (kind,_),v in items(s).items() if kind in (HP,MP))
    qty = max(2,80-n,max(b,g-b)//20+1)
    assert 0<b<g and qty*20<=g and t==4 and u==3
    return {0:1,1:qty-1}


def group_name(value):
    if not re.fullmatch(r'shops(?:[1-9][0-9]*)?',value):
        raise ValueError('expected shops or shopsN')
    return value


def split_source(s):
    # The purchase counts all potions. Every stack with qty > 1 can split,
    # including unbound drops. Do not assume the final singleton is bound.
    bag = game(s)['bag']
    assert len(bag)<80 and sum(items(s).values())>=80
    return max(bag,key=lambda r:r['qty'])


def deposited(full, after, single):
    assert len(game(full)['bag'])==80 and len(game(after)['bag'])==79
    assert not items(full,True) and funds(full)==funds(after)
    assert items(after)+items(after,True)==items(full)
    stored, = game(after)['economy']['vault']
    assert stored['id']==single['id'] and stored['qty']==single['qty']==1
    assert stored['kind']==single['kind'] and bool(stored.get('bound'))==bool(single.get('bound'))
    remaining = {r['id']:r for r in game(full)['bag']}
    assert remaining.pop(single['id'])==single
    assert remaining=={r['id']:r for r in game(after)['bag']}
    return stored


def split_check(before, after, source, slot, n):
    a = {r['id']:r for r in game(before)['bag']}
    b = {r['id']:r for r in game(after)['bag']}
    new, = b.keys()-a.keys()
    row = b.pop(new)
    assert items(before)==items(after)
    assert row['slot']==slot and row['qty']==n and row['kind']==source['kind']
    assert row.get('bound',False)==source.get('bound',False)
    a[source['id']] = dict(source,qty=source['qty']-n)
    assert a==b
    return row


def audit(rows, events):
    seen = {r['id']:r for r in rows}
    assert len(rows)==len(seen)
    assert len(events)==len({e['id'] for e in events})
    for e in events:
        if 'code' in e:
            assert e['id'] not in seen
            continue
        assert e['id'] in seen
        r = seen[e['id']]
        assert r['v']==e['v'] and r['result']==e['result']
        old, new = list(e['before']), list(e['after'])
        assert (r['old'],r['new'])==((old,new) if old!=new else ([None]*4,[None]*4))
