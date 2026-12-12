"""T526 actual Chrome, normal warehouse UI, synthetic authority only.

Run after integration and generated web assets are available in this checkout.
--help/--check-fixtures never import Playwright, launch Chrome, or bind sockets.
No gateway, account, game packet, SQL, SSH, or shared cache access is used.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
import traceback
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
EPOCH = 526
SOURCES = ('web/index.html', 'web/storage-ui.js', 'web/live-connection.js',
           'web/world-player.js', 'web/play-shell.js', 'web/gameplay-ui.js',
           'tests/browser/test_storage_pet_offline.py', 'tests/browser/experience_controls.py', 'web/native-windows.css')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def pet(storage, slot, resource=278, generation=7):
    """Explicit synthetic record generator; never rewrites a production record."""
    raw = bytearray(120)
    raw[:2] = bytes((storage, slot))
    raw[2:4] = resource.to_bytes(2, 'little')
    raw[4:17] = b'SYNTHETIC PET'
    raw[29] = raw[30] = 1
    raw[35:37] = (1).to_bytes(2, 'little')
    raw[91], raw[92], raw[96] = 7, 13, 17
    row = dict(storage=storage, slot=slot, resource=resource, name='SYNTHETIC PET',
               name_hex=b'SYNTHETIC PET'.hex(), name_text_valid=True,
               level=1, sex=1, variant=1, record91=7, stats=[0]*14, budget=0,
               equipment_slots=0, equipment_items=[0]*3, equipment_durations=[0]*3,
               record_hex=raw.hex(), raw_hash=digest(raw), synergy=0)
    if storage == 1:
        row.update(generation=generation, projection_revision=0,
                   origin=dict(storage=storage, slot=slot, record_hex=raw.hex(), raw_hash=digest(raw)))
    return row


def fixture():
    pocket = {f'1:{slot}': pet(1, slot, 208 if slot < 5 else 278) for slot in range(6)}
    detail = pet(2, 0)
    summary = {key: detail[key] for key in ('slot', 'resource', 'name', 'name_hex', 'level', 'sex', 'variant')}
    summary.update(raw52=7, raw53=19, raw54=234)
    flow = dict(session_id='synthetic-warehouse-526', generation=1, npc_key='5:7',
                resource=84, closed=False, pending=None, uncertain=False,
                state=dict(epoch=EPOCH, complete=True, revision=2,
                           catalog=dict(unowned=0, item_capacity=60, pet_capacity=60,
                                        stored_gold=100, items={}, pets={}),
                           item_details={}, pet_details={}))
    return dict(pocket=pocket, detail=detail, summary=summary, flow=flow)


def check_fixtures():
    f = fixture()
    require(list(f['pocket']) == [f'1:{i}' for i in range(6)], 'first free pocket slot after deposit must be 5')
    source, stored = bytes.fromhex(f['pocket']['1:5']['record_hex']), bytes.fromhex(f['detail']['record_hex'])
    require(len(source) == len(stored) == 120 and source[:2] == b'\x01\x05' and stored[:2] == b'\x02\x00', 'independent synthetic container addresses')
    require(source[2:] == stored[2:] and source[30] == 1 and source[92:100] == bytes.fromhex('0d00000011000000'), 'opaque bytes / variant1')
    require(f['summary']['raw53'] == 19 and f['summary']['raw54'] == 234, 'independent summary fields')


GUARD = """(()=>{
 window.__t526Forbidden=[];
 const deny=kind=>{__t526Forbidden.push(kind);throw Error('T526 forbidden '+kind)};
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""

SETUP = """async fixture=>{
 const live=worldPreview.live,copy=structuredClone;
 const banner=document.createElement('p');banner.id='t526-banner';
 banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='T526 OFFLINE / SYNTHETIC AUTHORITY · 无真实游戏服务器';
 document.getElementById('storage-panel').prepend(banner);
 const h=window.__t526={fixture,events:[],snapshots:[],eventId:0,
  state(epoch=526){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;
   if(map!=='057')throw Error('T526 requires normal map 057');
   return {epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},
     clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},
     player:{entity_id:9,name:'SYNTHETIC T526',type:0,color:8569,level:7,free_points:0,stats:[999,21,32,43,54,65,76,87,98,109,16,8,20,12],hp:16,max_hp:20,mp:8,max_mp:12,gold:9000,appearance:0,budget:4,experience:'0'},
     pets_snapshot_complete:true,skills_snapshot_complete:true,quests_snapshot_complete:true,
     skills:[],skill_points:1,quests:{},pet_roster_revision:1,pets:copy(fixture.pocket),
     inventory:{pocket:{},equipment:{}},entities:{'5:7':{key:'5:7',kind:5,id:7,resource:84,cell,budget:0}},drops:{},pickup_pending:{},combat:{target:null}},
    storage_capabilities:{84:{open:true,map:'057',item_ids:[5904],gold:true,max_gold:4200000000,pet_transfer:true,pet_ids:[208,278,327,341]}},
    storage_session:{closed:true},storage_pet_operation:null,storage_pet_operations:[]};
  },
  async snapshot(state){h.snapshots.push({synthetic:true,state:copy(state)});await live.sync(copy(state),live.generation)},
  async event(event){event={...copy(event),id:++h.eventId,epoch:event.epoch??live.epoch};h.events.push({synthetic:true,event:copy(event)});await live.event(event,live.generation)},
  async owner(pets){await h.event({type:'owner_pets',revision:live.ownerRevision+1,pets:copy(pets),actors_added:[],actors_removed:[],pending_cancelled_slots:[]})}
 };
 await h.snapshot(h.state());
 if(storageUI.world!==worldPreview.liveWorld||gameplay.world!==worldPreview.liveWorld)throw Error('normal shared hydration required');
 return {production_page:true,production_live_connection:true,production_dispatcher:true,shared_gate_unmodified:true,synthetic:true};
}"""


def receipt(body, status='pending', **extra):
    return dict(kind='storage_pet', epoch=body['epoch'], request_id=body['request_id'],
                session_id=body['session_id'], generation=body['generation'], revision=body['revision'],
                npc_key='5:7', npc_resource=84, direction=body['direction'], source_slot=body['source_slot'],
                target_slot=0 if body['direction'] == 'deposit' else 5,
                expected_source_record_hex=body['expected_source']['record_hex'], status=status,
                source_observed=status == 'confirmed', destination_observed=status == 'confirmed',
                raw_result=None) | extra


def scenarios(page, out, report):
    f = fixture()
    flow, pets = deepcopy(f['flow']), deepcopy(f['pocket'])
    requests = report['posts']

    def check(expression):
        require(page.evaluate('()=>(' + expression + ')'), expression)

    def event(value):
        page.evaluate('(event)=>__t526.event(event)', value)

    def session():
        event(dict(type='storage_session', state=flow))

    def operation(value):
        event(dict(type='storage_pet_operation', operation=value))

    def capture(name):
        page.locator('#storage-panel').scroll_into_view_if_needed()
        page.locator('#storage-panel').screenshot(path=str(out/name))
        report['screenshots'].append(name)

    def click_post(selector, path):
        before = len(requests)
        with page.expect_response(lambda r: urlsplit(r.url).path == path and r.request.method == 'POST'):
            page.locator(selector).click()
        require(len(requests) == before+1 and requests[-1]['path'] == path, 'exactly one expected POST')
        return requests[-1]['body']

    def button(action, slot):
        return f'#storage-pets [data-action="pet-{action}"][data-slot="{slot}"]'

    def preview(direction, slot):
        page.locator(button(direction, slot)).click()
        require(page.locator('#storage-confirmation').is_visible(), 'visible preview')
        require(page.locator('#storage-quantity').is_hidden() and page.locator('#storage-gold-amount').is_hidden(), 'pet has no quantity/gold input')

    def submit(direction, slot):
        preview(direction, slot)
        body = click_post('#storage-confirm', '/api/storage/pet')
        require(set(body) == {'epoch','request_id','session_id','generation','revision','direction','source_slot','expected_source'}, 'strict pet request keys')
        require({k: body[k] for k in ('epoch','session_id','generation','revision','direction','source_slot')} == dict(epoch=EPOCH,session_id=flow['session_id'],generation=flow['generation'],revision=flow['state']['revision'],direction=direction,source_slot=slot), 'exact current request metadata')
        source = pets[f'1:{slot}'] if direction == 'deposit' else flow['state']['pet_details'][str(slot)]
        keys = ('record_hex','generation','projection_revision') if direction == 'deposit' else ('record_hex','raw_hash')
        require(body['expected_source'] == {k:source[k] for k in keys}, 'expected_source from exact current owner/detail')
        return body

    from experience_controls import front
    front(page,'storage-panel')
    page.locator('#storage-list').select_option('5:7')
    opened = click_post('#storage-open', '/api/storage/open')
    require(set(opened) == {'epoch','request_id','npc_key','expected_resource'} and opened['epoch'] == EPOCH and opened['npc_key'] == '5:7' and opened['expected_resource'] == 84, 'exact normal open request')
    require(page.locator('#storage-open').is_disabled(), 'pending open stays locked')
    session()
    before = len(requests)
    def pair(first, second):
        a,b=[page.locator('#'+i).bounding_box() for i in (first,second)]
        require(a and b and a['x']+a['width']<=b['x'] and abs(a['y']-b['y'])<=1, 'visible aligned columns')
    pair('storage-deposit','storage-items')
    page.locator('#storage-tab-pets').click()
    pair('storage-pet-deposit','storage-pet-stored')
    require(page.locator('#storage-items').is_hidden() and page.locator('#storage-deposit').is_hidden(),'item columns hidden together')
    preview('deposit', 5)
    capture('01-variant1-preview.png')
    page.locator('#storage-cancel').click()
    require(len(requests) == before, 'tab/preview/cancel zero POST')
    check('storageUI.world.pets["1:5"].variant===1 && !storageUI.busy')
    report['checks'].append('Normal panel/select/open/tab; variant1 level1 without revival; whole-pet preview/cancel zero POST')

    deposit = submit('deposit', 5)
    operation(receipt(deposit))
    report['synthetic_wire_examples'].append(dict(kind='F80701',outer_slot=0,inner_storage=1,inner_slot=5,record_hex=pets['1:5']['record_hex']))
    flow['state'].update(complete=False, revision=3, pet_details={})
    session()
    operation(receipt(deposit, destination_observed=True))
    check('storageUI.busy && storageUI.operation.status==="pending" && storageUI.world.pets["1:5"].record_hex===__t526.fixture.pocket["1:5"].record_hex')
    require(page.locator('#storage-open').is_disabled(), 'single evidence remains locked')
    operation(receipt(deposit, 'confirmed', source_observed=False))
    check('storageUI.busy && storageUI.operation.status==="pending"')
    capture('02-single-evidence-locked.png')
    del pets['1:5']
    page.evaluate('(pets)=>__t526.owner(pets)', pets)
    operation(receipt(deposit, 'confirmed'))
    check('!storageUI.busy && !storageUI.world.pets["1:5"]')
    require('重新打开仓库' in page.locator('#storage-operation-status').inner_text(), 'explicit refresh required')
    require(page.locator(button('withdraw',0)).count() == 0, 'F80701 does not invent summary/detail')
    capture('03-deposit-confirmed-needs-read.png')
    report['checks'].append('Synthetic F80701 outer0/inner1:5 preserves raw; single evidence locks; owner91 plus dual receipt unlock; no invented storage2 detail')

    click_post('#storage-open', '/api/storage/open')
    flow['state'].update(complete=True, revision=4, pet_details={})
    flow['state']['catalog']['pets'] = {'0':f['summary']}
    session()
    require(page.locator(button('withdraw',0)).is_disabled(), 'new08 still needs new03')
    detail_request = click_post(button('detail',0), '/api/storage/pet_detail')
    require(set(detail_request) == {'epoch','request_id','session_id','generation','revision','slot','expected'}, 'strict detail request keys')
    require({k:detail_request[k] for k in ('epoch','session_id','generation','revision','slot','expected')} == dict(epoch=EPOCH,session_id=flow['session_id'],generation=flow['generation'],revision=4,slot=0,expected=f['summary']), 'exact summary/metadata including raw53/raw54')
    flow['state']['revision'] = 5
    flow['state']['pet_details'] = {'0':f['detail']}
    session()
    report['synthetic_wire_examples'].append(dict(kind='F80708',outer_slot=0,record_hex=f['detail']['record_hex']))
    require(page.locator(button('withdraw',0)).is_enabled(), 'storage2 detail supports withdraw')
    capture('04-new-directory-and-storage2-detail.png')
    withdraw = submit('withdraw',0)
    operation(receipt(withdraw, destination_observed=True))
    pets['1:5'] = pet(1,5,generation=8)
    page.evaluate('(pets)=>__t526.owner(pets)', pets)
    check('storageUI.busy && storageUI.world.pets["1:5"].slot===5')
    flow['state'].update(complete=False,revision=6,pet_details={})
    session()
    operation(receipt(withdraw,'confirmed'))
    check('!storageUI.busy && storageUI.world.pets["1:5"].variant===1')
    report['synthetic_wire_examples'].extend([dict(kind='67',record_hex=pets['1:5']['record_hex']),dict(kind='F80700',outer_slot=0)])
    capture('05-withdraw-to-first-free-pocket5.png')
    report['checks'].append('Explicit new08 then exact03 yields independent storage2/0; withdraw exact payload to first free pocket5; both domains required')

    click_post('#storage-open','/api/storage/open')
    flow['state'].update(complete=True,revision=7,pet_details={})
    flow['state']['catalog']['pets'] = {}
    session()
    rejected = submit('deposit',5)
    operation(receipt(rejected,'rejected',raw_result=6))
    check('!storageUI.busy')
    require('（6）' in page.locator('#storage-operation-status').inner_text() and '死亡' not in page.locator('#storage-operation-status').inner_text(), 'original refusal scope')
    report['checks'].append('One explicit synthetic original refusal6; no revival, automatic retry, or asset mutation')

    a_body = submit('deposit',5)
    a = receipt(a_body,'rejected',raw_result=6)
    b = receipt(a_body,request_id='synthetic-other-tab-B')
    snapshot = page.evaluate('()=>__t526.state()')
    snapshot['world']['pets'] = deepcopy(pets)
    snapshot.update(storage_session=deepcopy(flow),storage_pet_operations=[a,b],storage_pet_operation=b)
    page.evaluate('(s)=>__t526.snapshot(s)',snapshot)
    check('storageUI.operation.request_id==="synthetic-other-tab-B" && storageUI.busy && storageUI.operationFlight===null')
    require(page.locator('#storage-open').is_disabled() and page.locator('#storage-gold-deposit').is_disabled(), 'canonical pending locks shared entries')
    before = len(requests)
    operation(a)
    old = deepcopy(b)
    old.update(status='confirmed',source_observed=True,destination_observed=True,epoch=EPOCH-1)
    event(dict(type='storage_pet_operation',epoch=EPOCH-1,operation=old))
    check('storageUI.operation.request_id==="synthetic-other-tab-B" && storageUI.operation.status==="pending" && storageUI.busy')
    require(len(requests)==before, 'late A / old epoch never POST')
    capture('06-canonical-tabB-pending.png')
    operation(dict(b,status='rejected',raw_result=6))
    check('!storageUI.busy && storageUI.operation.request_id==="synthetic-other-tab-B" && storageUI.operation.status==="rejected"')
    report['checks'].append('Snapshot own A terminal/current B pending blocks; late A/old epoch ignored; B terminal releases lock')

    c = submit('deposit',5)
    operation(receipt(c,destination_observed=True))
    before = len(requests)
    page.locator('[data-panel-close="storage-panel"]').click()
    check('storageUI.busy')
    require(len(requests)==before and page.locator('#storage-panel').is_hidden(), 'local fold zero POST/preserves pending')
    front(page,'storage-panel')
    close = click_post('#storage-close','/api/storage/close')
    require(close == dict(epoch=EPOCH,session_id=flow['session_id']), 'strict close request')
    flow.update(closed=True)
    flow['state'].update(complete=False,revision=8,pet_details={})
    session()
    check('storageUI.busy')
    require(page.locator('#storage-content').is_hidden(), 'closed content hidden while pending protection retained')
    operation(receipt(c,'unconfirmed',destination_observed=True))
    check('storageUI.busy && storageUI.operation.status==="unconfirmed"')
    capture('07-closed-unconfirmed-protected.png')
    event(dict(type='phase',phase='reconnecting',epoch=EPOCH+1))
    check('!worldPreview.live.ready && storageUI.choice===null && storageUI.operationFlight===null && storageUI.world===null')
    require(page.locator('#storage-content').is_hidden(), 'phase clears interaction')
    require(len(requests)==before+1, 'phase cleanup no economic request')
    report['checks'].append('Local fold zero POST keeps pending; explicit close hides without settling; unknown protected; phase clears context without resend')
    # Replay the exact captured T531 hardreload snapshot offline. This does not
    # promote its failed live report or send another real economic action.
    replay_path=ROOT/'docs/evidence/t531-pet-live-01/report.json'
    replay_bytes=replay_path.read_bytes()
    require(digest(replay_bytes)=='d9b16e7ef94a371fa380b9e5ebf6bc0a1236554f68a3ba0ec2d7c0aa59d140db','fixed real snapshot')
    replay=json.loads(replay_bytes)
    actual=[row['state'] for row in replay['steps'] if row['step']=='open'][-1]
    before=len(requests)
    page.evaluate('(state)=>__t526.snapshot(state)',actual)
    check('storageUI.operation?.status==="confirmed" && !storageUI.busy')
    require(page.evaluate('storageUI.operation.request_id')==actual['storage_pet_operation']['request_id'],'actual historical receipt restored')
    require('当前仓库目录已同步' in page.locator('#storage-operation-status').inner_text(),'current directory feedback')
    if page.locator('#storage-panel').is_hidden():front(page,'storage-panel')
    page.locator('#storage-tab-pets').click()
    capture('08-actual138-snapshot-offline-replay.png')
    require(len(requests)==before,'actual snapshot replay never posts')
    report['checks'].append('Offline replay of exact T531 epoch138/generation3 snapshot restores generation2 confirmed receipt; zero new POST, original live report stays failed')
    report['actual_snapshot_replay_sha256']=digest(replay_bytes)
    report['final_synthetic_state'] = page.evaluate('()=>({ready:worldPreview.live.ready,epoch:worldPreview.live.epoch,flow:storageUI.flow,operation:storageUI.operation,forbidden:__t526Forbidden})')
    require(len([r for r in requests if r['path']=='/api/storage/pet'])==5, 'five explicit economic clicks only')
    ids = [r['body']['request_id'] for r in requests if 'request_id' in r['body']]
    require(len(set(ids))==len(ids), 'all emitted request ids unique')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', help='Fresh var/t526-storage-pet-browser-* directory; never overwritten')
    parser.add_argument('--check-fixtures', action='store_true', help='Pure fixture assertions; no browser/socket/cache writes')
    args = parser.parse_args(argv)
    check_fixtures()
    if args.check_fixtures:
        print('PASS synthetic fixture structure only; actual_browser=false actual_game_server=false; no socket')
        return 0
    if not args.output:
        parser.error('--output is required for browser execution')
    out = (ROOT/args.output).resolve()
    if out.parent != (ROOT/'var').resolve() or not out.name.startswith('t526-storage-pet-browser-') or out.exists():
        parser.error('output must be a fresh var/t526-storage-pet-browser-* directory')
    out.mkdir(parents=True,exist_ok=False)
    report = dict(status='running',actual_browser=False,actual_game_server=False,synthetic_authority=True,
                  started_utc=datetime.now(timezone.utc).isoformat(),output=str(out),
                  checks=[],posts=[],blocked_requests=[],errors=[],screenshots=[],http_sources={},
                  synthetic_wire_examples=[],cleanup={},
                  boundaries=['Protocol names label synthetic public evidence, not real packet decoding or SQL persistence.',
                              'Normal production page, LiveConnection/dispatcher/shared gate; snapshot/SSE authority is synthetic.',
                              'API POSTs intercepted by route; static server rejects APIs. No gateway, account or game connection.',
                              'Loopback/browser guards are not an OS-wide network audit; no real movement/recovery/save claim.'])
    server = thread = browser = pw = page = None
    origin = ''
    web, watched = ROOT/'web', {}

    def static_path(method,url):
        parsed = urlsplit(url)
        if method!='GET' or parsed.scheme!='http' or parsed.netloc!=urlsplit(origin).netloc or parsed.query:
            return None
        name = unquote(parsed.path)
        if name.startswith('/api') or '..' in Path(name).parts:
            return None
        target = (web/(name.lstrip('/') or 'index.html')).resolve()
        return target if target.is_relative_to(web.resolve()) and target.is_file() else None

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self,*a,**kw):
            super().__init__(*a,directory=str(web),**kw)
        def log_message(self,*a):
            pass
        def do_GET(self):
            if not static_path('GET',origin+self.path):
                report['blocked_requests'].append(dict(layer='server',method='GET',path=self.path))
                self.send_error(403)
                return
            super().do_GET()
        def do_POST(self):
            report['blocked_requests'].append(dict(layer='server',method=self.command,path=self.path))
            self.send_error(403)
        do_HEAD=do_PUT=do_PATCH=do_DELETE=do_OPTIONS=do_CONNECT=do_POST

    try:
        report['source_commit'] = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
        report['source_status'] = subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True).splitlines()
        report['source_sha256'] = {name:digest((ROOT/name).read_bytes()) for name in SOURCES}
        (out/'test-source.py').write_bytes(Path(__file__).read_bytes())
        (out/'fixtures.json').write_text(json.dumps(fixture(),ensure_ascii=False,indent=2)+'\n')
        class Server(http.server.ThreadingHTTPServer):
            request_queue_size=128  # The normal page requests many static scripts concurrently.
        server = Server(('127.0.0.1',0),Handler)
        require(server.server_port!=18800,'must not share gateway port')
        origin=f'http://127.0.0.1:{server.server_port}'
        report['static_origin']=origin
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        from playwright.sync_api import sync_playwright
        pw=sync_playwright().start()
        browser=pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True,
                                  args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        report.update(actual_browser=True,browser_version=browser.version)
        context=browser.new_context(viewport=dict(width=1440,height=1000),service_workers='block')

        def route(r):
            parsed=urlsplit(r.request.url)
            path=parsed.path
            if parsed.scheme+'://'+parsed.netloc==origin and r.request.method=='POST' and path in ('/api/storage/open','/api/storage/pet_detail','/api/storage/pet','/api/storage/close') and not parsed.query:
                body=r.request.post_data_json
                report['posts'].append(dict(path=path,body=body,synthetic=True,actual_game_server=False))
                r.fulfill(status=200,content_type='application/json',body=json.dumps(dict(status='pending',request_id=body.get('request_id'))))
            elif static_path(r.request.method,r.request.url):
                r.continue_()
            else:
                report['blocked_requests'].append(dict(layer='browser',method=r.request.method,path=path))
                r.abort()

        context.route('**/*',route)
        def websocket(ws):
            report['blocked_requests'].append(dict(layer='websocket'))
            ws.close()
        context.route_web_socket('**/*',websocket)
        context.add_init_script(GUARD)
        page=context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror',lambda e:report['errors'].append(str(e)))
        page.on('console',lambda m:report['errors'].append('console: '+m.text) if m.type=='error' else None)

        def response(res):
            target=static_path(res.request.method,res.url)
            if target:
                require(res.status==200,'static HTTP status '+str(res.status))
                disk, loaded = digest(target.read_bytes()), digest(res.body())
                require(watched.setdefault(str(target),disk)==disk,'static file changed during load')
                report['http_sources'][urlsplit(res.url).path]=dict(file=str(target),source_sha256=disk,http_body_sha256=loaded)
                require(loaded==disk,'actual HTTP body/source SHA mismatch')

        page.on('response',response)
        page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.storageUI && !!window.selfEvasionUI')
        report['setup']=page.evaluate(SETUP,fixture())
        scenarios(page,out,report)
        require(not report['errors'] and not report['blocked_requests'], 'page/transport error')
        require(page.evaluate('__t526Forbidden.length===0'),'forbidden transport')
        for path in ('/','/storage-ui.js','/live-connection.js','/world-player.js'):
            require(path in report['http_sources'],'required actual HTTP source missing '+path)
        report['status']='passed'
    except Exception:
        report.update(status='failed',failure=traceback.format_exc())
        if page:
            try:
                page.screenshot(path=str(out/'failure.png'))
                report['screenshots'].append('failure.png')
            except Exception as error:
                report['errors'].append('failure screenshot: '+str(error))
    finally:
        if page:
            try:
                evidence=page.evaluate('()=>window.__t526?({events:__t526.events,snapshots:__t526.snapshots,forbidden:__t526Forbidden}):null')
                (out/'synthetic-authority.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
            except Exception as error:
                report['errors'].append('archive synthetic authority: '+str(error))
        if browser:
            try:
                browser.close()
                report['cleanup']['browser_closed']=not browser.is_connected()
            except Exception:
                report['cleanup']['browser_closed']=False
        if pw:
            try:
                pw.stop()
                report['cleanup']['playwright_stopped']=True
            except Exception:
                report['cleanup']['playwright_stopped']=False
        if server:
            try:
                if thread and thread.is_alive():
                    server.shutdown()
                server.server_close()
                if thread and thread.ident is not None:
                    thread.join(timeout=5)
                report['cleanup']['static_server_closed']=server.socket.fileno()==-1 and (thread is None or not thread.is_alive())
            except Exception as error:
                report['cleanup']['static_server_closed']=False
                report['errors'].append('server cleanup: '+str(error))
        report['cleanup']['actual_game_server_started']=False
        report['source_commit_end']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
        report['source_sha256_end']={name:digest((ROOT/name).read_bytes()) for name in SOURCES if (ROOT/name).is_file()}
        report['source_hashes_stable']=report.get('source_commit')==report['source_commit_end'] and report.get('source_sha256')==report['source_sha256_end'] and all(Path(p).is_file() and digest(Path(p).read_bytes())==value for p,value in watched.items())
        cleanup_ok=all(report['cleanup'].get(k) is True for k in ('browser_closed','playwright_stopped','static_server_closed'))
        if not report['source_hashes_stable'] or not cleanup_ok or report['errors']:
            report['status']='failed'
        report['screenshot_sha256']={name:digest((out/name).read_bytes()) for name in report['screenshots']}
        report['finished_utc']=datetime.now(timezone.utc).isoformat()
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],output=str(out),actual_browser=report['actual_browser'],actual_game_server=False,synthetic_authority=True,cleanup=report['cleanup']),ensure_ascii=False))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    raise SystemExit(main())
