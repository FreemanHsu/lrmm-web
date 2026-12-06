"""T158 opt-in real Chrome character selection acceptance; inert on import.

Preparation is NOT live acceptance. Only the root holding the exclusive lease
may execute the frozen, reviewed tool against the matching loaded gateway.
"""
import argparse
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
HELPER = Path(__file__).with_name('test_owner_pet_live.py')
_spec = importlib.util.spec_from_file_location('t158_owner_pet_helpers', HELPER)
helper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(helper)
ORIGIN = helper.ORIGIN
BASELINE = ROOT / 'docs/evidence/t154-normal-login-live-02/report.json'
BASELINE_DIGEST = '58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4'
TARGET = {'slot': 0, 'name': 'arlen1707', 'type': 0, 'level': 200}
READ_API = helper.READ_API
POST_API = {'/api/login', '/api/characters/select', '/api/characters/cancel', '/api/logout'}
require = helper.require
safe_error = helper.safe_error
digest = helper.digest
is_offline = helper.is_offline
fresh_output = helper.fresh_output


def hashes():
    # Include the actual imported helper and the static protected-asset reference.
    paths = set(ROOT.glob('gateway/*.py')) | set(ROOT.glob('web/*.js')) | {
        ROOT / 'web/index.html', Path(__file__).resolve(), HELPER, BASELINE}
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def commit():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


def unchanged(source, head):
    require(hashes() == source and commit() == head, 'Source or commit changed during acceptance')


def historical_assets():
    report = json.loads(BASELINE.read_text())
    require(report['status'] == 'passed', 'Historical reference was not passed')
    row = next(row for row in report['steps'] if row['step'] == 'first_live')
    assets = helper.stable_assets(row)
    require(digest(assets) == BASELINE_DIGEST == row['asset_sha256'], 'Historical asset reference changed')
    return assets


def selection_body(value):
    return (type(value) is dict and set(value) == {'epoch', 'selection_id', 'slot', 'name'}
            and type(value['epoch']) is int and value['epoch'] >= 0
            and type(value['selection_id']) is int and value['selection_id'] > 0
            and type(value['slot']) is int and value['slot'] == TARGET['slot']
            and type(value['name']) is str and value['name'] == TARGET['name'])


def cancel_body(value):
    return (type(value) is dict and set(value) == {'epoch', 'selection_id'}
            and type(value['epoch']) is int and value['epoch'] >= 0
            and type(value['selection_id']) is int and value['selection_id'] > 0)


def permitted_request(method, url, static, stage, owned, body=None, expected=None):
    """Only stage-bound exact bodies; no arbitrary same-origin action endpoints."""
    try:
        parsed = urlsplit(url)
        if (parsed.scheme != 'http' or parsed.netloc != '127.0.0.1:18800'
                or parsed.query or parsed.fragment):
            return False
        path = parsed.path
        if method == 'GET':
            return path in READ_API or path in static and not path.startswith('/api')
        if method != 'POST' or type(body) is not dict:
            return False
        if path == '/api/login':
            return (stage in ('login_first', 'login_second') and not owned
                    and set(body) == {'select_character'} and body['select_character'] is True)
        if path == '/api/logout':
            return owned and stage in ('logout_final', 'cleanup') and body == {}
        if path == '/api/characters/cancel':
            return (owned and stage in ('cancel_first', 'stale_cancel') and cancel_body(body)
                    and cancel_body(expected) and body == expected)
        return (path == '/api/characters/select' and owned and stage in ('stale_selection', 'select_current')
                and selection_body(body) and selection_body(expected) and body == expected)
    except (ValueError, TypeError):
        return False


def public_selection(selection):
    if selection is None:
        return None
    require(type(selection) is dict, 'Invalid selection summary')
    result = {field: selection.get(field) for field in ('epoch', 'selection_id', 'status')}
    require(type(result['epoch']) is int and type(result['selection_id']) is int
            and result['selection_id'] > 0 and result['status'] in ('waiting', 'submitted'),
            'Invalid selection identity')
    rows = selection.get('characters')
    require(type(rows) is list and len(rows) <= 3, 'Invalid character list')
    result['characters'] = []
    for row in rows:
        require(type(row) is dict and all(type(row.get(k)) is int for k in ('slot', 'type', 'level')),
                'Invalid public character fields')
        # Other character names, stats, pets, opaque tails and auth never leave memory.
        value = {k: row[k] for k in ('slot', 'type', 'level')}
        if row.get('name') == TARGET['name']:
            value['name'] = TARGET['name']
        result['characters'].append(value)
    return result


def counters(state):
    result = {}
    counts = state.get('packet_counts')
    require(type(counts) is dict, 'Packet counters missing')
    for key, count in counts.items():
        require(type(key) is str and type(count) is int and count >= 0, 'Invalid packet counter')
        require(re.fullmatch(r'(login|manager|zone):(send|receive):(None|\d+)', key),
                'Unknown packet counter shape')
        result[key] = count
    return result


def public_state(state):
    row = helper.public_state(state)
    row['packet_counts'] = counters(state)
    row['world_empty'] = state.get('world') is None
    row['latest_count'] = len(state.get('latest', []))
    row['character_selection'] = public_selection(state.get('character_selection'))
    transport = state.get('transport', {})
    code = transport.get('manager_login_result')
    row['manager_login_result'] = code if type(code) is int and code in (0, 1, 2, 3, 4) else None
    zone_connections = transport.get('zone_connections')
    require(zone_connections is None or type(zone_connections) is int, 'Invalid Zone connection count')
    row['zone_connections'] = zone_connections
    last_close = transport.get('last_close')
    row['last_close'] = None
    if last_close is not None:
        require(type(last_close) is dict and type(last_close.get('epoch')) is int
                and type(last_close.get('complete')) is bool
                and type(last_close.get('roles')) is list
                and all(role in ('login', 'manager', 'zone') for role in last_close['roles']),
                'Invalid public closure summary')
        row['last_close'] = {field: last_close[field] for field in ('epoch', 'complete', 'roles')}
    return row


def audit_packets(counts, selected=False):
    require(type(counts) is dict, 'Packet counters missing')
    for key, count in counts.items():
        require(type(key) is str and type(count) is int and count >= 0, 'Invalid packet counter')
        if key.startswith('manager:send:') and count:
            require(key in {'manager:send:0', 'manager:send:2'} | ({'manager:send:6'} if selected else set()),
                    'Unexpected Manager send')
        if key in {f'manager:{direction}:{opcode}' for direction in ('send', 'receive')
                   for opcode in (3, 4, 5)}:
            require(count == 0, 'Unexpected Manager creation or deletion traffic')
        if key.startswith('zone:') and not selected:
            require(count == 0, 'Zone activity before selection')
    for direction in ('send', 'receive'):
        for opcode in (0, 2):
            require(counts.get(f'manager:{direction}:{opcode}') == 1, 'Exactly one Manager00/02 required')
    for direction in ('send', 'receive'):
        require(counts.get(f'manager:{direction}:6', 0) == int(selected), 'Unexpected Manager06 count')
    if selected:
        helper.audit_packets(counts, online=True)
    return counts


def validate_closed(state, epoch, selected):
    row = public_state(state)
    summary = row['last_close']
    require(is_offline(state) and state['epoch'] == epoch + 1 and summary is not None
            and summary['epoch'] == epoch and summary['complete'] is True,
            'Owned connection close was not complete')
    require(sorted(summary['roles']) == (['login', 'manager', 'zone'] if selected else ['login', 'manager']),
            'Closed connection roles differ from this session')
    return summary


def validate_waiting(state, epoch, retry):
    require(state.get('mode') == 'standalone' and state.get('phase') == 'selecting'
            and state.get('ready') is False and state.get('connected') is True
            and type(state.get('epoch')) is int and state['epoch'] == epoch
            and type(state.get('retry')) is int and state['retry'] == retry,
            'Unexpected selection phase, epoch or retry')
    require(state.get('world') is None and state.get('latest') == [], 'Public world exists before selection')
    selection = state.get('character_selection')
    summary = public_selection(selection)
    require(summary is not None and summary['epoch'] == epoch and summary['status'] == 'waiting',
            'Current waiting selection missing')
    require(summary['characters'] == [TARGET], 'Character list differs from protected target')
    require(type(state.get('transport', {}).get('manager_login_result')) is int
            and state['transport']['manager_login_result'] in (1, 2), 'Manager authentication not accepted')
    require(state['transport'].get('zone_connections') == 0, 'Zone connected before selection')
    audit_packets(counters(state), selected=False)
    return {'epoch': epoch, 'selection_id': summary['selection_id'], 'slot': TARGET['slot'], 'name': TARGET['name']}


def owned_context(state, epoch, retry):
    """Never close a replacement session after ownership evidence is lost."""
    return (state.get('mode') == 'standalone' and type(state.get('epoch')) is int
            and state['epoch'] == epoch and type(state.get('retry')) is int and state['retry'] == retry)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--allow-selection-login', action='store_true')
    parser.add_argument('--loaded-source-digest')
    parser.add_argument('--output')
    parser.add_argument('--print-source-digest', action='store_true')
    args = parser.parse_args(argv)
    source = hashes()
    if args.print_source_digest:
        if args.exclusive_root_lease or args.allow_selection_login or args.loaded_source_digest or args.output:
            parser.error('Offline digest mode cannot be combined with execution flags')
        print(digest(source))
        return 0
    if not (args.exclusive_root_lease and args.allow_selection_login and args.output
            and args.loaded_source_digest == digest(source)):
        parser.error('Explicit lease, selection-login permission, fresh output and loaded-source digest required')
    out = fresh_output(args.output)
    protected = historical_assets()  # Static history, not a new SQL or live observation.
    head = commit()
    out.mkdir(parents=True, exist_ok=False)
    report = dict(tool='T158', status='running', actual_game_server=True, synthetic_events=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), commit_start=head,
                  source_sha256_start=source, source_digest=digest(source),
                  exclusive_root_lease_attested=True, loaded_source_attested_by_root=True,
                  ended_offline=False, steps=[], requests=[], responses=[], screenshots=[], errors=[],
                  historical_asset_sha256=BASELINE_DIGEST,
                  limits=['Preparation and offline tests are not real-server acceptance.',
                          'Root must attest the frozen sources actually loaded by the gateway.',
                          'Protected comparison uses historical T154 public stable fields, not current SQL or serials.',
                          'Natural HP/MP, status, duration and origin changes are excluded from stable assets.',
                          'No creation, deletion, movement, combat, asset management or intentional retry.',
                          'Lost ownership context prevents cleanup from taking over another session.'])
    stage, owned, epoch, retry, expected = 'preflight', False, None, None, None
    browser = playwright = page = None
    static = helper.static_paths()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), helper.NoRedirect())

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    def state():
        with opener.open(ORIGIN + '/api/state', timeout=5) as response:
            return json.load(response)

    def record(label, current=None):
        current = state() if current is None else current
        row = public_state(current)
        row.update(step=label, observed_utc=datetime.now(timezone.utc).isoformat())
        report['steps'].append(row)
        save()
        if retry is not None:
            require(current.get('retry') == retry, 'Authentication or transport retry increased')
        return row

    def wait_for(predicate, timeout=45):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            current = state()
            require(current.get('retry') == retry, 'Authentication or transport retry increased')
            require(current.get('epoch') in (epoch, epoch - 1) if stage.startswith('login_')
                    else current.get('epoch') == epoch, 'Session epoch changed unexpectedly')
            if predicate(current):
                return current
            require(current.get('phase') not in ('failed', 'reconnecting'), 'Session failed while waiting')
            page.wait_for_timeout(100)  # Pump real browser events; no injected state.
        raise helper.HarnessFailure('Timed out waiting for authoritative state')

    def wait_lobby():
        current = wait_for(lambda s: s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        body = validate_waiting(current, epoch, retry)
        page.wait_for_function('''([epoch,id])=>{const ui=window.characterSelectionUI;
          return ui?.visible && ui.valid && ui.epoch===epoch && ui.selection?.selection_id===id &&
            ui.selection.status==='waiting' && ui.confirmButton.disabled===true}''',
            arg=[epoch, body['selection_id']])
        return body

    def click_ui(field):
        # Real DOM button clicks; never call confirm()/cancel() or fake a UI event.
        element = page.evaluate_handle('(field)=>window.characterSelectionUI[field]', field).as_element()
        require(element is not None, 'Character selection button missing')
        element.click()

    def snapshot_panel(label):
        # validate_waiting must run immediately before each public panel capture.
        validate_waiting(state(), epoch, retry)
        filename = label + '-selection.png'
        page.locator('#character-selection .character-selection-panel').screenshot(path=str(out / filename))
        report['screenshots'].append(filename)

    def logout(label, selected):
        nonlocal stage, owned, expected
        current = state()
        require(owned_context(current, epoch, retry), 'Logout ownership context changed')
        audit_packets(counters(current), selected=selected)
        record('before_' + label, current)
        stage = label
        if not selected:
            choice = validate_waiting(current, epoch, retry)
            expected = {key: choice[key] for key in ('epoch', 'selection_id')}
        path = '/api/logout' if selected else '/api/characters/cancel'
        with page.expect_response(lambda r: urlsplit(r.url).path == path) as reply:
            if selected:
                page.locator('#live-disconnect').click()
            else:
                click_ui('cancelButton')
        require(reply.value.status == 200, 'Normal logout HTTP failed')
        ended = state()
        record(label, ended)
        require(is_offline(ended) and ended['epoch'] == epoch + 1, 'Normal logout did not confirm offline')
        audit_packets(counters(ended), selected=selected)
        report.setdefault('closed_sessions', []).append(validate_closed(ended, epoch, selected))
        owned = False
        report['ended_offline'] = True
        return ended

    try:
        # The very first network request is nonredirecting loopback GET state.
        before = state()
        record('offline_before', before)
        require(is_offline(before), 'Existing session: refuse takeover')
        require(type(before.get('retry')) is int and before['retry'] >= 0, 'Invalid initial retry')
        retry, epoch = before['retry'], before['epoch'] + 1
        report['ended_offline'] = True
        from playwright.sync_api import sync_playwright
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(
            executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
            headless=True, args=['--disable-background-networking'])
        context = browser.new_context(viewport={'width': 1440, 'height': 1100}, service_workers='block')
        report['browser'] = {'version': browser.version, 'channel': 'actual Chrome executable'}

        def guard(route):
            nonlocal owned
            request = route.request
            try:
                body = request.post_data_json if request.method == 'POST' else None
                valid = permitted_request(request.method, request.url, static, stage, owned, body, expected)
                path = urlsplit(request.url).path
                if valid and request.method == 'POST':
                    unchanged(source, head)
                    require(not any(r['method'] == 'POST' and r['stage'] == stage and r['path'] == path
                                    for r in report['requests']), 'Repeated POST prohibited')
                    current = state()
                    if path == '/api/login':
                        require(is_offline(current) and current['epoch'] + 1 == epoch
                                and current['retry'] == retry, 'Login precondition changed')
                        owned = True  # Mark before dispatch, including ambiguous HTTP outcomes.
                        report['ended_offline'] = False
                    else:
                        require(owned_context(current, epoch, retry), 'Mutation ownership context changed')
                        if path in ('/api/characters/select', '/api/characters/cancel'):
                            active = validate_waiting(current, epoch, retry)
                            if path.endswith('/cancel'):
                                active = {key: active[key] for key in ('epoch', 'selection_id')}
                            require(active == expected if stage in ('select_current', 'cancel_first') else
                                    active['epoch'] != expected['epoch'] and active['selection_id'] != expected['selection_id'],
                                    'Selection stage identity mismatch')
                    report['requests'].append({'method': 'POST', 'path': path, 'stage': stage})
                    save()
                elif valid and path in READ_API:
                    report['requests'].append({'method': 'GET', 'path': path, 'stage': stage})
                if valid:
                    route.continue_()
                    return
            except Exception:
                pass
            report['errors'].append({'source': 'blocked_request', 'stage': stage})
            route.abort()

        def response(received):
            path = urlsplit(received.url).path
            if path in READ_API | POST_API:
                report['responses'].append({'path': path, 'status': received.status, 'stage': stage})
            expected_reject = received.status == 409 and (
                path == '/api/characters/select' and stage == 'stale_selection' or
                path == '/api/characters/cancel' and stage == 'stale_cancel')
            if received.status >= 400 and path != '/favicon.ico' and not expected_reject:
                report['errors'].append({'source': 'http_status', 'status': received.status, 'stage': stage})

        context.route('**/*', guard)
        context.route_web_socket('**/*', lambda ws: (report['errors'].append({'source': 'blocked_websocket'}), ws.close()))
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda error: report['errors'].append({'source': 'pageerror', **safe_error(error)}))
        page.on('response', response)
        page.goto(ORIGIN + '/')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        stage = 'login_first'
        page.locator('#character-login').click()
        first = wait_lobby()
        record('first_waiting')
        snapshot_panel('first_waiting')
        stage = 'reload_refresh'
        page.reload()
        page.wait_for_function('!!window.worldPreview && !!window.characterSelectionUI')
        page.locator('#live-refresh').click()  # attach(): GET config/state/events; no login.
        restored = wait_lobby()
        require(restored == first, 'Reload did not restore same epoch and selection identity')
        record('reload_waiting_same_identity')
        snapshot_panel('reload_waiting')
        offline = logout('cancel_first', selected=False)
        epoch = offline['epoch'] + 1
        stage = 'login_second'
        page.locator('#character-login').click()
        current = wait_lobby()
        require(current['epoch'] != first['epoch'] and current['selection_id'] != first['selection_id'],
                'New manual login reused old selection identity')
        record('second_waiting')
        stage, expected = 'stale_selection', first
        # One deliberate stale HTTP rejection. Token remains solely in page memory.
        status = page.evaluate('''async body=>{const r=await fetch('/api/characters/select',{
          method:'POST',headers:{'Content-Type':'application/json','X-Bridge-Token':worldPreview.live.token},
          body:JSON.stringify(body)});return r.status}''', first)
        require(status == 409, 'Stale selection was not rejected with 409')
        require(validate_waiting(state(), epoch, retry) == current, 'Stale request changed current selection')
        record('stale_rejected_zero06')
        stage, expected = 'stale_cancel', {key: first[key] for key in ('epoch', 'selection_id')}
        status = page.evaluate('''async body=>{const r=await fetch('/api/characters/cancel',{
          method:'POST',headers:{'Content-Type':'application/json','X-Bridge-Token':worldPreview.live.token},
          body:JSON.stringify(body)});return r.status}''', expected)
        require(status == 409, 'Stale cancellation was not rejected with 409')
        require(validate_waiting(state(), epoch, retry) == current, 'Stale cancellation changed current selection')
        record('stale_cancel_rejected_zero06')
        stage, expected = 'select_current', current
        page.locator('#character-selection input[type="radio"][value="0"]').check()
        require(page.evaluate('''()=>{const ui=window.characterSelectionUI;return ui.selectedSlot===0 &&
          ui.selectedName==='arlen1707' && !ui.confirmButton.disabled}'''), 'Native target selection failed')
        with page.expect_response(lambda r: urlsplit(r.url).path == '/api/characters/select') as reply:
            click_ui('confirmButton')
        require(reply.value.status == 200, 'Current selection HTTP failed')
        online = wait_for(lambda s: s.get('ready') is True and s.get('phase') == 'online')
        page.wait_for_function('worldPreview.live.ready && gameplay.world?.pets_snapshot_complete && gameplay.world?.skills_snapshot_complete')
        row = record('selected_online', online)
        helper.validate_online(row, epoch)
        audit_packets(row['packet_counts'], selected=True)
        require(row['manager_login_result'] in (1, 2) and row['zone_connections'] == 1,
                'Unexpected authenticated Zone session')
        require(row['character_selection'] is None, 'Selection persisted after entry')
        require(helper.stable_assets(row) == protected, 'Protected T154 public assets changed')
        # Read-only local pet detail: screenshot contains only the actual pet panel.
        page.locator('#pet-pocket-grid button[data-slot="0"]').click()
        require(page.evaluate("()=>gameplay.selectedPet==='1:0'"), 'Actual pocket pet selection failed')
        page.locator('#pet-detail').locator('..').screenshot(path=str(out / 'selected-pet-panel.png'))
        report['screenshots'].append('selected-pet-panel.png')
        final_before = record('protected_before_logout')
        require(helper.stable_assets(final_before) == protected, 'Protected assets changed before logout')
        logout('logout_final', selected=True)
        posts = [r['path'] for r in report['requests'] if r['method'] == 'POST']
        require(posts == ['/api/login', '/api/characters/cancel', '/api/login', '/api/characters/select',
                          '/api/characters/cancel', '/api/characters/select', '/api/logout'], 'Unexpected POST sequence')
        for label in ('login_first', 'reload_refresh', 'login_second'):
            require(any(r['stage'] == label and r['path'] == '/api/events' and r['method'] == 'GET'
                        for r in report['requests']) and
                    any(r['stage'] == label and r['path'] == '/api/events' and r['status'] == 200
                        for r in report['responses']), 'Actual SSE GET and 200 missing')
        require(not report['errors'], 'Browser or request errors recorded')
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error=safe_error(error))
    finally:
        if owned:
            stage = 'cleanup'
            try:
                current = state()
                record('failure_before_cleanup', current)
                if is_offline(current):
                    owned = False
                    report['ended_offline'] = True
                else:
                    require(owned_context(current, epoch, retry), 'Cleanup withheld: ownership context changed')
                    # T142 cleanup: independent of Chrome, fixed loopback, no redirects/proxies/retry.
                    with opener.open(ORIGIN + '/api/config', timeout=5) as response_:
                        token = json.load(response_)['token']
                    require(owned_context(state(), epoch, retry), 'Cleanup ownership changed before dispatch')
                    request = urllib.request.Request(ORIGIN + '/api/logout', data=b'{}', method='POST',
                        headers={'Content-Type': 'application/json', 'X-Bridge-Token': token})
                    report['requests'].append({'method': 'POST', 'path': '/api/logout', 'stage': stage})
                    save()
                    with opener.open(request, timeout=15) as response_:
                        response_.read()
                    token = request = None
                    ended = state()
                    record('failure_after_cleanup', ended)
                    require(is_offline(ended) and ended['epoch'] == epoch + 1, 'Cleanup offline proof missing')
                    last_close = public_state(ended)['last_close']
                    require(last_close is not None and last_close['epoch'] == epoch and last_close['complete'] is True,
                            'Cleanup connection closure incomplete')
                    owned = False
                    report['ended_offline'] = True
            except BaseException as error:
                report['cleanup_error'] = safe_error(error)
        for obj, method in ((browser, 'close'), (playwright, 'stop')):
            if obj:
                try:
                    getattr(obj, method)()
                except BaseException as error:
                    report['errors'].append({'source': 'browser_cleanup', **safe_error(error)})
        try:
            report['source_sha256_end'], report['commit_end'] = hashes(), commit()
            report['source_hashes_stable'] = source == report['source_sha256_end'] and head == report['commit_end']
        except BaseException as error:
            report['source_hashes_stable'] = False
            report['source_collection_error'] = safe_error(error)
        if not report['source_hashes_stable'] or not report['ended_offline'] or report['errors']:
            report['status'] = 'failed'
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        save()
        print(json.dumps({key: report.get(key) for key in
                          ('status', 'failed_stage', 'error', 'ended_offline', 'source_hashes_stable')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
