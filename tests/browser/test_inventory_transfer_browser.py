"""T111 actual Chrome, OFFLINE/SYNTHETIC transfer integration.

Inert on import. Requires a fresh --output directory under var/. Serves web/ on a
random loopback port, never 18800. Browser routes allow only static local GETs;
all API, external and WebSocket traffic is blocked. post/refresh are recorders.
No account, game gateway, console, SQL or real 83 packet is accessed.
"""
import argparse
from datetime import datetime, timezone
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
import traceback
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from test_skills_browser import snapshot

ROOT = Path(__file__).resolve().parents[2]
SOURCES = [
    'web/index.html', 'web/world-player.js', 'web/live-connection.js',
    'web/gameplay-ui.js', 'web/inventory-transfer-ui.js', 'web/skill-ui.js',
    'web/shop-ui.js', 'web/npc-ui.js', 'web/game-catalog.js',
    'gateway/inventory_transfer.py', 'gateway/inventory_transfer_session.py',
    'gateway/standalone.py', 'gateway/gameplay.py', 'gateway/entry.py',
    'gateway/skills.py', 'tests/browser/test_skills_browser.py',
    'tests/browser/test_inventory_transfer_browser.py',
    'tests/fixtures/transition-entry-fixture.json',
    'tests/fixtures/gameplay-fixture.json', 'tests/fixtures/entry-packets.json',
]


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES}


def item(slot, count, resource=3704):
    return dict(slot=slot, item=resource, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def seed_snapshot():
    seed = snapshot()
    seed.update(epoch=111, last_event_id=0)
    world = seed['world']
    world['inventory']['pocket'] = {'18': item(18, 10), '19': item(19, 4)}
    world.update(inventory_operation=None, skill_operation=None, shop_operation=None,
                 entities={}, pets={}, drops={'1': dict(id=1, kind=0, resource=3704,
                 item=3704, count=1, variant=0, generation=1, cell=world['player']['cell'])})
    world['player'].update(name='T111 OFFLINE / SYNTHETIC', hp=100, max_hp=100, gold=1000, status=0)
    world['player']['stats'][10:14] = [100, 100, 100, 100]
    world['skills'] = [dict(skill=6, level=5, allocated_sp=0)]
    return seed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='new evidence directory under repository var/')
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to((ROOT / 'var').resolve()) or out == (ROOT / 'var').resolve():
        parser.error('--output must be a new child directory under repository var/')
    if out.exists():
        parser.error('--output already exists; evidence is never overwritten')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', started_utc=datetime.now(timezone.utc).isoformat(), offline=True, synthetic=True, actual_browser=True,
                  actual_game_server=False, source_sha256_start=hashes(),
                  commit_start=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  steps=[], screenshots=[], pageerrors=[], blocked_requests=[],
                  api_network_attempts=[], websocket_attempts=[], static_requests=0,
                  limits=['Historical non-authenticated 66/68/4A/46 fixture seed with explicit synthetic pocket, HP, MP, gold, skills and drops.',
                          'Synthetic parsed events enter actual LiveConnection.event and root reducers; EventSource transport and backend decoding are not exercised.',
                          'Mock post/refresh never open HTTP; mock command counts are not actual 83 packets.',
                          'No real split/merge, game ACK, gateway session, original Windows comparison, serial or persistence evidence.'])
    server = None

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if urlsplit(self.path).path.startswith('/api'):
                report['api_network_attempts'].append(self.path)
                self.send_error(403)
            else:
                report['static_requests'] += 1
                super().do_GET()

        def do_POST(self):
            report['api_network_attempts'].append(self.path)
            self.send_error(403)

    try:
        seed = seed_snapshot()
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'web')))
        assert server.server_port != 18800
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
                headless=True, args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
            try:
                report['browser'] = browser.version
                context = browser.new_context(viewport={'width': 1440, 'height': 1100}, service_workers='block')

                def route(r):
                    request = r.request
                    path = urlsplit(request.url).path
                    if request.method == 'GET' and request.url.startswith(origin + '/') and not path.startswith('/api'):
                        r.continue_()
                    else:
                        record = {'url': request.url, 'method': request.method}
                        report['blocked_requests'].append(record)
                        if path.startswith('/api'):
                            report['api_network_attempts'].append(record)
                        r.abort()

                context.route('**/*', route)
                context.route_web_socket('**/*', lambda ws: (report['websocket_attempts'].append(ws.url), ws.close()))
                page = context.new_page()
                page.set_default_timeout(15000)
                page.on('pageerror', lambda error: report['pageerrors'].append(str(error)))
                page.goto(origin + '/')
                page.wait_for_function('!!window.inventoryTransferUI && !!window.gameplay && !!window.worldPreview')
                page.evaluate('''async seed=>{
                  window.testSeed=structuredClone(seed);window.syntheticPosts=[];window.syntheticRefreshes=0;
                  window.syntheticMode='pending';window.syntheticReject=null;
                  worldPreview.live.post=async(path,body)=>{
                    syntheticPosts.push({path,body:structuredClone(body),synthetic:true});
                    if(path!=='/api/inventory/transfer')throw Error('Unexpected synthetic command: '+path);
                    if(syntheticMode==='reject'){const e=Error('OFFLINE 明确拒绝 <img src=x onerror=alert(1)>');e.serverRejected=true;throw e}
                    if(syntheticMode==='unknown')throw Error('OFFLINE transport unknown');
                    if(syntheticMode==='defer')return await new Promise((resolve,reject)=>{window.syntheticReject=reject});
                    return {status:'pending'};
                  };
                  worldPreview.live.refresh=async()=>{syntheticRefreshes++};
                  window.emitSynthetic=patch=>worldPreview.live.event({id:worldPreview.live.lastId+1,epoch:worldPreview.live.epoch,...patch});
                  window.syncSynthetic=async state=>{state=structuredClone(state||testSeed);state.last_event_id=worldPreview.live.lastId;await worldPreview.live.sync(state,worldPreview.live.generation);worldPreview.setPaused(true)};
                  window.operationSynthetic=status=>({...structuredClone(inventoryTransferUI.operation),status});
                  window.assetsSynthetic=()=>JSON.stringify({inventory:gameplay.world.inventory,player:gameplay.world.player,pets:gameplay.world.pets});
                  window.rejectSynthetic=explicit=>{const e=Error(explicit?'OFFLINE late explicit rejection':'OFFLINE late unknown');if(explicit)e.serverRejected=true;syntheticReject(e)};
                  const badge=document.createElement('p');badge.textContent='T111 OFFLINE / SYNTHETIC · 合成拆分/合并状态 · 未连接游戏服务器';badge.style='background:#6b240d;color:white;padding:12px;font-weight:bold';document.getElementById('inventory-transfer-panel').prepend(badge);
                  await syncSynthetic();
                }''', seed)

                def step(message):
                    report['steps'].append(message)

                def shot(name):
                    page.locator('#inventory-transfer-panel').screenshot(path=str(out / name))
                    report['screenshots'].append(name)

                def assets():
                    return page.evaluate('assetsSynthetic()')

                def posts():
                    return page.evaluate('syntheticPosts.length')

                def choose(source=18, target=20, count='3'):
                    page.locator('#inventory-transfer-source').select_option(str(source))
                    page.locator('#inventory-transfer-target').select_option(str(target))
                    if count is not None:
                        page.locator('#inventory-transfer-count').fill(count)

                def submit():
                    page.locator('#inventory-transfer-confirm').click()

                def fresh():
                    page.evaluate('''async()=>{const state=structuredClone(testSeed);state.epoch=worldPreview.live.epoch+1;await syncSynthetic(state);syntheticMode='pending';syntheticReject=null}''')

                baseline = assets()
                assert page.locator('#bag-grid > button').count() == 80
                choose(count=None)
                assert page.locator('#inventory-transfer-count').input_value() == ''
                assert page.locator('#inventory-transfer-confirm').is_disabled()
                for invalid in ('0', '01', '1e1', '1.5', '-1', '10'):
                    page.locator('#inventory-transfer-count').fill(invalid)
                    assert page.locator('#inventory-transfer-confirm').is_disabled(), invalid
                page.locator('#inventory-transfer-count').fill('3')
                assert '两槽总数 10 不变' in page.locator('#inventory-transfer-preview').inner_text()
                shot('01-selection-offline-synthetic.png')
                page.locator('#inventory-transfer-cancel').click()
                assert posts() == 0 and assets() == baseline
                step('Blank and invalid split quantities cannot confirm; visible preview conserves 10; local cancel records zero mocked commands / no real 83.')

                # Enable relevant existing gameplay controls before starting local flight.
                page.locator('#bag-grid [data-slot="18"]').click()
                page.locator('#bag-grid [data-slot="20"]').click()
                page.locator('#drop-list').select_option('1')
                page.locator('#skills-toggle').click()
                page.locator('#skill-self-select').click()
                gates = ['inventory-use-hp', 'inventory-move', 'inventory-cancel', 'drop-pickup',
                         'battle-stop', 'skill-self-select', 'skill-self-cast']
                for control in gates:
                    assert page.locator('#' + control).is_enabled(), control
                page.evaluate("syntheticMode='defer'")
                choose()
                submit()
                page.wait_for_function('!!syntheticReject')
                body = page.evaluate('syntheticPosts.at(-1).body')
                assert body == dict(epoch=111, request_id=body['request_id'], source_slot=18, target_slot=20,
                                    count=3, expected_source=item(18, 10), expected_target=None)
                assert len(body['request_id']) == 36 and posts() == 1 and assets() == baseline
                assert page.evaluate('gameplay.world.inventory_operation===null')
                for control in gates:
                    assert page.locator('#' + control).is_disabled(), control
                movement = page.evaluate('''()=>{const before=JSON.stringify(worldPreview.sim.player);const result=worldPreview.command({x:176,y:117});return {result,unchanged:before===JSON.stringify(worldPreview.sim.player),pending:worldPreview.live.pending.size}}''')
                assert movement == dict(result=dict(status='pending', path=[]), unchanged=True, pending=0)
                assert posts() == 1
                report['shared_gates'] = gates
                step('Exact split body and UUID; no optimistic assets; before any server operation record, previously enabled shared gameplay actions disable and worldPreview.command sends no movement.')

                page.evaluate("emitSynthetic({type:'inventory_operation',operation:operationSynthetic('pending')})")
                page.evaluate("item=>emitSynthetic({type:'inventory_delta',slot:18,item})", item(18, 7))
                assert page.evaluate("inventoryTransferUI.operation.status==='pending' && gameplay.world.inventory.pocket[18].count===7 && !gameplay.world.inventory.pocket[20]")
                shot('02-partial-pending-offline-synthetic.png')
                page.evaluate("item=>emitSynthetic({type:'inventory_delta',slot:20,item})", item(20, 3))
                assert page.evaluate("inventoryTransferUI.operation.status==='pending'")
                page.evaluate("emitSynthetic({type:'inventory_operation',operation:operationSynthetic('confirmed')})")
                page.evaluate('rejectSynthetic(false)')
                assert page.evaluate("inventoryTransferUI.operation.status==='confirmed' && gameplay.world.inventory_operation.status==='confirmed' && syntheticRefreshes===0")
                assert page.evaluate('gameplay.world.inventory.pocket[18].count+gameplay.world.inventory.pocket[20].count') == 10
                assert page.locator('#bag-grid [data-slot="18"]').get_attribute('aria-label').endswith('× 7')
                assert page.locator('#bag-grid [data-slot="20"]').get_attribute('aria-label').endswith('× 3')
                shot('03-split-confirmed-offline-synthetic.png')
                step('First synthetic parsed85 updates only source and stays pending; second updates target, still pending until authoritative operation confirmed; late HTTP unknown loses, two-slot total remains 10.')

                await_count = posts()
                page.evaluate("syntheticMode='pending'")
                choose(20, 18, '3')
                submit()
                assert posts() == await_count + 1
                merge_body = page.evaluate('syntheticPosts.at(-1).body')
                assert merge_body == dict(epoch=111, request_id=merge_body['request_id'], source_slot=20, target_slot=18,
                                          count=3, expected_source=item(20, 3), expected_target=item(18, 7))
                hp_before = page.evaluate('gameplay.world.player.hp')
                page.evaluate("emitSynthetic({type:'inventory_delta',slot:20,item:null})")
                page.evaluate("item=>emitSynthetic({type:'inventory_delta',slot:18,item})", item(18, 10))
                page.evaluate("emitSynthetic({type:'inventory_operation',operation:operationSynthetic('confirmed')})")
                assert page.evaluate('gameplay.world.inventory.pocket[20]===undefined && inventoryTransferUI.pocket[20]===undefined')
                assert page.evaluate('gameplay.world.inventory.pocket[18].count') == 10
                assert page.evaluate('gameplay.world.player.hp') == hp_before
                assert page.evaluate("syntheticPosts.every(p=>p.path==='/api/inventory/transfer')")
                shot('04-merge-confirmed-offline-synthetic.png')
                step('Full-source merge uses exact existing count 3 and target record, clears consumed source, restores target10, preserves HP, and never invokes item use.')

                fresh()
                full = seed_snapshot()
                full['epoch'] = page.evaluate('worldPreview.live.epoch')
                full['world']['inventory']['pocket'] = {str(i): item(i, 1, 806) for i in range(80)}
                full['world']['inventory']['pocket'].update({'18': item(18, 10), '19': item(19, 4)})
                page.evaluate('syncSynthetic', full)
                choose(18, 19, '10')
                assert page.locator('#inventory-transfer-target option').count() == 2
                assert page.locator('#inventory-transfer-confirm').is_enabled()
                full_before = assets()
                submit()
                assert assets() == full_before
                page.evaluate("emitSynthetic({type:'inventory_delta',slot:18,item:null})")
                page.evaluate("item=>emitSynthetic({type:'inventory_delta',slot:19,item})", item(19, 14))
                page.evaluate("emitSynthetic({type:'inventory_operation',operation:operationSynthetic('confirmed')})")
                assert page.evaluate('Object.keys(gameplay.world.inventory.pocket).length') == 79
                assert page.evaluate('gameplay.world.inventory.pocket[19].count') == 14
                shot('05-full-bag-merge-offline-synthetic.png')
                step('80 occupied slots still offer compatible target19 and full-source merge10; synthetic authoritative projection leaves79 occupied and total14.')

                fresh()
                rejection_assets = assets()
                page.evaluate("syntheticMode='reject'")
                choose()
                submit()
                page.wait_for_function("inventoryTransferUI.operation.status==='rejected' && inventoryTransferUI.flight===null")
                assert '<img src=x onerror=alert(1)>' in page.locator('#inventory-transfer-status').inner_text()
                assert page.locator('#inventory-transfer-panel img').count() == 0
                assert page.locator('#inventory-transfer-source').is_enabled()
                assert assets() == rejection_assets
                shot('06-literal-rejection-offline-synthetic.png')
                step('Explicit mock serverRejected is literal text in real DOM, unlocks local transfer, and leaves all assets unchanged.')

                # Same-epoch snapshot has no operation: retain ownership of pending HTTP.
                for explicit in (True, False):
                    fresh()
                    before = assets()
                    start_posts = posts()
                    start_refresh = page.evaluate('syntheticRefreshes')
                    page.evaluate("syntheticMode='defer'")
                    choose()
                    submit()
                    page.wait_for_function('!!syntheticReject')
                    page.evaluate('''async()=>{const state=structuredClone(testSeed);state.epoch=worldPreview.live.epoch;state.world.inventory_operation=null;await syncSynthetic(state)}''')
                    assert page.evaluate("inventoryTransferUI.operation.status==='pending' && !!inventoryTransferUI.flight")
                    page.evaluate('rejectSynthetic', explicit)
                    page.wait_for_function('inventoryTransferUI.flight===null')
                    assert posts() == start_posts + 1 and assets() == before
                    assert page.evaluate('syntheticRefreshes') == start_refresh + (0 if explicit else 1)
                    assert page.evaluate('inventoryTransferUI.locked()') is (not explicit)
                    shot(('07' if explicit else '08') + '-same-epoch-late-' + ('rejection' if explicit else 'unknown') + '-offline-synthetic.png')
                    step('Same-epoch refresh missing operation rebinds flight; late ' + ('serverRejected unlocks without refresh.' if explicit else 'unknown requests exactly one mocked refresh, stays locked, never retries.'))

                fresh()
                page.evaluate("syntheticMode='unknown'")
                choose()
                start_posts, start_refresh = posts(), page.evaluate('syntheticRefreshes')
                submit()
                page.wait_for_function('inventoryTransferUI.flight===null && inventoryTransferUI.uncertain')
                assert posts() == start_posts + 1 and page.evaluate('syntheticRefreshes') == start_refresh + 1
                step('Immediate unknown transport result also invokes one mocked read refresh with no retry.')

                fresh()
                choose()
                isolated = assets()
                ui_before = page.locator('#inventory-transfer-panel').inner_text()
                page.evaluate('''async()=>{const live=worldPreview.live,patch={type:'inventory_delta',slot:18,item:null};await emitSynthetic({...patch,epoch:live.epoch-1});await live.event({...patch,id:live.lastId+1,epoch:live.epoch},live.generation-1);await live.event({...patch,id:live.lastId+1,epoch:live.epoch},live.generation,()=>false);await live.sync({...testSeed,epoch:live.epoch},live.generation-1)}''')
                assert assets() == isolated and page.locator('#inventory-transfer-panel').inner_text() == ui_before
                start_posts = posts()
                page.evaluate("emitSynthetic({type:'phase',phase:'reconnecting'})")
                assert page.evaluate('inventoryTransferUI.choice===null && inventoryTransferUI.world===null && gameplay.world===null')
                assert page.locator('#inventory-transfer-source').is_disabled()
                page.evaluate("emitSynthetic({type:'inventory_delta',slot:18,item:null})")
                assert page.evaluate('gameplay.world===null')
                page.evaluate('''async()=>{const state=structuredClone(testSeed);state.epoch=worldPreview.live.epoch+1;await emitSynthetic({type:'snapshot',epoch:state.epoch,state});worldPreview.setPaused(true)}''')
                assert page.evaluate('inventoryTransferUI.choice===null && inventoryTransferUI.operation===null')
                assert posts() == start_posts
                shot('09-new-epoch-no-replay-offline-synthetic.png')
                step('Old epoch, old generation, invalid stream callback and stale sync are ignored by actual LiveConnection pipeline; phase clears local choice/world, ignores late delta, and new-epoch snapshot does not replay.')

                # New epoch also retires an already sent deferred HTTP request.
                page.evaluate("syntheticMode='defer';syntheticReject=null")
                choose()
                submit()
                page.wait_for_function('!!syntheticReject')
                start_posts, start_refresh = posts(), page.evaluate('syntheticRefreshes')
                page.evaluate('()=>{window.oldEpochReject=syntheticReject}')
                fresh()
                page.evaluate("oldEpochReject(Error('OFFLINE stale HTTP unknown'))")
                step('Pending request new-epoch replacement clears old local operation; stale HTTP unknown cannot refresh or replay.')
                assert page.evaluate('inventoryTransferUI.operation===null && inventoryTransferUI.flight===null')
                assert posts() == start_posts and page.evaluate('syntheticRefreshes') == start_refresh
                report['synthetic_posts'] = page.evaluate('syntheticPosts')
                report['synthetic_refreshes'] = page.evaluate('syntheticRefreshes')
                assert not report['pageerrors'], report['pageerrors']
                assert not report['blocked_requests'], report['blocked_requests']
                assert not report['api_network_attempts'] and not report['websocket_attempts']
                report.update(source_sha256_end=hashes(), commit_end=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip())
                assert report['source_sha256_start'] == report['source_sha256_end'], 'Sources changed during run'
                assert report['commit_start'] == report['commit_end'], 'HEAD changed during run'
                report.update(status='passed', api_requests=0)
            finally:
                browser.close()
    except BaseException as error:
        report.update(status='failed', error=str(error), traceback=traceback.format_exc())
        raise
    finally:
        if server:
            server.shutdown()
            server.server_close()
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        report.setdefault('source_sha256_end', hashes())
        report['source_hashes_stable'] = report['source_sha256_start'] == report['source_sha256_end']
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({key: report.get(key) for key in ('status', 'api_requests', 'error', 'source_hashes_stable')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
