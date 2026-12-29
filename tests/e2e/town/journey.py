"""S19B. A fresh traveller sets a home, falls in 238, then links five vaults."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tests.e2e.campaign.maps import ZONES
from tests.e2e.items import field, medicine
from tests.e2e.items.controls import (
    bag, begin, cash, charge, consumed, count, event, petmap, player, preview, reject,
    select_item, snapshot, stack, state, submit, ui, world,
)
from tests.e2e.town import checks, counter, recovery, scene
from tests.e2e.windows import dismiss, expose, player_cell, walk_to


# These are the published arrivals, not the service's clickable foot or its
# approach tile. 111's travel station and its revival cell differ by two.
GUIDES = {
    (283, '111'): ('057', 2, [131, 114], 254),
    (283, '091'): ('057', 4, [135, 130], 254),
    (282, '067'): ('091', 3, [137, 104], 254),
    (236, '057'): ('238', 4, [156, 101], 253),
}
# Intermediate cells keep all equal-cost shortest paths outside the initial
# sight radius plus four roaming tiles. Every actual gate is selected by the UI.
WAYPOINTS = {
    '052': [(201, 146), (141, 86)],
    '050': [(115, 184), (124, 175), (216, 87)],
    '066': [(119, 114)],
}
GATES = {
    '057': ('003', [24, 182], 103), '003': ('017', [34, 136], 102),
    '017': ('059', [74, 229], 102), '059': ('023', [222, 64], 101),
    '023': ('014', [151, 221], 103), '014': ('025', [162, 225], 103),
    '025': ('063', [221, 188], 101), '063': ('052', [228, 162], 101),
    '052': ('050', [81, 231], 102), '050': ('066', [41, 212], 102),
    '066': ('060', [36, 98], 102),
}


def sources():
    for (number, dest), (origin, choice, cell, layer) in GUIDES.items():
        npc = scene.people()['guide:' + str(number)]
        route, = [d for d in npc['choices'] if d['map'] == dest]
        assert npc['map'] == origin and not npc.get('item')
        assert (route['choice'], route['cell'], route['layer']) == (choice, cell, layer)
    for src, (dest, cell, layer) in GATES.items():
        assert any(g['to'] == dest and g['arrival'] == dict(map=dest, layer=layer, cell=cell)
                   for g in ZONES[src]['portals'])
    catalog = json.loads((ROOT/'server/content/v010.json').read_bytes())['catalog']
    mob, = [r for r in catalog['encounters'] if (r['Zone'], r['Kind']) == ('238', 384)]
    assert (mob['Cell'], mob['Layer'], mob['Level'], mob['HP']) == ([84, 100], 254, 130, 17066)
    event('routes', ordinary=len(GATES), guides=len(GUIDES), enemy=[384, 130, 17066])


def position(w):
    pl = w['player']
    assert pl['map'] == w['map']
    return dict(map=w['map'], cell=pl['cell'], layer=pl['entry_layer'])


def arrive(p, expected, previous):
    world.wait(p, map=expected['map'], cell=','.join(map(str, expected['cell'])),
               layer=str(expected['layer']), moving='false')
    s = snapshot(p)
    assert s['entry_generation'] == previous['entry_generation'] + 1
    now, old = s['world'], previous['world']
    assert position(now) == expected
    assert now['player']['id'] == old['player']['id']
    assert now['game']['home'] == old['game']['home']
    assert not now['game']['contact'] and not now['game']['economy'].get('counter')
    event('arrived', origin=old['map'], arrival=expected, home=now['game']['home'])
    return now


def cancel(p, target, rev):
    with scene.contact(p, 'close', target) as closed:
        p.locator('#town-cancel').click()
    assert closed.value.status == 200 and closed.value.json()['closed']
    p.locator('#window-npc').wait_for(state='hidden')
    scene.ended(p, rev)


def journey(p, number, dest, *, cancel_only=False):
    origin, _, cell, layer = GUIDES[number, dest]
    npc, branch = f'guide:{number}', 'to:' + dest
    fields = dict(action='journey', npc=npc, target=dest, price='0', key='', confirm=True)
    w = scene.visit(p, npc, branch)
    assert w['map'] == origin and w['player']['level'] == 1
    rev = w['game']['contact']['revision']
    with preview(p, 'cancel ' + npc + ' to ' + dest):
        p.locator('#journey-submit:enabled').wait_for()
        assert dest in p.locator('#npc-text').inner_text()
        ui.shot(p, f'guide-{number}-{dest}')
        cancel(p, npc, rev)
    reject(p, 'STALE_NPC', contact_revision=rev, **fields)
    if cancel_only:
        return
    w = scene.visit(p, npc, branch)
    revision = w['game']['contact']['revision']
    assert revision > rev
    reject(p, 'PRICE_CHANGED', contact_revision=revision, **dict(fields, price='1'))
    reject(p, 'CONFIRM_PASSAGE', contact_revision=revision, **dict(fields, confirm=False))
    before = snapshot(p)
    ack = scene.write(p, 'journey-submit', proof=dict(destination=dest), lost=dest == '111', **fields)
    now = arrive(p, dict(map=dest, cell=cell, layer=layer), before)
    assert dest in ack['result'] and '免费' in ack['result']
    assert cash(w) == cash(now) and bag(w) == bag(now) and bag(w, vault=True) == bag(now, vault=True)
    assert petmap(w) == petmap(now)
    ui.shot(p, 'arrive-' + dest)


def set_home(p, number, home, *, same=False):
    npc = f'home:{number}'
    w = scene.visit(p, npc, 'home')
    old = w['game']['home']
    rev = w['game']['contact']['revision']
    fields = dict(action='set_home', npc=npc, target=home['map'], confirm=True)
    assert (old == home) == same and w['map'] == home['map']
    text = p.locator('#npc-text').inner_text()
    assert old['map'] in text and home['map'] in text
    ui.shot(p, f'home-{number}-offer')
    if same:
        reject(p, 'SAME_HOME', contact_revision=rev, **fields)
        cancel(p, npc, rev)
        return
    with preview(p, 'cancel home ' + npc):
        cancel(p, npc, rev)
    assert state(p)['game']['home'] == old
    reject(p, 'STALE_NPC', contact_revision=rev, **fields)
    selected = scene.visit(p, npc, 'home')
    current = selected['game']['contact']['revision']
    reject(p, 'CONFIRM_HOME', contact_revision=current, **dict(fields, confirm=False))
    before = snapshot(p)
    ack = scene.write(p, 'set-home-submit', proof=dict(destination=home['map']), lost=number == 75, **fields)
    after = snapshot(p)
    now = after['world']
    assert before['entry_generation'] == after['entry_generation']
    assert position(w) == position(now) and now['game']['home'] == home
    assert cash(w) == cash(now) and bag(w) == bag(now)
    assert home['map'] in ack['result']
    ui.shot(p, f'home-{number}-set')


def scroll(p, kind, expected):
    dismiss(p)
    w = state(p)
    row = stack(w, kind, True)
    uid = row['id']
    assert expected == (checks.DEFAULT if kind == 431 else w['game']['home'])
    assert position(w) != expected
    select_item(p, uid)
    fields = dict(action='use', target=uid)
    control = 'item-use'
    if kind == 8593:
        reject(p, 'CONFIRM_RETURN', **fields)
        label = expected['map'] + '（%d,%d）' % tuple(expected['cell'])
        medicine.review(p, row, label, cancel=True)
        medicine.review(p, row, label)
        control = 'item-confirm'
        fields['confirm'] = True
    before = snapshot(p)
    ack = submit(p, control, replay=True, **fields)
    now = arrive(p, expected, before)
    consumed(w, now, uid, ack)
    if kind == 8593:
        reject(p, 'ALREADY_HOME', **fields)
    ui.shot(p, f'scroll-{kind}-{w["map"]}-{now["map"]}')
    dismiss(p)


def station(p, dest):
    w = scene.visit(p, 'travel', 'travel')
    src = w['map']
    cost = 40 if src == '057' else 0
    assert dest in ZONES[src]['travel']
    p.locator('#travel-list').select_option(dest)
    before = snapshot(p)
    ack = scene.write(p, 'travel-submit', action='travel', target=dest,
                      price=str(cost), proof=dict(destination=dest))
    now = arrive(p, ZONES[dest]['stop'], before)
    assert bag(w) == bag(now) and bag(w, vault=True) == bag(now, vault=True)
    if cost:
        charge(w, now, ack, -cost, -cost)
    else:
        assert cash(now) == cash(w)


def gate(p, src):
    dest, cell, layer = GATES[src]
    w = state(p)
    assert w['map'] == src and not w['game']['target']
    for x, y in WAYPOINTS.get(src, ()):
        walk_to(p, (x, y))
        waypoint = state(p)
        assert waypoint['map'] == src and waypoint['player']['stats']['hp'] == w['player']['stats']['hp']
        event('safe approach', zone=src, cell=[x, y])
    before = snapshot(p)
    field.travel([p], dest)
    after = arrive(p, dict(map=dest, cell=cell, layer=layer), before)
    assert after['game']['version'] == w['game']['version']
    assert after['player']['stats'] == w['player']['stats'] and bag(after) == bag(w)


def defeat(p):
    """Lock and order one real enemy. A map change by itself does not prove death."""
    dismiss(p)
    walk_to(p, (93, 99))
    sites = {('238', 384): [(84, 100)]}
    enemy = field.locate([p], sites, '238', 384)
    field.lock(p, 384, enemy, 'all')
    before = snapshot(p)
    w = before['world']
    assert w['map'] == '238' and not w['game']['auto'] and not petmap(w)
    assert w['game']['home'] == checks.SNOW
    monster, = [m for m in w['monsters'] if m['id'] == enemy]
    assert monster['kind'] == 384 and monster['hp'] == monster['max_hp'] == 17066
    ui.shot(p, 'attack-384')
    order = field.attack(p, 384, enemy, 'all')
    now = arrive(p, checks.SNOW, before)
    version = now['game']['version']
    assert version > order and not now['game']['target']
    assert now['player']['stats']['hp'] == now['game']['max_hp']
    assert now['player']['stats']['mp'] == now['game']['max_mp']
    assert now['player']['experience'] == w['player']['experience']
    assert bag(w) == bag(now) and bag(w, vault=True) == bag(now, vault=True)
    assert cash(w) == (940, 940)
    charge(w, now, dict(version=version), -30, -30)
    ui.shot(p, 'snow-revival')
    expose(p, '#combat-log')
    text = p.locator('#combat-log div').first.inner_text()
    assert '复活' in text and '30 GP' in text
    ui.shot(p, 'snow-revival-fee')
    event('defeat', cid=w['player']['id'], order=order, kind=384, enemy=enemy, version=version,
          origin='238', arrival=position(now), before=cash(w)[0], after=cash(now)[0], result=text)
    dismiss(p)


def snow(p):
    journey(p, 283, '111')
    set_home(p, 75, checks.SNOW)
    set_home(p, 75, checks.SNOW, same=True)
    scroll(p, 8593, checks.SNOW)
    scroll(p, 431, checks.DEFAULT)
    assert state(p)['game']['home'] == checks.SNOW
    scroll(p, 8593, checks.SNOW)
    w = scene.visit(p, 'clerk:89', 'storage')
    counter.tabs(p)
    book = stack(w, 3316, True)['id']
    counter.store(p, book, lost=True)
    counter.coins(p, 13)
    station(p, '057')
    station(p, '091')
    station(p, '238')
    scene.visit(p, 'merchant:68', 'buy')
    counter.shelf(p, 'merchant:68')
    counter.buy(p, {6: 1})
    w = scene.visit(p, 'mixer:27', 'pet')
    assert w['game']['pets']['near'] and not w['game']['pets']['books'][0]['read']
    p.locator('#pet-books').click()
    p.locator('#dex-volumes').select_option('0')
    scene.write(p, 'dex-read', action='pet_read', target='0')
    assert state(p)['game']['pets']['books'][0]['read']
    ui.shot(p, 'ruins-assistant')
    journey(p, 236, '057', cancel_only=True)
    defeat(p)
    recovery.restart([p], 'snow')
    w = state(p)
    assert position(w) == w['game']['home'] == checks.SNOW
    assert stack(w, 3316, True, vault=True)['id'] == book
    assert w['game']['economy']['bound_bank'] == 13
    assert count(w, 8593, True) == 97 and not count(w, 431)
    return book


def equal_price(p):
    """Both counters appear as 58 historically. Both prices are 100, but the goods differ."""
    scene.visit(p, 'shop', 'buy')
    old = counter.buy(p, {5: 1})
    w = scene.visit(p, 'shop', 'buy')
    legacy = counter.counter(w)
    expiry = w['game']['economy']['shop']['expires']
    assert w['game']['version'] == old['game']['version']
    fresh = scene.visit(p, 'merchant:58', 'buy')
    c = counter.counter(fresh)
    assert expiry > fresh['game']['economy']['now_ms']
    assert fresh['game']['version'] == old['game']['version']
    request = counter.order(c['npc'], {5: 1})
    reject(p, 'STALE_QUOTE', **dict(c, quote=legacy['quote']), **request)
    reject(p, 'INVALID_SLOT', **c, **dict(request, lines=[dict(request['lines'][0], kind=1330)]))
    counter.shelf(p, c['npc'])
    counter.insufficient_tube(p, 5, 24)
    scene.visit(p, 'merchant:58', 'buy')
    w = counter.buy(p, {5: 1, 12: 1, 41: 1})
    assert count(w, 1330, True) == count(w, 808, True) == 1
    assert count(w, 4366, True) == 3
    event('same price different goods', zone='059', price=100, slot=5, items=[1330, 808])


def shared_stand(p):
    w = scene.visit(p, 'merchant:12', 'buy')
    before = counter.counter(w)
    assert player_cell(p) == (97, 172)
    other = scene.visit(p, 'merchant:30', 'buy')
    assert player_cell(p) == (97, 172)
    assert w['game']['version'] == other['game']['version']
    current = counter.counter(other)
    line = dict(slot=5, kind=248, price='5000', qty=1)
    req = dict(action='buy', price='5000', lines=[line])
    reject(p, 'STALE_NPC', **before, **dict(req, lines=[dict(line, kind=208)]))
    reject(p, 'STALE_QUOTE', **dict(current, quote=before['quote']), **req)
    reject(p, 'INVALID_SLOT', **current, **dict(req, lines=[dict(line, kind=208)]))
    reject(p, 'INSUFFICIENT_GOLD', **current, **req)
    event('same stand', zone='060', slot=5, price=5000, goods=[208, 248])
    ui.shot(p, 'two-weapons-counters')


def regional(p, number):
    target = f'merchant:{number}'
    scene.visit(p, target, 'buy')
    counter.shelf(p, target)
    counter.buy(p, {4: 1})


def relay(p, book, clerk):
    w = scene.visit(p, f'clerk:{clerk}', 'storage')
    assert stack(w, 3316, True, vault=True)['id'] == book
    counter.store(p, book, take=True)
    if clerk == 85:
        counter.coins(p, 13, take=True)
    if clerk != 88:
        counter.store(p, book)
    dismiss(p)


def route(p, book):
    station(p, '057')
    set_home(p, 2, checks.DEFAULT)
    set_home(p, 3, checks.DEFAULT, same=True)
    for zone in ('057', '003', '017'):
        gate(p, zone)
    equal_price(p)
    relay(p, book, 85)
    for zone in ('059', '023', '014', '025'):
        gate(p, zone)
    regional(p, 60)
    relay(p, book, 87)
    for zone in ('063', '052', '050', '066'):
        gate(p, zone)
    shared_stand(p)
    regional(p, 59)
    relay(p, book, 86)
    scroll(p, 8593, checks.DEFAULT)
    journey(p, 283, '091')
    journey(p, 282, '067')
    regional(p, 61)
    relay(p, book, 88)
    scroll(p, 8593, checks.DEFAULT)
    w = state(p)
    assert position(w) == w['game']['home'] == checks.DEFAULT
    assert not bag(w, vault=True) and not w['game']['economy']['bound_bank']
    assert stack(w, 3316, True)['id'] == book
    assert count(w, 8593, True) == 95 and not count(w, 431)
    assert count(w, 4366, True) == 5 and count(w, 4368, True) == 1
    assert cash(w) == (660, 660)
    recovery.restart([p], 'route')


def run(browser):
    begin('s19b')
    sources()
    p = player(browser, 0, rabbit=False)
    assert position(state(p)) == checks.DEFAULT
    book = snow(p)
    route(p, book)


if __name__ == '__main__':
    world.main(run)
