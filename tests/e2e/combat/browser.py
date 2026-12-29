"""S3. All gameplay goes through the visible controls on the e2e origin."""
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.windows import expose, walk_to
from tests.e2e.combat.targets import select_target
from tests.e2e.world import browser as world

ui = world.ui
ART = ROOT/'var/s3/browser'
ART.mkdir(exist_ok=True, parents=True)
ui.ART = ART
record = world.record


def command(page, control, status=200):
    expose(page, '#'+control)
    with page.expect_response(ui.BASE+'/api/game') as r:
        page.locator('#'+control).click()
    payload = r.value.json()
    if status is not None:
        assert r.value.status == status, (control, payload)
    if r.value.status == 200:
        page.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v", arg=payload['version'])
    return payload


def choose(page, kind, instance=None):
    options = page.locator(f'#monster-list option[data-kind="{kind}"]')
    options.first.wait_for(state='attached', timeout=16000)
    candidates = options.evaluate_all("nodes=>nodes.map(n=>[n.value,n.textContent])")
    enemy = select_target(page, kind, instance, candidates, record)
    expose(page, '#monster-list')
    page.locator('#monster-list').select_option(enemy)
    return enemy


def meter(page, selector):
    return list(map(int, re.findall(r'\d+', page.locator(selector).inner_text())))


def health(page):
    return meter(page, '#battle-hud .party-card:first-child .hp')


def xp(page):
    return meter(page, '#game-xp')[0]


def rest(page):
    hp, maximum = health(page)
    if hp >= maximum:
        return
    if page.locator('#game-rest').inner_text() == '休息':
        command(page, 'game-rest')
    page.wait_for_function(r"""()=>{const [h,m]=document.querySelector('#battle-hud .party-card:first-child .hp').textContent.match(/\d+/g);return h===m}""", timeout=max(30000, (maximum-hp)*100+6000))
    command(page, 'game-rest')


def attack(page, kind, instance=None, *, submit=None):
    for _ in range(4):
        enemy = choose(page, kind, instance)
        # An attack ACK reserves a target, not a hit. Walk into the
        # patrol's range before starting another fight during cooldown.
        option = page.locator(f'#monster-list option[value="{enemy}"]')
        if int(re.search(r'(\d+) 格',option.text_content())[1]) > 3:
            with page.expect_response(ui.BASE+'/api/move') as step:
                page.locator('#battle-approach').click()
            assert step.value.status == 200
            page.wait_for_timeout(200)
            world.wait(page, moving='false')
            choose(page, kind, enemy)
        result = command(page, 'battle-attack', None) if submit is None else submit(enemy)
        if result.get('code') != 'INVALID_TARGET':
            assert not result.get('code'), result
            return enemy
        with page.expect_response(ui.BASE+'/api/move') as step:
            page.locator('#battle-approach').click()
        assert step.value.status == 200
        page.wait_for_timeout(200)
        world.wait(page, moving='false')
    raise AssertionError(('moving target escaped', kind, world.state(page)))


def victory(page, enemy, timeout=45000):
    page.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached', timeout=timeout)
    page.wait_for_timeout(150)
    record('fight', xp=xp(page), hp=health(page), gp=meter(page,'#game-gold')[0])


def wait_for_auto(page, prior):
    # A death can create several drops at once, but automatic collection
    # moves one per tick. Watch our actual nearby instances, never a count
    # of the entire map (other players and distant drops are unrelated).
    if page.locator('#game-auto').get_attribute('aria-pressed') != 'true':
        return
    here = world.state(page)['cell']
    keys = page.locator('#drop-list option[data-mine=true]').evaluate_all("""(rows, here) => {
        const [x,y] = here.split(',').map(Number);
        return rows.filter(o => {
            const [u,v] = o.dataset.cell.split(',').map(Number);
            return Math.max(Math.abs(x-u), Math.abs(y-v)) <= 1;
        }).map(o => o.value);
    }""", here)
    keys = [key for key in keys if key not in prior]
    if keys:
        page.wait_for_function("""ids => !Array.from(document.querySelector('#drop-list').options)
                               .some(o => ids.includes(o.value))""", arg=keys, timeout=5000)
        record('automatic pickup cleared', ids=keys)


def summary(snapshot):
    w = snapshot['world']
    return dict(hero=w['player'], **{k:w['game'][k] for k in ('bag','points','grants','auto','version')})


def restart(pages, ids):
    saved = [summary(world.reset(p)) for p in pages]
    subprocess.run(['server/s1','restart','e2e'], check=True, timeout=120)
    for i,p in enumerate(pages):
        with p.expect_response(ui.BASE+'/api/state') as expired:
            p.reload()
        assert expired.value.status == 401
        ui.phase(p,'offline')
        assert ui.login(p,'AB'[i])[0] == saved[i]['hero']
        world.enter(p,ui.NAMES[i],ids[i], saved[i]['hero']['map'])
        assert summary(world.reset(p)) == saved[i]
        ui.shot(p,'relogin-'+str(i))
    record('restart reconciled', saved=saved)
    for p in pages:
        ui.logout(p)
    return saved


def new_pair(browser):
    pages = [world.page(browser),world.page(browser)]
    ids = []
    for i,p in enumerate(pages):
        assert ui.login(p,'AB'[i]) == []
        ids.append(ui.create(p,i))
        world.enter(p,ui.NAMES[i],ids[i])
    for p in pages:
        world.wait(p,peers=1)
    return pages,ids


def run(browser):
    pages,ids = new_pair(browser)
    a,b = pages
    began = time.monotonic()
    record('pair ready')
    assert a.locator('#game-auto').get_attribute('aria-pressed') == 'false'
    # Lose the response after Go has processed the original UI request.
    def lose(route):
        response = route.fetch()
        assert response.status == 200
        route.abort()
    expose(a, '#grant-gold')
    a.route(ui.BASE+'/api/game', lose, times=1)
    with a.expect_response(lambda r:'/api/operations/' in r.url) as receipt:
        a.locator('#grant-gold').click()
    assert receipt.value.status == 200 and receipt.value.json()['replayed']
    a.locator('#game-gold').filter(has_text='1000 GP').wait_for()
    assert meter(b,'#game-gold') == [0]
    record('lost grant recovered')
    for p in pages:
        world.nav(p,'003')
    for p in pages:
        world.wait(p,map='003',peers=1,moving='false')
    ui.shot(a,'003')
    enemy = choose(a,2)
    choose(b,2,enemy)
    assert attack(a,2,enemy) == enemy
    b.wait_for_function("""id=>document.querySelector('#monster-list').value===id &&
        document.querySelector('#monster-list option:checked').dataset.state!=='patrol'""",arg=enemy)
    command(a,'battle-stop')
    a.wait_for_timeout(1400)
    assert not a.locator('#battle-panel').get_attribute('data-target')
    # A second participant may have stayed at the gate during the pursuit.
    walk_to(b,tuple(map(int,world.state(a)['cell'].split(','))))
    # Both participants now have an accepted command on the same instance.
    # A normal Lv1 monster may already die on B's first swing (17 HP).
    assert attack(b,2,enemy) == enemy
    ui.shot(b,'shared')
    victory(a,enemy)
    assert xp(a)+xp(b) == 2
    record('single settlement', xp=[xp(a),xp(b)])
    world.check_public(world.reset(b),ids[0])
    # The old test assumed three different populations shared the gate.
    # Take both players to the same hunting ground and walk to the actual drop.
    for p in pages:
        expose(p, '#path-x')
        p.locator('#path-x').fill('201')
        p.locator('#path-y').fill('32')
        with p.expect_response(ui.BASE+'/api/move') as step:
            p.locator('#path-go').click()
        assert step.value.status == 200
    for p in pages:
        world.wait(p,cell='201,32',moving='false')
    picked = False
    for i in range(16):
        if health(a)[0] < 54:
            rest(a)
        kind = (149,201)[i%2]
        if not a.locator(f'#monster-list option[data-kind="{kind}"]').count():
            walk_to(a,[(201,32),(189,26),(211,46)][i%3])
        enemy = attack(a,kind)
        victory(a,enemy)
        if xp(a) >= 14 and a.locator('#stat-str').is_enabled() and not any(e['action']=='first level' for e in world.events):
            record('first level', elapsed=round(time.monotonic()-began,2))
            command(a,'stat-str')
            assert meter(a,'#stat-str')[0] == 7
        drop = a.locator('#drop-list option[data-mine=true]').first
        if drop.count() and not picked:
            key = drop.get_attribute('value')
            kind = drop.get_attribute('data-kind')
            cell = tuple(map(int,re.search(r'格 \((\d+),(\d+)\)',drop.text_content()).groups()))
            for p in pages:
                walk_to(p,cell)
                expose(p, '#drop-list')
                p.locator('#drop-list').select_option(key)
            assert command(b,'drop-pickup',409)['code']=='PROTECTED'
            command(a,'drop-pickup')
            if int(kind)>100000:
                a.locator(f'#pet-list option[data-kind="{int(kind)-100000}"]').first.wait_for(state='attached')
            else:
                expose(a, '#game-bag')
                a.locator(f'#game-bag li[data-kind="{kind}"]').wait_for()
            assert not b.locator('#game-bag [data-kind]').count()
            picked = True
            record('protected pickup', kind=kind)
            command(a,'game-auto')
        if picked and xp(a)>=14:
            break
    assert picked and xp(a)>=14
    rest(a)
    ui.shot(a,'growth')
    before = summary(world.reset(b))
    for p in pages:
        world.nav(p,'006')
    for p in pages:
        world.wait(p,map='006',peers=1,moving='false')
    world.nav(a,'023')
    walk_to(b,(220,191))
    attack(b,216)
    world.wait(b,map='057',cell='91,110',layer=254)
    after = summary(world.reset(b))
    for k in ('id','level','experience'):
        assert before['hero'][k] == after['hero'][k]
    assert before['bag']==after['bag'] and health(b)==[100,100]
    wallet = int(before['hero']['gold'])
    fee = min(30,wallet//2)
    assert int(after['hero']['gold']) == wallet-fee, (before,after)
    record('death and respawn',gold=wallet,fee=fee)
    ui.shot(b,'respawn')
    world.wait(a,map='023',moving='false')
    walk_to(a,(177,140))
    a.wait_for_timeout(400)
    options=a.locator('#monster-list option[data-kind]').evaluate_all('ns=>ns.map(n=>[+n.dataset.kind,n.dataset.cell])')
    record('northeast',seen=options)
    assert any(k==197 for k,_ in options)
    ui.shot(a,'northeast')
    expose(a,'#field-hero')
    a.locator('#field-hero').click()
    assert a.locator('#battle-panel').get_attribute('data-fighter')=='hero'
    old_xp=xp(a)
    enemy = attack(a,197)
    ui.shot(a,'owl')
    victory(a,enemy)
    assert world.state(a)['map']=='023' and xp(a)==old_xp+50
    rest(a)
    saved=restart(pages,ids)
    assert not ui.errors and not ui.paths['/live-connection.js'], ui.errors
    (ART/'report.json').write_text(json.dumps(dict(events=world.events,saved=saved),ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    world.main(run)
