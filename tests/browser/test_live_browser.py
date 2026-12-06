"""Opt-in integration: sends short, reversible movements to the existing test session."""
from pathlib import Path
import json,time,statistics
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
out=Path(__file__).resolve().parents[2]/'web'
with sync_playwright()as p:
 browser=p.chromium.launch(executable_path=CHROME,headless=True)
 page=browser.new_page(viewport={'width':1500,'height':1400});errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.worldPreview')
 page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=10000)
 assert page.evaluate('worldPreview.liveMode')
 assert page.evaluate('worldPreview.sim.player.cell')=={'x':70,'y':104}
 results=[]
 for index,(delay,enabled) in enumerate([(0,True)]*6+[(250,True),(250,False),(750,True),(750,False),(1500,True),(1500,False)]):
  # Re-anchor independently so clock corrections from the preceding experiment do not leak.
  if index:
   page.evaluate('worldPreview.live.connect()');page.wait_for_function('worldPreview.live.ready')
  page.locator('#catchup').set_checked(enabled)
  page.evaluate('(ms)=>worldPreview.live.delay(ms)',delay)
  target={'x':65,'y':99}if index%2==0 else {'x':70,'y':104}
  before=page.evaluate('({pos:{...worldPreview.sim.player.pos},events:worldPreview.sim.events.length,last:worldPreview.live.lastId})')
  point=page.evaluate('(c)=>worldPreview.screen(c)',target);box=page.locator('#world').bounding_box()
  start=time.monotonic()
  page.mouse.click(box['x']+point['x']*box['width']/1280,box['y']+point['y']*box['height']/820)
  page.wait_for_function('(last)=>worldPreview.live.metrics.at(-1)?.request_id>last',arg=before['last'],timeout=5000)
  if delay>=250:
   assert page.evaluate('worldPreview.sim.player.pos')==before['pos'],'Moved before delayed authority'
  page.wait_for_function('(target)=>{const w=worldPreview;return w.live.pending.size===0&&w.sim.player.cell.x===target.x&&w.sim.player.cell.y===target.y&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length)}',arg=target,timeout=10000)
  result=page.evaluate('''()=>{const w=worldPreview;return {metric:w.live.metrics.at(-1),events:w.sim.events,catchup:w.sim.catchupEvents,shift:w.sim.clockShift,player:w.sim.player.cell,pets:w.sim.pets.map(a=>a.cell),received:w.live.received.slice(-4),serverClock:w.live.serverNow()}}''')
  result.update(delay_ms=delay,catchup_enabled=enabled,wall_duration_ms=(time.monotonic()-start)*1000)
  assert result['player']==target
  assert len(result['events'])==4
  if delay==1500 and enabled:assert any(e['budget']>5 for e in result['catchup']),result
  if not enabled:assert not result['catchup'],result
  results.append(result)
  print(json.dumps({'case':index,'delay':delay,'catchup':enabled,'rtt':result['metric']['rtt_ms'],'budgets':[e['budget']for e in result['catchup']],'duration':result['wall_duration_ms']}),flush=True)
 page.evaluate('worldPreview.live.delay(0)');page.locator('#catchup').check()
 page.screenshot(path=str(out/'live-server-check.png'),full_page=True)
 assert not errors,errors
 rtts=[r['metric']['rtt_ms']for r in results]
 report={'actual_server':True,'transport':'HTTP/SSE local bridge -> SSH -> mini ZoneServer','authentication':'Existing original-client session','cases':results,'response_ms':{'min':min(rtts),'median':statistics.median(rtts),'max':max(rtts)},'artificial_delay_applies_to_preview_only':True,'restored_cell':[70,104],'js_errors':errors}
 (out/'live-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report['response_ms']));browser.close()
