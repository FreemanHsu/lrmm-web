"""Normal-page quickbar acceptance using shared static-only Chrome harness.
Historical T704 state plus explicitly synthetic item/role snapshots; no game API.
"""
import argparse
import json
from pathlib import Path
from experience_controls import SOURCE, front, close, focus_source
from offline_page import ROOT, run_page
HISTORY='docs/evidence/t704-learning-playable-actual02/report.json'
SETUP=r'''async state=>{
 const live=worldPreview.live;window.__quickState=structuredClone(state);
 __quickState.world.player.name='OFFLINE QUICKBAR';__quickState.world.entities={};__quickState.world.drops={};
 __quickState.world.inventory.pocket[15]={slot:15,item:3705,count:2,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 window.__quickSeed=async(name='OFFLINE QUICKBAR',epoch=1710)=>{
  const s=structuredClone(__quickState);s.world.player.name=name;s.epoch=epoch;
  s.world.map_collision.epoch=epoch;s.world.skill_effects.epoch=epoch;
  s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();
  live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);quickbarIntegration.paint();
 };
 await __quickSeed();
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 快捷栏入口 · 零实服请求';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('field-log').prepend(banner);
}'''
def verify(page,out,r):
    r.update(historical_state_replay=True,synthetic_inventory=True,limits=['No real skill/item operation or original Windows comparison.','This legacy check covers pointer item previews; F-key member item dispatch is checked separately.'])
    state=json.loads((ROOT/HISTORY).read_text())['steps'][-1]['state']
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    def bind(source,slot):
        front(page,'system-panel')
        page.locator('#quickbar-source').select_option(source);page.locator('#quickbar-target').select_option(str(slot));page.locator('#quickbar-bind').click()
    page.evaluate(SETUP,state);page.wait_for_load_state('networkidle')
    check('document.querySelectorAll("[data-quickbar-slot]").length===10','ten visible slots')
    bind('skill:2:0',0)
    close(page,'system-panel');page.keyboard.press('F1')
    check('selfEvasionUI.preview?.profile.skill===2 && !document.getElementById("skills-panel").hidden','F1 selects real strong-skill preview')
    page.locator('#self-evasion-cancel').click()
    check('selfEvasionUI.preview===null','normal cancel')
    bind('item:3705:0',10)
    close(page,'system-panel');page.locator('[data-quickbar-slot="10"]').click(modifiers=['Shift'])
    check('gameplay.inventorySelection?.source_slot===15 && !document.getElementById("bag-panel").hidden','second page pointer previews current item')
    page.locator('#inventory-cancel').click()
    page.evaluate('()=>{delete __quickState.world.inventory.pocket[15];__quickState.world.inventory.pocket[16]={slot:16,item:3705,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}}')
    page.evaluate('__quickSeed()');front(page,'system-panel');page.locator('#quickbar-target').select_option('10');close(page,'system-panel');page.locator('[data-quickbar-slot="10"]').click(modifiers=['Shift'])
    check('gameplay.inventorySelection?.source_slot===16','same binding resolves moved item source')
    page.locator('#inventory-cancel').click()
    page.evaluate('()=>{delete __quickState.world.inventory.pocket[16]}');page.evaluate('__quickSeed()')
    check('quickbarIntegration.ui.bindings[10]?.id===3705','empty stack retains binding')
    page.evaluate('()=>{__quickState.world.inventory.pocket[17]={slot:17,item:3705,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}}');page.evaluate('__quickSeed()')
    front(page,'system-panel');page.locator('#quickbar-target').select_option('10');close(page,'system-panel');page.locator('[data-quickbar-slot="10"]').click(modifiers=['Shift'])
    check('gameplay.inventorySelection?.source_slot===17','restocked item resolves again')
    page.locator('#inventory-cancel').click()
    # Real browser drag API, root source handler and component drop handler.
    item=page.locator('#bag-grid [data-slot="17"][data-item="3705"]')
    item.drag_to(page.locator('[data-quickbar-slot="12"]'))
    check("quickbarIntegration.ui.bindings[12]?.kind==='item'&&quickbarIntegration.ui.bindings[12].id===3705&&gameplay.world.inventory.pocket[17].count===1&&!gameplay.inventoryDestination",
          'real bag drag creates a shortcut without moving or using the item')
    close(page,'bag-panel')
    if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    source=page.locator('#skills-list [data-skill="1"]');target=page.locator('[data-quickbar-slot="11"]')
    page.evaluate("()=>{window.__dragEvents=[];for(const type of ['dragstart','dragover','drop','dragend'])document.addEventListener(type,e=>{if(__dragEvents.length<30)__dragEvents.push({type,target:e.target.tagName,slot:e.target.dataset.quickbarSlot,types:[...(e.dataTransfer?.types||[])]})})}")
    handle=source.locator('summary');handle.scroll_into_view_if_needed();box=handle.bounding_box()
    page.mouse.move(box['x']+20,box['y']+box['height']/2);page.mouse.down()
    page.mouse.move(box['x']+36,box['y']+box['height']/2+3,steps=4)
    target.scroll_into_view_if_needed();box=target.bounding_box()
    page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2,steps=12)
    page.mouse.move(box['x']+box['width']/2+1,box['y']+box['height']/2,steps=2);page.mouse.up()
    r['drag_observation']=page.evaluate("()=>({events:__dragEvents,sourceDraggable:document.querySelector('#skills-list [data-skill=\"1\"]').draggable,status:document.getElementById('quickbar-status').textContent,bindings:quickbarIntegration.ui.bindings})")
    page.locator('#quickbar').screenshot(path=str(out/'drag-state-offline.png'))
    check('quickbarIntegration.ui.bindings[11]?.id===1','normal skill source drag binds')
    page.locator('[data-quickbar-slot="11"]').click(button='right')
    check('quickbarIntegration.ui.bindings[11]===null','right-click clears without operation')
    focus_source(page);old=page.evaluate('quickbarIntegration.ui.page');page.keyboard.press('Tab')
    check(f'quickbarIntegration.ui.page==={old}','Tab leaves form navigation intact')
    close(page,'system-panel')
    page.locator('#quickbar-flip').focus();page.keyboard.press('Tab')
    check(f'quickbarIntegration.ui.page==={1-old}','game quickbar Tab changes page')
    page.evaluate("__quickSeed('OFFLINE OTHER',1711)")
    check('quickbarIntegration.ui.bindings.every(x=>x===null)','other role has isolated preferences')
    page.evaluate('__quickSeed()')
    check('quickbarIntegration.ui.bindings[0]?.id===2 && quickbarIntegration.ui.bindings[10]?.id===3705','return role restores preferences only')
    check('!selfEvasionUI.preview && !gameplay.inventorySelection','snapshot does not restore operation selection')
    page.locator('#quickbar').screenshot(path=str(out/'quickbar-desktop-offline.png'))
    # Reload restores the same origin's preferences, not a previous operation.
    page.reload(wait_until='networkidle');page.wait_for_function('!!window.quickbarIntegration');page.evaluate(SETUP,state);page.wait_for_load_state('networkidle')
    check('quickbarIntegration.ui.bindings[0]?.id===2 && quickbarIntegration.ui.bindings[10]?.id===3705 && !selfEvasionUI.preview','hard reload restores local bindings without intent')
    page.set_viewport_size({'width':390,'height':900});page.locator('#quickbar').screenshot(path=str(out/'quickbar-mobile-offline.png'))
    check('document.getElementById("quickbar").getBoundingClientRect().right<=window.innerWidth','mobile quickbar stays within viewport')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    return run_page(a.output,'t710-quickbar-browser-',[str(Path(__file__).relative_to(ROOT)),SOURCE,HISTORY],verify)
if __name__=='__main__':raise SystemExit(main())
