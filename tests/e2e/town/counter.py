"""Physical shelf, exact basket, resale, currency and deposit assertions."""
from tests.e2e.items.controls import (
    available, bag, cash, charge, event, market, preview, reject, stack, state, ui,
)
from tests.e2e.town import checks, scene
from tests.e2e.windows import dismiss


def counter(w):
    g = w['game']
    c, e = g['contact'], g['economy']
    old = c['target'] in ('shop', 'storage')
    data = e[c['target']] if old else e['counter']
    if old:
        expected = '84' if c['target'] == 'storage' else {'057': '57', '059': '58'}[w['map']]
        assert data['npc'] == expected
    else:
        assert (data['npc'], data['revision']) == (c['target'], c['revision'])
    assert data['near'] and data['quote'] and data['expires'] > e['now_ms']
    return dict(npc=data['npc'], quote=data['quote'], contact_revision=c['revision'])


def shelf(p, npc):
    """Check even the blank-looking rows; a read-only position must not shift the rest."""
    rows = scene.people()[npc]['lines']
    p.locator('#shop-buy button[data-slot]').first.wait_for(state='attached')
    grid = p.locator('#shop-buy button[data-slot]').evaluate_all("""bs=>bs.map(b=>[
        Number(b.dataset.slot),Number(b.dataset.kind),b.dataset.buyable,b.dataset.local])""")
    expected = [[r['slot'], r['kind'], str(r['price'] > 0).lower(), str(r.get('local', False)).lower()]
                for r in rows]
    assert grid == expected, (npc, len(grid), len(rows), next(((a,b) for a,b in zip(grid, expected) if a != b), None))
    event('grid', npc=npc, length=len(grid), paid=sum(r['price'] > 0 for r in rows),
          local=sum(r.get('local', False) for r in rows))


def order(npc, amounts):
    lines = []
    for slot, qty in sorted(amounts.items()):
        kind, cost = checks.GOODS[npc][slot]
        row = dict(slot=slot, qty=qty, price=str(cost))
        if npc.startswith('merchant:'):
            row['kind'] = kind
        lines.append(row)
    return dict(action='buy', price=str(sum(int(r['price'])*r['qty'] for r in lines)), lines=lines)


def buy(p, amounts, *, lost=False):
    w = state(p)
    c = counter(w)
    npc = c['npc']
    req = order(npc, amounts)
    total = int(req['price'])
    uses_bound = available(w) < total
    assert total <= cash(w)[0]
    proof = []
    for line in req['lines']:
        slot = line['slot']
        kind, cost = checks.GOODS[npc][slot]
        assert kind != 5415 or not uses_bound
        draft = p.locator(f'#shop-buy input[data-kind="{kind}"][data-slot="{slot}"]')
        assert int(draft.get_attribute('data-price')) == cost
        market.basket(p, slot, line['qty'])
        proof.append(dict(line, kind=kind))
    p.locator('#buy-submit:enabled').wait_for()
    label = p.locator('#buy-total').inner_text()
    assert ('整单绑定' in label) == uses_bound
    assert str(total) in label.replace(',', '')
    ui.shot(p, 'buy-' + npc.replace(':', '-') + '-' + str(w['game']['version']))
    ack = scene.write(p, 'buy-submit', npc=npc, **req, lost=lost, proof=dict(lines=proof, total=total))
    now = state(p)
    charge(w, now, ack, -total, -min(total, cash(w)[1]) if uses_bound else 0)
    old = bag(w)
    for kind in {r['kind'] for r in proof}:
        qty = sum(r['qty'] for r in proof if r['kind'] == kind)
        item = stack(now, kind, uses_bound)
        uid = item['id']
        if uid in old:
            assert item == dict(old[uid], qty=old[uid]['qty'] + qty)
        else:
            assert item['qty'] == qty
        old[uid] = item
    assert old == bag(now) and bag(w, vault=True) == bag(now, vault=True)
    return now


def insufficient_tube(p, *slots):
    w = state(p)
    c = counter(w)
    req = order(c['npc'], dict.fromkeys(slots, 1))
    assert available(w) < int(req['price']) <= cash(w)[0]
    assert any(l['kind'] == 5415 for l in req['lines'])
    with preview(p, 'test tube requires the full basket in free GP'):
        for slot in slots:
            market.basket(p, slot, 1)
        assert p.locator('#buy-submit').is_disabled()
        assert '自由' in p.locator('#shop-warning').inner_text()
        ui.shot(p, 'free-only-' + c['npc'].replace(':', '-'))
    reject(p, 'INSUFFICIENT_GOLD', **req, **c)


def resale(p):
    before = scene.visit(p, 'merchant:33', 'sell')
    rows = [stack(before, 4376, True), stack(before, 4376, False), stack(before, 5415, False)]
    assert [r['qty'] for r in rows] == [2, 1, 2]
    with preview(p, 'undo one sale'):
        market.basket(p, rows[0]['slot'], 1, side='sell')
        p.locator(f'#sell-cart button[data-slot="{rows[0]["slot"]}"]').click()
        assert p.locator('#sell-submit').is_disabled()
    lines, proof, items = [], [], bag(before)
    for r in sorted(rows, key=lambda r: r['slot']):
        slot, uid, kind = r['slot'], r['id'], r['kind']
        market.basket(p, slot, 1, side='sell')
        lines.append(dict(slot=slot, id=uid, qty=1, price=str(checks.SELL[kind])))
        proof.append(dict(lines[-1], kind=kind))
        items.pop(uid)
        if r['qty'] > 1:
            items[uid] = dict(r, qty=r['qty']-1)
    assert '14' in p.locator('#sell-total').inner_text()
    ui.shot(p, 'sell-bound-and-transferable')
    ack = scene.write(p, 'sell-submit', action='sell', npc='merchant:33',
                      lines=lines, price='14', proof=dict(lines=proof, total=14))
    now = state(p)
    charge(before, now, ack, 14, 5)
    assert items == bag(now) and bag(now, vault=True) == bag(before, vault=True)
    dismiss(p)


def tabs(p):
    with preview(p, 'both storage columns switch together'):
        for click, kind in [('pets', 'pets'), ('bag-items', 'items')]:
            p.locator('#vault-' + click).click()
            for prefix in ('', 'bag-'):
                assert p.locator('#vault-' + prefix + kind).get_attribute('aria-pressed') == 'true'
            ui.shot(p, 'vault-' + kind)


def coins(p, amount, *, take=False):
    w = state(p)
    e = w['game']['economy']
    direction = 'out' if take else 'in'
    assert amount <= (e['bound_bank'] if take else e['bound_gold'])
    change = amount if take else -amount
    p.locator('#bank-amount').fill(str(amount))
    ack = scene.write(p, 'bank-' + direction, action='bank_' + direction, npc=counter(w)['npc'],
                      amount=amount, proof=dict(amount=amount))
    now = state(p)
    charge(w, now, ack, change, change)
    bank = now['game']['economy']
    assert int(bank['bank']) == int(e['bank']) - change
    assert bank['bound_bank'] == e['bound_bank'] - change
    for vault in (True, False):
        assert bag(w, vault=vault) == bag(now, vault=vault)


def store(p, uid, *, take=False, lost=False):
    """Transfer one entire concrete stack. No destination of this kind exists."""
    w = state(p)
    c = counter(w)
    source, dest = bag(w, vault=take), bag(w, vault=not take)
    row = source.pop(uid)
    assert all(d['kind'] != row['kind'] for d in dest.values())
    slot = min(set(range(80)) - {d['slot'] for d in dest.values()})
    side, op = ('left', 'withdraw') if take else ('right', 'deposit')
    button = p.locator(f'#vault-{side} button[data-id="{uid}"]')
    assert int(button.get_attribute('data-kind')) == row['kind']
    button.click()
    p.locator('#npc-quantity input').fill(str(row['qty']))
    ui.shot(p, f'warehouse-{op}-{w["game"]["version"]}')
    ack = scene.write(p, 'npc-quantity-accept', action=op, npc=c['npc'], target=uid, amount=row['qty'],
                      proof=dict(amount=row['qty'], item=uid, kind=row['kind'], slot=slot), lost=lost)
    p.locator('#npc-quantity').wait_for(state='hidden')
    now = state(p)
    assert ack['version'] == now['game']['version'] and cash(now) == cash(w)
    moved = dict(row, slot=slot)
    if take:
        moved['name'] = w['game']['economy']['items'][str(row['kind'])]['name']
    else:
        moved.pop('name')
    dest[uid] = moved
    assert source == bag(now, vault=take) and dest == bag(now, vault=not take)
    assert now['game']['economy']['bank'] == w['game']['economy']['bank']
