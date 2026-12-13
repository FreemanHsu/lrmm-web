"""Real S1 UI acceptance, only against the disposable e2e cluster on [::1]."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
BASE = 'http://[::1]:18872'
URL = BASE + '/?mode=remake'
ART = ROOT / 'var/s1/browser'
HEADS = [8569, 10719, 5624, 605]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
SALT = secrets.token_hex(3)
NAMES = [name + SALT for name in ['晨星', '夏树', '秋月', '冬雪', '清茶', '小满', '远山']]
errors = []
paths = Counter()
creations = {}


def only_local(route):
    req = route.request
    if not req.url.startswith(BASE + '/') or ('?' in req.url and req.url != URL):
        errors.append('unexpected destination')
        return route.abort()
    path = urlsplit(req.url).path
    paths[path] += 1
    route.continue_()


def phase(page, value):
    page.locator(f'main[data-sync="ready"][data-phase="{value}"]').wait_for()


def click(page, text):
    page.get_by_role('button', name=text, exact=True).click()


def shot(page, name):
    # Only blank login forms and the generated character names may appear.
    assert not page.get_by_placeholder('密码').input_value()
    assert not page.get_by_placeholder('账号').is_visible() or not page.get_by_placeholder('账号').input_value()
    page.screenshot(path=ART / (name + '.png'))


def open_page(browser):
    ctx = browser.new_context(viewport={'width': 1360, 'height': 920}, service_workers='block')
    ctx.route('**/*', only_local)
    page = ctx.new_page()
    page.set_default_timeout(15000)
    page.on('pageerror', lambda exc: errors.append(type(exc).__name__))
    page.on('websocket', lambda _: errors.append('websocket'))
    page.goto(URL)
    phase(page, 'offline')
    return page


def login(page, key, expected=200):
    phase(page, 'offline')
    page.get_by_placeholder('账号').fill(credentials[key][0])
    password = credentials[key][1] if expected != 401 else secrets.token_urlsafe(18)
    page.get_by_placeholder('密码').fill(password)
    with page.expect_response(BASE + '/api/login') as result:
        click(page, '登录')
    assert result.value.status == expected
    phase(page, 'selecting' if expected == 200 else 'offline')
    if expected != 200:
        assert ('密码错误' if expected == 401 else '已在线') in page.locator('#login-notice').inner_text()
        return
    assert not page.context.cookies(['http://127.0.0.1:18800/api/state', 'http://localhost:18800/api/state'])
    cookies = page.context.cookies(BASE + '/api/state')
    assert any(c['name'].endswith('_sid') and c['httpOnly'] and c['sameSite'] == 'Strict' for c in cookies)
    return result.value.json()['characters']


def create(page, index):
    click(page, '创建新角色')
    buttons = page.locator('button[data-template]')
    buttons.first.wait_for()
    assert buttons.count() == 4
    page.wait_for_function("Array.from(document.querySelectorAll('.templates img')).every(i=>i.naturalWidth>0)")
    page.locator(f'button[data-template="{index%4}"]').click()
    page.get_by_placeholder('输入角色名称').fill(NAMES[index])
    if index == 0:
        shot(page, '02-templates')
    with page.expect_response(BASE + '/api/characters/create') as result:
        click(page, '创建角色')
    assert result.value.status == 201
    creations[index] = result.value.request.post_data_json
    phase(page, 'selecting')
    page.locator('#character-selection label').filter(has_text=NAMES[index]).wait_for()
    return result.value.json()['id']


def check_character(c, index, cid):
    assert c['id'] == cid and c['name'] == NAMES[index] and c['slot'] == index % 2
    assert c['template'] == str(index) and c['type'] == index and c['head'] == HEADS[index]
    assert c['map'] == '057' and c['cell'] == [91, 110] and c['content_version'] == 1
    assert c['level'] == 1 and c['experience'] == c['gold'] == '0'
    stats = dict(str=5, dex=5, aim=5, luck=5, hp=100, mp=50)
    stats[['str', 'dex', 'aim', 'luck'][index]] = 6
    assert c['stats'] == stats


def world(page, index, cid):
    phase(page, 'online')
    canvas = page.locator('#world[data-player]')
    canvas.wait_for()
    assert canvas.get_attribute('data-player') == cid
    position = page.locator('#position').inner_text()
    assert NAMES[index] in position and '057' in position and '(91, 110)' in position
    assert page.locator('button:visible').all_inner_texts() == ['退出并下线']
    assert page.evaluate("""() => {
      const c = document.querySelector('#world'), ctx = c.getContext('2d');
      const pixels = ctx.getImageData(0, 0, c.width, c.height).data;
      return new Set(new Uint32Array(pixels.buffer)).size > 500 &&
        !Object.keys(localStorage).some(k=>k.startsWith('lrmm.')) &&
        Object.keys(sessionStorage).every(k=>k.startsWith('lrmm.remake.'));
    }""")
    return canvas.evaluate("""c => {
      const data=c.getContext('2d').getImageData(c.width/2-35,c.height/2-90,70,90).data;
      return new Uint32Array(data.buffer).reduce((s,n)=>Math.imul(s^n,16777619),2166136261);
    }""")


def enter(page, index, cid):
    phase(page, 'selecting')
    page.locator('#character-selection label').filter(has_text=NAMES[index]).click()
    with page.expect_response(BASE + '/api/characters/select') as result:
        click(page, '进入游戏')
    assert result.value.status == 202
    return world(page, index, cid)


def refresh(page, index, cid, pixels):
    before = paths['/api/login']
    with page.expect_response(BASE + '/api/state') as result:
        page.reload()
    state = result.value.json()
    assert result.value.status == 200 and state['ready']
    assert world(page, index, cid) == pixels and before == paths['/api/login']
    # Check the full authorized projection, including receipts and hidden UI,
    # as well as the visible slot labels. All accounts in this run are new.
    assert not any(name in json.dumps(state, ensure_ascii=False) for i, name in enumerate(NAMES)
                   if i // 2 != index // 2)
    own = {c['id'] for c in state['characters']}
    assert all(not op.get('character_id') or op['character_id'] in own for op in state['receipts'])
    check_character(state['world']['player'], index, cid)
    assert state['world']['player'] == state['characters'][index % 2]
    return state['characters']


def logout(page):
    click(page, '退出并下线')
    phase(page, 'offline')
    assert '已保存并下线' in page.locator('#login-notice').inner_text()
    assert not any(name in page.content() for name in NAMES)
    assert not page.get_by_placeholder('账号').input_value()
    assert not page.get_by_placeholder('密码').input_value()
    assert not any(c['name'].endswith('_sid') for c in page.context.cookies(BASE + '/api/state'))


def check_rejections(page, index, ids):
    # Additional protocol probes only. All player actions use the UI.
    client = page.context.request
    csrf = client.get(BASE + '/api/config').json()['csrf']
    headers = {'Origin': BASE, 'X-CSRF-Token': csrf}
    before = client.get(BASE + '/api/state').json()
    assert before['phase'] == 'selecting'
    def post(path, body, status, code=None):
        response = client.post(BASE + '/api/' + path, data=body, headers=headers, max_redirects=0)
        assert response.status == status, (path, response.status)
        data = response.json()
        if code:
            assert data == {'code': code, 'committed': False}
        return data
    replay = post('characters/create', creations[index], 201)
    assert replay['replayed'] and replay['id'] == ids[index]
    post('characters/create', {**creations[index], 'slot': 2}, 409, 'ID_CONFLICT')
    post('characters/select', dict(epoch=before['epoch'], version=before['version'],
         selection_id=before['selection_id'], request_id=secrets.token_hex(8),
         slot=0, character_id=ids[2-index]), 403, 'NOT_OWNED')
    for path in ('move', 'attack', 'trade'):
        post(path, {}, 501, 'UNAVAILABLE')
    assert before == client.get(BASE + '/api/state').json()


def run(browser):
    a, b = [open_page(browser) for _ in range(2)]
    shot(a, '01-login')
    login(a, 'A', 401)
    assert login(a, 'A') == []
    login(b, 'A', 409)
    assert login(b, 'B') == []
    ids = [create(a if i < 2 else b, i) for i in range(4)]
    assert len(set(ids)) == 4
    shot(a, '03-selection')
    shot(b, '04-selection')
    pages = [(a, 'A', 0), (b, 'B', 2)]
    actors = {}
    saved = {}
    for page, key, index in pages:
        roster = page.locator('#character-selection').inner_text()
        assert all((name in roster) == (i // 2 == index // 2) for i, name in enumerate(NAMES))
        actors[index] = enter(page, index, ids[index])
        shot(page, f'world-{index}')
        before = paths.copy()
        page.locator('#world').click(position={'x': 180, 'y': 195})
        page.keyboard.press('i')
        page.wait_for_timeout(250)
        assert not any(path.startswith('/api/') for path in paths - before)
        saved[key] = refresh(page, index, ids[index], actors[index])
        assert len(saved[key]) == 2
        for j, character in enumerate(saved[key], index):
            check_character(character, j, ids[j])
    print('双账号、拒绝分支、四模板、057、刷新和禁用交互通过', flush=True)
    before = paths.copy()
    a.context.set_offline(True)
    a.locator('main[data-sync="waiting"]').wait_for()
    with a.expect_response(BASE + '/api/state') as recovered:
        a.context.set_offline(False)
    assert recovered.value.status == 200 and paths['/api/events'] > before['/api/events']
    assert paths['/api/login'] == before['/api/login'], 'unexpected re-login'
    recovered_pixels = world(a, 0, ids[0])
    shot(a, 'recovered')
    assert recovered_pixels == actors[0], ('recovered avatar crop', recovered_pixels, actors[0])
    logout(a)
    assert login(a, 'A') == saved['A']
    click(a, '取消选角')
    phase(a, 'offline')
    assert '已取消选角' in a.locator('#login-notice').inner_text()
    assert login(a, 'A') == saved['A']
    assert enter(a, 0, ids[0]) == actors[0]
    print('断流重订阅、正常下线、复登与取消通过，开始重启', flush=True)
    subprocess.run(['server/s1', 'restart', 'e2e'], cwd=ROOT, check=True, timeout=120)
    for page, key, index in pages:
        with page.expect_response(BASE + '/api/state') as expired:
            page.reload()
        assert expired.value.status == 401
        phase(page, 'offline')
        assert not page.locator('#world').is_visible()
        assert not any(name in page.content() for name in NAMES)
        assert login(page, key) == saved[key]
        check_rejections(page, index, ids)
        assert enter(page, index, ids[index]) == actors[index]
        shot(page, f'restart-{index}')
        logout(page)
        assert login(page, key) == saved[key]
        j = index + 1
        actors[j] = enter(page, j, ids[j])
        assert refresh(page, j, ids[j], actors[j]) == saved[key]
        shot(page, f'world-{j}')
        logout(page)
    assert len(set(actors.values())) == 4
    assert not errors, errors
    assert paths['/api/characters/create'] == 4
    assert not paths['/live-connection.js']
    assert {p for p in paths if p.startswith('/api/')} == {
        '/api/' + p for p in ['config', 'login', 'state', 'events', 'logout',
                             'characters/create', 'characters/select', 'characters/cancel', 'characters/templates']}
    summary = {'browser': browser.version, 'api_requests': {k: v for k, v in paths.items() if k.startswith('/api/')},
               'distinct_avatar_crops': len(set(actors.values())), 'restart': True, 'errors': errors,
               'post_restart_probes_per_account': ['replayed', 'ID_CONFLICT', 'NOT_OWNED', 'UNAVAILABLE x3'],
               'screenshots': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in ART.glob('*.png')}}
    (ART / 'report.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('重启失效、双账号重登、四角色属性和画面复验通过', flush=True)


if __name__ == '__main__':
    credentials = {k: (os.environ.pop('S1_USER_' + k), os.environ.pop('S1_PASS_' + k)) for k in 'AB'}
    ART.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        chrome = playwright.chromium.launch(executable_path=CHROME, headless=True, args=['--no-proxy-server'])
        try:
            run(chrome)
        finally:
            chrome.close()
