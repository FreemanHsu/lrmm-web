"""Two real customers. Exercise stale responses, sharing a foot and losing the stream."""
import re

from tests.e2e.items.controls import (
    bag, cash, event, market, preview, reject, stable, stack, state, ui, world,
)
from tests.e2e.town import counter, scene
from tests.e2e.windows import dismiss, player_cell, walk_to


PINK = 'merchant:90'
STAND = (97, 106)
OUTSIDE = (94, 109)


def far(p):
    w = scene.visit(p, PINK, 'buy', stand=OUTSIDE, near=False)
    old = w['game']['contact']['revision']
    counter.shelf(p, PINK)
    assert p.locator('#buy-submit').is_disabled()
    ui.shot(p, 'remote-price')
    with p.expect_response(ui.BASE+'/api/move') as started:
        p.locator('#shop-approach').click()
    assert started.value.status == 200
    world.wait(p, moving='false', cell='97,106')
    near = scene.selected(p, PINK, 'buy', revision=old)
    c = counter.counter(near)
    market.basket(p, 5, 1)
    p.locator('#buy-submit:enabled').wait_for()
    ui.shot(p, 'near-price')
    # Actual ground click. Opening a route window first could dismiss the
    # shop and would only test explicit close, not the per-step loss of range.
    world.cell(p, *OUTSIDE)
    world.wait(p, cell='94,109', moving='false')
    p.locator('#window-shop').wait_for(state='hidden')
    scene.ended(p, old)
    walk_to(p, STAND)
    assert bag(state(p)) == bag(w) and cash(state(p)) == cash(w)
    reject(p, 'STALE_NPC', **c, **counter.order(PINK, {5: 1}))
    event('near then far', revision=old, here=player_cell(p))


def late(p):
    """Hold the original choose response after real settlement, not the request."""
    first = 'merchant:57'
    scene.menu(p, first, STAND)
    held = []

    def delay(route):
        body = route.request.post_data_json
        assert body['action'] == 'choose' and body['target'] == first
        response = route.fetch()
        assert response.status == 200
        held.append((route, response))

    with preview(p, 'late old selection must not replace a newer shop'):
        p.route(ui.BASE+'/api/npc', delay, times=1)
        scene.option(p, first, 'buy').click()
        for _ in range(100):
            if held:
                break
            p.wait_for_timeout(50)
        (route, response), = held
        old = response.json()
        assert old['target'] == first and old['branch'] == 'buy'
        current = scene.visit(p, PINK, 'buy', stand=STAND)
        revision = current['game']['contact']['revision']
        assert revision > old['revision']
        with scene.contact(p, 'choose', first) as obsolete:
            route.fulfill(response=response)
        assert obsolete.value.status == 200
        p.wait_for_timeout(500)
        scene.selected(p, PINK, 'buy', revision=revision)
        assert p.locator('#window-shop').get_attribute('data-target') == PINK
        counter.shelf(p, PINK)
        ui.shot(p, 'delayed-special-vs-pink')
    event('late response', stale=old['revision'], live=revision)


def detail(p):
    with preview(p, 'source slots and unavailable items are read-only'):
        for slot, kind in [(0, 170), (2, 8593), (5, 4368), (8, 8618), (9, 8620), (32, 806), (35, 806)]:
            tile = p.locator(f'#shop-buy button[data-slot="{slot}"][data-kind="{kind}"]')
            tile.click(button='right')
            detail = p.locator('#shop-detail')
            try:
                detail.wait_for()
                text = detail.inner_text()
                assert text
                assert f'第 {slot+1} 格' in text and re.search(rf'#{kind}(?![0-9])', text), (slot, kind)
            except Exception:
                # Preserve the original right click and its implicit scroll.
                # Capture only public shop geometry and labels after failure.
                info = tile.evaluate("""el=>{
                    const box=document.getElementById('shop-detail'),grid=document.getElementById('shop-buy');
                    const r=el.getBoundingClientRect(),mid=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                    return {rect:[r.x,r.y,r.width,r.height],hit:el.contains(mid),top:grid.scrollTop,
                        hidden:box.hidden,label:box.textContent.slice(0,100)};
                }""")
                event('detail failed', slot=slot, kind=kind, **info)
                raise
            event('detail visible', slot=slot, kind=kind, label=text.splitlines()[0][:100])
            if slot == 5:
                assert '35' in text and '60' in text
                ui.shot(p, 'sixth-original-position')
            if slot in (0, 2):
                tile.click()
                assert p.locator('#npc-quantity').is_hidden()
            assert p.locator('#buy-submit').is_disabled()
        cell = p.locator('#shop-buy button[data-slot="5"]')
        cell.click()
        p.locator('#npc-quantity input').fill('2')
        p.locator('#npc-quantity-cancel').click()
        p.locator('#npc-quantity').wait_for(state='hidden')
        assert p.locator('#buy-submit').is_disabled()


def layout(p):
    initial = p.viewport_size
    with preview(p, 'shelf and quantity dialog at three sizes'):
        for width, height in [(1024, 768), (375, 780), (1360, 920)]:
            p.set_viewport_size(dict(width=width, height=height))
            p.wait_for_timeout(200)
            tile = p.locator('#shop-buy button[data-slot="120"]')
            tile.scroll_into_view_if_needed()
            tile.click()
            p.locator('#npc-quantity').wait_for()
            result = p.locator('#npc-quantity').evaluate("""q=>{
                const test=(el)=>{
                    const r=el.getBoundingClientRect();
                    return r.x>=0 && r.y>=0 && r.right<=innerWidth+1 && r.bottom<=innerHeight+1 &&
                        r.width>0 && r.height>0 && el.contains(document.elementFromPoint(
                          r.x+r.width/2,r.y+r.height/2));
                };
                const ok=['input','#npc-quantity-accept','#npc-quantity-cancel'].map(s=>test(q.querySelector(s)));
                return {width:innerWidth,ok,usable:q.scrollWidth<=q.clientWidth+1};
            }""")
            assert result['width'] == width and result['usable'] and all(result['ok']), result
            ui.shot(p, f'last-page-{width}')
            p.locator('#npc-quantity-cancel').click()
            p.locator('#npc-quantity').wait_for(state='hidden')
            event('last page', **result)
        if p.viewport_size != initial:
            p.set_viewport_size(initial)


def two_customers(a, b):
    far(a)
    late(a)
    detail(a)
    w = state(a)
    first = counter.counter(w)
    market.basket(a, 5, 1)
    peer = scene.visit(b, PINK, 'buy', stand=STAND)
    second = counter.counter(peer)
    assert w['game']['version'] == peer['game']['version']
    assert first['quote'] != second['quote']
    assert player_cell(a) == player_cell(b) == STAND
    world.wait(a, peers=1)
    world.wait(b, peers=1)
    assert state(a)['entities'][peer['player']['id']]['cell'] == list(STAND)
    assert state(b)['entities'][w['player']['id']]['cell'] == list(STAND)
    ui.shot(a, 'two-buyers-a')
    ui.shot(b, 'two-buyers-b')
    purchase = counter.order(PINK, {5: 1})
    reject(b, 'STALE_QUOTE', **dict(second, quote=first['quote']), **purchase)
    reject(a, 'INVALID_SLOT', **first, **dict(purchase, lines=[dict(purchase['lines'][0], kind=4376)]))
    reject(a, 'PRICE_CHANGED', **first, **dict(purchase, price='34'))
    older = scene.visit(a, 'shop', 'buy')
    legacy = counter.counter(older)
    assert legacy['npc'] == '57' and len(older['game']['economy']['shop']['lines']) == 79
    assert p_empty(a, 'buy')
    reject(a, 'STALE_NPC', **first, **purchase)
    reject(a, 'NPC_REQUIRED', **dict(first, contact_revision=legacy['contact_revision']), **purchase)
    reject(a, 'STALE_QUOTE', **dict(legacy, quote=first['quote']), **counter.order('57', {66: 1}))
    scene.selected(b, PINK, 'buy', revision=second['contact_revision'])
    assert stable(peer) == stable(state(b))
    counter.buy(a, {66: 1})
    scene.selected(b, PINK, 'buy', revision=second['contact_revision'])
    counter.buy(b, {10: 2})
    assert cash(state(a)) == (965, 965) and cash(state(b)) == (900, 900)
    event('two windows', position=STAND, actors=[w['player']['id'], peer['player']['id']])
    dismiss(b)
    fresh = scene.visit(a, PINK, 'buy')
    current = counter.counter(fresh)
    assert p_empty(a, 'buy')
    # Same merchant and same assets. A fresh revision cannot revive an old quote.
    again = scene.visit(a, PINK, 'buy')
    newest = counter.counter(again)
    assert current['contact_revision'] < newest['contact_revision']
    assert current['quote'] != newest['quote']
    reject(a, 'STALE_QUOTE', **dict(newest, quote=current['quote']), **purchase)
    wallet = stable(again)
    recovered = world.offline(a, 1800)
    assert stable(state(a)) == wallet
    scene.ended(a, newest['contact_revision'])
    reject(a, 'STALE_NPC', **newest, **purchase)
    event('renewed stream', revision=newest['contact_revision'])
    # The stream can recover before the canvas has finished reloading its map.
    # Check both the returned state and the visible scene before the next click.
    assert recovered['world']['map'] == '057'
    assert recovered['world']['player']['id'] == w['player']['id']
    assert recovered['world']['player']['cell'] == list(STAND)
    world.wait(a, player=w['player']['id'], map='057', cell=','.join(map(str, STAND)),
               entry=recovered['entry_generation'], moving='false', peers=1)
    scene.visit(a, PINK, 'buy')
    counter.buy(a, {5: 1}, lost=True)
    assert stack(state(a), 4368, True)['qty'] == 2


def p_empty(p, branch):
    return p.locator('#'+branch+'-submit').is_disabled() and p.locator(
        f'#shop-{branch} input').evaluate_all("ns=>ns.length>0&&ns.every(n=>!n.value||n.value==='0')")


def town_shopping(a, b):
    two_customers(a, b)
    for number, amounts in [(9, {44: 1, 45: 1}), (32, {120: 1})]:
        npc = f'merchant:{number}'
        scene.visit(a, npc, 'buy')
        counter.shelf(a, npc)
        if number == 32:
            layout(a)
        counter.buy(a, amounts)
    assert cash(state(a)) == (670, 670)
    expensive = scene.visit(a, 'merchant:10', 'buy')
    counter.shelf(a, 'merchant:10')
    reject(a, 'INSUFFICIENT_GOLD', **counter.counter(expensive), **counter.order('merchant:10', {60: 1}))
    for number in (80, 77):
        npc = f'merchant:{number}'
        scene.visit(a, npc, 'buy')
        counter.shelf(a, npc)
        assert a.locator('#buy-submit').is_disabled()
        ui.shot(a, 'directory-' + str(number))
    dismiss(a)
    w = scene.visit(b, 'merchant:33', 'buy')
    counter.shelf(b, 'merchant:33')
    req = dict(action='buy', lines=[dict(slot=31, kind=250, qty=2, price='250')], price='500')
    reject(b, 'INVALID_AMOUNT', **counter.counter(w), **req)
    counter.buy(b, {31: 1})
    scene.visit(b, 'merchant:57', 'buy')
    counter.shelf(b, 'merchant:57')
    counter.insufficient_tube(b, 62)
    assert cash(state(b)) == (650, 650)
    dismiss(b)
