"""Offline Chrome scenarios for the operator UI. All requests end in this process."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

UI = Path(__file__).resolve().parents[3] / 'internal/admin/ui'
BASE = 'http://127.0.0.1:18973/ops/'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
STANDARD = dict(experience=2, gold=2, drop_percent=100, respawn_seconds=5, market_percent=100,
                mix_percent=100, skill_percent=100, quest_percent=100, revive_gp=30,
                core_percent=100, fusion_percent=100)
CASUAL = dict(STANDARD, experience=3, core_percent=150, fusion_percent=125)
TEST = dict(STANDARD, experience=5, gold=5)
SAMPLE = dict(xp=4800, gp=4000, shared=20, potion=20, fusion=100, skill=10, restoration=30,
              quest=600, respawn=5, core=40, chance=80)


def scenario(browser, role, test_world, width):
    ctx = browser.new_context(service_workers='block', viewport={'width': width, 'height': 800})
    page = ctx.new_page()
    page.set_default_timeout(5000)
    errors, calls = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    build = dict(id='c' * 64, base='b' * 64, format=2, counts={'maps': 47, 'items': 81}, changes={'items': 1, 'maps': 0})
    rules = [dict(version=n, author='fixture', at=0, data=dict(manifest=m, values=v)) for n, m, v in (
        (4, build['id'], STANDARD), (3, build['id'], CASUAL), (2, build['id'], TEST), (1, build['base'], STANDARD))]
    snapshot = dict(name='fixture', role=role, build=build, data=dict(rules=rules),
                    current=dict(version=4, values=STANDARD), test_world=test_world,
                    presets=dict(standard=STANDARD, casual=CASUAL, test=TEST))
    preview = dict(version=4, before_values=STANDARD, after_values=CASUAL, before=SAMPLE,
                   after=dict(SAMPLE, xp=7200, core=60, chance=100), token='fixture-token', summary='离线草稿')

    def intercept(route):
        req = route.request
        if not req.url.startswith(BASE):
            errors.append('unexpected origin')
            return route.abort()
        path = req.url[len(BASE):]
        if path in ('', 'admin.js', 'admin.css') and req.method == 'GET':
            return route.fulfill(path=UI / (path or 'index.html'))
        if req.method == 'POST' and path in ('login', 'read', 'preview', 'logout'):
            calls.append(path)
            return route.fulfill(json={'read': snapshot, 'preview': preview}.get(path, {'ok': True}))
        errors.append('unexpected request')
        return route.abort()

    ctx.route('**/*', intercept)
    page.goto(BASE)
    page.locator('[name=name]').fill('fixture')
    page.locator('#login [name=password]').fill('offline-example')
    page.locator('#login button').click()
    page.locator('#refresh:enabled').wait_for()
    assert page.locator('#increments dd').all_text_contents() == ['+1', '0']
    assert '内容版本不同' in page.locator('#rules').inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    assert page.locator('#preset').is_visible() == (role == 'maintainer')
    assert page.locator('#values [name=core_percent]').is_editable() == (role == 'maintainer')
    assert page.locator('[data-action=rollback]').count() == (1 + int(test_world) if role == 'maintainer' else 0)
    assert page.locator('option[value=test]').count() == int(test_world)
    if role == 'maintainer':
        publish = page.locator('[data-action=publish]')
        if not test_world:
            page.locator('[name=gold]').fill('5')
            publish.click()
            page.locator('#status.error').wait_for()
            assert '仅限隔离测试世界' in page.locator('#status').inner_text() and 'preview' not in calls
        page.locator('#preset').select_option('casual')
        assert page.locator('[name=core_percent]').input_value() == '150'
        assert '变更 3 项' in page.locator('#draft-info').inner_text()
        publish.click()
        page.locator('#preview[open]').wait_for()
        assert '每千次有效击杀' in page.locator('#diff').inner_text()
        assert 'fixture-token' not in page.content()
        page.keyboard.press('Escape')
        page.locator('[data-version="3"]').click()
        page.locator('#preview[open]').wait_for()
        assert '采用 v3' in page.locator('#diff').inner_text()
        page.locator('#cancel').click()
        preview['version'] += 1
        publish.click()
        page.locator('#status.error').filter(has_text='已更新').wait_for()
        assert '已更新' in page.locator('#status').inner_text()
        assert not page.locator('#preview').is_visible() and calls.count('preview') == 3
    page.locator('#logout').click()
    page.locator('#login button:enabled').wait_for()
    assert 'fixture' not in page.content() and not errors, errors
    ctx.close()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    for key in list(os.environ):
        if key.startswith(('S1_', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            os.environ.pop(key)
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=CHROME, headless=True, args=['--no-proxy-server'])
        try:
            for args in [('operator', False, 1280), ('viewer', True, 1366),
                         ('maintainer', False, 390), ('maintainer', True, 1440)]:
                scenario(chrome, *args)
            print('offline UI only:', chrome.version, '4 scenarios passed')
        finally:
            chrome.close()
