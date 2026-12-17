"""S9-A live operator test, invoked only by server/s1 s9a on this tree's e2e profile."""
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[4]
if (not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web')
        or Path(__file__).resolve() != ROOT / 'server/acceptance/v010/admin/browser.py'):
    raise SystemExit('Requires the independent v0.10 acceptance tree and enabled assertions')
sys.path.insert(0, str(ROOT))
from server.acceptance.s8a import browser as ops


def fields(page):
    return {el.get_attribute('name'): int(el.input_value()) for el in page.locator('#values input').all()}


def pick(page, snapshot, key):
    page.locator('#preset').select_option(key)
    assert fields(page) == snapshot['presets'][key]
    assert page.locator('#preset').input_value() == key


def inspect(page, state, role):
    build = state['build']
    assert build['format'] == 2 and build['base'] in page.locator('#build-base').inner_text()
    assert build['id'] in page.locator('#build').inner_text()
    assert isinstance(build['changes'], dict)
    assert page.locator('#increments dd').all_text_contents() == [
        f'+{n}' if n > 0 else str(n) for n in build['changes'].values()]
    assert state['test_world'] is True and set(state['presets']) == {'standard', 'casual', 'test'}
    assert '隔离测试世界' in page.locator('#world-kind').inner_text()
    assert page.locator('#preset').is_visible() == (role == 'maintainer')
    assert page.locator('#values input').count() == 11
    assert fields(page) == state['current']['values']
    for key in ['core_percent', 'fusion_percent', 'mix_percent']:
        assert page.locator(f'[name="{key}"]').is_editable() == (role == 'maintainer')
    if role != 'maintainer':
        assert not page.locator('[data-action=rollback]').count()
        blocked = ops.probe(page, 'preview', {'action': 'publish', 'values': state['presets']['test']}, 403)
        assert blocked['code'] == 'OPERATOR_DENIED'


def check_preview(page, result, prior, after):
    assert result['version'] == prior['version'] and result['before_values'] == prior['values']
    assert result['after_values'] == after
    for key, values in [('before', prior['values']), ('after', after)]:
        assert result[key]['core'] == (40 * values['core_percent'] + 99) // 100
        assert result[key]['chance'] == min(100, (80 * values['fusion_percent'] + 99) // 100)
        assert result[key]['fusion'] == values['mix_percent']
    text = page.locator('#diff').inner_text()
    assert '每千次有效击杀' in text and '合成成功率' in text


def run(browser, passwords):
    for role in ('viewer', 'operator'):
        page, state = ops.login(browser, role, passwords[role])
        inspect(page, state, role)
        ops.click(page, '#logout', 'logout')
        page.context.close()

    page, state = ops.login(browser, 'maintainer', passwords['maintainer'])
    inspect(page, state, 'maintainer')
    other, concurrent = ops.login(browser, 'maintainer', passwords['maintainer'])
    initial = state['current']
    assert initial == concurrent['current']
    v = initial['version']
    presets = state['presets']
    for key in ('standard', 'casual', 'test'):
        pick(page, state, key)
    info = ops.preview(page, 'publish')
    check_preview(page, info, initial, presets['test'])
    page.locator('#cancel').click()
    assert ops.read(page)['current'] == initial

    page.locator('[name=core_percent]').fill('301')
    assert page.locator('#preset').input_value() == 'custom'
    page.locator('[data-action=publish]').click()
    page.locator('#status.error').filter(has_text='超出').wait_for()
    assert not page.locator('#preview').is_visible()
    blocked = ops.probe(page, 'preview',
                        {'action': 'publish', 'values': dict(initial['values'], core_percent=301)}, 422)
    assert blocked['code'] == 'INVALID_RULES'
    assert ops.read(page)['current'] == initial

    key = 'standard' if initial['values'] == presets['casual'] else 'casual'
    pick(page, state, key)
    target = presets[key]
    check_preview(page, ops.preview(page, 'publish'), initial, target)
    pick(other, concurrent, 'test')
    ops.preview(other, 'publish')
    published = dict(version=v + 1, values=target)
    try:
        updated = ops.confirm(page)
        assert updated['current'] == published and updated['data']['audit'][0]['action'] == 'publish'
        assert fields(page) == target
        assert ops.click(other, '#confirm', 'confirm', 409)['code'] == 'STALE_RULES'
        other.locator('#refresh:enabled').wait_for()
        # Also catch a stale form *before* the second confirmation dialog.
        stale = ops.click(other, '[data-action=publish]', 'preview')
        assert stale['version'] == v + 1
        other.locator('#status.error').filter(has_text='已更新').wait_for()
        other.locator('#refresh:enabled').wait_for()
        assert not other.locator('#preview').is_visible()
        assert ops.read(other)['current'] == published
    finally:
        if page.locator('#preview').is_visible():
            page.locator('#cancel').click()
        latest = ops.read(page)
        if latest['current'] == published and latest['data']['audit'][0]['action'] == 'publish':
            rollback = ops.preview(page, 'rollback', f'[data-version="{v}"]')
            check_preview(page, rollback, published, initial['values'])
            restored = ops.confirm(page)
            assert restored['current'] == dict(version=v + 2, values=initial['values'])
            assert restored['data']['audit'][0]['action'] == 'rollback'
    assert ops.read(other)['current'] == dict(version=v + 2, values=initial['values'])
    for p in [page, other]:
        ops.click(p, '#logout', 'logout')
        p.locator('#login').wait_for()
        assert not p.locator('#values input').count() and not p.locator('#preset option').count()
        p.context.close()
    assert not ops.issues and not ops.ui.errors
    print(json.dumps(dict(suite='s9a', chrome=browser.version, versions=[v, v + 1, v + 2],
                          preset=key, build=state['build'], roles=ops.ROLES), sort_keys=True))


def main():
    ops.guard()
    passwords = {role: os.environ.pop('LRMM_' + role.upper()) for role in ops.ROLES}
    assert all(passwords.values()) and len(set(passwords.values())) == len(ops.ROLES)
    for key in list(os.environ):
        if key.startswith(('S1_', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            os.environ.pop(key)
    with ops.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ops.ui.CHROME, headless=True, args=['--no-proxy-server'])
        try:
            run(chrome, passwords)
        finally:
            chrome.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name, frame.lineno)
        raise SystemExit(type(exc).__name__) from None
