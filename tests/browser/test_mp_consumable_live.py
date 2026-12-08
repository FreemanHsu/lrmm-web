"""Root opt-in: ordinary MP purchase/use/recovery, finite writes, normal UI.
No game actions on import/help. No credential access. No automatic economic retry.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes
from live_owned_session import navigation, npc

BASELINE = ROOT / 'docs/evidence/t679-generated-pet-recall-actual02/report.json'
BASELINE_SHA = '2af389a278a023e8fb0e15ae0c9e3d4567653a910461dac2fa1e9749a6850a2b'


def complete(s):
    w = s.get('world') or {}
    return s['ready'] and s['phase'] == 'online' and all(w.get(k) for k in
        ('pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete'))


def assert_assets(reference, state, *, item=None, spent=0):
    require(complete(state), 'Full online assets required')
    expected = deepcopy(reference); expected['player']['gold'] -= spent
    if item: expected['inventory']['pocket'][str(item['slot'])] = deepcopy(item)
    require(stable_assets(state['world']) == expected, 'Stable non-target assets or expected purchase quantity differs')
    require(not state['world']['pickup_pending'] and not state['world']['combat']['target'], 'Peaceful idle required')


DELAYED_ITEM = 4376
DELAYED_PROFILE = 'ordinary-character-stat-delayed-v1'


def delayed_state(state):
    """Fresh capability and client-delay contract, never inferred from a name."""
    w = state['world']; player = w['player']; stats = player['stats']
    require(complete(state) and w['map'] == '057' and player['name'] == '1707120702'
            and player['type'] == 0 and player.get('status') != 1
            and len(stats) == 14 and 0 < stats[10] <= stats[12]
            and 0 <= stats[11] <= stats[13], 'Fresh owned character unavailable')
    require(len(state['latest']) == 1 and all(p['storage'] == 1 for p in w['pets'].values()),
            'No active pets allowed')
    profiles = w.get('consumable_capabilities', {}).get('profiles', [])
    rows = [p for p in profiles if p.get('item') == DELAYED_ITEM]
    expected = dict(profile_id=DELAYED_PROFILE, item=4376, target=3, quantity=1,
                    stat_index=11, stat='mp', maximum_stat='max_mp', amount=20, client_delay_ms=231)
    require(len(rows) == 1 and all(type(rows[0].get(k)) is type(v) and rows[0][k] == v
                                 for k, v in expected.items()), 'Exact 4376 capability required')
    delay = w.get('consumable_delay_state') or {}
    valid_ms = lambda v: type(v) is int and 0 <= v <= 967
    remaining = delay.get('remaining_ms')
    require(delay.get('profile_id') == 'same-item-client-delay-v1'
            and type(delay.get('epoch')) is int and delay['epoch'] == state['epoch']
            and valid_ms(delay.get('blocked_ms')) and valid_ms(delay.get('capacity_remaining_ms'))
            and type(remaining) is dict and len(remaining) <= 20
            and all(type(k) is str and k.isascii() and k.isdigit() and str(int(k)) == k
                    and 1 <= int(k) <= 65535 and valid_ms(v) for k, v in remaining.items()),
            'Current same-item delay state required')
    return deepcopy(delay)


def delayed_purchase(state):
    c = state['shop_session']['catalog']; pocket = state['world']['inventory']['pocket']
    rows = [r for r in c['items'] if r['kind'] == 2 and r['resource'] == DELAYED_ITEM]
    require(c['mode'] == 0 and c['tax_ratio'] == 100 and len(rows) == 1,
            'Fresh ordinary 4376 merchant row required')
    row = rows[0]
    require(type(row['base_price']) is int and 0 < row['base_price'] * 2 <= 1000
            and state['world']['player']['gold'] >= row['base_price'] * 2, 'Reviewed purchase budget exceeded')
    require(not any(v['item'] == DELAYED_ITEM for v in pocket.values()),
            'Existing 4376 stack; stop without purchase/use')
    slots = [i for i in range(80) if str(i) not in pocket]
    require(bool(slots), 'No fresh empty pocket slot')
    return deepcopy(row), row['base_price'] * 2, dict(slot=slots[0], item=DELAYED_ITEM, count=2,
        option=0, option_level=0, duration=0, synergy=0, synergy_level=0)


def delayed_budget(before, state, *, moves=0, opened=0, bought=0, used=0, recovered=False):
    counts = lambda c: {k: v for k, v in c.items() if k.startswith('zone:send:')
                       and k != 'zone:send:None' and v}
    expected = {'zone:send:100': 1, 'zone:send:105': 1} if recovered else counts(before)
    require(0 <= moves <= 12, 'Movement budget exceeded')
    if not recovered:
        for opcode, n in ((114, moves), (155, opened), (157, bought), (132, used)):
            if n: expected['zone:send:' + str(opcode)] = expected.get('zone:send:' + str(opcode), 0) + n
    require(counts(state['packet_counts']) == expected, 'Unexpected zone write or economic replay')


def delayed_http(requests):
    paths = [r['path'] for r in requests]
    moves = paths.count('/api/move')
    expected = ['/api/login', '/api/characters/select'] + ['/api/move'] * moves + [
        '/api/shop/open', '/api/shop/buy', '/api/shop/close', '/api/inventory/use-stat',
        '/api/resync', '/api/logout', '/api/login', '/api/characters/select', '/api/logout']
    require(moves <= 12 and paths == expected, 'Unexpected HTTP write order/budget')


def delayed_packets(raw, offset, epoch):
    # Same reviewed non-authentication capture as T841; no new raw packet kinds.
    with raw.open('rb') as f:
        f.seek(offset); data = f.read()
    return [bytes.fromhex(r['data']) for line in data.splitlines()
            if (r := json.loads(line))['epoch'] == epoch]


def delayed_receipt(operation, request_id, epoch, item, expected_mp, *, actual_epoch=None):
    require(operation.get('status') == 'confirmed' and not operation.get('prior_session')
            and operation.get('kind') == 'use_stat' and actual_epoch == epoch
            and operation.get('request_id') == request_id and operation.get('source_slot') == item['slot']
            and operation.get('profile_id') == DELAYED_PROFILE and operation.get('item') == item
            and operation.get('stat_index') == 11 and operation.get('stat') == 'mp'
            and operation.get('observed') == dict(source=True, stat=True, value=expected_mp),
            'Current confirmed two-evidence receipt required')


def delayed_use_proof(rows, item, expected_mp):
    from gameplay import inventory_delta
    after = dict(item, count=1)
    updates = [inventory_delta(p) for p in rows if p and p[0] == 0x85]
    require(updates == [(item['slot'], after)] and bytes((0xbd, 3, 11)) + expected_mp.to_bytes(2, 'little') in rows,
            'Actual unique source85 decrement and ownerBD03/11 required; 68 cannot supply ACK')
    return dict(source85=[p.hex() for p in rows if p and p[0] == 0x85],
                owner_bd=[p.hex() for p in rows if len(p) == 5 and p[:3] == b'\xbd\x03\x0b'])


def delayed_entry_proof(rows, state):
    from entry import map_entry
    entries = [map_entry(p, 0) for p in rows if p and p[0] == 0x66]
    require(len(entries) == 1 and entries[0]['map'] == state['world']['map']
            and entries[0]['player']['name'] == '1707120702'
            and entries[0]['player']['entity_id'] == state['world']['player']['entity_id'],
            'Fresh complete actual66 required')
    delayed_budget({}, state, recovered=True)
    return dict(epoch=state['epoch'], complete66=True)


def run(session, *, delayed=False, raw=None):
    x, p = session, session.page
    target = DELAYED_ITEM if delayed else 3705
    amount = 20 if delayed else 65535
    if delayed:
        require(raw is not None and raw.exists(), 'Reviewed non-authentication capture required')
        entry_offset = raw.stat().st_size
    else:
        require(hashlib.sha256(BASELINE.read_bytes()).hexdigest() == BASELINE_SHA, 'Accepted baseline changed')
        history = json.loads(BASELINE.read_text())
        reference = stable_assets(next(r['state']['world'] for r in history['steps'] if r['step'] == 'before_normal_close'))
    def check(state, *, item=None, spent=0):
        assert_assets(reference, state, item=item, spent=spent)
        if delayed:
            delayed_state(state)
            require(state['world']['initial_sections']['0x44'] == section44, 'Technique snapshot changed')
            require(state['world']['player']['stats'][11] >= mp_floor, 'Unexpected MP decrease')
    p.goto(ORIGIN + '/', wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.shopUI && window.gameplay')
    offline = x.snapshot('fresh_gateway')
    require(offline['phase'] == 'offline' and offline['world'] is None and not offline['connected'], 'Gateway already occupied')
    x.click('#character-login', '/api/login', {'select_character': True})
    s = x.wait(lambda s: s['phase'] == 'selecting'); x.snapshot('actual_roster', s)
    rows = [r for r in s['character_selection']['characters'] if r['slot'] == 2]
    require(len(rows) == 1 and rows[0]['name'] == '1707120702' and rows[0]['type'] == 0, 'Owned test character differs')
    p.locator('#character-selection input[value="2"]').check()
    x.write('/api/characters/select', dict(epoch=s['epoch'], selection_id=s['character_selection']['selection_id'], slot=2, name='1707120702'),
            lambda: p.locator('#character-selection').get_by_role('button', name='进入游戏', exact=True).click())
    s = x.wait(complete)
    if delayed:
        delayed_state(s)
        require(not any(v['item'] == target for v in s['world']['inventory']['pocket'].values()),
                'Existing 4376 stack; stop without purchase/use')
        reference = stable_assets(s['world']); section44 = deepcopy(s['world']['initial_sections']['0x44'])
        mp_floor = s['world']['player']['stats'][11]
        x.report.update(fresh_baseline=True, fresh66=delayed_entry_proof(delayed_packets(raw, entry_offset, s['epoch']), s))
    check(s); x.snapshot('fresh_entry', s)
    entry = s['epoch']; counts = deepcopy(s['packet_counts'])
    require((delayed or set(s['world']['pets']) == {'1:0', '1:2', '1:3', '1:4', '1:5', '1:6'}) and len(s['latest']) == 1, 'No active pets allowed')
    p.wait_for_function('() => worldPreview.live.ready && shopUI.world===gameplay.world')
    x.panel('minimap'); p.wait_for_function('() => !document.getElementById("minimap-canvas").hidden')
    x.shot('entry-minimap')
    moves = 0
    for move in range(12):
        s = x.state(); check(s); require(s['epoch'] == entry, 'Unexpected recovery before purchase')
        try: npc(s, 90, near=True); break
        except AssertionError: pass
        # Historical map destination guides movement only. Opening requires a fresh visible entity.
        visible = [n for n in s['world']['entities'].values() if n.get('kind') == 5 and n.get('resource') == 90]
        require(len(visible) <= 1, 'Ambiguous current merchant')
        n = npc(s, 90) if visible else {'cell': [100, 104]}
        pacing = navigation(s, n, pacing=True)
        if pacing['remaining_ms']: p.wait_for_timeout(pacing['remaining_ms'] + 250); s = x.state()
        if delayed:
            check(s); require(s['epoch'] == entry, 'Unexpected entry during pacing')
        plan = navigation(s, n)
        expected = dict(epoch=entry, actors=[dict(slot=0, generation=s['latest'][0]['generation'], target=plan['target'])])
        reply = x.write('/api/move', expected, lambda: p.evaluate('t => worldPreview.live.move([t])', plan['target']))
        s = x.wait(lambda s: s['pending'] is None and s['latest'][0].get('request_id') == reply['request_id'], timeout=8)
        require(s['latest'][0]['target'] == plan['target'] and s['latest'][0]['position_valid'], 'Actual motion response missing')
        moves += 1
        if delayed: delayed_budget(counts, s, moves=moves)
        x.snapshot('actual_move_' + str(move), s)
    else: raise AssertionError('Approach limit reached')
    x.shot('merchant-minimap'); x.panel('shop'); s = x.state(); n = npc(s, 90, near=True)
    p.locator('#shop-list').select_option(n['key'])
    if delayed:
        check(s); require(s['epoch'] == entry, 'Unexpected entry before catalog')
    if delayed: catalog_offset = raw.stat().st_size
    x.click('#shop-open', '/api/shop/open', dict(epoch=entry, npc_key=n['key'], expected_resource=90), fresh=True)
    s = x.wait(lambda s: (s.get('shop_session') or {}).get('catalog') is not None)
    c = s['shop_session']['catalog']; rows = [r for r in c['items'] if r['kind'] == 2 and r['resource'] == target]
    require(c['mode'] == 0 and c['tax_ratio'] == 100 and len(rows) == 1, 'Fresh ordinary merchant row missing')
    row = rows[0]; total = 2 * row['base_price']
    require(type(total) is int and 0 < total <= (1000 if delayed else 10000) and s['world']['player']['gold'] >= total, 'Reviewed purchase budget exceeded')
    require(not any(v['item'] == target for v in s['world']['inventory']['pocket'].values()), 'Unexpected existing target stack')
    slot = next(i for i in range(80) if str(i) not in s['world']['inventory']['pocket'])
    item = dict(slot=slot, item=target, count=2, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)
    if delayed:
        row, total, item = delayed_purchase(s); slot = item['slot']
        from shop import shop_catalog
        catalogs = [shop_catalog(p) for p in delayed_packets(raw, catalog_offset, entry) if p and p[0] == 0x9c]
        require(catalogs == [{k: c[k] for k in ('npc', 'mode', 'tax_ratio', 'items')}], 'Fresh actual9C differs')
        delayed_budget(counts, s, moves=moves, opened=1)
    x.report.update(actual_catalog=c, total_price=total, new_slot=slot); x.snapshot('fresh_catalog', s)
    p.wait_for_function('() => !!shopUI.flow.catalog && !shopUI.busy')
    def choose():
        p.locator('#shop-items > div').nth(row['slot']).get_by_role('button', name='选择购买', exact=True).click()
        p.locator('#shop-buy-quantity').fill('2')
    choose(); before = len(x.report['requests']); x.shot('purchase-preview'); p.locator('#shop-buy-cancel').click()
    require(len(x.report['requests']) == before, 'Cancel issued request'); check(x.state())
    x.report['cancel_zero_POST'] = True; choose()
    if delayed:
        current = x.state(); check(current)
        require(current['epoch'] == entry and current['shop_session']['catalog'] == c, 'Catalog changed before purchase')
    profile = s['shop_capabilities']['90']['purchase_profiles'][str(target)]['profile_id']
    expected = dict(epoch=entry, npc_key=n['key'], expected_resource=90, revision=c['revision'], slot=row['slot'],
                    expected=dict(kind=2, resource=target, base_price=row['base_price'], tax_ratio=100, quantity=2, total=total, profile_id=profile))
    if delayed: purchase_offset = raw.stat().st_size
    x.click('#shop-buy-confirm', '/api/shop/buy', expected, fresh=True)
    s = x.wait(lambda s: ((s.get('world') or {}).get('shop_operation') or {}).get('status') in ('confirmed', 'conflict', 'unconfirmed'))
    x.snapshot('purchase_result', s)
    require(s['world']['shop_operation']['status'] == 'confirmed', 'Purchase result not confirmed; no further use')
    check(s, item=item, spent=total)
    if delayed:
        from gameplay import inventory_delta
        from shop import gold_update
        rows = delayed_packets(raw, purchase_offset, entry)
        require([inventory_delta(p) for p in rows if p and p[0] == 0x85] == [(slot, item)]
                and reference['player']['gold'] - total in [gold_update(p) for p in rows if p and p[0] == 0xbe],
                'Actual purchase85 and absoluteBE missing')
        delayed_budget(counts, s, moves=moves, opened=1, bought=1)
    p.wait_for_function('() => shopUI.purchase?.status === "confirmed"')
    x.shot('purchase-confirmed')
    x.click('#shop-close', '/api/shop/close', dict(epoch=entry, request_id=c['request_id']))
    x.panel('bag'); p.locator('#bag-grid [data-slot="' + str(slot) + '"]').click(); x.shot('use-preview')
    before = len(x.report['requests']); p.locator('#inventory-cancel').click()
    require(len(x.report['requests']) == before, 'Inventory cancellation issued request')
    if delayed:
        check(x.state(), item=item, spent=total); x.report['use_cancel_zero_POST'] = True
    p.locator('#bag-grid [data-slot="' + str(slot) + '"]').click()
    if delayed:
        p.wait_for_function('() => !document.getElementById("inventory-use-hp").disabled', timeout=5000)
    before_use = x.snapshot('before_use')
    if delayed:
        check(before_use, item=item, spent=total)
        require(before_use['epoch'] == entry, 'Unexpected entry before use')
        x.report['delay_before_use'] = delayed_state(before_use)
        use_offset = raw.stat().st_size
        p.evaluate('''() => {
            const original = gameplay.event;
            window.t851DelayObserved = [];
            gameplay.event = function(event, ...args) {
                if (event.type === 'consumable_delay_state' && window.t851DelayObserved.length < 20)
                    window.t851DelayObserved.push(structuredClone(event));
                return original.call(this, event, ...args);
            };
            window.t851RestoreDelayObserver = () => { gameplay.event = original; };
        }''')
    x.click('#inventory-use-hp', '/api/inventory/use-stat', dict(epoch=entry, source_slot=slot, expected=item), fresh=True)
    s = x.wait(lambda s: ((s.get('world') or {}).get('inventory_operation') or {}).get('status') in ('confirmed', 'conflict', 'unconfirmed'))
    x.snapshot('use_result', s)
    op = s['world']['inventory_operation']; require(op['status'] == 'confirmed', 'MP use unconfirmed; stop')
    if delayed:
        expected_mp = min(before_use['world']['player']['stats'][13], before_use['world']['player']['stats'][11] + amount)
        delayed_receipt(op, x.report['requests'][-1]['body']['request_id'], entry, item, expected_mp, actual_epoch=s['epoch'])
        x.report['use_raw_proof'] = delayed_use_proof(delayed_packets(raw, use_offset, entry), item, expected_mp)
        x.report['delay_after_use'] = delayed_state(s)
        p.wait_for_function('() => window.t851DelayObserved.some(e => e.type === "consumable_delay_state" && e.state?.remaining_ms?.["4376"] > 0)', timeout=3000)
        events = p.evaluate('() => { t851RestoreDelayObserver(); return t851DelayObserved; }')
        require(any(e.get('epoch') == entry and (e.get('state') or {}).get('profile_id') == 'same-item-client-delay-v1'
                    and 0 < (e['state'].get('remaining_ms') or {}).get('4376', 0) <= 232 for e in events),
                'Actual same-item delay registration event missing')
        x.report['delay_events'] = events
        delayed_budget(counts, s, moves=moves, opened=1, bought=1, used=1)
        mp_floor = expected_mp
    item['count'] = 1; check(s, item=item, spent=total)
    require(s['world']['player']['stats'][11] == min(before_use['world']['player']['stats'][13], before_use['world']['player']['stats'][11] + amount), 'MP result differs')
    require(s['packet_counts'].get('zone:send:132', 0) == counts.get('zone:send:132', 0) + 1, 'Expected one actual84')
    p.wait_for_function('() => gameplay.world?.inventory_operation?.status === "confirmed"')
    x.shot('use-confirmed'); x.report['use_receipt'] = deepcopy(op)
    before_recovery = x.snapshot('before_recovery')
    if delayed: check(before_recovery, item=item, spent=total)
    posted = len(x.report['requests'])
    if delayed: recovery_offset = raw.stat().st_size
    x.write('/api/resync', dict(epoch=entry), lambda: p.evaluate('e => worldPreview.live.post("/api/resync",{epoch:e})', entry))
    s = x.wait(lambda s: complete(s) and s['epoch'] > entry, timeout=60)
    check(s, item=item, spent=total)
    require(s['world']['player']['stats'][11] == before_recovery['world']['player']['stats'][11], 'Recovered MP differs')
    x.snapshot('recovered', s)
    if delayed: x.report['recovery66'] = delayed_entry_proof(delayed_packets(raw, recovery_offset, s['epoch']), s)
    require(len(x.report['requests']) == posted + 1, 'Recovery replayed browser writes')
    require(before_recovery['packet_counts'].get('zone:send:132', 0) == counts.get('zone:send:132', 0) + 1 and s['packet_counts'].get('zone:send:132', 0) == 0, 'Recovery replayed use')
    require(before_recovery['packet_counts'].get('zone:send:157', 0) == counts.get('zone:send:157', 0) + 1 and s['packet_counts'].get('zone:send:157', 0) == 0, 'Recovery replayed purchase')
    p.wait_for_function('() => worldPreview.live.ready && !document.getElementById("minimap-canvas").hidden')
    x.shot('recovered-bag-minimap'); x.report.update(recovery_verified=True, protected_assets_verified=True)
    x.close()
    if delayed:
        relogin_offset = raw.stat().st_size
        x.select_owned_character(2, '1707120702', label='relogin')
        s = x.wait(complete); check(s, item=item, spent=total)
        require(s['world']['player']['stats'][11] == before_recovery['world']['player']['stats'][11], 'Relogin MP differs')
        x.snapshot('relogin_verified', s)
        x.report['relogin66'] = delayed_entry_proof(delayed_packets(raw, relogin_offset, s['epoch']), s)
        x.shot('relogin-remaining-one'); x.close(); delayed_http(x.report['requests'])
    require(not x.report['errors'], 'Browser/guard errors recorded')
    require(source_hashes() == x.source, 'Source changed')
    x.report.update(status='passed', source_hashes_stable=True); x.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--output'); parser.add_argument('--gateway-pid', type=int)
    parser.add_argument('--delayed', action='store_true', help='T851 fresh-owned 4376 MP20/231ms, buy two/use one, recover/relogin')
    args = parser.parse_args(); require(args.execute and args.output and args.gateway_pid, 'Explicit root-owned execution required')
    if args.delayed:
        require(args.gateway_pid > 0 and Path(args.output).name.startswith('t851-delayed-actual'), 'T851 positive owned pid and dedicated output required')
    out = (ROOT / args.output).resolve(); require(out.is_relative_to(ROOT / 'var'), 'New var output required')
    if args.delayed: require(out.parent == ROOT / 'var', 'T851 direct var output required')
    out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, gateway_pid_attested=args.gateway_pid,
                  source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  historical_evidence_sha256=BASELINE_SHA, ended_offline=False,
                  limits=['One ordinary MP example; no full family live claim', 'Normal completed-action recovery; no partial cut',
                          'Full pocket pet stats and non-target assets compared; owner MP separately checked; position/counters observed', 'No SQL save or Windows visual claim'])
    if args.delayed:
        report.update(mode='delayed', historical_evidence_sha256=None, historical_baseline_used=False, target_item=4376, quantity_bought=2, quantity_used=1, maximum_gp=1000)
        sys.path.insert(0, str(ROOT / 'gateway'))
    raw = ROOT / 'var/transition-packets.ndjson'; offset = raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        page = browser.new_page(viewport={'width': 1440, 'height': 1050}); x = OwnedSession(page, out, report)
        try: run(x, delayed=args.delayed, raw=raw)
        except Exception as e:
            report.update(status='failed', failure={'type': type(e).__name__, 'message': str(e)[:200] if type(e) is AssertionError else ''})
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try:
                if args.delayed and report['requests'] and report['requests'][-1]['path'] == '/api/logout':
                    require(report.get('ended_offline') is True, 'Logout already sent; inspect without retry')
                else: x.close()
            except Exception as e: report['cleanup_error'] = type(e).__name__
            if raw.exists():
                with raw.open('rb') as f: f.seek(offset); data = f.read()
                (out / 'packets.ndjson').write_bytes(data); report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k: report.get(k) for k in ('status', 'failure', 'ended_offline', 'cleanup_error')}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
