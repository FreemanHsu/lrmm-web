"""T160 real Chrome, OFFLINE/SYNTHETIC character-selection DOM acceptance.

Inert on import. Requires a fresh var/t160-* output directory. Only existing
web/ static GETs on an ephemeral loopback origin are allowed. No real API,
EventSource, WebSocket, game server, configuration, SQL, or account access.
"""
import argparse
from datetime import datetime, timezone
import functools
import hashlib
import http.server
import json
from pathlib import Path
import subprocess
import threading
import traceback
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SOURCES = [
    'web/index.html', 'web/world-player.js', 'web/live-connection.js',
    'web/character-selection-ui.js', 'web/gameplay-ui.js',
    'gateway/client.py', 'gateway/standalone.py',
    'gateway/character_selection_session.py', 'docs/CONTRACTS.md',
    'tests/browser/test_character_selection_browser.py',
]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.parent != ROOT / 'var' or not out.name.startswith('t160-') or out.exists():
        parser.error('--output must be a fresh var/t160-* directory')
    out.mkdir(parents=True)
    report = dict(status='running', offline=True, synthetic=True, actual_browser=True,
                  actual_game_server=False, started_utc=datetime.now(timezone.utc).isoformat(),
                  source_sha256_start=hashes(),
                  commit_start=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  steps=[], screenshots=[], pageerrors=[], console_errors=[],
                  blocked_requests=[], api_network_attempts=[], websocket_attempts=[],
                  static_requests=[], cleanup={'browser_closed': False, 'server_closed': False},
                  limits=['Synthetic parsed state/event injection, not actual HTTP/SSE transport or backend validation.',
                          'POST replaced on this LiveConnection instance with a synthetic intent recorder.',
                          'No authentication, Manager 06, Zone entry, asset action, SQL or real service.',
                          'Malicious name is intentionally outside backend name length constraints; DOM safety only.'])
    server = None
    page = None

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = urlsplit(self.path).path
            target = Path(self.translate_path(self.path)).resolve()
            if path.startswith('/api') or not target.is_relative_to((ROOT / 'web').resolve()):
                report['api_network_attempts'].append(self.path)
                self.send_error(403)
                return
            report['static_requests'].append(self.path)
            super().do_GET()

        def do_POST(self):
            report['api_network_attempts'].append(self.path)
            self.send_error(403)

    try:
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'web')))
        assert server.server_port != 18800
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
            try:
                report['browser_version'] = browser.version
                context = browser.new_context(viewport={'width': 1440, 'height': 1100}, service_workers='block')

                def route(r):
                    req = r.request
                    path = urlsplit(req.url).path
                    if req.method == 'GET' and req.url.startswith(origin + '/') and not path.startswith('/api'):
                        r.continue_()
                    else:
                        entry = dict(url=req.url, method=req.method)
                        report['blocked_requests'].append(entry)
                        if path.startswith('/api'):
                            report['api_network_attempts'].append(entry)
                        r.abort()

                context.route('**/*', route)
                context.route_web_socket('**/*', lambda ws: (report['websocket_attempts'].append(ws.url), ws.close()))
                page = context.new_page()
                page.set_default_timeout(15000)
                page.on('pageerror', lambda error: report['pageerrors'].append(str(error)))
                page.on('console', lambda msg: report['console_errors'].append(msg.text) if msg.type == 'error' else None)
                page.goto(origin + '/')
                page.wait_for_function('!!window.worldPreview?.live && !!window.characterSelectionUI && !!window.gameplay')
                assert page.locator('#character-selection').is_hidden()
                page.evaluate('''()=>{
                  window.syntheticPosts=[];window.syntheticDeferred=[];
                  window.syntheticName='<img src=x onerror="window.syntheticXSS=1">';
                  window.syntheticRows=[{slot:0,name:'SYNTHETIC_0',type:0,level:20},{slot:2,name:syntheticName,type:3,level:7}];
                  worldPreview.live.post=(path,body)=>{
                    if(!['/api/characters/select','/api/characters/cancel'].includes(path))throw Error('Unexpected synthetic intent '+path);
                    syntheticPosts.push({path,body:structuredClone(body),synthetic:true});
                    return new Promise((resolve,reject)=>syntheticDeferred.push({resolve,reject}));
                  };
                  window.syncSynthetic=(epoch,id,rows=syntheticRows,status='waiting')=>worldPreview.live.sync({mode:'standalone',phase:'selecting',epoch,ready:false,connected:true,metrics:[],latest:[],world:null,character_selection:{epoch,selection_id:id,status,characters:structuredClone(rows)}},worldPreview.live.generation);
                  window.emitSynthetic=patch=>worldPreview.live.event({id:worldPreview.live.lastId+1,epoch:worldPreview.live.epoch,...patch});
                  const badge=document.createElement('p');badge.id='offline-evidence';badge.textContent='T160 · 离线合成 / OFFLINE SYNTHETIC · 无实服 / 无真实 API';badge.style='background:#831f0b;color:white;padding:14px;font:bold 18px sans-serif';
                  document.querySelector('.character-selection-panel').prepend(badge);
                }''')

                def step(name):
                    report['steps'].append(name)

                def shot(name):
                    page.locator('#character-selection').scroll_into_view_if_needed()
                    page.locator('#character-selection').screenshot(path=str(out / name))
                    report['screenshots'].append(name)

                page.evaluate('syncSynthetic(160,1,[])')
                assert page.locator('#character-selection').is_visible()
                assert page.locator('#character-selection input:visible').count() == 0
                assert page.get_by_role('button', name='进入游戏', exact=True).is_disabled()
                assert '没有可选择的角色' in page.locator('.character-selection-panel [role=status]').inner_text()
                shot('01-empty-offline-synthetic.png')
                step('Actual static page loads and sync restores zero-character lobby; all three empty slots cannot submit.')

                page.evaluate('syncSynthetic(160,2)')
                assert page.locator('#character-selection input:visible').count() == 2
                assert page.locator('#character-selection input[value="1"]').is_hidden()
                assert '槽 1 · 空槽' in page.locator('#character-selection').inner_text()
                assert page.evaluate('document.querySelector("#character-selection").textContent.includes(syntheticName) && !window.syntheticXSS && !document.querySelector("#character-selection img")')
                page.locator('#character-selection input[value="2"]').check()
                assert page.get_by_role('button', name='进入游戏', exact=True).is_enabled()
                shot('02-sparse-literal-name-offline-synthetic.png')
                page.get_by_role('button', name='进入游戏', exact=True).click()
                assert page.evaluate('syntheticPosts.length===1')
                assert page.evaluate('syntheticPosts[0]') == dict(path='/api/characters/select', body=dict(epoch=160, selection_id=2, slot=2, name='<img src=x onerror="window.syntheticXSS=1">'), synthetic=True)
                assert page.get_by_role('button', name='进入游戏', exact=True).is_disabled()
                page.evaluate('document.querySelector(".character-selection-panel button").click()')
                assert page.evaluate('syntheticPosts.length===1')
                step('Real radio/check and enter button record exact sparse slot 2/name/epoch/id; empty slot disabled, malicious name literal, disabled repeat click sends nothing.')

                page.evaluate('syntheticDeferred[0].resolve({status:"submitted",synthetic:true})')
                page.wait_for_function('characterSelectionUI.submitted && !characterSelectionUI.flight')
                assert not page.evaluate('worldPreview.live.ready')
                assert '等待服务器入图' in page.locator('.character-selection-panel [role=status]').inner_text()
                shot('03-submitted-waits-offline-synthetic.png')
                page.evaluate('syncSynthetic(160,2)')
                assert page.get_by_role('button', name='进入游戏', exact=True).is_disabled()
                step('Synthetic HTTP submitted only locks and waits; ready remains false and same-lobby waiting snapshot cannot unlock duplicate selection.')

                page.evaluate('syncSynthetic(161,3)')
                page.locator('#character-selection input[value="0"]').check()
                page.evaluate('''async()=>{
                  await emitSynthetic({type:'character_selection',epoch:160,selection:{epoch:160,selection_id:99,status:'waiting',characters:[]}});
                  await emitSynthetic({type:'character_selection',epoch:161,selection:{epoch:161,selection_id:2,status:'waiting',characters:[]}});
                }''')
                assert page.evaluate('characterSelectionUI.epoch===161 && characterSelectionUI.selection.selection_id===3 && characterSelectionUI.selectedSlot===0')
                page.get_by_role('button', name='进入游戏', exact=True).click()
                assert page.evaluate('syntheticPosts.length===2')
                page.evaluate('syncSynthetic(162,4)')
                page.evaluate('syntheticDeferred[1].resolve({status:"submitted",synthetic:true})')
                assert page.evaluate('characterSelectionUI.epoch===162 && characterSelectionUI.selection.selection_id===4 && !characterSelectionUI.submitted && !characterSelectionUI.flight && characterSelectionUI.selectedSlot===null')
                page.locator('#character-selection input[value="0"]').check()
                assert page.get_by_role('button', name='进入游戏', exact=True).is_enabled()
                step('Old epoch and lower lobby id events ignored; new lobby clears selection and late previous HTTP cannot lock or select it.')

                page.evaluate('syncSynthetic(163,5,syntheticRows,"submitted")')
                assert page.get_by_role('button', name='进入游戏', exact=True).is_disabled()
                assert page.locator('#character-selection').is_visible()
                assert not page.evaluate('worldPreview.live.ready')
                step('Restored authoritative submitted snapshot displays waiting without pretending to enter a map.')

                page.evaluate('syncSynthetic(164,6)')
                page.locator('#character-selection input[value="0"]').check()
                page.get_by_role('button', name='进入游戏', exact=True).click()
                assert page.evaluate('syntheticPosts.length===3')
                page.evaluate('window.preCancelGeneration=worldPreview.live.generation')
                page.get_by_role('button', name='取消选角', exact=True).click()
                assert page.evaluate('syntheticPosts.length===4')
                assert page.evaluate('syntheticPosts[3]') == dict(path='/api/characters/cancel', body=dict(epoch=164, selection_id=6), synthetic=True)
                assert page.evaluate('worldPreview.live.generation>preCancelGeneration && !worldPreview.live.ready && worldPreview.live.source===null')
                assert page.locator('#character-selection').is_hidden()
                page.evaluate('syntheticDeferred[3].resolve({status:"offline",synthetic:true})')
                page.wait_for_function('!document.querySelector("#character-login").disabled && document.querySelector("#live-disconnect").disabled')
                page.evaluate('syntheticDeferred[2].resolve({status:"submitted",synthetic:true})')
                assert page.evaluate('!characterSelectionUI.visible && characterSelectionUI.selection===null && characterSelectionUI.selectedSlot===null && !worldPreview.live.ready && worldPreview.liveWorld===null && gameplay.world===null')
                assert page.locator('#live-connect').is_enabled()
                assert '已退出在线预览' in page.locator('#network-status').inner_text()
                step('Cancel while select HTTP pending sends exact epoch/id to dedicated cancel endpoint; stream generation revoked before reply; HTTP success without SSE restores offline buttons and clears UI/world; late select reply stays inert.')

                page.evaluate('syncSynthetic(165,7)')
                page.locator('#character-selection input[value="0"]').check()
                page.get_by_role('button', name='进入游戏', exact=True).click()
                page.evaluate('syntheticDeferred[4].reject(Object.assign(Error("Synthetic refusal"),{serverRejected:true}))')
                page.wait_for_function('!characterSelectionUI.flight')
                assert page.evaluate('!characterSelectionUI.uncertain && characterSelectionUI.selectedSlot===null')
                page.locator('#character-selection input[value="0"]').check()
                page.get_by_role('button', name='进入游戏', exact=True).click()
                page.evaluate('syntheticDeferred[5].reject(Error("Synthetic lost response"))')
                page.wait_for_function('characterSelectionUI.uncertain')
                assert page.get_by_role('button', name='进入游戏', exact=True).is_disabled()
                assert '不会自动重发' in page.locator('.character-selection-panel [role=status]').inner_text()
                shot('04-uncertain-no-retry-offline-synthetic.png')
                step('Explicit synthetic rejection allows deliberate reselection; unknown HTTP outcome locks selection and never retries.')

                page.evaluate('syncSynthetic(166,8)')
                assert page.evaluate('!characterSelectionUI.uncertain && characterSelectionUI.selectedSlot===null')
                shot('05-new-lobby-clears-offline-synthetic.png')
                page.evaluate('emitSynthetic({type:"phase",phase:"entering"})')
                assert page.locator('#character-selection').is_hidden()
                assert page.evaluate('characterSelectionUI.selection===null && !worldPreview.live.ready')
                step('Fresh lobby clears uncertainty; entering phase clears/hides old panel but cannot itself declare ready.')
                report['synthetic_posts'] = page.evaluate('syntheticPosts')
                assert len(report['synthetic_posts']) == 6
                assert not report['pageerrors'], report['pageerrors']
                assert not report['console_errors'], report['console_errors']
                assert not report['blocked_requests'], report['blocked_requests']
                assert not report['api_network_attempts'], report['api_network_attempts']
                assert not report['websocket_attempts'], report['websocket_attempts']
                report['source_sha256_end'] = hashes()
                report['commit_end'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
                assert report['source_sha256_start'] == report['source_sha256_end'], 'Sources changed during run'
                assert report['commit_start'] == report['commit_end'], 'HEAD changed during run'
                report.update(status='passed', real_api_requests=0, real_websockets=0, remote_page_requests=0)
            finally:
                if report['status'] != 'passed' and page:
                    try:
                        page.screenshot(path=str(out / 'failure-offline-synthetic.png'))
                        report['screenshots'].append('failure-offline-synthetic.png')
                    except Exception:
                        pass
                browser.close()
                report['cleanup']['browser_closed'] = True
    except BaseException as error:
        report.update(status='failed', error=str(error), traceback=traceback.format_exc())
        raise
    finally:
        if server:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
            report['cleanup']['server_closed'] = not thread.is_alive()
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        report.setdefault('source_sha256_end', hashes())
        report['source_hashes_stable'] = report['source_sha256_start'] == report['source_sha256_end']
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({key: report.get(key) for key in ('status', 'real_api_requests', 'error', 'source_hashes_stable', 'cleanup')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
