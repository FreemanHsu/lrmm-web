"""Opt-in real login after repository migration; no movement/attack/pickup."""
from pathlib import Path
import json,os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
with sync_playwright()as p:
 b=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
 page=b.new_page(viewport={'width':1500,'height':1400});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:'+os.environ.get('LRMM_HTTP_PORT','18800'));page.wait_for_function('!!window.gameplay');page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=20000)
 state=page.evaluate('worldPreview.live.get("/api/state")');world=state['world'];assert state['mode']=='standalone'and state['transport']['zone_port']==20168
 actual={n:sorted([int(slot),i['item'],i['count']]for slot,i in world['inventory'][n].items())for n in ('pocket','equipment')}
 baseline=json.loads((ROOT/'docs/evidence/gameplay-delivery.json').read_text())['persisted_inventory'];assert actual==baseline
 page.wait_for_function('gameplay.icons.complete&&gameplay.icons.naturalWidth>0&&Object.values(gameplay.images).every(i=>i.complete&&i.naturalWidth>0)')
 assert len(world['pets'])==6 and world['combat']['target']is None and not world['pickup_pending'];assert not errors
 report={'actual_server':True,'mode':state['mode'],'port':state['transport']['zone_port'],'map':world['map'],'cell':world['player']['cell'],'player_hp':world['player']['hp'],'pets':len(world['pets']),'pocket_slots':len(actual['pocket']),'equipment_slots':len(actual['equipment']),'inventory_matches_prior_persisted_state':True,'js_errors':errors,'operations':['independent login','read inventory'],'no_movement_attack_or_pickup':True}
 (ROOT/'var/repository-login.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));page.screenshot(path=str(ROOT/'var/repository-login.png'),full_page=True);print(json.dumps(report,ensure_ascii=False));b.close()
