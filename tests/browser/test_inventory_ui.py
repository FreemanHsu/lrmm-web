"""Offline UI check. Synthetic inventory must never be reported as live evidence."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'var' / 'inventory-ui'
OUT.mkdir(parents=True, exist_ok=True)
CHROME = os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 1100})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto((ROOT / 'web/index.html').as_uri())
    page.wait_for_function('!!window.worldPreview && !!window.gameplay')
    page.evaluate('''() => {
      window.requests=[];const live=worldPreview.live;live.ready=true;live.epoch=7;
      live.post=async(path,data)=>{requests.push({path,data});return {status:'pending'}};
      window.sample={slot:5,item:107,count:3,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
      gameplay.sync({player:{hp:100,max_hp:100},pets:{},entities:{},drops:{},pickup_pending:{},combat:{},inventory:{pocket:{5:{...sample}},equipment:{}}});
    }''')
    source = page.locator('#bag-grid [data-slot="5"]')
    target = page.locator('#bag-grid [data-slot="79"]')
    source.click()
    target.click()
    page.locator('#inventory-cancel').click()
    assert page.evaluate('requests.length') == 0
    assert page.locator('#inventory-move').is_disabled()
    source.click()
    target.click()
    page.locator('#inventory-move').click()
    page.wait_for_function('requests.length===1 && !gameplay.busy')
    request = page.evaluate('requests[0]')
    assert request['path'] == '/api/inventory/move'
    assert request['data']['source_slot'] == 5 and request['data']['target_slot'] == 79
    assert request['data']['epoch'] == 7 and request['data']['expected']['count'] == 3
    assert page.evaluate('gameplay.world.inventory.pocket[5].count===3 && !gameplay.world.inventory.pocket[79]')
    page.evaluate("gameplay.event({type:'inventory_operation',operation:{status:'pending'}})")
    assert page.locator('#inventory-move').is_disabled()
    assert source.is_disabled()
    page.evaluate("gameplay.event({type:'inventory_delta',slot:5,item:null})")
    assert page.locator('#bag-grid [data-slot="5"]').get_attribute('data-item') is None
    page.evaluate("gameplay.event({type:'inventory_delta',slot:79,item:{...sample,slot:79}})")
    page.evaluate("gameplay.event({type:'inventory_operation',operation:{status:'confirmed'}})")
    assert target.get_attribute('data-count') == '3'
    assert '确认' in page.locator('#inventory-status').inner_text()
    page.locator('#bag-grid').screenshot(path=str(OUT / 'confirmed.png'))
    page.evaluate("worldPreview.live.ready=false;gameplay.event({type:'phase',phase:'reconnecting'})")
    assert source.is_disabled() and target.is_disabled()
    assert not errors, errors
    report = {'kind': 'offline synthetic UI', 'cancel_sends_nothing': True,
              'send_does_not_move_inventory': True, 'pending_blocks_repeat': True,
              'server_deltas_replace_slots': True, 'disconnect_clears_selection': True,
              'js_errors': errors}
    (OUT / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))
    browser.close()
