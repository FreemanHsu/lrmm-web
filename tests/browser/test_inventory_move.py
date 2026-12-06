"""Opt-in REAL SERVER check: move HP potions 18->79->18 and verify relog persistence.

Requires the main agent's exclusive lease and the exact non-expiring test stack.
Never consumes items, automatically retries a move, or logs credentials/tokens.
On failure, saves observed state for deliberate reconciliation; no blind rollback.
"""
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'var' / 'inventory-live'
OUT.mkdir(parents=True, exist_ok=True)
CHROME = os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
SOURCE, TARGET, ITEM = 18, 79, 3704


def stable(inventory):
    return {kind: {slot: {key: value for key, value in item.items() if key != 'duration'}
                   for slot, item in rows.items()} for kind, rows in inventory.items()}


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 1100})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    report = {'actual_server': True, 'native_client_required': False,
              'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'source_sha256': {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                for folder in ('gateway', 'web') for path in (ROOT / folder).iterdir()
                                if path.suffix in ('.py', '.js', '.html') and not path.name.endswith('-assets.js')
                                and path.name not in ('game-catalog.js', 'animations.js', 'maps.js', 'world.js')},
              'steps': [], 'status': 'running'}

    def state():
        return page.evaluate('worldPreview.live.get("/api/state")')

    def record(label):
        s = state()
        w = s.get('world')
        entry = {'step': label, 'epoch': s['epoch'], 'phase': s['phase'],
                 'map': w['map'] if w else None, 'cell': w['player']['cell'] if w else None,
                 'inventory': w['inventory'] if w else None,
                 'operation': w.get('inventory_operation') if w else None}
        report['steps'].append(entry)
        (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        return s

    def login():
        page.locator('#live-connect').click()
        page.wait_for_function('worldPreview.live.ready', timeout=40000)

    def relog():
        page.locator('#live-disconnect').click()
        page.wait_for_function('!worldPreview.liveMode && !worldPreview.live.ready')
        page.wait_for_timeout(500)
        login()

    def move(source, target):
        page.locator(f'#bag-grid [data-slot="{source}"]').click()
        page.locator(f'#bag-grid [data-slot="{target}"]').click()
        page.locator('#inventory-move').click()
        page.wait_for_function('''([source,target])=>{
          const w=gameplay.world,o=w?.inventory_operation;
          return o?.status==='confirmed'&&o.source_slot===source&&o.target_slot===target&&
            !w.inventory.pocket[source]&&w.inventory.pocket[target]?.item===3704;
        }''', arg=[source, target], timeout=15000)

    try:
        page.goto('http://127.0.0.1:18800/')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay')
        login()
        before = record('before')
        original = stable(before['world']['inventory'])
        item = before['world']['inventory']['pocket'][str(SOURCE)]
        assert item['item'] == ITEM and item['count'] > 0 and item['duration'] == 0
        assert str(TARGET) not in before['world']['inventory']['pocket']
        count = before['packet_counts'].get('zone:send:131', 0)
        page.locator(f'#bag-grid [data-slot="{SOURCE}"]').click()
        page.locator(f'#bag-grid [data-slot="{TARGET}"]').click()
        page.locator('#inventory-cancel').click()
        assert state()['packet_counts'].get('zone:send:131', 0) == count
        report['cancel_without_send'] = True
        # Occupied target is rejected locally without touching the game server.
        refusal = page.evaluate('''async obj=>{try{await worldPreview.live.post('/api/inventory/move',obj);return null}catch(e){return e.message}}''',
                                {'epoch': before['epoch'], 'request_id': 'live-occupied-target',
                                 'source_slot': SOURCE, 'target_slot': 1, 'expected': item})
        assert refusal and state()['packet_counts'].get('zone:send:131', 0) == count
        report['local_occupied_rejection'] = refusal
        move(SOURCE, TARGET)
        moved = record('moved')
        assert moved['world']['inventory']['pocket'][str(TARGET)]['count'] == item['count']
        operation = moved['world']['inventory_operation']
        replay = {'epoch': moved['epoch'], 'request_id': operation['request_id'],
                  'source_slot': SOURCE, 'target_slot': TARGET, 'expected': item}
        result = page.evaluate('obj=>worldPreview.live.post("/api/inventory/move",obj)', replay)
        assert result['status'] == 'confirmed'
        assert state()['packet_counts'].get('zone:send:131', 0) == count + 1
        report['duplicate_http_did_not_resend'] = True
        page.reload()
        page.wait_for_function('!!window.worldPreview')
        login()
        refreshed = record('page_refreshed')
        assert refreshed['epoch'] == moved['epoch']
        assert stable(refreshed['world']['inventory']) == stable(moved['world']['inventory'])
        relog()
        saved = record('relogged_with_moved_stack')
        assert stable(saved['world']['inventory']) == stable(moved['world']['inventory'])
        stale = page.evaluate('''async obj=>{try{await worldPreview.live.post('/api/inventory/move',obj);return null}catch(e){return e.message}}''', replay)
        assert stale
        report['old_epoch_rejected'] = stale
        move(TARGET, SOURCE)
        restored = record('restored_original_slot')
        assert stable(restored['world']['inventory']) == original
        relog()
        final = record('relogged_original_inventory')
        assert stable(final['world']['inventory']) == original
        assert final['world']['map'] == before['world']['map']
        assert final['world']['player']['cell'] == before['world']['player']['cell']
        page.locator('#bag-grid').screenshot(path=str(OUT / 'restored.png'))
        assert not errors, errors
        page.locator('#live-disconnect').click()
        page.wait_for_function('!worldPreview.liveMode')
        offline = record('normal_logout')
        assert offline['phase'] == 'offline'
        report.update(status='passed', js_errors=errors, ended_offline=True,
                      limits=['server-side silent rejection not induced', 'mid-move network loss only tested offline',
                              'SQL verification is a separate step', 'only full stack to empty slot; no split/merge/swap'])
    except Exception as error:
        report.update(status='failed', error=type(error).__name__ + ': ' + str(error), js_errors=errors)
        try:
            record('failure_observed_state')
        except Exception:
            pass
        raise
    finally:
        (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'status': report['status'], 'steps': [x['step'] for x in report['steps']],
                          'output': str(OUT / 'report.json')}, ensure_ascii=False), flush=True)
        browser.close()
