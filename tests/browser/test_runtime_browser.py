"""Exercise the seven recorded update streams in the actual offline renderer."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
import json
out=Path(__file__).resolve().parents[2]/'web'
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=CHROME,headless=True)
 page=browser.new_page(viewport={'width':1500,'height':1250});errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((out/'index.html').as_uri()+'?map=111');page.wait_for_function('!!window.worldPreview')
 assert page.evaluate('worldPreview.sim.player.budget')==5
 assert page.evaluate('worldPreview.sim.planner')=='native'
 cases=[]
 for i in range(7):
  page.locator('#replay-case').select_option(str(i));page.locator('#replay').click()
  page.wait_for_function('(i)=>worldPreview.replay?.name===RUNTIME_CALIBRATION.cases[i].name',arg=i)
  page.evaluate('worldPreview.setPaused(true);worldPreview.advance(3000)')
  result=page.evaluate('''()=>{const w=worldPreview;return {name:w.replay.name,map:w.data.map,cells:[w.sim.player,...w.sim.pets].map(a=>[a.cell.x,a.cell.y]),expected:w.replay.actors.map(a=>a.update.target),events:w.sim.events,actions:[w.sim.player,...w.sim.pets].map(a=>a.action),pending:w.sim.updates.length}}''')
  assert result['map']=='057';assert result['cells']==result['expected'];assert result['actions']==[0]*4;assert result['pending']==0
  assert len(result['events'])==4
  cases.append(result)
 # Pause exactly at replay initialization, advance across independent update times.
 page.evaluate('async()=>{await worldPreview.playReplay(1);worldPreview.setPaused(true)}')
 assert page.evaluate('worldPreview.sim.events.length')==1
 page.evaluate('worldPreview.advance(50)');assert page.evaluate('worldPreview.sim.events.length')==1
 page.evaluate('worldPreview.advance(25)');assert page.evaluate('worldPreview.sim.events.length')==4
 page.locator('#world').screenshot(path=str(out/'runtime-replay-check.png'))
 page.locator('#reset').click();assert page.evaluate('worldPreview.replay===null&&worldPreview.sim.updates.length===0')
 # Manual clicks use the selected emulator policy, not the previous replay stream.
 page.evaluate('worldPreview.command({x:70,y:104})')
 assert page.evaluate('worldPreview.replay===null')
 page.locator('#map').select_option('111');page.wait_for_function('worldPreview.data.map==="111"')
 assert page.evaluate('worldPreview.sim.updates.length')==0
 assert not errors,errors
 report={'offline':True,'native_default':True,'calibrated_budget':5,'replays':cases,'independent_entity_update_times':True,'reset_and_map_clear_pending_updates':True,'js_errors':errors}
 (out/'runtime-browser-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({'replays':len(cases),'independent_updates':True,'js_errors':errors}));browser.close()
