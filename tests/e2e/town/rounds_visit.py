"""Visible in-person operations for the new-account six-city circuit."""
from tests.e2e.items.controls import (
    available, bag, cash, charge, event, market, preview, reject, stack, state, submit, ui,
)
from tests.e2e.town import counter, journey, rounds_audit as audit, scene
from tests.e2e.windows import dismiss


def purchase(p, w, npc, line, *, denied):
    slot, kind, gp, qty = line
    total = gp*qty
    request = dict(action='buy', npc=npc, price=str(total),
                   lines=[dict(slot=slot, kind=kind, price=str(gp), qty=qty)])
    assert (cash(w)[0] < total) == denied and available(w) == 0
    draft = p.locator(f'#shop-buy input[data-kind="{kind}"][data-slot="{slot}"]')
    assert draft.get_attribute('data-price') == str(gp)
    market.basket(p, slot, qty)
    p.locator('#buy-submit:enabled').wait_for()
    label = p.locator('#buy-total').inner_text().replace(',', '')
    assert '整单绑定' in label and str(total) in label
    ui.shot(p, 'order-' + npc.replace(':', '-'))
    if denied:
        submit(p, 'buy-submit', denied='INSUFFICIENT_GOLD',
               contact_revision=w['game']['contact']['revision'], **request)
        return
    ack = scene.write(p, 'buy-submit', proof=dict(total=total, lines=request['lines']), **request)
    after = state(p)
    charge(w, after, ack, -total, -total)
    before = bag(w)
    item = stack(after, kind, True)
    uid = item['id']
    if uid in before:
        assert item == dict(before[uid], qty=before[uid]['qty']+qty)
    else:
        assert item['qty'] == qty
    before[uid] = item
    assert before == bag(after) and bag(w, vault=True) == bag(after, vault=True)


def sale(p, i, prior):
    npc = f'merchant:{i}'
    w = scene.visit(p, npc, 'sell')
    old = prior['game']['contact']
    current = counter.counter(w)
    assert current['npc'] == npc and current['contact_revision'] > old['revision']
    quote = prior['game']['economy']['counter']['quote']
    assert quote != current['quote']
    kind = audit.RESALE[i]
    gp = audit.SELL[kind]
    item = stack(w, kind, True)
    uid, slot = item['id'], item['slot']
    line = dict(id=uid, slot=slot, price=str(gp), qty=1)
    request = dict(action='sell', price=str(gp), lines=[line])
    # A rejected or transfer-only buy changed no assets. Its quote is still
    # unexpired but is never authority for a sale, even to the same person.
    if quote and w['game']['version'] == prior['game']['version']:
        assert prior['game']['economy']['counter']['expires'] > w['game']['economy']['now_ms']
        reject(p, 'STALE_QUOTE', **dict(current, quote=quote), **request)
    source = p.locator(f'#shop-sell input[data-id="{uid}"][data-slot="{slot}"]')
    assert source.get_attribute('data-price') == str(gp)
    market.basket(p, slot, 1, side='sell')
    p.locator('#sell-submit:enabled').wait_for()
    assert p.locator('#sell-total').inner_text() == str(gp)
    ui.shot(p, f'sell-{i}')
    proof = dict(total=gp, lines=[dict(line, kind=kind)])
    ack = scene.write(p, 'sell-submit', npc=npc, proof=proof, **request)
    after = state(p)
    charge(w, after, ack, gp, gp)
    before = bag(w)
    del before[uid]
    if item['qty'] > 1:
        before[uid] = dict(item, qty=item['qty']-1)
    assert before == bag(after) and bag(w, vault=True) == bag(after, vault=True)
    dismiss(p)


def workshop(p, npc):
    w = scene.visit(p, npc, 'workshop')
    maker = npc.startswith('maker:')
    assert p.locator('#work-mode').is_disabled() == maker
    with preview(p, 'workshop without shards ' + npc):
        with p.expect_response(lambda r: r.url.split('?')[0] == ui.BASE+'/api/workshop') as reply:
            p.locator('#work-refresh').click()
        assert reply.value.status == 200
        q = reply.value.json()
        assert (q['npc'], q['revision'], q['near']) == (npc, w['game']['contact']['revision'], True)
        assert q['quote'] and q['version'] == w['game']['version']
        recipe = q['craft']['250']
        assert recipe['fee'] == 51 and recipe['needs'] == [[376, 2]] and recipe['chance'] == 100
        assert recipe['code'] == 'MATERIAL_REQUIRED'
        shoes = stack(w, 250, True)
        if maker:
            assert not q['enhance']
        else:
            assert shoes['id'] in q['enhance']
        p.locator('#work-choice').select_option('250')
        text = p.locator('#work-preview').inner_text()
        assert '51 GP' in text and '100%' in text and p.locator('#work-review').is_disabled()
        ui.shot(p, 'work-' + npc.replace(':', '-'))
        event('workshop quote', npc=npc, city=w['map'], revision=q['revision'],
              enhancement=not maker, fee=recipe['fee'], denial=recipe['code'])
    dismiss(p)


def shop(p, i):
    npc = f'merchant:{i}'
    w = scene.visit(p, npc, 'buy')
    assert w['map'] == audit.CITIES[i]
    counter.shelf(p, npc)
    decision, line = audit.offer(i)
    e = w['game']['economy']
    projection = e['counter']
    assert projection['name'] == scene.people()[npc]['name']
    if decision == 'catalog':
        assert not projection['lines'] and not projection['quote']
        with preview(p, 'view only ' + npc):
            tile = p.locator('#shop-buy button[data-slot="0"][data-buyable="false"]')
            tile.click()
            detail = p.locator('#shop-detail')
            detail.wait_for()
            assert '仅供查看' in detail.inner_text()
            assert p.locator('#npc-quantity').is_hidden() and p.locator('#buy-submit').is_disabled()
            assert p.locator('#shop-buy input').count() == 0
            ui.shot(p, f'view-only-{i}')
    elif decision == 'tube':
        assert available(w) == 0 and not any(item['kind'] == 5415 for item in bag(w).values())
        counter.insufficient_tube(p, line[0])
    else:
        assert decision in ('paid', 'insufficient')
        purchase(p, w, npc, line, denied=decision == 'insufficient')
    event('counter outcome', **audit.outcome(i), revision=projection['revision'])
    sale(p, i, w)
    if i in audit.WORK:
        workshop(p, npc)


def assistant(p, i):
    zone, page, key = audit.BOOKS[i]
    target = f'mixer:{i}'
    w = scene.visit(p, target, 'pet')
    pet = w['game']['pets']
    assert w['map'] == zone and pet['near'] and not pet['list']
    book, = [b for b in pet['books'] if b['quest'] == page]
    assert book['ready'] and not book['read']
    p.locator('#pet-books').click()
    p.locator('#dex-volumes').select_option(str(page))
    p.locator('#dex-read:enabled').wait_for()
    ui.shot(p, f'volume-{i}')
    ack = scene.write(p, 'dex-read', action='pet_read', target=str(page), proof=dict(page=page))
    now = state(p)
    result, = [b for b in now['game']['pets']['books'] if b['quest'] == page]
    assert result == dict(book, read=True) and book['title'] in ack['result']
    assert cash(w) == cash(now) and bag(w) == bag(now)
    event('volume', city=zone, assistant=i, page=page, direction=key, version=ack['version'])
    dismiss(p)


def vault(p, city, book):
    i = audit.VAULTS[city]
    npc = 'storage' if i == 84 else f'clerk:{i}'
    w = scene.visit(p, npc, 'storage')
    assert w['map'] == city and stack(w, 3316, True, vault=i != 84)['id'] == book
    assert int(w['game']['economy']['bank']) == (0 if i == 84 else 13)
    if i != 84:
        counter.store(p, book, take=True)
        counter.coins(p, 13, take=True)
    if i != 86:
        counter.store(p, book)
        counter.coins(p, 13)
    after = state(p)
    assert stack(after, 3316, True, vault=i != 86)['id'] == book
    assert int(after['game']['economy']['bank']) == (0 if i == 86 else 13)
    ui.shot(p, f'vault-{i}')
    dismiss(p)


def home(p, i):
    city = dict(audit.HOME_ORDER)[i]
    expected = audit.HOMES[city]
    journey.set_home(p, i, expected)
    journey.scroll(p, 8593, expected)
    w = state(p)
    assert journey.position(w) == w['game']['home'] == expected
    ui.shot(p, f'home-{i}-arrival')
    event('home reached', by=i, where=journey.position(w), home=w['game']['home'], version=w['game']['version'])
