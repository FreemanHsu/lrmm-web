"""T174 actual Chrome OFFLINE SYNTHETIC creation-preparation DOM acceptance.

Inert on import. Only repository web static GETs on our random loopback port.
No API, SSE, WS, game/SQL/config access, or control of existing services.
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
from urllib.parse import urlsplit, unquote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
SOURCES = ['web/index.html', 'web/world-player.js', 'web/live-connection.js',
           'web/character-selection-ui.js', 'web/character-creation-ui.js',
           'gateway/standalone.py', 'gateway/client.py',
           'gateway/character_selection_session.py',
           'tests/browser/test_character_creation_browser.py']
HEADS = [[8569, 23017, 22176], [10719, 23938, 32736],
         [5624, 19848, 19008], [605, 21928, 24288]]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hashes():
    names = SOURCES + [str(p.relative_to(ROOT)) for p in sorted((ROOT / 'web/character-creation').glob('*')) if p.is_file()]
    return {name: sha(ROOT / name) for name in names}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.parent != ROOT / 'var' or not out.name.startswith('t174-') or out.exists():
        parser.error('--output must be a fresh var/t174-* directory')
    out.mkdir(parents=True)
    report = dict(status='running', offline=True, synthetic=True, actual_browser=True,
                  actual_game_server=False, started_utc=datetime.now(timezone.utc).isoformat(),
                  source_sha256_start=hashes(),
                  commit_start=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  steps=[], screenshots=[], previews=[], pageerrors=[], console_errors=[],
                  blocked_requests=[], api_network_attempts=[], websocket_attempts=[], static_requests=[],
                  cleanup={'browser_closed': False, 'server_closed': False},
                  limits=['Parsed synthetic state injection; no live HTTP/SSE/Manager result evidence.',
                          'Only this page LiveConnection.post replaced by controlled intent recorder.',
                          'Isolated fake onCreate callbacks test locks only; production onCreate remains absent.',
                          'Original generated PNGs/manifest read; no original source/config/account access.',
                          'Static original figures only; not Windows geometry/animation/display-mode parity.'])
    server = page = None
    web = (ROOT / 'web').resolve()
    allowed = {'/' + str(p.relative_to(web)) for p in web.rglob('*') if p.is_file() and p.resolve().is_relative_to(web)}
    allowed.add('/')
    report['request_policy'] = 'GET only; exact preexisting web static path on own random loopback origin; API and WS denied; no redirects to external origins'
    report['static_whitelist_sha256'] = hashlib.sha256('\n'.join(sorted(allowed)).encode()).hexdigest()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            target = Path(self.translate_path(self.path)).resolve()
            if path not in allowed or path.startswith('/api') or not target.is_relative_to(web):
                report['blocked_requests'].append({'server_path': self.path})
                self.send_error(403)
                return
            report['static_requests'].append(self.path)
            super().do_GET()

        def do_POST(self):
            report['api_network_attempts'].append(self.path)
            self.send_error(403)

    try:
        manifest = json.loads((web / 'character-creation/character-creation-preview.json').read_text())
        candidates = manifest['candidates']
        assert len(candidates) == 12
        for item in candidates:
            filename = item['images']['RGB565']
            asset = web / 'character-creation' / filename
            assert asset.is_file(), f'Missing original generated preview: {filename}; no substitution'
            assert sha(asset) == manifest['output_sha256'][filename], filename
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(web)))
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
                assert browser.version.startswith('159.'), browser.version
                context = browser.new_context(viewport={'width': 1440, 'height': 1100}, service_workers='block')

                def route(r):
                    req = r.request
                    path = unquote(urlsplit(req.url).path)
                    if req.method == 'GET' and req.url.startswith(origin + '/') and path in allowed and not path.startswith('/api'):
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
                page.wait_for_function('!!window.worldPreview?.live && !!window.characterSelectionUI && !!window.characterCreationUI && !!window.gameplay')
                assert page.locator('#character-creation').is_hidden()
                assert page.locator('#character-selection').is_hidden()
                assert page.evaluate('typeof characterCreationUI.onCreate') == 'undefined'
                page.evaluate('''()=>{
                  window.syntheticPosts=[];window.syntheticDeferred=[];
                  window.syntheticRows=[{slot:0,name:'Existing0',type:0,level:77,stats:[21,31,41],status:0,status_time:0,pets:[]}];
                  window.syntheticTemplates=Array.from({length:4},(_,type)=>({type,str:11+type,dex:21+type,aim:31+type,luck:41+type,points:2+type}));
                  window.syntheticState=(epoch,id,templates=null,phase='selecting')=>({mode:'standalone',phase,epoch,ready:false,connected:phase==='selecting',metrics:[],latest:[],world:null,character_selection:phase==='selecting'?{epoch,selection_id:id,status:'waiting',characters:structuredClone(syntheticRows),...(templates?{creation_templates:templates}:{})}:null});
                  window.syncSynthetic=(epoch,id,templates=null,phase='selecting')=>worldPreview.live.sync(syntheticState(epoch,id,templates,phase),worldPreview.live.generation);
                  worldPreview.live.post=(path,body)=>{
                    if(!['/api/characters/templates','/api/characters/select','/api/characters/cancel'].includes(path))throw Error('Unexpected synthetic intent '+path);
                    syntheticPosts.push({path,body:structuredClone(body),synthetic:true});
                    return new Promise((resolve,reject)=>syntheticDeferred.push({resolve,reject}));
                  };
                  window.addSyntheticBanner=container=>{const badge=document.createElement('p');badge.textContent='T174 · OFFLINE SYNTHETIC · 离线合成状态 · 无实服 / 无真实创建';badge.style='background:#831f0b;color:white;padding:14px;font:bold 18px sans-serif';container.prepend(badge)};
                  addSyntheticBanner(characterCreationUI.panel);
                }''')
                panel = page.locator('#character-creation')
                select_panel = page.locator('#character-selection')

                def step(name):
                    report['steps'].append(name)

                def shot(name, locator=panel):
                    locator.scroll_into_view_if_needed()
                    locator.screenshot(path=str(out / name))
                    report['screenshots'].append(name)

                def prepare():
                    panel.locator('input[type=radio][value="1"]').check()
                    panel.get_by_role('button', name='准备创建角色', exact=True).click()

                def resolve(index):
                    page.evaluate('(i)=>syntheticDeferred[i].resolve({status:"ready",templates:syntheticTemplates})', index)
                    page.wait_for_function('!!characterCreationUI.draft')

                page.evaluate('syncSynthetic(174,1)')
                assert panel.is_visible() and select_panel.is_visible()
                assert panel.locator('input[type=radio][value="0"]').is_disabled()
                assert panel.get_by_role('button', name='准备创建角色', exact=True).is_disabled()
                prepare()
                assert page.evaluate('syntheticPosts[0]') == dict(path='/api/characters/templates', body={'epoch':174,'selection_id':1}, synthetic=True)
                assert panel.get_by_role('button', name='准备创建角色', exact=True).is_disabled()
                page.evaluate('syncSynthetic(174,1,{status:"loading"})')
                assert select_panel.locator('input[value="0"]').is_disabled()
                assert select_panel.get_by_role('button', name='进入游戏', exact=True).is_disabled()
                assert select_panel.get_by_role('button', name='取消选角', exact=True).is_enabled()
                page.evaluate('characterSelectionUI.confirmButton.click()')
                assert page.evaluate('syntheticPosts.filter(p=>p.path.endsWith("select")).length') == 0
                report['selection_during_template_loading'] = {
                    'enter_button_enabled': False, 'radio_disabled': True, 'cancel_enabled': True,
                    'synthetic_select_callbacks': 0, 'client_guard_status': 'PASS: loading disables character confirmation and preserves cancel'}
                shot('01-loading-offline-synthetic.png')
                panel.get_by_role('button', name='返回角色选择', exact=True).click()
                page.evaluate('syntheticDeferred[0].resolve({status:"ready",templates:syntheticTemplates})')
                page.evaluate('syncSynthetic(174,1,{status:"ready",templates:syntheticTemplates})')
                assert page.evaluate('characterCreationUI.draft===null')
                prepare()
                assert page.evaluate('syntheticPosts.filter(p=>p.path.endsWith("templates")).length') == 1
                select_panel.locator('input[value="0"]').check()
                assert select_panel.get_by_role('button', name='进入游戏', exact=True).is_enabled()
                step('Actual index initializes both UIs; deliberate empty slot reads templates once; authoritative loading blocks selection while cancel remains enabled; ready permits deliberate selection; back plus late template HTTP/snapshot never reopens; deliberate cached prepare works.')

                for item in candidates:
                    typ, head = item['character_type'], item['avatar_head']
                    panel.get_by_label('角色类型', exact=True).select_option(str(typ))
                    assert panel.get_by_label('角色名称', exact=True).input_value() == ''
                    assert page.evaluate('characterCreationUI.draft.remaining') == 2 + typ
                    assert panel.get_by_label('外观候选', exact=True).input_value() == str(HEADS[typ][0])
                    panel.get_by_label('外观候选', exact=True).select_option(str(head))
                    page.wait_for_function('(file)=>{const i=characterCreationUI.previewImage;return i.complete&&i.naturalWidth>0&&i.currentSrc.endsWith(file)}', arg=item['images']['RGB565'])
                    metrics = panel.locator('.character-creation-preview img').evaluate('''i=>{const r=i.getBoundingClientRect(),p=i.parentElement.getBoundingClientRect(),s=getComputedStyle(i);return {natural:[i.naturalWidth,i.naturalHeight],display:[r.width,r.height],inside:r.left>=p.left&&r.top>=p.top&&r.right<=p.right&&r.bottom<=p.bottom,objectFit:s.objectFit,imageRendering:s.imageRendering,src:i.getAttribute('src')}}''')
                    assert metrics['natural'] == item['crop'][2:]
                    assert metrics['display'] == metrics['natural']
                    assert metrics['inside'] and metrics['imageRendering'] == 'pixelated'
                    assert page.evaluate('characterCreationUI.previewNote.textContent') == ''
                    report['previews'].append({'type':typ,'head':head,**metrics})
                    shot(f'02-preview-type{typ}-head{head}-offline-synthetic.png')
                step('All 12 original RGB565 previews matched manifest hashes and loaded through actual type/head DOM controls at natural dimensions, inside parent, no clipping or missing asset notices.')

                panel.get_by_label('角色类型', exact=True).select_option('0')
                assert panel.get_by_role('button', name='减少力量', exact=True).is_disabled()
                panel.get_by_role('button', name='增加力量', exact=True).click()
                panel.get_by_role('button', name='增加敏捷', exact=True).click()
                assert panel.get_by_role('button', name='增加幸运', exact=True).is_disabled()
                panel.get_by_role('button', name='减少力量', exact=True).click()
                panel.get_by_role('button', name='增加准确', exact=True).click()
                assert page.evaluate('JSON.stringify(characterCreationUI.draft.attributes)') == '{"str":11,"dex":22,"aim":32,"luck":41}'
                name_input = panel.get_by_label('角色名称', exact=True)
                for value in [' A1', 'A1 ', '中文', 'A_b', 'A', 'A'*13]:
                    name_input.fill(value)
                    assert name_input.input_value() == value
                    assert name_input.get_attribute('aria-invalid') == 'true'
                name_input.fill('AbC123')
                assert name_input.get_attribute('aria-invalid') == 'false'
                assert '后端执行实际过滤和重名检查' in panel.inner_text()
                assert '创建尚未开放' in panel.inner_text()
                assert panel.get_by_role('button', name='提交创建请求', exact=True).is_disabled()
                before = page.evaluate('syntheticPosts.length')
                page.evaluate('characterCreationUI.submitButton.click()')
                assert page.evaluate('syntheticPosts.length') == before
                report['name_input_style'] = name_input.evaluate('i=>{const s=getComputedStyle(i),r=i.getBoundingClientRect();return {color:s.color,background:s.backgroundColor,font:s.font,width:r.width,height:r.height,type:i.type,value:i.value}}')
                shot('03-complete-draft-unopened-offline-synthetic.png')
                name_input.fill('Changed')
                panel.get_by_label('角色类型', exact=True).select_option('3')
                assert name_input.input_value() == ''
                assert page.evaluate('characterCreationUI.draft.remaining') == 5
                step('Real plus/minus enforce template baseline and budget; names preserve case/spacing with format hints; completed draft cannot submit with production onCreate absent; switching type resets allocations/name/head.')

                for phase in ['entering', 'offline']:
                    page.evaluate('(phase)=>syncSynthetic(worldPreview.live.epoch,2,null,phase)', phase)
                    assert panel.is_hidden() and select_panel.is_hidden()
                    assert page.evaluate('characterCreationUI.draft===null && characterSelectionUI.selection===null && !worldPreview.live.ready')
                    page.evaluate('syncSynthetic(175,2)')
                prepare()
                old_index = page.evaluate('syntheticDeferred.length-1')
                page.evaluate('syncSynthetic(176,3)')
                page.evaluate('(i)=>syntheticDeferred[i].resolve({status:"ready",templates:syntheticTemplates})', old_index)
                assert page.evaluate('characterCreationUI.draft===null && characterCreationUI.templateStatus===null')
                prepare()
                current_index = page.evaluate('syntheticDeferred.length-1')
                select_panel.get_by_role('button', name='取消选角', exact=True).click()
                cancel_index = page.evaluate('syntheticDeferred.length-1')
                assert page.evaluate('syntheticPosts.at(-1).path') == '/api/characters/cancel'
                assert panel.is_hidden() and select_panel.is_hidden()
                page.evaluate('(i)=>syntheticDeferred[i].resolve({status:"offline",synthetic:true})', cancel_index)
                page.evaluate('(i)=>syntheticDeferred[i].resolve({status:"ready",templates:syntheticTemplates})', current_index)
                assert page.evaluate('characterCreationUI.draft===null && !characterCreationUI.visible && !worldPreview.live.ready')
                step('Entering/offline clear both panels and draft; new epoch rejects late old templates; actual cancel callback clears both UIs before late templates complete.')

                for status in ['unavailable', 'unknown']:
                    page.evaluate('(status)=>syncSynthetic(177,4,{status})', status)
                    assert select_panel.locator('input[value="0"]').is_disabled()
                    assert select_panel.get_by_role('button', name='进入游戏', exact=True).is_disabled()
                    assert select_panel.get_by_role('button', name='取消选角', exact=True).is_enabled()
                    page.evaluate('characterSelectionUI.confirmButton.click()')
                    assert page.evaluate('syntheticPosts.filter(p=>p.path.endsWith("select")).length') == 0
                report['selection_unavailable_unknown_guard'] = 'PASS: both states block confirmation, preserve cancellation, zero select callbacks'
                step('Unavailable and unknown template states fail closed in selection controls while cancel stays enabled; no synthetic select callback.')

                page.evaluate('''()=>{
                  const box=document.createElement('section');box.id='synthetic-hook';box.className='play-panel';document.querySelector('main').prepend(box);
                  window.fakeCreates=[];window.fakeDeferred=[];
                  window.hook=new CharacterCreationUI({container:box,onCreate:body=>{fakeCreates.push(structuredClone(body));return new Promise((resolve,reject)=>fakeDeferred.push({resolve,reject}))}});
                  hook.setState(syntheticState(900,1,{status:'ready',templates:syntheticTemplates}));addSyntheticBanner(hook.panel);
                }''')
                hook = page.locator('#synthetic-hook')
                hook.locator('input[type=radio][value="1"]').check()
                hook.get_by_role('button', name='准备创建角色', exact=True).click()
                hook.get_by_role('button', name='增加敏捷', exact=True).click()
                hook.get_by_role('button', name='增加敏捷', exact=True).click()
                hook.get_by_label('角色名称', exact=True).fill('HookTest')
                hook.get_by_role('button', name='提交创建请求', exact=True).click()
                assert page.evaluate('fakeCreates.length') == 1
                assert hook.get_by_role('button', name='返回角色选择', exact=True).is_disabled()
                assert hook.get_by_role('button', name='提交创建请求', exact=True).is_disabled()
                shot('04-hook-only-pending-offline-synthetic.png', hook)
                page.evaluate('fakeDeferred[0].reject(Error("synthetic transport uncertainty"))')
                page.wait_for_function('hook.operation.status==="unconfirmed"')
                assert '不会自动重发' in hook.inner_text()
                page.evaluate('hook.submitButton.click();hook.backButton.click()')
                assert page.evaluate('fakeCreates.length') == 1
                assert hook.get_by_role('button', name='返回角色选择', exact=True).is_disabled()
                shot('05-hook-only-unconfirmed-offline-synthetic.png', hook)
                report['fake_create_callbacks'] = page.evaluate('fakeCreates')
                step('Separate explicitly synthetic component hook records one immutable fake create callback; pending and unknown outcome lock edits/back/duplicate submit; no real create API or transport exists in test.')
                report['synthetic_posts'] = page.evaluate('syntheticPosts')
                assert all(p['path'] != '/api/characters/create' for p in report['synthetic_posts'])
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
        report['screenshot_sha256'] = {name:sha(out / name) for name in report['screenshots']}
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({key:report.get(key) for key in ['status','real_api_requests','error','source_hashes_stable','cleanup']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
