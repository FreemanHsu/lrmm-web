"""Root opt-in: one existing ordinary8593 via normal UI, B0 entry and recovery.
No import-time I/O, purchase, destination assumption, retry or synthetic event.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import subprocess
import sys
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, source_hashes
from test_pet_heal_live import complete, writes
from test_area_stun_live import assets as skill_assets
from test_fireball_live import differences

EXTRA = (__file__, 'tests/unit/test_return_scroll_live_driver.py',
         'tests/browser/test_pet_heal_live.py', 'tests/browser/test_area_stun_live.py',
         'tests/browser/test_fireball_live.py', 'docs/evidence/t895-return-scroll-config-01.json')
CHARACTER = '1707120702'
SOURCE_SLOT = 1
TERMINAL = ('confirmed', 'unconfirmed', 'conflict')
SUCCESS = 'observed_confirmed_requires_root_asset_review'


def owner_motion(s):
    rows = [m for m in s['latest'] if m['slot'] == 0]
    require(len(rows) == 1 and rows[0].get('position_valid') is True
            and not rows[0].get('position_requires_resync') and rows[0]['cell'] == rows[0]['target'],
            'Fresh stationary owner required')
    return rows[0]


def ready(s):
    w = s.get('world') or {}
    return complete(s) and w.get('synthesis_techniques_complete') is True


def check_scope(s):
    require(ready(s), 'Fresh complete entry required')
    w = s['world']; p = w['player']; stats = p['stats']
    require(p['name'] == CHARACTER and len(stats) == 14
            and all(type(v) is int and 0 <= v <= 65535 for v in stats)
            and 0 < p['hp'] == stats[10] <= p['max_hp'] == stats[12]
            and stats[11] <= stats[13] and p.get('status') != 1, 'Living dedicated owner required')
    owner_motion(s)
    require(s['pending'] is None and not w['combat']['target'] and not w['pickup_pending'],
            'No movement, combat or pickup pending allowed')
    require(not w['inventory']['equipment'] and not p['effects'], 'No equipment or timed effects allowed')
    # Existing unequipped8326 has duration10800 even in the accepted T891 baseline.
    # Keep every non-source duration exact in check_assets; do not exclude its presence.
    pets = w['pets']
    require(len(pets) == 6 and all(p['storage'] == 1 and p.get('stats_current') is True
            and not any(p['equipment_durations']) for p in pets.values()), 'Six complete pocket pets; no active or timed pet required')


def choose(s):
    check_scope(s)
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from return_scroll_profiles import ordinary_return_scroll
        item = s['world']['inventory']['pocket'].get(str(SOURCE_SLOT))
        profile = ordinary_return_scroll(item, SOURCE_SLOT)
    finally:
        sys.path.pop(0)
    require(profile is not None and s.get('return_scroll_capabilities') == {'profiles': [profile]},
            'Fresh ordinary8593 at dedicated slot1 and exact capability required')
    require(not (s.get('return_scroll_operation') or {}).get('status') in ('pending', 'transitioning'),
            'Previous return operation unresolved')
    return deepcopy(item)


def after_source(item):
    result = deepcopy(item); result['count'] -= 1
    return result if result['count'] else None


def assets(w):
    """Exact non-target assets; only map/identity and bounded owner HP/MP vary.

    Pocket pet full raw records remain exact for this no-active-pet fixture.
    """
    result = skill_assets(w); result.pop('map')
    result['player'] = {k: deepcopy(v) for k, v in w['player'].items()
                        if k not in ('cell', 'entity_id', 'budget', 'hp')}
    result['player']['stats'][10:12] = [None, None]
    result['pets'] = {k: {f: deepcopy(v) for f, v in p.items()
                          if f not in ('generation', 'projection_revision', 'provenance')}
                      for k, p in w['pets'].items()}
    return result


def check_assets(before, current, item):
    check_scope(current)
    expected = assets(before['world']); after = after_source(item)
    pocket = expected['inventory']['pocket']
    if after is None: pocket.pop(str(item['slot']))
    else: pocket[str(item['slot'])] = after
    delta = differences(expected, assets(current['world']))
    require(not delta, 'Protected asset differences: ' + json.dumps(delta, ensure_ascii=False)[:1200])
    a, b = before['world']['player']['stats'], current['world']['player']['stats']
    require(all(a[i] <= b[i] <= b[i+2] for i in (10, 11)), 'Owner HP/MP outside natural recovery bounds')
    return {'protected_differences': delta, 'owner_vitals_before': a[10:14], 'owner_vitals_after': b[10:14]}


def check_counts(before, current):
    """Normal B0 keeps counters; only a real reconnect resets them."""
    a, b = writes(before), writes(current)
    delta = {k: b.get(k, 0) - a.get(k, 0) for k in set(a) | set(b)}
    delta = {k: v for k, v in delta.items() if v}
    require(delta in ({'zone:send:132': 1, 'zone:send:105': 1},
                      {'zone:send:132': 1, 'zone:send:105': 1, 'zone:send:100': 1}),
            'Expected one84, normal entry69 and optional cross-zone64 only')
    return delta


def terminal(s, rid):
    op = s.get('return_scroll_operation') or {}
    return op.get('request_id') == rid and op.get('status') in TERMINAL


def proofs(rows, entry, destination_epoch, item):
    """Existing sanitized RX capture only, never infer TX from opcode bytes.

    Explicit direction/role must identify zone receive. B0 advances epoch;
    old-source85 may carry the new epoch but must precede new66.
    """
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from gameplay import inventory_delta, inventory_entry
        from entry import map_entry
        result = dict(source85=[], transitionB0=[], entry66=[], inventory68=[], source85_conflicts=[])
        entered = False
        for index, row in enumerate(rows):
            if row.get('role', 'zone') != 'zone' or row.get('direction', 'receive') != 'receive': continue
            if row.get('epoch') not in (entry, destination_epoch): continue
            b = bytes.fromhex(row['data'])
            if not b: continue
            evidence = dict(index=index, epoch=row['epoch'], data=row['data'])
            if b == b'\xb0' and row['epoch'] == entry:
                result['transitionB0'].append(evidence)
            elif b[0] == 0x66 and row['epoch'] == destination_epoch and result['transitionB0']:
                parsed = map_entry(b, row['received_ms'])
                evidence.update(map=parsed['map'], cell=parsed['player']['cell'], character=parsed['player']['name'])
                result['entry66'].append(evidence); entered = True
            elif b[0] == 0x68 and entered and row['epoch'] == destination_epoch:
                evidence['inventory'] = inventory_entry(b)
                result['inventory68'].append(evidence)
            elif b[0] == 0x85 and not entered:
                slot, record = inventory_delta(b)
                if slot == item['slot']:
                    key = 'source85' if record == after_source(item) and b[2] != 2 else 'source85_conflicts'
                    result[key].append(evidence)
        return result
    finally:
        sys.path.pop(0)


def verify_receipt(before, current, item, rid, proof):
    op = current['return_scroll_operation']; to = op.get('to') or {}
    require(op.get('status') == 'confirmed' and not op.get('prior_session'), 'Result unknown/conflicting; stop without retry')
    require(op['kind'] == 'use_return_scroll' and op['request_id'] == rid and op['epoch'] == before['epoch']
            and op['character'] == CHARACTER and op['source_slot'] == item['slot'] and op['item'] == item
            and op['profile_id'] == 'ordinary-return-scroll-8593-v1'
            and op['from'] == {'map': before['world']['map'], 'cell': owner_motion(before)['cell']}
            and op['expected_after'] == {'source': after_source(item)}, 'Original full intent differs')
    require(current['epoch'] > before['epoch'] and to == dict(epoch=current['epoch'], map=current['world']['map'],
            cell=current['world']['player']['cell']), 'Normal new entry destination differs')
    require(op['observed'] == dict(source85=bool(proof['source85']), transition=True, entry_inventory=True)
            and op['consumption_evidence'] == ('source85_and_entry_inventory' if proof['source85'] else 'normal_entry_inventory'),
            'Source85 and normal entry evidence conflated')
    require(len(proof['transitionB0']) == len(proof['entry66']) == len(proof['inventory68']) == 1
            and not proof['source85_conflicts'], 'Unique actual B0/66/68 or consistent source proof missing')
    e = proof['entry66'][0]
    require(e['map'] == to['map'] and e['cell'] == to['cell'] and e['character'] == CHARACTER
            and proof['inventory68'][0]['inventory'] == current['world']['inventory'], 'Actual entry bytes differ')
    require(current['world']['inventory']['pocket'].get(str(item['slot'])) == after_source(item), 'Source not reduced exactly one')


def read_rows(raw, offset):
    with raw.open('rb') as f:
        f.seek(offset)
        return [json.loads(line) for line in f if line.strip()]


def run(x, raw):
    p = x.page; p.goto(ORIGIN + '/', wait_until='domcontentloaded')
    p.wait_for_function('!!window.returnScrollUI && !!window.worldPreview?.live')
    x.select_owned_character(2, CHARACTER)
    s = x.wait(ready); x.snapshot('fresh_entry', s); item = choose(s); x.panel('bag')
    x.report['initial_assets'] = assets(s['world']); x.save()
    def preview(record):
        p.locator('#bag-grid [data-slot="' + str(record['slot']) + '"]').click()
        p.locator('#inventory-use-return-scroll').click()
    count, cancel_counts = len(x.report['requests']), writes(s)
    preview(item); x.shot('preview'); p.locator('#return-scroll-cancel').click()
    require(len(x.report['requests']) == count and writes(x.state()) == cancel_counts, 'Preview/cancel sent a command')
    x.report['cancel_zero_POST'] = True
    before = x.snapshot('before_use'); item = choose(before)
    require(before['epoch'] == s['epoch'] and assets(before['world']) == x.report['initial_assets'],
            'Preview/cancel changed entry or protected assets')
    preview(item)
    offset = raw.stat().st_size
    x.click('#return-scroll-confirm', '/api/inventory/use-return-scroll',
            dict(epoch=before['epoch'], source_slot=item['slot'], expected=item), fresh=True)
    rid = x.report['requests'][-1]['body']['request_id']
    s = x.wait(lambda s: terminal(s, rid), timeout=45)
    x.snapshot('use_result', s); op = deepcopy(s['return_scroll_operation'])
    x.report['use_receipt'] = op; x.shot('result'); x.save()
    require(op['status'] == 'confirmed', 'Result unknown/conflicting; no second consumption or recovery confirmation')
    require(ready(s), 'Confirmed receipt without current complete entry')
    proof = proofs(read_rows(raw, offset), before['epoch'], s['epoch'], item)
    x.report['raw_proofs'] = proof; x.save()
    verify_receipt(before, s, item, rid, proof)
    x.report['normal_entry_write_delta'] = check_counts(before, s)
    x.report['normal_entry_assets'] = check_assets(before, s, item)
    x.report['raw_scope'] = 'RX capture only; TX84 proven by guarded intent and cumulative zone send counter.'
    entry = s['epoch']
    x.write('/api/resync', dict(epoch=entry), lambda: p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})', entry))
    s = x.wait(lambda s: ready(s) and s['epoch'] > entry, timeout=60); x.snapshot('recovered', s)
    require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Recovery replayed game operation')
    x.report['recovery_assets'] = check_assets(before, s, item); x.shot('recovered'); x.close()
    x.report['completed_logouts'] = [deepcopy(x.report['terminal_state'])]; x.save()
    x.select_owned_character(2, CHARACTER, label='relogin')
    s = x.wait(ready); x.snapshot('relogged', s)
    require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Relog replayed game operation')
    x.report['relogin_assets'] = check_assets(before, s, item); x.shot('relogged'); x.snapshot('final_assets'); x.close()
    require(sum(q['path'] == '/api/inventory/use-return-scroll' for q in x.report['requests']) == 1
            and sum(q['path'] == '/api/resync' for q in x.report['requests']) == 1, 'Single use/resync violated')
    require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser error or source drift')
    x.report.update(status=SUCCESS, source_hashes_stable=True); x.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--output', required=True)
    parser.add_argument('--gateway-pid', type=int, required=True); a = parser.parse_args()
    require(a.execute and a.gateway_pid > 0, 'Explicit root-owned execution required')
    out = (ROOT / a.output).resolve()
    require(out.parent == ROOT / 'var' and out.name.startswith('t898-return-scroll-actual'), 'Fresh dedicated output required')
    out.mkdir(exist_ok=False)
    r = dict(status='running', actual_game_server=True, synthetic_events=False, gateway_pid_attested=a.gateway_pid,
             ended_offline=False, source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
             limits=['One existing ordinary8593 only; no refusal/pending-cut/other scroll or Windows claim.',
                     'No destination assumption; RX85 optional, distinct from normal-entry68.', 'SQL validation is a separate root task.'])
    raw = ROOT / 'var/transition-packets.ndjson'; offset = raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        r['browser'] = browser.version
        x = OwnedSession(browser.new_page(viewport={'width': 1440, 'height': 1100}), out, r, extra_sources=EXTRA)
        try: run(x, raw)
        except Exception as e:
            r.update(status='failed', failure={'type': type(e).__name__, 'message': str(e)[:1400] if type(e) is AssertionError else ''})
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try:
                if x.owned and r['requests'] and r['requests'][-1]['path'] == '/api/logout':
                    r['cleanup_error'] = 'SentLogoutUnverifiedNoRetry'
                else: x.close()
            except Exception as e: r['cleanup_error'] = type(e).__name__
            if raw.exists():
                with raw.open('rb') as f: f.seek(offset); data = f.read()
                (out / 'packets.ndjson').write_bytes(data); r['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k: r.get(k) for k in ('status', 'failure', 'ended_offline', 'cleanup_error')}, ensure_ascii=False))
    return 0 if r['status'] == SUCCESS and r['ended_offline'] and not r.get('cleanup_error') else 1


if __name__ == '__main__': raise SystemExit(main())
