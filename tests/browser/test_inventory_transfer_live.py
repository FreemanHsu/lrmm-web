"""T113 opt-in ordinary3704 live roundtrip; import and digest are offline.

Root must review, hold the exclusive game lease, and attest the loaded source.
Exactly one explicit 18->79 split1, then one 79->18 merge1 after confirmation.
Failure stops: no retry, fault injection, compensation, item use, movement or SQL.
Only this script's main entry may start a browser or access the gateway.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = 'http://127.0.0.1:18800'
TRANSFER = '/api/inventory/transfer'
GOLD = 4172224835
PURCHASE_REPORT = 'docs/evidence/t099-shop-purchase-live.json'
SQL_AFTER_REPORT = 'docs/evidence/t098-shop-purchase-after.json'
SQL_PURCHASE_SOURCE = 'var/t099-shop-purchase-live-approved/report.json'
ITEM_FIELDS = ('slot', 'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')
PET_FIELDS = ('storage', 'slot', 'resource', 'name', 'budget', 'sex', 'variant', 'record91', 'stats')
OP_FIELDS = ('kind', 'request_id', 'source_slot', 'target_slot', 'count', 'mode', 'status', 'epoch', 'prior_session')
BODY_FIELDS = {'epoch', 'request_id', 'source_slot', 'target_slot', 'count', 'expected_source', 'expected_target'}
ALLOWED_SEND = {'None', '100', '105', '131'}  # heartbeat, 64 entry, 69 ready, 83 transfer


def require(value, message):
    if not value:
        raise AssertionError(message)


def hashes():
    names = {p.relative_to(ROOT).as_posix() for pattern in ('gateway/*.py', 'web/*.js')
             for p in ROOT.glob(pattern)} | {
        'web/index.html', 'tests/browser/test_inventory_transfer_live.py',
        'docs/evidence/t063-selfheal-live.json', PURCHASE_REPORT, SQL_AFTER_REPORT}
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in sorted(names)}


def digest(source):
    return hashlib.sha256(json.dumps(source, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def safe_error(error):
    # Never persist arbitrary exception text, request headers, URLs or tokens.
    return {'type': type(error).__name__, **({'message': str(error)[:240]} if type(error) is AssertionError else {})}


def item(slot, count):
    return dict(slot=slot, item=3704, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def safe_item(record):
    return {key: record[key] for key in ITEM_FIELDS if key in record} if record is not None else None


def safe_operation(value):
    if not value:
        return None
    return {key: copy.deepcopy(value[key]) for key in OP_FIELDS if key in value} | {
        key: safe_item(value[key]) for key in ('item', 'target_item') if key in value and
        (value[key] is None or isinstance(value[key], dict))}


def inventory(world):
    return {section: {slot: safe_item(record) for slot, record in world['inventory'][section].items()}
            for section in ('pocket', 'equipment')}


def pets(world):
    # All decoded fields, including current HP/MP; exclude opaque record_hex/hash.
    return {key: {field: copy.deepcopy(pet[field]) for field in PET_FIELDS}
            for key, pet in world['pets'].items()}


def stable_pets(value):
    result = copy.deepcopy(value)
    for pet in result.values():
        pet['stats'] = [v for i, v in enumerate(pet['stats']) if i not in (10, 11)]
    return result


def stable_inventory(value):
    result = copy.deepcopy(value)
    for records in result.values():
        for record in records.values():
            record.pop('duration', None)  # Other old items may naturally tick; retain values in report.
    return result


def purchased_item():
    return {**item(17, 1), 'item': 806}


def purchase_pets(value):
    """T099 stores the same stable decoded fields with HP/MP already excluded."""
    return {key: {field: copy.deepcopy(pet[field]) for field in PET_FIELDS if field != 'stats'} |
            {'stats': copy.deepcopy(pet['stable_stats'])} for key, pet in value.items()}


def validate_baseline(history, purchase, sql, purchase_sha256):
    """Pure reconciliation of fixed archived evidence, never SQL execution.

    Serial protection is an assertion of the accepted T098 report, not a claim
    that the browser can observe serials. SQL rows are independently projected
    onto every comparable live inventory field before authorizing the baseline.
    """
    require(history['status'] == 'passed' and history['actual_game_server'] is True and
            history['ended_offline'] is True, 'Historical T063 evidence not accepted')
    old = history['before']['assets']
    require(len(old['items']) == 30 and len(old['pets']) == 8 and [3704, 0, 18, 986] in old['items'], 'Historical original30 baseline differs')
    require(purchase['status'] == 'passed' and purchase['actual_game_server'] is True and
            purchase['synthetic_events'] is False and purchase['ended_offline'] is True and
            purchase['one_new_purchase_only'] is True and purchase['source_hashes_stable'] is True and
            not purchase['errors'], 'Purchase evidence not real, stable, passed and offline')
    require(purchase['historical_assets'] == old and purchase['new_slot'] == 17 and
            purchase['9d_audit']['total'] == 1 and purchase['9d_audit']['no_intermediate_epoch_or_recovery'] is True,
            'Purchase is not exact one-item normal-session baseline')
    final = purchase['steps'][-1]
    require(final['step'] == 'final_normal_logout' and final['phase'] == 'offline' and
            final['connected'] is False and final['ready'] is False, 'Purchase final normal offline proof missing')
    before = next(row for row in purchase['steps'] if row['step'] == 'before_purchase')
    last = next(row for row in reversed(purchase['steps']) if row.get('assets') is not None)
    require(last['step'] == 'normal_relogin_persisted_assets_no_9d' and last['phase'] == 'online' and
            last['ready'] is True and last['connected'] is True and last['map'] == '111' and
            last['cell'] == [176, 116] and last['packet_counts'].get('zone:send:157', 0) == 0,
            'Purchase last asset observation is not normal relogin')
    expected = {'items': sorted(old['items'] + [[806, 0, 17, 1]]), 'pets': copy.deepcopy(old['pets'])}
    require(before['assets'] == old and before['gold'] == GOLD + 100 and last['assets'] == expected and
            last['gold'] == GOLD, 'Purchase original30/new806/gold projection differs')
    require(len(before['inventory']['pocket']) == 19 and len(before['inventory']['equipment']) == 11 and
            '17' not in before['inventory']['pocket'], 'Purchased slot was not originally empty')
    want = copy.deepcopy(before['inventory'])
    want['pocket']['17'] = purchased_item()
    require(stable_inventory(last['inventory']) == stable_inventory(want) and
            last['inventory']['pocket']['17'] == purchased_item(), 'Original30 fields changed or new806 not ordinary')
    require(last['pets'] == before['pets'], 'Purchase changed original decoded pets')
    require(last['inventory']['pocket']['18'] == item(18, 986) and
            '79' not in last['inventory']['pocket'], 'Archived fixed transfer slots unavailable')
    require(sql['status'] == 'passed' and sql['mode'] == 'after' and sql['read_only'] is True and
            sql['console_logged_out'] is True, 'SQLafter is not passed read-only after with console exited')
    require(sql['source_sha256_start'] == sql['source_sha256_end'] and
            sql['source_sha256_start'].get(SQL_PURCHASE_SOURCE) == purchase_sha256,
            'SQLafter source hash does not link exact archived purchase bytes')
    for key in ('offline_before', 'offline_before_assets', 'offline_after'):
        row = sql[key]
        require(row['phase'] == 'offline' and row['connected'] is False and row['ready'] is False,
                'SQLafter offline boundary proof missing')
    check = sql['verification']
    require(check['baseline_captured'] is False and check['protected_item_serials'] == 30 and
            check['protected_pet_serials'] == 8 and check['gold_before'] == GOLD + 100 and
            check['gold_after'] == GOLD and check['gold_spent'] == 100,
            'SQLafter original identity protection or gold verification differs')
    sql_assets = sql['assets']
    require(len(sql_assets['items']) == 31 and len(sql_assets['pets']) == 8 and sql_assets['gold'] == GOLD,
            'SQLafter31 items/8 pets/gold count differs')
    projected = {'pocket': {}, 'equipment': {}}
    for row in sql_assets['items']:
        require(row['id_idx'] == 1 and row['hero_order'] == 0 and row['socket_type'] in (0, 2),
                'SQLafter item owner or storage differs')
        section = projected['pocket' if row['socket_type'] == 0 else 'equipment']
        slot = row['socket_num']
        require(str(slot) not in section, 'SQLafter duplicate item slot')
        section[str(slot)] = dict(slot=slot, item=row['item_idx'], count=row['count'], option=row['opt'],
            option_level=row['opt_level'], duration=row['duration'], synergy=row['synergy'], synergy_level=row['synergy_level'])
    require(stable_inventory(projected) == stable_inventory(last['inventory']) and
            projected['pocket']['17'] == purchased_item() and projected['pocket']['18'] == item(18, 986),
            'SQLafter complete inventory projection differs from purchase last assets')
    sql_new = next(row for row in sql_assets['items'] if row['socket_type'] == 0 and row['socket_num'] == 17)
    require(check['new_item'] == sql_new and type(sql_new['serial']) is str and
            sql_new['serial'].isdigit() and int(sql_new['serial']) > 0, 'SQLafter purchased806 identity differs')
    require(all(row['id_idx'] == 1 and row['hero_order'] == 0 for row in sql_assets['pets']) and
            sorted([row['position'], row['hench_order'], row['monster_type']] for row in sql_assets['pets']) == expected['pets'],
            'SQLafter pet projection differs from original8')
    require(assets({'inventory': last['inventory'], 'pets': last['pets']}) == expected,
            'Purchase decoded records disagree with declared asset summary')
    return {'assets': expected, 'inventory': copy.deepcopy(last['inventory']),
            'pets': purchase_pets(last['pets']), 'gold': GOLD}


def assets(world):
    return {'pets': sorted([p['storage'], p['slot'], p['resource']] for p in world['pets'].values()),
            'items': sorted([d['item'], kind, int(slot), d['count']]
                            for name, kind in [('pocket', 0), ('equipment', 2)]
                            for slot, d in world['inventory'][name].items())}


def validate_post(path, body):
    if type(body) is not dict:
        return False
    if path in ('/api/login', '/api/logout'):
        return body == {}
    if path != TRANSFER or set(body) != BODY_FIELDS:
        return False
    if (type(body['epoch']) is not int or type(body['request_id']) is not str or
            re.fullmatch(r'[A-Za-z0-9_-]{1,80}', body['request_id']) is None or
            any(type(body[key]) is not int for key in ('source_slot', 'target_slot', 'count')) or
            body['count'] != 1):
        return False
    for key in ('expected_source', 'expected_target'):
        record = body[key]
        if record is not None and (type(record) is not dict or set(record) != set(ITEM_FIELDS) or
                                  any(type(v) is not int for v in record.values())):
            return False
    return ((body['source_slot'], body['target_slot']) == (18, 79) and
            body['expected_source'] == item(18, 986) and body['expected_target'] is None or
            (body['source_slot'], body['target_slot']) == (79, 18) and
            body['expected_source'] == item(79, 1) and body['expected_target'] == item(18, 985))


def authorized_transfer(body, stage, mode, epoch, bodies, completed):
    """Exact finite plan; an unknown operation never authorizes a replay/merge."""
    if mode not in ('split', 'merge') or not validate_post(TRANSFER, body):
        return False
    if stage == mode:
        return (mode not in bodies and body['epoch'] == epoch and
                body['source_slot'] == (18 if mode == 'split' else 79) and
                (mode == 'split' or 'split' in completed))
    if mode not in completed or mode not in bodies:
        return False
    if stage == mode + '_cache':
        return body == bodies[mode]
    if stage == mode + '_old_epoch':
        return body == {**bodies[mode], 'epoch': epoch - 1}
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--execute-transfer-roundtrip', action='store_true')
    parser.add_argument('--loaded-source-digest', help='Root attestation of actually loaded reviewed source')
    parser.add_argument('--output', help='New directory strictly beneath repository var/')
    parser.add_argument('--print-source-digest', action='store_true', help='Strictly offline; no browser, HTTP or output files')
    args = parser.parse_args()
    source = hashes()
    if args.print_source_digest:
        if args.execute_transfer_roundtrip or args.loaded_source_digest or args.output:
            parser.error('--print-source-digest must be used alone')
        print(digest(source))
        return 0
    if not args.execute_transfer_roundtrip or not args.output or args.loaded_source_digest != digest(source):
        parser.error('Explicit execution, new output and exact loaded-source attestation are required')
    out = (ROOT / args.output).resolve()
    var = (ROOT / 'var').resolve()
    if not out.is_relative_to(var) or out == var or out.exists():
        parser.error('--output must be a new child directory beneath repository var/')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), ended_offline=False,
                  loaded_source_attested_by_root=True, source_sha256=source, source_digest=digest(source),
                  steps=[], requests=[], events=[], screenshots=[], errors=[], completed_operations=[],
                  limits=['Root attestation is external; disk digest alone cannot identify a running gateway.',
                          'Historical assets are preconditions, never a substitute for live observations.',
                          'Full decoded item/pet fields are recorded; other item durations and pet HP/MP may tick naturally.',
                          'No item/pet serial is exposed by these packets; no SQL, original Windows or partial-fault validation.',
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
        row = dict(step=label, phase=current['phase'], epoch=current['epoch'], ready=current['ready'],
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
        after = {'18': item(18, 985), '79': item(79, 1)} if mode == 'split' else {'18': item(18, 986), '79': None}
        before = {str(body['source_slot']): body['expected_source'], str(body['target_slot']): body['expected_target']}
        for slot in (18, 79):
            require(any(e['type'] == 'inventory_delta' and e['epoch'] == operation_epochs[mode] and
                        pending['id'] < e['id'] < confirmed['id'] and e['slot'] == slot and
                        e['before'] == before[str(slot)] and e['item'] == after[str(slot)] for e in report['events']),
                    'Missing exact genuine85 before/after evidence for both slots')

    try:
        reference = json.loads((ROOT / 'docs/evidence/t063-selfheal-live.json').read_text())
        purchase = json.loads((ROOT / PURCHASE_REPORT).read_text())
        sql_after = json.loads((ROOT / SQL_AFTER_REPORT).read_text())
        archived = validate_baseline(reference, purchase, sql_after, source[PURCHASE_REPORT])
        expected = archived['assets']
        report['baseline_evidence'] = {'history': 'docs/evidence/t063-selfheal-live.json',
            'purchase': PURCHASE_REPORT, 'sql_after': SQL_AFTER_REPORT,
            'sql_linked_purchase_sha256': source[PURCHASE_REPORT],
            'assets': expected, 'gold': GOLD,
            'scope': 'Archived SQLafter validates prior purchase only; no transfer SQL validation performed'}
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
                            valid = valid and stage in ('login_initial', 'login_split', 'login_merged') and hashes() == source
                        elif parsed.path == '/api/logout':
                            valid = valid and stage in ('logout_split', 'logout_merged', 'logout_final')
                        elif parsed.path == TRANSFER:
                            valid = valid and authorized_transfer(body, stage, active_mode, epoch, bodies,
                                                                 report['completed_operations'])
                            if valid and stage == active_mode:
                                valid = hashes() == source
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
            require(assets(first['world']) == expected, 'Live8 pets/31 items do not match accepted purchase baseline')
            baseline, baseline_pets = inventory(first['world']), pets(first['world'])
            require(stable_inventory(baseline) == stable_inventory(archived['inventory']) and
                    stable_pets(baseline_pets) == archived['pets'], 'Live complete asset identities differ from accepted purchase baseline')
            require(len(baseline['pocket']) == 20 and len(baseline['equipment']) == 11, 'Expected20 pocket and11 equipment records')
            require(baseline['pocket'].get('18') == item(18, 986) and '79' not in baseline['pocket'], 'Fixed source18 or empty target79 unavailable')
            motion = next((m for m in first['latest'] if m['slot'] == 0), None)
            require(motion and motion['cell'] == [176, 116] and motion['target'] == [176, 116] and
                    motion.get('position_valid') is not False and not motion.get('position_requires_resync'), 'Stationary entry proof missing')
            record('before_split', 'original', 0)
            screenshot('01-before-split')
            for mode, src, dst, shape in [('split', 18, 79, 'split'), ('merge', 79, 18, 'original')]:
                active_mode = mode
                stage = mode + '_cancel'
                select(src, dst)
                screenshot(mode + '-local-choice')
                request_count = len(report['requests'])
                page.locator('#inventory-transfer-cancel').click()
                require(len(report['requests']) == request_count, 'Local cancel generated HTTP request')
                require(page.locator('#inventory-transfer-confirm').is_disabled(), 'Cancel retained actionable choice')
                record(mode + '_cancel_zero_request', 'original' if mode == 'split' else 'split', 0)
                select(src, dst)
                require(hashes() == source and not report['errors'], 'Source changed or browser error before transfer')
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
                logout('logout_split' if mode == 'split' else 'logout_merged', shape, 1)
                old_epoch = epoch
                stage = 'login_split' if mode == 'split' else 'login_merged'
                page.locator('#live-connect').click()
                report['ended_offline'] = False
                ready()
                epoch = state()['epoch']
                require(epoch > old_epoch, 'Normal relogin did not create new epoch')
                record(stage + '_persisted_no83', shape, 0)
                screenshot(mode + '-normal-relogin')
            logout('logout_final', 'original', 0)
            require([s['sends83'] for s in sessions] == [1, 1, 0], 'Expected exactly two83 in three normal sessions')
            read_events()
            require(len([e for e in report['events'] if e['type'] == 'phase' and e.get('phase') == 'online']) == 3, 'Unexpected number of online sessions')
            require(not any(e['type'] == 'phase' and e.get('phase') in ('reconnecting', 'failed', 'transitioning') for e in report['events']), 'Unexpected final server recovery or transition')
            require(len([r for r in report['requests'] if r['path'] == TRANSFER]) == 6, 'Expected two intents plus two exact cache and two old-epoch probes')
            require(hashes() == source and not report['errors'], 'Source instability or browser errors')
            report.update(status='passed', packet83_audit={'sessions': sessions, 'total': 2})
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
            report['source_sha256_end'] = hashes()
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


def stack_family_main():
    """Root opt-in319 representative, reusing current owned session and recovery."""
    from collections import Counter
    from live_owned_session import OwnedSession, source_hashes
    from test_equipment_enchant_live import Flow, EXTRA, ordinary
    from test_dye_item_live import assets as full_assets
    from test_pet_heal_live import complete, writes
    from inventory_transfer_profiles import transfer_capability
    from inventory_transfer import InventoryTransfer
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--material319',action='store_true')
    parser.add_argument('--self-check',action='store_true')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--gateway-pid',type=int)
    parser.add_argument('--output')
    a=parser.parse_args()
    if a.self_check:
        require(not a.execute and not a.gateway_pid and not a.output,'Offline self-check only')
        before={'18':dict(ordinary(18,319),count=3)}
        split={'18':dict(before['18'],count=2),'79':ordinary(79,319)}
        for source,target,pocket,after in ((18,79,before,split),(79,18,split,before)):
            op=InventoryTransfer('offline-stack',source,target,1,pocket)
            require(op.observe(after,source) is None and op.observe(after,target)=='confirmed','Dual85 transfer')
        print('T836 offline319 split1/merge1 dual-slot state checks passed');return 0
    require(a.material319 and a.execute and a.gateway_pid and a.gateway_pid>0 and a.output,'Explicit root lease/PID required')
    out=(ROOT/a.output).resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t836-stack-family-actual') and not out.exists(),'Fresh fixed output')
    out.mkdir()
    report=dict(status='running',actual_game_server=True,synthetic_events=False,ended_offline=False,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        gateway_pid_attested=a.gateway_pid,limits=['Only319 ordinary stack representative; not13 separate live samples.',
        'Exactly split18→79 one, then confirmed merge79→18 one; no retry/compensation/use/buy/movement.',
        'Only completed-state recovery/relogin, not pending cuts or original Windows.'])
    raw=ROOT/'var/transition-packets.ndjson';require(raw.is_file(),'Root capture required');offset=raw.stat().st_size
    class StackFlow(Flow):
        def transfer(self,source,target,label):
            before=self.check(self.x.state());pocket=before['world']['inventory']['pocket']
            src=copy.deepcopy(pocket[str(source)]);dst=copy.deepcopy(pocket.get(str(target)))
            require(src['item']==319 and src['count']==(3 if label=='split' else 1)
                    and (dst is None if label=='split' else dst==dict(ordinary(18,319),count=2)), 'Fresh exact319 sources')
            def preview():
                self.p.locator('#inventory-transfer-source').select_option(str(source))
                self.p.locator('#inventory-transfer-target').select_option(str(target))
                self.p.locator('#inventory-transfer-count').fill('1')
                self.p.wait_for_function('mode=>inventoryTransferUI.choice?.mode===mode',arg=label)
            self.cancel(label,preview,'#inventory-transfer-cancel');preview()
            before=self.snap('before_'+label);start=self.raw.stat().st_size
            body=dict(epoch=self.epoch,source_slot=source,target_slot=target,count=1,expected_source=src,expected_target=dst)
            self.x.click('#inventory-transfer-confirm','/api/inventory/transfer',body,fresh=True)
            after,op=self.result('inventory_operation',before,131,label+'_result')
            required=dict(kind='transfer',source_slot=source,target_slot=target,count=1,item=src,target_item=dst,mode=label)
            require(all(op.get(k)==v for k,v in required.items()),'Exact transfer authority differs')
            source_after=dict(src,count=src['count']-1) if src['count']>1 else None
            target_after=dict(dst or src,slot=target,count=(dst['count'] if dst else 0)+1)
            self.prove(label,start,slots={source:source_after,target:target_after})
            for slot,row in ((source,source_after),(target,target_after)):
                if row is None:del self.expected['inventory']['pocket'][str(slot)]
                else:self.expected['inventory']['pocket'][str(slot)]=row
            self.snap(label+'_confirmed',after)
            self.p.wait_for_function('id=>inventoryTransferUI.operation?.request_id===id && inventoryTransferUI.operation.status==="confirmed"',arg=op['request_id'])
            self.x.shot(label+'_confirmed')
            self.x.report.setdefault('completed_operations',[]).append(label);self.x.save()
        def run(self):
            self.p.goto(ORIGIN+'/',wait_until='domcontentloaded');self.p.wait_for_function('!!window.inventoryTransferUI')
            self.x.select_owned_character(2,'1707120702');s=self.x.wait(complete);self.epoch=s['epoch']
            self.expected=full_assets(s['world']);self.x.report['initial_assets']=copy.deepcopy(self.expected)
            self.snap('fresh_entry',s)
            require(s.get('inventory_transfer_capability')==transfer_capability()
                    and self.expected['inventory']['pocket'].get('18')==dict(ordinary(18,319),count=3)
                    and '79'not in self.expected['inventory']['pocket']
                    and writes(s)=={'zone:send:100':1,'zone:send:105':1},'Fresh representative stack/capability/entry required')
            self.x.panel('bag');self.transfer(18,79,'split');self.transfer(79,18,'merge')
            require(self.expected==self.x.report['initial_assets'],'Roundtrip full assets differ')
            self.recover();self.snap('final_assets');self.x.close()
            counts=dict(Counter(r['path']for r in self.x.report['requests']))
            require(counts=={'/api/login':2,'/api/characters/select':2,'/api/logout':2,
                            '/api/inventory/transfer':2,'/api/resync':1},'Fixed lifetime transfer budget')
            require(not self.x.report['errors'] and source_hashes(self.x.extra_sources)==self.x.source,'Source changed or browser error')
            self.x.report.update(status='observed_stack_family_roundtrip_requires_root_review',source_hashes_stable=True,action_budget=counts)
            self.x.save()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,report,
            extra_sources=tuple(EXTRA)+('tests/browser/test_inventory_transfer_live.py','tests/browser/test_equipment_enchant_live.py','docs/tasks/T836-stack-live.md'))
        flow=StackFlow(x,raw)
        try:flow.run()
        except Exception as e:
            report.update(status='failed',failure=safe_error(e))
            try:x.snapshot('failed_current');x.shot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:report.update(status='failed',cleanup_error=type(e).__name__)
            with raw.open('rb')as f:f.seek(offset);data=f.read()
            (out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest();x.save();browser.close()
    print(json.dumps({k:report.get(k)for k in ('status','failure','ended_offline','cleanup_error')}))
    return 0 if report['status'].startswith('observed_')and report['ended_offline']else 1


if __name__ == '__main__':
    import sys
    if '--material319' in sys.argv:
        sys.path.insert(0,str(ROOT/'gateway'))
        raise SystemExit(stack_family_main())
    raise SystemExit(main())
