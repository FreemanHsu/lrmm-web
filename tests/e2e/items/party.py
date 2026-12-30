"""S18B. Fresh twin browsers: ground, ownership, shared kills and timed ticket."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tests.e2e.items import barter, exchange, field, medicine
from tests.e2e.items.controls import (
    available, bag, begin, cash, count, event, finish, petmap, player, reject,
    rendered, restart, social, stable, stack, state, submit, ui, world,
)
from tests.e2e.party import browser as team
from tests.e2e.windows import dismiss


def race(pages, fight, uid):
    a,b = pages
    row = fight['ground'][uid]
    for p in pages:
        field.select_drop(p,uid,row)
    # Wait until the owner's protection actually ends. Another player's
    # automation must leave a public, still-live drop on the ground.
    option = b.locator(f'#drop-list option[value="{uid}"][data-locked=false]')
    option.wait_for(state='attached',timeout=40000)
    assert row['expires']-row['protected'] == 90000
    initial = bag(state(b))
    submit(b,'game-auto',action='auto')
    b.wait_for_timeout(1300)
    after = state(b)
    assert after['game']['auto'] and bag(after) == initial and option.count() == 1
    submit(b,'game-auto',action='auto')
    ui.shot(b,'public-still-manual')
    before = [state(p) for p in pages]
    assert all(not w['game']['auto'] for w in before)
    held = []
    url = ui.BASE+'/api/game'
    for p in pages:
        assert p.locator('#drop-list').input_value() == uid
        p.route(url,lambda route: held.append(route),times=1)
    # Both requests originate from real clicks on this very drop. Hold
    # delivery until both browsers have committed to their selection.
    with a.expect_response(url) as first, b.expect_response(url) as second:
        for p in pages:
            with p.expect_request(url):
                p.locator('#drop-pickup').click()
        a.wait_for_timeout(100)
        assert len(held) == 2
        for route in held:
            body = route.request.post_data_json
            assert body['action'] == 'pickup' and body['target'] == uid
            route.continue_()
    responses = [first.value,second.value]
    statuses = [r.status for r in responses]
    assert sorted(statuses) == [200,409], statuses
    winner = statuses.index(200)
    result = responses[winner].json()
    assert result['request_id'] == responses[winner].request.post_data_json['request_id']
    assert responses[1-winner].json() == dict(code='DROP_GONE',committed=False)
    rendered(pages[winner],result['version'])
    for p in pages:
        p.locator(f'#drop-list option[value="{uid}"]').wait_for(state='detached')
    field.collected(pages[winner],before[winner],fight,uid,result['version'],race=True)
    assert stable(before[1-winner]) == stable(state(pages[1-winner]))
    assert sum(count(state(p),376) for p in pages) == 3
    event('public race', drop=uid, statuses=statuses, winner=winner)


def ground(pages, route):
    a,b = pages
    one = route.hunt(pages,'003',5,budget=3)
    uid, = field.by_kind(one,376)
    for p in pages:
        field.select_drop(p,uid,one['ground'][uid])
    assert len(bag(state(a))) == 80 and not count(state(a),376)
    submit(b,'drop-pickup',action='pickup',target=uid,denied='PROTECTED')
    submit(a,'drop-pickup',action='pickup',target=uid,denied='FULL')
    assert any(d['id']==uid for d in state(a)['drops'])
    exchange.merge_one(a)
    item = field.collect(a,one,uid,replay=True)
    assert len(bag(state(a))) == 80 and bag(state(a))[item]['qty'] == 1
    two = route.hunt(pages,'003',5,budget=3)
    uid, = field.by_kind(two,376)
    assert field.collect(a,two,uid) == item
    assert len(bag(state(a))) == 80 and bag(state(a))[item]['qty'] == 2
    exchange.compact(a)
    three = route.hunt(pages,'003',5,budget=3)
    uid, = field.by_kind(three,376)
    race(pages,three,uid)


def rabbits(pages, route):
    a,b = pages
    tame, = petmap(state(a))
    peer, = petmap(state(b))
    got = {}
    # Do not count any unclaimed low-grade bottle from #5.
    for _ in range(260):
        fight = route.hunt([a],'003',85,budget=260)
        for k in (4367,4375,100085):
            hits = field.by_kind(fight,k)
            if hits and k not in got:
                uid, = hits
                got[k] = field.collect(a,fight,uid,replay=(k==100085))
        if fight['n'] == 15:
            assert 100085 in got, 'core pity exceeded'
        if len(got) == 3 and available(state(a)) >= 73:
            break
    assert set(got) == {4367,4375,100085}
    w = state(a)
    assert stack(w,4367,False)['id'] == got[4367] and stack(w,4375,False)['id'] == got[4375]
    assert stack(w,4367,False)['qty'] == stack(w,4375,False)['qty'] == 1
    reject(a,'INVALID_TARGET',action='pet_scroll',target=peer,other=stack(w,8115,True)['id'])
    medicine.revive(a,tame,got[100085])
    event('003 rabbit samples', sources=got, trials=route.trials['003',85])
    # Reserve transferable GP independently; neither later ticket luck
    # nor an ungrouped last hit should decide whether the trade is possible.
    budget = route.trials['003',85]+7
    for _ in range(7):
        if available(state(b)) >= 86:
            break
        route.hunt([b],'003',85,budget=budget)
    assert available(state(a)) >= 73 and available(state(b)) >= 86
    return got


def one_owner(pages, route):
    assert all(not social.view(p)['team'] for p in pages)
    for _ in range(6):
        fight = route.hunt(pages,'023',197,budget=6,together=True)
        assert len(fight['eligible']) == 1 and len(fight['orders']) == 2
        if all(fight['hits'].values()):
            event('independent hits, one settlement', kill=fight['kill'], owner=fight['eligible'][0])
            return
    raise AssertionError('no ungrouped contest with two positive hits')


def tickets(pages, route):
    a,b = pages
    ids = [world.state(p)['player'] for p in pages]
    for p in pages:
        dismiss(p)
    team.act(a,'create')
    group = social.view(a)['party']['id']
    assert group
    assert team.check_roster(a,ids[:1],ids[0],group)['mode'] == 'round'
    team.check_roster(b,[])
    team.join(a,b,ids[1])

    def roster(mode):
        parties = [team.check_roster(p,ids,ids[0],group) for p in pages]
        assert parties[0]['version'] == parties[1]['version']
        assert all(party['mode'] == mode for party in parties)
        for p in pages:
            team.close(p)
        return parties[0]

    # One close spectator has no contribution and cannot receive a share.
    initial = roster('round')
    spectator = route.hunt(pages,'023',125,budget=321,party=initial)
    assert spectator['eligible'] == ids[:1] and not spectator['hits'][ids[1]]
    assert all(d['owner']==ids[0] for d in spectator['ground'].values())
    for _ in range(20):
        fight = route.hunt(pages,'023',125,budget=321,party=initial,together=True)
        if len(fight['eligible']) == 2:
            break
    assert len(fight['eligible']) == 2, 'no eligible pair in round mode'
    event('round witness', kill=fight['kill'], revision=initial['version'])
    team.act(a,'mode',mode='random')
    random = roster('random')
    assert random['version'] > initial['version']
    # The specific acceptance sample is a shared 023/125 ticket with the
    # equipment mode set to random. Earlier drops stay separately accounted.
    for n in range(1,301):
        fight = route.hunt(pages,'023',125,budget=321,party=random,together=True)
        hits = field.by_kind(fight,8178)
        if len(fight['eligible']) != 2 or not hits:
            continue
        uid, = hits
        owner = ids.index(fight['ground'][uid]['owner'])
        ticket = field.collect(pages[owner],fight,uid,replay=True)
        assert not count(state(pages[1-owner]),8178)
        event('eligible ticket', owner=ids[owner], roll=n, item=ticket, kill=fight['kill'])
        break
    else:
        raise AssertionError('no jointly eligible 8178 in 300 random-mode hunts')
    for p in pages:
        dismiss(p)
    team.act(b,'leave')
    team.act(a,'leave')
    for p in pages:
        team.check_roster(p,[])
        team.close(p)
    return pages[owner], ticket


def run(browser):
    route = field.Field(begin('party'))
    observers = route.observers
    pages = [player(browser,i,rabbit=True,observers=observers) for i in range(2)]
    a,b = pages
    assert a.context != b.context and world.state(a)['player'] != world.state(b)['player']
    exchange.buy(a,{4:1,66:1},bound=True)
    exchange.buy(b,{66:1},bound=True)
    assert cash(state(a)) == (905,905) and cash(state(b)) == (965,965)
    exchange.full(a)
    field.travel(pages,'003')
    ground(pages,route)
    natural = rabbits(pages,route)
    field.travel(pages,'006','023')
    one_owner(pages,route)
    owner, ticket = tickets(pages,route)
    for observer in observers.values():
        observer.close()
    expires = barter.valid_pass(owner,ticket,stage='caught')
    for p in pages:
        medicine.home(p)
    receipt = barter.exchange_items(pages,owner,ticket,natural)
    barter.park_ticket(owner,ticket,expires)
    restart(pages)
    barter.recover(pages,owner,ticket,expires,receipt)
    finish(pages)


if __name__ == '__main__':
    world.main(run)
