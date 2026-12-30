"""Public counter visits, concrete bag stacks, split and full-stack storage."""
from tests.e2e.windows import counter, dismiss
from tests.e2e.items.controls import (
    available, bag, cash, charge, count, event, market, preview, reject, select_item,
    stack, stacks, state, submit, ui,
)

# slot -> item, paid price at the 057 counter, independent of the UI projection
SHELF = {4:(434,60), 62:(4366,7), 63:(4367,15), 64:(4374,10), 65:(4375,25),
         66:(4368,35), 67:(4370,300), 68:(8617,300), 69:(8618,450), 70:(8620,650),
         71:(4376,50), 72:(4379,400), 73:(4381,650), 74:(3704,5000), 75:(3705,5000),
         76:(806,100), 77:(807,100), 78:(808,100)}


def buy(p, amounts, *, bound, lost=False):
    dismiss(p)
    counter(p)
    w = state(p)
    shop = w['game']['economy']['shop']
    assert shop['map'] == w['player']['map'] == '057'
    assert shop['near'] and shop['npc'] == '57'
    assert w['player']['cell'] == [100,105]
    lines = {r['slot']:(r['kind'],int(r['price'])) for r in shop['lines']}
    assert set(lines) == set(range(79)) and all(lines[k] == v for k,v in SHELF.items())
    total = sum(SHELF[k][1]*qty for k,qty in amounts.items())
    assert bound == (available(w) < total) and cash(w)[0] >= total
    expected = []
    for k,qty in sorted(amounts.items()):
        kind, price = SHELF[k]
        row = p.locator(f'#shop-buy input[data-kind="{kind}"][data-slot="{k}"]')
        assert int(row.get_attribute('data-price')) == price
        market.basket(p,k,qty)
        expected.append(dict(slot=k,qty=qty,price=str(price)))
    assert ('整单绑定' in p.locator('#buy-total').inner_text()) == bound
    if lost:
        ui.shot(p,'price-before-loss')
    result = submit(p, 'buy-submit', action='buy', npc='57', lines=expected, price=str(total),
                    lost=lost, replay=lost)
    now = state(p)
    charge(w, now, result, -total, -min(total,cash(w)[1]) if bound else 0)
    unchanged = bag(w)
    for k,qty in amounts.items():
        kind, _ = SHELF[k]
        row = stack(now,kind,bound)
        uid = row['id']
        assert row['qty'] == count(w,kind,bound) + qty
        if count(w,kind,bound):
            assert uid in unchanged and dict(unchanged[uid],qty=row['qty']) == row
        else:
            assert uid not in unchanged
        unchanged[uid] = row
    assert unchanged == bag(now)
    event('purchased', lines=expected, bound=bound, total=total)
    dismiss(p)


def refuse_sale(p, kinds):
    dismiss(p)
    with p.expect_response(lambda r: r.url == ui.BASE+'/api/npc'
                           and r.request.post_data_json['action'] == 'choose') as contact:
        counter(p,'shop','sell')
    revision = contact.value.json()['revision']
    w = state(p)
    shop = w['game']['economy']['shop']
    for kind in kinds:
        row = stack(w,kind,True)
        assert w['game']['economy']['items'][str(kind)]['sell'] == '0'
        assert not p.locator(f'#shop-sell input[data-id="{row["id"]}"]').count()
        line = dict(slot=row['slot'],id=row['id'],qty=1,price='0')
        reject(p, 'NOT_FOR_SALE', action='sell', contact_revision=revision, npc='57',
               quote=shop['quote'], price='0', lines=[line])
    dismiss(p)


def sell_one(p):
    before = state(p)
    item = stack(before,4368,False)
    slot = item['slot']
    assert item['qty'] >= 3
    counter(p,'shop','sell')
    with preview(p,'remove resale from cart'):
        market.basket(p,slot,1,side='sell')
        button = p.locator(f'#sell-cart button[data-slot="{slot}"]')
        button.click()
        assert p.locator('#sell-submit').is_disabled()
    market.basket(p,slot,1,side='sell')
    line = dict(slot=slot,id=item['id'],qty=1,price='5')
    result = submit(p,'sell-submit',action='sell',npc='57',lines=[line],price='5')
    after = state(p)
    charge(before,after,result,5,0)
    expected = bag(before)
    expected[item['id']] = dict(item,qty=item['qty']-1)
    assert expected == bag(after)
    event('resale', slot=slot, item=item['id'], gp=5)
    dismiss(p)


def mismatch(p):
    w = state(p)
    original, free = stack(w,4368,True), stack(w,4368,False)
    assert original['id'] != free['id']
    select_item(p, free['id'])
    market.fill(p,'item-slot',original['slot']+1)
    market.fill(p,'item-amount',1)
    submit(p,'item-merge',action='merge',target=free['id'],amount=1,
           slot=original['slot'],denied='BOUND_MISMATCH')
    dismiss(p)


def store(p, uid, qty, *, take=False):
    """An open warehouse is required. The inventory and vault are compared separately."""
    before = state(p)
    source = bag(before, vault=take)
    dest = bag(before, vault=not take)
    old = source.pop(uid)
    assert 0 < qty <= old['qty']
    matches = [r for r in dest.values() if r['kind'] == old['kind'] and
               r.get('bound',False) == old.get('bound',False)]
    side = 'left' if take else 'right'
    button = p.locator(f'#vault-{side} button[data-id="{uid}"]')
    if old['kind'] == 8178:
        assert int(button.get_attribute('data-expires-at')) == old['expires_at']
    button.click()
    p.locator('#npc-quantity input').fill(str(qty))
    op = 'withdraw' if take else 'deposit'
    receipt = submit(p,'npc-quantity-accept',action=op,amount=qty,target=uid,npc='84')
    p.locator('#npc-quantity').wait_for(state='hidden')
    after = state(p)
    if old['qty'] > qty:
        source[uid] = dict(old,qty=old['qty']-qty)
    assert source == bag(after,vault=take)
    projected = bag(after,vault=not take)
    if matches:
        match, = matches
        new = match['id']
        dest[new] = dict(match,qty=match['qty']+qty)
    else:
        new, = set(projected)-set(dest)
        slot = min(set(range(80))-{v['slot'] for v in dest.values()})
        assert (uid == new) == (qty == old['qty'])
        entry = dict(old,id=new,slot=slot,qty=qty)
        if take:
            entry['name'] = before['game']['economy']['items'][str(old['kind'])]['name']
        else:
            entry.pop('name')
        dest[new] = entry
    assert dest == projected and cash(before) == cash(after)
    for key in ('bank','bound_bank','gear'):
        assert before['game']['economy'][key] == after['game']['economy'][key]
    event('storage', operation=op, version=receipt['version'], kind=old['kind'],
          source=uid, dest=new, qty=qty, bound=old.get('bound',False))
    return new


def warehouse(p):
    dismiss(p)
    counter(p,'storage')
    w = state(p)
    service = w['game']['economy']['storage']
    assert service['npc'] == '84' and service['near']
    assert w['player']['cell'] == [73,84]


def split(p, uid):
    before = state(p)
    expected = bag(before)
    src = expected[uid]
    assert src['qty'] >= 2 and len(expected) < 80
    slot = min(set(range(80))-{v['slot'] for v in expected.values()})
    select_item(p,uid)
    market.fill(p,'item-slot',slot+1)
    market.fill(p,'item-amount',1)
    submit(p,'item-split',action='split',target=uid,amount=1,slot=slot)
    after = state(p)
    dest, = set(bag(after))-set(expected)
    expected[uid] = dict(src,qty=src['qty']-1)
    expected[dest] = dict(src,id=dest,qty=1,slot=slot)
    assert expected == bag(after) and cash(before) == cash(after)
    return dest


def full(p):
    before = state(p)
    src = stack(before,8593,True)
    assert 1 < 80-len(bag(before)) < src['qty']
    for _ in range(80-len(bag(before))):
        split(p,src['id'])
    after = state(p)
    assert len(bag(after)) == 80 and count(after,8593,True) == src['qty']
    ui.shot(p,'full-'+str(before['game']['version']))
    dismiss(p)
    event('80 slots', cid=after['player']['id'], scrolls=src['qty'])


def merge_one(p):
    before = state(p)
    expected = bag(before)
    assert len(expected) == 80
    src = next(r for r in stacks(before,8593,True) if r['qty'] == 1)
    dest, = [r for r in stacks(before,8593,True) if r['qty'] > 1]
    select_item(p,src['id'])
    market.fill(p,'item-slot',dest['slot']+1)
    market.fill(p,'item-amount',1)
    submit(p,'item-merge',action='merge',target=src['id'],amount=1,slot=dest['slot'])
    del expected[src['id']]
    expected[dest['id']] = dict(dest,qty=dest['qty']+1)
    assert bag(state(p)) == expected
    dismiss(p)


def compact(p):
    from collections import Counter

    def totals(w):
        units = Counter()
        for r in bag(w).values():
            units[r['kind'],r.get('bound',False),r.get('expires_at')] += r['qty']
        return units

    before = state(p)
    assert len(bag(before)) == 80
    submit(p,'item-sort',action='sort')
    after = state(p)
    assert totals(before) == totals(after) and len(bag(after)) < 79
    assert count(after,8593,True) == stack(after,8593,True)['qty']
    for kind in (3316,8178):
        assert {i['id'] for i in stacks(before,kind)} == {i['id'] for i in stacks(after,kind)}
    dismiss(p)
