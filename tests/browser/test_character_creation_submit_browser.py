"""T183 actual Chrome, OFFLINE SYNTHETIC normal creation-submit DOM acceptance.

Import is inert. Only own random loopback static server is contacted. Exact API
requests are fulfilled in Playwright, never forwarded. No real config, SSE, WS,
game, SQL, accounts, existing server control, or UI/callback replacement.
"""
import argparse
from datetime import datetime, timezone
import functools
import hashlib
import http.server
import json
from pathlib import Path
import re
import subprocess
import threading
import traceback
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[2]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
SELF = 'tests/browser/test_character_creation_submit_browser.py'
TEMPLATES = [dict(type=t, str=11+t, dex=21+t, aim=31+t, luck=41+t, points=2+t) for t in range(4)]
ROW = dict(slot=0, name='Existing0', type=0, level=77, stats=[21,31,41], status=0, status_time=0, pets=[])
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$', re.I)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hashes():
    # Includes every potentially executed helper/script and every served asset.
    web = ROOT / 'web'
    paths = [ROOT / SELF] + [p for p in sorted(web.rglob('*')) if p.is_file() and p.resolve().is_relative_to(web)]
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}


def fresh_output(value):
    out = (ROOT / value).resolve()
    if out.parent != ROOT / 'var' or not out.name.startswith('t183-creation-submit-browser-') or out.exists():
        raise ValueError('Fresh dedicated output required')
    return out


def request_kind(method, url, origin, allowed):
    """Fail closed before any route is continued; no secret URL is reported."""
    try:
        parsed, owned = urlsplit(url), urlsplit(origin)
        if (owned.scheme != 'http' or owned.hostname != '127.0.0.1' or owned.port in (None, 18800)
                or owned.username or owned.password or owned.path or owned.query or owned.fragment):
            return 'blocked'
        if (parsed.scheme, parsed.netloc) != (owned.scheme, owned.netloc) or parsed.query or parsed.fragment:
            return 'blocked'
        path = parsed.path
        if unquote(path) != path or '..' in path.split('/'):
            return 'blocked'
        if method == 'POST' and path in ('/api/characters/create', '/api/characters/templates', '/api/characters/cancel'):
            return 'synthetic_api'
        if method == 'GET' and path in allowed and not path.startswith('/api'):
            return 'static'
    except ValueError:
        pass
    return 'blocked'


def valid_create(body):
    return (isinstance(body, dict) and set(body) == {'epoch','selection_id','slot','type','head','attributes','name','request_id'}
            and all(type(body[k]) is int for k in ('epoch','selection_id','slot','type','head'))
            and body['slot'] == 1 and body['type'] == 0 and body['head'] == 8569
            and body['attributes'] == {'str':11,'dex':23,'aim':31,'luck':41}
            and isinstance(body['name'], str) and re.fullmatch('[A-Za-z0-9]{2,12}', body['name']) is not None
            and isinstance(body['request_id'], str) and UUID.fullmatch(body['request_id']) is not None)


def state(epoch, identity=1, operation=None, rows=None, **recovery):
    selection = dict(epoch=epoch, selection_id=identity, status='waiting', characters=rows or [ROW])
    if operation:
        selection['creation_operation'] = operation
    return dict(mode='standalone', phase='selecting', epoch=epoch, ready=False, connected=True,
                metrics=[], latest=[], world=None, character_selection=selection,
                creation_previous=None, creation_last_result=None, creation_unavailable=False, **recovery)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    try:
        out = fresh_output(args.output)
    except ValueError:
        parser.error('--output must be a fresh var/t183-creation-submit-browser-* directory')
    out.mkdir(parents=True)
    from playwright.sync_api import sync_playwright
    report = dict(status='running', offline=True, synthetic=True, actual_browser=True, actual_game_server=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), source_sha256_start=hashes(),
                  commit_start=subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip(),
                  steps=[], screenshots=[], previews=[], synthetic_api_requests=[], static_requests=[],
                  blocked_requests=[], websocket_attempts=0, pageerrors=0, console_error_count=0,
                  cleanup=dict(browser_closed=False, server_closed=False),
                  limits=['Normal original index/onCreate/LiveConnection.post and browser fetch remain unchanged.',
                          'HTTP responses are Playwright-local interception, never a real gateway/server reply.',
                          'Synthetic state enters through original LiveConnection.sync; no real SSE or Manager.',
                          'Only three representative preview combinations measured; not a new 12-resource certification.',
                          'No true create/05, database persistence, Windows parity, authentication or live transport evidence.'])
    web = (ROOT / 'web').resolve()
    allowed = {'/' + str(p.relative_to(web)) for p in web.rglob('*') if p.is_file() and p.resolve().is_relative_to(web)} | {'/'}
    report['static_whitelist_sha256'] = hashlib.sha256('\n'.join(sorted(allowed)).encode()).hexdigest()
    server = browser = page = thread = pw = None
    pending = []
    mode = 'not_submitted'
    stage = 'static_server'

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = urlsplit(self.path).path
            target = Path(self.translate_path(self.path)).resolve()
            if path not in allowed or path.startswith('/api') or not target.is_relative_to(web) or unquote(path) != path or urlsplit(self.path).query:
                report['blocked_requests'].append({'surface':'static_server','method':'GET'})
                self.send_error(403)
                return
            report['static_requests'].append(path)
            super().do_GET()

        def do_POST(self):
            report['blocked_requests'].append({'surface':'static_server','method':'POST'})
            self.send_error(403)

    try:
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(web)))
        assert server.server_port != 18800
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        pw = sync_playwright().start()
        if True:
            stage = 'launch_chrome'
            browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                args=['--disable-background-networking','--disable-component-update','--no-first-run'])
            report['browser_version'] = browser.version
            assert browser.version.startswith('159.')
            context = browser.new_context(viewport={'width':1440,'height':1100}, service_workers='block')

            def reply(route, payload, status=200):
                route.fulfill(status=status, content_type='application/json', body=json.dumps(payload))

            def route(r):
                req = r.request
                kind = request_kind(req.method, req.url, origin, allowed)
                if kind == 'static':
                    r.continue_()
                elif kind == 'synthetic_api':
                    path = urlsplit(req.url).path
                    body = req.post_data_json
                    record = dict(path=path, body=body, offline_synthetic=True, forwarded=False)
                    report['synthetic_api_requests'].append(record)
                    if path.endswith('/create'):
                        assert valid_create(body), 'Synthetic create body shape mismatch'
                        if mode == 'hold':
                            pending.append((r, record))
                        elif mode == 'reject':
                            record['http_status'] = 409
                            reply(r, {'error':'OFFLINE SYNTHETIC rejection'}, 409)
                        else:
                            record['http_status'] = 200
                            reply(r, {'status':'not_submitted','message':'OFFLINE SYNTHETIC <b>validator</b>'})
                    else:
                        assert set(body) == {'epoch','selection_id'}
                        assert all(type(v) is int for v in body.values())
                        record['http_status'] = 200
                        reply(r, {'status':'ready','templates':TEMPLATES} if path.endswith('/templates') else {'status':'offline','synthetic':True})
                else:
                    # Deliberately omit URL, query, body, headers and exception text.
                    report['blocked_requests'].append({'surface':'browser','method':req.method})
                    r.abort()

            def block_ws(ws):
                report['websocket_attempts'] += 1
                ws.close()

            context.route('**/*', route)
            context.route_web_socket('**/*', block_ws)
            page = context.new_page()
            page.set_default_timeout(15000)
            page.on('pageerror', lambda error: report.update(pageerrors=report['pageerrors']+1))
            page.on('console', lambda msg: report.update(console_error_count=report['console_error_count']+1) if msg.type=='error' else None)
            stage = 'normal_index'
            page.goto(origin + '/')
            page.wait_for_function('!!window.worldPreview?.live && !!window.characterSelectionUI && !!window.characterCreationUI && !!window.gameplay')
            assert page.evaluate('typeof characterCreationUI.onCreate') == 'function'
            page.evaluate('''()=>{
              document.title='T183 OFFLINE SYNTHETIC';
              for(const container of [document.querySelector('main'),characterCreationUI.panel,characterSelectionUI.panel]){
                const badge=document.createElement('p');badge.className='offline-synthetic-banner';
                badge.textContent='T183 · OFFLINE SYNTHETIC · 无实服 / 无真实创建';
                badge.style='background:#831f0b;color:white;padding:12px;font:bold 18px sans-serif';container.prepend(badge);
              }
            }''')
            panel, selection = page.locator('#character-creation'), page.locator('#character-selection')

            def sync(value):
                page.evaluate('(s)=>worldPreview.live.sync(s,worldPreview.live.generation)', value)

            def shot(name, locator=panel):
                assert locator.locator('.offline-synthetic-banner').is_visible()
                locator.screenshot(path=str(out / name))
                report['screenshots'].append(name)

            def step(name):
                report['steps'].append(name)

            def create_requests():
                return [r for r in report['synthetic_api_requests'] if r['path'].endswith('/create')]

            def prepare(name='SubmitTest'):
                panel.locator('input[type=radio][value="1"]').check()
                panel.get_by_role('button', name='准备创建角色', exact=True).click()
                page.wait_for_function('!!characterCreationUI.draft')
                panel.get_by_role('button', name='增加敏捷', exact=True).click()
                panel.get_by_role('button', name='增加敏捷', exact=True).click()
                panel.get_by_label('角色名称', exact=True).fill(name)
                assert panel.get_by_role('button', name='提交创建请求', exact=True).is_enabled()

            def submit():
                count = len(create_requests())
                panel.get_by_role('button', name='提交创建请求', exact=True).click()
                page.wait_for_function('!!characterCreationUI.operation || characterCreationUI.note.includes("创建未提交")')
                # A renderer roundtrip flushes the intercepted fetch event.
                page.wait_for_function('characterCreationUI.createFlight===null') if mode != 'hold' else page.wait_for_function('characterCreationUI.operation?.status==="pending"')
                assert len(create_requests()) == count + 1
                return create_requests()[-1]['body']

            def op(body, status, **extra):
                return {**{k:body[k] for k in ('epoch','selection_id','request_id','slot','name')},'status':status,**extra}

            def locked_selection():
                assert selection.locator('input[value="0"]').is_disabled()
                assert selection.get_by_role('button', name='进入游戏', exact=True).is_disabled()
                assert selection.get_by_role('button', name='取消选角', exact=True).is_enabled()
                selection.get_by_role('button', name='进入游戏', exact=True).evaluate('(el)=>el.click()')

            def old_selectable():
                selection.locator('input[value="0"]').check()
                assert selection.get_by_role('button', name='进入游戏', exact=True).is_enabled()

            stage = 'not_submitted_and_previews'
            sync(state(183))
            prepare()
            manifest = json.loads((web/'character-creation/character-creation-preview.json').read_text())
            samples = [(0,8569),(1,23938),(3,24288)]
            for typ, head in samples:
                item = next(x for x in manifest['candidates'] if x['character_type']==typ and x['avatar_head']==head)
                filename = item['images']['RGB565']
                assert sha(web/'character-creation'/filename) == manifest['output_sha256'][filename]
                panel.get_by_label('角色类型', exact=True).select_option(str(typ))
                panel.get_by_label('外观候选', exact=True).select_option(str(head))
                page.wait_for_function('(file)=>{const i=characterCreationUI.previewImage;return i.complete&&i.naturalWidth>0&&i.currentSrc.endsWith(file)}',arg=filename)
                metrics = panel.locator('.character-creation-preview img').evaluate('''i=>{const r=i.getBoundingClientRect(),p=i.parentElement.getBoundingClientRect();return {natural:[i.naturalWidth,i.naturalHeight],display:[r.width,r.height],inside:r.left>=p.left&&r.right<=p.right&&r.top>=p.top&&r.bottom<=p.bottom,pixelated:getComputedStyle(i).imageRendering==='pixelated'}}''')
                assert metrics['natural']==item['crop'][2:] and metrics['display']==metrics['natural'] and metrics['inside'] and metrics['pixelated']
                report['previews'].append(dict(type=typ,head=head,**metrics))
                shot(f'01-preview-type{typ}-offline-synthetic.png')
            panel.get_by_label('角色类型', exact=True).select_option('0')
            for _ in range(2):
                panel.get_by_role('button', name='增加敏捷', exact=True).click()
            panel.get_by_label('角色名称', exact=True).fill('SubmitTest')
            before = page.evaluate('JSON.stringify(characterCreationUI.draft)')
            first = submit()
            assert page.evaluate('JSON.stringify(characterCreationUI.draft)') == before
            assert page.evaluate('characterCreationUI.operation===null')
            assert 'OFFLINE SYNTHETIC <b>validator</b>' in panel.inner_text()
            assert panel.locator('b').count()==0
            assert panel.get_by_role('button', name='提交创建请求', exact=True).is_enabled()
            shot('02-not-submitted-keeps-draft-offline-synthetic.png')
            step('Original onCreate -> original LiveConnection.post -> browser fetch has exact create body and secure UUID; synthetic not_submitted preserves complete editable draft and renders validator as text.')

            stage = 'queued_pending_cancel'
            mode = 'hold'
            panel.get_by_label('角色名称', exact=True).fill('SubmitAgain')
            second = submit()
            assert second['request_id'] != first['request_id']
            for status in ('queued','pending'):
                sync(state(183,operation=op(second,status,sent=status=='pending')))
                locked_selection()
                assert panel.get_by_role('button', name='提交创建请求', exact=True).is_disabled()
                assert panel.get_by_role('button', name='返回角色选择', exact=True).is_disabled()
                shot(f'03-{status}-offline-synthetic.png', selection)
            delayed, record = pending.pop(0)
            record['http_status']=200
            reply(delayed, {'status':'not_submitted','message':'OFFLINE SYNTHETIC late validator'})
            page.wait_for_function('characterCreationUI.createFlight===null')
            assert page.evaluate('characterCreationUI.operation.status') == 'pending'
            selection.get_by_role('button', name='取消选角', exact=True).click()
            page.wait_for_function('!characterCreationUI.visible && !characterSelectionUI.visible')
            page.wait_for_function('document.getElementById("network-status").textContent.includes("已退出在线预览并释放独立游戏会话")')
            assert report['synthetic_api_requests'][-1]['path'].endswith('/cancel')
            step('Fresh UUID after not_submitted; queued/pending synthetic authority locks edit/back/selection, late validator cannot unlock; normal cancel fetch remains usable and hides both panels.')

            stage = 'http_reject_then_known_result'
            mode = 'reject'
            sync(state(184))
            prepare('RejectTest')
            rejected = submit()
            assert page.evaluate('characterCreationUI.operation.status') == 'unconfirmed'
            sync(state(184,operation=op(rejected,'name_taken',sent=True)))
            old_selectable()
            shot('04-name-taken-offline-synthetic.png')
            panel.get_by_role('button', name='返回角色选择', exact=True).click()
            assert panel.get_by_role('button', name='准备创建角色', exact=True).is_disabled()
            assert panel.locator('input[value="1"]').is_disabled()
            count = len(create_requests())
            panel.get_by_role('button', name='提交创建请求', exact=True).evaluate('(el)=>el.click()')
            assert len(create_requests()) == count
            step('Real browser HTTP 409 from local interception becomes local unknown; injected authoritative name_taken permits old selection but same synthetic Manager identity cannot prepare/create again, including after Back.')

            stage = 'listed_new_lobby'
            mode = 'hold'
            sync(state(185))
            prepare('SynthNew1')
            created = submit()
            result = op(created,'created_unverified',sent=True,listed=True,result=0)
            sync(state(185,operation=result))
            locked_selection()
            delayed, record = pending.pop(0)
            record['http_status']=200
            reply(delayed, {'status':'accepted','synthetic':True})
            newrow = {**ROW,'slot':1,'name':'SynthNew1','level':1}
            newstate = state(185,identity=2,rows=[ROW,newrow])
            newstate['creation_last_result']=result
            sync(newstate)
            assert 'SynthNew1' in selection.inner_text()
            assert '存档尚未核验' in panel.inner_text()
            assert page.evaluate('characterSelectionUI.selectedSlot===null && !worldPreview.live.ready')
            assert selection.get_by_role('button', name='进入游戏', exact=True).is_disabled()
            selection.locator('input[value="1"]').check()
            assert selection.get_by_role('button', name='进入游戏', exact=True).is_enabled()
            assert panel.get_by_role('button', name='准备创建角色', exact=True).is_disabled()
            shot('05-listed-new-lobby-offline-synthetic.png',selection)
            step('Synthetic result=0 plus listed displays new character on new selection_id; no auto-selection/entry; deliberate new-character radio works; same-epoch lastResult blocks another create.')

            stage = 'late_http_new_epoch'
            sync(state(186))
            prepare('OldDraft')
            submit()
            sync(state(187))
            prepare('NewDraft')
            snapshot = page.evaluate('JSON.stringify(characterCreationUI.draft)')
            delayed, record = pending.pop(0)
            record['http_status']=200
            reply(delayed, {'status':'not_submitted','message':'OFFLINE SYNTHETIC obsolete'})
            page.wait_for_function('characterCreationUI.createFlight===null')
            assert page.evaluate('JSON.stringify(characterCreationUI.draft)')==snapshot
            assert page.evaluate('characterCreationUI.operation===null')
            assert 'obsolete' not in panel.inner_text()
            shot('06-old-http-new-draft-offline-synthetic.png')
            step('Delayed old-epoch HTTP response cannot replace new lobby draft/operation/message.')

            stage = 'recovery_and_last_result'
            for epoch, field, value in [(188,'creation_previous',op(created,'unconfirmed',sent=True)),(189,'creation_unavailable',True)]:
                recovered=state(epoch)
                recovered[field]=value
                sync(recovered)
                assert panel.locator('input[value="1"]').is_disabled()
                assert panel.get_by_role('button', name='准备创建角色', exact=True).is_disabled()
                old_selectable()
                shot(f'07-{field}-offline-synthetic.png')
            recovered=state(190)
            recovered['creation_last_result']={**result,'epoch':190}
            sync(recovered)
            assert panel.locator('input[value="1"]').is_disabled()
            old_selectable()
            recovered['epoch']=191
            recovered['character_selection']['epoch']=191
            sync(recovered)
            assert '存档尚未核验' in panel.inner_text()
            prepare('CrossEpoch')
            shot('08-last-result-cross-epoch-offline-synthetic.png')
            step('Previous unknown/unavailable disable creation only while old roster remains selectable; same-epoch lastResult prevents creation; cross-epoch lastResult only displays historical unverified reminder and permits new draft.')

            stage = 'authoritative_unknown_terminal'
            unknown = submit()
            sync(state(191,operation=op(unknown,'unconfirmed',sent=True)))
            for status in ('created_unverified','name_taken','slot_occupied','cancelled'):
                sync(state(191,operation=op(unknown,status,sent=True,listed=True)))
                assert page.evaluate('characterCreationUI.operation.status')=='unconfirmed'
                assert page.evaluate('characterSelectionUI.creationOperation.status')=='unconfirmed'
                locked_selection()
            shot('09-authoritative-unknown-offline-synthetic.png')
            delayed, record = pending.pop(0)
            record['http_status']=200
            reply(delayed, {'status':'accepted','synthetic':True})
            step('Authoritative unknown is terminal in both UIs; contradictory same-UUID success/rejection/cancel cannot unlock it.')
            assert not pending
            assert not report['blocked_requests'] and not report['websocket_attempts'] and not report['pageerrors']
            assert report['console_error_count']==1, 'Only intentional intercepted HTTP 409 may produce console error'
            assert all(x['path']!='/api/characters/select' for x in report['synthetic_api_requests'])
            ids=[x['body']['request_id'] for x in create_requests()]
            assert len(ids)==len(set(ids))
            report.update(real_api_requests=0, real_websockets=0, remote_page_requests=0, synthetic_select_requests=0,
                          synthetic_create_requests=len(ids), synthetic_create_uuid_unique=True)
            stage = 'source_verification'
            report['source_sha256_end']=hashes()
            report['commit_end']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
            assert report['source_sha256_start']==report['source_sha256_end']
            assert report['commit_start']==report['commit_end']
            report['status']='passed'
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error_type=type(error).__name__,
                      error_frames=[dict(file=Path(f.filename).name,line=f.lineno) for f in traceback.extract_tb(error.__traceback__)])
        if page and not page.is_closed():
            try:
                page.locator('main > .offline-synthetic-banner').scroll_into_view_if_needed()
                page.screenshot(path=str(out/'failure-offline-synthetic.png'))
                report['screenshots'].append('failure-offline-synthetic.png')
            except Exception:
                pass
    finally:
        if browser:
            # Browser may already be disconnected after Playwright context exit.
            if browser.is_connected():
                browser.close()
            report['cleanup']['browser_closed']=not browser.is_connected()
        if pw:
            pw.stop()
        if server:
            if thread:
                server.shutdown()
            server.server_close()
            if thread:
                thread.join(timeout=5)
            report['cleanup']['server_closed']=thread is None or not thread.is_alive()
        report['finished_utc']=datetime.now(timezone.utc).isoformat()
        report.setdefault('source_sha256_end',hashes())
        report['source_hashes_stable']=report['source_sha256_start']==report['source_sha256_end']
        report['screenshot_sha256']={name:sha(out/name) for name in report['screenshots']}
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({k:report.get(k) for k in ('status','failed_stage','error_type','source_hashes_stable','cleanup')},ensure_ascii=False))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    raise SystemExit(main())
