"""Normal Chrome pet skill dragging; historical seed and synthetic session, no server."""
import argparse,json
from offline_page import ROOT,run_page
from test_pet_target_offline import SETUP,HISTORY,profile

def verify(page,out,r):
    state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='before_recall')
    p=state['world']['pets']['0:0'];caster={k:p[k]for k in ('slot','generation','resource','level')}
    state['pet_target_capabilities']={'casters':[dict(caster=caster,profile=profile(caster),cooldown_until=0)]}
    r['limits']=['Historical pet identity and synthetic offline session only. Native Chrome drag/drop, not Windows comparison. No game or asset operation.']
    def check(js,label):
        if not page.evaluate(js):
            r['diagnostic']=page.evaluate('({bindings:quickbarIntegration.ui.bindings,note:quickbarIntegration.ui.note,preview:petTargetUI.preview,petDrag:quickbarIntegration.petDrag,events:window.__dragEvents,calls:__calls.length})')
            page.screenshot(path=str(out/'failure.png'));raise AssertionError(label)
        r['checks'].append(label)
    def drag(source,target):
        source.scroll_into_view_if_needed();box=source.bounding_box()
        page.mouse.move(box['x']+20,box['y']+box['height']/2);page.mouse.down()
        page.mouse.move(box['x']+37,box['y']+box['height']/2+3,steps=4)
        target.scroll_into_view_if_needed();box=target.bounding_box()
        page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2,steps=12)
        page.mouse.move(box['x']+box['width']/2+1,box['y']+box['height']/2,steps=2);page.mouse.up()
    page.evaluate(SETUP,state);page.locator('#skills-toggle').click();page.locator('#pet-target-caster').select_option('0')
    page.evaluate('gameplay.selected=null;gameplay.paint()')
    check('document.getElementById("pet-target-drag").draggable && document.getElementById("pet-target-select").disabled','normal drag source can bind before selecting a monster')
    source=page.locator('#pet-target-drag')
    page.evaluate('''()=>{window.__dragEvents=[];for(const kind of ['dragstart','dragover','drop','dragend'])document.addEventListener(kind,e=>{if(__dragEvents.length<30)__dragEvents.push({kind,target:e.target.id||e.target.dataset?.quickbarSlot,prevented:e.defaultPrevented,types:[...(e.dataTransfer?.types||[])]})})}''')
    drag(source,page.locator('[data-quickbar-slot="0"]'))
    check('quickbarIntegration.ui.bindings[0]?.kind==="pet-skill" && quickbarIntegration.ui.bindings[0].caster===0 && !petTargetUI.preview && __calls.length===0','native panel-to-first-page drag binds only; no preview or POST')
    page.get_by_role('button',name='切换快捷栏页（Tab）',exact=True).click()
    drag(source,page.locator('[data-quickbar-slot="10"]'))
    check('quickbarIntegration.ui.page===1 && quickbarIntegration.ui.bindings[10]?.kind==="pet-skill" && __calls.length===0','native second-page drop retains same current active slot')
    drag(page.locator('[data-quickbar-slot="10"]'),page.locator('[data-quickbar-slot="11"]'))
    check('quickbarIntegration.ui.bindings[11]?.kind==="pet-skill" && quickbarIntegration.ui.bindings[10]?.kind==="pet-skill" && quickbarIntegration.petDrag===null','quickbar-origin native copy preserves source and releases drag snapshot')
    page.evaluate('gameplay.selected="4:23";gameplay.paint()');page.keyboard.press('F2')
    check('petTargetUI.preview?.caster.slot===0 && __calls.length===0','bound second-page F2 opens current preview only')
    page.locator('#pet-target-cancel').click()
    page.locator('#pet-target-panel').screenshot(path=str(out/'normal-drag-source.png'))
    page.evaluate('''()=>{window.__staleDrag=new DataTransfer();document.getElementById('pet-target-drag').dispatchEvent(new DragEvent('dragstart',{bubbles:true,dataTransfer:__staleDrag}));worldPreview.liveWorld.pets['0:0'].generation++;gameplay.paint();document.querySelector('[data-quickbar-slot="12"]').dispatchEvent(new DragEvent('drop',{bubbles:true,dataTransfer:__staleDrag}));}''')
    check('quickbarIntegration.ui.bindings[12]===null && !petTargetUI.preview && __calls.length===0 && quickbarIntegration.petDrag===null','replacement during drag rejects old source without binding or transport')
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('document.getElementById("pet-target-drag").disabled','pagehide disables old panel drag source')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t909-pet-drag-',(__file__,'tests/browser/test_pet_target_offline.py',HISTORY),verify))
