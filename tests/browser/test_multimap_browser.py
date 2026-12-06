from pathlib import Path
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
import json
out=Path(__file__).resolve().parents[2]/'web'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME,headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1200});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((out/'index.html').as_uri());page.wait_for_function('!!window.worldPreview');page.evaluate('worldPreview.setPaused(true)')
    for map_id in ['111','112','057','111']:
        page.locator('#map').select_option(map_id);page.wait_for_function('(id)=>worldPreview.data.map===id',arg=map_id)
        assert page.evaluate('worldPreview.sim.player.route.length')==0
        assert page.evaluate('worldPreview.data.map')==map_id
    candidates=page.evaluate('''()=>{const w=worldPreview,s=w.sim.player.cell;let target=null,blocked=null;
      for(let x=s.x-14;x<=s.x+14;x++)for(let y=s.y-14;y<=s.y+14;y++){
       const c={x,y},p=w.screen(c);if(p.x<80||p.x>1200||p.y<100||p.y>740)continue;
       if(!w.nav.walkable(c))blocked??=c;else{const r=w.sim.find(s,c);if(r.status==='ok'&&r.path.length>8)target=c;}
      }return {target,blocked}}''')
    assert all(candidates.values()),candidates
    page.locator('#world').screenshot(path=str(out/'map-111-check.png'))
    def click(c):
        page.locator('#world').scroll_into_view_if_needed()
        pos=page.evaluate('(c)=>worldPreview.screen(c)',c);box=page.locator('#world').bounding_box()
        page.mouse.click(box['x']+pos['x']*box['width']/1280,box['y']+pos['y']*box['height']/820)
    click(candidates['target']);assert '已请求' in page.locator('#status').inner_text()
    page.evaluate('worldPreview.advance(500)');assert page.evaluate('worldPreview.sim.player.action')==1
    # At 480 px/s the camera has moved farther: choose a blocked cell in the current viewport.
    candidates['blocked']=page.evaluate('''()=>{const w=worldPreview,s=w.sim.player.cell;for(let x=s.x-14;x<=s.x+14;x++)for(let y=s.y-14;y<=s.y+14;y++){const c={x,y},p=w.screen(c);if(p.x>80&&p.x<1200&&p.y>100&&p.y<740&&!w.nav.walkable(c))return c}return null}''')
    assert candidates['blocked']
    before=page.evaluate('JSON.stringify(worldPreview.sim.player.route)');click(candidates['blocked'])
    assert '不可通行' in page.locator('#status').inner_text();assert page.evaluate('JSON.stringify(worldPreview.sim.player.route)')==before
    page.locator('#collision').check();page.locator('#anchors').check();page.evaluate('worldPreview.render()')
    page.locator('#world').screenshot(path=str(out/'map-111-debug-check.png'))
    page.evaluate('worldPreview.advance(90000)');assert page.evaluate('worldPreview.sim.player.cell')==candidates['target']
    assert page.evaluate('worldPreview.sim.pet.route.length')==0
    assert page.evaluate('WorldNavigation.distance(worldPreview.sim.pet.cell,worldPreview.sim.player.cell)')<=2
    # No stale callback can commit an earlier map over a more recent selection.
    page.evaluate("async()=>{await Promise.all([worldPreview.switchMap('057'),worldPreview.switchMap('111')]);}")
    assert page.evaluate('worldPreview.data.map')=='111'
    page.locator('#collision').uncheck();page.locator('#anchors').uncheck()
    occlusion=page.evaluate('''()=>{const w=worldPreview;
      const candidates=w.data.objects.filter(o=>o.visible&&o.category===0&&o.resource==='ob258').sort((a,b)=>Math.hypot(a.x-w.sim.player.pos.x,a.y-w.sim.player.pos.y)-Math.hypot(b.x-w.sim.player.pos.x,b.y-w.sim.player.pos.y));
      for(const o of candidates){const t=w.data.textures[o.texture];if(t.h<150)continue;
       const back=WorldNavigation.worldToGrid(o.x,o.y-64),front=WorldNavigation.worldToGrid(o.x,o.y+64);
       if(!w.nav.walkable(back)||!w.nav.walkable(front))continue;
       const order=[];for(const c of [back,front]){const a=w.sim.player;a.cell=c;a.pos=WorldNavigation.gridToWorld(c.x,c.y);a.route=[];w.render();order.push(w.drawOrder.findIndex(e=>e.id==='character')<w.drawOrder.findIndex(e=>e.id===o.id))}
       if(order[0]&&!order[1])return {object:o.id,back,front,order};
      }return null;}''')
    assert occlusion
    for side in ['back','front']:
        page.evaluate('''c=>{const w=worldPreview,a=w.sim.player;a.cell=c;a.pos=WorldNavigation.gridToWorld(c.x,c.y);a.route=[];w.render();}''',occlusion[side])
        page.locator('#world').screenshot(path=str(out/f'map-111-occlusion-{side}.png'))
    page.goto((out/'index.html').as_uri()+'?map=111');page.wait_for_function('window.worldPreview?.data.map==="111"')
    page.goto((out/'index.html').as_uri()+'?map=112');page.wait_for_function('window.worldPreview?.data.map==="112"')
    page.evaluate('worldPreview.setPaused(true);worldPreview.render()')
    coast=page.evaluate('''()=>{const w=worldPreview;return {objects:w.data.objects.length,drawn:w.drawOrder.filter(o=>typeof o.id==='number').length}}''')
    assert coast['objects']==1014 and coast['drawn']>10,coast
    page.locator('#world').screenshot(path=str(out/'map-112-check.png'))
    page.goto((out/'comparison.html').as_uri());page.wait_for_function('Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0)')
    assert not errors,errors
    report={'offline':True,'switch_sequence':['111','112','057','111'],'latest_load_wins':True,'click_to_move':True,'blocked_click':True,'pet_follow':True,'map_111_spawn':[202,115],'depth_crossing':occlusion,'map_112_objects':coast,'direct_map_link':True,'comparison_images_loaded':True,'js_errors':errors}
    (out/'multimap-browser-validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report));browser.close()
