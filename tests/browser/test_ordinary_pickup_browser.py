"""T576 finite Chrome/normal-page ordinary pickup wiring check; ALL game data is synthetic.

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
API_KEYS = {'/api/pickup': {'epoch', 'request_id', 'expected'}, '/api/move': {'epoch', 'actors'}}
MAX_API_REQUESTS = 10

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fresh_output(value):
    out = (ROOT / value).resolve()
    if out.parent != ROOT / 'var' or not out.name.startswith('t576-ordinary-pickup-browser-') or out.exists():
        raise ValueError('output must be fresh var/t576-ordinary-pickup-browser-*')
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
    if path not in API_KEYS or not isinstance(body, dict) or set(body) != API_KEYS[path]:
        raise ValueError('unexpected synthetic API shape')
    request_id = body.get('request_id')
    if path == '/api/pickup' and (not isinstance(request_id, str) or not re.fullmatch(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', request_id)):
        raise ValueError('expected native UUID')
    actual = {k: v for k, v in body.items() if k != 'request_id'}
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError('synthetic intention differs from armed expectation')
    return request_id


def screenshot_path(out, report, name):
    if Path(name).name != name or not name.endswith('.png') or name in report['screenshots'] or (out / name).exists():
        raise ValueError('screenshot must have a unique fresh filename')
    return out / name


def history_envelope(operation, original_epoch):
    return dict(original_epoch=original_epoch, prior_session=True, operation=operation)


def route_target(web, origin, method, url, elapsed, request_count):
    if elapsed >= MAX_SECONDS or request_count >= MAX_REQUESTS:
        raise ValueError('finite run limit')
    parsed = urlsplit(url)
    if parsed.scheme != 'http' or parsed.netloc != urlsplit(origin).netloc or parsed.query or parsed.fragment:
        raise ValueError('nonlocal or decorated URL')
    if parsed.path.startswith('/api'):
        return None
    target = static_path(web, origin, method, url)
    if target is None:
        raise ValueError('non-static request')
    return target

GUARD = r"""(()=>{
 window.__t576Forbidden=[];window.__t576Streams=[];
 const deny=kind=>{__t576Forbidden.push(kind);throw Error('T576 forbidden '+kind)};
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
 // Synthetic stream lifecycle only. Events use production LiveConnection.event.
 window.EventSource=class{constructor(path){
  if(path!=='/api/events')deny('unexpected EventSource');
  __t576Streams.push({path,synthetic:true});
  queueMicrotask(()=>{if(!this.closed)this.onopen?.()});
 }close(){this.closed=true}};
})()"""

SETUP = r"""()=>{
 const live=worldPreview.live,ui=gameplay,copy=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T576 '+label)};
 check(live instanceof LiveConnection&&ui instanceof GameplayUI,'production instances');
 check(live.get===LiveConnection.prototype.get&&live.post===LiveConnection.prototype.post,'native production fetch');
 const banner=document.createElement('p');banner.id='t576-banner';
 banner.style='background:#8b1616;color:white;padding:10px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成位置、掉落与收据 · NO ACTUAL GAME';
 document.getElementById('battle-panel').prepend(banner);
 const h=window.__t576={live,ui,check,events:[],checks:[],eventId:0,
  item(){return {slot:0,item:354,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}},
  layout(){
   const start=[...worldPreview.data.spawn],nav=worldPreview.nav,p={x:start[0],y:start[1]};
   for(const [dx,dy] of [[2,0],[-2,0],[0,2],[0,-2],[2,2],[-2,-2]]){
    const q={x:p.x+dx,y:p.y+dy},a=nav.find(p,q),b=nav.findNative(p,q);
    if(a.status!=='ok'||b.status!=='ok'||a.path.length!==3||b.path.length!==3)continue;
    const next=[[1,0],[-1,0],[0,1],[0,-1]].map(([x,y])=>({x:q.x+x,y:q.y+y})).find(r=>nav.walkable(r)&&nav.findNative(q,r).status==='ok');
    if(next)return {start,drop:[q.x,q.y],next:[next.x,next.y]};
   }
   throw Error('no bounded synthetic approach fixture on current production map');
  },
  state(epoch=576,far=false){
   const d=worldPreview.data,map=d.map,layout=h.layout(),cell=layout.start;
   check(map==='057','production map057');
   return {epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now(),position_valid:true}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,
     profile:MapCollision.PROFILE,map_sha256:d.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,
     flags_b64:d.flags_b64,metadata_b64:d.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},
     clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},
     player:{entity_id:9,name:'SYNTHETIC T576',type:0,color:8569,level:7,free_points:2,
      stats:[999,21,32,43,54,65,76,87,98,109,16,8,20,12],hp:16,max_hp:20,mp:8,max_mp:12,gold:4100,appearance:0,budget:4,experience:'9007199254740993'},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[],skill_points:1,pet_roster_revision:1,pets:{},
     quests_snapshot_complete:true,quests:{1:1},inventory:{pocket:{},equipment:{}},
     entities:{},drops:{4:{id:4,kind:0,item:354,count:1,cell:far?layout.drop:cell,generation:3}},
     pickup_pending:{},inventory_operation:null,combat:{target:null}},
    npc_capabilities:{},npc_session:{dialog:null,pending:null,uncertain:false},quest_action:{candidate:null,operation:null}};
  },
  async seed(epoch,far=false){live.close();live.lastId=h.eventId;await live.sync(h.state(epoch,far),live.generation);check(ui.world===worldPreview.liveWorld,'production hydration')},
  async event(e){e={...copy(e),epoch:live.epoch,id:++h.eventId};h.events.push({event:e,synthetic:true,path:'LiveConnection.event → world-player → GameplayUI'});await live.event(e,live.generation)},
  async motion(cell,target,revision){await h.event({type:'update',slot:0,generation:0,motion_revision:revision,cell,target,budget:4,deadline:live.serverNow(),received_ms:live.bridgeNow(),delay_ms:0,position_valid:true})},
  receipt(body,status='pending'){return {kind:'pickup_item',request_id:body.request_id,epoch:body.epoch,drop:copy(body.expected),status}},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 return {normal_index:true,production_ui:true,production_fetch:true,production_event_path:true,synthetic:true,actual_game:false,
  event_source:'synthetic lifecycle and injected LiveConnection.event; not SSE wire or game packets'};
}"""


class SyntheticAPI:
    """Exact finite synthetic intentions; no API request can be forwarded."""
    def __init__(self, report):
        self.report, self.expected, self.pending, self.ids = report, [], [], set()

    def arm(self, path, body=None, response=None, hold=False):
        if path not in (*API_KEYS, '/api/state'):
            raise ValueError('API path is outside finite fixture')
        self.expected.append(dict(path=path, body=body, response=response, hold=hold))

    def handle(self, route):
        request = route.request
        if len(self.report['api_requests']) >= MAX_API_REQUESTS:
            raise ValueError('synthetic API request budget exhausted')
        if not self.expected:
            raise ValueError('unarmed synthetic API request: ' + request.url)
        expected = self.expected[0]
        parsed = urlsplit(request.url)
        if parsed.query or parsed.fragment:
            raise ValueError('decorated API request')
        path = parsed.path
        method = 'GET' if expected['path'] == '/api/state' else 'POST'
        if path != expected['path'] or request.method != method:
            raise ValueError('unexpected API path or method')
        body = None if method == 'GET' else request.post_data_json
        if method == 'POST':
            request_id = validate_post(path, body, expected['body'])
            if request_id is not None:
                if request_id in self.ids:
                    raise ValueError('duplicate pickup request id')
                self.ids.add(request_id)
        self.expected.pop(0)
        record = dict(path=path, method=method, body=body, synthetic=True, actual_network=False, settled=False)
        self.report['api_requests'].append(record)
        if expected['hold']:
            self.pending.append((route, record))
        else:
            route.fulfill(status=200, json=expected['response'] or {'status': 'received'})
            record['settled'] = True

    def settle(self, response, status=200):
        route, record = self.pending.pop(0)
        route.fulfill(status=status, json=response)
        record['settled'] = True
        record['response_status'] = status
        record['response'] = response


def scenarios(page, out, report, api):
    def check(expression):
        page.evaluate('()=>__t576.check(' + expression + ',' + json.dumps(expression) + ')')

    def done(name):
        page.evaluate('(name)=>__t576.done(name)', name)

    def seed(epoch, far=False):
        page.evaluate('([e,f])=>__t576.seed(e,f)', [epoch, far])

    def select():
        page.locator('#drop-list').select_option('4')
        assert page.locator('#drop-pickup').is_enabled()

    def capture(name, full=False):
        panel = page.locator('#battle-panel')
        panel.scroll_into_view_if_needed()
        assert page.locator('#t576-banner').is_visible()
        target = screenshot_path(out, report, name)
        if full:
            page.screenshot(path=str(target), full_page=True)
        else:
            panel.screenshot(path=str(target))
        report['screenshots'].append(name)

    def wait_requests(count):
        deadline = time.monotonic() + 8
        while len(report['api_requests']) < count and time.monotonic() < deadline:
            page.wait_for_timeout(20)
        assert len(report['api_requests']) == count

    def arm_pickup():
        expected = page.evaluate('({epoch:worldPreview.live.epoch,expected:structuredClone(gameplay.selectedDropSnapshot)})')
        api.arm('/api/pickup', expected, hold=True)

    def send():
        select()
        arm_pickup()
        count = len(report['api_requests'])
        page.locator('#drop-pickup').click()
        wait_requests(count + 1)
        return report['api_requests'][-1]['body']

    def receipt(body, status='pending'):
        return page.evaluate('([b,s])=>__t576.receipt(b,s)', [body, status])

    def event(value):
        page.evaluate('(e)=>__t576.event(e)', value)

    def assert_no_confirmation():
        check('gameplay.world.inventory_operation.status==="pending"')
        assert '已确认取得' not in page.locator('#battle-status').inner_text()

    seed(576)
    select()
    capture('01-selected-zero-post.png')
    page.locator('#drop-cancel').click()
    check('!gameplay.selectedDrop && !gameplay.busy')
    assert not report['api_requests']
    done('normal list select and cancel emit zero POST')

    for index, order in enumerate(('85-first', '87-first')):
        epoch = 577 + index
        seed(epoch, far=index == 0)
        select()
        if index == 0:
            layout = page.evaluate('()=>__t576.layout()')
            report['synthetic_approach'] = {'layout': layout, 'before': page.evaluate('structuredClone(worldPreview.sim.player.cell)')}
            for target in (layout['drop'], layout['next']):
                api.arm('/api/move', {'epoch': epoch, 'actors': [{'slot': 0, 'generation': 0, 'target': target}]})
            arm_pickup()
            before = len(report['api_requests'])
            page.locator('#drop-pickup').click()
            wait_requests(before + 1)
            page.evaluate('([c,t])=>__t576.motion(c,t,1)', [layout['start'], layout['drop']])
            page.wait_for_function('worldPreview.sim.player.route.length>0')
            assert not any(r['path'] == '/api/pickup' for r in report['api_requests'])
            capture('02-approaching-before-pickup.png', full=True)
            wait_requests(before + 2)
            page.evaluate('([c,t])=>__t576.motion(c,t,2)', [layout['drop'], layout['next']])
            wait_requests(before + 3)
            body = report['api_requests'][-1]['body']
            report['synthetic_approach']['after'] = page.evaluate('structuredClone(worldPreview.sim.player.cell)')
            assert report['synthetic_approach']['after'] != report['synthetic_approach']['before']
            check('gameplay.corePositionReady(gameplay.world.drops[4])')
        else:
            arm_pickup()
            before = len(report['api_requests'])
            page.locator('#drop-pickup').click()
            wait_requests(before + 1)
            body = report['api_requests'][-1]['body']
        api.settle(receipt(body))
        page.wait_for_function('!gameplay.busy')
        count = len(report['api_requests'])
        # Native disabled button activation cannot send a second economic request.
        page.locator('#drop-pickup').evaluate('(b)=>b.click()')
        assert len(report['api_requests']) == count
        delta = {'type': 'inventory_delta', 'slot': 0, 'item': page.evaluate('()=>__t576.item()')}
        broadcast = {'type': 'pickup', 'drop_id': 4, 'actor_kind': 3, 'actor_id': 9}
        pair = (delta, broadcast) if order == '85-first' else (broadcast, delta)
        event(pair[0])
        assert_no_confirmation()
        capture(f'03-{order}-partial.png')
        event(pair[1])
        assert_no_confirmation()
        check('gameplay.world.inventory.pocket[0].item===354 && !gameplay.world.drops[4]')
        event({'type': 'inventory_operation', 'operation': receipt(body, 'confirmed')})
        assert '已确认取得物品' in page.locator('#battle-status').inner_text()
        capture(f'04-{order}-confirmed.png')
        done(order + ': packet hints never ACK; only inventory_operation confirmed')
        if order == '87-first':
            late = dict(receipt(body, 'confirmed'), recovery_required=True, reason='rejection_after_evidence')
            event({'type': 'inventory_operation', 'operation': late})
            for selector in ('#battle-status', '#inventory-status'):
                assert '后续矛盾消息' in page.locator(selector).inner_text()
            check('gameplay.world.inventory_operation.status==="confirmed" && gameplay.world.inventory_operation.recovery_required===true')
            assert len(report['api_requests']) == count
            capture('04b-confirmed-late-contradiction.png')
            done('late contradiction preserves confirmed receipt and visibly requires recovery without resend')

    seed(579)
    select()
    before = len(report['api_requests'])
    replacement = page.evaluate('({...structuredClone(gameplay.world.drops[4]),generation:4})')
    event({'type': 'drop', 'drop': replacement})
    page.locator('#drop-pickup').click()
    page.wait_for_function('!gameplay.busy')
    assert '地面物品已变化' in page.locator('#battle-status').inner_text()
    assert len(report['api_requests']) == before
    capture('05-generation-replaced-zero-pickup.png')
    done('same slot/item/count replacement generation cancels with zero pickup')

    seed(580)
    body = send()
    api.settle(receipt(body, 'rejected'))
    page.wait_for_function('!gameplay.busy')
    assert '服务器拒绝普通拾取，未取得物品' in page.locator('#battle-status').inner_text()
    check('Object.keys(gameplay.world.inventory.pocket).length===0')
    capture('06-explicit-rejected.png')
    done('explicit rejected receipt is visible without predicted inventory')

    seed(581)
    body = send()
    operation = receipt(body, 'unconfirmed')
    recovery = page.evaluate('()=>__t576.state(581)')
    recovery['world']['inventory_operation'] = operation
    api.arm('/api/state', response=recovery)
    # An invalid JSON body is an unknown HTTP outcome, not an explicit refusal.
    route, record = api.pending.pop(0)
    route.fulfill(status=200, content_type='application/json', body='{')
    record.update(settled=True, response='SYNTHETIC malformed JSON unknown outcome')
    wait_requests(7)  # 2 moves + 4 pickup POSTs + exactly 1 recovery GET.
    page.wait_for_function('worldPreview.live.ready && gameplay.world?.inventory_operation?.status==="unconfirmed"')
    assert len([r for r in report['api_requests'] if r['path'] == '/api/state']) == 1
    assert page.locator('#drop-pickup').is_disabled()
    assert '确认不完整' in page.locator('#battle-status').inner_text()
    capture('07-unknown-one-get-no-resend.png')
    done('unknown HTTP result calls native refresh and exactly one GET without resend')
    report['synthetic_results'] = page.evaluate('()=>({checks:__t576.checks,events:__t576.events,streams:__t576Streams,forbidden:__t576Forbidden})')

    page.evaluate('()=>{window.__t576DocumentSentinel=true;worldPreview.live.close()}')
    page.reload(wait_until='networkidle')
    page.wait_for_function('!!window.worldPreview && !!window.gameplay')
    assert page.evaluate('window.__t576DocumentSentinel===undefined')
    page.evaluate(SETUP)
    restored = page.evaluate('()=>__t576.state(582)')
    restored['world']['inventory_previous'] = history_envelope(operation, 581)
    restored['world']['inventory']['pocket']['0'] = page.evaluate('()=>__t576.item()')
    restored['world']['drops'] = {}
    report['reload_history_envelope'] = restored['world']['inventory_previous']
    page.evaluate('async s=>{const l=worldPreview.live;l.close();await l.sync(s,l.generation)}', restored)
    check('gameplay.world.inventory_operation===null')
    assert '上次普通拾取记录：确认不完整，仅供核对；新快照不会补记旧请求成功' in page.locator('#battle-status').inner_text()
    assert len(report['api_requests']) == 7
    capture('08-reload-prior-session-history.png')
    done('real document reload plus production history envelope never upgrades prior result')

    restored['world']['inventory_previous'] = history_envelope(late, 578)
    page.evaluate('async s=>{const l=worldPreview.live;l.close();await l.sync(s,l.generation)}', restored)
    for selector in ('#battle-status', '#inventory-status'):
        text = page.locator(selector).inner_text()
        assert '已确认' in text and '后续消息与原结果矛盾' in text and '新快照不会补记旧请求成功' in text
    assert len(report['api_requests']) == 7
    capture('08b-confirmed-history-recovery-required.png')
    done('history preserves original confirmed result and later contradiction warning without resend')

    page.set_viewport_size({'width': 390, 'height': 844})
    seed(583)
    select()
    for name in ('drop-list', 'drop-pickup', 'drop-cancel'):
        node = page.locator('#' + name)
        node.scroll_into_view_if_needed()
        assert node.is_visible() and node.is_enabled()
        box = node.bounding_box()
        assert box and box['x'] >= 0 and box['x'] + box['width'] <= 391
    check('document.documentElement.scrollWidth<=innerWidth+1')
    capture('09-mobile-390.png')
    page.locator('#drop-cancel').click()
    assert len(report['api_requests']) == 7
    done('390px list and pickup/cancel reachable; cancel sends zero POST')
    final = page.evaluate('()=>({checks:__t576.checks,events:__t576.events,streams:__t576Streams,forbidden:__t576Forbidden})')
    report['synthetic_results_after_reload'] = final
    assert len(report['synthetic_results']['checks']) + len(final['checks']) == 10
    assert not api.expected and not api.pending
    assert all(r['settled'] for r in report['api_requests'])
    assert not report['synthetic_results']['forbidden'] and not final['forbidden']
    page.evaluate('()=>worldPreview.live.close()')

def preflight(web, baseline_ref, report):
    """Read-only source check before any socket/browser creation."""
    commit = subprocess.check_output(['git', 'rev-parse', baseline_ref + '^{commit}'], cwd=ROOT, text=True).strip()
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, help='Reviewed production web Git commit')
    parser.add_argument('--output', required=True, help='Fresh var/t576-ordinary-pickup-browser-* directory')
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
                  boundaries=['All movement/drop/inventory/receipt data and stream lifecycle are synthetic; no game packets or persistence proof.',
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
        preflight(web, args.baseline, report)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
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
                target = route_target(web, origin, r.request.method, r.request.url, time.monotonic() - started,
                                      len(report['static_requests']) + len(report['api_requests']))
                if target is None:
                    api.handle(r)
                    return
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
        page.on('requestfailed', lambda request: report.setdefault('failed_requests', []).append({'url': request.url, 'method': request.method, 'failure': request.failure}))
        page.on('pageerror', lambda error: report['errors'].append(str(error)))
        page.on('console', lambda message: report['console'].append({'type': message.type, 'text': message.text, 'location': message.location}))

        def response(res):
            target = static_path(web, origin, res.request.method, res.url)
            if target is not None and res.status == 200:
                digest = hashlib.sha256(res.body()).hexdigest()
                report['static_response_sha256'][urlsplit(res.url).path] = digest
                if digest != report['source_sha256'].get(str(target)):
                    report['errors'].append('served bytes changed: ' + str(target))

        page.on('response', response)
        page.goto(origin + '/', wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay')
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
                page.screenshot(path=str(screenshot_path(out, report, 'failure.png')))
                report['screenshots'].append('failure.png')
                report['failure_state'] = page.evaluate('()=>window.__t576?({checks:__t576.checks,events:__t576.events,forbidden:__t576Forbidden}):null')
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
