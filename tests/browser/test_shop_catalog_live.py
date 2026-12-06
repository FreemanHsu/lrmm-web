"""T090 opt-in bounded REAL Chrome / own-account read-only shop acceptance.

Root must hold the exclusive game lease and verify the loaded gateway matches
the reviewed working tree BEFORE running. Requires a new --output var path.
Only login, ordinary short movement 112->111, three manual catalog opens,
cached/stale HTTP checks, one owned-zone fault, relogin and logout are allowed.
No imports from test_npc_live: that historical script runs at import time.
This file is inert on import. A failed read is never automatically resubmitted.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from test_selfheal_live import assets
from test_selfheal_visual_live import ORIGIN, force_own_logout, state

ROOT = Path(__file__).resolve().parents[2]
GOLD = 4172224935
ALLOWED_SEND = {'None', '100', '105', '114', '155'}  # heartbeat,64,69,72,9B
POST_FIELDS = {
    '/api/login': set(), '/api/logout': set(),
    '/api/move': {'epoch', 'targets'}, '/api/fault': {'outage_ms'},
    '/api/shop/open': {'epoch', 'request_id', 'npc_key', 'expected_resource'},
    '/api/shop/close': {'epoch', 'request_id'},
}
CATALOG_FIELDS = ('npc', 'mode', 'tax_ratio', 'resource', 'revision', 'request_id')
OP_FIELDS = ('request_id', 'npc', 'resource', 'mode', 'status', 'closed')


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def catalog_view(value):
    if value is None:
        return None
    result = {k: value[k] for k in CATALOG_FIELDS if k in value}
    # Preserve ALL decoded 9C fields, their raw values, duplicates and wire order.
    result['items'] = [{k: item[k] for k in ('slot', 'kind', 'resource', 'base_price')}
                       for item in value['items']]
    return result


def flow_view(value):
    value = value or {}
    pending = value.get('pending')
    return {'catalog': catalog_view(value.get('catalog')),
            'pending': {k: pending[k] for k in OP_FIELDS if k in pending} if pending else None,
            'uncertain': value.get('uncertain')}


def safe_error(error):
    # Error output is diagnostic text only; never dump headers/config/auth data.
    message = getattr(error, 'message', str(error))
    message = re.sub(r'https?://\S+', '[url]', message)
    message = re.sub(r'[A-Za-z0-9_+/=-]{24,}', '[redacted]', message)
    message = re.sub(r'(?i)(token|password|ticket|authorization)\s*[:=]\s*\S+', r'\1=[redacted]', message)
    return {'type': type(error).__name__, 'message': message[:600]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='New directory beneath repository var/')
    args = parser.parse_args()
    out = (ROOT / args.output).resolve()
    require(out.is_relative_to(ROOT / 'var') and out != ROOT / 'var', 'Output must be a new var subdirectory')
    out.mkdir(parents=True, exist_ok=False)
    report = {'status': 'running', 'actual_game_server': True, 'synthetic_events': False,
              'read_only_catalog': True, 'ended_offline': False, 'steps': [],
              'requests': [], 'errors': [], 'console_errors': [], 'cosmetic_http': [], 'expected_http_rejections': [], 'events': [], 'walks': [],
              'pending_close': {'covered': False, 'reason': 'No pending-close experiment; received close is not pending coverage'},
              'limits': ['Only resource66 map111 mode0 catalog; no purchase/sale/9D or price calculation',
                         'Raw catalog order is authoritative; SQL comparison is a multiset of kind/resource only',
                         'Assets compare 8 pet storage/slot/resource and 30 item type/slot/count against T063, as in T082; no new SQL serial check',
                         'No forced pending timing, server notice, malformed packet or other-player experiment',
                         'Source hashes describe disk; root must separately attest the loaded gateway code']}
    started = False
    eventfile = ROOT / 'var/standalone-events.ndjson'
    event_offset = 0
    event_identity = None
    source_files = sorted({p.relative_to(ROOT).as_posix() for pattern in ('gateway/*.py', 'web/*.js')
                           for p in ROOT.glob(pattern)} | {
        'web/index.html', 'tests/browser/test_shop_catalog_live.py',
        'tests/browser/test_selfheal_live.py', 'tests/browser/test_selfheal_visual_live.py',
        'docs/evidence/t063-selfheal-live.json', 'docs/evidence/t082-manager-login-live.json',
        'docs/evidence/t089-bumai-shop-context.json'})

    def hashes():
        return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in source_files}

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    def check_counts(current):
        forbidden = {key: count for key, count in current['packet_counts'].items()
                     if key.startswith('zone:send:') and key.rsplit(':', 1)[1] not in ALLOWED_SEND and count}
        require(not forbidden, 'Forbidden game send opcode observed')

    def inspect(current, require_ready=True):
        check_counts(current)
        if require_ready:
            require(current['ready'] and current['phase'] == 'online', 'Authoritative session is not online')
            world = current['world']
            require(world['map'] in ('111', '112'), 'Unexpected map; stop')
            require(world['player']['name'] == 'arlen1707', 'Unexpected account character; stop')
            require(world['pets_snapshot_complete'] and world['skills_snapshot_complete'], 'Incomplete entry snapshot')
            require(assets(world) == expected, 'Protected assets changed')
            require(world['player']['gold'] == GOLD, 'Protected gold changed')
            require(world['player']['hp'] > 0, 'Character not alive')
            require(not world['combat']['target'] and not world['pickup_pending'], 'Unexpected combat/pickup state')
            require(not (world.get('inventory_operation') or {}).get('status') == 'pending', 'Unexpected inventory operation')
            require(not (world.get('skill_operation') or {}).get('status') == 'pending', 'Unexpected skill operation')
        return current

    def record(label, current=None, require_ready=True):
        current = state() if current is None else current
        world = current.get('world')
        player = (world or {}).get('player', {})
        row = {'step': label, 'epoch': current['epoch'], 'phase': current['phase'],
               'map': (world or {}).get('map'), 'entry_cell': player.get('cell'),
               'motion': [{k: item[k] for k in ('slot', 'cell', 'target', 'position_valid', 'position_requires_resync') if k in item}
                          for item in current.get('latest', [])],
               'gold': player.get('gold'), 'assets': assets(world) if world else None,
               'packet_counts': {k: v for k, v in current['packet_counts'].items() if k.startswith('zone:')},
               'shop_session': flow_view(current.get('shop_session')),
               'manager_result': current.get('transport', {}).get('manager_login_result')}
        report['steps'].append(row)
        save()  # Evidence precedes assertions or any recovery action.
        return inspect(current, require_ready)

    def count(current):
        return current['packet_counts'].get('zone:send:155', 0)

    def read_events():
        if event_identity is None:
            return
        require(eventfile.stat().st_ino == event_identity and eventfile.stat().st_size >= event_offset,
                'Gateway event log replaced/truncated during run')
        events = []
        with eventfile.open('rb') as stream:
            stream.seek(event_offset)
            for line in stream:
                if not line.strip():
                    continue
                event = json.loads(line)
                kind = event.get('type')
                keys = {
                    'phase': ('phase', 'retry', 'attempt'), 'gold': ('gold',),
                    'login_status': ('stage', 'result', 'attempt'),
                    'fault': ('action', 'outage_ms'),
                    'map_leave': ('from_map', 'previous_epoch'),
                    'shop_notice': ('mode', 'npc', 'status'),
                    'shop_ignored': ('opcode', 'npc', 'mode', 'bytes'),
                    'protocol': ('direction', 'role', 'opcode', 'bytes'),
                    'shop_session': (),
                }.get(kind)
                if keys is None or kind == 'protocol' and event.get('role') != 'zone':
                    continue
                row = {k: event[k] for k in ('type', 'id', 'epoch', 'bridge_ms', *keys) if k in event}
                if kind == 'shop_session':
                    row['state'] = flow_view(event.get('state'))
                    operation = event.get('result')
                    row['result'] = {k: operation[k] for k in OP_FIELDS if k in operation} if operation else None
                events.append(row)
        report['events'] = events

    try:
        expected = json.loads((ROOT / 'docs/evidence/t063-selfheal-live.json').read_text())['before']['assets']
        require(len(expected['pets']) == 8 and len(expected['items']) == 30, 'Unexpected baseline sizes')
        require([3704, 0, 18, 986] in expected['items'], 'Protected potion baseline missing')
        t082 = json.loads((ROOT / 'docs/evidence/t082-manager-login-live.json').read_text())
        require(t082['status'] == 'passed' and all(row['assets_unchanged'] and row['gold'] == GOLD for row in t082['logins']), 'T082 baseline is not verified')
        sale = json.loads((ROOT / 'docs/evidence/t089-bumai-shop-context.json').read_text())
        sale_rows = [row for row in sale['rows'] if row[0] == 2 and row[1] == 66]
        require(len(sale_rows) == 21, 'T089 sale baseline changed')
        report['sale_reference'] = {'source': 'docs/evidence/t089-bumai-shop-context.json', 'rows': sale_rows}
        report['commit'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        report['source_sha256'] = hashes()
        initial = state()
        require(initial['phase'] == 'offline' and not initial['connected'], 'Gateway must be offline before taking this session')
        capability = initial.get('shop_capabilities', {}).get('66', {})
        require(capability.get('open') and capability.get('map') == '111', 'Loaded gateway lacks reviewed map111 merchant capability')
        event_offset = eventfile.stat().st_size
        event_identity = eventfile.stat().st_ino
        save()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True)
            try:
                report['browser'] = browser.version
                page = browser.new_page(viewport={'width': 1440, 'height': 1100}, service_workers='block')
                page.set_default_timeout(15000)
                page.on('pageerror', lambda error: report['errors'].append({'source': 'pageerror', **safe_error(error)}))
                expected_rejection = None

                def console_error(message):
                    if message.type != 'error':
                        return
                    path = urlsplit(message.location.get('url', '')).path
                    if path == '/favicon.ico' and '404' in message.text:
                        report['cosmetic_http'].append({'source':'console','path':path,'status':404});return
                    row = {'source': 'console', 'path': path if path in POST_FIELDS else '[non-api]', **safe_error(message.text)}
                    # Keep expected HTTP409 resource diagnostics without masking JS errors.
                    # A matching serverRejected result and actual HTTP409 are both checked below.
                    row['expected_rejection_index'] = expected_rejection if path in ('/api/shop/open', '/api/shop/close') and '409' in message.text else None
                    report['console_errors'].append(row)

                page.on('console', console_error)

                def response_status(response):
                    path = urlsplit(response.url).path
                    if path == '/favicon.ico' and response.status == 404:
                        report['cosmetic_http'].append({'source':'response','path':path,'status':404});return
                    if response.status >= 400:
                        if expected_rejection is not None and path == report['expected_http_rejections'][expected_rejection]['path'] and response.status == 409:
                            report['expected_http_rejections'][expected_rejection]['http_status'] = 409
                        else:
                            report['errors'].append({'source': 'http', 'path': path if path in POST_FIELDS else '[non-api]', 'status': response.status})

                page.on('response', response_status)

                def guard_request(route):
                    request = route.request
                    parsed = urlsplit(request.url)
                    if parsed.scheme + '://' + parsed.netloc != ORIGIN:
                        report['errors'].append({'source': 'request_guard', 'reason': 'Non-loopback request blocked'})
                        route.abort()
                        return
                    if request.method != 'POST':
                        route.continue_()
                        return
                    path = parsed.path
                    body = request.post_data_json
                    valid = path in POST_FIELDS and type(body) is dict and set(body) == POST_FIELDS[path]
                    if valid and path == '/api/fault':
                        valid = body == {'outage_ms': 1500} and not any(r['path'] == path for r in report['requests'])
                    if valid and path == '/api/shop/open':
                        valid = body['expected_resource'] == 66 and bool(re.fullmatch(r'5:(0|[1-9][0-9]?)', str(body['npc_key'])))
                    if not valid:
                        report['errors'].append({'source': 'request_guard', 'reason': 'Unexpected POST blocked'})
                        route.abort()
                        return
                    # Never save request headers, config, authentication or arbitrary bodies.
                    report['requests'].append({'path': path, 'body': {k: body[k] for k in sorted(POST_FIELDS[path])}})
                    route.continue_()

                page.route('**/*', guard_request)
                page.goto(ORIGIN + '/')
                page.wait_for_function('!!window.worldPreview && !!window.shopUI && !!window.gameplay')

                def ready(old_epoch=None):
                    page.wait_for_function('old => worldPreview.live.ready && gameplay.world?.pets_snapshot_complete && gameplay.world?.skills_snapshot_complete && (old===null || worldPreview.live.epoch>old)', arg=old_epoch, timeout=45000)

                def idle():
                    page.wait_for_function('worldPreview.live.ready && !worldPreview.live.pending.size && !worldPreview.sim.updates.length && [worldPreview.sim.player,...worldPreview.sim.pets].every(a=>!a.action&&!a.route.length)', timeout=15000)

                def walk(map_id, goal, transition=False):
                    started_at = time.monotonic()
                    first = inspect(state())
                    epoch = first['epoch']
                    previous = None
                    repeated = 0
                    for step in range(180):
                        require(time.monotonic() - started_at < 360, 'Bounded walk exceeded six minutes')
                        current = state()
                        if transition and (current['epoch'] != epoch or not current['ready']):
                            ready(epoch)
                            arrived = record('112_to_111_new_authoritative_entry')
                            require(arrived['world']['map'] == '111', 'Exit reached unexpected map')
                            return
                        inspect(current)
                        require(current['epoch'] == epoch and current['world']['map'] == map_id, 'Unexpected walking context change')
                        idle()
                        current = state()  # Re-read authoritative context after animation/pending gate.
                        if transition and current['epoch'] != epoch:
                            ready(epoch)
                            arrived = record('112_to_111_new_authoritative_entry')
                            require(arrived['world']['map'] == '111', 'Exit reached unexpected map')
                            return
                        inspect(current)
                        require(current['epoch'] == epoch and current['world']['map'] == map_id and current['pending'] is None, 'Move context changed')
                        result = page.evaluate('''({epoch,map,goal,transition})=>{
                          const w=worldPreview,s=w.sim,p=s.player;
                          if(!w.live.ready||w.live.epoch!==epoch||w.data.map!==map||w.live.pending.size||s.updates.length||[p,...s.pets].some(a=>a.action||a.route.length))throw Error('Movement gate changed');
                          const motion=w.live.motion.get(0);
                          if(motion?.position_requires_resync||motion?.position_valid===false)throw Error('Position proof invalid');
                          const near=Object.values(w.liveWorld.entities).find(n=>n.kind===5&&n.resource===66&&n.cell[0]===175&&n.cell[1]===120&&[p.cell,{x:motion.cell[0],y:motion.cell[1]},{x:motion.target[0],y:motion.target[1]}].every(c=>Math.max(Math.abs(c.x-n.cell[0]),Math.abs(c.y-n.cell[1]))<=12));
                          if(!transition&&near)return {near:true,key:near.key,cell:{...p.cell}};
                          const path=w.nav.find(p.cell,goal);
                          if(path.status!=='ok'||path.path.length<=1)throw Error('No progress toward approved destination');
                          for(let i=Math.min(6,path.path.length-1);i>0;i--){
                            const target=path.path[i],native=w.nav.findNative(p.cell,target);
                            if(native.status==='ok'&&native.path.length<=9){
                              const cell={...p.cell},r=w.command(target);
                              if(r.status!=='ok')throw Error('Short movement rejected');
                              return {cell,target,astar_steps:i,native_steps:native.path.length-1};
                            }
                          }throw Error('No bounded native short step');
                        }''', {'epoch': epoch, 'map': map_id, 'goal': goal, 'transition': transition})
                        report['walks'].append({'map': map_id, 'epoch': epoch, 'step': step, **result})
                        record('walk_segment', current)
                        if result.get('near'):
                            return
                        position = result['cell']
                        repeated = repeated + 1 if position == previous else 0
                        previous = position
                        require(repeated < 3, 'Repeated movement position; stop')
                        page.wait_for_timeout(250)
                    raise AssertionError('Bounded walk exceeded 180 short commands')

                def near_npc():
                    idle()
                    current = inspect(state())
                    require(current['world']['map'] == '111' and current['pending'] is None, 'Shop requires idle map111')
                    candidates = [e for e in current['world']['entities'].values() if e['kind'] == 5 and e['resource'] == 66]
                    require(len(candidates) == 1, 'Visible current resource66 is not unique')
                    npc = candidates[0]
                    require(npc['cell'] == [175, 120], 'Merchant placement changed')
                    motion = next(m for m in current['latest'] if m['slot'] == 0)
                    require(all(max(abs(c[0] - 175), abs(c[1] - 120)) <= 12 for c in (motion['cell'], motion['target'])), 'Merchant outside conservative reported range')
                    require(not motion.get('position_requires_resync') and motion.get('position_valid') is not False, 'Motion proof invalid')
                    return current, npc

                def open_catalog(label):
                    before, npc = near_npc()
                    page.select_option('#shop-list', npc['key'])
                    page.locator('#shop-open').click()
                    page.wait_for_function('shopUI.flow.catalog?.resource===66 && !document.getElementById("shop-catalog").hidden', timeout=12000)
                    current = record(label)
                    require(current['epoch'] == before['epoch'] and count(current) == count(before) + 1, 'Manual open must send exactly one 9B')
                    catalog = current['shop_session']['catalog']
                    require(catalog['npc'] == npc['id'] and catalog['mode'] == 0 and catalog['resource'] == 66, 'Catalog identity changed')
                    require([item['slot'] for item in catalog['items']] == list(range(len(catalog['items']))), 'Catalog wire slot order lost')
                    require(page.locator('#shop-items > div').count() == max(1, len(catalog['items'])), 'UI catalog row count mismatch')
                    require(page.evaluate('shopUI.flow.catalog') == catalog, 'UI catalog differs from authoritative snapshot')
                    comparison = Counter((r[2], r[3]) for r in sale_rows) == Counter((item['kind'], item['resource']) for item in catalog['items'])
                    report.setdefault('catalog_comparisons', []).append({'step': label, 'rows': len(catalog['items']), 'kind_resource_multiset_matches_t089': comparison,
                                                                        'contains_3704': any(item['resource'] == 3704 for item in catalog['items'])})
                    return current, {'epoch': current['epoch'], 'request_id': catalog['request_id'], 'npc_key': npc['key'], 'expected_resource': 66}

                def reject(path, body):
                    nonlocal expected_rejection
                    expected_rejection = len(report['expected_http_rejections'])
                    row = {'path': path, 'request_id': body['request_id'], 'epoch': body['epoch'], 'http_status': None, 'server_rejected': False}
                    report['expected_http_rejections'].append(row)
                    try:
                        result = page.evaluate('''async({path,body})=>{try{await worldPreview.live.post(path,body);return {rejected:false}}catch(e){return {rejected:e.serverRejected===true}}}''', {'path': path, 'body': body})
                        row['server_rejected'] = result['rejected']
                        page.wait_for_timeout(100)  # Drain the matching Chrome resource-error diagnostic.
                        require(result['rejected'] and row['http_status'] == 409, 'Expected local gateway HTTP409 rejection missing')
                    finally:
                        expected_rejection = None

                def close_catalog(label):
                    before = inspect(state())
                    require(before['shop_session']['pending'] is None and before['shop_session']['catalog'] is not None, 'Only received-close coverage here')
                    page.locator('#shop-close').click()
                    page.wait_for_function('!shopUI.closeFlight && !shopUI.flow.catalog && !shopUI.flow.pending && document.getElementById("shop-catalog").hidden')
                    after = record(label)
                    require(after['epoch'] == before['epoch'] and count(after) == count(before), 'Close sent 9B or changed session')

                started = True
                page.locator('#live-connect').click()
                ready()
                before = record('initial_login')
                require(count(before) == 0, 'Login automatically requested a catalog')
                if before['world']['map'] == '112':
                    walk('112', {'x': 22, 'y': 178}, transition=True)
                require(inspect(state())['world']['map'] == '111', 'Approach requires map111')
                idle()
                goal = page.evaluate('''()=>{
                  const w=worldPreview;
                  for(let d=3;d<=8;d++)for(let x=175-d;x<=175+d;x++)for(let y=120-d;y<=120+d;y++){
                    const c={x,y};if(Math.max(Math.abs(x-175),Math.abs(y-120))<2)continue;
                    if(w.nav.walkable(c)&&w.nav.find(w.sim.player.cell,c).status==='ok')return c;
                  }throw Error('No walkable approach outside merchant 3x3 block');
                }''')
                report['approach_goal'] = goal
                walk('111', goal)
                record('near_current_merchant')
                page.locator('#shop-panel').screenshot(path=str(out / 'before-catalog.png'))
                opened, request = open_catalog('first_catalog_received')
                page.locator('#shop-panel').screenshot(path=str(out / 'actual-catalog.png'))
                cached = page.evaluate('body=>worldPreview.live.post("/api/shop/open",body)', request)
                same = record('same_id_cached')
                require(cached['status'] == 'received' and cached['request_id'] == request['request_id'] and count(same) == count(opened), 'Same-ID request resent 9B')
                require(same['shop_session']['catalog'] == opened['shop_session']['catalog'], 'Same-ID request changed catalog')
                page.evaluate('worldPreview.live.refresh()')
                ready()
                refreshed = record('same_epoch_refresh')
                require(refreshed['epoch'] == opened['epoch'] and count(refreshed) == count(opened), 'Refresh resent 9B or changed epoch')
                require(refreshed['shop_session']['catalog'] == opened['shop_session']['catalog'], 'Refresh lost raw catalog')
                page.wait_for_function('!document.getElementById("shop-catalog").hidden')
                close_catalog('received_close_hidden')
                page.locator('#shop-panel').screenshot(path=str(out / 'after-close.png'))
                second, request2 = open_catalog('explicit_second_catalog')
                require(request2['request_id'] != request['request_id'], 'Manual open reused old intent')
                reject('/api/shop/close', {'epoch': second['epoch'], 'request_id': request['request_id']})
                stale_close = record('stale_close_rejected')
                require(stale_close['shop_session']['catalog'] == second['shop_session']['catalog'] and count(stale_close) == count(second), 'Old close changed new catalog')
                page.wait_for_function('!document.getElementById("shop-catalog").hidden')
                record('before_owned_zone_fault')
                page.locator('#live-fault').click()
                ready(second['epoch'])
                recovered = record('owned_zone_recovered')
                require(recovered['world']['map'] == '111' and count(recovered) == 0, 'Recovery auto-opened catalog or changed map')
                require(not recovered['shop_session']['catalog'] and not recovered['shop_session']['pending'] and not recovered['shop_session']['uncertain'], 'Recovery inherited old catalog')
                require(page.locator('#shop-catalog').is_hidden(), 'Recovery displayed old catalog')
                reject('/api/shop/open', request)
                stale_open = record('old_epoch_open_rejected')
                require(count(stale_open) == 0 and not stale_open['shop_session']['catalog'], 'Old epoch sent 9B or opened catalog')
                open_catalog('explicit_open_after_recovery')
                close_catalog('close_after_recovery')
                before_logout = record('before_normal_relogin')
                page.evaluate("document.getElementById('live-disconnect').onclick()")
                offline = record('normal_logout_before_relogin', require_ready=False)
                require(offline['phase'] == 'offline' and not offline['connected'], 'Normal logout incomplete')
                page.evaluate('worldPreview.live.connect()')
                ready(before_logout['epoch'])
                relogin = record('normal_relogin_no_catalog_replay')
                require(relogin['world']['map'] == '111' and count(relogin) == 0, 'Relogin changed map or auto-opened catalog')
                require(not relogin['shop_session']['catalog'] and not relogin['shop_session']['pending'], 'Relogin inherited catalog')
                require(page.locator('#shop-catalog').is_hidden(), 'Relogin displayed catalog')
                page.evaluate("document.getElementById('live-disconnect').onclick()")
                ended = record('final_normal_logout', require_ready=False)
                report['ended_offline'] = ended['phase'] == 'offline' and not ended['connected']
                require(report['ended_offline'], 'Final logout incomplete')
                for diagnostic in report['console_errors']:
                    index = diagnostic['expected_rejection_index']
                    require(index is not None and report['expected_http_rejections'][index]['path'] == diagnostic['path']
                            and report['expected_http_rejections'][index]['server_rejected']
                            and report['expected_http_rejections'][index]['http_status'] == 409,
                            'Unexpected browser console error')
                require(not report['errors'], 'Browser error or blocked request observed')
                require(hashes() == report['source_sha256'], 'Source changed during run')
                read_events()
                report['pending_events_observed'] = sum(bool(e.get('state', {}).get('pending')) for e in report['events'])
                report.update(status='passed', source_hashes_stable=True)
            finally:
                # This only releases our leased gateway session, never another process.
                try:
                    if started and not report['ended_offline']:
                        try:
                            record('failure_before_cleanup', require_ready=False)
                        finally:
                            report['ended_offline'] = force_own_logout()
                finally:
                    browser.close()
    except BaseException as error:
        report.update(status='failed', error=safe_error(error))
        raise
    finally:
        if started and not report['ended_offline']:
            try:
                report['ended_offline'] = force_own_logout()
            except Exception as error:
                report['cleanup_error'] = safe_error(error)
        try:
            read_events()
        except Exception as error:
            report['event_collection_error'] = safe_error(error)
            report['status'] = 'failed'
        if 'source_sha256' in report:
            report['source_hashes_stable'] = hashes() == report['source_sha256']
            if not report['source_hashes_stable']:
                report['status'] = 'failed'
        save()
        print(json.dumps({k: report.get(k) for k in ('status', 'ended_offline', 'source_hashes_stable', 'error')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
