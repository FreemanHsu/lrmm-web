"""T097 actual offline Chrome integration; no gateway, account or game access.

Historical non-authenticated fixtures and catalog rows are synthetic replay input.
Only this process's static loopback GETs are permitted. All /api traffic is blocked;
LiveConnection.post/refresh are explicitly synthetic recorders, never HTTP clients.
"""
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
OUT = ROOT / 'var/t097-shop-purchase-browser'
HISTORY = 'var/t090-shop-catalog-live/report.json'
SOURCES = [
    'web/index.html', 'web/shop-ui.js', 'web/live-connection.js',
    'web/world-player.js', 'web/gameplay-ui.js', 'web/game-catalog.js',
    'gateway/shop_session.py', 'gateway/shop_purchase.py',
    'gateway/shop_purchase_session.py', 'gateway/standalone.py',
    'gateway/gameplay.py', 'gateway/entry.py', 'gateway/skills.py',
    'tests/browser/test_skills_browser.py',
    'tests/browser/test_shop_purchase_browser.py',
    'tests/fixtures/transition-entry-fixture.json',
    'tests/fixtures/gameplay-fixture.json', 'tests/fixtures/entry-packets.json',
    HISTORY,
]


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in SOURCES}


def seed_snapshot():
    historical = json.loads((ROOT / HISTORY).read_text())
    catalog = next(e['state']['catalog'] for e in historical['events']
                   if e.get('type') == 'shop_session' and e.get('state', {}).get('catalog'))
    assert len(catalog['items']) == 21
    assert [row['slot'] for row in catalog['items'] if row['resource'] == 806] == [0, 13]
    catalog.update(npc=2, request_id='synthetic-historical-catalog', revision=97)
    seed = snapshot()
    seed.update(epoch=97, map='111', shop_session={
        'pending': None, 'catalog': catalog, 'uncertain': False},
        shop_capabilities={'66': {'open': True, 'map': '111', 'name': '杂货商人',
                                 'buy_one': {'item': 806, 'quantity': 1, 'base_price': 100,
                                             'tax_ratio': 100, 'total': 100}}})
    seed['world'].update(map='111', entities={'5:2': {
        'key': '5:2', 'id': 2, 'kind': 5, 'resource': 66, 'cell': [175, 120]}},
        shop_operation=None)
    seed['world']['player'].update(name='OFFLINE / SYNTHETIC', gold=1000, cell=[176, 116])
    seed['latest'][0].update(cell=[176, 116], target=[176, 116])
    return seed


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = dict(status='running', offline=True, synthetic=True, actual_game_server=False,
                  actual_browser=True, source_sha256_start=hashes(),
                  commit_start=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  steps=[], pageerrors=[], blocked_requests=[], api_network_requests=[],
                  websocket_attempts=[], static_requests=0, screenshots=[],
                  limits=['Synthetic replay only: no live 9D, purchase, server ACK or SQL serial evidence.',
                          'Historical T090 catalog rows plus historical non-authenticated 66/68/4A/46 fixtures; map/NPC/gold are synthetic.',
                          'SSE-shaped events enter actual LiveConnection.event; no EventSource or gateway transport is opened.',
                          'Backend packet decoding and original Windows presentation are outside this browser test.'])
    server = None

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if urlsplit(self.path).path.startswith('/api/'):
                report['api_network_requests'].append(self.path)
                self.send_error(403)
            else:
                report['static_requests'] += 1
                super().do_GET()

        def do_POST(self):
            report['api_network_requests'].append(self.path)
            self.send_error(403)

    try:
        seed = seed_snapshot()
        report['historical_catalog_rows'] = seed['shop_session']['catalog']['items']
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'web')))
        assert server.server_port != 18800
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
                headless=True, args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
            try:
                report['browser'] = browser.version
                context = browser.new_context(viewport={'width': 1440, 'height': 1100}, service_workers='block')

                def route(r):
                    request = r.request
                    if request.method == 'GET' and request.url.startswith(origin + '/') and not urlsplit(request.url).path.startswith('/api/'):
                        r.continue_()
                    else:
                        report['blocked_requests'].append({'url': request.url, 'method': request.method})
                        r.abort()

                context.route('**/*', route)
                context.route_web_socket('**/*', lambda ws: (report['websocket_attempts'].append(ws.url), ws.close()))
                page = context.new_page()
                page.on('pageerror', lambda error: report['pageerrors'].append(str(error)))
                page.goto(origin + '/')
                page.wait_for_function('!!window.shopUI && !!worldPreview.live && !!window.gameplay')
                page.evaluate('''async seed => {
                  window.testSeed=structuredClone(seed);window.syntheticPosts=[];window.syntheticRefreshes=0;
                  window.syntheticMode='pending';window.syntheticReject=null;
                  worldPreview.live.post=async(path,body)=>{
                    syntheticPosts.push({path,body:structuredClone(body),synthetic:true});
                    if(path!=='/api/shop/buy-one'&&path!=='/api/shop/close')throw Error('Unexpected synthetic command: '+path);
                    if(path==='/api/shop/close')return {status:'closed'};
                    if(syntheticMode==='reject'){const error=Error('OFFLINE 明确拒绝 <img src=x onerror=alert(1)>');error.serverRejected=true;throw error}
                    if(syntheticMode==='defer')return await new Promise((resolve,reject)=>{window.syntheticReject=reject});
                    if(syntheticMode==='unknown')throw Error('OFFLINE synthetic transport failure');
                    return {status:'pending'};
                  };
                  worldPreview.live.refresh=async()=>{syntheticRefreshes++};
                  window.emitSynthetic=patch=>worldPreview.live.event({id:worldPreview.live.lastId+1,epoch:worldPreview.live.epoch,...patch});
                  window.syncSynthetic=async patch=>{const state=structuredClone(testSeed);if(patch)Object.assign(state,patch);await worldPreview.live.sync(state,worldPreview.live.generation);worldPreview.setPaused(true)};
                  window.operationSynthetic=(status,extra={})=>({kind:'shop_buy_one',request_id:syntheticPosts.filter(p=>p.path==='/api/shop/buy-one').at(-1)?.body.request_id||'synthetic-history',item:806,quantity:1,total_price:100,gold_before:1000,expected_gold_after:900,inventory_observed:false,gold_observed:false,gold_received:false,slot:null,status,epoch:worldPreview.live.epoch,...extra});
                  window.assetsSynthetic=()=>JSON.stringify({inventory:gameplay.world.inventory,gold:gameplay.world.player.gold});
                  const badge=document.createElement('p');badge.textContent='T097 OFFLINE / SYNTHETIC · 离线合成购买状态 · 未连接游戏服务器';badge.style='background:#6b240d;color:white;padding:12px;font-weight:bold';document.getElementById('shop-panel').prepend(badge);
                  await syncSynthetic();
                }''', seed)

                def step(text):
                    report['steps'].append(text)

                def screenshot(name):
                    page.locator('#shop-panel').screenshot(path=str(OUT / name))
                    report['screenshots'].append(name)

                def assets():
                    return page.evaluate('assetsSynthetic()')

                def posts():
                    return page.evaluate('syntheticPosts.length')

                def select_slot(slot):
                    page.locator('#shop-items > div').nth(slot).get_by_role('button', name='选择1件').click()

                initial = assets()
                assert page.locator('#shop-items > div').count() == 21
                assert page.locator('#shop-items button').count() == 2
                assert page.locator('#bag-grid > button').count() == 80
                assert page.locator('#gold-balance').inner_text() == '金币 1,000 GP'
                select_slot(0)
                assert page.evaluate('shopUI.choice.slot') == 0
                assert '数量1' in page.locator('#shop-confirmation-detail').inner_text()
                page.locator('#shop-buy-cancel').click()
                assert posts() == 0 and assets() == initial
                select_slot(13)
                assert page.evaluate('shopUI.choice.slot') == 13
                screenshot('01-confirmation-offline-synthetic.png')
                page.locator('#shop-buy-cancel').click()
                assert posts() == 0
                step('21 historical catalog rows, independent 806 slots 0/13, complete 80-slot pocket and synthetic gold; select/cancel both slots sends zero commands.')

                # Real browser textContent semantics, including a server rejection message.
                page.evaluate("window.original806=GAME_CATALOG.items[806].name;GAME_CATALOG.items[806].name='<img src=x onerror=alert(1)> & 染色药';shopUI.paint();syntheticMode='reject'")
                select_slot(0)
                assert '<img' in page.locator('#shop-confirmation-detail').inner_text()
                assert page.locator('#shop-panel img').count() == 0
                page.locator('#shop-buy-confirm').click()
                page.wait_for_function("document.getElementById('shop-purchase-status').textContent.includes('明确拒绝')")
                assert posts() == 1 and assets() == initial
                assert page.locator('#shop-buy-confirm').is_enabled()
                assert page.locator('#shop-panel img').count() == 0
                screenshot('02-explicit-rejection-offline-synthetic.png')
                page.locator('#shop-buy-cancel').click()
                page.evaluate('GAME_CATALOG.items[806].name=original806;shopUI.paint()')
                step('Literal item/rejection HTML remains text in real DOM; explicit synthetic server rejection preserves valid local choice without asset changes or automatic retry.')

                # Fresh user intent. A pending HTTP promise lets terminal SSE win its race.
                page.evaluate("syntheticMode='defer'")
                select_slot(13)
                page.locator('#shop-buy-confirm').click()
                page.wait_for_function('!!syntheticReject')
                command = page.evaluate('syntheticPosts.at(-1)')
                body = command['body']
                assert command['path'] == '/api/shop/buy-one'
                assert body == dict(epoch=97, request_id=body['request_id'], npc_key='5:2',
                                    expected_resource=66, revision=97, slot=13,
                                    expected=dict(kind=2, resource=806, base_price=100, tax_ratio=100, quantity=1, total=100))
                assert len(body['request_id']) == 36
                assert posts() == 2 and assets() == initial
                assert page.locator('#shop-buy-confirm').is_disabled()
                assert page.locator('#shop-buy-cancel').is_disabled()
                assert page.locator('#shop-open').is_disabled()
                page.evaluate("emitSynthetic({type:'shop_operation',operation:operationSynthetic('pending')})")
                assert page.evaluate("gameplay.world.shop_operation.status==='pending'&&shopUI.purchase.status==='pending'")
                assert assets() == initial
                page.evaluate("emitSynthetic({type:'shop_operation',operation:operationSynthetic('pending',{inventory_observed:true,slot:79})})")
                assert assets() == initial
                assert page.locator('#shop-items button:disabled').count() == 2
                screenshot('03-partial-pending-offline-synthetic.png')
                step('One explicit slot13 confirm records one exact fixed expected body and UUID; pending/partial operation SSE disables buying/open/cancel and does not mutate assets.')

                before_epoch = page.evaluate("JSON.stringify({op:gameplay.world.shop_operation,ui:shopUI.purchase,text:document.getElementById('shop-purchase-status').textContent})")
                for epoch in (96, 98):
                    page.evaluate("epoch=>emitSynthetic({type:'shop_operation',epoch,operation:operationSynthetic('confirmed',{epoch})})", epoch)
                    page.evaluate("epoch=>emitSynthetic({type:'gold',epoch,gold:0})", epoch)
                    page.evaluate("epoch=>emitSynthetic({type:'shop_session',epoch,state:{catalog:null,pending:null,uncertain:false}})", epoch)
                assert before_epoch == page.evaluate("JSON.stringify({op:gameplay.world.shop_operation,ui:shopUI.purchase,text:document.getElementById('shop-purchase-status').textContent})")
                assert assets() == initial and page.locator('#shop-catalog').is_visible()
                step('Old/future epoch shop_operation, shop_session and gold events are rejected by actual LiveConnection before world/UI updates.')

                page.locator('#shop-close').click()
                assert page.locator('#shop-catalog').is_hidden()
                assert page.locator('#shop-purchase-status').is_visible()
                assert posts() == 3 and page.evaluate("syntheticPosts.at(-1).path==='/api/shop/close'")
                assert page.evaluate("shopUI.purchase.status==='pending'") and assets() == initial
                screenshot('04-closed-pending-offline-synthetic.png')
                page.evaluate("emitSynthetic({type:'shop_operation',operation:operationSynthetic('confirmed',{inventory_observed:true,gold_observed:true,gold_received:true,slot:79})})")
                assert assets() == initial  # A business status itself never writes pocket/gold.
                page.evaluate("syntheticReject(Error('OFFLINE late HTTP transport failure'))")
                page.wait_for_function('shopUI.buyFlight===null')
                assert page.evaluate("shopUI.purchase.status==='confirmed'&&gameplay.world.shop_operation.status==='confirmed'&&syntheticRefreshes===0")
                assert '已确认购买1件' in page.locator('#shop-purchase-status').inner_text()
                assert posts() == 3 and assets() == initial
                step('Close pending sends only catalog close, retaining purchase; confirmed SSE precedes failed HTTP and wins without refresh/rebuy or local inventory/gold edits.')

                # Parsed 85-shaped projection plus absolute BE gold, both synthetic.
                item = dict(slot=79, item=806, count=1, option=0, option_level=0,
                            duration=0, synergy=0, synergy_level=0)
                page.evaluate("item=>emitSynthetic({type:'inventory_delta',slot:79,item})", item)
                assert page.evaluate('gameplay.world.inventory.pocket[79]') == item
                assert page.evaluate('gameplay.world.player.gold') == 1000
                page.evaluate("emitSynthetic({type:'gold',gold:900})")
                assert page.locator('#gold-balance').inner_text() == '金币 900 GP'
                assert page.locator('#bag-grid [data-slot="79"]').get_attribute('aria-label').endswith('× 1')
                screenshot('05-confirmed-offline-synthetic.png')
                step('Only explicit synthetic parsed-85 inventory_delta and absolute gold projection update the corresponding world asset; operation receipt alone leaves both untouched.')

                # Hydrate a pending record, disconnect, then new snapshot of prior-session unconfirmed.
                page.evaluate("async()=>{const state=structuredClone(testSeed);state.world.shop_operation=operationSynthetic('pending');await syncSynthetic(state);await emitSynthetic({type:'phase',phase:'reconnecting'})}")
                assert page.locator('#shop-catalog').is_hidden()
                assert page.evaluate("shopUI.purchase.status==='unconfirmed'&&shopUI.purchase.prior_session")
                page.evaluate("async()=>{const state=structuredClone(testSeed);state.epoch=98;state.shop_session.catalog=null;state.world.shop_operation=operationSynthetic('unconfirmed',{epoch:97,prior_session:true});await emitSynthetic({type:'snapshot',epoch:98,state})}")
                assert '上次购买记录' in page.locator('#shop-purchase-status').inner_text()
                assert '未完整确认' in page.locator('#shop-purchase-status').inner_text()
                assert posts() == 3 and page.evaluate('syntheticRefreshes') == 0
                assert page.locator('#shop-confirmation').is_hidden()
                screenshot('06-prior-session-offline-synthetic.png')
                step('Disconnect converts pending to prior-session unconfirmed; actual snapshot event hydrates old unconfirmed record without reopening choice or sending a second purchase.')

                # Capability and balance gates use fresh snapshots, not UI-internal state patches.
                page.evaluate("async()=>{const state=structuredClone(testSeed);delete state.shop_capabilities[66].buy_one;await syncSynthetic(state)}")
                assert page.locator('#shop-items button').count() == 0
                page.evaluate("async()=>{const state=structuredClone(testSeed);state.world.player.gold=99;await syncSynthetic(state)}")
                assert page.locator('#shop-items button:disabled').count() == 2
                assert '余额不足' in page.locator('#shop-items').inner_text()
                assert posts() == 3
                step('Snapshot without capability stays read-only; insufficient gold disables both eligible rows, with no automatic request.')

                # Transport ambiguity calls only the synthetic refresh recorder, once.
                page.evaluate("async()=>{await syncSynthetic();syntheticMode='unknown'}")
                select_slot(0)
                page.locator('#shop-buy-confirm').click()
                page.wait_for_function('syntheticRefreshes===1 && shopUI.buyFlight===null')
                assert posts() == 4 and page.locator('#shop-items button:disabled').count() == 2
                assert assets() == initial
                assert '不会自动重发' in page.locator('#shop-purchase-status').inner_text()
                screenshot('07-unknown-offline-synthetic.png')
                step('Separate explicit synthetic intent with ambiguous transport requests one mocked refresh and never compensates with another purchase; assets unchanged.')
                report['synthetic_posts'] = page.evaluate('syntheticPosts')
                report['synthetic_refreshes'] = page.evaluate('syntheticRefreshes')
                assert not report['pageerrors'], report['pageerrors']
                assert not report['blocked_requests'], report['blocked_requests']
                assert not report['api_network_requests'] and not report['websocket_attempts']
                report['source_sha256_end'] = hashes()
                report['commit_end'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
                report['source_hashes_stable'] = report['source_sha256_start'] == report['source_sha256_end']
                assert report['source_hashes_stable'], 'Source changed during run: rerun required'
                assert report['commit_start'] == report['commit_end'], 'HEAD changed during run: rerun required'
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
        report.setdefault('source_sha256_end', hashes())
        report['source_hashes_stable'] = report['source_sha256_start'] == report['source_sha256_end']
        (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({key: report.get(key) for key in ('status', 'api_requests', 'error', 'source_hashes_stable')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
