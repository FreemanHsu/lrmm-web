"""Root opt-in: ordinary MP purchase/use/recovery, finite writes, normal UI.
No game actions on import/help. No credential access. No automatic economic retry.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes
from test_ordinary_purchase_live import navigation, npc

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


def run(session):
    x, p = session, session.page
    require(hashlib.sha256(BASELINE.read_bytes()).hexdigest() == BASELINE_SHA, 'Accepted baseline changed')
    history = json.loads(BASELINE.read_text())
    reference = stable_assets(next(r['state']['world'] for r in history['steps'] if r['step'] == 'before_normal_close'))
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
    s = x.wait(complete); assert_assets(reference, s); x.snapshot('fresh_entry', s)
    entry = s['epoch']; counts = deepcopy(s['packet_counts'])
    require(set(s['world']['pets']) == {'1:0', '1:2', '1:3', '1:4', '1:5', '1:6'} and len(s['latest']) == 1, 'No active pets allowed')
    p.wait_for_function('() => worldPreview.live.ready && shopUI.world===gameplay.world')
    x.panel('minimap'); p.wait_for_function('() => !document.getElementById("minimap-canvas").hidden')
    x.shot('entry-minimap')
    for move in range(12):
        s = x.state(); assert_assets(reference, s); require(s['epoch'] == entry, 'Unexpected recovery before purchase')
        try: npc(s, 90, near=True); break
        except AssertionError: pass
        # Historical map destination guides movement only. Opening requires a fresh visible entity.
        visible = [n for n in s['world']['entities'].values() if n.get('kind') == 5 and n.get('resource') == 90]
        require(len(visible) <= 1, 'Ambiguous current merchant')
        n = npc(s, 90) if visible else {'cell': [100, 104]}
        pacing = navigation(s, n, pacing=True)
        if pacing['remaining_ms']: p.wait_for_timeout(pacing['remaining_ms'] + 250); s = x.state()
        plan = navigation(s, n)
        expected = dict(epoch=entry, actors=[dict(slot=0, generation=s['latest'][0]['generation'], target=plan['target'])])
        reply = x.write('/api/move', expected, lambda: p.evaluate('t => worldPreview.live.move([t])', plan['target']))
        s = x.wait(lambda s: s['pending'] is None and s['latest'][0].get('request_id') == reply['request_id'], timeout=8)
        require(s['latest'][0]['target'] == plan['target'] and s['latest'][0]['position_valid'], 'Actual motion response missing')
        x.snapshot('actual_move_' + str(move), s)
    else: raise AssertionError('Approach limit reached')
    x.shot('merchant-minimap'); x.panel('shop'); s = x.state(); n = npc(s, 90, near=True)
    p.locator('#shop-list').select_option(n['key'])
    x.click('#shop-open', '/api/shop/open', dict(epoch=entry, npc_key=n['key'], expected_resource=90), fresh=True)
    s = x.wait(lambda s: (s.get('shop_session') or {}).get('catalog') is not None)
    c = s['shop_session']['catalog']; rows = [r for r in c['items'] if r['kind'] == 2 and r['resource'] == 3705]
    require(c['mode'] == 0 and c['tax_ratio'] == 100 and len(rows) == 1, 'Fresh ordinary merchant row missing')
    row = rows[0]; total = 2 * row['base_price']
    require(type(total) is int and 0 < total <= 10000 and s['world']['player']['gold'] >= total, 'Reviewed purchase budget exceeded')
    require(not any(v['item'] == 3705 for v in s['world']['inventory']['pocket'].values()), 'Unexpected existing target stack')
    slot = next(i for i in range(80) if str(i) not in s['world']['inventory']['pocket'])
    item = dict(slot=slot, item=3705, count=2, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)
    x.report.update(actual_catalog=c, total_price=total, new_slot=slot); x.snapshot('fresh_catalog', s)
    p.wait_for_function('() => !!shopUI.flow.catalog && !shopUI.busy')
    def choose():
        p.locator('#shop-items > div').nth(row['slot']).get_by_role('button', name='选择购买', exact=True).click()
        p.locator('#shop-buy-quantity').fill('2')
    choose(); before = len(x.report['requests']); x.shot('purchase-preview'); p.locator('#shop-buy-cancel').click()
    require(len(x.report['requests']) == before, 'Cancel issued request'); assert_assets(reference, x.state())
    x.report['cancel_zero_POST'] = True; choose()
    profile = s['shop_capabilities']['90']['purchase_profiles']['3705']['profile_id']
    expected = dict(epoch=entry, npc_key=n['key'], expected_resource=90, revision=c['revision'], slot=row['slot'],
                    expected=dict(kind=2, resource=3705, base_price=row['base_price'], tax_ratio=100, quantity=2, total=total, profile_id=profile))
    x.click('#shop-buy-confirm', '/api/shop/buy', expected, fresh=True)
    s = x.wait(lambda s: ((s.get('world') or {}).get('shop_operation') or {}).get('status') in ('confirmed', 'conflict', 'unconfirmed'))
    x.snapshot('purchase_result', s)
    require(s['world']['shop_operation']['status'] == 'confirmed', 'Purchase result not confirmed; no further use')
    assert_assets(reference, s, item=item, spent=total)
    p.wait_for_function('() => shopUI.purchase?.status === "confirmed"')
    x.shot('purchase-confirmed')
    x.click('#shop-close', '/api/shop/close', dict(epoch=entry, request_id=c['request_id']))
    x.panel('bag'); p.locator('#bag-grid [data-slot="' + str(slot) + '"]').click(); x.shot('use-preview')
    before = len(x.report['requests']); p.locator('#inventory-cancel').click()
    require(len(x.report['requests']) == before, 'Inventory cancellation issued request')
    p.locator('#bag-grid [data-slot="' + str(slot) + '"]').click()
    before_use = x.snapshot('before_use')
    x.click('#inventory-use-hp', '/api/inventory/use-stat', dict(epoch=entry, source_slot=slot, expected=item), fresh=True)
    s = x.wait(lambda s: ((s.get('world') or {}).get('inventory_operation') or {}).get('status') in ('confirmed', 'conflict', 'unconfirmed'))
    x.snapshot('use_result', s)
    op = s['world']['inventory_operation']; require(op['status'] == 'confirmed', 'MP use unconfirmed; stop')
    item['count'] = 1; assert_assets(reference, s, item=item, spent=total)
    require(s['world']['player']['stats'][11] == min(before_use['world']['player']['stats'][13], before_use['world']['player']['stats'][11] + 65535), 'MP result differs')
    require(s['packet_counts'].get('zone:send:132', 0) == counts.get('zone:send:132', 0) + 1, 'Expected one actual84')
    p.wait_for_function('() => gameplay.world?.inventory_operation?.status === "confirmed"')
    x.shot('use-confirmed'); x.report['use_receipt'] = deepcopy(op)
    before_recovery = x.snapshot('before_recovery'); posted = len(x.report['requests'])
    x.write('/api/resync', dict(epoch=entry), lambda: p.evaluate('e => worldPreview.live.post("/api/resync",{epoch:e})', entry))
    s = x.wait(lambda s: complete(s) and s['epoch'] > entry, timeout=60)
    assert_assets(reference, s, item=item, spent=total)
    require(s['world']['player']['stats'][11] == before_recovery['world']['player']['stats'][11], 'Recovered MP differs')
    x.snapshot('recovered', s)
    require(len(x.report['requests']) == posted + 1, 'Recovery replayed browser writes')
    require(before_recovery['packet_counts'].get('zone:send:132', 0) == counts.get('zone:send:132', 0) + 1 and s['packet_counts'].get('zone:send:132', 0) == 0, 'Recovery replayed use')
    require(before_recovery['packet_counts'].get('zone:send:157', 0) == counts.get('zone:send:157', 0) + 1 and s['packet_counts'].get('zone:send:157', 0) == 0, 'Recovery replayed purchase')
    p.wait_for_function('() => worldPreview.live.ready && !document.getElementById("minimap-canvas").hidden')
    x.shot('recovered-bag-minimap'); x.report.update(recovery_verified=True, protected_assets_verified=True)
    x.close(); require(not x.report['errors'], 'Browser/guard errors recorded')
    require(source_hashes() == x.source, 'Source changed')
    x.report.update(status='passed', source_hashes_stable=True); x.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--output'); parser.add_argument('--gateway-pid', type=int)
    args = parser.parse_args(); require(args.execute and args.output and args.gateway_pid, 'Explicit root-owned execution required')
    out = (ROOT / args.output).resolve(); require(out.is_relative_to(ROOT / 'var'), 'New var output required'); out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, gateway_pid_attested=args.gateway_pid,
                  source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  historical_evidence_sha256=BASELINE_SHA, ended_offline=False,
                  limits=['One ordinary MP example; no full family live claim', 'Normal completed-action recovery; no partial cut',
                          'Full pocket pet stats and non-target assets compared; owner MP separately checked; position/counters observed', 'No SQL save or Windows visual claim'])
    raw = ROOT / 'var/transition-packets.ndjson'; offset = raw.stat().st_size if raw.exists() else 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        page = browser.new_page(viewport={'width': 1440, 'height': 1050}); x = OwnedSession(page, out, report)
        try: run(x)
        except Exception as e:
            report.update(status='failed', failure={'type': type(e).__name__, 'message': str(e)[:200] if type(e) is AssertionError else ''})
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try: x.close()
            except Exception as e: report['cleanup_error'] = type(e).__name__
            if raw.exists():
                with raw.open('rb') as f: f.seek(offset); data = f.read()
                (out / 'packets.ndjson').write_bytes(data); report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k: report.get(k) for k in ('status', 'failure', 'ended_offline', 'cleanup_error')}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
