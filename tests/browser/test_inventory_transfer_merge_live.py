"""T121 explicit one-merge after reviewed T118 recovery and T120 split save.

Import and preflight validators are offline. Only main may access the gateway.
No caller from T118, compensation, retries, purchases, use, moves or new split.
Root must separately review prior results, hold the lease and attest loaded code.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_inventory_transfer_save as save_check
sys.path.pop(0)
_spec = importlib.util.spec_from_file_location('t121_t113_pure', ROOT / 'tests/browser/test_inventory_transfer_live.py')
live = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(live)  # Import pure helpers only; never call live.main.
for _name in ('require', 'digest', 'safe_error', 'item', 'safe_item', 'safe_operation',
              'inventory', 'pets', 'stable_pets', 'stable_inventory', 'purchased_item',
              'assets', 'PET_FIELDS', 'ALLOWED_SEND', 'GOLD', 'ORIGIN', 'TRANSFER'):
    globals()[_name] = getattr(live, _name)
BASELINE_LIVE = ROOT / 'docs/evidence/t113-inventory-transfer-live/report.json'
BASELINE_SAVE = ROOT / 'docs/evidence/t113-inventory-transfer-save.json'
BASELINE_LIVE_SHA = '4e8c7b6d67899f84bfd8dcb954d9ebc20bfdd248f47c55b90514f6ef30a57322'


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def hashes(partial_path, split_path):
    paths = set(ROOT.glob('gateway/*.py')) | set(ROOT.glob('web/*.js')) | {
        ROOT / 'web/index.html', Path(__file__).resolve(),
        ROOT / 'tests/browser/test_inventory_transfer_live.py',
        ROOT / 'tests/browser/test_inventory_transfer_recovery.py',
        ROOT / 'tools/check_inventory_transfer_save.py',
        ROOT / 'tools/check_shop_purchase_save.py', ROOT / 'tools/check_inventory_save.py',
        BASELINE_LIVE, BASELINE_SAVE, Path(partial_path).resolve(), Path(split_path).resolve()}
    return {str(p): file_sha(p) for p in sorted(paths)}


def validate_post(path, body):
    return live.validate_post(path, body) and (path != TRANSFER or body['source_slot'] == 79)


def authorized_transfer(body, stage, mode, epoch, bodies, completed, old_request_id):
    if mode != 'merge' or not validate_post(TRANSFER, body) or body['request_id'] == old_request_id:
        return False
    if stage == 'merge':
        return not bodies and body['epoch'] == epoch
    if completed != ['merge'] or set(bodies) != {'merge'}:
        return False
    if stage == 'merge_cache':
        return body == bodies['merge']
    if stage == 'merge_old_epoch':
        return body == {**bodies['merge'], 'epoch': epoch - 1}
    return False


def verify_checkpoint(step, baseline, split):
    require(step.get('phase') == 'online' and step.get('ready') is True and
            step.get('connected') is True and step.get('assets_available') is True,
            'Complete real online checkpoint required')
    want = copy.deepcopy(baseline['inventory'])
    if split:
        want['pocket']['18'] = item(18, 985)
        want['pocket']['79'] = item(79, 1)
    require(stable_inventory(step['inventory']) == stable_inventory(want) and
            step['inventory']['pocket'].get('18') == want['pocket']['18'] and
            step['inventory']['pocket'].get('79') == want['pocket'].get('79') and
            step['inventory']['pocket'].get('17') == purchased_item(), 'Full protected inventory differs')
    require(len(step['pets']) == 8 and stable_pets(step['pets']) == stable_pets(baseline['pets']) and
            step['gold'] == GOLD and step['assets'] == assets(step), 'Complete pets/gold/assets differ')


def validate_preconditions(baseline_live, baseline_save, partial, split_save, partial_path, partial_sha):
    """Pure evidence validation; synthetic future fixtures belong only in unit tests."""
    # The caller pins the raw T113 live file. T120 also pins the SQL document canonically.
    save_check.validate_baseline(baseline_save)
    save_check.verify_assets(baseline_save['assets'], save_check.live_assets(baseline_live), baseline_save, 'merged')
    require(baseline_live.get('completed_operations') == ['split', 'merge'] and
            baseline_live.get('packet83_audit', {}).get('total') == 2, 'Fixed T113 normal roundtrip required')
    baseline = next(s for s in reversed(baseline_live['steps']) if s.get('inventory'))
    verify_checkpoint(baseline, baseline, False)
    require(partial.get('status') == 'passed' and partial.get('actual_game_server') is True and
            partial.get('synthetic_events') is False and partial.get('ended_offline') is True and
            partial.get('source_hashes_stable') is True and
            partial.get('source_sha256_start') == partial.get('source_sha256_end') and
            partial.get('http_gateway_offline_before') is True and
            partial.get('exclusive_root_lease_attested') is True and
            partial.get('boundary_failure') is None and partial.get('transfer_sends') == 1 and
            partial.get('final_layout') == '18x985_79x1_no_merge', 'Real passed source-only recovery required')
    source = partial['source_sha256_start']
    require(BASELINE_LIVE_SHA in source.values() and save_check.BASELINE_SHA256 in source.values(),
            'Partial report must bind exact fixed T113 baseline bytes')
    cut, prior = partial['cut'], partial['prior_intent_evidence']
    op = prior['operation']
    require(cut['source_observed'] is True and cut['target_observed'] is False and
            cut['opcode'] == 133 and cut['slot'] == 18 and cut['before'] == item(18, 986) and
            cut['item'] == item(18, 985) and cut['transfer_sends'] == 1 and
            cut['operation']['status'] == 'pending', 'Exact source85-only boundary required')
    require(prior['source_observed'] is True and prior['target_observed'] is False and
            prior['prior_session'] is True and prior['original_epoch'] == cut['epoch'] and
            op['kind'] == 'transfer' and op['mode'] == 'split' and op['status'] == 'unconfirmed' and
            op['request_id'] == cut['operation']['request_id'] == 't118-split-once' and
            op['source_slot'] == 18 and op['target_slot'] == 79 and op['count'] == 1 and
            op['item'] == item(18, 986) and op['target_item'] is None,
            'Old split intent must remain unconfirmed, never backfilled')
    audit = partial['packet83_audit']
    require(audit == dict(total=1, send_epochs=[cut['epoch']], type=0, source_slot=18, target_slot=79, count=1)
            and partial['send_epochs'] == [cut['epoch']] and partial['zone_sends'].get('131') == 1 and
            set(partial['zone_sends']) <= {'105', '131'}, 'Partial must send exactly one split83')
    labels = ['before_split', 'automatic_recovery_no_replay', 'normal_logout_split',
              'normal_relogin_split_persisted', 'before_final_logout_actual_state', 'final_offline']
    require([s['step'] for s in partial['steps']] == labels, 'Complete exact partial lifecycle required')
    for step in partial['steps']:
        if step['step'] in ('normal_logout_split', 'final_offline'):
            save_check.require_offline(step)
            require(step.get('assets_available') is False, 'Offline assets must not be manufactured')
        else:
            verify_checkpoint(step, baseline, step['step'] != 'before_split')
    require(partial['steps'][1]['epoch'] > cut['epoch'] and
            partial['steps'][0]['epoch'] == cut['epoch'] and
            partial['steps'][3]['epoch'] > partial['steps'][2]['epoch'], 'Recovery and normal relogin must be new epochs')
    require(all(step.get('operation') is None for step in partial['steps'][1:]),
            'New sessions must not revive the old split receipt')
    require(split_save.get('status') == 'passed' and split_save.get('tool') == 'T120' and
            split_save.get('state') == 'split' and split_save.get('read_only') is True and
            split_save.get('console_logged_out') is True and
            split_save.get('source_sha256_start') == split_save.get('source_sha256_end') and
            bool(split_save.get('source_sha256_start')) and
            split_save.get('input_sha256_start') == split_save.get('input_sha256_end') and
            split_save.get('input_sha256_start', {}).get(str(Path(partial_path).resolve())) == partial_sha and
            split_save['input_sha256_start'].get(str(BASELINE_SAVE)) == save_check.BASELINE_SHA256,
            'T120 split save must bind exact partial report and fixed baseline bytes')
    require(datetime.fromisoformat(split_save['observed_start_utc']) >= datetime.fromisoformat(partial['finished_utc']) and
            datetime.fromisoformat(split_save['observed_end_utc']) >= datetime.fromisoformat(split_save['observed_start_utc']),
            'Split save must follow completed partial normal logout')
    for key in ('offline_before', 'offline_before_assets', 'offline_after'):
        save_check.require_offline(split_save[key])
        require(split_save[key] == split_save['offline_before'], 'Split SQL offline epoch changed')
    expected = save_check.live_assets(partial)
    check = save_check.verify_assets(split_save['assets'], expected, baseline_save, 'split')
    require(split_save['verification'] == check and split_save['queries'] == save_check.DATA_QUERIES and
            split_save['schema_query'] == save_check.schema_query() and split_save['schema'] == baseline_save['schema'] and
            save_check.validate_schema(split_save['schema_numeric_rows']) == split_save['schema'] and
            save_check.canonical_sha(split_save['schema']) == split_save['schema_sha256'],
            'Split save complete reconciliation/schema differs')
    return dict(inventory=copy.deepcopy(baseline['inventory']), pets=copy.deepcopy(baseline['pets']),
                gold=GOLD, old_intent={key: copy.deepcopy(prior[key]) for key in
                    ('source_observed', 'target_observed', 'prior_session', 'original_epoch')} |
                {'operation': safe_operation(op), 'scope': 'T118 archived intent; remains unconfirmed'})


def preflight(partial_path, split_path):
    require(file_sha(BASELINE_LIVE) == BASELINE_LIVE_SHA and
            file_sha(BASELINE_SAVE) == save_check.BASELINE_SHA256, 'Fixed T113 archive bytes changed')
    reports = [json.loads(p.read_text()) for p in (BASELINE_LIVE, BASELINE_SAVE, partial_path, split_path)]
    expected_tools = {str(ROOT / 'tools' / name): file_sha(ROOT / 'tools' / name) for name in
                      ('check_inventory_transfer_save.py', 'check_shop_purchase_save.py', 'check_inventory_save.py')}
    require(reports[3].get('source_sha256_start') == expected_tools,
            'Split save must use the currently reviewed T120 helper sources')
    return validate_preconditions(*reports, partial_path, file_sha(partial_path))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--execute-one-merge', action='store_true')
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--partial-report', type=Path, required=True)
    parser.add_argument('--split-save', type=Path, required=True)
    parser.add_argument('--loaded-source-digest', help='Root attestation of actually loaded reviewed source')
    parser.add_argument('--output', help='New directory strictly beneath repository var/')
    parser.add_argument('--print-source-digest', action='store_true', help='Strictly offline; no browser, HTTP or output files')
    args = parser.parse_args(argv)
    partial_path, split_path = args.partial_report.resolve(), args.split_save.resolve()
    source = hashes(partial_path, split_path)
    archived = preflight(partial_path, split_path)
    require(hashes(partial_path, split_path) == source, 'Sources or evidence changed during preflight')
    if args.print_source_digest:
        if args.execute_one_merge or args.exclusive_root_lease or args.loaded_source_digest or args.output:
            parser.error('--print-source-digest accepts only the two required evidence paths')
        print(digest(source))
        return 0
    if not args.execute_one_merge or not args.exclusive_root_lease or not args.output or args.loaded_source_digest != digest(source):
        parser.error('Explicit execution, new output and exact loaded-source attestation are required')
    out = (ROOT / args.output).resolve()
    var = (ROOT / 'var').resolve()
    if not out.is_relative_to(var) or out == var or out.exists():
        parser.error('--output must be a new child directory beneath repository var/')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), ended_offline=False,
                  loaded_source_attested_by_root=True, exclusive_root_lease_attested=True,
                  tool='T121', prior_intent_evidence=archived['old_intent'],
                  partial_report_sha256=file_sha(partial_path), split_save_sha256=file_sha(split_path),
                  new_intent_after_known_split=True, source_sha256=source, source_digest=digest(source),
                  steps=[], requests=[], responses=[], events=[], screenshots=[], errors=[], completed_operations=[],
                  limits=['Root attestation is external; disk digest alone cannot identify a running gateway.',
                          'Historical assets are preconditions, never a substitute for live observations.',
                          'Full decoded item/pet fields are recorded; other item durations and pet HP/MP may tick naturally.',
                          'T120 validates pre-merge SQL only; this run needs a separate merged save check.',
                          'Normal relogin validates visible persistence only; failure never triggers compensation.'])
    stage, epoch, active_mode = 'initial', None, None
    baseline = baseline_pets = None
    bodies, receipts, operation_epochs, sessions = {}, {}, {}, []
    started = False
    page = browser = None
    log = ROOT / 'var/standalone-events.ndjson'
    offset = inode = None
    expected_409 = False
    rejection_seen = False

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    def state():
        with urllib.request.urlopen(ORIGIN + '/api/state', timeout=5) as response:
            return json.load(response)

    def read_events():
        if inode is None:
            return
        require(log.stat().st_ino == inode and log.stat().st_size >= offset, 'Event log replaced or truncated')
        rows = []
        with log.open('rb') as stream:
            stream.seek(offset)
            for line in stream:
                if not line.strip():
                    continue
                event = json.loads(line)
                kind = event.get('type')
                if kind not in ('phase', 'inventory', 'inventory_delta', 'inventory_operation', 'gold', 'pet', 'pet_snapshot', 'equipment_delta'):
                    continue
                row = {key: event[key] for key in ('type', 'id', 'epoch', 'bridge_ms') if key in event}
                if kind == 'phase':
                    row.update({key: event[key] for key in ('phase', 'retry') if key in event})
                elif kind == 'inventory_operation':
                    row['operation'] = safe_operation(event.get('operation'))
                elif kind == 'inventory_delta':
                    row.update(slot=event['slot'], item=safe_item(event['item']), before=safe_item(event['before']))
                elif kind == 'inventory':
                    row['inventory'] = inventory(event)
                elif kind == 'gold':
                    row['gold'] = event['gold']
                elif kind == 'pet':
                    row['pet'] = {key: copy.deepcopy(event['pet'][key]) for key in PET_FIELDS if key in event.get('pet', {})}
                elif kind == 'pet_snapshot':
                    row['complete'] = event.get('complete')
                elif kind == 'equipment_delta':
                    row.update({key: event[key] for key in ('scope', 'slot', 'actor', 'opcode', 'reason') if key in event})
                    row['item'] = safe_item(event.get('item'))
                rows.append(row)
        report['events'] = rows

    def record(label, expected_shape=None, sends=None):
        current = state()
        world = current.get('world')
        row = dict(step=label, observed_utc=datetime.now(timezone.utc).isoformat(), phase=current['phase'], epoch=current['epoch'], ready=current['ready'],
                   connected=current['connected'], packet_counts={k: v for k, v in current['packet_counts'].items()
                   if re.fullmatch(r'(?:zone|manager|login):(send|receive):(?:None|[0-9]+)', k)},
                   operation=safe_operation((world or {}).get('inventory_operation')),
                   assets_available=world is not None)
        if world:
            row.update(map=world['map'], cell=world['player']['cell'], gold=world['player']['gold'],
                       assets=assets(world), inventory=inventory(world), pets=pets(world))
        report['steps'].append(row)
        read_events()
        save()  # Persist exact visible assets before checking any invariant.
        if expected_shape is None:
            return current
        require(current['ready'] and current['phase'] == 'online' and current['connected'], 'Not ready/online')
        require(current['epoch'] == epoch, 'Unexpected epoch change; stop without retry')
        require(world['map'] == '111' and world['player']['name'] == 'arlen1707' and world['player']['cell'] == [176, 116], 'Wrong character, map or stationary cell')
        require(world['pets_snapshot_complete'] and world['skills_snapshot_complete'], 'Incomplete entry snapshot')
        require(world['player']['hp'] > 0 and world['player'].get('status') != 1, 'Character not alive')
        require(not current['pending'] and not world['combat']['target'] and not world['pickup_pending'], 'Motion, combat or pickup pending')
        require(not any((world.get(k) or {}).get('status') in ('pending', 'unconfirmed', 'conflict') and
                        not (world.get(k) or {}).get('prior_session') for k in
                        ('inventory_operation', 'shop_operation', 'skill_operation')), 'Another unresolved operation exists')
        require(world['player']['gold'] == GOLD, 'Gold changed')
        require(stable_pets(pets(world)) == stable_pets(baseline_pets), 'Original decoded pet identity/stats changed')
        want = copy.deepcopy(baseline)
        if expected_shape == 'split':
            want['pocket']['18'] = item(18, 985)
            want['pocket']['79'] = item(79, 1)
        require(stable_inventory(inventory(world)) == stable_inventory(want), 'Unexpected inventory field, quantity or slot change')
        require(world['inventory']['pocket']['18'] == want['pocket']['18'] and
                world['inventory']['pocket'].get('79') == want['pocket'].get('79'), 'Selected ordinary3704 fields changed')
        require(world['inventory']['pocket'].get('17') == purchased_item(), 'Protected purchased806 changed')
        require(sum(r['count'] for r in world['inventory']['pocket'].values() if r['item'] == 3704) ==
                sum(r['count'] for r in baseline['pocket'].values() if r['item'] == 3704), '3704 total changed')
        counted = current['packet_counts']
        require(not any(v for k, v in counted.items() if k.startswith('zone:send:') and k.rsplit(':', 1)[1] not in ALLOWED_SEND), 'Forbidden game send opcode')
        require(counted.get('zone:send:131', 0) == sends, 'Unexpected83 count in this session')
        require(not any(e['type'] == 'phase' and e.get('phase') in ('reconnecting', 'failed', 'transitioning') for e in report['events']), 'Unexpected server recovery or transition')
        require(not report['errors'], 'Browser error or blocked request')
        return current

    def screenshot(label):
        name = label + '.png'
        page.locator('#inventory-transfer-panel').screenshot(path=str(out / name))
        report['screenshots'].append(name)
        save()

    def audit_confirmation(mode):
        read_events()
        body = bodies[mode]
        own = [e for e in report['events'] if e['type'] == 'inventory_operation' and
               e['epoch'] == operation_epochs[mode] and (e.get('operation') or {}).get('request_id') == body['request_id']]
        pending = next((e for e in own if e['operation']['status'] == 'pending'), None)
        confirmed = next((e for e in own if e['operation']['status'] == 'confirmed'), None)
        require(pending is not None and confirmed is not None, 'Missing genuine pending/confirmed transfer events')
        require(not any(e['operation']['status'] not in ('pending', 'confirmed') for e in own), 'Transfer had non-success terminal state')
        after = {'18': item(18, 986), '79': None}
        before = {str(body['source_slot']): body['expected_source'], str(body['target_slot']): body['expected_target']}
        for slot in (18, 79):
            require(any(e['type'] == 'inventory_delta' and e['epoch'] == operation_epochs[mode] and
                        pending['id'] < e['id'] < confirmed['id'] and e['slot'] == slot and
                        e['before'] == before[str(slot)] and e['item'] == after[str(slot)] for e in report['events']),
                    'Missing exact genuine85 before/after evidence for both slots')

    try:
        baseline, baseline_pets = archived['inventory'], archived['pets']
        report['baseline_evidence'] = dict(t113_live=str(BASELINE_LIVE), t113_save=str(BASELINE_SAVE),
            partial_report=str(partial_path), split_save=str(split_path), gold=GOLD)
        report['commit'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        initial = record('initial_offline')
        require(initial['phase'] == 'offline' and not initial['connected'] and not initial['ready'], 'Must start offline under exclusive root lease')
        report['ended_offline'] = True
        inode, offset = log.stat().st_ino, log.stat().st_size
        # Lazy import keeps digest and import-only checks completely offline and dependency-free.
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
                headless=True, args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
            context = browser.new_context(viewport={'width': 1440, 'height': 1100}, service_workers='block')

            def guard(route):
                nonlocal started
                request = route.request
                parsed = urlsplit(request.url)
                valid = parsed.scheme + '://' + parsed.netloc == ORIGIN and not parsed.query and not parsed.fragment
                if request.method == 'GET':
                    valid = valid and (not parsed.path.startswith('/api/') or parsed.path in ('/api/config', '/api/state', '/api/events'))
                elif request.method == 'POST':
                    try:
                        body = request.post_data_json
                        valid = valid and validate_post(parsed.path, body)
                        prior = [r for r in report['requests'] if r['path'] == parsed.path and r['stage'] == stage]
                        valid = valid and not prior
                        if parsed.path == '/api/login':
                            valid = valid and stage in ('login_initial', 'login_merged') and hashes(partial_path, split_path) == source
                        elif parsed.path == '/api/logout':
                            valid = valid and stage in ('logout_merged', 'logout_final')
                        elif parsed.path == TRANSFER:
                            valid = valid and authorized_transfer(body, stage, active_mode, epoch, bodies,
                                                                 report['completed_operations'], archived['old_intent']['operation']['request_id'])
                            if valid and stage == active_mode:
                                valid = hashes(partial_path, split_path) == source
                                if valid:
                                    bodies[active_mode] = copy.deepcopy(body)
                                    operation_epochs[active_mode] = epoch
                        if valid:
                            report['requests'].append(dict(path=parsed.path, body=copy.deepcopy(body), stage=stage))
                            if parsed.path == '/api/login':
                                started = True  # Cleanup required even if HTTP reply/ready fails.
                                report['ended_offline'] = False
                            save()
                    except Exception:
                        valid = False
                else:
                    valid = False
                if valid:
                    route.continue_()
                else:
                    report['errors'].append(dict(source='request_guard', reason='Blocked request outside exact transfer plan'))
                    route.abort()

            def response(response):
                nonlocal rejection_seen
                path = urlsplit(response.url).path
                if path in (TRANSFER, '/api/login', '/api/logout'):
                    report['responses'].append(dict(path=path, stage=stage, status=response.status,
                        observed_utc=datetime.now(timezone.utc).isoformat()))
                    save()
                if response.status >= 400 and path != '/favicon.ico':
                    if expected_409 and path == TRANSFER and response.status == 409:
                        rejection_seen = True
                    else:
                        report['errors'].append(dict(source='http', status=response.status,
                            path=path if path in (TRANSFER, '/api/login', '/api/logout') else '[asset]'))

            context.route('**/*', guard)
            context.route_web_socket('**/*', lambda ws: (report['errors'].append({'source': 'unexpected_websocket'}), ws.close()))
            page = context.new_page()
            report['browser'] = browser.version
            page.set_default_timeout(15000)
            page.on('pageerror', lambda error: report['errors'].append({'source': 'pageerror', **safe_error(error)}))
            page.on('response', response)
            page.goto(ORIGIN + '/')
            page.wait_for_function('!!window.inventoryTransferUI && !!window.gameplay && !!window.worldPreview')

            def ready():
                page.wait_for_function('worldPreview.live.ready && gameplay.world?.pets_snapshot_complete && gameplay.world?.skills_snapshot_complete', timeout=45000)

            def select(source_slot, target_slot):
                page.select_option('#inventory-transfer-source', str(source_slot))
                page.select_option('#inventory-transfer-target', str(target_slot))
                page.locator('#inventory-transfer-count').fill('1')
                require(page.locator('#inventory-transfer-confirm').is_enabled(), 'Exact transfer selection unavailable')

            def logout(label, shape, sends):
                nonlocal stage
                record('before_' + label, shape, sends)
                stage = label
                page.evaluate("document.getElementById('live-disconnect').onclick()")
                ended = record(label)
                require(ended['phase'] == 'offline' and not ended['connected'] and not ended['ready'], 'Normal logout failed')
                require(ended['packet_counts'].get('zone:send:131', 0) == sends, '83 changed during logout')
                sessions.append(dict(epoch=epoch, sends83=sends))
                report['ended_offline'] = True

            stage = 'login_initial'
            page.locator('#live-connect').click()
            ready()
            first = state()
            epoch = first['epoch']
            # Record first live assets even if historical/precondition comparison fails.
            record('first_live_snapshot')
            verify_checkpoint(report['steps'][-1], archived, True)
            motion = next((m for m in first['latest'] if m['slot'] == 0), None)
            require(motion and motion['cell'] == [176, 116] and motion['target'] == [176, 116] and
                    motion.get('position_valid') is not False and not motion.get('position_requires_resync'), 'Stationary entry proof missing')
            record('before_merge', 'split', 0)
            screenshot('01-before-merge')
            for mode, src, dst, shape in [('merge', 79, 18, 'original')]:
                active_mode = mode
                stage = mode + '_cancel'
                select(src, dst)
                screenshot(mode + '-local-choice')
                request_count = len(report['requests'])
                page.locator('#inventory-transfer-cancel').click()
                require(len(report['requests']) == request_count, 'Local cancel generated HTTP request')
                require(page.locator('#inventory-transfer-confirm').is_disabled(), 'Cancel retained actionable choice')
                record(mode + '_cancel_zero_request', 'split', 0)
                select(src, dst)
                require(hashes(partial_path, split_path) == source and not report['errors'], 'Source changed or browser error before transfer')
                stage = mode
                page.locator('#inventory-transfer-confirm').click()  # Exactly one new intent per mode.
                page.wait_for_function('inventoryTransferUI.operation?.status && inventoryTransferUI.operation.status!=="pending"', timeout=15000)
                ui = page.evaluate('inventoryTransferUI.operation')
                require(mode in bodies and ui['request_id'] == bodies[mode]['request_id'] and
                        ui['status'] == 'confirmed' and not ui.get('prior_session'), 'Transfer not confirmed; stop without retry or compensation')
                confirmed = record(mode + '_confirmed', shape, 1)
                op = confirmed['world']['inventory_operation']
                require(safe_operation(ui) == safe_operation(op) and op['mode'] == mode, 'UI and authority transfer receipts differ')
                audit_confirmation(mode)
                receipts[mode] = copy.deepcopy(op)
                report['completed_operations'].append(mode)
                save()
                screenshot(mode + '-confirmed')
                stage = mode + '_cache'
                cached = page.evaluate('body=>worldPreview.live.post("/api/inventory/transfer",body)', bodies[mode])
                require(cached == receipts[mode], 'Same-ID cached receipt differs')
                record(stage + '_no83', shape, 1)
                stage = mode + '_old_epoch'
                expected_409, rejection_seen = True, False
                rejected = page.evaluate('''async body=>{try{await worldPreview.live.post('/api/inventory/transfer',body);return false}catch(e){return e.serverRejected===true}}''', {**bodies[mode], 'epoch': epoch - 1})
                expected_409 = False
                require(rejected and rejection_seen, 'Old epoch not explicitly409 rejected')
                record(stage + '_no83', shape, 1)
                stage = mode + '_refresh'
                page.evaluate('worldPreview.live.refresh()')
                ready()
                record(stage + '_no83', shape, 1)
                require(page.evaluate('inventoryTransferUI.operation.status') == 'confirmed', 'Read refresh lost confirmed receipt')
                logout('logout_merged', shape, 1)
                old_epoch = epoch
                stage = 'login_merged'
                page.locator('#live-connect').click()
                report['ended_offline'] = False
                ready()
                epoch = state()['epoch']
                require(epoch > old_epoch, 'Normal relogin did not create new epoch')
                record(stage + '_persisted_no83', shape, 0)
                screenshot(mode + '-normal-relogin')
            logout('logout_final', 'original', 0)
            require([s['sends83'] for s in sessions] == [1, 0], 'Expected exactly one83 in two normal sessions')
            read_events()
            require(len([e for e in report['events'] if e['type'] == 'phase' and e.get('phase') == 'online']) == 2, 'Unexpected number of online sessions')
            require(not any(e['type'] == 'phase' and e.get('phase') in ('reconnecting', 'failed', 'transitioning') for e in report['events']), 'Unexpected final server recovery or transition')
            require(len([r for r in report['requests'] if r['path'] == TRANSFER]) == 3, 'Expected one intent plus one exact cache and one old-epoch probe')
            require(hashes(partial_path, split_path) == source and not report['errors'], 'Source instability or browser errors')
            report.update(status='passed', packet83_audit={'sessions': sessions, 'total': 1})
    except BaseException as error:
        report.update(status='failed', error=safe_error(error), failed_stage=stage)
    finally:
        # Normal logout only, never a transfer fallback. Preserve visible assets first.
        if started and not report['ended_offline']:
            try:
                record('failure_before_normal_cleanup')
            except Exception as error:
                report['cleanup_snapshot_error'] = safe_error(error)
            try:
                with urllib.request.urlopen(ORIGIN + '/api/config', timeout=5) as response:
                    token = json.load(response)['token']
                request = urllib.request.Request(ORIGIN + '/api/logout', data=b'{}', method='POST',
                    headers={'Content-Type': 'application/json', 'X-Bridge-Token': token})
                report['requests'].append(dict(path='/api/logout', body={}, stage='failure_normal_cleanup'))
                with urllib.request.urlopen(request, timeout=15) as response:
                    response.read()
                token = None
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    ended = state()
                    if ended['phase'] == 'offline' and not ended['connected'] and not ended['ready']:
                        report['ended_offline'] = True
                        break
                    time.sleep(.1)
                record('failure_after_normal_cleanup')
            except Exception as error:
                report['cleanup_error'] = safe_error(error)
        if browser:
            try:
                browser.close()
            except Exception:
                pass
        try:
            read_events()
        except Exception as error:
            report.update(status='failed', event_collection_error=safe_error(error))
        try:
            report['source_sha256_end'] = hashes(partial_path, split_path)
            report['source_hashes_stable'] = source == report['source_sha256_end']
        except Exception as error:
            report['source_hashes_stable'] = False
            report['source_collection_error'] = safe_error(error)
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        if not report['source_hashes_stable'] or not report['ended_offline']:
            report['status'] = 'failed'
        save()
        print(json.dumps({k: report.get(k) for k in ('status', 'ended_offline', 'source_hashes_stable', 'completed_operations', 'failed_stage', 'error')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
