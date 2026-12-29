"""Fresh characters exercise equipment and trade with the real local service."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.combat import browser as battle
from tests.e2e.market import shelves18
from tests.e2e.windows import counter, dismiss, expose, panels, walk_to
from tests.integration import audit

world = battle.world
ui = battle.ui
ART = ROOT/'var/s4/browser'
ART.mkdir(exist_ok=True, parents=True)
ui.ART = ART
record = world.record
command = battle.command


def panel(p, show=True):
    if show and panels(p, 'bag'):
        return
    if not show and p.locator('#window-bag').count():
        dismiss(p, only=('equipment', 'storage', 'shop', 'bag'))
        return
    if p.locator('#economy-panel').is_visible() != show:
        p.locator('#economy-toggle').click()
    p.locator('#economy-panel').wait_for(state='visible' if show else 'hidden')


def items(p, kind, container='game-bag'):
    tag = 'button' if container == 'vault-left' else 'li'
    return p.locator(f'#{container} {tag}[data-kind="{kind}"]')


def count(p, kind, container='game-bag'):
    return sum(int(n.get_attribute('data-qty')) for n in items(p,kind,container).all())


def choose(p, kind, index=0, container='game-bag'):
    expose(p, '#'+container)
    row = items(p,kind,container).nth(index)
    row.locator('button').click()
    return row.get_attribute('data-id')


def fill(p, selector, number):
    expose(p, '#'+selector)
    p.locator('#'+selector).fill(str(number))


def quantity(p, button, amount, *, transfer=False):
    button.click()
    p.locator('#npc-quantity input').fill(str(amount))
    if transfer:
        command(p, 'npc-quantity-accept')
    else:
        p.locator('#npc-quantity-accept').click()
    p.locator('#npc-quantity').wait_for(state='hidden')


def basket(p, slot, amount, *, side='buy'):
    grid = p.locator('#shop-' + side)
    draft = grid.locator(f'input[data-slot="{slot}"]')
    if not p.locator('#window-npc').count():
        draft.fill(str(amount))
        return
    quantity(p, grid.locator(f'button[data-slot="{slot}"]'), amount)
    assert draft.input_value() == str(amount)


def transfer(p, kind, amount, *, withdraw=False):
    source = 'vault-left' if withdraw else 'game-bag'
    side = 'left' if withdraw else 'right'
    uid = next(row.get_attribute('data-id') for row in items(p, kind, source).all()
               if int(row.get_attribute('data-qty')) >= amount)
    quantity(p, p.locator(f'#vault-{side} button[data-id="{uid}"]'), amount, transfer=True)


def gold(p):
    return battle.meter(p,'#game-gold')[0]


def starter(p, i, *, prior_gold=0, auto=False):
    command(p,'grant-gold')
    panel(p)
    command(p,'grant-equipment')
    command(p,'grant-supplies')
    assert count(p,8344)==count(p,8345)==10
    assert count(p,431)==1 and gold(p)==prior_gold+1000
    for kind in (5911+i,5905):
        choose(p,kind)
        command(p,'item-equip')
    command(p,'unequip-weapon')
    choose(p,5911+i)
    command(p,'item-equip')
    panel(p,False)
    if not auto:
        command(p,'game-auto')
    expose(p,'#game-auto')
    p.locator('#game-auto[aria-pressed="true"]').wait_for()
    p.wait_for_timeout(250)
    armed = world.reset(p)['world']['game']
    assert (armed['weapon'],armed['armor']) == (5911+i,5905)
    p.wait_for_timeout(250)
    ui.shot(p,'gear-'+str(i))
    return armed


def inventory(p):
    panel(p)
    choose(p,8344)
    fill(p,'item-amount',3)
    fill(p,'item-slot',20)
    command(p,'item-split')
    assert items(p,8344).count()==2 and count(p,8344)==10
    rows = items(p,8344)
    target = next(int(r.get_attribute('data-slot')) for r in rows.all() if r.get_attribute('data-qty')=='7')
    rows.locator('button').nth(0).wait_for()
    p.locator('#game-bag li[data-kind="8344"][data-qty="3"] button').click()
    fill(p,'item-slot',target+1)
    fill(p,'item-amount',3)
    command(p,'item-merge')
    assert items(p,8344).count()==1 and count(p,8344)==10
    choose(p,8345)
    fill(p,'item-slot',30)
    command(p,'item-move')
    assert items(p,8345).first.get_attribute('data-slot')=='29'
    command(p,'item-sort')
    choose(p,8344)
    assert command(p,'item-use',409)['code']
    assert count(p,8344)==10
    panel(p,False)
    record('split merge move sort full health')


def stock_snapshot(p):
    response = p.context.request.get(ui.BASE + '/api/state')
    assert response.status == 200
    return response.json()['world']


def shop(p, *, check_phase18=False):
    counter(p, 'shop', 'sell')
    balance=gold(p)
    n=count(p,5917)
    assert n>0
    slot=p.locator('#shop-sell input[data-kind="5917"]').first.get_attribute('data-slot')
    basket(p,slot,1,side='sell')
    p.locator('#sell-submit').click()
    dialog=p.locator('dialog[open]:has(#rare-sale)')
    dialog.wait_for()
    assert dialog.evaluate("""d=>{
      const frame=d.getBoundingClientRect();
      return ['sell-confirm','sell-cancel'].every(id=>{
        const button=document.getElementById(id), b=button.getBoundingClientRect();
        return b.width>0 && b.height>0 && b.left>=frame.left && b.top>=frame.top &&
          b.bottom<=frame.bottom && b.right<=frame.right &&
          button.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
      });
    }""")
    p.locator('#sell-cancel').click()
    assert gold(p)==balance and count(p,5917)==n
    basket(p,slot,1,side='sell')
    p.locator('#sell-submit').click()
    command(p,'sell-confirm')
    assert gold(p)==balance+55 and count(p,5917)==n-1
    record('rare sale', before=balance,after=gold(p))
    hp,mp=count(p,8344),count(p,8345)
    counter(p)
    order = {}
    if check_phase18:
        prior = stock_snapshot(p)
        controls = p.locator('#shop-buy input[data-slot]').evaluate_all("""nodes=>nodes.map(n=>{
            const b=n.parentElement.querySelector('button');
            if(!b || b.dataset.slot!==n.dataset.slot || b.dataset.kind!==n.dataset.kind) return null;
            return {slot:Number(n.dataset.slot),kind:Number(n.dataset.kind),price:n.dataset.price,maximum:Number(n.max)};
        })""")
        shelves18.counter('057', prior['game']['economy']['shop'], controls)
        record('057 shared and regional shelves', shared=62, regional=len(controls)-62)
    for slot,qty in [(0,2),(1,3),(3,1)]:
        basket(p,slot,qty)
    def lose(route):
        if check_phase18:
            order.update(route.request.post_data_json)
        response=route.fetch()
        assert response.status==200
        route.abort()
    p.route(ui.BASE+'/api/game',lose,times=1)
    with p.expect_response(lambda r:'/api/operations/' in r.url) as receipt:
        p.locator('#buy-submit').click()
    replay=receipt.value.json()
    assert receipt.value.status==200 and replay['replayed']
    p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",arg=replay['version'])
    record('lost purchase receipt recovered')
    assert count(p,8344)==hp+3 and count(p,8345)==mp+3
    assert gold(p)==balance+55-125
    if check_phase18:
        bound = shelves18.purchase(prior, stock_snapshot(p), order, replay)
        record('exact old slots after replay', lines=order['lines'], bound=bound, version=replay['version'])
    record('batch purchase',after=gold(p))
    ui.shot(p,'shop')


def storage(p, *, check_phase18=False):
    def move(amount, *, withdraw=False):
        if not check_phase18:
            return transfer(p, 8344, amount, withdraw=withdraw)
        prior = stock_snapshot(p)
        with p.expect_response(ui.BASE + '/api/game') as event:
            transfer(p, 8344, amount, withdraw=withdraw)
        response = event.value
        assert response.status == 200
        request = response.request.post_data_json
        shelves18.storage(prior, stock_snapshot(p), request, response.json(), withdraw=withdraw)
        record('exact legacy stack transfer', direction=request['action'], units=amount, item=request['target'])

    counter(p, 'storage')
    before=gold(p)
    hp=count(p,8344)
    move(3)
    assert count(p,8344)==hp-3 and count(p,8344,'vault-left')==3
    move(1,withdraw=True)
    assert count(p,8344)==hp-2 and count(p,8344,'vault-left')==2
    fill(p,'bank-amount',300)
    command(p,'bank-in')
    assert gold(p)==before-300
    fill(p,'bank-amount',100)
    command(p,'bank-out')
    assert gold(p)==before-200 and battle.meter(p,'#bank-balance')[0]==200
    record('vault',bank=200,wallet=gold(p))
    ui.shot(p,'storage')
    panel(p,False)


def summary(p):
    snap=world.reset(p)
    game=snap['world']['game']
    data=battle.summary(snap)
    econ=game['economy']
    for field in ('weapon','armor'):
        data[field]=game[field]
    for field in ('gear','bank','vault','effective'):
        data[field]=econ[field]
    return data


PATROLS_023 = {
    197: [(178,134),(183,146),(179,173),(198,184),(219,166),(214,118),(204,96),(175,93)],
    193: [(117,71),(118,58),(101,47),(104,34),(124,37),(145,42),(131,53)],
}


def patrol_023(p, kind):
    # Arrival at (31,172) is outside both patrols. Check the actual
    # visible list after each walk, including after exhausting a group.
    options = p.locator(f'#monster-list option[data-kind="{kind}"]')
    for cell in PATROLS_023[kind]:
        if options.count():
            break
        walk_to(p,cell)
        p.wait_for_timeout(350)
    assert world.state(p)['map']=='023' and options.count(), ('no patrol', kind, world.state(p))


def run(browser):
    regional = shelves18.publication(ROOT / 'server/content/v010.json')
    record('published phase 18 shelves', shared=62, regional=regional)
    pages,ids=[],[]
    for i,key in enumerate('ABCD'):
        p=world.page(browser)
        pages.append(p)
        assert ui.login(p,key)==[]
        ids.append(ui.create(p,i))
        world.enter(p,ui.NAMES[i],ids[i])
        starter(p,i)
        if not i:inventory(p)
        world.nav(p,'023')
        record('equipped',template=i)
    a=pages[0]
    for p in pages:
        p.locator('#world[data-map="023"][data-moving="false"][data-peers="3"]').wait_for(timeout=120000)
    ui.shot(a,'party')
    for pair in (pages[:2],pages[2:]):
        for p,kind in zip(pair,[197,193]):
            patrol_023(p,kind)
        fights=[battle.attack(p,kind) for p,kind in zip(pair,[197,193])]
        for p,enemy in zip(pair,fights):
            battle.victory(p,enemy)
            assert battle.xp(p)>=48
            assert battle.xp(p)==50 and world.state(p)['map']=='023'
            command(p,'stat-str')
    # Kill ordinary owls through the visible controls, without changing rates.
    seller=None
    for _ in range(32):
        seller=next((p for p in pages if count(p,5917)),None)
        if seller is not None:break
        if battle.health(a)[0]<65:battle.rest(a)
        patrol_023(a,197)
        battle.victory(a,battle.attack(a,197))
    seller=next(p for p in pages if count(p,5917))
    injured=next((p for p in pages if battle.health(p)[0]<battle.health(p)[1]),None)
    for _ in range(12):
        if injured is not None:break
        patrol_023(a,197)
        battle.victory(a,battle.attack(a,197))
        if battle.health(a)[0]<battle.health(a)[1]:
            injured=a
    assert injured is not None
    hp=battle.health(injured)[0]
    panel(injured)
    choose(injured,8344)
    command(injured,'item-use')
    assert count(injured,8344)==9 and battle.health(injured)[0]>hp
    record('potion',before=hp,after=battle.health(injured)[0])
    panel(injured,False)
    for p in pages:
        panel(p)
        choose(p,431)
        command(p,'item-use')
        world.wait(p,map='057',cell='91,110')
    shop(seller, check_phase18=True)
    storage(seller, check_phase18=True)
    saved=[summary(p) for p in pages]
    subprocess.run(['server/s1','restart','e2e'],check=True,timeout=120)
    for i,p in enumerate(pages):
        with p.expect_response(ui.BASE+'/api/state') as expired:
            p.reload()
        assert expired.value.status==401
        ui.phase(p,'offline')
        assert ui.login(p,'ABCD'[i])[0]==saved[i]['hero']
        world.enter(p,ui.NAMES[i],ids[i])
        current=summary(p)
        assert current==saved[i], (current,saved[i])
        ui.logout(p)
    audit.reconcile(saved,ART/"ledger.json")
    assert not ui.errors,ui.errors
    record('4 templates reconciled')
    (ART/'report.json').write_text(json.dumps(dict(events=world.events,saved=saved),ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    world.main(run)
