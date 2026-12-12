"""Live renderer regression for the original-client measured scenes."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
import json,io
from PIL import Image,ImageChops
from argparse import ArgumentParser
parser=ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path)
root=Path(__file__).resolve().parents[2]
web=root/'web'
out=parser.parse_args().output
if out:
    out=out.resolve()
    if out.parent!=root/'var':
        raise ValueError('Choose a fresh directory in var')
    out.mkdir()
else:
    out=web
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME,headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1200});errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(6000)
    cases=[]
    for scene,cell,faded in [('tree-back',[57,107],True),('tree-front',[54,110],False)]:
        page.goto((web/'index.html').as_uri()+'?scene='+scene)
        page.wait_for_function('!!window.worldPreview')
        page.locator('#entry-show-map').check()
        page.evaluate('worldPreview.setPaused(true);worldPreview.render()')
        assert page.evaluate('[worldPreview.sim.player.cell.x,worldPreview.sim.player.cell.y]')==cell
        assert page.evaluate('worldPreview.fadedObjects.includes(506)')==faded
        assert page.evaluate('worldPreview.sim.pets.length')==3
        if faded:
            # Ensure the Canvas output actually changes, not just the debug state.
            before=page.locator('#world').screenshot()
            page.evaluate('worldPreview.data.objects[506].fade_enabled=false;worldPreview.render()')
            after=page.locator('#world').screenshot()
            diff=ImageChops.difference(Image.open(io.BytesIO(before)).convert('RGB'),Image.open(io.BytesIO(after)).convert('RGB'))
            changed=sum(any(pixel) for pixel in diff.get_flattened_data())
            page.evaluate('worldPreview.data.objects[506].fade_enabled=true;worldPreview.render()')
            assert changed>100,changed
        page.locator('#world').screenshot(path=str(out/f'observed-{scene}-preview.png'))
        cases.append({'scene':scene,'cell':cell,'tree_506_faded':faded})
    # Player remains in front; a pet alone occupies the measured back position.
    page.evaluate('''()=>{const a=worldPreview.sim.pet;a.cell={x:57,y:107};a.pos=WorldNavigation.gridToWorld(57,107);worldPreview.render()}''')
    assert not page.evaluate('worldPreview.fadedObjects.includes(506)')
    follows=[]
    for map_id in ['057','111']:
        page.evaluate('(id)=>worldPreview.switchMap(id)',map_id)
        result=page.evaluate('''()=>{const w=worldPreview,s=w.sim.player.cell;let target;
          for(let dx=-15;dx<=15&&!target;dx++)for(let dy=-15;dy<=15;dy++){const c={x:s.x+dx,y:s.y+dy},r=w.sim.find(s,c);if(r.status==='ok'&&r.path.length>15){target=c;break}}
          if(!target)throw Error('No route');w.command(target);
          const targets=w.sim.petTargets.map(c=>({...c}));let samples=0;
          do{w.advance(25);for(const a of [w.sim.player,...w.sim.pets])if(!w.nav.walkable(a.cell))throw Error('Blocked actor position');samples++}
          while(samples<10000&&(w.sim.updates.length||w.sim.player.action||w.sim.player.route.length||w.sim.pets.some(a=>a.route.length||a.action)));
          if(samples===10000)throw Error('Did not settle');
          return {map:w.data.map,target,player:w.sim.player.cell,targets,pets:w.sim.pets.map(a=>a.cell),samples};}''')
        assert result['player']==result['target'];assert result['pets']==result['targets'];follows.append(result)
        if map_id=='111':assert not page.evaluate('worldPreview.fadedObjects.length')
    page.locator('#debug-tools > summary').click()
    page.locator('#movement-budget').select_option('4')
    assert page.evaluate('[worldPreview.sim.player,...worldPreview.sim.pets].every(a=>a.budget===4&&a.carry===0)')
    page.locator('#reset').click();assert page.evaluate('worldPreview.sim.player.budget')==4
    assert not errors,errors
    report={'scenes':cases,'canvas_changed_pixels':changed,'pet_alone_does_not_fade':True,'three_pet_obstacle_routes':follows,'speed_preset_survives_reset':True,'js_errors':errors}
    (out/'native-browser-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report));browser.close()
