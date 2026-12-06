"""T046: local offline Chrome integration of passive equipment SSE projections.

Historical non-authenticated 66/68 seed a synthetic ready snapshot. Every delta
is synthetic. Only a random loopback static server is used; no API is allowed.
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
OUT = ROOT / 'var/equipment-browser'
sys.path.insert(0, str(ROOT / 'gateway'))
from entry import map_entry
from gameplay import inventory_entry

SOURCES = ['web/world-player.js', 'web/live-connection.js', 'web/gameplay-ui.js',
           'web/avatar.js', 'web/effects.js', 'gateway/entry.py', 'gateway/gameplay.py',
           'tests/fixtures/transition-entry-fixture.json',
           'tests/fixtures/gameplay-fixture.json', 'tests/browser/test_equipment_browser.py']


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES}


def snapshot():
    entry = json.loads((ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
    history = json.loads((ROOT / 'tests/fixtures/gameplay-fixture.json').read_text())
    world = map_entry(bytes.fromhex(next(p for p in entry['entry_packets'] if p.startswith('66'))), 0)
    world.update(inventory=inventory_entry(bytes.fromhex(next(p['data'] for p in history if p['data'].startswith('68')))),
                 drops={}, drop_generation=0, combat={'target': None, 'events': []},
                 pickup_pending={}, inventory_operation=None, npc_block_centers=[], pets_snapshot_complete=True)
    player = world['player']
    player.update(name='OFFLINE 合成回放', hp=player['stats'][10], max_hp=player['stats'][12])
    assert player['appearance'] == 17
    assert world['inventory']['equipment']['1']['item'] == 9315
    # This actor is explicitly synthetic; no claim of complete remote appearance.
    world['entities']['3:7'] = dict(key='3:7', kind=3, id=7, resource=0, budget=5,
                                   status=0, cell=player['cell'], target=player['cell'],
                                   deadline=1234, level=1, name='OFFLINE remote', received_ms=0)
    latest = [dict(slot=0, cell=player['cell'], target=player['cell'], budget=player['budget'],
                   deadline=world['clock']['server_tick'], received_ms=0, delay_ms=0, position_valid=True)]
    return dict(offline=True, synthetic=True, mode='offline-fixture', phase='online', ready=True,
                epoch=46, last_event_id=0, metrics=[], latest=latest, map=world['map'],
                delay_ms=0, bridge_ms=0, world=world, npc_session={}, npc_capabilities={})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = dict(status='running', offline=True, actual_game_server=False,
                  synthetic_snapshot=True, synthetic_equipment_events=True, real_browser=True,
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

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'web')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}'
    report['local_origin'] = origin
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True)
            try:
                page = browser.new_page(viewport={'width': 1440, 'height': 1100})
                page.on('pageerror', lambda error: report['js_errors'].append(str(error)))
                held = []

                def route(request_route):
                    request = request_route.request
                    u = urlsplit(request.url)
                    if not request.url.startswith(origin + '/') or u.path.startswith('/api/') or request.method != 'GET':
                        report['forbidden_requests'].append(dict(url=request.url, method=request.method))
                        request_route.abort()
                    elif 't046=slow' in u.query:
                        held.append(request_route)
                    else:
                        request_route.continue_()

                page.route('**/*', route)
                page.goto(origin + '/')
                page.wait_for_function('window.worldPreview && window.gameplay && window.liveAvatar')
                page.evaluate('''async state => {
                  const badge=document.createElement('div');badge.id='offline-evidence';
                  badge.textContent='T046 OFFLINE · 合成 SSE 回放 · 未连接游戏服务器';
                  badge.style='position:fixed;top:0;left:0;right:0;z-index:99999;background:#712b14;color:white;padding:10px;text-align:center';document.body.append(badge);
                  await worldPreview.live.sync(state,worldPreview.live.generation);
                  worldPreview.setPaused(true);
                  document.querySelector('#equipment-grid').parentElement.open=true;
                  window.t046id=0;window.t046weapon=structuredClone(state.world.inventory.equipment[1]);
                  window.t046slot=structuredClone(state.world.inventory.equipment[2]);
                  window.t046emit=(patch)=>worldPreview.live.event({type:'equipment_delta',id:++t046id,epoch:46,
                    received_ms:performance.now(),scope:'own',key:null,opcode:138,actor:state.world.player.entity_id,
                    slot:1,item:structuredClone(t046weapon),appearance:17,reason:null,...patch});
                }''', snapshot())
                page.wait_for_function('liveAvatar.current && liveEffects.current')
                assert page.locator('#equipment-grid > div').count() == 15
                assert page.locator('#equipment-grid button').count() == 0
                baseline = page.evaluate('''()=>({key:liveAvatar.current.key, width:liveAvatar.current.tile_width,
                    height:liveAvatar.current.tile_height,anchor:liveAvatar.current.anchor,
                    effect:liveEffects.current.pack.profile,pocket:JSON.stringify(gameplay.world.inventory.pocket),
                    equipment:structuredClone(gameplay.world.inventory.equipment), status:document.querySelector('#appearance-status').textContent})''')
                assert [baseline['width'], baseline['height']] == [164, 160]
                assert baseline['effect'] == 'es017-rgb565-v1'
                report['baseline'] = {k: v for k, v in baseline.items() if k not in ('pocket', 'equipment')}
                report['steps'].append('sync historical 66/68 in an offline synthetic ready snapshot; 15 read-only equipment cells and actual cached avatar/effect loaded')
                page.screenshot(path=str(OUT / '01-baseline.png'), full_page=True)
                page.locator('#world').screenshot(path=str(OUT / '01-offline-world.png'))
                page.locator('#equipment-grid').screenshot(path=str(OUT / '01-offline-equipment.png'))

                page.evaluate("t046emit({slot:2,item:null,opcode:139,appearance:0,reason:2})")
                page.wait_for_function('!liveEffects.current && liveAvatar.current && !gameplay.world.inventory.equipment[2]')
                assert page.locator('#equipment-grid [data-slot="2"][data-item]').count() == 0
                assert page.evaluate('JSON.stringify(gameplay.world.inventory.pocket)') == baseline['pocket']
                assert page.evaluate('liveAvatar.current.key') == baseline['key']
                assert page.evaluate('gameplay.world.inventory_operation') is None
                page.screenshot(path=str(OUT / '02-expired-no-return.png'), full_page=True)
                page.locator('#equipment-grid').screenshot(path=str(OUT / '02-offline-equipment.png'))
                page.evaluate('t046emit({slot:2,item:t046slot,appearance:17})')
                page.wait_for_function('liveEffects.current?.pack.profile === "es017-rgb565-v1"')
                report['steps'].append('reason 2 removes slot 2 without pocket addition/operation success; appearance 17→0 clears effect, 0→17 restores it')

                page.evaluate('t046emit({item:{...t046weapon,item:65534}})')
                page.wait_for_function('!liveAvatar.current && !liveAvatar.image && document.querySelector("#appearance-status").textContent.includes("尚未导出")')
                assert page.locator('#equipment-grid [data-slot="1"]').get_attribute('data-item') == '65534'
                page.screenshot(path=str(OUT / '03-unknown-fallback.png'), full_page=True)
                page.locator('#world').screenshot(path=str(OUT / '03-offline-fallback-world.png'))
                page.evaluate('t046emit({})')
                page.wait_for_function('liveAvatar.current && liveAvatar.image')
                assert page.evaluate('liveAvatar.current.key') == baseline['key']
                report['steps'].append('slot 1 item 9315→synthetic unknown 65534 clears old avatar and displays explicit fallback; 9315 restores the image')

                remote = page.evaluate('''async()=>{
                  const v=worldPreview,w=gameplay.world,r=v.remoteActors.get('3:7'),route=r.player.route,
                    before=JSON.stringify(r.player),own=JSON.stringify(w.inventory),image=liveAvatar.image,
                    current=liveAvatar.current,effect=liveEffects.current,revision=liveAvatar.selectionRevision;
                  await t046emit({scope:'remote',key:'3:7',actor:7,item:{...t046weapon,item:65533},appearance:9});
                  const observed=structuredClone(w.entities['3:7'].equipment_observed);
                  await t046emit({scope:'remote',key:'3:7',actor:7,item:null,opcode:139,appearance:0,reason:2});
                  return {observed,partialEmpty:Object.keys(w.entities['3:7'].equipment_observed).length===0,
                    sameMotion:r===v.remoteActors.get('3:7')&&route===r.player.route&&before===JSON.stringify(r.player),
                    sameOwn:own===JSON.stringify(w.inventory),sameVisual:image===liveAvatar.image&&current===liveAvatar.current&&effect===liveEffects.current&&revision===liveAvatar.selectionRevision};
                }''')
                assert remote['observed']['1']['item'] == 65533
                assert all(remote[k] for k in ('partialEmpty', 'sameMotion', 'sameOwn', 'sameVisual'))
                report['remote'] = remote
                report['steps'].append('remote deltas change only equipment_observed/appearance; own assets and exact remote Simulation/route objects unchanged')

                stats = list(range(101, 115))
                page.evaluate('(stats)=>t046emit({type:"player_stats",actor_kind:3,stats,free_points:43981,budget:17,hp:111,max_hp:113})', stats)
                actual = page.evaluate('({stats:gameplay.world.player.stats,free_points:gameplay.world.player.free_points,budget:gameplay.world.player.budget,hp:gameplay.world.player.hp,max_hp:gameplay.world.player.max_hp})')
                assert actual == dict(stats=stats, free_points=43981, budget=17, hp=111, max_hp=113)
                assert '111/113' in page.locator('#actor-health').inner_text()
                report['player_stats'] = actual
                report['steps'].append('player_stats projects all 14 stats, free_points, budget and visible HP independently of equipment')

                # Actual Image loading is held at the network boundary; renderers and
                # the real LiveConnection → liveEvent → GameplayUI chain are untouched.
                atlas = page.evaluate('''()=>{
                  window.t046pack=liveAvatar.current;window.t046atlas=t046pack.atlas;window.t046key=liveAvatar.selectionKey;
                  liveAvatar.cache.delete(t046key);t046pack.atlas=t046atlas+'?t046=slow';
                  return t046atlas;
                }''')
                page.evaluate('t046emit({})')
                page.wait_for_timeout(100)
                assert len(held) == 1, 'Delayed avatar request must really be outstanding'
                page.evaluate('t046emit({item:{...t046weapon,item:65534},appearance:0})')
                page.wait_for_function('document.querySelector("#appearance-status").textContent.includes("尚未导出") && !liveEffects.current')
                page.evaluate('''()=>{window.t046writes=[];window.t046observer=new MutationObserver(m=>t046writes.push(...m.map(x=>x.type)));
                  t046observer.observe(document.querySelector('#appearance-status'),{childList:true,characterData:true,subtree:true});
                  window.t046status=document.querySelector('#appearance-status').textContent;}''')
                atlas_path = (ROOT / 'web' / urlsplit(atlas).path.lstrip('/')).resolve()
                assert atlas_path.is_relative_to(ROOT / 'web')
                held.pop().fulfill(status=200, content_type='image/png', body=atlas_path.read_bytes())
                page.wait_for_function('liveAvatar.cache.has(t046key)')
                page.wait_for_timeout(100)
                race = page.evaluate('''()=>({current:liveAvatar.current,image:!!liveAvatar.image,effect:!!liveEffects.current,
                  unchangedStatus:t046status===document.querySelector('#appearance-status').textContent,
                  lateStatusWrites:t046writes.length,reason:liveAvatar.reason,epoch:worldPreview.live.epoch})''')
                assert race['current'] is None and not race['image'] and not race['effect']
                assert race['unchangedStatus'] and race['lateStatusWrites'] == 0
                report['same_epoch_race'] = race
                report['steps'].append('same epoch supported selection held in real Image request; later unknown selection wins; releasing old success cannot restore image/effect or even rewrite status text')
                page.evaluate('t046observer.disconnect();t046pack.atlas=t046atlas;t046emit({})')
                page.wait_for_function('liveAvatar.current && liveEffects.current')
                assert page.evaluate('liveAvatar.current.key') == baseline['key']
                assert page.evaluate('JSON.stringify(gameplay.world.inventory.pocket)') == baseline['pocket']
                page.screenshot(path=str(OUT / '04-restored.png'), full_page=True)
                assert not report['js_errors'], report['js_errors']
                assert not report['forbidden_requests'], report['forbidden_requests']
                assert hashes() == report['source_sha256'], 'Sources changed during browser verification; rerun on final sources'
                report.update(status='passed', api_requests=0, static_requests=len(requests),
                              limitations=['Synthetic offline SSE-shaped replay, not actual EventSource transport or live server evidence',
                                           'No 88/89, normal equip/unequip operation, real expiry, persistence or Windows comparison',
                                           'Remote state is partial observation; complete remote avatar rendering remains unverified'])
            finally:
                browser.close()
    except Exception as error:
        report.update(status='failed', failure=str(error))
        raise
    finally:
        server.shutdown()
        server.server_close()
        (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
