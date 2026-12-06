"""Opt-in REAL server combat. Normal attacks/pickups only; saves evidence and stays online."""
from pathlib import Path
import json,time
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
OUT=Path(__file__).resolve().parents[2]/'web'
with sync_playwright()as p:
 browser=p.chromium.launch(executable_path=CHROME,headless=True)
 page=browser.new_page(viewport={'width':1500,'height':1400});errors=[];events=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.gameplay');page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=20000)
 page.evaluate('''()=>{window.observed=[];const f=gameplay.event.bind(gameplay);gameplay.event=e=>{observed.push(JSON.parse(JSON.stringify(e)));f(e)}}''')
 snap=lambda:page.evaluate('({epoch:worldPreview.live.epoch,map:worldPreview.data.map,cell:worldPreview.sim.player.cell,world:gameplay.world})')
 initial=snap();assert initial['map']=='112';assert initial['world']['inventory']['pocket']['5']['item']==6162
 report={'actual_server':True,'initial':initial,'kills':[],'pickups':[]}
 try:
  for index in range(2):
   target=page.evaluate('''()=>{const p=worldPreview.sim.player.cell;return Object.values(gameplay.world.entities).filter(e=>e.kind===4&&e.hp>0&&e.status!==1&&e.resource!==372).sort((a,b)=>Math.max(Math.abs(a.cell[0]-p.x),Math.abs(a.cell[1]-p.y))-Math.max(Math.abs(b.cell[0]-p.x),Math.abs(b.cell[1]-p.y)))[0]}''')
   assert target,'Move normally into a populated area of 112 and rerun'
   page.locator('#monster-list').select_option(target['key']);page.locator('#pets-attack').set_checked(index>0)
   before=snap();start=len(page.evaluate('observed'));page.locator('#battle-attack').click();print('ATTACK',index,target['key'],target['resource'],flush=True)
   page.wait_for_function('(key)=>observed.some(e=>e.type==="entity_state"&&e.key===key&&e.status===1)',arg=target['key'],timeout=60000)
   page.wait_for_timeout(700);after=snap();sample={'target':target,'before':before,'after':after,'events':page.evaluate('(n)=>observed.slice(n)',start)};report['kills'].append(sample)
   print('DEAD',index,'drops',list(after['world']['drops'].values()),flush=True)
   page.screenshot(path=str(OUT/f'gameplay-kill-{index+1}.png'),full_page=True)
   page.locator('#battle-stop').click();page.wait_for_timeout(200)
   # Pick actual items one at a time; never pick pet cores in this scoped implementation.
   for d in list(after['world']['drops'].values()):
    if d['kind']!=0:continue
    if not page.evaluate('(id)=>!!gameplay.world.drops[id]',str(d['id'])):continue
    page.locator('#drop-list').select_option(str(d['id']));beforepick=snap();start=len(page.evaluate('observed'))
    page.locator('#drop-pickup').click()
    page.wait_for_function('(id)=>!gameplay.world.drops[id]',arg=str(d['id']),timeout=30000)
    page.wait_for_timeout(200);sample={'drop':d,'before':beforepick,'after':snap(),'events':page.evaluate('(n)=>observed.slice(n)',start)};report['pickups'].append(sample)
    assert any(e['type']=='inventory_delta'for e in sample['events']),sample
    print('PICKUP',d['item'],[(e['slot'],e['item']['count']if e.get('item')else None)for e in sample['events']if e['type']=='inventory_delta'],flush=True)
   report['final']=snap();(OUT/'gameplay-browser-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
  page.screenshot(path=str(OUT/'gameplay-playable.png'),full_page=True)
  report['js_errors']=errors;report['events']=page.evaluate('observed');assert not errors,errors
 finally:
  report['final']=snap();report['js_errors']=errors;(OUT/'gameplay-browser-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));browser.close()
