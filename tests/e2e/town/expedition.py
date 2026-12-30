"""Two independent 003 hunts. The second hero uses three collected shards only."""
import json

from tests.e2e.items import field, medicine
from tests.e2e.items.browser import strength
from tests.e2e.items.controls import (
    ROOT, available, bag, battle, cash, charge, event, petmap, preview, reject,
    stack, state, ui, world,
)
from tests.e2e.town import counter, scene
from tests.e2e.windows import dismiss


def sources(sites):
    catalog = json.loads((ROOT/'server/content/v010.json').read_bytes())['catalog']
    pets = catalog['companions']
    assert [2, 85, 53, 0, 0, 100] in pets['recipes']
    assert pets['cores']['2'] == pets['cores']['85'] == [80, 15]
    rows = [r for r in catalog['encounters'] if (r['Zone'], r['Kind']) == ('003', 2)]
    assert len(rows) == len({tuple(r['Cell']) for r in rows}) == 30
    assert all((r['Level'], r['XP'], r['GP'], r['Drops']) == (1, 1, 5, [[4367, 8], [4375, 4]]) for r in rows)
    sites['003', 2] = [tuple(r['Cell']) for r in rows]
    quest, = [q for q in catalog['quests'] if q['id'] == 401]
    assert quest['materials'] == [[], [[376, 1]]] and quest['xp'] == 12 and not quest['repeat']


def hunt(p, sites, seen, kind):
    goal, limit = (376, 20) if kind == 5 else (100000 + kind, 15)
    collected = []
    for n in range(1, limit+1):
        event('attempt', zone='003', kind=kind, n=n, budget=limit)
        strength(p)
        dismiss(p)
        hp, cap = battle.health(p)
        if hp*5 < cap*4:
            battle.rest(p)
        enemy = field.locate([p], sites, '003', kind)
        field.lock(p, kind, enemy, 'all')
        before = state(p)
        cid = before['player']['id']
        assert before['map'] == '003' and not before['game']['auto'] and not before['game']['rest']
        assert not any(pet['place'] == 'team' for pet in petmap(before).values())
        assert not {d['id'] for d in before['drops']} - seen
        order = field.attack(p, kind, enemy, 'all')
        field.watch([p], kind, enemy, '003', 'all', [p])
        after = state(p)
        assert after['map'] == '003' and after['player']['id'] == cid
        assert cash(after) == (cash(before)[0] + (14 if kind == 85 else 10), cash(before)[1])
        assert bag(after) == bag(before) and set(petmap(after)) == set(petmap(before))
        xp = int(after['player']['experience']) - int(before['player']['experience'])
        assert xp > 0
        ground = field.new_drops([p], {p: after}, seen)
        event('hunt', cid=cid, kind=kind, n=n, kill=enemy, order=order,
              xp=xp, ground=ground, version=after['game']['version'])
        fight = world.events[-1]
        targets = field.by_kind(fight, goal)
        assert len(targets) == 1 if kind == 5 else len(targets) <= 1
        if targets and len(collected) < (3 if kind == 5 else 1):
            collected.append(field.collect(p, fight, targets[0], replay=True))
        if kind == 5:
            if n == limit:
                assert len(collected) == 3 and len(set(collected)) == 1
                assert stack(state(p), 376, False)['qty'] == 3
                return collected[0]
        elif collected and (kind == 2 or available(after) >= 210):
            pet = petmap(state(p))[collected[0]]
            assert pet['kind'] == kind and pet['petrified'] and not pet.get('bound')
            return collected[0]
    raise AssertionError(('core or GP budget exhausted', kind, limit))


def read(p):
    w = scene.visit(p, 'assistant', 'pet')
    assert not w['game']['pets']['books'][0]['read']
    p.locator('#pet-books').click()
    p.locator('#dex-volumes').select_option('0')
    scene.write(p, 'dex-read', action='pet_read', target='0')
    assert state(p)['game']['pets']['books'][0]['read']
    dismiss(p)


def wake(p, npc, uid):
    w = scene.visit(p, npc, 'pet')
    c = w['game']['contact']
    assert w['game']['pets']['near'] and petmap(w)[uid]['petrified']
    reject(p, 'PRICE_CHANGED', action='pet_revive', target=uid,
           price='29', contact_revision=c['revision'])
    p.locator('#pet-list').select_option(uid)
    ui.shot(p, npc.replace(':', '-') + '-revive')
    receipt = scene.write(p, 'pet-revive', action='pet_revive', target=uid,
                          price='30', proof=dict(item=uid))
    after = state(p)
    charge(w, after, receipt, -30, 0)
    awake = petmap(after)[uid]
    assert not awake.get('bound') and not awake.get('petrified')
    assert awake['hp'] == awake['max_hp'] and awake['mp'] == awake['max_mp']
    assert bag(w) == bag(after)
    return c['revision']


def fuse(p, main, sub, earlier):
    for turn in (1, 2, 3):
        w = state(p)
        assert set(petmap(w)) == {main, sub}
        q, = [q for q in w['game']['pets']['previews'] if (q['main'], q['sub']) == (main, sub)]
        fee = 100 if turn == 1 else 25
        assert q['allowed'] and q['kind'] == 53 and q['cost'] == fee and q['misses'] == turn-1
        assert not q['prior_bound'] and not q['bound'] and q['guaranteed'] == (turn == 3)
        p.locator('#pet-main').select_option(main)
        p.locator('#pet-sub').select_option(sub)
        assert p.locator('#pet-book').input_value() == ''
        req = dict(action='pet_mix', target=main, other=sub, amount=q['rate_bp'],
                   price=str(fee), confirm=True)
        if turn == 1:
            assert req['amount'] == 4000
            reject(p, 'STALE_NPC', contact_revision=earlier, **req)
            with preview(p, 'cancel the first unbound mix'):
                p.locator('#pet-mix').click()
                assert '40%' in p.locator('#pet-review-detail').inner_text()
                p.locator('#pet-cancel').click()
        p.locator('#pet-mix').click()
        assert str(fee) + ' GP' in p.locator('#pet-review-detail').inner_text()
        ui.shot(p, f'free-mix-{turn}')

        def proof(now):
            born = set(petmap(now)) - {main, sub}
            assert len(born) <= 1
            return dict(turn=turn, parents=[main, sub], success=bool(born),
                        product=next(iter(born), ''), rate=q['rate_bp'])

        receipt = scene.write(p, 'pet-confirm', lost=turn == 1, proof=proof, **req)
        now = state(p)
        charge(w, now, receipt, -fee, 0)
        assert bag(w) == bag(now) and stack(now, 3316, True)['qty'] == 1
        if len(petmap(now)) == 1:
            product, = petmap(now).values()
            assert product['kind'] == 53 and not product.get('bound') and product['place'] == 'pocket'
            ui.shot(p, 'unbound-product')
            return product['id']
        assert petmap(now) == petmap(w) and turn < 3
    raise AssertionError('missing guaranteed fusion')


def warehouse(p, product):
    # 70,85 has a short screen distance from the old counter but needs four legal steps.
    at_edge = scene.visit(p, 'storage', 'storage', stand=(70, 85), near=False)
    assert not at_edge['game']['economy']['storage']['near']
    w = scene.visit(p, 'storage', 'storage')
    assert w['game']['economy']['storage']['near']
    counter.tabs(p)
    item = stack(w, 434, True)['id']
    counter.store(p, item)
    counter.coins(p, 17)
    p.locator('#vault-pets').click()
    for side, place in [('right', 'vault'), ('left', 'pocket')]:
        before = state(p)
        control = f'vault-{side} button[data-id="{product}"]'
        p.locator('#'+control).wait_for()
        scene.write(p, control, action='pet_'+place, target=product, slot=0, proof=dict(item=product))
        now = state(p)
        assert bag(now) == bag(before) and cash(now) == cash(before)
        assert petmap(now)[product] == dict(petmap(before)[product], place=place, slot=0)
        ui.shot(p, 'new-pet-' + place)
    p.locator('#vault-items').click()
    counter.coins(p, 17, take=True)
    counter.store(p, item, take=True)
    final = state(p)
    assert cash(final) == cash(w) and not bag(final, vault=True) and bag(final)[item]['kind'] == 434
    dismiss(p)


def pets(p, sites, seen):
    read(p)
    field.travel([p], '003')
    main = hunt(p, sites, seen, 2)
    sub = hunt(p, sites, seen, 85)
    medicine.home(p)
    assert available(state(p)) >= 210
    rev = wake(p, 'mixer:16', main)
    assert wake(p, 'mixer:17', sub) > rev
    product = fuse(p, main, sub, rev)
    warehouse(p, product)


def lamp(p, *, finish=False):
    w = scene.visit(p, 'quest:401', 'quest')
    assert p.locator('#quest-list').input_value() == '401'
    op = 'quest_finish' if finish else 'quest_start'
    scene.write(p, 'quest-submit', action=op, target='401', lost=finish)
    now = state(p)
    assert cash(now) == cash(w)
    expected = bag(w)
    if finish:
        assert int(now['player']['experience']) == int(w['player']['experience']) + 12
        expected.pop(stack(w, 376, False)['id'])
        assert now['game']['grants']['quest:401']
    assert expected == bag(now)
    dismiss(p)


def quote(p, npc):
    w = scene.visit(p, npc, 'workshop')
    with p.expect_response(lambda r: r.url.split('?')[0] == ui.BASE+'/api/workshop') as got:
        p.locator('#work-refresh').click()
    assert got.value.status == 200
    q = got.value.json()
    assert q['npc'] == npc and q['revision'] == w['game']['contact']['revision'] and q['near']
    recipe = q['craft']['250']
    assert recipe['fee'] == 51 and recipe['needs'] == [[376, 2]]
    assert not recipe['code'] and not recipe['bound'] and recipe['chance'] == 100
    p.locator('#work-choice').select_option('250')
    text = p.locator('#work-preview').inner_text()
    assert '51 GP' in text and '100%' in text
    return q


def craft(p):
    first = quote(p, 'merchant:80')
    with preview(p, 'change desk without paying the first workshop'):
        p.locator('#work-review').click()
        p.locator('#work-cancel').click()
    q = quote(p, 'maker:48')
    assert not q['enhance']
    w = state(p)
    fields = dict(action='craft', npc='maker:48', target='250', price='51', amount=0, confirm=True)
    assert q['quote'] != first['quote']
    reject(p, 'STALE_QUOTE', quote=first['quote'], contact_revision=q['revision'], **fields)
    p.locator('#work-review').click()
    ui.shot(p, 'make-second-shoes')
    ack = scene.write(p, 'work-confirm', **fields)
    now = state(p)
    charge(w, now, ack, -51, 0)
    assert stack(now, 250, True) == stack(w, 250, True)
    assert stack(now, 250, False)['id'] != stack(w, 250, True)['id']
    assert stack(now, 376, False)['qty'] == 1
    dismiss(p)


def shards(p, sites, seen):
    lamp(p)
    field.travel([p], '003')
    hunt(p, sites, seen, 5)
    medicine.home(p)
    assert available(state(p)) == 200
    for num, slot in [(57, 62), (91, 13), (90, 10)]:
        target = f'merchant:{num}'
        scene.visit(p, target, 'buy')
        counter.shelf(p, target)
        counter.buy(p, {slot: 1})
    counter.resale(p)
    craft(p)
    lamp(p, finish=True)
    w = state(p)
    assert cash(w) == (713, 655) and available(w) == 58
    assert stack(w, 5415, False)['qty'] == stack(w, 4376, True)['qty'] == 1
