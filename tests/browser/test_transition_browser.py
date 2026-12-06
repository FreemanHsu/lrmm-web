"""Opt-in real-server 057 -> 111 transfer, visibility and reconnect validation.

May resume on 111 using transition-first-pass.json from a recorded actual transfer.
Leaves the existing test character on 111 at the tested NPC-view location.
"""
from pathlib import Path
import json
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
 initial=state()
 if initial['map']=='057':
  page.locator('#live-travel').click()
  page.wait_for_function('!document.querySelector("#npc-dialog").hidden',timeout=90000)
  before=state();dialog=before['dialog'];page.locator('#npc-snow').click()
  page.wait_for_function('worldPreview.live.ready&&worldPreview.data.map==="111"',timeout=30000)
  transfer={'before':before,'dialog':dialog,'after':state(),'js_errors':errors.copy()}
  (out/'transition-first-pass.json').write_text(json.dumps(transfer,ensure_ascii=False,indent=2)+'\n')
 else:
  assert initial['map']=='111'
  transfer=json.loads((out/'transition-first-pass.json').read_text())
 assert transfer['before']['map']=='057' and transfer['after']['map']=='111'
 assert transfer['after']['epoch']>transfer['before']['epoch']
 assert transfer['after']['transitions'][-1]['from_map']=='057'
 assert transfer['after']['transitions'][-1]['to_map']=='111'
 assert all(e['resource']in [25,56,66,75,89,271,281,927,960] for e in transfer['after']['world']['entities'].values()),'Old map NPCs must not survive entry'
 assert transfer['after']['packet_counts']['zone:send:105']==transfer['before']['packet_counts']['zone:send:105']+1
 assert transfer['after']['packet_counts']['zone:send:100']==transfer['before']['packet_counts']['zone:send:100'],'Same-server transfer must reuse TCP authentication'
 assert [p['resource']for p in transfer['after']['world']['pets'].values()if p['storage']==0]==[1318,2035,2034]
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
 def walk(goal):
  for _ in range(80):
   current=page.evaluate('[worldPreview.sim.player.cell.x,worldPreview.sim.player.cell.y]')
   if current==goal:return
   cell=page.evaluate('''([x,y])=>{const w=worldPreview,r=w.nav.find(w.sim.player.cell,{x,y});if(r.status!=='ok')throw Error('No safe route');for(let i=Math.min(4,r.path.length-1);i>0;i--){const p=r.path[i],n=w.nav.findNative(w.sim.player.cell,p);if(n.status==='ok'&&n.path.length<=6)return [p.x,p.y]}throw Error('No native waypoint')}''',goal)
   move(cell)
  raise AssertionError('Walking did not finish')
 # These three NPC definitions/positions were read from the real server S_Data.s_npc.
 expected={75:[138,89],281:[133,89],960:[118,89]}
 goal=[132,100];walk(goal)
 page.wait_for_function('(resources)=>resources.every(r=>Object.values(worldPreview.liveWorld.entities).some(e=>e.resource===r))',arg=list(expected),timeout=10000)
 visible=state();entities=list(visible['world']['entities'].values())
 for resource,cell in expected.items():assert any(e['resource']==resource and e['cell']==cell for e in entities)
 assert not any(e['resource']==283 for e in entities),'Old teleporter cannot leak into 111'
 assert page.evaluate('worldPreview.data.map')=='111'
 print(json.dumps({'map':visible['map'],'cell':goal,'entities':entities,'walk_moves':len(moves)},ensure_ascii=False),flush=True)
 # Short out-and-back on the destination map confirms independent per-pet updates.
 target=page.evaluate('''([x,y])=>{const w=worldPreview;for(const [dx,dy]of [[3,0],[-3,0],[0,3],[0,-3]]){let p={x:x+dx,y:y+dy};if(w.nav.findNative({x,y},p).status==='ok'&&w.nav.findNative(p,{x,y}).status==='ok')return[p.x,p.y]}throw Error('No reversible route')}''',goal)
 move(target);move(goal)
 epoch=state()['epoch'];page.locator('#live-fault').click()
 page.wait_for_function('!worldPreview.live.ready')
 page.wait_for_function('(e)=>worldPreview.live.ready&&worldPreview.live.epoch>e',arg=epoch,timeout=30000)
 page.wait_for_function('(resources)=>resources.every(r=>Object.values(worldPreview.liveWorld.entities).some(e=>e.resource===r))',arg=list(expected))
 recovered=state();assert recovered['map']=='111';assert recovered['world']['player']['cell']==goal
 assert len(recovered['latest'])==4 and len(recovered['world']['pets'])==6
 assert sorted((e['resource'],e['cell'])for e in recovered['world']['entities'].values())==sorted((e['resource'],e['cell'])for e in visible['world']['entities'].values())
 assert page.evaluate('worldPreview.live.pending.size===0&&worldPreview.sim.events.length===0&&worldPreview.sim.updates.length===0&&worldPreview.sim.clockShift===0')
 # HTTP request from an obsolete map/session cannot be applied to the new one.
 stale=page.evaluate('async(epoch)=>{try{await worldPreview.live.post("/api/move",{epoch,targets:[[132,100],[132,100],[132,100],[132,100]]});return false}catch(e){return e.message}}',epoch)
 assert isinstance(stale,str) and '变化'in stale
 move(target);move(goal)
 # Reload adopts the new map instead of resetting to the local 057 spawn.
 epoch=state()['epoch'];page.reload();page.wait_for_function('!!window.worldPreview');page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready')
 settled(goal);assert state()['epoch']==epoch and page.evaluate('worldPreview.data.map')=='111'
 page.wait_for_function('!document.querySelector("#performance").textContent.startsWith("0 FPS")');page.screenshot(path=str(out/'transition-server-check.png'),full_page=True)
 assert not errors,errors
 report={'actual_server':True,'native_client_required':False,'transfer':transfer,'destination_visibility':visible,
  'expected_npcs':expected,'destination_moves':moves,'recovered':recovered,'stale_request_rejected':stale,
  'reload_keeps_map':True,'final':state(),'js_errors':errors}
 (out/'transition-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'passed':True,'destination_moves':len(moves),'recovered_map':recovered['map'],'recovered_cell':goal,'entities':len(recovered['world']['entities']),'js_errors':errors}),flush=True)
 browser.close()
