"""11A01–02. Real Chrome, two empty accounts, ordinary UI plus separate negative probes."""
import argparse
import json
from pathlib import Path
import secrets
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from server.acceptance.client11.lab import BASE, Installation, LAB, PINS, ROOT, save
from server.acceptance.s1 import browser as ui
from .entries import preview, render, verify

API = BASE + '/api/'
# Delegate to native EventSource unchanged. Count OPEN sockets for this document, never payloads.
OBSERVE = """(() => {
 const connections=[];
 let peak=0;
 const count=()=>connections.filter(s=>s.readyState===1).length;
 window.EventSource=class extends window.EventSource {
   constructor(...args){
     super(...args);
     connections.push(this);
     this.addEventListener('open',()=>{peak=Math.max(peak,count())});
   }
 };
 window.subscriptions=()=>({open:count(),peak,created:connections.length});
})()"""


def note(stage, **fields):
    with (ui.ART/'checks.jsonl').open('a') as f:
        print(json.dumps(dict(stage=stage, **fields), ensure_ascii=False), file=f)
    print(stage, flush=True)


def streams(p, stage, expected=1):
    observed = p.evaluate('subscriptions()')
    assert observed['open'] == expected and observed['peak'] <= 1, observed
    note(stage, **observed)


def read(p, path='state'):
    response = p.context.request.get(API+path, max_redirects=0)
    assert response.status == 200
    return response.json()


def audit(s):
    # World events advance independently. Only compare identity, roster, receipt IDs and funds.
    return dict(epoch=s['epoch'], selection=s['selection_id'], entry=s['entry_generation'],
                phase=s['phase'], characters=s['characters'],
                receipts=[r['request_id'] for r in s['receipts']],
                gp=s['world']['player']['gold'] if s['ready'] else None,
                assets=s['world']['game']['version'] if s['ready'] else None)


def probe(p, path, body, code, status=409):
    # These are deliberately NOT player-journey evidence. Never send credentials to a second origin.
    before = audit(read(p))
    headers = {'Origin': BASE, 'X-CSRF-Token': read(p, 'config')['csrf']}
    r = p.context.request.post(API+path, data=body, headers=headers, max_redirects=0)
    assert r.status == status, (path, code, r.status, r.json().get('code'))
    if code == 'replayed':
        assert r.json()['replayed'] and r.json()['request_id'] == body['request_id']
    else:
        assert r.json() == {'code': code, 'committed': False}
    assert audit(read(p)) == before
    note('protocol-'+code, endpoint=path, status=status, unchanged=True)


def verify_assets(p, web):
    html = render((web/'index.html').read_text())
    scripts = verify(html, True)
    client = p.context.request
    for suffix in ('/', '/index.html', '/?mode=legacy'):
        r = client.get(BASE+suffix, max_redirects=0)
        assert r.status == 302 and r.headers['location'] == '/?mode=remake'
    r = client.get(ui.URL, max_redirects=0)
    assert r.status == 200 and r.body() == html.encode() and r.headers['cache-control'] == 'no-store'
    assert "default-src 'self'" in r.headers['content-security-policy']
    assert p.evaluate("Array.from(document.scripts,s=>s.getAttribute('src'))") == scripts
    assert all(ui.paths['/'+s] for s in scripts)
    paths = {}
    for suffix in ('/live-connection.js', '/daily-route.js', '/world.json', '/maps/039/world-data.js',
                   '/maps/039/movement.bin', '/map-bgm/10.mp3', '/play-shell.js'):
        paths[suffix] = client.get(BASE+suffix, max_redirects=0).status
        assert paths[suffix] == 404, suffix
    for suffix in ('/map-bgm/0.mp3', '/map-bgm/6.mp3', '/map-bgm/9.mp3', '/minimap/atlas.png', '/remake-frontier.png', '/world-data.js'):
        r = client.get(BASE+suffix, max_redirects=0)
        paths[suffix] = r.status
        assert r.status == 200 and r.body() == (web/suffix[1:]).read_bytes()
    grid = client.get(BASE+'/maps/057/movement.bin', max_redirects=0)
    assert grid.status == 200 and len(grid.body()) == 65536 and set(grid.body()) == {0, 7}
    note('assets', scripts=scripts, paths=paths, grid057=len(grid.body()), redirects=3)


def timeout_login(p):
    # Stop the first request before it reaches the server. Chrome runs the real 12 s AbortSignal.
    held = []
    p.route(API+'login', lambda route: held.append(route), times=1)
    before = ui.paths['/api/login']
    p.get_by_placeholder('账号').fill(ui.credentials['A'][0])
    p.get_by_placeholder('密码').fill(ui.credentials['A'][1])
    start = time.monotonic()
    ui.click(p, '登录')
    p.locator('main[data-sync=waiting]').wait_for()
    assert p.locator('main').evaluate('m=>m.inert')
    ui.phase(p, 'offline')
    elapsed = time.monotonic()-start
    assert elapsed >= 11.9 and len(held) == 1 and before == ui.paths['/api/login']
    assert '上次请求结果未确认' in p.locator('#login-notice').inner_text()
    assert not p.get_by_placeholder('密码').input_value()
    assert not any(c['name'].endswith('_sid') for c in p.context.cookies(API+'state'))
    note('fault-login-timeout', elapsed=elapsed, delivered=0)


def duplicate(p):
    before = audit(read(p))
    ui.click(p, '创建新角色')
    p.locator('button[data-template="3"]').click()
    slots = p.locator('#character-creation input[type=radio]').evaluate_all(
        'items=>items.map(i=>[i.disabled,i.parentElement.hidden,i.checked])')
    assert slots == [[True, True, False], [False, False, True], [False, False, False]], slots
    p.get_by_placeholder('输入角色名称').fill(ui.NAMES[0])
    with p.expect_response(API+'characters/create') as event:
        ui.click(p, '创建角色')
    r = event.value
    assert r.status == 409 and r.json() == {'code': 'NAME_TAKEN', 'committed': False}
    p.locator('#login-notice').filter(has_text='角色名已被使用').wait_for()
    ui.phase(p, 'selecting')
    assert audit(read(p)) == before
    note('ui-duplicate', slots=slots, status=409)
    return r.request.post_data_json


def hero(c, index, cid, gold):
    stats = dict(str=5, dex=5, aim=5, luck=5, hp=100, mp=50)
    stats[['str', 'dex', 'aim', 'luck'][index]] = 6
    assert c['id'] == cid and c['slot'] == index % 3 and c['name'] == ui.NAMES[index]
    assert (c['template'], c['type'], c['head']) == (str(index), index, ui.HEADS[index])
    assert (c['map'], c['cell'], c['entry_layer'], c['content_version']) == ('057', [91, 110], 254, 2)
    assert (c['level'], c['experience'], c['gold'], c['stats']) == (1, '0', str(gold), stats)


def world(p, index, cid, gold):
    ui.phase(p, 'online')
    p.locator(f'#world[data-player="{cid}"][data-map="057"][data-layer="254"][data-cell="91,110"]').wait_for()
    p.locator('#game-gold').filter(has_text=f'{gold} GP').wait_for()
    assert p.locator('#game-gold').inner_text() == f'{gold} GP'
    assert p.locator('#grant-gold').is_disabled() == bool(gold)
    assert p.evaluate("""() => {
      const c=document.getElementById('world');
      const pixels=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
      return new Set(new Uint32Array(pixels.buffer)).size>500 &&
        !window.LiveConnection && !window.worldPreview && !window.DailyRoute &&
        !Object.keys(localStorage).some(k=>k.startsWith('lrmm.')) &&
        Object.keys(sessionStorage).every(k=>k.startsWith('lrmm.remake.'));
    }""")
    s = read(p)
    hero(s['world']['player'], index, cid, gold)
    assert s['entry_generation'] == int(p.locator('#world').get_attribute('data-entry')) > 0
    assert bool(s['world']['game']['grants'].get('gold')) == bool(gold)
    assert all(not r.get('character_id') or r['character_id'] in {c['id'] for c in s['characters']}
               for r in s['receipts'])
    assert all(name not in json.dumps(s, ensure_ascii=False) for j, name in enumerate(ui.NAMES)
               if j//3 != index//3)
    streams(p, f'ui-world-{index}-{gold}')
    return s


def disconnect(p, cid):
    p.locator('#world').click(button='right')
    p.locator('#player-menu').wait_for()
    p.locator('#minimap-toggle').click()
    p.locator('#minimap-canvas').wait_for()
    ui.shot(p, 'menu-map')
    before = audit(read(p))
    counters = writes()
    try:
        p.context.set_offline(True)
        p.locator('main[data-sync=waiting]').wait_for()
        assert p.evaluate("""()=>{
          const get=id=>document.getElementById(id), c=get('world');
          return document.querySelector('main').inert && c.hidden && !c.dataset.player &&
            !c.dataset.map && !c.dataset.cell && !c.dataset.entry && !c.getAttribute('aria-label') &&
            get('player-menu').hidden && get('minimap-canvas').hidden && get('battle-panel').hidden &&
            get('minimap-position').textContent==='坐标：待同步' &&
            ['position','status','motion','player-menu','walk-destination','nearby-players','game-gold',
             'monster-list','drop-list','quest-list','skill-quick','game-bag'].every(k=>!get(k).textContent) &&
            !c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(Boolean);
        }""")
        streams(p, 'fault-offline-cleared', 0)
        ui.shot(p, 'disconnected')
    finally:
        p.context.set_offline(False)
    assert audit(world(p, 0, cid, 1000)) == before and counters == writes()
    note('fault-recovered', sameIdentity=True, repeatedWrites=0)


def writes():
    return [ui.paths['/api/'+x] for x in ('login','characters/create','characters/select','game','move','logout')]


def exercise(p, index, cid):
    p.locator('#character-selection label').filter(has_text=ui.NAMES[index]).click()
    with p.expect_response(API+'characters/select') as res:
        ui.click(p, '进入游戏')
    assert res.value.status == 202
    state = world(p, index, cid, 0)
    with p.expect_response(API+'game') as event:
        p.locator('#grant-gold').click()
    r = event.value
    body = r.request.post_data_json
    assert r.status == 200 and r.json()['request_id'] == body['request_id']
    assert (body['action'], body['target']) == ('grant', 'gold')
    p.locator('#grant-gold:disabled').filter(has_text='新手金币已领').wait_for()
    p.wait_for_function("()=>!Object.keys(sessionStorage).some(x=>x.startsWith('lrmm.remake.game.'))")
    s = world(p, index, cid, 1000)
    assert sum(r['request_id'] == body['request_id'] for r in s['receipts']) == 1
    counters = writes()
    with p.expect_response(API+'state') as refreshed:
        p.reload()
    assert refreshed.value.status == 200 and audit(refreshed.value.json()) == audit(s)
    restored = world(p, index, cid, 1000)
    assert audit(restored) == audit(s) and counters == writes()
    ui.shot(p, f'role-{index}-refreshed')
    note('ui-refreshed', template=index, epoch=state['epoch'], entry=s['entry_generation'],
         hero=s['world']['player'], grantCount=1)
    probe(p, 'game', body, 'replayed', 200)
    fresh = dict(body, version=s['version'], asset_version=s['world']['game']['version'])
    probe(p, 'game', dict(fresh, request_id=secrets.token_hex(16), entry_generation=0), 'STALE_ENTRY')
    probe(p, 'game', dict(fresh, request_id=secrets.token_hex(16)), 'ALREADY_CLAIMED')
    if index == 0:
        disconnect(p, cid)
    ui.logout(p)
    streams(p, 'ui-logout', 0)
    return state['epoch']


def check_roster(cards, ids, indices, claimed):
    assert len(cards) == len(indices)
    for i, card in zip(indices, cards):
        hero(card, i, ids[i], 1000 if i in claimed else 0)


def media(cdp):
    # The game uses detached new Audio() instances. Observe native players without
    # replacing Audio, play(), event listeners or the game's own playback logic.
    group = 'entry-music'
    try:
        prototype = cdp.send('Runtime.evaluate', dict(expression='HTMLAudioElement.prototype',
                                                     objectGroup=group))['result']['objectId']
        rows = cdp.send('Runtime.queryObjects', dict(prototypeObjectId=prototype,
                                                    objectGroup=group))['objects']['objectId']
        data = cdp.send('Runtime.callFunctionOn', dict(objectId=rows, returnByValue=True,
            functionDeclaration="""function(){
              return this.filter(a=>a instanceof HTMLAudioElement && (!a.paused||a.hasAttribute('src')))
                .map(a=>({src:a.src,paused:a.paused,muted:a.muted,volume:a.volume,time:a.currentTime}));
            }"""))
        assert 'exceptionDetails' not in data
        return data['result']['value']
    finally:
        cdp.send('Runtime.releaseObjectGroup',dict(objectGroup=group))


def music(p, cdp, label, track=None):
    status = '正在播放' if track is not None else ('已关闭' if label=='muted' else '进入支持的地图')
    p.locator('#bgm-status').filter(has_text=status).wait_for()
    assert p.locator('#bgm-enabled').is_checked() == (label!='muted')
    rows = media(cdp)
    if track is None:
        assert not rows, (label, rows)
        note('music-'+label, players=0)
        return
    first, = rows
    p.wait_for_timeout(250)
    last, = media(cdp)
    for audio in (first,last):
        assert audio['src']==BASE+f'/map-bgm/{track}.mp3' and not audio['paused']
        assert not audio['muted'] and audio['volume']>0
    assert last['time']>first['time']
    note('music-'+label, track=track, players=1, seconds=[first['time'],last['time']])


def music_disconnect(p, cdp):
    before = audit(read(p))
    counters = writes()
    assert before['phase']=='selecting'
    try:
        p.context.set_offline(True)
        p.locator('main[data-sync=waiting]').wait_for()
        music(p,cdp,'disconnected')
        streams(p,'selection-disconnected',0)
    finally:
        p.context.set_offline(False)
    ui.phase(p,'selecting')
    music(p,cdp,'restored',0)
    streams(p,'selection-restored')
    assert audit(read(p)) == before and counters == writes()


def run(browser, site):
    legacy = ROOT.parents[1]/'client-11-offline'/ROOT.name
    assert legacy.resolve() == legacy and legacy != ROOT
    assert (legacy/'web/chat-emotes/icons.css').is_file()
    sha = subprocess.check_output(['git','rev-parse','HEAD'], cwd=legacy, text=True).strip()
    assert not subprocess.check_output(['git','status','--porcelain'], cwd=legacy)
    subprocess.run(['git','diff','--exit-code','--quiet',sha,'--','web'], cwd=ROOT, check=True)
    old = preview(browser, legacy/'web')
    note('synthetic-offline-preview', offlineCommit=sha, **old)
    ctx = browser.new_context(viewport={'width': 1360, 'height': 920}, service_workers='block')
    ctx.route('**/*', ui.only_local)
    p = ctx.new_page()
    p.add_init_script(OBSERVE)
    p.set_default_timeout(22000)
    p.on('pageerror', lambda exc: ui.errors.append(type(exc).__name__))
    p.on('websocket', lambda _: ui.errors.append('websocket'))
    scripts = set()
    def response(r):
        if r.request.resource_type == 'script':
            scripts.add(urlsplit(r.url).path.lstrip('/'))
            if r.status != 200:
                ui.errors.append('script failed')
    p.on('response', response)
    p.goto(ui.URL)
    ui.phase(p, 'offline')
    assert '1707' not in p.locator('body').inner_text() and '重制版' in p.title()
    assert p.evaluate('()=>!window.LiveConnection && !window.worldPreview && !!window.RemakeConnection')
    streams(p, 'ui-offline', 0)
    web = site.root/'web'
    verify_assets(p, web)
    timeout_login(p)
    p.locator('#entry-music summary').click()
    assert not p.locator('#bgm-enabled').is_checked()
    with p.expect_response(lambda r: r.url==BASE+'/map-bgm/6.mp3' and r.status in (200,206)):
        p.locator('#bgm-enabled').check()
    p.locator('#bgm-status').filter(has_text='正在播放').wait_for()
    with p.expect_response(lambda r: r.url==BASE+'/map-bgm/0.mp3' and r.status in (200,206)):
        assert ui.login(p, 'A') == []
    p.locator('#bgm-status').filter(has_text='正在播放').wait_for()
    p.locator('#bgm-enabled').uncheck()
    p.locator('#bgm-status').filter(has_text='已关闭').wait_for()
    p.locator('#entry-music summary').click()
    note('music',login=6,selection=0,disabled=True)
    streams(p, 'ui-manual-retry')
    ids = [ui.create(p, 0)]
    draft = duplicate(p)
    def adjusted(**fields):
        return {**draft, 'request_id': secrets.token_hex(16), 'name': ui.NAMES[1], **fields}
    probe(p, 'characters/create', adjusted(slot=0), 'SLOT_TAKEN')
    probe(p, 'characters/create', adjusted(selection_id=ui.creations[0]['selection_id']), 'STALE_SELECTION')
    ids.extend(ui.create(p, i) for i in (1, 2))
    assert p.get_by_role('button', name='创建新角色').count() == 0
    s = read(p)
    check_roster(s['characters'], ids, [0, 1, 2], set())
    probe(p, 'characters/create', adjusted(name=ui.NAMES[3], version=s['version'],
          selection_id=s['selection_id']), 'FULL')
    ui.shot(p, 'full')
    previous = exercise(p, 0, ids[0])
    assert ui.login(p, 'B') == []
    ids.append(ui.create(p, 3))
    assert len(set(ids)) == 4
    s = read(p)
    def select(s, cid, epoch):
        return dict(epoch=epoch, version=s['version'], selection_id=s['selection_id'],
                    request_id=secrets.token_hex(16), slot=0, character_id=cid)
    probe(p, 'characters/select', select(s, ids[0], s['epoch']), 'NOT_OWNED', 403)
    exercise(p, 3, ids[3])
    for i in (1, 2):
        check_roster(ui.login(p, 'A'), ids, [0, 1, 2], range(i))
        s = read(p)
        assert s['epoch'] > previous
        probe(p, 'characters/select', select(s, ids[0], previous), 'STALE_SESSION')
        previous = exercise(p, i, ids[i])
    # Keep music enabled across the final A session, which has no intentional reload.
    cdp = p.context.new_cdp_session(p)
    for key, indices in [('A', [0, 1, 2]), ('B', [3])]:
        if key == 'A':
            p.locator('#entry-music summary').click()
            p.locator('#bgm-enabled').check()
            music(p,cdp,'login',6)
        check_roster(ui.login(p, key), ids, indices, indices)
        if key == 'A':
            music(p,cdp,'selecting',0)
            music_disconnect(p,cdp)
        i = indices[0]
        p.locator('#character-selection label').filter(has_text=ui.NAMES[i]).click()
        with p.expect_response(API+'characters/select') as selected:
            ui.click(p, '进入游戏')
        assert selected.value.status == 202
        world(p, i, ids[i], 1000)
        if key == 'A':
            music(p,cdp,'entered',101)
        ui.logout(p)
        if key == 'A':
            music(p,cdp,'logout',6)
            p.locator('#bgm-enabled').uncheck()
            music(p,cdp,'muted')
            p.locator('#entry-music summary').click()
        streams(p, 'ui-relogin-'+key, 0)
    cdp.detach()
    ctx.close()
    assert scripts == set(verify(render((web/'index.html').read_text()), True)) | {'world-data.js'}, scripts
    assert writes() == [6, 5, 6, 4, 0, 6], writes()
    assert not ui.errors, ui.errors
    note('ui-finished', scriptCount=len(scripts), submissions=writes(),
         movementRequests=ui.paths['/maps/057/movement.bin'], subscriptions=ui.paths['/api/events'])


def delta(before, after):
    diff = {k:after[k]-before[k] for k in ('accounts','characters','gold','bank','active')}
    assert before['active'] == 0 and diff == dict(accounts=0, characters=4, gold=4000, bank=0, active=0), diff
    return diff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', choices=PINS)
    parser.add_argument('--group', default='entry')
    args = parser.parse_args()
    site = Installation(args.candidate)
    assert site.baseline['active'] == 0
    ui.credentials = site.players(args.group)
    assert set(ui.credentials) == {'A', 'B'}
    ui.BASE, ui.URL = BASE, BASE+'/?mode=remake'
    suffix = ''.join(secrets.choice('星月春秋红河汉川山林金木水火土晴雨风云雪落花青海东南西北') for _ in range(5))
    ui.NAMES = [word+suffix for word in ('晨星','夏树','秋月','冬雪')]
    ui.ART = Path(tempfile.mkdtemp(prefix='entry-'+args.candidate+'-', dir=LAB))
    print(ui.ART, flush=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=True,
            args=['--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE ::1'])
        save(ui.ART/'run.json', dict(site.proof, chrome=browser.version, headless=True,
             before=site.baseline, system=site.system_id))
        try:
            run(browser, site)
        finally:
            browser.close()
    after = site.check()
    save(ui.ART/'report.json', dict(after=after, delta=delta(site.baseline, after), full=True))
    print('Entry checks passed', flush=True)


if __name__ == '__main__':
    main()
