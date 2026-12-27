"""Field input on a fresh account. All business actions use visible controls."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.combat import field
from tests.e2e.pets import browser as pets
from tests.e2e.windows import canvas_point, dismiss, walk_to

battle, world, ui = field.battle, field.world, field.ui
ART = ROOT / 'var/field/controls'
ART.mkdir(exist_ok=True, parents=True)
ui.ART = ART


def run(browser):
    p = world.page(browser)
    rows, calls = [], []
    cdp = field.observe(p, rows, calls)
    assert ui.login(p,'A') == []
    cid = ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    battle.command(p,'pet-grant-2')
    uid = pets.roster(p)[0]['id']
    pets.pet(p,uid,'team',0)
    dismiss(p)
    world.wait(p,pets=1)
    for key,mode in [('1','hero'),('2',uid),('8','all'),('1','hero'),('Backquote','all')]:
        p.keyboard.press(key)
        p.locator(f'#battle-panel[data-fighter="{mode}"]').wait_for(state='attached')
    world.record('member keys')
    world.nav(p,'003')
    world.wait(p,map='003',moving='false')
    walk_to(p,field.LAKE)
    dismiss(p)
    p.wait_for_timeout(400)
    canvas = world.screen(p).evaluate('c=>[c.width,c.height]')
    for target,kind,x,y,_ in field.on_screen(rows[-1],canvas):
        if kind not in (1,2):
            continue
        pt = canvas_point(p,(x,y),(0,-20))
        if not 0 < pt['y'] < world.screen(p).bounding_box()['height']:
            continue
        world.screen(p).hover(position=pt)
        if world.state(p).get('aim')!='attack':
            continue
        start = len(calls)
        world.screen(p).click(position=pt, modifiers=['Shift'])
        p.wait_for_timeout(250)
        if not p.locator('#battle-panel').get_attribute('data-focus'):
            continue
        assert not calls[start:] and battle.xp(p)==0
        ui.shot(p,'select')
        world.record('shift select without attacking')
        break
    else:
        raise AssertionError('no visible patrol for selection')
    field.hunt(p,rows,calls,canvas)
    dismiss(p)
    walk_to(p,(106,96))
    enemy = battle.attack(p,5)
    battle.victory(p,enemy)
    dismiss(p)
    # Amber balls always provide a glass fragment. Other legal drops can
    # share this cell, so retrieve them one at a time until the bag updates.
    item = p.locator('#game-bag li[data-kind="376"]')
    assert not item.count()
    p.locator('#drop-list option[data-kind="376"][data-mine="true"]').first.wait_for(state='attached')
    ui.shot(p,'ground')
    for _ in range(4):
        if item.count():
            break
        with p.expect_response(lambda r:r.url==ui.BASE+'/api/game' and
                                r.request.post_data_json['action']=='pickup') as ans:
            p.keyboard.press('z')
        assert ans.value.status==200, ans.value.json()
        p.wait_for_timeout(300)
    assert pets.market.count(p,376)==1
    pets.market.panel(p)
    ui.shot(p,'bag')
    assert sum(row['qty'] for row in world.reset(p)['world']['game']['bag'] if row['kind']==376)==1
    world.record('Z pickup persisted',kind=376,qty=1)
    assert not ui.errors, ui.errors
    cdp.detach()
    ui.logout(p)


if __name__=='__main__':
    world.main(run)
