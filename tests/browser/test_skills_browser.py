"""T052: offline Chrome skill projection through the actual live event chain.

Historical non-authenticated 66/68/4A/46 seed a synthetic ready snapshot.
No EventSource, gateway, login, SQL or game command is used or permitted.
"""
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'var/skills-browser'
sys.path.insert(0, str(ROOT / 'gateway'))
from entry import map_entry
from gameplay import inventory_entry
from skills import skill_list, skill_points

SOURCES = ['web/index.html', 'web/world-player.js', 'web/live-connection.js',
           'web/gameplay-ui.js', 'web/skill-ui.js', 'web/skill-catalog.js',
           'gateway/entry.py', 'gateway/gameplay.py', 'gateway/skills.py',
           'tests/fixtures/transition-entry-fixture.json',
           'tests/fixtures/gameplay-fixture.json', 'tests/fixtures/entry-packets.json',
           'tests/browser/test_skills_browser.py']
NAMES = ['回避术', '强击术', '反击术', '昏迷术', '抢夺术', '治愈术', '遮蔽术', '火球术',
         '群体昏迷术', '群体治疗术', '爆裂火焰', '施毒术', '火毒术', '解毒术', '荆棘术', '冰封术', '速攻术', '急行术']
DESCRIPTIONS = ['根据技能的熟练阶段无条件地回避的技能', '给对方造成加倍破坏的技能', '还击对方的技能',
                '使对方陷入昏迷状态的技能', '偷袭对方HP的技能', '恢复体力的技能', '降低双方的攻击伤害的技能',
                '喷火攻击技能', '使对象周边的敌人陷入昏迷状态', '使对象周边的我方回复HP',
                '指定区域内使用的喷火攻击技能', '双方防毒素时一定时间内释放伤害的技能',
                '双方释放火技能时在一定时间内释放伤害的技能', '使对象能够净化毒素',
                '使对方在一定时间内的移动速度减慢', '使对方在一定时间内的攻击速度减慢',
                '使对方在一定时间内的攻击速度提高', '使对方在一定时间内的移动速度提高']


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES}


def snapshot():
    entry = json.loads((ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
    history = json.loads((ROOT / 'tests/fixtures/gameplay-fixture.json').read_text())
    skills = json.loads((ROOT / 'tests/fixtures/entry-packets.json').read_text())
    world = map_entry(bytes.fromhex(next(p for p in entry['entry_packets'] if p.startswith('66'))), 0)
    world.update(inventory=inventory_entry(bytes.fromhex(next(p['data'] for p in history if p['data'].startswith('68')))),
                 drops={}, drop_generation=0, combat={'target': None, 'events': []},
                 pickup_pending={}, inventory_operation=None, npc_block_centers=[], pets_snapshot_complete=True,
                 skills=skill_list(bytes.fromhex(next(p['data'] for p in skills if p['op'] == 0x4a))),
                 skill_points=skill_points(bytes.fromhex(next(p['data'] for p in skills if p['op'] == 0x46))),
                 skills_snapshot_complete=True)
    assert len(world['skills']) == 18 and world['skill_points'] == 90
    player = world['player']
    player.update(name='OFFLINE 技能回放', hp=player['stats'][10], max_hp=player['stats'][12])
    latest = [dict(slot=0, cell=player['cell'], target=player['cell'], budget=player['budget'],
                   deadline=world['clock']['server_tick'], received_ms=0, delay_ms=0, position_valid=True)]
    return dict(offline=True, synthetic=True, mode='offline-fixture', phase='online', ready=True,
                epoch=52, last_event_id=0, metrics=[], latest=latest, map=world['map'],
                delay_ms=0, bridge_ms=0, world=world, npc_session={}, npc_capabilities={})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    state = snapshot()
    report = dict(status='running', offline=True, actual_game_server=False, real_browser=True,
                  synthetic_snapshot=True, synthetic_events=True,
                  commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  source_sha256=hashes(), steps=[], js_errors=[], forbidden_requests=[])
    requests = []

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            requests.append(self.path)
            if urlsplit(self.path).path.startswith('/api/'):
                self.send_error(403, 'Offline fixture forbids API')
                return
            super().do_GET()

        def do_POST(self):
            report['forbidden_requests'].append(dict(url=self.path, method='POST'))
            self.send_error(403, 'Offline fixture forbids POST')

    server = None
    try:
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'web')))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f'http://127.0.0.1:{server.server_port}'
        report['local_origin'] = origin
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True)
            try:
                report['browser_version'] = browser.version
                page = browser.new_page(viewport={'width': 1440, 'height': 1100}, service_workers='block')
                page.on('pageerror', lambda error: report['js_errors'].append(str(error)))

                def route(request_route):
                    request = request_route.request
                    u = urlsplit(request.url)
                    if not request.url.startswith(origin + '/') or u.path.startswith('/api/') or request.method != 'GET':
                        report['forbidden_requests'].append(dict(url=request.url, method=request.method))
                        request_route.abort()
                    else:
                        request_route.continue_()

                page.route('**/*', route)
                page.goto(origin + '/')
                page.wait_for_function('!!(window.worldPreview && window.gameplay && window.SkillPanel)')
                page.evaluate('''async state => {
                  const badge=document.createElement('div');badge.id='offline-evidence';
                  badge.textContent='T052 OFFLINE · 历史种子与合成事件回放 · 未连接游戏服务器';
                  badge.style='position:fixed;top:0;left:0;right:0;z-index:99999;background:#712b14;color:white;padding:10px;text-align:center';document.body.append(badge);
                  window.t052state=structuredClone(state);window.t052id=0;
                  window.t052emit=patch=>worldPreview.live.event({type:'skills_state',id:++t052id,epoch:52,
                    skills:structuredClone(t052state.world.skills),skill_points:90,complete:true,...patch});
                  await worldPreview.live.sync(state,worldPreview.live.generation);worldPreview.setPaused(true);
                }''', state)
                assert page.locator('#skills-panel').is_hidden()
                page.keyboard.press('i')
                assert page.locator('#skills-panel').is_visible()
                assert page.locator('#skills-toggle').get_attribute('aria-expanded') == 'true'
                rows = page.locator('#skills-list > details')
                assert rows.count() == 18
                expected = [f'{name} · 等级 {row["level"]} · 已投入 {row["allocated_sp"]} 点'
                            for name, row in zip(NAMES, state['world']['skills'])]
                assert rows.locator('summary').all_text_contents() == expected
                assert rows.locator('p').all_text_contents() == DESCRIPTIONS
                assert page.locator('#skills-points').inner_text() == '可用技能点 90'
                assert page.locator('#skills-mp').inner_text() == f'角色 MP {state["world"]["player"]["stats"][11]}'
                assert page.locator('#skills-panel button').count() == 3
                assert page.locator('#skill-self-cast').is_disabled()
                page.evaluate("document.querySelectorAll('#skills-list details').forEach(n=>n.open=true)")
                page.screenshot(path=str(OUT / '01-offline-baseline.png'), full_page=True)
                page.locator('#skills-panel').screenshot(path=str(OUT / '01-offline-skills.png'))
                report['baseline'] = dict(skills=state['world']['skills'], points=90, names=NAMES,
                                          descriptions=DESCRIPTIONS, mp=state['world']['player']['stats'][11])
                report['steps'].append('Historical 66/68/4A/46 seed real live.sync; I opens 18 exact original names/descriptions, levels, allocated SP and 90 available points; no cast without an explicit selection')
                page.keyboard.press('i')
                assert page.locator('#skills-panel').is_hidden()
                page.locator('#skills-toggle').click()
                assert page.locator('#skills-panel').is_visible()
                page.locator('#skills-toggle').click()
                assert page.locator('#skills-panel').is_hidden()
                page.keyboard.press('i')
                assert page.locator('#skills-panel').is_visible()

                # Focused edit controls receive actual browser keyboard input.
                page.evaluate('''()=>{const box=document.createElement('div');box.id='t052-focus';
                  box.innerHTML='<input id="t052-input"><textarea id="t052-textarea"></textarea><select id="t052-select"><option>i</option></select><div id="t052-edit" contenteditable="true">edit</div>';
                  document.querySelector('#skills-panel').prepend(box)}''')
                for selector in ('#t052-input', '#t052-textarea', '#t052-select', '#t052-edit'):
                    page.locator(selector).focus()
                    page.keyboard.press('i')
                    assert page.locator('#skills-panel').is_visible(), selector
                page.evaluate("document.activeElement.blur()")
                for key in ('Control+i', 'Meta+i', 'Alt+i', 'x'):
                    page.keyboard.press(key)
                    assert page.locator('#skills-panel').is_visible(), key
                for patch in ({'repeat': True}, {'isComposing': True}):
                    page.evaluate("patch=>document.dispatchEvent(new KeyboardEvent('keydown',{key:'i',bubbles:true,...patch}))", patch)
                    assert page.locator('#skills-panel').is_visible(), patch
                page.evaluate("document.querySelector('#t052-focus').remove()")
                report['steps'].append('I and toggle button both open/close; focused input/textarea/select/contenteditable, Ctrl/Meta/Alt combinations, repeat and composition do not toggle')

                page.evaluate("t052emit({type:'vitals',actor_kind:3,index:11,value:432})")
                assert page.evaluate('gameplay.world.player.stats[11]') == 432
                assert page.locator('#skills-mp').inner_text() == '角色 MP 432'
                page.evaluate("t052emit({skill_points:17})")
                assert page.locator('#skills-points').inner_text() == '可用技能点 17'
                report['steps'].append('Real event chain updates MP via vitals index11 to432 and skill points independently to17')

                original = page.locator('#skills-panel').inner_text()
                ignored = page.evaluate('''async()=>{const live=worldPreview.live,before=JSON.stringify(gameplay.world);
                  for(const epoch of [51,53])await t052emit({epoch,skills:[],skill_points:0});
                  const e=()=>({type:'skills_state',id:++t052id,epoch:52,skills:[],skill_points:0,complete:true});
                  await live.event(e(),live.generation-1);
                  await live.event(e(),live.generation,()=>false);
                  await live.sync({...t052state,world:{...t052state.world,skills:[]}},live.generation-1);
                  return {worldUnchanged:before===JSON.stringify(gameplay.world),epoch:live.epoch};}''')
                assert ignored == dict(worldUnchanged=True, epoch=52)
                assert page.locator('#skills-panel').inner_text() == original
                report['isolation'] = ignored
                report['steps'].append('Old/future epoch skill events, old generation event/snapshot and invalid stream revision callback leave world and panel text unchanged')

                # Directory replacement is a test-only missing-entry/literal-text fixture.
                # The production SkillPanel and event reducers remain unmodified.
                page.evaluate('''()=>{window.t052catalog=SkillCatalog;const entries={...SkillCatalog.entries};
                  delete entries[31];entries[6]={...entries[6],name:'<img src=x onerror="window.t052xss=1">',description:'原文@<script>window.t052xss=2</script>@@&'};
                  window.SkillCatalog={...SkillCatalog,entries};
                  return t052emit({skills:[{skill:6,level:0,allocated_sp:70},{skill:31,level:0,allocated_sp:65535}]});}''')
                assert rows.count() == 2
                assert rows.nth(0).locator('summary').text_content() == '<img src=x onerror="window.t052xss=1"> · 等级 0 · 已投入 70 点'
                assert rows.nth(0).locator('p').text_content() == '原文@<script>window.t052xss=2</script>@@&'
                assert rows.nth(1).locator('summary').text_content() == '技能 31 · 等级 0 · 已投入 65535 点'
                assert rows.nth(1).locator('p').text_content() == '此技能的原版说明尚未收录。'
                assert page.locator('#skills-list img, #skills-list script').count() == 0
                assert page.evaluate('window.t052xss === undefined')
                page.evaluate("document.querySelectorAll('#skills-list details').forEach(n=>n.open=true)")
                page.screenshot(path=str(OUT / '02-offline-literal-fallback.png'), full_page=True)
                page.locator('#skills-panel').screenshot(path=str(OUT / '02-offline-literal-panel.png'))
                page.evaluate('window.SkillCatalog=t052catalog;t052emit({})')
                report['steps'].append('Synthetic level0 rows stay visible; omitted catalog ID31 uses numeric fallback; markup/@/@@/& remain exact text with no img/script or script execution')

                page.evaluate('t052emit({complete:false})')
                assert rows.count() == 0
                assert page.locator('#skills-status').inner_text() == '等待服务器完整同步技能'
                assert page.locator('#skills-points').inner_text() == '可用技能点 —'
                page.screenshot(path=str(OUT / '03-offline-incomplete.png'), full_page=True)
                page.evaluate('t052emit({skills:[],skill_points:0})')
                assert rows.count() == 0
                assert page.locator('#skills-status').inner_text() == '服务器已确认当前没有角色技能'
                assert page.locator('#skills-points').inner_text() == '可用技能点 0'
                page.evaluate('''async()=>{const state=structuredClone(t052state);state.world.skills_snapshot_complete=false;
                  await worldPreview.live.sync(state,worldPreview.live.generation);worldPreview.setPaused(true);}''')
                assert rows.count() == 0
                assert page.locator('#skills-status').inner_text() == '等待服务器完整同步技能'
                page.evaluate('t052emit({})')
                assert rows.count() == 18
                report['steps'].append('Incomplete event and sync hide stale populated rows/points; complete empty list is distinct and shows0 points; complete event restores18 rows')

                page.evaluate("t052emit({type:'connection',status:'closed'})")
                assert page.evaluate('gameplay.world === null && !worldPreview.live.ready')
                assert rows.count() == 0
                assert page.locator('#skills-points').inner_text() == '可用技能点 —'
                assert page.locator('#skills-mp').inner_text() == '角色 MP —'
                page.evaluate('t052emit({})')
                assert rows.count() == 0
                page.screenshot(path=str(OUT / '04-offline-disconnected.png'), full_page=True)
                report['steps'].append('Connection closed clears world, list, points and MP; later same-epoch skill event cannot repopulate while not ready')
                assert not report['js_errors'], report['js_errors']
                assert not report['forbidden_requests'], report['forbidden_requests']
                assert hashes() == report['source_sha256'], 'Sources changed during verification; rerun on final sources'
                report.update(status='passed', api_requests=0, static_requests=len(requests),
                              limitations=['Offline SSE-shaped event projection, not EventSource transport or real server evidence',
                                           'No login, skill casting, learning/upgrading, pet skills, shortcut bar, persistence or Windows comparison',
                                           'Missing catalog and markup are explicit synthetic UI robustness fixtures, not current server records'])
            finally:
                browser.close()
    except Exception as error:
        report.update(status='failed', failure=f'{type(error).__name__}: {error}')
        raise
    finally:
        if server:
            server.shutdown()
            server.server_close()
        (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
