"""11B01. Real Chrome, ordinary controls, four viewport sizes, two isolated test accounts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import time

from server.acceptance.client11 import lab
from server.acceptance.s1 import browser as ui

VIEWS = {1280: 720, 1366: 768, 1440: 900, 1920: 1080}
SCENES = ('login entry party moving npc combat cast bag pets role skills quest shop warehouse '
          'transition system friends team trade guild').split()
URL = lab.BASE + '/?mode=remake'
GEOMETRY = """el => {
 const r=el.getBoundingClientRect(),d=document.scrollingElement;
 const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
 return {box:[r.x,r.y,r.width,r.height].map(Math.round),viewport:[innerWidth,innerHeight],
    page:[d.scrollWidth,d.scrollHeight],scroll:[scrollX,scrollY],scale:visualViewport.scale,
    hit:!!hit&&el.contains(hit),blocker:hit?.id||hit?.localName||'outside',focus:document.activeElement.id};
}"""


def layout_issues(view, m):
    errors = []
    if m['viewport'] != list(view):
        errors.append('viewport')
    if any(a > b + 1 for a, b in zip(m['page'], view)) or any(m['scroll']):
        errors.append('document-scroll')
    x, y, w, h = m['box']
    if min(w, h) <= 0 or min(x, y) < -1 or x+w > view[0]+1 or y+h > view[1]+1:
        errors.append('clipped')
    if not m['hit']:
        errors.append('occluded')
    return errors


def validate(rows, widths):
    expected = {(w, name) for w in widths for name in SCENES}
    keys = {(r['width'], r['scene']) for r in rows}
    assert len(keys) == len(rows) and keys == expected, ('coverage', sorted(expected-keys))
    return [(r['width'], r['scene'], r['issues']) for r in rows if r['issues']]


def press(p, selector, endpoint, status=200):
    with p.expect_response(lab.BASE+'/api/'+endpoint) as event:
        p.locator(selector).click()
    response = event.value
    data, request = response.json(), response.request.post_data_json
    assert response.status == status, (selector, response.status, data.get('code'))
    if 'request_id' in request:
        assert data['request_id'] == request['request_id']
    if endpoint == 'game':
        p.wait_for_function("v=>+document.querySelector('#battle-panel').dataset.version>=v", arg=data['version'])
    return request, data


def game(p, control):
    return press(p, '#'+control, 'game')[1]


def meter(p, selector):
    return int(re.search(r'\d+', p.locator(selector).inner_text())[0])


def arrive(p, zone, cell=None):
    target = '#world[data-map="'+zone+'"][data-moving=false]'
    if cell:
        target += '[data-cell="'+cell+'"]'
    p.locator(target).wait_for(timeout=150000)


def walk(p, zone):
    before = int(p.locator('#world').get_attribute('data-entry'))
    p.locator('#walk-destination').select_option(zone)
    cmd, _ = press(p, '#walk-start', 'move')
    assert cmd['action'] == 'navigate' and cmd['destination'] == zone
    arrive(p, zone)
    assert int(p.locator('#world').get_attribute('data-entry')) > before
    assert zone in p.locator('#position').inner_text()


def move(p, zone, x, y):
    if p.locator('#world').get_attribute('data-cell') != f'{x},{y}':
        p.locator('#path-x').fill(str(x))
        p.locator('#path-y').fill(str(y))
        req, _ = press(p, '#path-go', 'move')
        assert [req['x'], req['y']] == [x, y]
    arrive(p, zone, f'{x},{y}')


def pet_rows(p):
    return p.locator('#pet-list option[data-id]').evaluate_all('rows=>rows.map(x=>({...x.dataset}))')


def deploy(p):
    for pet in pet_rows(p):
        if pet['place'] == 'pocket' and int(pet['hp']) > 0:
            if len([x for x in pet_rows(p) if x['place'] == 'team']) == 3:
                return
            p.locator('#pet-list').select_option(pet['id'])
            p.locator('#pet-slot').fill('')
            game(p, 'pet-team')


def amber(p):
    option = p.locator('#monster-list option[data-kind="5"]').first
    option.wait_for(state='attached', timeout=30000)
    key = option.get_attribute('value')
    p.locator('#monster-list').select_option(key)
    return key


def use(p, kind):
    p.locator('#economy-toggle').click()
    p.locator(f'#game-bag li[data-kind="{kind}"] button').first.click()
    game(p, 'item-use')
    p.locator('#economy-toggle').click()


def prepare(p):
    # The amber core has a 25-kill guarantee on this edition. Keep disjoint from measured scenes.
    arrive(p, '057', '91,110')
    game(p, 'grant-gold')
    p.locator('#economy-toggle').click()
    for key in ('grant-equipment', 'grant-supplies'):
        game(p, key)
    for kind in (5911, 5905):
        p.locator(f'#game-bag li[data-kind="{kind}"] button').click()
        game(p, 'item-equip')
    p.locator('#economy-toggle').click()
    if p.locator('#game-auto').get_attribute('aria-pressed') == 'false':
        game(p, 'game-auto')
    game(p, 'pet-grant-2')
    deploy(p)
    p.locator('#skill-list').select_option('fireball')
    game(p, 'skill-learn')
    walk(p, '003')
    move(p, '003', 40, 187)
    for kills in range(1, 51):
        if meter(p, '#battle-hud .party-card:first-child .hp') < 55:
            use(p, 8344)
        xp = meter(p, '#game-xp')
        enemy = amber(p)
        cmd, _ = press(p, '#battle-attack', 'game')
        assert cmd['target'] == enemy
        p.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached', timeout=50000)
        p.wait_for_function("xp=>+document.querySelector('#game-xp').textContent.match(/\\d+/)[0]>xp", arg=xp)
        p.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached')
        p.wait_for_timeout(350)
        assert not ui.errors
        if len(pet_rows(p)) >= 3:
            break
    assert len(pet_rows(p)) >= 3
    walk(p, '057')
    move(p, '057', 91, 110)
    revive_and_deploy(p)
    return {'kills': kills, 'xp': meter(p, '#game-xp'), 'team': 3}


class Desktop:
    def __init__(self, browser, folder):
        self.browser, self.folder = browser, folder
        self.rows = []
        self.view = (1440, 900)
        self.oscillators = 0
        self.identity = {}

    def record(self, **event):
        with (self.folder/'events.jsonl').open('a') as stream:
            print(json.dumps(dict(width=self.view[0], at=time.time(), **event), ensure_ascii=False), file=stream)

    def connect(self, key, fresh=False):
        w, h = self.view
        ctx = self.browser.new_context(viewport={'width': w, 'height': h}, service_workers='block')
        ctx.route('**/*', ui.only_local)
        p = ctx.new_page()
        p.set_default_timeout(16000)
        p.on('pageerror', lambda e: ui.errors.append(type(e).__name__))
        p.on('websocket', lambda _: ui.errors.append('websocket'))

        def trace(r, status=None):
            endpoint = r.url.removeprefix(lab.BASE+'/api/')
            if endpoint in ('game', 'move', 'party', 'trade', 'logout', 'characters/select'):
                req = r.post_data_json
                self.record(key=key, endpoint=endpoint, request_id=req.get('request_id'),
                            action=req.get('action'), status=status)
        p.on('request', trace)
        p.on('response', lambda r: trace(r.request, r.status))
        p.goto(URL)
        ui.phase(p, 'offline')
        assert p.locator('#character-login').is_enabled()
        roles = ui.login(p, key)
        i = 'AB'.index(key)
        if fresh:
            assert not roles
            cid = ui.create(p, i)
        else:
            role, = roles
            assert role['name'] == ui.NAMES[i] and role['type'] == i and role['map'] == '057'
            cid = role['id']
        assert cid == self.identity.setdefault(key, cid)
        p.locator('#character-selection label').filter(has_text=ui.NAMES[i]).click()
        if key == 'A' and not fresh:
            self.mark(p, 'login', '#character-selection label:has(input:checked)', selected=cid)
        with p.expect_response(lab.BASE+'/api/characters/select') as event:
            ui.click(p, '进入游戏')
        assert event.value.status == 202
        ui.phase(p, 'online')
        p.locator(f'#world[data-player="{cid}"][data-map="057"]').wait_for()
        p.locator('#social-toggle').wait_for()
        return p

    def mark(self, p, scene, selector, **evidence):
        assert scene in SCENES and evidence and not ui.errors, (scene, ui.errors)
        element = p.locator(selector).first
        element.wait_for()
        # Scroll just the containing panel. Whole-page scrolling remains a failure.
        element.evaluate("""e=>{
          for(let a=e.parentElement;a&&a!==document.body;a=a.parentElement){
            if(!['auto','scroll'].includes(getComputedStyle(a).overflowY)||a.scrollHeight<=a.clientHeight)continue;
            const b=e.getBoundingClientRect(), r=a.getBoundingClientRect();
            if(b.top<r.top+55||b.bottom>r.bottom-45)a.scrollTop+=b.top-r.top+(b.height-a.clientHeight)/2;
          }
        }""")
        m = element.evaluate(GEOMETRY)
        issues = layout_issues(self.view, m)
        path = self.folder/f'{self.view[0]}-{scene}.png'
        assert not p.get_by_placeholder('账号').input_value() and not p.get_by_placeholder('密码').input_value()
        p.screenshot(path=path)
        row = dict(width=self.view[0], scene=scene, selector=selector, metrics=m,
                   evidence=evidence, issues=issues, screenshot=lab.digest(path))
        self.rows.append(row)
        self.record(**{k:v for k,v in row.items() if k != 'width'})
        print(self.view[0], scene, issues or 'checked', flush=True)

    def audio(self, p):
        cdp = p.context.new_cdp_session(p)
        def node(e):
            if 'oscillator' in e['node']['nodeType'].lower():
                self.oscillators += 1
        cdp.on('WebAudio.audioNodeCreated', node)
        cdp.send('WebAudio.enable')
        p.locator('#bgm-enabled').check()
        p.locator('#bgm-status').filter(has_text='正在播放').wait_for()
        p.locator('#sound-enabled').check()
        return cdp

    def field(self, p):
        assert p.locator('#world').evaluate("""c=>new Set(new Uint32Array(
          c.getContext('2d').getImageData(0,0,c.width,c.height).data.buffer)).size>500""")
        w = p.locator('#world')
        assert w.get_attribute('data-weapon') == '5911' and w.get_attribute('data-armor') == '5905'
        self.mark(p, 'entry', '#world', map='057', weapon=5911, armor=5905)
        p.locator('#center').click()
        mini = p.locator('#minimap-panel')
        if mini.is_visible():
            p.locator('#minimap-toggle').click()
        p.keyboard.press('n')
        mini.wait_for()
        p.locator('#minimap-canvas[aria-label*="出战宠物 1、2、3"]').wait_for()
        assert p.locator('#battle-hud .party-card:visible').count() == 4
        self.mark(p, 'party', '#minimap-canvas', marker_slots=[1, 2, 3], cards=4)
        p.keyboard.press('Escape')
        mini.wait_for(state='hidden')
        x, y = (int(v) for v in w.get_attribute('data-cell').split(','))
        assert [x, y] == [91, 110]
        box = w.bounding_box()
        p.mouse.move(box['x']+box['width']*.3, box['y']+box['height']*.65)
        before = ui.paths['/api/move']
        p.mouse.down()
        p.mouse.move(box['x']+box['width']*.45, box['y']+box['height']*.6, steps=6)
        p.mouse.up()
        p.locator('#center').click()
        p.wait_for_timeout(180)
        assert ui.paths['/api/move'] == before
        px, py = w.evaluate('c=>[(.5+96/c.width)*c.clientWidth,(.5-48/c.height)*c.clientHeight]')
        with p.expect_response(lab.BASE+'/api/move') as event:
            w.click(position={'x': px, 'y': py})
        req = event.value.request.post_data_json
        assert event.value.status == 200 and [req['x'], req['y']] == [94, 110]
        arrive(p, '057', '94,110')
        self.mark(p, 'moving', '#center', canvas_click=[94, 110], drag_writes=0)
        move(p, '057', 91, 110)

    def panels(self, p):
        # Select an NPC label in the scene at 057 (91,110), independently of the sidebar.
        p.locator('#quest-list').select_option('1')
        w = p.locator('#world')
        p.wait_for_timeout(200)
        x, y = w.evaluate('c=>[c.clientWidth/2,(.5-72/c.height)*c.clientHeight]')
        w.click(position={'x': x, 'y': y})
        assert p.locator('#quest-list').input_value() == '401'
        assert '057' in p.locator('#quest-npc').inner_text() and p.locator('#quest-dialog').inner_text()
        self.mark(p, 'npc', '#quest-dialog', source='canvas', quest=401)
        assert p.locator('#quest-list option').count() == 80
        p.locator('#quest-list').select_option('201')
        assert p.locator('#quest-objective').inner_text() and p.locator('#quest-reward').inner_text()
        self.mark(p, 'quest', '#quest-list', stages=80, selected=201)
        p.locator('#jump-skill-panel').click()
        p.locator('#skill-list').select_option('fireball')
        assert '15 MP' in p.locator('#skill-detail').inner_text()
        assert p.locator('#skill-cast').is_enabled()
        self.mark(p, 'skills', '#skill-list', key='fireball', mp=15)
        p.locator('#jump-pet-panel').click()
        members = [r for r in pet_rows(p) if r['place'] == 'team']
        assert sorted(int(r['slot']) for r in members) == [0, 1, 2]
        p.locator('#pet-list').select_option(members[1]['id'])
        assert '实际 Lv.' in p.locator('#pet-vitals').inner_text()
        self.mark(p, 'pets', '#pet-list', selected=members[1]['id'], slots=3)
        p.locator('#jump-game-gold').click()
        assert p.locator('#game-stats button').count() == 4
        points = meter(p, '#game-points')
        self.mark(p, 'role', '#game-stats', unspent=points, xp=meter(p, '#game-xp'))
        p.locator('#economy-toggle').click()
        choice = p.locator('#game-bag li[data-kind="8345"] button').first
        choice.click()
        assert choice.get_attribute('aria-pressed') == 'true'
        assert p.locator('#gear-list [data-kind]').count() >= 2
        self.mark(p, 'bag', '#item-name', selected=8345, equipped=2)
        wallet = meter(p, '#game-gold')
        p.locator('#shop-open').click()
        p.locator('#shop-quote').filter(has_text='报价有效').wait_for()
        p.locator('#shop-tier').select_option('1')
        amount = p.locator('#shop-buy input[data-kind="8344"]').first
        amount.fill('1')
        total = meter(p, '#buy-total')
        assert total > 0 and p.locator('#buy-submit').is_enabled()
        self.mark(p, 'shop', '#buy-clear', price=total, wallet=wallet)
        p.locator('#buy-clear').click()
        assert p.locator('#buy-submit').is_disabled()
        p.locator('#storage-open').click()
        p.locator('#storage-quote').filter(has_text='报价有效').wait_for()
        p.locator('#bank-amount').fill('0')
        assert p.locator('#bank-in').is_disabled()
        p.locator('#bank-amount').fill('1')
        assert p.locator('#bank-in').is_enabled() and meter(p, '#game-gold') == wallet
        self.mark(p, 'warehouse', '#bank-amount', invalid_zero_blocked=True, draft_only=True)
        p.locator('#economy-toggle').click()

    def community(self, a, b):
        a.bring_to_front()
        a.locator('#social-toggle').click()
        a.locator('#social-friends').click()
        name = a.locator('#social-name')
        name.fill(ui.NAMES[1])
        assert name.evaluate('e=>document.activeElement===e') and a.locator('#social-request').is_enabled()
        self.mark(a, 'friends', '#social-request', draft=True, target=ui.NAMES[1])
        a.locator('#social-chat').click()
        box = a.locator('#chat-text')
        box.focus()
        a.keyboard.insert_text('中文草稿')
        a.keyboard.type('n17')
        assert box.input_value() == '中文草稿n17' and a.locator('#minimap-panel').is_hidden()
        a.locator('#chat-clear').click()
        assert not box.input_value()
        a.locator('#social-close').click()
        a.locator('#party-toggle').click()
        create = '#party-body [data-action=create]'
        assert a.locator(create).is_enabled() and '6 人' in a.locator('#party-body').inner_text()
        self.mark(a, 'team', create, capacity=6)
        a.keyboard.press('Escape')
        a.locator('#party-panel').wait_for(state='hidden')
        a.locator('#guild-toggle').click()
        guild = a.locator('#guild-title')
        guild.fill('甲')
        assert a.locator('#guild-create').is_disabled()
        guild.fill('晨曦联盟')
        assert a.locator('#guild-create').is_enabled()
        self.mark(a, 'guild', '#guild-create', short_rejected=True, draft_only=True)
        a.locator('#guild-close').click()
        balances = [meter(p, '#game-gold') for p in (a, b)]
        for p in (a, b):
            p.locator('#trade-toggle').click()
        peer = self.identity['B']
        press(a, f'#trade-body [data-action=invite][data-target="{peer}"]', 'trade')
        accepted, _ = press(b, '#trade-accept', 'trade')
        a.locator('#trade-gp').fill('1')
        assert a.locator('#trade-offer').is_enabled() and a.locator('#trade-confirm').is_disabled()
        self.mark(a, 'trade', '#trade-cancel', draft_gp=1, confirmed=False)
        cancel, _ = press(a, '#trade-cancel', 'trade')
        assert cancel['key'] == accepted['key']
        for p in (a, b):
            p.locator('#trade-toggle[data-active=false]').wait_for()
            p.locator('#trade-close').click()
        assert balances == [meter(p, '#game-gold') for p in (a, b)]
        self.record(trade_cancelled=True, balances=balances)
        ui.logout(b)
        b.context.close()
        a.bring_to_front()

    def hunt(self, p):
        walk(p, '003')
        move(p, '003', 40, 187)
        p.locator('#bgm-status').filter(has_text='正在播放').wait_for()
        self.mark(p, 'transition', '#walk-destination', zone='003', reached=[40, 187])
        if meter(p, '#battle-hud .party-card:first-child .mp') < 15:
            use(p, 8345)
        xp = meter(p, '#game-xp')
        count = self.oscillators
        enemy = amber(p)
        req, _ = press(p, '#battle-attack', 'game')
        assert req['target'] == enemy
        p.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached', timeout=50000)
        p.wait_for_function("xp=>+document.querySelector('#game-xp').textContent.match(/\\d+/)[0]>xp", arg=xp)
        p.wait_for_timeout(400)
        assert self.oscillators > count, 'no WebAudio oscillator after attack'
        self.mark(p, 'combat', '#combat-log', xp_before=xp, xp_after=meter(p, '#game-xp'),
                  tones=self.oscillators-count, log=p.locator('#combat-log').inner_text()[:300])
        enemy = amber(p)
        p.locator('#skill-list').select_option('fireball')
        req, result = press(p, '#skill-cast', 'game')
        assert (req['key'], req['target']) == ('fireball', enemy)
        assert '15 MP' in result['result']
        p.locator('#skill-status[data-casting=""]').wait_for(state='attached')
        self.mark(p, 'cast', '#skill-detail', receipt=result['result'])
        walk(p, '057')
        move(p, '057', 91, 110)

    def measure(self, width):
        self.view = (width, VIEWS[width])
        a = self.connect('A')
        cdp = self.audio(a)
        self.field(a)
        self.panels(a)
        self.community(a, self.connect('B'))
        self.hunt(a)
        before = ui.paths['/api/login']
        with a.expect_response(lab.BASE+'/api/state') as event:
            a.reload()
        ui.phase(a, 'online')
        arrive(a, '057', '91,110')
        assert event.value.json()['ready'] and before == ui.paths['/api/login']
        assert a.locator('#world').get_attribute('data-player') == self.identity['A']
        assert not a.locator('#sound-enabled').is_checked()
        cdp.detach()
        ui.logout(a)
        self.mark(a, 'system', '#character-login', refreshed=True, logged_out=True)
        a.context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('install', choices=sorted(lab.PINS))
    parser.add_argument('group', type=str)
    parser.add_argument('--prepare', action='store_true', help='prepare two new disposable characters only')
    parser.add_argument('--width', type=int, choices=sorted(VIEWS), help='diagnostic single width')
    parser.add_argument('--headed', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('assertions required')
    assert re.fullmatch(r'desktop(?:-[a-z0-9]+)*', args.group)
    assert not any(k.startswith(('DEBUG', 'PWDEBUG')) for k in os.environ)
    guard = lab.Installation(args.install)
    ui.credentials = guard.players(args.group)
    assert set(ui.credentials) == {'A', 'B'}
    ui.BASE, ui.URL = lab.BASE, URL
    salt = hashlib.sha256((args.install + '/' + args.group).encode()).hexdigest()[:6]
    ui.NAMES[:2] = ['晨雨'+salt, '暮雪'+salt]
    folder = ui.ART = Path(tempfile.mkdtemp(prefix='desktop-', dir=lab.LAB))
    print(folder, flush=True)
    widths = [args.width] if args.width else list(VIEWS)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', headless=not args.headed, args=['--no-proxy-server'])
        try:
            report = guard.proof | dict(system=platform.platform(), chrome=browser.version,
                headed=args.headed, group=args.group, commit=subprocess.check_output(
                    ['git', 'rev-parse', 'HEAD'], cwd=lab.ROOT, text=True).strip())
            lab.save(folder/'run.json', report)
            desktop = Desktop(browser, folder)
            if args.prepare:
                b = desktop.connect('B', True)
                ui.logout(b)
                b.context.close()
                a = desktop.connect('A', True)
                setup = prepare(a)
                ui.logout(a)
                a.context.close()
                guard.check()
                lab.save(folder/'prepared.json', report | setup | dict(roles=desktop.identity))
                return
            for width in widths:
                guard.check()
                desktop.measure(width)
                guard.check()
            issues = validate(desktop.rows, widths)
            assert not ui.errors
            lab.save(folder/'report.json', report | dict(rows=desktop.rows, issues=issues, roles=desktop.identity,
                widths=widths, full=len(widths) == 4, mode='ordinary-controls'))
            print(len(desktop.rows), 'checked;', len(issues), 'layout failures')
            if issues:
                raise SystemExit(1)
        finally:
            browser.close()


def revive_and_deploy(p):
    arrive(p, '057', '91,110')
    initial = pet_rows(p)
    assert len(initial) == 3 and len({r['id'] for r in initial}) == 3
    for row in initial:
        if not int(row['hp']):
            p.locator('#pet-list').select_option(row['id'])
            assert p.locator('#pet-revive').is_enabled()
            game(p, 'pet-revive')
            assert any(r['id']==row['id'] and int(r['hp'])>0 for r in pet_rows(p))
    deploy(p)
    assert {r['id'] for r in pet_rows(p) if r['place']=='team' and int(r['hp'])} == {r['id'] for r in initial}


if __name__ == '__main__':
    main()
