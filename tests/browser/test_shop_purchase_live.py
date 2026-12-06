"""T099 opt-in ONE normal live 806 purchase. Inert on import; never auto-retry.

Root must review this script, own the exclusive game lease, and attest that the
loaded gateway matches --loaded-source-digest. No movement, fault, use, sale,
other economic action, SQL, or partial-cut experiment. --help and
--print-source-digest are strictly offline and do not create output files.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from test_selfheal_live import assets
from test_selfheal_visual_live import ORIGIN, force_own_logout, state

ROOT = Path(__file__).resolve().parents[2]
GOLD = 4172224935
BUY = {'kind': 2, 'resource': 806, 'base_price': 100, 'tax_ratio': 100,
       'quantity': 1, 'total': 100}
CAP = {'item': 806, 'quantity': 1, 'base_price': 100, 'tax_ratio': 100, 'total': 100}
POST_FIELDS = {
    '/api/login': set(), '/api/logout': set(),
    '/api/shop/open': {'epoch', 'request_id', 'npc_key', 'expected_resource'},
    '/api/shop/close': {'epoch', 'request_id'},
    '/api/shop/buy-one': {'epoch', 'request_id', 'npc_key', 'expected_resource', 'revision', 'slot', 'expected'},
}
ALLOWED_SEND = {'None', '100', '105', '155', '157'}  # heartbeat,64,69,9B,9D
OP_FIELDS = ('kind', 'request_id', 'item', 'quantity', 'total_price', 'gold_before',
             'expected_gold_after', 'inventory_observed', 'gold_observed', 'gold_received',
             'slot', 'status', 'epoch', 'prior_session', 'npc_key', 'npc_resource',
             'catalog_revision', 'catalog_slot')
SOURCE_FILES = sorted({p.relative_to(ROOT).as_posix()
                       for pattern in ('gateway/*.py', 'web/*.js') for p in ROOT.glob(pattern)} | {
    'web/index.html', 'tests/browser/test_shop_purchase_live.py',
    'tests/browser/test_selfheal_live.py', 'tests/browser/test_selfheal_visual_live.py',
    'docs/evidence/t063-selfheal-live.json', 'docs/evidence/t090-shop-catalog-live.json'})


def require(value, message):
    if not value:
        raise AssertionError(message)


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCE_FILES}


def digest(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def safe_error(error):
    # Never include arbitrary exception strings, URLs, headers or authentication.
    result = {'type': type(error).__name__}
    if type(error) is AssertionError:
        # All assertions in this script use fixed diagnostic strings.
        result['message'] = str(error)[:240]
    return result


def operation(value):
    return {key: value[key] for key in OP_FIELDS if key in value} if value else None


def pet_assets(world):
    # All decoded stable fields. HP/MP can naturally regenerate and are not identity.
    # Raw hashes/opaque tails are not permanent serials and are not asserted stable.
    return {key: {field: copy.deepcopy(pet[field]) for field in
                  ('storage', 'slot', 'resource', 'name', 'budget', 'sex', 'variant', 'record91')}
            | {'stable_stats': [v for i, v in enumerate(pet['stats']) if i not in (10, 11)]}
            for key, pet in world['pets'].items()}


def stable_inventory(inventory, original):
    """Old item duration may tick naturally; preserve every other record field.

    Newly added records retain duration in the comparison, so the purchased
    ordinary 806 must still have exactly zero duration.
    """
    result = copy.deepcopy(inventory)
    for section, records in result.items():
        for slot, record in records.items():
            if slot in original.get(section, {}):
                record.pop('duration', None)
    return result


def validate_post(path, body):
    if type(body) is not dict or path not in POST_FIELDS or set(body) != POST_FIELDS[path]:
        return False
    if path in ('/api/login', '/api/logout'):
        return True
    if (type(body['epoch']) is not int or type(body['request_id']) is not str
            or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', body['request_id']) is None):
        return False
    if path == '/api/shop/close':
        return True
    if (type(body['expected_resource']) is not int or body['expected_resource'] != 66
            or type(body['npc_key']) is not str or not re.fullmatch(r'5:(0|[1-9][0-9]?)', body['npc_key'])
            or int(body['npc_key'][2:]) > 63):
        return False
    if path == '/api/shop/open':
        return True
    return (type(body['revision']) is int and body['revision'] > 0
            and type(body['slot']) is int and 0 <= body['slot'] < 100
            and type(body['expected']) is dict and body['expected'] == BUY
            and all(type(v) is int for v in body['expected'].values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', help='New directory strictly beneath repository var/')
    parser.add_argument('--execute-one-purchase', action='store_true', help='Explicit root-only live execution opt-in')
    parser.add_argument('--loaded-source-digest', help='Root attestation of the actually loaded reviewed source bundle')
    parser.add_argument('--print-source-digest', action='store_true', help='Offline only; print current disk source digest and exit')
    args = parser.parse_args()
    source = hashes()
    if args.print_source_digest:
        print(digest(source))
        return
    require(args.execute_one_purchase and args.output, 'Explicit live opt-in and new output are required')
    require(args.loaded_source_digest == digest(source), 'Loaded source attestation does not match current reviewed disk bundle')
    out = (ROOT / args.output).resolve()
    require(out.is_relative_to(ROOT / 'var') and out != ROOT / 'var', 'Output must be a new var subdirectory')
    out.mkdir(parents=True, exist_ok=False)
    report = {'status': 'running', 'actual_game_server': True, 'synthetic_events': False,
              'one_new_purchase_only': True, 'ended_offline': False, 'requests': [], 'steps': [],
              'events': [], 'errors': [], 'source_sha256': source, 'source_digest': digest(source),
              'loaded_source_attested_by_root': True,
              'limits': ['Only normal resource66/map111/806 quantity1 total100; no partial fault or use/sale',
                         'T063/T090 historical asset references cover all slots/types/counts, not full SQL serials',
                         'Original inventory stable fields compared excluding naturally ticking duration; new806 duration must be zero',
                         'Decoded stable pet fields compared; pet HP/MP and opaque raw tails not identity',
                         '85/BE double evidence plus normal relogin are not SQL serial/persistence proof',
                         'No Windows comparison; loaded code attestation is external root responsibility']}
    log = ROOT / 'var/standalone-events.ndjson'
    offset = inode = None
    started = False
    epoch = None
    purchase_epoch = None
    buy_body = None
    open_body = None
    new_slot = None
    stage = 'idle'
    baseline = None
    baseline_pets = None
    expected_http_rejection = False
    rejection_status = None

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    def counts(current):
        result = {k: v for k, v in current['packet_counts'].items() if k.startswith('zone:send:')}
        require(not any(v for k, v in result.items() if k.rsplit(':', 1)[1] not in ALLOWED_SEND), 'Forbidden game send opcode')
        require(result.get('zone:send:157', 0) <= 1, 'More than one 9D in a session')
        return result

    def read_events():
        if inode is None:
            return
        require(log.stat().st_ino == inode and log.stat().st_size >= offset, 'Event log replaced or truncated')
        result = []
        with log.open('rb') as stream:
            stream.seek(offset)
            for line in stream:
                if not line.strip():
                    continue
                event = json.loads(line)
                kind = event.get('type')
                fields = {'phase': ('phase', 'retry'), 'gold': ('gold',),
                          'inventory_delta': ('slot', 'item', 'before'),
                          'shop_operation': (), 'shop_notice': ('mode', 'npc', 'status')}.get(kind)
                if fields is None:
                    continue
                row = {k: event[k] for k in ('type', 'id', 'epoch', 'bridge_ms', *fields) if k in event}
                if kind == 'shop_operation':
                    row['operation'] = operation(event.get('operation'))
                result.append(row)
        report['events'] = result

    def record(label, ready=True, purchased=False, expected_9d=None):
        current = state()
        world = current.get('world')
        row = {'step': label, 'phase': current['phase'], 'epoch': current['epoch'],
               'ready': current['ready'], 'connected': current['connected'],
               'packet_counts': {k: v for k, v in current['packet_counts'].items() if k.startswith('zone:')},
               'operation': operation((world or {}).get('shop_operation'))}
        if world:
            row.update(map=world['map'], cell=world['player']['cell'], gold=world['player']['gold'],
                       assets=assets(world), inventory=copy.deepcopy(world['inventory']), pets=pet_assets(world))
        report['steps'].append(row)
        save()  # Save authoritative observations even when an invariant subsequently fails.
        counted = counts(current)
        if expected_9d is not None:
            require(counted.get('zone:send:157', 0) == expected_9d, 'Unexpected 9D count')
        if ready:
            require(current['ready'] and current['phase'] == 'online', 'Not ready/online')
            require(current['epoch'] == epoch, 'Unexpected session/epoch change; never retry purchase')
            require(world['map'] == '111' and world['player']['name'] == 'arlen1707', 'Wrong map or character')
            require(world['player']['cell'] == [176, 116], 'Fixed entry location changed; no movement allowed')
            require(world['pets_snapshot_complete'] and world['skills_snapshot_complete'], 'Incomplete snapshot')
            require(world['player']['hp'] > 0 and world['player'].get('status') != 1, 'Not alive')
            require(not current['pending'] and not world['combat']['target'] and not world['pickup_pending'], 'Unexpected pending motion/combat/pickup')
            require(not any((world.get(k) or {}).get('status') == 'pending' for k in ('inventory_operation', 'skill_operation')), 'Another economic action is pending')
            require(world['player']['gold'] == GOLD - (100 if purchased else 0), 'Gold differs from fixed baseline/postcondition')
            if baseline is not None:
                require(pet_assets(world) == baseline_pets, 'Original pets changed')
                want = copy.deepcopy(baseline)
                if purchased:
                    require(new_slot is not None and str(new_slot) not in want['pocket'], 'New slot was not empty')
                    want['pocket'][str(new_slot)] = {'slot': new_slot, 'item': 806, 'count': 1,
                        'option': 0, 'option_level': 0, 'duration': 0, 'synergy': 0, 'synergy_level': 0}
                require(stable_inventory(world['inventory'], baseline) == stable_inventory(want, baseline),
                        'Original inventory changed or unexpected new asset')
        return current

    try:
        reference = json.loads((ROOT / 'docs/evidence/t063-selfheal-live.json').read_text())
        t090 = json.loads((ROOT / 'docs/evidence/t090-shop-catalog-live.json').read_text())
        expected = reference['before']['assets']
        require(reference['status'] == 'passed' and t090['status'] == 'passed' and t090['ended_offline'], 'Historical baseline not accepted')
        require(len(expected['pets']) == 8 and len(expected['items']) == 30 and [3704, 0, 18, 986] in expected['items'], 'Fixed historical asset baseline changed')
        require(all(row['assets'] == expected and row['gold'] == GOLD for row in t090['steps'] if row.get('assets') is not None), 'T090 asset/gold baseline mismatch')
        report['historical_assets'] = expected
        report['commit'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        initial = state()
        require(initial['phase'] == 'offline' and not initial['connected'] and not initial['ready'], 'Must start offline with exclusive root lease')
        cap = initial.get('shop_capabilities', {}).get('66', {})
        require(cap.get('open') is True and cap.get('map') == '111' and cap.get('buy_one') == CAP, 'Loaded gateway lacks exact reviewed buy capability')
        offset, inode = log.stat().st_size, log.stat().st_ino
        save()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True)
            try:
                report['browser'] = browser.version
                page = browser.new_page(viewport={'width': 1440, 'height': 1100}, service_workers='block')
                page.set_default_timeout(15000)
                page.on('pageerror', lambda error: report['errors'].append({'source': 'pageerror', **safe_error(error)}))

                def guard(route):
                    nonlocal buy_body, open_body
                    request = route.request
                    parsed = urlsplit(request.url)
                    valid = parsed.scheme + '://' + parsed.netloc == ORIGIN and not parsed.query and not parsed.fragment
                    if request.method == 'GET':
                        valid = valid and (not parsed.path.startswith('/api/') or parsed.path in ('/api/config', '/api/state', '/api/events'))
                    elif request.method == 'POST':
                        try:
                            body = request.post_data_json
                            valid = valid and validate_post(parsed.path, body)
                            prior = [r for r in report['requests'] if r['path'] == parsed.path]
                            if parsed.path == '/api/login':
                                valid = valid and stage in ('login', 'relogin') and len(prior) < 2
                            elif parsed.path == '/api/logout':
                                valid = valid and stage in ('logout', 'final_logout') and len(prior) < 2
                            elif parsed.path == '/api/shop/open':
                                valid = valid and stage == 'open' and not prior and body['epoch'] == epoch
                                if valid:
                                    open_body = copy.deepcopy(body)
                            elif parsed.path == '/api/shop/close':
                                valid = valid and stage == 'close' and not prior and body == {'epoch': epoch, 'request_id': open_body['request_id']}
                            elif parsed.path == '/api/shop/buy-one':
                                if stage == 'buy':
                                    valid = valid and not prior and body['epoch'] == epoch and body['npc_key'] == open_body['npc_key'] and body['revision'] == selected_catalog['revision'] and body['slot'] == selected_row['slot']
                                    if valid:
                                        buy_body = copy.deepcopy(body)
                                elif stage == 'cache':
                                    valid = valid and len(prior) == 1 and body == buy_body
                                elif stage == 'old_epoch':
                                    valid = valid and len(prior) == 2 and body == {**buy_body, 'epoch': buy_body['epoch'] - 1}
                                else:
                                    valid = False
                            if valid:
                                report['requests'].append({'path': parsed.path, 'body': copy.deepcopy(body), 'stage': stage})
                                save()
                        except Exception:
                            valid = False
                    else:
                        valid = False
                    if not valid:
                        report['errors'].append({'source': 'request_guard', 'reason': 'Blocked request outside exact one-purchase plan'})
                        route.abort()
                    else:
                        route.continue_()

                def response(response):
                    nonlocal rejection_status
                    path = urlsplit(response.url).path
                    if response.status >= 400 and path != '/favicon.ico':
                        if expected_http_rejection and path == '/api/shop/buy-one' and response.status == 409:
                            rejection_status = 409
                        else:
                            report['errors'].append({'source': 'http', 'status': response.status, 'path': path if path in POST_FIELDS else '[asset]'})

                page.on('response', response)
                page.route('**/*', guard)
                page.goto(ORIGIN + '/')
                page.wait_for_function('!!window.worldPreview && !!window.shopUI && !!window.gameplay')

                def ready():
                    page.wait_for_function('worldPreview.live.ready && gameplay.world?.pets_snapshot_complete && gameplay.world?.skills_snapshot_complete', timeout=45000)

                stage = 'login'
                started = True
                page.locator('#live-connect').click()
                ready()
                first = state()
                epoch = purchase_epoch = first['epoch']
                require(assets(first['world']) == expected, 'All 8 pets and 30 original item slots must match T063/T090')
                baseline = copy.deepcopy(first['world']['inventory'])
                baseline_pets = pet_assets(first['world'])
                before = record('before_purchase', expected_9d=0)
                require(before['packet_counts'].get('zone:send:155', 0) == 0, 'Login auto-opened shop')
                require(not before['shop_session']['catalog'] and not before['shop_session']['pending'], 'Unexpected initial catalog')
                motion = next(m for m in before['latest'] if m['slot'] == 0)
                require(motion['cell'] == [176, 116] and motion['target'] == [176, 116] and motion.get('position_valid') is not False and not motion.get('position_requires_resync'), 'Stationary position proof required')
                merchants = [n for n in before['world']['entities'].values() if n['kind'] == 5 and n['resource'] == 66]
                require(len(merchants) == 1 and merchants[0]['cell'] == [175, 120], 'Unique reviewed nearby merchant required')
                stage = 'open'
                page.select_option('#shop-list', merchants[0]['key'])
                page.locator('#shop-open').click()
                page.wait_for_function('shopUI.flow.catalog?.resource===66 && !document.getElementById("shop-catalog").hidden')
                opened = record('catalog_received', expected_9d=0)
                require(opened['packet_counts'].get('zone:send:155', 0) == 1, 'Exactly one 9B required')
                selected_catalog = opened['shop_session']['catalog']
                require(selected_catalog['mode'] == 0 and selected_catalog['resource'] == 66 and selected_catalog['tax_ratio'] == 100 and selected_catalog['npc'] == merchants[0]['id'], 'Wrong catalog identity/tax')
                require(page.evaluate('shopUI.flow.catalog') == selected_catalog, 'UI catalog differs from authority')
                rows = selected_catalog['items']
                require([r['slot'] for r in rows] == list(range(len(rows))), 'Wire slot order changed')
                selected_row = next(r for r in rows if r['kind'] == 2 and r['resource'] == 806 and r['base_price'] == 100)
                report['catalog'] = selected_catalog
                button = page.locator('#shop-items > div').nth(selected_row['slot']).get_by_role('button', name='选择1件', exact=True)
                stage = 'select_cancel'
                button.click()
                page.wait_for_function('!document.getElementById("shop-confirmation").hidden')
                page.locator('#shop-panel').screenshot(path=str(out / '01-local-confirmation.png'))
                page.locator('#shop-buy-cancel').click()
                require(not any(r['path'] == '/api/shop/buy-one' for r in report['requests']), 'Local cancel sent purchase HTTP')
                record('local_cancel_zero_purchase', expected_9d=0)
                button.click()
                require(page.evaluate('shopUI.choice.slot') == selected_row['slot'], 'Selected wrong sale row')
                require(hashes() == source, 'Source changed before the single purchase; stop')
                require(not report['errors'], 'Browser error or blocked request before purchase')
                stage = 'buy'
                page.locator('#shop-buy-confirm').click()  # The ONLY new buy action in this script.
                page.wait_for_function('shopUI.purchase && shopUI.purchase.status!=="pending"', timeout=15000)
                ui_op = page.evaluate('shopUI.purchase')
                require(buy_body is not None and ui_op['request_id'] == buy_body['request_id'] and ui_op['status'] == 'confirmed' and not ui_op.get('prior_session'), 'Current buy did not confirm; stop without retry')
                new_slot = ui_op['slot']
                require(type(new_slot) is int and 0 <= new_slot < 80, 'Invalid authoritative new slot')
                after = record('confirmed', purchased=True, expected_9d=1)
                op = after['world']['shop_operation']
                require(operation(op) == operation(ui_op) and op['inventory_observed'] and op['gold_observed'] and op['gold_before'] == GOLD and op['expected_gold_after'] == GOLD - 100, 'Missing exact authoritative double proof')
                page.locator('#shop-panel').screenshot(path=str(out / '02-confirmed.png'))
                stage = 'cache'
                cached = page.evaluate('body=>worldPreview.live.post("/api/shop/buy-one",body)', buy_body)
                require(cached == op, 'Same-ID result differs from confirmed receipt')
                record('same_id_cached_no_9d', purchased=True, expected_9d=1)
                stage = 'old_epoch'
                expected_http_rejection = True
                rejected = page.evaluate('''async body=>{try{await worldPreview.live.post('/api/shop/buy-one',body);return false}catch(e){return e.serverRejected===true}}''', {**buy_body, 'epoch': buy_body['epoch'] - 1})
                expected_http_rejection = False
                require(rejected and rejection_status == 409, 'Old epoch not explicitly rejected')
                record('old_epoch_rejected_no_9d', purchased=True, expected_9d=1)
                stage = 'refresh'
                page.evaluate('worldPreview.live.refresh()')
                ready()
                record('same_epoch_refresh_no_9d', purchased=True, expected_9d=1)
                require(page.evaluate('shopUI.purchase.status') == 'confirmed', 'Refresh lost confirmed receipt')
                stage = 'close'
                page.locator('#shop-close').click()
                page.wait_for_function('!shopUI.flow.catalog && !shopUI.closeFlight')
                record('close_no_9d', purchased=True, expected_9d=1)
                stage = 'logout'
                page.evaluate("document.getElementById('live-disconnect').onclick()")
                stopped = record('normal_logout', ready=False, expected_9d=1)
                require(stopped['phase'] == 'offline' and not stopped['connected'], 'Normal logout failed')
                stage = 'relogin'
                page.locator('#live-connect').click()
                ready()
                again = state()
                require(again['epoch'] > epoch, 'Relogin did not create fresh entry')
                epoch = again['epoch']
                record('normal_relogin_persisted_assets_no_9d', purchased=True, expected_9d=0)
                require(not again['shop_session']['catalog'] and not again['shop_session']['pending'] and again['packet_counts'].get('zone:send:155', 0) == 0, 'Relogin auto-opened catalog')
                page.locator('#shop-panel').screenshot(path=str(out / '03-relogin.png'))
                stage = 'final_logout'
                page.evaluate("document.getElementById('live-disconnect').onclick()")
                ended = record('final_normal_logout', ready=False, expected_9d=0)
                report['ended_offline'] = ended['phase'] == 'offline' and not ended['connected']
                require(report['ended_offline'], 'Final offline required')
                read_events()
                events = report['events']
                own_ops = [e for e in events if e['type'] == 'shop_operation' and e['operation']['request_id'] == buy_body['request_id'] and e['epoch'] == purchase_epoch]
                pending = next(e for e in own_ops if e['operation']['status'] == 'pending')
                confirmed = next(e for e in own_ops if e['operation']['status'] == 'confirmed')
                require(any(e['type'] == 'inventory_delta' and e['epoch'] == purchase_epoch and pending['id'] < e['id'] < confirmed['id'] and e['slot'] == new_slot and e['before'] is None and e['item'] == after['world']['inventory']['pocket'][str(new_slot)] for e in events), 'Missing genuine original-empty 85 event')
                require(any(e['type'] == 'gold' and e['epoch'] == purchase_epoch and pending['id'] < e['id'] < confirmed['id'] and e['gold'] == GOLD - 100 for e in events), 'Missing genuine BE balance event')
                require(not any(e['type'] == 'phase' and e['phase'] in ('reconnecting', 'failed', 'transitioning') for e in events), 'Unexpected recovery/transition; normal-only acceptance failed')
                require(len([e for e in events if e['type'] == 'phase' and e['phase'] == 'online']) == 2, 'Expected exactly two normal online sessions')
                report['9d_audit'] = {'purchase_epoch': purchase_epoch, 'purchase_session_count': 1, 'relogin_epoch': epoch, 'relogin_count': 0, 'total': 1, 'no_intermediate_epoch_or_recovery': True}
                require(len([r for r in report['requests'] if r['path'] == '/api/shop/buy-one']) == 3, 'Expected one new buy plus exact cache and old-epoch probes')
                require(not report['errors'], 'Browser error or blocked request')
                require(hashes() == source, 'Source changed during acceptance')
                report.update(status='passed', new_slot=new_slot, source_hashes_stable=True)
            finally:
                try:
                    if started and not report['ended_offline']:
                        try:
                            record('failure_before_cleanup', ready=False)
                        finally:
                            report['ended_offline'] = force_own_logout()
                finally:
                    browser.close()
    except BaseException as error:
        report.update(status='failed', error=safe_error(error))
        # Do not re-raise Playwright exceptions containing headers, tokens or arbitrary JS.
    finally:
        if started and not report['ended_offline']:
            try:
                report['ended_offline'] = force_own_logout()
            except Exception as error:
                report['cleanup_error'] = safe_error(error)
        try:
            read_events()
        except Exception as error:
            report.update(status='failed', event_collection_error=safe_error(error))
        report['source_hashes_stable'] = hashes() == source
        if not report['source_hashes_stable'] or not report['ended_offline']:
            report['status'] = 'failed'
        save()
        print(json.dumps({k: report.get(k) for k in ('status', 'ended_offline', 'source_hashes_stable', 'error')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
