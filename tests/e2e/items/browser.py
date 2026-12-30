"""S18. One new hero, real medicine, two separate habitats and cold recovery."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tests.e2e.items import checks, exchange, field, medicine
from tests.e2e.items.controls import (
    available, bag, begin, cash, count, event, finish, petmap, player, restart,
    select_item, stack, state, submit, ui, world,
)
from tests.e2e.windows import dismiss, expose


def strength(p):
    before = state(p)
    points = before['game']['points']
    if not points:
        return
    for _ in range(points):
        submit(p,'stat-str',action='stat',amount=1,target='str')
    after = state(p)
    assert after['game']['points'] == 0
    assert after['player']['stats']['str'] == before['player']['stats']['str']+points
    assert cash(before) == cash(after)
    dismiss(p)


def wounded(p, actor):
    value, limit = medicine.meter(state(p),actor,'hp')
    assert value > 0
    return value < limit


def zebra(p, rabbit, route):
    """Take first retaliation with the rabbit and then the hero, separately."""
    bottle = stack(state(p),4368,True)['id']
    necklace = None
    healed = set()
    for _ in range(220):
        actor = rabbit if rabbit not in healed else 'hero' if 'hero' not in healed else 'all'
        fight = route.hunt([p],'017',244,budget=220,actor=actor)
        hits = field.by_kind(fight,5910)
        if hits and not necklace:
            uid, = hits
            necklace = field.collect(p,fight,uid,replay=True)
            if state(p)['player']['level'] < 5:
                select_item(p,necklace)
                submit(p,'item-equip',action='equip',target=necklace,denied='LEVEL_LOW')
                dismiss(p)
        if actor != 'all' and wounded(p,actor):
            medicine.dose(p,bottle,actor)
            healed.add(actor)
        if necklace and len(healed) == 2 and state(p)['player']['level'] >= 3:
            break
    w = state(p)
    assert healed == {rabbit,'hero'} and necklace and w['player']['level'] >= 3
    assert stack(w,5910,False)['id'] == necklace
    assert bag(w)[bottle]['qty'] == 1 and count(w,8344,True) == 10
    event('017 complete', trials=route.trials['017',244], necklace=necklace,
          level=w['player']['level'], health_bottle=bottle, pet=rabbit)
    return necklace


def clown(p, route):
    held = {}
    treatment = False
    for _ in range(220):
        strength(p)
        fight = route.hunt([p],'006',249,budget=220)
        for k in (358,359,360,4370):
            hits = field.by_kind(fight,k)
            if k in checks.FRUIT and k in held:
                assert not hits, ('duplicate personal fruit',k,fight['kill'])
            if hits and k not in held:
                uid, = hits
                held[k] = field.collect(p,fight,uid,replay=(k==4370))
                if k in checks.FRUIT:
                    assert field.by_kind(fight,k) == [uid] and fight['n'] <= 5
                    assert count(state(p),k,True) == 1
        if fight['n'] == 5:
            assert checks.FRUIT <= held.keys()
        if 4370 in held and not treatment and wounded(p,'hero'):
            medicine.dose(p,held[4370],'hero',replay=True)
            treatment = True
        if (treatment and fight['n'] >= 6 and state(p)['player']['level'] >= 5
                and checks.FRUIT <= held.keys()):
            break
    w = state(p)
    assert treatment and w['player']['level'] >= 5 and set(held) == checks.FRUIT | {4370}
    assert not count(w,4370)
    assert all(stack(w,k,True)['id'] == held[k] for k in checks.FRUIT)
    assert all(q['state'] == 0 for q in w['game']['quests']['rows'] if q['id'] in (3,4))
    event('006 complete', trials=route.trials['006',249], source=held, level=w['player']['level'])


def equipment(p, uid):
    w = state(p)
    item = bag(w)[uid]
    e = w['game']['economy']
    rules = e['items']['5910']
    assert item['kind'] == 5910 and item['qty'] == 1 and not item.get('bound')
    assert (rules['part'],rules['level'],rules['sell']) == ('necklace',5,'16')
    assert rules['stats'] == [0,0,6,0,0,0]
    assert '准确 +6' in select_item(p,uid)
    submit(p,'item-equip',action='equip',target=uid)
    worn = state(p)
    now = worn['game']['economy']
    assert uid not in bag(worn)
    assert now['gear']['necklace'] == dict({k:v for k,v in item.items() if k!='name'},slot=-1)
    assert now['effective'] == dict(e['effective'],aim=e['effective']['aim']+6)
    expose(p,'#gear-effective')
    assert f'准 {now["effective"]["aim"]}' in p.locator('#gear-effective').inner_text()
    ui.shot(p,'necklace-equipped')
    submit(p,'unequip-necklace',action='unequip',target=uid)
    removed = state(p)
    assert removed['game']['economy']['gear'] == e['gear']
    assert removed['game']['economy']['effective'] == e['effective']
    assert bag(removed)[uid]['kind'] == 5910 and cash(removed) == cash(w)
    event('item equipped and removed', id=uid, aim=[e['effective']['aim'],now['effective']['aim']])
    dismiss(p)


def storage(p, necklace):
    exchange.warehouse(p)
    w = state(p)
    sealed, free = stack(w,4368,True)['id'], stack(w,4368,False)['id']
    assert bag(w)[sealed]['qty'] == 1 and bag(w)[free]['qty'] == 2
    assert exchange.store(p,sealed,1) == sealed
    split = exchange.store(p,free,1)
    assert split not in (sealed,free)
    assert exchange.store(p,split,1,take=True) == free
    assert stack(state(p),4368,False)['qty'] == 2
    assert exchange.store(p,necklace,1) == necklace
    assert exchange.store(p,necklace,1,take=True) == necklace
    fruit = stack(w,358,True)['id']
    assert exchange.store(p,fruit,1) == fruit
    ui.shot(p,'bound-warehouse')
    dismiss(p)
    return sealed,fruit


def run(browser):
    route = field.Field(begin('browser'))
    p = player(browser,0,rabbit=True)
    rabbit, = petmap(state(p))
    exchange.buy(p,{66:3,71:3},bound=True,lost=True)
    medicine.prepare_mana(p,rabbit)
    field.travel([p],'003','017')
    necklace = zebra(p,rabbit,route)
    field.travel([p],'003','006')
    clown(p,route)
    medicine.home(p)
    equipment(p,necklace)
    w = state(p)
    assert available(w) >= 155 and cash(w)[1] == 700 and count(w,8593,True) == 98
    exchange.buy(p,{66:3,71:1},bound=False)
    exchange.mismatch(p)
    exchange.refuse_sale(p,[3316,8115,8593,358,359,360])
    exchange.sell_one(p)
    sealed,fruit = storage(p,necklace)
    restart([p])
    w = state(p)
    assert stack(w,4368,True,vault=True)['id'] == sealed
    assert stack(w,358,True,vault=True)['id'] == fruit and not count(w,358)
    assert stack(w,5910,False)['id'] == necklace and count(w,4368,False) == 2
    assert cash(w)[1] == 700
    finish([p])


if __name__ == '__main__':
    world.main(run)
