"""Opt-in actual-server faults at combat, ground-drop and confirmed inventory boundaries."""
from pathlib import Path
import json,time
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
OUT=Path(__file__).resolve().parents[2]/'web'
with sync_playwright()as p:
 b=p.chromium.launch(executable_path=CHROME,headless=True)
 page=b.new_page(viewport={'width':1500,'height':1400});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.gameplay');page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=20000)
 page.evaluate('''()=>{window.observed=[];const f=gameplay.event.bind(gameplay);gameplay.event=e=>{observed.push(JSON.parse(JSON.stringify(e)));f(e);if(window.cutAfterInventory&&e.type==='inventory_delta'){window.cutAfterInventory=false;worldPreview.live.fault(1000)}}}''')
 snap=lambda:page.evaluate('({epoch:worldPreview.live.epoch,map:worldPreview.data.map,cell:worldPreview.sim.player.cell,selected:gameplay.selected,selectedDrop:gameplay.selectedDrop,world:gameplay.world})')
 def move(goal):
  page.evaluate('''async goal=>{const w=worldPreview,epoch=w.live.epoch;for(let n=0;n<150;n++){if(!w.live.ready||w.live.epoch!==epoch)throw Error('session changed');if(w.live.pending.size||w.sim.player.route.length){await new Promise(r=>setTimeout(r,100));continue}const r=w.nav.find(w.sim.player.cell,goal);if(r.status!=='ok')throw Error('No route');if(r.path.length<=1)return;let t=r.path[1];for(let i=Math.min(6,r.path.length-1);i>0;i--){const q=w.nav.findNative(w.sim.player.cell,r.path[i]);if(q.status==='ok'&&q.path.length<10){t=r.path[i];break}}w.command(t);await new Promise(r=>setTimeout(r,250))}throw Error('walk timeout')}''',goal)
 def recovered(epoch):
  page.wait_for_function('(e)=>worldPreview.live.ready&&worldPreview.live.epoch>e',arg=epoch,timeout=30000)
  result=snap();assert result['selected']is None and result['selectedDrop']is None;assert result['world']['combat']['target']is None;assert not result['world']['pickup_pending'];return result
 def target():
  return page.evaluate('''()=>{const p=worldPreview.sim.player.cell;return Object.values(gameplay.world.entities).filter(e=>e.kind===4&&e.hp>0&&e.status!==1).sort((a,b)=>Math.max(Math.abs(a.cell[0]-p.x),Math.abs(a.cell[1]-p.y))-Math.max(Math.abs(b.cell[0]-p.x),Math.abs(b.cell[1]-p.y)))[0]}''')
 report={'actual_server':True,'initial':snap()}
 try:
  move({'x':46,'y':166});report['movement']=snap();print('MOVED',report['movement']['cell'],flush=True)
  t=target();assert t
  page.locator('#monster-list').select_option(t['key']);start=len(page.evaluate('observed'));page.locator('#battle-attack').click()
  page.wait_for_function('(n)=>observed.slice(n).some(e=>e.type==="combat"&&e.source.startsWith("3:"))',arg=start,timeout=30000)
  before=snap();page.locator('#live-fault').click();after=recovered(before['epoch']);report['combat_fault']={'before':before,'after':after};print('COMBAT RECOVERED',after['epoch'],flush=True)
  # Finishing a normally encountered monster is authorized; random drops remain real.
  for attempt in range(5):
   t=target()
   if not t:move({'x':46,'y':166});t=target()
   assert t
   page.locator('#monster-list').select_option(t['key']);page.locator('#pets-attack').check();page.locator('#battle-attack').click();key=t['key']
   page.wait_for_function('(key)=>observed.some(e=>e.type==="entity_state"&&e.key===key&&e.status===1)',arg=key,timeout=60000)
   page.wait_for_timeout(500);page.locator('#battle-stop').click();page.wait_for_timeout(100)
   drops=list(snap()['world']['drops'].values());items=[d for d in drops if d['kind']==0]
   if items:break
  assert items,'No drop samples obtained'
  before=snap();page.locator('#live-fault').click();after=recovered(before['epoch']);report['ground_fault']={'before':before,'after':after}
  page.wait_for_function('Object.values(gameplay.world.drops).some(d=>d.kind===0)',timeout=5000);after=snap();report['ground_fault']['after']=after
  items=[d for d in after['world']['drops'].values()if d['kind']==0];assert items,'Ground items failed to resynchronize'
  print('GROUND RECOVERED',after['epoch'],items,flush=True)
  d=items[0]
  # Out-of-range requests must not locally mutate the bag, even while a drop is known.
  goal=page.evaluate('''cell=>{const w=worldPreview;for(let dx=-7;dx<=7;dx++)for(let dy=-7;dy<=7;dy++){if(Math.max(Math.abs(dx),Math.abs(dy))<5)continue;const p={x:cell[0]+dx,y:cell[1]+dy};if(w.nav.walkable(p)&&w.nav.find(w.sim.player.cell,p).status==='ok')return p}throw Error('No far cell')}''',d['cell']);move(goal)
  before=snap();assert str(d['id'])in before['world']['drops'];start=len(page.evaluate('observed'))
  duplicate=page.evaluate('''async id=>Promise.all([0,1].map(async()=>{try{return await gameplay.post('/api/pickup',{drop_id:id})}catch(e){return {error:e.message}}}))''',d['id'])
  page.wait_for_timeout(2300);after=snap();assert before['world']['inventory']==after['world']['inventory'];assert any('error'in r for r in duplicate);assert not after['world']['pickup_pending'];assert any(e['type']=='pickup_unconfirmed'for e in page.evaluate('(n)=>observed.slice(n)',start));report['far_duplicate']={'before':before,'after':after,'results':duplicate};print('FAR/DUPLICATE rejected without inventory change',flush=True)
  page.locator('#drop-list').select_option(str(d['id']));before=snap();page.evaluate('window.cutAfterInventory=true');page.locator('#drop-pickup').click();after=recovered(before['epoch']);report['inventory_fault']={'drop':d,'before':before,'after':after}
  def total(s):return sum(i['count']for i in s['world']['inventory']['pocket'].values()if i['item']==d['item'])
  assert total(after)==total(before)+d['count'];assert str(d['id'])not in after['world']['drops'];print('INVENTORY RECOVERED',after['epoch'],'item',d['item'],total(before),total(after),flush=True)
  old=page.evaluate('''async e=>{const r=[];for(const [path,data]of [['/api/attack',{target:'4:1'}],['/api/pickup',{drop_id:0}],['/api/stop',{}]]){try{r.push(await worldPreview.live.post(path,{...data,epoch:e}))}catch(x){r.push({error:x.message})}}return r}''',before['epoch']);assert all('error'in r for r in old);report['old_requests']=old
  # Normal logout/relogin must restore the same slot/item/count set, independent of timed durations.
  before=snap();page.locator('#live-disconnect').click();page.wait_for_function('!worldPreview.live.ready');page.wait_for_timeout(2000);page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=20000);after=snap()
  normalize=lambda s:{name:sorted((int(slot),i['item'],i['count'])for slot,i in s['world']['inventory'][name].items())for name in ('pocket','equipment')}
  assert normalize(before)==normalize(after);report['logout_relogin']={'before':before,'after':after,'compared':'all pocket/equipment slot,item,count tuples'};report['final']=after
  page.screenshot(path=str(OUT/'gameplay-playable.png'),full_page=True);assert not errors,errors
 finally:
  report['events']=page.evaluate('observed');report['js_errors']=errors;report['final']=snap();(OUT/'gameplay-recovery-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));b.close()
