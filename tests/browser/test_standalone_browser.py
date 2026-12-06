"""Opt-in real-server integration. Existing native client must be signed out."""
from pathlib import Path
import json,time
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
out=Path(__file__).resolve().parents[2]/'web'
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=CHROME,headless=True)
 page=browser.new_page(viewport={'width':1500,'height':1450});errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.worldPreview')
 page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=30000)
 def state():return page.evaluate('async()=>await worldPreview.live.get("/api/state")')
 initial=state();assert initial['mode']=='standalone' and initial['phase']=='online'
 assert initial['world']['clock']['source']=='map_entry'
 start=initial['world']['player']['cell'];assert len(initial['latest'])==4
 assert initial['world']['player']['budget']==5
 page.wait_for_function('Object.keys(worldPreview.liveWorld.entities).length>=5')
 assert page.evaluate('[worldPreview.sim.player.cell.x,worldPreview.sim.player.cell.y]')==start
 target=page.evaluate('''([x,y])=>{const n=worldPreview.nav;for(const [dx,dy]of [[-4,-4],[4,4],[-4,4],[4,-4],[-4,0],[4,0]]){const g={x:x+dx,y:y+dy},a=n.findNative({x,y},g),b=n.findNative(g,{x,y});if(a.status==='ok'&&b.status==='ok'&&a.path.length>=4&&a.path.length<10)return [g.x,g.y]}throw Error('No short reversible test route')}''',start)
 def click(cell):
  point=page.evaluate('([x,y])=>worldPreview.screen({x,y})',cell);box=page.locator('#world').bounding_box()
  page.mouse.click(box['x']+point['x']*box['width']/1280,box['y']+point['y']*box['height']/820)
 def settled(cell):
  page.wait_for_function('([x,y])=>{const w=worldPreview;return w.live.ready&&w.live.pending.size===0&&w.sim.player.cell.x===x&&w.sim.player.cell.y===y&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length)}',arg=cell,timeout=15000)
 def move(cell):
  epoch=state()['epoch'];last=page.evaluate('worldPreview.live.lastId');click(cell)
  page.wait_for_function('(last)=>worldPreview.live.metrics.at(-1)?.request_id>last',arg=last)
  settled(cell);assert state()['epoch']==epoch,'Movement must finish without an unrequested reconnect'
  metric=page.evaluate('worldPreview.live.metrics.at(-1)');assert metric;return metric
 moves=[move(target),move(start)]
 print(json.dumps({'independent_login':True,'start':start,'target':target,'moves':moves}),flush=True)
 # Idle transport failure: re-authenticate all three stages and replace snapshot/clock.
 old_epoch=state()['epoch'];page.locator('#live-fault').click()
 page.wait_for_function('!worldPreview.live.ready')
 page.wait_for_function('(e)=>worldPreview.live.ready&&worldPreview.live.epoch>e',arg=old_epoch,timeout=30000)
 recovered=state();assert recovered['world']['player']['cell']==start
 assert page.evaluate('worldPreview.sim.events.length===0&&worldPreview.sim.updates.length===0&&worldPreview.sim.clockShift===0')
 print(json.dumps({'idle_reconnect_epoch':recovered['epoch']}),flush=True)
 # Delay real authority, cut socket before SSE delivery, then prove stale updates cannot leak.
 page.locator('#live-delay').select_option('1500')
 page.wait_for_function('async()=>(await worldPreview.live.get("/api/state")).delay_ms===1500')
 old_epoch=state()['epoch'];before=page.evaluate('({...worldPreview.sim.player.pos})');last=page.evaluate('worldPreview.live.lastId')
 click(target);page.wait_for_function('(last)=>worldPreview.live.metrics.at(-1)?.request_id>last',arg=last)
 assert page.evaluate('worldPreview.sim.player.pos')==before
 page.locator('#live-fault').click();page.wait_for_function('!worldPreview.live.ready')
 blocked=page.evaluate('worldPreview.command({x:70,y:104}).status');assert blocked=='offline'
 page.wait_for_function('(e)=>worldPreview.live.ready&&worldPreview.live.epoch>e',arg=old_epoch,timeout=30000)
 late_recovered=state();assert late_recovered['dropped_old_updates']>=4
 assert page.evaluate('worldPreview.live.pending.size===0&&worldPreview.sim.events.length===0')
 assert page.evaluate('[worldPreview.sim.player.cell.x,worldPreview.sim.player.cell.y]')==late_recovered['world']['player']['cell']
 page.locator('#live-delay').select_option('0');page.wait_for_function('async()=>(await worldPreview.live.get("/api/state")).delay_ms===0')
 if page.evaluate('[worldPreview.sim.player.cell.x,worldPreview.sim.player.cell.y]')!=start:moves.append(move(start))
 print(json.dumps({'late_reconnect_epoch':late_recovered['epoch'],'dropped_old_updates':late_recovered['dropped_old_updates'],'authoritative_reentry_cell':late_recovered['world']['player']['cell']}),flush=True)
 # Reload only the web page: adopt the owned session without another game login.
 epoch=state()['epoch'];page.reload();page.wait_for_function('!!window.worldPreview');page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready')
 assert state()['epoch']==epoch;settled(start)
 # Intentional logout stays offline. Subsequent login loads persisted coordinates, not local spawn.
 page.locator('#live-disconnect').click();page.wait_for_function('!worldPreview.liveMode')
 offline=page.evaluate('async()=>await (await fetch("/api/state")).json()');assert offline['phase']=='offline' and not offline['ready']
 page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=30000)
 final=state();assert final['epoch']>epoch;assert final['world']['player']['cell']==start
 moves.extend([move(target),move(start)])
 page.wait_for_function('Object.keys(worldPreview.liveWorld.entities).length>=5')
 page.screenshot(path=str(out/'standalone-server-check.png'),full_page=True)
 assert not errors,errors
 report={'actual_server':True,'native_client_required':False,'initial':initial,'test_start':start,'test_target':target,
  'moves':moves,'idle_recovery':recovered,'late_update_recovery':late_recovered,'blocked_while_disconnected':blocked,
  'reload_reuses_owned_session':True,'explicit_logout_stayed_offline':offline['phase']=='offline',
  'fresh_login_restored_server_position':True,'final':state(),'js_errors':errors}
 (out/'standalone-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'passed':True,'movements':len(moves),'epochs':[initial['epoch'],recovered['epoch'],late_recovered['epoch'],final['epoch']],'js_errors':errors}),flush=True)
 browser.close()
