"""T175 opt-in real Chrome creation PREPARATION; inert on import.

Root alone may execute against its matching frozen gateway. Never send 04/05.
Offline unit tests do not establish live acceptance or character creation.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
SELECTION_HELPER = Path(__file__).with_name('test_character_selection_live.py')
_spec = importlib.util.spec_from_file_location('t175_selection_helpers', SELECTION_HELPER)
selection = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(selection)
helper = selection.helper
ORIGIN, TARGET, BASELINE = selection.ORIGIN, selection.TARGET, selection.BASELINE
BASELINE_DIGEST = selection.BASELINE_DIGEST
require, safe_error, digest = helper.require, helper.safe_error, helper.digest
is_offline, fresh_output, commit = helper.is_offline, helper.fresh_output, selection.commit
READ_API = selection.READ_API
POST_API = {'/api/login', '/api/characters/templates', '/api/characters/select', '/api/logout'}
CANDIDATE_NAME = '1707120701'  # Local draft only: no availability or reservation claim.
HEADS = ((8569, 23017, 22176), (10719, 23938, 32736), (5624, 19848, 19008), (605, 21928, 24288))
STATS = ('str', 'dex', 'aim', 'luck')
TEMPLATES = [dict(type=i, str=4, dex=4, aim=4, luck=4, points=5) for i in range(4)]


def hashes():
    paths = set(ROOT.glob('gateway/*.py')) | set(ROOT.glob('web/*.js')) | set(ROOT.glob('web/*.css')) | {
        ROOT / 'web/index.html', Path(__file__).resolve(), SELECTION_HELPER, selection.HELPER, BASELINE}
    for directory in ('character-creation', 'character-name-policy'):
        paths.update(p for p in (ROOT / 'web' / directory).rglob('*') if p.is_file())
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def unchanged(source, head):
    require(hashes() == source and commit() == head, 'Source or commit changed during acceptance')


def templates(value):
    require(type(value) is dict and set(value) == {'status', 'templates'} and value['status'] == 'ready',
            'Template snapshot is not exactly ready')
    rows = value['templates']
    require(type(rows) is list and len(rows) == 4, 'Exactly four template rows required')
    for row, expected in zip(rows, TEMPLATES):
        require(type(row) is dict and set(row) == set(expected)
                and all(type(row[key]) is int for key in expected) and row == expected,
                'Actual templates differ from four verified 4-point attributes and 5-point budget')
    return copy.deepcopy(rows)  # Never persist raw03, unassigned tail or unknown fields.


def permitted_request(method, url, static, stage, owned, body=None, expected=None):
    try:
        parsed = urlsplit(url)
        if parsed.scheme != 'http' or parsed.netloc != '127.0.0.1:18800' or parsed.query or parsed.fragment:
            return False
        if method == 'GET':
            return parsed.path in READ_API or parsed.path in static and not parsed.path.startswith('/api')
        if method != 'POST' or type(body) is not dict:
            return False
        if parsed.path == '/api/login':
            return stage == 'login' and not owned and set(body) == {'select_character'} and body['select_character'] is True
        if parsed.path == '/api/logout':
            return owned and stage in ('logout', 'cleanup') and body == {}
        if parsed.path == '/api/characters/templates':
            return (owned and stage == 'templates' and selection.cancel_body(body)
                    and selection.cancel_body(expected) and body == expected)
        return (parsed.path == '/api/characters/select' and owned and stage == 'select'
                and selection.selection_body(body) and selection.selection_body(expected) and body == expected)
    except (ValueError, TypeError):
        return False


def audit_packets(counts, prepared=False, selected=False):
    counts = selection.counters({'packet_counts': counts})
    for key, count in counts.items():
        if key.startswith('manager:send:') and count:
            require(key in {'manager:send:0', 'manager:send:2'} |
                    ({'manager:send:3'} if prepared else set()) |
                    ({'manager:send:6'} if selected else set()), 'Unexpected Manager send')
        if key.startswith('manager:receive:') and count:
            require(key.rsplit(':', 1)[1] in {'0', '2', '3', '6', '7', '9', 'None'}, 'Unexpected Manager receive')
        if key.startswith('zone:') and not selected:
            require(count == 0, 'Zone activity before explicit selection')
    for direction in ('send', 'receive'):
        for opcode, expected in ((0, 1), (2, 1), (3, int(prepared)), (4, 0), (5, 0), (6, int(selected))):
            require(counts.get(f'manager:{direction}:{opcode}', 0) == expected, 'Manager opcode count differs')
    # T158 and T175-01 both observe one authentication-phase07 before00.
    # This is a bounded historical profile, not a claim about07 payload semantics.
    require(counts.get('manager:receive:7', 0) == 1, 'Exactly one authentication-phase07 required')
    require(counts.get('manager:receive:9', 0) <= 64, 'Queued09 bound exceeded')
    if selected:
        helper.audit_packets(counts, online=True)
    return counts


def public_state(state):
    row = selection.public_state(state)
    value = (state.get('character_selection') or {}).get('creation_templates')
    if value is not None:
        # Whitelist before validating, so even rejected snapshots cannot leak tails.
        row['creation_templates'] = {'status': value.get('status') if value.get('status') in
                                    ('loading', 'ready', 'unavailable') else 'unknown'}
        if value.get('status') == 'ready':
            row['creation_templates']['templates'] = templates(value)
    return row


def validate_waiting(state, epoch, retry, prepared=False, roster=None):
    require(selection.owned_context(state, epoch, retry) and state.get('phase') == 'selecting'
            and state.get('connected') is True and state.get('ready') is False,
            'Waiting session identity, phase or retry changed')
    require(state.get('world') is None and state.get('latest') == [], 'World exists before explicit selection')
    value = state.get('character_selection')
    summary = selection.public_selection(value)
    require(summary is not None and summary['epoch'] == epoch and summary['status'] == 'waiting'
            and summary['characters'] == [TARGET], 'Character list differs from protected target')
    require(roster is None or value['characters'] == roster, 'Full original character list changed')
    transport = state.get('transport', {})
    require(type(transport.get('manager_login_result')) is int and transport['manager_login_result'] in (1, 2)
            and type(transport.get('zone_connections')) is int and transport['zone_connections'] == 0,
            'Authentication or zero-Zone proof missing')
    audit_packets(selection.counters(state), prepared=prepared)
    if prepared:
        templates(value.get('creation_templates'))
    else:
        require(value.get('creation_templates') is None, 'Templates existed before deliberate preparation')
    return dict(epoch=epoch, selection_id=summary['selection_id'], slot=0, name=TARGET['name'])


def validate_cleanup_closed(state, epoch, retry):
    row = public_state(state)
    close = row['last_close']
    require(is_offline(state) and state['epoch'] == epoch + 1 and type(state.get('retry')) is int
            and state['retry'] == retry and close is not None and close['epoch'] == epoch
            and close['complete'] is True and len(close['roles']) == len(set(close['roles'])),
            'Cleanup requires matching complete close, not merely offline')
    return close


def cleanup_owned(opener, read_state, epoch, retry, record_request=None):
    """One cleanup only, no re-login. Root lease is necessary: GET/POST is not atomic."""
    current = read_state()
    if is_offline(current):
        return validate_cleanup_closed(current, epoch, retry)
    require(selection.owned_context(current, epoch, retry), 'Cleanup withheld: ownership context changed')
    if record_request:
        record_request('GET', '/api/config')
    with opener.open(ORIGIN + '/api/config', timeout=5) as response:
        token = json.load(response)['token']
    require(selection.owned_context(read_state(), epoch, retry), 'Cleanup withheld: context changed before dispatch')
    request = urllib.request.Request(ORIGIN + '/api/logout', data=b'{}', method='POST',
        headers={'Content-Type': 'application/json', 'X-Bridge-Token': token})
    if record_request:
        record_request('POST', '/api/logout')
    with opener.open(request, timeout=15) as response:
        response.read()
    token = request = None
    return validate_cleanup_closed(read_state(), epoch, retry)


def preview_candidates():
    directory = ROOT / 'web/character-creation'
    manifest = json.loads((directory / 'character-creation-preview.json').read_text())
    rows = manifest['candidates']
    require([(r['character_type'], r['avatar_head']) for r in rows] ==
            [(i, head) for i, heads in enumerate(HEADS) for head in heads], 'Preview manifest candidates changed')
    result = []
    for row in rows:
        filename = f"type{row['character_type']}-head{row['avatar_head']}-rgb565.png"
        require(row['images']['RGB565'] == filename, 'Unexpected preview filename')
        require(hashlib.sha256((directory / filename).read_bytes()).hexdigest() == manifest['output_sha256'][filename],
                'Generated preview differs from manifest')
        result.append({'type': row['character_type'], 'head': row['avatar_head'], 'file': filename, 'size': row['crop'][2:]})
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--allow-template-preparation', action='store_true')
    parser.add_argument('--loaded-source-digest')
    parser.add_argument('--output')
    parser.add_argument('--print-source-digest', action='store_true')
    args = parser.parse_args(argv)
    source = hashes()
    if args.print_source_digest:
        if args.exclusive_root_lease or args.allow_template_preparation or args.loaded_source_digest or args.output:
            parser.error('Offline digest mode cannot be combined with execution flags')
        print(digest(source))
        return 0
    if not (args.exclusive_root_lease and args.allow_template_preparation and args.output
            and args.loaded_source_digest == digest(source)):
        parser.error('Explicit root lease, preparation permission, fresh output and loaded source digest required')
    out = fresh_output(args.output)
    protected, candidates, head = selection.historical_assets(), preview_candidates(), commit()
    out.mkdir(parents=True, exist_ok=False)
    report = dict(tool='T175', status='running', actual_game_server=True, synthetic_events=False,
        started_utc=datetime.now(timezone.utc).isoformat(), source_sha256_start=source, commit_start=head,
        source_digest=digest(source), exclusive_root_lease_attested=True, loaded_source_attested_by_root=True,
        historical_asset_sha256=BASELINE_DIGEST, ended_offline=False, complete_close=False,
        steps=[], requests=[], responses=[], screenshots=[], previews=[], errors=[],
        limits=['Preparation only: no creation/deletion, movement, combat, purchases or asset management.',
                'Disk digest does not prove loaded code; root must freeze and attest the running gateway.',
                'Queued09 validation depends on frozen client/manager_notifications source plus bounded counters.',
                'Local Back only clears the draft: no original02 cancel/refresh or server-name reservation claim.',
                'T154 stable public asset comparison excludes natural volatile fields; no new SQL/serial proof.',
                'Lost ownership prevents cleanup; root must resolve any withheld or incomplete closure.'])
    stage, owned, epoch, retry, expected = 'preflight', False, None, None, None
    roster, choice, prepared = None, None, False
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
            require(type(current.get('retry')) is int and current['retry'] == retry, 'Authentication or transport retry changed')
        return row

    def wait_for(predicate):
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            current = state()
            require(type(current.get('retry')) is int and current['retry'] == retry, 'Retry while waiting')
            require(type(current.get('epoch')) is int and current['epoch'] in
                    ((epoch - 1, epoch) if stage == 'login' else (epoch,)), 'Epoch changed while waiting')
            require(current.get('phase') not in ('failed', 'reconnecting'), 'Session failed while waiting')
            if predicate(current):
                return current
            page.wait_for_timeout(100)
        raise helper.HarnessFailure('Authoritative state wait timed out')

    def lobby():
        current = state()
        require(validate_waiting(current, epoch, retry, prepared, roster) == choice, 'Selection identity changed')
        return current

    def ui_element(component, field):
        element = page.evaluate_handle('([component,field])=>window[component][field]', [component, field]).as_element()
        require(element is not None, 'Expected native DOM element missing')
        return element

    def no_submit():
        require(page.evaluate('''()=>{const u=characterCreationUI;return typeof u.onCreate==='undefined' &&
          u.submitButton.disabled===true && u.operation===null && u.createFlight===null}'''),
                'Production creation must remain unconnected and disabled')

    def screenshot(label, selector):
        lobby()
        no_submit()
        # Only fixed target roster, empty name or the fixed unsubmitted candidate.
        require(page.evaluate('(name)=>["",name].includes(characterCreationUI.nameInput.value)', CANDIDATE_NAME),
                'Unexpected candidate name before screenshot')
        path = out / (label + '.png')
        page.locator(selector).screenshot(path=str(path))
        report['screenshots'].append({'file': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})

    try:
        before = state()  # First network request; existing live sessions are never taken over.
        record('offline_before', before)
        require(is_offline(before), 'Existing session: refuse takeover')
        require(type(before.get('retry')) is int and before['retry'] >= 0, 'Invalid initial retry')
        retry, epoch = before['retry'], before['epoch'] + 1
        report['ended_offline'] = True
        from playwright.sync_api import sync_playwright
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(
            executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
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
                    require(not any(r['method'] == 'POST' and r['path'] == path for r in report['requests']),
                            'Repeated POST prohibited')
                    current = state()
                    if path == '/api/login':
                        require(is_offline(current) and current['epoch'] + 1 == epoch and current['retry'] == retry,
                                'Login precondition changed')
                        owned = True
                        report['ended_offline'] = False
                    else:
                        require(selection.owned_context(current, epoch, retry), 'Mutation ownership context changed')
                        if path in ('/api/characters/templates', '/api/characters/select'):
                            require(validate_waiting(current, epoch, retry, prepared, roster) == choice,
                                    'Mutation lobby identity changed')
                    report['requests'].append({'method': 'POST', 'path': path, 'stage': stage})
                    save()
                elif valid and path in READ_API:
                    report['requests'].append({'method': 'GET', 'path': path, 'stage': stage})
                if valid:
                    route.continue_()
                    return
            except Exception as error:
                report['errors'].append({'source': 'request_guard', **safe_error(error)})
            report['errors'].append({'source': 'blocked_request', 'stage': stage})
            route.abort()

        def response(received):
            path = urlsplit(received.url).path
            if path in READ_API | POST_API:
                report['responses'].append({'path': path, 'status': received.status, 'stage': stage})
            if received.status >= 400 and path != '/favicon.ico':
                report['errors'].append({'source': 'http_status', 'status': received.status, 'stage': stage})

        context.route('**/*', guard)
        context.route_web_socket('**/*', lambda ws: (report['errors'].append({'source': 'blocked_websocket'}), ws.close()))
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda error: report['errors'].append({'source': 'pageerror', **safe_error(error)}))
        page.on('response', response)
        page.goto(ORIGIN + '/')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI && !!window.characterCreationUI')
        no_submit()
        stage = 'login'
        page.locator('#character-login').click()
        current = wait_for(lambda s: s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        choice = validate_waiting(current, epoch, retry)
        roster = copy.deepcopy(current['character_selection']['characters'])  # Memory only, exact list equality later.
        page.wait_for_function('''([e,id])=>{const s=characterSelectionUI,c=characterCreationUI;return (
          s.visible&&s.valid&&s.epoch===e&&s.selection.selection_id===id&&s.confirmButton.disabled&&
          c.visible&&c.valid&&c.draft===null&&c.selectedSlot===null&&c.slots[0].input.disabled)}''',
          arg=[epoch, choice['selection_id']])
        record('waiting_before03', current)
        before09 = selection.counters(current).get('manager:receive:9', 0)
        screenshot('01-target-selection', '#character-selection .character-selection-panel')
        stage, expected = 'templates', {key: choice[key] for key in ('epoch', 'selection_id')}
        panel = page.locator('#character-creation')
        panel.locator('input[type="radio"][value="1"]').check()
        require(page.evaluate('characterCreationUI.selectedSlot===1'), 'Explicit empty slot1 selection failed')
        with page.expect_response(lambda r: urlsplit(r.url).path == '/api/characters/templates') as reply:
            ui_element('characterCreationUI', 'prepareButton').click()
        require(reply.value.status == 200, 'Template request failed')
        prepared = True
        current = wait_for(lambda s: (s.get('character_selection') or {}).get('creation_templates', {}).get('status') == 'ready')
        lobby()
        page.wait_for_function('characterCreationUI.draft!==null && characterCreationUI.templateStatus==="ready" && !characterCreationUI.templateFlight')
        no_submit()
        record('ready_after03', current)
        after09 = selection.counters(current).get('manager:receive:9', 0)
        require(after09 >= before09, 'Queued09 counters regressed')
        report['queued09'] = {'before03': before09, 'after03': after09,
                              'parser_source': 'gateway/manager_notifications.py', 'bounded_by': 64}
        # Reload only uses the ordinary read-only attach control; cache must avoid a second03/API POST.
        stage = 'reload_attach'
        page.reload()
        page.wait_for_function('!!window.worldPreview && !!window.characterCreationUI')
        page.locator('#live-refresh').click()
        page.wait_for_function('characterCreationUI.visible && characterCreationUI.templateStatus==="ready"')
        lobby()
        require(page.evaluate('characterCreationUI.draft===null && characterCreationUI.selectedSlot===null'), 'Reload restored an implicit draft')
        panel = page.locator('#character-creation')
        panel.locator('input[type="radio"][value="1"]').check()
        ui_element('characterCreationUI', 'prepareButton').click()
        page.wait_for_function('characterCreationUI.draft!==null')
        record('attached_same_cached_templates')
        stage = 'local_draft'
        for item in candidates:
            lobby()
            no_submit()
            panel.get_by_label('角色类型', exact=True).select_option(str(item['type']))
            require(page.evaluate('''()=>{const d=characterCreationUI.draft;return d.remaining===5&&
              d.name===''&&Object.values(d.attributes).every(v=>v===4)}'''), 'Type reset differs from real template')
            panel.get_by_label('外观候选', exact=True).select_option(str(item['head']))
            page.wait_for_function('''file=>{const i=characterCreationUI.previewImage;return i.complete&&
              i.naturalWidth>0&&i.currentSrc.endsWith(file)}''', arg=item['file'])
            metrics = panel.locator('.character-creation-preview img').evaluate('''i=>{const r=i.getBoundingClientRect(),p=i.parentElement.getBoundingClientRect();return {
              natural:[i.naturalWidth,i.naturalHeight],display:[r.width,r.height],inside:r.left>=p.left&&r.top>=p.top&&r.right<=p.right&&r.bottom<=p.bottom,
              imageRendering:getComputedStyle(i).imageRendering}}''')
            require(metrics['natural'] == item['size'] == metrics['display'] and metrics['inside']
                    and metrics['imageRendering'] == 'pixelated', 'Real preview missing, resized or clipped')
            require(page.evaluate('characterCreationUI.previewNote.textContent') == '', 'Preview reported unavailable')
            report['previews'].append({'type': item['type'], 'head': item['head'], **metrics})
            screenshot(f"02-preparation-type{item['type']}-head{item['head']}", '#character-creation .character-creation-panel')
        panel.get_by_label('角色类型', exact=True).select_option('0')
        require(panel.get_by_role('button', name='减少力量', exact=True).is_disabled(), 'Baseline decrement enabled')
        panel.get_by_role('button', name='增加力量', exact=True).click()
        panel.get_by_role('button', name='减少力量', exact=True).click()
        require(page.evaluate('characterCreationUI.draft.remaining===5 && characterCreationUI.draft.attributes.str===4'), 'Plus/minus did not restore baseline')
        for label in ('增加力量', '增加敏捷', '增加准确', '增加幸运', '增加力量'):
            panel.get_by_role('button', name=label, exact=True).click()
        require(page.evaluate('''()=>{const u=characterCreationUI;return u.draft.remaining===0&&
          JSON.stringify(u.draft.attributes)==='{"str":6,"dex":5,"aim":5,"luck":5}'&&
          Object.values(u.statControls).every(c=>c.plus.disabled)}'''), 'Point allocation or exhaustion guard differs')
        name_input = panel.get_by_label('角色名称', exact=True)
        name_input.fill(CANDIDATE_NAME)
        require(name_input.input_value() == CANDIDATE_NAME and name_input.get_attribute('aria-invalid') == 'false', 'Fixed local candidate rejected')
        no_submit()
        require('创建尚未开放' in panel.inner_text(), 'Missing unopened-creation notice')
        screenshot('03-unsubmitted-candidate', '#character-creation .character-creation-panel')
        ui_element('characterCreationUI', 'backButton').click()
        require(page.evaluate('characterCreationUI.draft===null && characterCreationUI.selectedSlot===null'), 'Local Back retained draft')
        record('local_back_no02_refresh', lobby())
        no_submit()
        stage, expected = 'select', choice
        page.locator('#character-selection input[type="radio"][value="0"]').check()
        require(page.evaluate('''()=>{const u=characterSelectionUI;return u.selectedSlot===0&&
          u.selectedName==='arlen1707'&&!u.confirmButton.disabled}'''), 'Explicit protected character selection failed')
        with page.expect_response(lambda r: urlsplit(r.url).path == '/api/characters/select') as reply:
            ui_element('characterSelectionUI', 'confirmButton').click()
        require(reply.value.status == 200, 'Existing character selection failed')
        online = wait_for(lambda s: s.get('ready') is True and s.get('phase') == 'online')
        page.wait_for_function('worldPreview.live.ready && gameplay.world?.pets_snapshot_complete && gameplay.world?.skills_snapshot_complete')
        row = record('selected_online', online)
        helper.validate_online(row, epoch)
        audit_packets(row['packet_counts'], prepared=True, selected=True)
        require(row['packet_counts'].get('manager:receive:9', 0) >= after09, 'Queued09 counter regressed after selection')
        require(row['manager_login_result'] in (1, 2) and row['zone_connections'] == 1 and row['character_selection'] is None,
                'Entry connection or selection cleanup differs')
        require(helper.stable_assets(row) == protected, 'Protected eight pets,31 items or gold changed')
        page.locator('#pet-pocket-grid button[data-slot="0"]').click()
        require(page.evaluate("gameplay.selectedPet==='1:0'"), 'Local pocket pet selection failed')
        path = out / '04-protected-pet-panel.png'
        page.locator('#pet-detail').locator('..').screenshot(path=str(path))
        report['screenshots'].append({'file': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        current = state()
        row = record('protected_before_logout', current)
        require(selection.owned_context(current, epoch, retry), 'Logout ownership changed')
        audit_packets(row['packet_counts'], prepared=True, selected=True)
        require(helper.stable_assets(row) == protected, 'Protected assets changed before logout')
        stage = 'logout'
        with page.expect_response(lambda r: urlsplit(r.url).path == '/api/logout') as reply:
            page.locator('#live-disconnect').click()
        require(reply.value.status == 200, 'Normal logout failed')
        ended = state()
        record('normal_logout', ended)
        audit_packets(selection.counters(ended), prepared=True, selected=True)
        report['last_close'] = selection.validate_closed(ended, epoch, True)
        report['complete_close'] = True
        report['ended_offline'] = True
        owned = False
        require([r['path'] for r in report['requests'] if r['method'] == 'POST'] ==
                ['/api/login', '/api/characters/templates', '/api/characters/select', '/api/logout'], 'Unexpected POST sequence')
        for label in ('login', 'reload_attach'):
            require(any(r['stage'] == label and r['path'] == '/api/events' and r['method'] == 'GET' for r in report['requests'])
                    and any(r['stage'] == label and r['path'] == '/api/events' and r['status'] == 200 for r in report['responses']),
                    'Actual SSE GET and200 missing')
        require(not report['errors'], 'Browser or request errors recorded')
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error=safe_error(error))
    finally:
        if owned:
            stage = 'cleanup'
            try:
                report['cleanup_attempted'] = True
                def cleanup_request(method, path):
                    report['requests'].append({'method': method, 'path': path, 'stage': 'cleanup'})
                    save()
                report['last_close'] = cleanup_owned(opener, state, epoch, retry, cleanup_request)
                report['complete_close'] = True
                report['ended_offline'] = True
                owned = False
            except BaseException as error:
                report['cleanup_error'] = safe_error(error)
                report['root_action_required'] = True
        for obj, method in ((browser, 'close'), (playwright, 'stop')):
            if obj:
                try:
                    getattr(obj, method)()
                except BaseException as error:
                    report['errors'].append({'source': 'browser_cleanup', **safe_error(error)})
        try:
            report['source_sha256_end'], report['commit_end'] = hashes(), commit()
            report['source_hashes_stable'] = report['source_sha256_end'] == source and report['commit_end'] == head
        except BaseException as error:
            report['source_hashes_stable'] = False
            report['source_collection_error'] = safe_error(error)
        if not report['source_hashes_stable'] or not report['ended_offline'] or not report['complete_close'] or report['errors']:
            report['status'] = 'failed'
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        save()
        print(json.dumps({key: report.get(key) for key in ('status', 'failed_stage', 'error', 'ended_offline', 'complete_close', 'source_hashes_stable')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
