"""T568 finite Chrome/normal-page quest wiring check; ALL game data is synthetic.

Import is inert. Only root runs main: random loopback static server, native
LiveConnection fetch with strict synthetic API routes, production event path.
No gateway, accounts, actual game packets, SQL, configuration or cache writes.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import http.server
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time
import traceback
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
MAX_SECONDS = 180
MAX_REQUESTS = 1024
API_KEYS = {
    '/api/npc/open': {'epoch', 'npc_key', 'expected_resource', 'request_id'},
    '/api/npc/select': {'epoch', 'npc_key', 'expected_resource', 'request_id', 'revision', 'choice'},
    '/api/quests/action': {'epoch', 'npc_key', 'expected_resource', 'request_id', 'revision', 'action', 'expected'},
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fresh_output(value):
    out = (ROOT / value).resolve()
    if out.parent != ROOT / 'var' or not out.name.startswith('t568-quest-browser-') or out.exists():
        raise ValueError('output must be fresh var/t568-quest-browser-*')
    return out


def static_path(web, origin, method, url):
    parsed, base = urlsplit(url), urlsplit(origin)
    if method != 'GET' or parsed.scheme != 'http' or parsed.netloc != base.netloc or parsed.query or parsed.fragment:
        return None
    path = unquote(parsed.path)
    if path.startswith('/api') or '\\' in path or '..' in Path(path).parts:
        return None
    target = (web / (path.lstrip('/') or 'index.html')).resolve()
    return target if target.is_relative_to(web) and target.is_file() else None


def validate_post(path, body, expected):
    """Only the next explicitly scripted intention; no generic API proxy."""
    if path not in API_KEYS or not isinstance(body, dict) or set(body) != API_KEYS[path]:
        raise ValueError('unexpected synthetic API shape')
    request_id = body.get('request_id')
    if not isinstance(request_id, str) or not re.fullmatch(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', request_id):
        raise ValueError('expected native UUID')
    actual = {k: v for k, v in body.items() if k != 'request_id'}
    # JSON comparison also distinguishes bool from int; body must be exact.
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError('synthetic intention differs from armed expectation')
    if path == '/api/npc/select' and body['choice'] not in (2, 3, 4, 5):
        raise ValueError('quest writes must never use generic NPC select')
    return request_id


GUARD = r"""(()=>{
 window.__t568Forbidden=[];window.__t568Streams=[];
 const deny=kind=>{__t568Forbidden.push(kind);throw Error('T568 forbidden '+kind)};
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
 // Synthetic stream lifecycle only. Events use production LiveConnection.event.
 window.EventSource=class{constructor(path){
  if(path!=='/api/events')deny('unexpected EventSource');
  __t568Streams.push({path,synthetic:true});
  queueMicrotask(()=>{if(!this.closed)this.onopen?.()});
 }close(){this.closed=true}};
})()"""

SETUP = r"""()=>{
 const live=worldPreview.live,ui=questActionUI,copy=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T568 '+label)};
 check(live instanceof LiveConnection&&ui instanceof QuestActionUI,'production instances');
 check(live.get===LiveConnection.prototype.get&&live.post===LiveConnection.prototype.post,'native production fetch');
 const banner=document.createElement('p');banner.id='t568-banner';
 banner.style='background:#8b1616;color:white;padding:10px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成任务、NPC与收据 · NO ACTUAL GAME';
 document.getElementById('quest-panel').prepend(banner);
 const h=window.__t568={live,ui,check,events:[],checks:[],eventId:0,
  item(slot,item,count=1){return {slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}},
  menu(choice,revision=choice){return {npc:7,resource:210,revision,request_id:'synthetic-menu-'+revision,
   text:'SYNTHETIC 德比 · 原选项编号 '+choice,text_encoding_valid:true,
   options:[{id:choice,text:choice===6?'好的，我现在就去':choice===12?'好的':'合成原菜单下一步 '+choice,text_encoding_valid:true}]}},
  state(epoch=568,action='accept'){
   const d=worldPreview.data,map=d.map,cell=[...d.spawn];check(map==='057','production map057');
   const quests=action==='accept'?{}:{'1':action==='complete'?2:1};
   const inventory={pocket:{'0':h.item(0,354,2),'1':h.item(1,356)},equipment:{}};
   const s={epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,
     profile:MapCollision.PROFILE,map_sha256:d.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,
     flags_b64:d.flags_b64,metadata_b64:d.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},
     clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},
     player:{entity_id:9,name:'SYNTHETIC T568',type:0,color:8569,level:7,free_points:2,
      stats:[999,21,32,43,54,65,76,87,98,109,16,8,20,12],hp:16,max_hp:20,mp:8,max_mp:12,gold:4100,appearance:0,budget:4,experience:'9007199254740993'},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[],skill_points:1,pet_roster_revision:1,pets:{},
     quests_snapshot_complete:true,quests,inventory,
     entities:{'5:7':{key:'5:7',kind:5,id:7,resource:210,cell:[cell[0]+2,cell[1]],budget:0}},drops:{},pickup_pending:{},combat:{target:null}},
    npc_capabilities:{210:{open:true,choices:[2,3,4,5]}},npc_session:{dialog:null,pending:null,uncertain:false},
    quest_action:{candidate:null,operation:null}};
   if(action!=='complete'){
    s.npc_session.dialog=h.menu(action==='accept'?6:12);
    s.quest_action.candidate={epoch,npc_key:'5:7',expected_resource:210,revision:action==='accept'?6:12,action,
     expected:{quests:copy(quests),gold:4100,inventory:copy(inventory)}};
   }
   return s;
  },
  async seed(epoch,action='accept'){live.close();live.lastId=h.eventId;await live.sync(h.state(epoch,action),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'production hydration')},
  async event(e){e={...copy(e),epoch:live.epoch,id:++h.eventId};h.events.push({event:e,synthetic:true,path:'LiveConnection.event → world-player → GameplayUI/QuestActionUI'});await live.event(e,live.generation)},
  async emit(operation){await h.event({type:'quest_action',state:{candidate:null,operation}})},
  receipt(body,status='pending',partial=false){const {expected_resource,...b}=copy(body);
   const text=status==='rejected'?'SYNTHETIC 缺少物品：声音的传播':'SYNTHETIC 德比任务回复';
   const dialog={npc:7,items:[{id:0,text,text_encoding_valid:true}],text,text_encoding_valid:true,options:[]};
   return {kind:'quest_action',...b,quest:1,npc:7,status,write_started:true,
    observed:partial?{quest:{quest:1,state:body.action==='accept'?1:2},dialog:null}:
     status==='confirmed'?{quest:{quest:1,state:body.action==='accept'?1:2},dialog}:
     status==='rejected'?{quest:null,dialog}:null};
  },
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 return {normal_index:true,production_ui:true,production_fetch:true,production_event_path:true,
  synthetic:true,actual_game:false,event_source:'synthetic lifecycle; events explicitly injected into LiveConnection.event'};
}"""


class SyntheticAPI:
    """Route fulfillment only: never forwards API to the static server."""
    def __init__(self, report):
        self.report = report
        self.expected = []
        self.pending = []
        self.ids = set()

    def arm(self, path, body=None, response=None, hold=False):
        self.expected.append(dict(path=path, body=body, response=response, hold=hold))

    def handle(self, route):
        request = route.request
        if not self.expected:
            raise ValueError('unarmed synthetic API request: ' + request.url)
        expected = self.expected[0]
        path = urlsplit(request.url).path
        method = 'GET' if expected['path'] == '/api/state' else 'POST'
        if path != expected['path'] or request.method != method:
            raise ValueError('unexpected API path or method')
        body = None if method == 'GET' else request.post_data_json
        if method == 'POST':
            request_id = validate_post(path, body, expected['body'])
            if request_id in self.ids:
                raise ValueError('duplicate POST request id')
            self.ids.add(request_id)
        self.expected.pop(0)
        record = dict(path=path, method=method, body=body, synthetic=True, actual_network=False, settled=False)
        self.report['api_requests'].append(record)
        if expected['hold']:
            self.pending.append((route, record))
        else:
            route.fulfill(status=200, json=expected['response'] or {'status': 'received'})
            record['settled'] = True

    def settle(self, response):
        route, record = self.pending.pop(0)
        route.fulfill(status=200, json=response)
        record['settled'] = True


def scenarios(page, out, report, api):
    def check(expression):
        page.evaluate('()=>__t568.check(' + expression + ',' + json.dumps(expression) + ')')

    def done(name):
        page.evaluate('(name)=>__t568.done(name)', name)

    def open_panel(name):
        if not page.locator('#' + name + '[data-front]').count():
            page.locator('[data-panel-target="' + name + '"]').click()

    def seed(epoch, action='accept'):
        page.evaluate('([e,a])=>__t568.seed(e,a)', [epoch, action])

    def preview(choice):
        open_panel('npc-panel')
        page.locator(f'#npc-options [data-choice="{choice}"]').click()
        assert page.locator('#quest-panel').is_visible()
        assert page.locator('#quest-action-preview').is_visible()
        assert page.locator('#quest-action-confirm').is_enabled()
        check('!npcUI.busy && questActionUI.busy && worldPreview.questActionGate()===""')

    def capture(name):
        open_panel('quest-panel')
        panel = page.locator('#quest-panel')
        panel.scroll_into_view_if_needed()
        assert page.locator('#t568-banner').is_visible()
        panel.screenshot(path=str(out / name))
        report['screenshots'].append(name)

    def send():
        expected = page.evaluate('structuredClone(questActionUI.draft.candidate)')
        api.arm('/api/quests/action', expected, hold=True)
        count = len(report['api_requests'])
        page.locator('#quest-action-confirm').click()
        page.wait_for_function('!!questActionUI.request')
        # Pump routing until the intercepted request arrives, without assuming
        # a fixed rendering/network scheduling delay or sending another request.
        deadline = time.monotonic() + 3
        while len(report['api_requests']) == count and time.monotonic() < deadline:
            page.wait_for_timeout(20)
        assert len(report['api_requests']) == count + 1 and len(api.pending) == 1
        return report['api_requests'][-1]['body']

    def emit(body, status='pending', partial=False):
        page.evaluate('([b,s,p])=>__t568.emit(__t568.receipt(b,s,p))', [body, status, partial])

    seed(568)
    open_panel('quest-panel')
    assert '未领取（以当前任务日志为准）' in page.locator('#quest-action-status').inner_text()
    preview(6)
    assert '声音的传播 × 0' in page.locator('#quest-action-details').inner_text()
    capture('01-normal-quest-preview.png')
    page.screenshot(path=str(out / '01-normal-full-page.png'), full_page=True)
    report['screenshots'].append('01-normal-full-page.png')
    page.locator('#quest-action-cancel').click()
    assert not report['api_requests']
    check('!questActionUI.busy')
    done('normal task toolbar and original NPC6 preview; cancel zero POST')

    # Original selector1 is /npc/open; selectors2..5 are generic menu reads.
    page.evaluate('()=>__t568.event({type:"npc_session",state:{dialog:null,pending:null,uncertain:false}})')
    open_panel('npc-panel')
    page.locator('#npc-list').select_option('5:7')
    base = dict(epoch=568, npc_key='5:7', expected_resource=210)
    api.arm('/api/npc/open', base)
    page.locator('#npc-open').click()
    page.wait_for_function('!npcUI.busy')
    for choice in range(2, 6):
        page.evaluate('(c)=>__t568.event({type:"npc_session",state:{dialog:__t568.menu(c),pending:null,uncertain:false}})', choice)
        api.arm('/api/npc/select', {**base, 'revision': choice, 'choice': choice})
        page.locator(f'#npc-options [data-choice="{choice}"]').click()
        page.wait_for_function('!npcUI.busy')
    assert len(report['api_requests']) == 5
    done('original open1 and choices2..5 keep exact normal NPC transport')

    seed(569)
    preview(6)
    body = send()
    # A second normal DOM click on the disabled button cannot send again.
    page.locator('#quest-action-confirm').evaluate('(b)=>b.click()')
    emit(body)
    api.settle({'status': 'pending'})
    page.wait_for_function('questActionUI.flight===null')
    check('questActionUI.busy && questActionUI.operation.status==="pending"')
    open_panel('role-panel')
    assert page.locator('#growth-power').is_disabled()
    check('inventoryTransferUI.locked() && equipmentUI.gate()!=="" && worldPreview.storageGate()!==""')
    page.locator('#world').click(position={'x': 15, 'y': 15})
    assert '请先结束当前角色或技能操作' in page.locator('#status').inner_text()
    assert len(report['api_requests']) == 6
    page.evaluate('()=>__t568.event({type:"quests_state",complete:true,quests:{"1":1}})')
    emit(body, partial=True)
    check('worldPreview.liveWorld.quests["1"]===1 && questActionUI.operation.status==="pending" && questActionUI.busy')
    text = page.locator('#quest-action-status').inner_text()
    assert '进行中' in text and '已收到任务日志状态' in text and '服务器已确认领取' not in text
    capture('02-log-before-receipt-pending.png')
    emit(body, 'confirmed')
    page.wait_for_function('!questActionUI.busy')
    assert page.locator('#growth-power').is_enabled()
    check('worldPreview.liveWorld.player.gold===4100 && worldPreview.liveWorld.inventory.pocket["0"].count===2')
    assert '服务器已确认领取任务1' in page.locator('#quest-action-status').inner_text()
    capture('03-accept-receipt-confirmed.png')
    done('one exact quest POST; shared pending lock; 42-derived log projects before A7-qualified receipt; release without asset prediction')

    seed(570, 'submit')
    preview(12)
    page.locator('#quest-action-cancel').click()
    assert len(report['api_requests']) == 6
    preview(12)
    body = send()
    emit(body)
    api.settle({'status': 'pending'})
    emit(body, 'rejected')
    page.wait_for_function('!questActionUI.busy')
    text = page.locator('#quest-action-status').inner_text()
    assert '服务器未接受此次提交' in text and '缺少物品：声音的传播' in text and '进行中' in text
    check('worldPreview.liveWorld.quests["1"]===1 && worldPreview.liveWorld.player.gold===4100')
    capture('04-missing-bead-rejection.png')
    done('original NPC12 preview/cancel; missing beads can submit once; rejected reply distinct and shared lock released')

    seed(571)
    preview(6)
    body = send()
    restored = page.evaluate('(b)=>{const s=__t568.state(571);s.quest_action={candidate:null,operation:__t568.receipt(b,"unconfirmed")};return s}', body)
    api.arm('/api/state', response=restored)
    api.settle({'status': 'unconfirmed'})
    page.wait_for_function('questActionUI.operation?.status==="unconfirmed" && worldPreview.live.ready')
    # No injected replacement for refresh/get/post: the production refresh opened
    # one synthetic stream lifecycle and fetched exactly one routed state.
    page.locator('#quest-action-confirm').evaluate('(b)=>b.click()')
    emit(body, 'unconfirmed')
    check('questActionUI.busy && __t568Streams.length===1')
    assert len([r for r in report['api_requests'] if r['method'] == 'GET']) == 1
    assert len([r for r in report['api_requests'] if r['path'] == '/api/quests/action']) == 3
    capture('05-unknown-one-read-no-replay.png')
    done('unknown causes one production refresh GET, holds shared lock and never resends quest')

    # Preserve prior-page evidence before a real document reload (fresh UI objects).
    report['synthetic_results'] = page.evaluate('()=>({checks:__t568.checks,events:__t568.events,streams:__t568Streams,forbidden:__t568Forbidden})')
    page.evaluate('()=>{worldPreview.live.close();sessionStorage.clear()}')
    page.reload(wait_until='networkidle')
    page.wait_for_function('!!window.questActionUI && !!window.worldPreview')
    page.evaluate(SETUP)
    seed(572, 'complete')
    open_panel('quest-panel')
    text = page.locator('#quest-action-status').inner_text()
    assert '已完成（以当前任务日志为准）' in text and '服务器已确认' not in text
    check('questActionUI.operation===null && questActionUI.previousOperation===null && !questActionUI.busy')
    capture('06-reloaded-complete-log-no-receipt.png')
    done('real document reload plus synthetic complete43 snapshot displays completed log without old receipt or replay')
    page.set_viewport_size({'width': 390, 'height': 844})
    seed(573, 'submit')
    preview(12)
    report['narrow_layout'] = page.evaluate('()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
    assert report['narrow_layout']['scrollWidth'] <= 391
    for selector in ('#quest-action-confirm', '#quest-action-cancel'):
        button = page.locator(selector)
        button.scroll_into_view_if_needed()
        box = button.bounding_box()
        assert button.is_visible() and button.is_enabled() and box
        assert box['x'] >= 0 and box['x'] + box['width'] <= 391
    capture('07-narrow-submit-preview.png')
    page.locator('#quest-action-cancel').click()
    done('390px normal task panel retains readable preview and enabled confirm/cancel without overflow')
    final = page.evaluate('()=>({checks:__t568.checks,events:__t568.events,streams:__t568Streams,forbidden:__t568Forbidden})')
    report['synthetic_results_after_reload'] = final
    assert len(report['synthetic_results']['checks']) + len(final['checks']) == 7
    assert not api.expected and not api.pending
    assert all(r['settled'] for r in report['api_requests'])
    assert not report['synthetic_results']['forbidden'] and not final['forbidden']
    assert len(report['api_requests']) == 9  # 5 reads via NPC POST, 3 quest POST, 1 state GET.
    page.evaluate('()=>worldPreview.live.close()')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, help='Reviewed production web Git commit')
    parser.add_argument('--output', required=True, help='Fresh var/t568-quest-browser-* directory')
    args = parser.parse_args(argv)
    try:
        out = fresh_output(args.output)
    except ValueError as error:
        parser.error(str(error))
    web = Path(os.environ.get('LRMM_WEB_ROOT', str(ROOT / 'web'))).resolve()
    if not (web / 'index.html').is_file():
        parser.error('LRMM_WEB_ROOT must contain populated normal production web/index.html')
    out.mkdir(parents=True)
    (out / 'test-source.py').write_bytes(Path(__file__).read_bytes())
    report = dict(status='running', synthetic=True, actual_game=False, actual_game_server=False, actual_browser=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), web_root=str(web), screenshots=[], errors=[],
                  console=[], static_requests=[], api_requests=[], blocked_requests=[], static_response_sha256={},
                  source_sha256={str(Path(__file__).resolve()): sha(Path(__file__))}, cleanup={},
                  boundaries=['All NPC/state/quest/receipt data and stream lifecycle are synthetic; no game packets or persistence proof.',
                              'Normal full production index, native LiveConnection.get/post and production event path; not actual SSE wire packets.',
                              'Only root runs Chrome; randomized loopback static server never serves /api; browser API routes never forward.',
                              'Browser guards are not an OS-wide network audit. Screenshots include a synthetic banner.'])
    started = time.monotonic()
    server = thread = browser = pw = page = None
    origin = ''
    api = SyntheticAPI(report)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(web), **kw)

        def log_message(self, *args):
            pass

        def do_GET(self):
            target = static_path(web, origin, 'GET', origin + self.path)
            if target is None:
                report['blocked_requests'].append({'layer': 'server', 'path': self.path})
                self.send_error(403)
                return
            report['source_sha256'].setdefault(str(target), sha(target))
            super().do_GET()

        def do_POST(self):
            report['blocked_requests'].append({'layer': 'server', 'method': self.command})
            self.send_error(403)

        do_HEAD = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_CONNECT = do_POST

    try:
        commit = subprocess.check_output(['git', 'rev-parse', args.baseline + '^{commit}'], cwd=ROOT, text=True).strip()
        paths = subprocess.check_output(['git', 'ls-files', 'web'], cwd=ROOT, text=True).splitlines()
        report['tracked_web_sha256'] = {}
        for relative in paths:
            target = web / Path(relative).relative_to('web')
            baseline = subprocess.check_output(['git', 'show', commit + ':' + relative], cwd=ROOT)
            digest = hashlib.sha256(baseline).hexdigest()
            assert target.is_file() and sha(target) == digest, 'production source differs: ' + relative
            report['tracked_web_sha256'][relative] = digest
            report['source_sha256'][str(target)] = digest
        report['production_baseline'] = commit
        # The current page loads over 130 scripts in a burst. Match the other
        # offline Chrome harnesses so the listener does not reset queued GETs.
        class StaticServer(http.server.ThreadingHTTPServer):
            request_queue_size = 128
            daemon_threads = True
        server = StaticServer(('127.0.0.1', 0), Handler)
        assert server.server_port != 18800
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        browser = pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True,
                                    args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
        report.update(actual_browser=True, browser_version=browser.version)
        context = browser.new_context(viewport={'width': 1440, 'height': 1000}, service_workers='block')

        def route(r):
            try:
                parsed = urlsplit(r.request.url)
                if time.monotonic() - started >= MAX_SECONDS or len(report['static_requests']) + len(report['api_requests']) >= MAX_REQUESTS:
                    raise ValueError('finite run limit')
                if parsed.scheme != 'http' or parsed.netloc != urlsplit(origin).netloc or parsed.query or parsed.fragment:
                    raise ValueError('nonlocal or decorated URL')
                if parsed.path.startswith('/api'):
                    api.handle(r)
                    return
                target = static_path(web, origin, r.request.method, r.request.url)
                if target is None:
                    raise ValueError('non-static request')
                report['static_requests'].append(parsed.path)
                r.continue_()
            except Exception as error:
                report['blocked_requests'].append(dict(layer='browser', url=r.request.url, method=r.request.method, reason=str(error)))
                r.abort()

        context.route('**/*', route)

        def ws(r):
            report['blocked_requests'].append({'layer': 'websocket'})
            r.close()

        context.route_web_socket('**/*', ws)
        context.add_init_script(GUARD)
        page = context.new_page()
        page.set_default_timeout(10000)
        page.on('pageerror', lambda error: report['errors'].append(str(error)))
        page.on('console', lambda message: report['console'].append({'type': message.type, 'text': message.text}))

        def response(res):
            target = static_path(web, origin, res.request.method, res.url)
            if target is not None and res.status == 200:
                digest = hashlib.sha256(res.body()).hexdigest()
                report['static_response_sha256'][urlsplit(res.url).path] = digest
                if digest != report['source_sha256'].get(str(target)):
                    report['errors'].append('served bytes changed: ' + str(target))

        page.on('response', response)
        page.goto(origin + '/', wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.questActionUI')
        report['setup'] = page.evaluate(SETUP)
        scenarios(page, out, report, api)
        assert not report['errors'] and not report['blocked_requests'], report['errors'] + report['blocked_requests']
        assert not [r for r in report['console'] if r['type'] == 'error'], report['console']
        assert time.monotonic() - started < MAX_SECONDS
        report['status'] = 'passed'
    except Exception as error:
        report.update(status='failed', failure_type=type(error).__name__, failure=str(error), traceback=traceback.format_exc())
        if page:
            try:
                page.screenshot(path=str(out / 'failure.png'))
                report['screenshots'].append('failure.png')
                report['failure_state'] = page.evaluate('()=>window.__t568?({checks:__t568.checks,events:__t568.events,forbidden:__t568Forbidden}):null')
            except Exception:
                pass
    finally:
        if browser:
            try:
                browser.close()
                report['cleanup']['browser_closed'] = not browser.is_connected()
            except Exception:
                report['cleanup']['browser_closed'] = False
        if pw:
            try:
                pw.stop()
            except Exception:
                report['status'] = 'failed'
        if server:
            if thread:
                server.shutdown()
            server.server_close()
            if thread:
                thread.join(timeout=5)
            report['cleanup']['server_closed'] = thread is None or not thread.is_alive()
        report['source_hashes_stable'] = all(Path(p).is_file() and sha(Path(p)) == digest for p, digest in report['source_sha256'].items())
        if not report['source_hashes_stable'] or not all(report['cleanup'].values()):
            report['status'] = 'failed'
        report['screenshot_sha256'] = {name: sha(out / name) for name in report['screenshots']}
        report['elapsed_seconds'] = round(time.monotonic() - started, 3)
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: report.get(k) for k in ('status', 'failure', 'source_hashes_stable', 'cleanup', 'elapsed_seconds')}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
