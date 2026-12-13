"""Local e2e only. Browser controls perform every successful state change."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
if (not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/server-s7-s8e/lrmm-web')
        or Path(__file__).resolve() != ROOT / 'server/acceptance/s8a/browser.py'):
    raise SystemExit('Requires the independent S8 acceptance tree and enabled assertions')
sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright
from server.acceptance.s7a.browser import battle, player, seen, send, ui, world

ORIGIN = 'http://127.0.0.1:18873'
OPS = ORIGIN + '/ops/'
ART = ROOT / 'var/s7/ops'
ROLES = ('viewer', 'operator', 'maintainer')
SLOT = '#shop-buy input[data-slot="0"][data-kind="8344"]'
issues = []


def guard():
    assert ui.BASE == 'http://[::1]:18872'
    assert ui.URL == ui.BASE + '/?mode=remake'
    profile = ROOT / 'var/s1/e2e'
    for part in ('server.pid', 'socket', 'data'):
        path = profile / part
        assert path.exists() and path.resolve() == path
    pid = (profile / 'server.pid').read_text().strip()
    assert pid.isdecimal() and int(pid) > 1
    command = subprocess.check_output(['ps', '-ww', '-p', pid, '-o', 'command='], text=True, timeout=5).strip()
    assert command == f"{ROOT / 'var/s1/lrmm'} serve e2e"
    assert ART.resolve() == ART and not (ART / 'report.json').is_symlink()
    ART.mkdir(parents=True, exist_ok=True)
    ui.ART = ART


def probe(page, path, body, expected):
    response = page.context.request.post(OPS + path, data=body, max_redirects=0,
        headers={'Origin': ORIGIN, 'X-LRMM-Admin': '1'})
    assert response.status == expected
    return response.json()


def click(page, selector, path, status=200):
    with page.expect_response(OPS + path) as result:
        page.locator(selector).click()
    response = result.value
    assert response.status == status
    assert response.request.method == 'POST'
    assert response.request.header_value('x-lrmm-admin') == '1'
    assert response.request.header_value('origin') == ORIGIN
    return response.json()


def updated(page, selector, path):
    with page.expect_response(OPS + 'read') as read:
        result = click(page, selector, path)
    assert read.value.status == 200
    page.locator('#refresh:enabled').wait_for()
    return result, read.value.json()


def login(browser, role, password):
    ctx = browser.new_context(service_workers='block', viewport={'width': 1360, 'height': 920})
    def local(route):
        if not route.request.url.startswith(OPS) or '?' in route.request.url:
            issues.append('external request')
            return route.abort()
        route.continue_()
    ctx.route('**/*', local)
    page = ctx.new_page()
    page.on('pageerror', lambda _: issues.append('script error'))
    page.set_default_timeout(15000)
    page.goto(OPS)
    probe(page, 'read', {'query': ''}, 401)
    page.locator('#login [name=name]').fill(role)
    page.locator('#login [name=password]').fill(password)
    profile, state = updated(page, '#login button', 'login')
    assert profile == {'name': role, 'role': role}
    assert any(c['httpOnly'] and c['path'] == '/ops/' and c['sameSite'] == 'Strict'
               for c in page.context.cookies(OPS))
    for headers in ({'Origin': ORIGIN}, {'X-LRMM-Admin': '1', 'Origin': ui.BASE}):
        assert ctx.request.post(OPS + 'read', data={'query': ''}, headers=headers,
                                max_redirects=0).status == 403
    assert state['role'] == role and state['name'] == role and not state['data']['characters']
    assert role in page.locator('#identity').inner_text()
    assert not page.locator('#login [name=password]').input_value()
    assert page.locator('#operate').is_visible() == (role != 'viewer')
    assert page.locator('[data-action=publish]').is_visible() == (role == 'maintainer')
    assert page.locator('#values [name=market_percent]').is_editable() == (role == 'maintainer')
    assert not page.evaluate('localStorage.length + sessionStorage.length')
    assert page.context.request.get(ui.BASE + '/api/state', max_redirects=0).status == 401
    return page, state


def read(page, query=''):
    page.locator('#query').fill(query)
    state = click(page, '#search button', 'read')
    page.locator('#refresh:enabled').wait_for()
    assert state['role'] in ROLES and state['build']['counts']['maps'] >= 37
    assert state['current']['version'] == state['data']['rules'][0]['version']
    assert page.locator('#stats dd').count() >= 12 and page.locator('#metrics dd').count() >= 5
    return state


def preview(page, action, extra=''):
    info = click(page, f'[data-action="{action}"]' + extra, 'preview')
    page.locator('#preview[open] #confirm:enabled').wait_for()
    assert info['token'] and info['summary'] and page.locator('#summary').text_content() == info['summary']
    assert info['token'] not in page.content()
    return info


def confirm(page):
    result, state = updated(page, '#confirm', 'confirm')
    assert result['ok'] is True and not page.locator('#preview').is_visible()
    return state


def account_action(page, action, name, password=''):
    page.locator('#account').fill(name)
    if password:
        page.locator('#password').fill(password)
    preview(page, action)
    assert not page.locator('#password').input_value()
    if password:
        assert password not in page.content()
    state = confirm(page)
    matches = [a for a in state['data']['accounts'] if a['account'] == name]
    assert len(matches) == 1 and matches[0]['disabled'] == (action == 'disable')
    assert state['data']['audit'][0]['action'] == action
    assert state['data']['audit'][0]['account'] == name


def check_disabled(browser, credentials):
    page = ui.open_page(browser)
    page.get_by_placeholder('账号').fill(credentials[0])
    page.get_by_placeholder('密码').fill(credentials[1])
    with page.expect_response(ui.BASE + '/api/login') as response:
        ui.click(page, '登录')
    assert response.value.status == 401
    page.context.close()


def draft(page, price):
    if not page.locator('#economy-panel').is_visible():
        page.locator('#economy-toggle').click()
    page.locator('#shop-open').click()
    slot = page.locator(SLOT + f'[data-price="{price}"]')
    slot.fill('1')
    assert f'{price} GP' in slot.get_attribute('aria-label')
    assert page.locator('#buy-total').inner_text().startswith(f'{price} GP')


def buy(page, price, count, balance):
    snapshot = world.reset(page)['world']
    assert int(snapshot['player']['gold']) == balance
    draft(page, price)
    battle.command(page, 'buy-submit')
    assert battle.meter(page, '#game-gold')[0] == balance - price
    assert page.locator(f'#game-bag li[data-kind="8344"][data-qty="{count}"]').count() == 1
    return balance - price


def edit(page, values):
    for key in ('experience', 'market_percent'):
        page.locator(f'#values [name="{key}"]').fill(str(values[key]))
    return preview(page, 'publish')


def publication(admin, actor, concurrent_admin):
    original = read(admin)['current']
    old = original['values']
    version = original['version']
    price = (20 * old['market_percent'] + 99) // 100
    changed = dict(old, experience=1 if old['experience'] != 1 else 2,
                   market_percent=150 if price != 30 else 125)
    revised = (20 * changed['market_percent'] + 99) // 100
    cancelled = edit(admin, dict(changed, experience=3))
    admin.locator('#cancel').click()
    assert not admin.locator('#preview').is_visible()
    assert read(admin)['current'] == original
    # A second authenticated browser keeps an independently valid preview.
    edit(concurrent_admin, dict(changed, experience=4))
    draft(actor, price)
    info = edit(admin, changed)
    assert info['before']['potion'] == price and info['after']['potion'] == revised
    assert info['before']['xp'] == 2400 * old['experience']
    assert info['after']['xp'] == 2400 * changed['experience']
    assert '药水价格' in admin.locator('#diff').inner_text()
    published = {'values': changed, 'version': version + 1}
    try:
        state = confirm(admin)
        assert state['current'] == published
        assert state['data']['audit'][0]['action'] == 'publish'
        stale = click(concurrent_admin, '#confirm', 'confirm', 409)
        assert stale['code'] == 'STALE_RULES'
        assert probe(admin, 'confirm', {'token': cancelled['token']}, 409)['code'] == 'PREVIEW_EXPIRED'
        assert read(admin)['current'] == published
        assert actor.locator(SLOT).get_attribute('data-price') == str(price)
        assert battle.command(actor, 'buy-submit', 409)['code'] == 'STALE_QUOTE'
        assert battle.meter(actor, '#game-gold')[0] == 1000
        assert not actor.locator('#game-bag li[data-kind="8344"]').count()
        balance = buy(actor, revised, 1, 1000)
    finally:
        # Never roll back a different operator's later changes.
        if admin.locator('#preview').is_visible():
            admin.locator('#cancel').click()
        state = read(admin)
        if state['current'] == published and state['data']['audit'][0]['action'] == 'publish':
            rollback = preview(admin, 'rollback', f'[data-version="{version}"]')
            assert rollback['after']['potion'] == price
            state = confirm(admin)
            assert state['current'] == {'version': version + 2, 'values': old}
            assert state['data']['audit'][0]['action'] == 'rollback'
            assert [r['version'] for r in state['data']['rules'][:3]] == [version + 2, version + 1, version]
    balance = buy(actor, price, 2, balance)
    world.record('preview, stale preview and quote, live purchase, rollback, purchase',
                 versions=[version, version + 1, version + 2], prices=[price, revised, price], balance=balance)
    return balance


def run(browser, passwords):
    (viewer, first), (operator, _), (admin, _) = [login(browser, name, passwords[name]) for name in ROLES]
    for page, body in [(viewer, {'action': 'announce', 'text': 'denied'}),
                       (operator, {'action': 'publish', 'values': first['current']['values']})]:
        assert probe(page, 'preview', body, 403)['code'] == 'OPERATOR_DENIED'
    # No acceptance login uses a pre-existing player account.
    ui.credentials = {key: (secrets.token_hex(16), secrets.token_urlsafe(18)) for key in 'AB'}
    for name, password in ui.credentials.values():
        account_action(operator, 'create', name, password)
    (a, cid), (b, bid) = [player(browser, i) for i in (0, 1)]
    assert a.context != b.context and cid != bid
    probe(a, 'read', {'query': ''}, 401)
    probe(a, 'preview', {'action': 'announce', 'text': 'denied'}, 401)
    secret = '私信' + secrets.token_hex(10)
    send(a, 'private', secret, ui.NAMES[1])
    seen(b, secret)
    message = '测试公告' + secrets.token_hex(8)
    operator.locator('#announcement').fill(message)
    preview(operator, 'announce')
    confirm(operator)
    for page in (a, b):
        seen(page, message)
        page.locator('#social-close').click()
    world.record('three admin roles, two independent players, denied actions and announcement')
    battle.command(a, 'grant-gold')
    concurrent_admin, _ = login(browser, 'maintainer', passwords['maintainer'])
    balance = publication(admin, a, concurrent_admin)
    click(concurrent_admin, '#logout', 'logout')
    probe(concurrent_admin, 'read', {'query': ''}, 401)
    concurrent_admin.context.close()
    secrets_in_use = [secret, *passwords.values(), *(p for _, p in ui.credentials.values())]
    for page, query in [(viewer, ui.NAMES[0]), (operator, ui.credentials['A'][0]), (admin, cid)]:
        snapshot = read(page, query)
        data = snapshot['data']
        assert len(data['characters']) == 1
        row = data['characters'][0]
        assert row['hero']['id'] == cid and row['hero']['name'] == ui.NAMES[0]
        assert int(row['hero']['gold']) == row['assets']['bound_gold'] == balance
        assert row['gp'][0]['balance_after'] == balance and len(row['gp']) == 3
        assert row['items'] and row['assets']['bag'][0]['bound']
        assert ui.NAMES[0] in page.locator('#characters').inner_text()
        text = json.dumps(snapshot, ensure_ascii=False) + page.content()
        assert all(value not in text for value in secrets_in_use)
        assert all(field not in json.dumps(snapshot) for field in
                   ('"password_hash"', '"password"', '"fingerprint"', '"token"', '"epoch"', '"expires_at"'))
        assert not read(page)['data']['characters']
        assert not page.locator('#characters').inner_text().strip()
    viewer.locator('#query').fill(ui.NAMES[0])
    click(viewer, '#search button', 'read')
    viewer.locator('#characters summary').filter(has_text='GP 流水').click()
    assert str(balance) in viewer.locator('#characters details[open]').inner_text()
    world.record('three exact lookup modes, bound wallet and ledger, no private or session data')
    name = ui.credentials['B'][0]
    account_action(operator, 'disable', name)
    assert b.context.request.get(ui.BASE + '/api/state', max_redirects=0).status == 401
    b.context.close()
    check_disabled(browser, ui.credentials['B'])
    account_action(operator, 'enable', name)
    again = world.page(browser)
    assert ui.login(again, 'B')[0]['id'] == bid
    world.enter(again, ui.NAMES[1], bid)
    state = read(viewer)
    audit = state['data']['audit'][:7]
    assert [entry['action'] for entry in audit] == [
        'enable', 'disable', 'rollback', 'publish', 'announce', 'create', 'create']
    assert all(entry['operator'] == entry['role'] ==
               ('maintainer' if entry['action'] in ('publish', 'rollback') else 'operator') for entry in audit)
    assert len({(e['operator'], e['request_id']) for e in audit}) == len(audit)
    assert name in viewer.locator('#audit').inner_text()
    for page in (viewer, operator, admin):
        click(page, '#logout', 'logout')
        page.locator('#login').wait_for()
        assert not page.locator('#workspace').is_visible()
        assert name not in page.content()
        probe(page, 'read', {'query': ''}, 401)
        page.context.close()
    for page in (a, again):
        ui.logout(page)
    assert not issues and not ui.errors
    world.record('active session revoked, disabled login blocked, re-enabled identity, audit and logout', audited=len(audit))
    (ART / 'report.json').write_text(json.dumps(dict(browser=browser.version, players=2, roles=ROLES,
        build=state['build']['id'], counts=state['build']['counts'], events=world.events), indent=2) + '\n')


def main():
    guard()
    passwords = {key: os.environ.pop('LRMM_' + key.upper()) for key in ROLES}
    assert all(passwords.values()) and len(set(passwords.values())) == len(ROLES)
    # Keep credentials out of the Playwright driver and Chromium environment.
    for key in list(os.environ):
        if key.startswith(('S1_USER_', 'S1_PASS_', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            os.environ.pop(key)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        try:
            run(browser, passwords)
        finally:
            browser.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # Playwright's default error text can include a value supplied to fill().
        stack = []
        tb = exc.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == __file__:
                stack.append(str(tb.tb_lineno))
            tb = tb.tb_next
        raise SystemExit(f'ops acceptance failed ({type(exc).__name__}) at lines {", ".join(stack)}') from None
