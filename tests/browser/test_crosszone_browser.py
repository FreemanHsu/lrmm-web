"""Real-server 111 -> 112 handoff and destination recovery. Leaves character on 112.
If already on 112, resumes using the saved real handoff capture, without claiming a new crossing.
"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
out=Path(__file__).resolve().parents[2]/'web'
with sync_playwright()as p:
 browser=p.chromium.launch(executable_path=CHROME,headless=True)
 page=browser.new_page(viewport={'width':1500,'height':1450});errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:18800');page.wait_for_function('!!window.worldPreview')
 page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=30000)
 def state():return page.evaluate('async()=>await worldPreview.live.get("/api/state")')
 if state()['map']=='111':
  before=state();page.locator('#live-coast').click()
  page.wait_for_function('worldPreview.live.ready&&worldPreview.data.map==="112"',timeout=90000)
  crossing={'before':before,'after':state(),'js_errors':errors.copy()}
  (out/'crosszone-first-pass.json').write_text(json.dumps(crossing,ensure_ascii=False,indent=2)+'\n')
 else:
  assert state()['map']=='112';crossing=json.loads((out/'crosszone-first-pass.json').read_text())
 a,b=crossing['before'],crossing['after']
 assert a['map']=='111' and b['map']=='112'
 assert a['transport']['zone_port']==20167 and b['transport']['zone_port']==20168
 assert b['transport']['zone_connections']==a['transport']['zone_connections']+1
 h=b['transport']['handoffs'][-1];assert (h['from_port'],h['to_port'])==(20167,20168)
 assert b['retry']==a['retry'],'A fresh login is not proof of handoff'
 assert b['packet_counts']['login:send:21']==a['packet_counts']['login:send:21']
 assert b['packet_counts']['zone:send:100']==a['packet_counts']['zone:send:100']+1
 assert b['packet_counts']['zone:send:105']==a['packet_counts']['zone:send:105']+1
 moves=[]
 def settled(cell):
  page.wait_for_function('([x,y])=>{const w=worldPreview;return w.live.ready&&!w.live.pending.size&&w.sim.player.cell.x===x&&w.sim.player.cell.y===y&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length)}',arg=cell,timeout=15000)
 def move(cell):
  epoch=state()['epoch'];last=page.evaluate('worldPreview.live.lastId')
  point=page.evaluate('([x,y])=>worldPreview.screen({x,y})',cell);box=page.locator('#world').bounding_box()
  page.mouse.click(box['x']+point['x']*box['width']/1280,box['y']+point['y']*box['height']/820)
  page.wait_for_function('(last)=>worldPreview.live.metrics.at(-1)?.request_id>last',arg=last)
  settled(cell);assert state()['epoch']==epoch
  moves.append({'target':cell,'metric':page.evaluate('worldPreview.live.metrics.at(-1)')})
 goal=[36,178]
 for _ in range(20):
  if page.evaluate('[worldPreview.sim.player.cell.x,worldPreview.sim.player.cell.y]')==goal:break
  target=page.evaluate('''([x,y])=>{const w=worldPreview,r=w.nav.find(w.sim.player.cell,{x,y});if(r.status!=='ok')throw Error('No route');for(let i=Math.min(4,r.path.length-1);i>0;i--){const p=r.path[i],n=w.nav.findNative(w.sim.player.cell,p);if(n.status==='ok'&&n.path.length<=6)return[p.x,p.y]}throw Error('No waypoint')}''',goal)
  assert target[0]>24,'Avoid return gate';move(target)
 settled(goal)
 page.wait_for_function('Object.values(worldPreview.liveWorld.entities).some(e=>e.kind===4&&e.target)',timeout=20000)
 visible=state();assert visible['map']=='112';assert all(e['kind']!=5 for e in visible['world']['entities'].values())
 # The page must consume new movement messages, not freeze an entry-only monster list.
 page.wait_for_function('async()=>{const s=await worldPreview.live.get("/api/state");return (s.packet_counts["zone:receive:120"]||0)>0}',timeout=20000)
 sample=page.evaluate('Object.values(worldPreview.liveWorld.entities).filter(e=>e.kind===4&&e.target)')
 assert sample and all(0<=v<256 for e in sample for v in e['cell']+e['target'])
 print(json.dumps({'on_112':True,'cell':goal,'monster_count':len(visible['world']['entities']),'handoff':h}),flush=True)
 target=[39,178];move(target);move(goal)
 before_fault=state();epoch=before_fault['epoch'];page.locator('#live-fault').click()
 page.wait_for_function('!worldPreview.live.ready')
 assert page.evaluate('worldPreview.command({x:40,y:178}).status')=='offline'
 page.wait_for_function('(e)=>worldPreview.live.ready&&worldPreview.live.epoch>e',arg=epoch,timeout=30000)
 page.wait_for_function('Object.values(worldPreview.liveWorld.entities).some(e=>e.kind===4)',timeout=20000)
 recovered=state();assert recovered['map']=='112' and recovered['transport']['zone_port']==20168
 assert recovered['world']['player']['cell']==goal and len(recovered['latest'])==4
 assert len(recovered['world']['pets'])==6
 assert [p['resource']for p in recovered['world']['pets'].values()if p['storage']==0]==[1318,2035,2034]
 assert all(e['received_ms']>=recovered['world']['clock']['received_ms']for e in recovered['world']['entities'].values())
 assert page.evaluate('worldPreview.live.pending.size===0&&worldPreview.sim.events.length===0&&worldPreview.sim.updates.length===0&&worldPreview.sim.clockShift===0')
 stale=page.evaluate('async(epoch)=>{try{await worldPreview.live.post("/api/move",{epoch,targets:[[36,178],[36,178],[36,178],[36,178]]});return false}catch(e){return e.message}}',epoch)
 assert isinstance(stale,str) and '变化'in stale
 move(target);move(goal)
 epoch=state()['epoch'];page.reload();page.wait_for_function('!!window.worldPreview');page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready')
 settled(goal);assert state()['epoch']==epoch and page.evaluate('worldPreview.data.map')=='112'
 page.wait_for_function('!document.querySelector("#performance").textContent.startsWith("0 FPS")')
 page.screenshot(path=str(out/'crosszone-server-check.png'),full_page=True)
 assert not errors,errors
 report={'actual_server':True,'crossing':crossing,'monster_samples':sample,'before_fault':before_fault,
  'recovered':recovered,'moves':moves,'stale_request_rejected':stale,'reload_keeps_map':True,
  'final':state(),'js_errors':errors,'entity_scope':'Moving monster markers; monster set may change while reconnecting'}
 (out/'crosszone-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'passed':True,'map':recovered['map'],'port':recovered['transport']['zone_port'],'cell':goal,'moves':len(moves),'new_entity_records':len(recovered['world']['entities']),'js_errors':errors}),flush=True)
 browser.close()
