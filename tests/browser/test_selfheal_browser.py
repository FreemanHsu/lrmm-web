"""T062: synthetic/offline self-heal controls in actual Chrome.

Historical 66/68/4A/46 seed live.sync; only intercepted self-heal HTTP and
synthetic live.event updates are permitted. Never contacts a game gateway.
"""
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
from urllib.parse import urlsplit
import uuid

from playwright.sync_api import sync_playwright
from test_skills_browser import SOURCES as SKILL_SOURCES, snapshot

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'var/selfheal-browser'
SOURCES = SKILL_SOURCES + ['web/npc-ui.js', 'tests/browser/test_selfheal_browser.py']


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    seed = snapshot()
    seed['epoch'] = 62
    seed['world']['skill_operation'] = None
    player = seed['world']['player']
    assert player['hp'] == player['max_hp'] > 0 and player['stats'][11] == 915
    assert any(s['skill'] == 6 and s['level'] == 5 for s in seed['world']['skills'])
    report = dict(status='running', offline=True, synthetic=True, real_browser=True,
                  actual_game_server=False, source_sha256=hashes(),
                  commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  steps=[], js_errors=[], forbidden_requests=[], intercepted_requests=[], observations=[])
    static_requests, server_api_requests, held = [], [], []

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if urlsplit(self.path).path.startswith('/api/'):
                server_api_requests.append(self.path)
                self.send_error(403, 'Offline: API forbidden')
                return
            static_requests.append(self.path)
            super().do_GET()

        def do_POST(self):
            server_api_requests.append(self.path)
            self.send_error(403, 'Offline: POST forbidden')

    server = None
    try:
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'web')))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f'http://127.0.0.1:{server.server_port}'
        report['local_origin'] = origin
        assert server.server_port != 18800
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True)
            try:
                report['browser_version'] = browser.version
                page = browser.new_page(viewport={'width': 1440, 'height': 1100}, service_workers='block')
                page.on('pageerror', lambda error: report['js_errors'].append(str(error)))

                def route(r):
                    request, url = r.request, urlsplit(r.request.url)
                    if request.url == origin + '/api/skill/self-heal' and request.method == 'POST':
                        body = request.post_data_json
                        assert set(body) == {'epoch', 'request_id', 'expected'}, body
                        assert body['expected'] == {'skill': 6, 'level': 5}
                        assert str(uuid.UUID(body['request_id'])) == body['request_id']
                        report['intercepted_requests'].append(dict(method='POST', path=url.path, body=body, synthetic=True))
                        held.append((r, body))
                    elif request.url.startswith(origin + '/') and not url.path.startswith('/api/') and request.method == 'GET':
                        r.continue_()
                    else:
                        report['forbidden_requests'].append(dict(url=request.url, method=request.method))
                        r.abort()

                page.route('**/*', route)
                page.goto(origin + '/')
                page.wait_for_function('!!(window.worldPreview && window.gameplay && window.SkillPanel)')
                page.evaluate('''async state => {
                  const badge=document.createElement('div');badge.id='offline-evidence';
                  badge.textContent='T062 SYNTHETIC / OFFLINE · HTTP拦截＋合成事件 · 未连接游戏服务器，无真实施放';
                  badge.style='position:fixed;top:0;left:0;right:0;z-index:99999;background:#712b14;color:white;padding:10px;text-align:center';document.body.append(badge);
                  window.t062seed=structuredClone(state);window.t062id=0;
                  window.t062emit=patch=>worldPreview.live.event({id:++t062id,epoch:worldPreview.live.epoch,...patch});
                  window.t062sync=async epoch=>{const s=structuredClone(t062seed);s.epoch=epoch;
                    await worldPreview.live.sync(s,worldPreview.live.generation);worldPreview.setPaused(true)};
                  await t062sync(62);
                }''', seed)

                def emit(event):
                    page.evaluate('e=>t062emit(e)', event)

                def operation(body, status, **extra):
                    return dict(kind='self_heal', request_id=body['request_id'], epoch=body['epoch'], status=status, **extra)

                def release(body, status='pending'):
                    r, actual = held.pop(0)
                    assert actual == body
                    r.fulfill(status=200, content_type='application/json', body=json.dumps(operation(body, status)))
                    page.wait_for_function('!gameplay.busy')

                def cast(double=False):
                    page.locator('#skill-self-select').click()
                    assert page.locator('#skill-self-cast').is_enabled()
                    before = len(report['intercepted_requests'])
                    if double:
                        box = page.locator('#skill-self-cast').bounding_box()
                        page.mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2, click_count=2)
                    else:
                        page.locator('#skill-self-cast').click()
                    page.wait_for_function('gameplay.world.skill_operation?.status === "pending"')
                    page.wait_for_timeout(50)
                    assert len(report['intercepted_requests']) == before + 1
                    assert len(held) == 1
                    return held[0][1]

                def blocked():
                    for name in ('skill-self-select', 'skill-self-cast', 'skill-self-cancel',
                                 'battle-attack', 'battle-stop', 'drop-pickup',
                                 'inventory-use-hp', 'inventory-move', 'inventory-cancel'):
                        assert page.locator('#' + name).is_disabled(), name
                    assert page.locator('#bag-grid button:enabled').count() == 0

                def shot(name):
                    page.locator('#skills-panel').screenshot(path=str(OUT / name))

                assert page.locator('#skills-panel').is_hidden()
                page.keyboard.press('i')
                assert page.locator('#skills-panel').is_visible()
                assert page.locator('#skills-mp').inner_text() == '角色 MP 915'
                page.locator('#skill-self-select').click()
                assert '满HP仍消耗70 MP' in page.locator('#skill-self-note').inner_text()
                assert page.locator('#skill-self-cast').is_enabled()
                shot('01-full-hp-selected.png')
                page.locator('#skill-self-cancel').click()
                assert page.locator('#skill-self-cast').is_disabled()
                page.keyboard.press('i')
                assert page.locator('#skills-panel').is_hidden()
                page.keyboard.press('i')
                assert not report['intercepted_requests']
                report['steps'].append('Actual I toggles panel only; actual select/cancel produce zero requests; full HP selection explicitly warns of70 MP consumption')

                # Enable real inventory controls before verifying pending disables them.
                pocket = seed['world']['inventory']['pocket']
                slot = next(k for k,v in pocket.items() if v['item'] == 3704)
                empty = next(str(i) for i in range(80) if str(i) not in pocket)
                page.locator(f'#bag-grid [data-slot="{slot}"]').click()
                page.locator(f'#bag-grid [data-slot="{empty}"]').click()
                assert page.locator('#inventory-use-hp').is_enabled()
                assert page.locator('#inventory-move').is_enabled()
                emit(dict(type='entity', entity=dict(key='4:250', id=250, kind=4, resource=419,
                                                   hp=100, max_hp=100, level=1, status=0, cell=player['cell'])))
                page.locator('#monster-list').select_option('4:250')
                assert page.locator('#battle-attack').is_enabled()
                emit(dict(type='drop', drop=dict(id=250, kind=0, item=3704, count=1, cell=player['cell'])))
                page.locator('#drop-list').select_option('250')
                assert page.locator('#drop-pickup').is_enabled()
                first = cast(double=True)
                blocked()
                page.screenshot(path=str(OUT / '02-pending-full-page.png'), full_page=True)
                emit(dict(type='vitals', actor_kind=3, index=10, value=player['hp']))
                assert '已确认治愈术' not in page.locator('#skill-operation-status').inner_text()
                shot('02-pending-partial-hp.png')
                emit(dict(type='vitals', actor_kind=3, index=11, value=845))
                assert page.locator('#skills-mp').inner_text() == '角色 MP 845'
                assert '已确认治愈术' not in page.locator('#skill-operation-status').inner_text()
                emit(dict(type='skill_operation', operation=operation(first, 'confirmed')))
                assert '服务器已确认治愈术' in page.locator('#skill-operation-status').inner_text()
                release(first)
                assert page.evaluate('gameplay.world.skill_operation.status') == 'confirmed'
                shot('03-confirmed-before-http-pending.png')
                report['steps'].append('Actual double click sends one fixed request; pending disables previously enabled battle/inventory controls; HP-only and HP+MP events never infer success; matching synthetic confirmed survives late HTTP pending')

                page.evaluate('t062sync(63)')
                second = cast()
                release(second)
                blocked()
                report['observations'].append(dict(case='HTTP pending after busy clears',
                    enabled_bag_slots=page.locator('#bag-grid button:enabled').count()))
                emit(dict(type='vitals', actor_kind=3, index=11, value=845))
                assert '已确认治愈术' not in page.locator('#skill-operation-status').inner_text()
                emit(dict(type='skill_operation', operation=operation(second, 'rejected', raw_result=4)))
                assert '共享冷却未结束' in page.locator('#skill-operation-status').inner_text()
                assert '服务器拒绝施放' in page.locator('#skill-operation-status').inner_text()
                shot('04-rejected-result4.png')
                report['steps'].append('HTTP pending keeps primary actions disabled after fetch resolves; MP-only remains pending; synthetic rejected result4 explicitly says shared cooldown has not ended')

                page.evaluate('t062sync(64)')
                third = cast()
                emit(dict(type='connection', status='closed'))
                assert page.evaluate('gameplay.world === null && !worldPreview.live.ready')
                assert page.locator('#skill-self-select').is_disabled()
                assert page.locator('#skill-self-cast').is_disabled()
                assert page.locator('#skill-operation-status').inner_text() == ''
                shot('05-disconnected-cleared.png')
                release(third, 'confirmed')
                assert page.evaluate('gameplay.world === null')
                page.evaluate('t062sync(65)')
                emit(dict(type='skill_operation', epoch=64, operation=operation(third, 'confirmed')))
                assert page.locator('#skill-operation-status').inner_text() == ''
                assert len(report['intercepted_requests']) == 3
                report['steps'].append('Connection closed clears selection/world/status; late synthetic HTTP confirmed cannot restore it; recovered epoch ignores old event and produces no automatic retry')

                fourth = cast()
                page.evaluate('t062sync(66)')
                release(fourth, 'confirmed')
                assert page.locator('#skill-operation-status').inner_text() == ''
                assert page.evaluate('gameplay.world.skill_operation === null && !gameplay.skillPanel.selected')
                assert page.locator('#skills-mp').inner_text() == '角色 MP 915'
                report['steps'].append('New live.sync world before old HTTP confirmed stays clean with915 MP, no selection and no copied operation')

                emit(dict(type='vitals', actor_kind=3, index=11, value=69))
                assert page.locator('#skill-self-select').is_disabled()
                assert page.locator('#skill-self-cast').is_disabled()
                shot('06-insufficient-mp.png')
                page.evaluate('t062sync(67)')
                emit(dict(type='vitals', actor_kind=3, index=10, value=0))
                assert page.locator('#skill-self-select').is_disabled()
                assert page.locator('#skill-self-cast').is_disabled()
                shot('07-zero-hp.png')
                assert len(report['intercepted_requests']) == 4
                assert len({r['body']['request_id'] for r in report['intercepted_requests']}) == 4
                report['steps'].append('MP69 and HP0 disable actual selection/cast controls without requests; all4 explicit requests use different UUIDs and only epoch/request_id/expected')
                assert not held
                assert not report['js_errors'], report['js_errors']
                assert not report['forbidden_requests'], report['forbidden_requests']
                assert not server_api_requests, server_api_requests
                assert hashes() == report['source_sha256'], 'Source changed during run; rerun against stable final source'
                report.update(status='passed', intercepted_self_heal_requests=4, allowed_network_api_requests=0,
                              static_requests=len(static_requests), source_stable=True,
                              limitations=['Synthetic HTTP/event projection only, not real skill casting, MP cost, cooldown or server outcome evidence',
                                           'No login, gateway, EventSource transport, SQL, assets mutation or game network',
                                           'Node T060 covers deeper ordering/state permutations; this suite covers actual Chrome DOM interaction'])
            finally:
                browser.close()
    except Exception as error:
        report.update(status='failed', failure=f'{type(error).__name__}: {error}')
        raise
    finally:
        if server:
            server.shutdown()
            server.server_close()
        report.update(static_server_api_requests=len(server_api_requests), static_requests=len(static_requests))
        (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'intercepted_self_heal_requests', 'allowed_network_api_requests', 'js_errors', 'source_stable')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
