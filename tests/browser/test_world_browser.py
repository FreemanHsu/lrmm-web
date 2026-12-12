"""Use the actual offline canvas, click coordinates, and production simulation."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
import json
out=Path(__file__).resolve().parents[2]/'web'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME,headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1200},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((out/'index.html').as_uri())
    page.wait_for_function('!!window.worldPreview')
    page.screenshot(path=str(out/'world-check.png'),full_page=True)
    page.evaluate('worldPreview.setPaused(true)')
    # Pick visible reachable/blocked cells from actual map data, not hand-written masks.
    candidates=page.evaluate('''() => {const w=worldPreview,s=w.sim.player.cell;let target=null,blocked=null;
    for(let x=s.x-12;x<=s.x+12;x++)for(let y=s.y-12;y<=s.y+12;y++){
      const c={x,y},p=w.screen(c);if(p.x<60||p.x>1220||p.y<100||p.y>760)continue;
      if(!w.nav.walkable(c))blocked??=c;
      else {const r=w.sim.find(s,c);if(r.status==='ok'&&r.path.length>10&&(!target||r.path.length>target.length))target={...c,length:r.path.length};}
    }return {target,blocked};}''')
    assert candidates['target'] and candidates['blocked'],candidates
    def click(cell):
        page.locator('#world').scroll_into_view_if_needed()
        pos=page.evaluate('(c)=>worldPreview.screen(c)',cell)
        rect=page.locator('#world').bounding_box()
        page.mouse.click(rect['x']+pos['x']*rect['width']/1280,rect['y']+pos['y']*rect['height']/820)
    click(candidates['target']);assert '已请求' in page.locator('#status').inner_text()
    page.evaluate('worldPreview.advance(200)')
    assert page.evaluate('worldPreview.sim.player.action')==1
    route=page.evaluate('JSON.stringify(worldPreview.sim.player.route)')
    click(candidates['blocked']);assert '不可通行' in page.locator('#status').inner_text()
    assert page.evaluate('JSON.stringify(worldPreview.sim.player.route)')==route
    if not page.locator('#debug-tools').evaluate('(node) => node.open'):
        page.locator('#debug-tools > summary').click()
    page.locator('#collision').check();page.locator('#anchors').check()
    page.evaluate('worldPreview.render()')
    page.screenshot(path=str(out/'world-debug-check.png'),full_page=True)
    page.evaluate('worldPreview.advance(90000)')
    state=page.evaluate('''() => {const w=worldPreview;return {player:w.sim.player.cell,pet:w.sim.pet.cell,playerRoute:w.sim.player.route.length,petRoute:w.sim.pet.route.length,playerAction:w.sim.player.action,petAction:w.sim.pet.action,order:w.drawOrder};}''')
    assert state['player']=={k:candidates['target'][k] for k in ['x','y']},state
    assert state['playerRoute']==state['petRoute']==state['playerAction']==state['petAction']==0,state
    assert all(a['y']<=b['y'] for a,b in zip(state['order'],state['order'][1:])),state
    # Render and inspect ordering around a visible object which has walkable ground on both sides.
    occlusion=page.evaluate('''() => {const w=worldPreview;
      for(const o of MAP_WORLD.objects){if(!o.visible||o.category!==0||o.resource!=='ob042')continue;
       const t=MAP_WORLD.textures[o.texture];if(t.h<70||t.w<40)continue;
       const back=WorldNavigation.worldToGrid(o.x,o.y-64),front=WorldNavigation.worldToGrid(o.x,o.y+64);
       if(!w.nav.walkable(back)||!w.nav.walkable(front))continue;
       const order=[];for(const c of [back,front]){const a=w.sim.player;a.cell=c;a.pos=WorldNavigation.gridToWorld(c.x,c.y);a.route=[];w.render();order.push(w.drawOrder.findIndex(e=>e.id==='character')<w.drawOrder.findIndex(e=>e.id===o.id))}
       if(order[0]&&!order[1])return {object:o.id,back,front,order};
      }return null;}''')
    assert occlusion, 'No object depth crossing verified'
    page.locator('#collision').uncheck();page.locator('#anchors').uncheck()
    for side in ['back','front']:
        page.evaluate('''c=>{const w=worldPreview,a=w.sim.player;a.cell=c;a.pos=WorldNavigation.gridToWorld(c.x,c.y);a.route=[];w.render();}''',occlusion[side])
        page.locator('#world').screenshot(path=str(out/f'occlusion-{side}.png'))
    page.locator('#reset').click();page.locator('#collision').uncheck();page.locator('#anchors').uncheck()
    page.evaluate('worldPreview.setPaused(false)');page.wait_for_timeout(1100)
    page.screenshot(path=str(out/'world-check.png'),full_page=True)
    page.evaluate('worldPreview.setPaused(true)')
    # Real requestAnimationFrame progression, pause and drag interaction.
    click(candidates['target']);page.evaluate('worldPreview.setPaused(false)');page.wait_for_timeout(450)
    assert page.evaluate('worldPreview.sim.player.walked')>0
    page.locator('#pause').click();before=page.evaluate('JSON.stringify(worldPreview.sim.player.pos)');page.wait_for_timeout(150)
    assert page.evaluate('JSON.stringify(worldPreview.sim.player.pos)')==before
    page.locator('#world').scroll_into_view_if_needed()
    rect=page.locator('#world').bounding_box();page.mouse.move(rect['x']+200,rect['y']+250);page.mouse.down();page.mouse.move(rect['x']+300,rect['y']+250,steps=6);page.mouse.up()
    assert '自由查看' in page.locator('#motion').inner_text()
    page.locator('#center').click();page.wait_for_timeout(40);assert '镜头跟随' in page.locator('#motion').inner_text()
    assert not errors,errors
    report={'offline_file_url':True,'click_to_move':True,'blocked_click':True,'pet_follow_and_idle':True,'depth_crossing':occlusion,'pause':True,'drag_camera':True,'raf_motion':True,'destination':candidates['target'],'js_errors':errors}
    (out/'world-browser-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False));browser.close()
