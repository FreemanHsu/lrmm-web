"""Root opt-in T852: fixed T851 actual02 persistence/recovery; no economic writes.
Import and --help are offline. Only login/select/resync/logout are authorized.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes
from test_mp_consumable_live import complete, assert_assets, delayed_state, delayed_entry_proof, delayed_use_proof

EVIDENCE = ROOT / 'docs/evidence/t851-delayed-actual02'
REPORT_SHA = 'f45732484caefd126268f92c641b6fae3dfb1db686a97fcc6ff583cfbdad9919'
RAW_SHA = '9a7e542543c8d7f465bcfd2b0dfd23f8950ca9668838945ff4f4b5490938b2e8'
SOURCE_COMMIT = 'eb1361968aa944015ec2f39ceb6db94a4b34b3bf'
EXTRA = ('tests/browser/test_delayed_consumable_recovery_live.py',)
PATHS = ['/api/login', '/api/characters/select', '/api/resync', '/api/logout']


def evidence():
    """Pinned original failed report remains unchanged; prove its completed use."""
    data = (EVIDENCE / 'report.json').read_bytes()
    require(hashlib.sha256(data).hexdigest() == REPORT_SHA, 'Fixed actual02 report changed')
    history = json.loads(data)
    data = (EVIDENCE / 'packets.ndjson').read_bytes()
    require(hashlib.sha256(data).hexdigest() == RAW_SHA == history['raw_sha256'], 'Fixed actual02 raw changed')
    require(history['source_commit'] == SOURCE_COMMIT and history['source_sha256']
            and history['actual_game_server'] is True and history['synthetic_events'] is False
            and history['ended_offline'] is True and history['normal_close_verified'] is True,
            'Original source/actual/normal-close evidence required')
    terminal = history['terminal_state']
    require(terminal['epoch'] == 459 and terminal['phase'] == 'offline'
            and not terminal['connected'] and terminal['world'] is None, 'Original normal offline459 required')
    states = {row['step']: row['state'] for row in history['steps']}
    fresh, before, used = (states[k] for k in ('fresh_entry', 'before_use', 'use_result'))
    requests = [r for r in history['requests'] if r['path'] == '/api/inventory/use-stat']
    require(len(requests) == 1 and requests[0]['http_status'] == 200, 'Unique original use required')
    intent = requests[0]['body']; item = intent['expected']; op = used['world']['inventory_operation']
    require(fresh['epoch'] == before['epoch'] == used['epoch'] == intent['epoch'] == 458
            and item == dict(slot=19, item=4376, count=2, option=0, option_level=0,
                            duration=0, synergy=0, synergy_level=0)
            and history['total_price'] == 100 and history['new_slot'] == 19, 'Fixed source use differs')
    expected_mp = min(before['world']['player']['stats'][13], before['world']['player']['stats'][11] + 20)
    # Public receipt has no epoch; bind the authoritative state and HTTP intent.
    require(op['status'] == 'confirmed' and not op.get('prior_session')
            and op['kind'] == 'use_stat' and op['request_id'] == intent['request_id']
            and op['source_slot'] == intent['source_slot'] == 19 and op['item'] == item
            and op['profile_id'] == 'ordinary-character-stat-delayed-v1'
            and op['stat'] == 'mp' and op['stat_index'] == 11
            and op['observed'] == dict(source=True, stat=True, value=expected_mp), 'Source use two-evidence receipt differs')
    rows = [json.loads(line) for line in data.splitlines()]
    rows = [bytes.fromhex(r['data']) for r in rows if r['epoch'] == used['epoch']
            and before['bridge_ms'] <= r['received_ms'] <= used['bridge_ms']]
    proof = delayed_use_proof(rows, item, expected_mp)
    reference = stable_assets(fresh['world'])
    assert_assets(reference, before, item=item, spent=100)
    remaining = dict(item, count=1)
    assert_assets(reference, used, item=remaining, spent=100)
    require(used['world']['player']['stats'][11] == expected_mp, 'Source MP differs')
    section44 = fresh['world']['initial_sections']['0x44']
    require(before['world']['initial_sections']['0x44'] == used['world']['initial_sections']['0x44'] == section44,
            'Source technique snapshot changed')
    return dict(reference=reference, remaining=remaining, mp=expected_mp, section44=section44,
                source_use=deepcopy(op), use_raw_proof=proof, source_sha256=history['source_sha256'])


def packets(raw, offset, epoch):
    require(type(offset) is int and 0 <= offset <= raw.stat().st_size, 'Raw capture truncated')
    with raw.open('rb') as stream:
        stream.seek(offset)
        rows = [json.loads(line) for line in stream.read().splitlines()]
    return [bytes.fromhex(r['data']) for r in rows if r['epoch'] == epoch]


def check(state, prior):
    assert_assets(prior['reference'], state, item=prior['remaining'], spent=100)
    delayed_state(state)
    require(state['world']['initial_sections']['0x44'] == prior['section44']
            and state['world']['player']['stats'][11] == prior['mp'], 'Recovered technique/MP differs')
    from test_mp_consumable_live import delayed_budget
    delayed_budget({}, state, recovered=True)  # only zone64/69; no movement/use/purchase


def run(x, raw, prior):
    p = x.page
    require(raw.exists(), 'Reviewed non-authentication capture required')
    p.goto(ORIGIN + '/', wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.gameplay')
    offset = raw.stat().st_size
    x.select_owned_character(2, '1707120702', label='fresh_persistence')
    s = x.wait(complete)
    check(s, prior)
    require(s['epoch'] > 459, 'Fresh post-offline source epoch required')
    x.snapshot('fresh_persistence_verified', s)
    x.report['fresh66'] = dict(offset=offset, **delayed_entry_proof(packets(raw, offset, s['epoch']), s))
    x.report['persistence_verified'] = True
    p.wait_for_function('() => worldPreview.live.ready && gameplay.world')
    x.panel('bag'); x.panel('minimap')
    p.wait_for_function('() => !document.getElementById("minimap-canvas").hidden')
    x.shot('fresh-remaining-one')
    fresh_epoch = s['epoch']
    s = x.snapshot('before_recovery'); check(s, prior)
    require(s['epoch'] == fresh_epoch, 'Unexpected recovery before explicit resync')
    entry = s['epoch']; offset = raw.stat().st_size
    x.write('/api/resync', dict(epoch=entry),
            lambda: p.evaluate('e => worldPreview.live.post("/api/resync", {epoch:e})', entry))
    s = x.wait(lambda s: complete(s) and s['epoch'] > entry, timeout=60)
    check(s, prior); x.snapshot('recovered', s)
    x.report['recovery66'] = dict(offset=offset, **delayed_entry_proof(packets(raw, offset, s['epoch']), s))
    require([r['path'] for r in x.report['requests']] == PATHS[:3], 'Unexpected browser writes')
    p.wait_for_function('() => worldPreview.live.ready && !document.getElementById("minimap-canvas").hidden')
    x.shot('recovered-remaining-one')
    recovered_epoch = s['epoch']
    final = x.snapshot('before_normal_close'); check(final, prior)
    require(final['epoch'] == recovered_epoch, 'Unexpected recovery before close')
    x.close()
    require([r['path'] for r in x.report['requests']] == PATHS and not x.report['errors'], 'HTTP budget/browser errors')
    require(source_hashes(EXTRA) == x.source, 'Source changed during recovery')
    evidence()  # original evidence remains immutable throughout this run
    x.report.update(status='passed', source_hashes_stable=True, recovery_verified=True,
                    protected_assets_verified=True, original_evidence_stable=True)
    x.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--output')
    parser.add_argument('--gateway-pid', type=int)
    args = parser.parse_args()
    require(args.execute and args.output and args.gateway_pid and args.gateway_pid > 0,
            'Explicit root-owned execution and positive gateway pid required')
    out = (ROOT / args.output).resolve()
    require(out.parent == ROOT / 'var' and out.name.startswith('t852-delayed-recovery-actual'), 'Dedicated direct var output required')
    sys.path.insert(0, str(ROOT / 'gateway'))
    prior = evidence()
    raw = ROOT / 'var/transition-packets.ndjson'
    require(raw.exists(), 'Existing reviewed capture required')
    offset = raw.stat().st_size
    out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False,
                  gateway_pid_attested=args.gateway_pid, ended_offline=False,
                  source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  historical_report_sha256=REPORT_SHA, historical_raw_sha256=RAW_SHA,
                  historical_source_commit=SOURCE_COMMIT, historical_source_sha256=prior['source_sha256'],
                  source_use_epoch=458, source_use=prior['source_use'], use_raw_proof=prior['use_raw_proof'],
                  raw_start_offset=offset, allowed_posts=PATHS,
                  limits=['4376 completed-use persistence/recovery only; no new purchase/use/move',
                          'Source MP was full; no actual +20 claim',
                          'No interrupted-use, SQL serial, other items or Windows validation'])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        page = browser.new_page(viewport={'width': 1440, 'height': 1050})
        x = OwnedSession(page, out, report, extra_sources=EXTRA)
        try:
            run(x, raw, prior)
        except Exception as exc:
            report.update(status='failed', failure=dict(type=type(exc).__name__,
                          message=str(exc)[:200] if type(exc) is AssertionError else ''))
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try:
                if report['requests'] and report['requests'][-1]['path'] == '/api/logout':
                    require(report.get('ended_offline') is True, 'Logout already sent; inspect without retry')
                else: x.close()
            except Exception as exc: report['cleanup_error'] = type(exc).__name__
            with raw.open('rb') as stream:
                stream.seek(offset); data = stream.read()
            (out / 'packets.ndjson').write_bytes(data)
            report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k: report.get(k) for k in ('status', 'failure', 'ended_offline', 'cleanup_error')}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
