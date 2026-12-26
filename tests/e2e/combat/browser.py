"""S3. All gameplay goes through the visible controls on the e2e origin."""
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.windows import expose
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


def choose(page, kind):
    option = page.locator(f'#monster-list option[data-kind="{kind}"]').first
    option.wait_for(state='attached', timeout=16000)
    enemy = option.get_attribute('value')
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


def attack(page, kind):
    enemy = choose(page, kind)
    result = command(page, 'battle-attack', None)
    if result.get('code') == 'INVALID_TARGET':
        with page.expect_response(ui.BASE+'/api/move'):
            page.locator('#battle-approach').click()
        page.wait_for_timeout(200)
        world.wait(page, moving='false')
        enemy = choose(page, kind)
        result = command(page, 'battle-attack')
    assert not result.get('code'), result
    return enemy


def victory(page, enemy, timeout=45000):
    page.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached', timeout=timeout)
    page.wait_for_timeout(150)
    record('fight', xp=xp(page), hp=health(page), gp=meter(page,'#game-gold')[0])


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
    enemy = attack(a,2)
    choose(b,2)
    b.wait_for_function("""id=>document.querySelector('#monster-list').value===id &&
        document.querySelector('#monster-list option:checked').dataset.state!=='patrol'""",arg=enemy)
    command(a,'battle-stop')
    a.wait_for_timeout(1400)
    assert not a.locator('#battle-panel').get_attribute('data-target')
    assert attack(b,2) == attack(a,2) == enemy
    ui.shot(b,'shared')
    victory(a,enemy)
    assert xp(a)+xp(b) == 2
    record('single settlement', xp=[xp(a),xp(b)])
    world.check_public(world.reset(b),ids[0])
    picked = False
    for i in range(16):
        if health(a)[0] < 54:
            rest(a)
        enemy = attack(a,[149,201,252][i%3])
        victory(a,enemy)
        if xp(a) >= 14 and a.locator('#stat-str').is_enabled() and not any(e['action']=='first level' for e in world.events):
            record('first level', elapsed=round(time.monotonic()-began,2))
            command(a,'stat-str')
            assert meter(a,'#stat-str')[0] == 7
        drop = a.locator('#drop-list option[data-mine=true]').first
        if drop.count() and not picked:
            key = drop.get_attribute('value')
            kind = drop.get_attribute('data-kind')
            for p in pages:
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
    attack(b,216)
    world.nav(a,'023')
    world.wait(b,map='057',cell='91,110',layer=254)
    after = summary(world.reset(b))
    for k in ('id','gold','level','experience'):
        assert before['hero'][k] == after['hero'][k]
    assert before['bag']==after['bag'] and health(b)==[100,100]
    record('death and respawn')
    ui.shot(b,'respawn')
    world.wait(a,map='023',moving='false')
    enemy = attack(a,197)
    ui.shot(a,'owl')
    victory(a,enemy)
    assert world.state(a)['map']=='023' and xp(a)>=62
    rest(a)
    saved=restart(pages,ids)
    assert not ui.errors and not ui.paths['/live-connection.js'], ui.errors
    (ART/'report.json').write_text(json.dumps(dict(events=world.events,saved=saved),ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    world.main(run)
