"""Normal-page native backpack dragging; historical world plus synthetic items.

Shared static-only Chrome harness forbids all API/network operations. Existing
economic mechanisms are not re-certified by these presentation checks.
"""
import argparse,json
from pathlib import Path
from offline_page import ROOT,run_page
from test_quickbar_offline import SETUP,HISTORY

def verify(page,out,r):
    state=json.loads((ROOT/HISTORY).read_text())['steps'][-1]['state']
    r.update(historical_state_replay=True,synthetic_inventory=True,limits=['No real economic operation or original Windows/touch drag comparison.','Shift split and explicit confirmation are documented web adaptations.'])
    def check(js,label):
        if not page.evaluate(js):
            r['failed_view']=page.evaluate('''()=>({events:__dragEvents,mode:inventoryDragUI.preview?.mode,source:inventoryTransferUI.source,target:inventoryTransferUI.target,quantity:inventoryTransferUI.quantity,choice:inventoryTransferUI.choice,note:inventoryTransferUI.note,move:gameplay.inventorySelection,gate:inventoryDragUI.v.gate(),allowed:inventoryDragUI.allowed()})''')
            page.locator('#bag-panel').screenshot(path=str(out/'failure.png'))
            raise AssertionError(label)
        r['checks'].append(label)
    page.evaluate(SETUP,state)
    page.evaluate('''async()=>{
      __quickState.world.inventory.pocket={};
      for(const [slot,item,count]of [[0,806,1],[1,3704,6],[2,3704,2],[3,6162,1]])
        __quickState.world.inventory.pocket[slot]={slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
      await __quickSeed();
      window.__bagBefore=JSON.stringify(gameplay.world.inventory);
      window.__dragEvents=[];
      for(const type of ['dragstart','dragover','drop','dragend'])document.addEventListener(type,e=>{
        if(type!=='dragover')__dragEvents.push({type,slot:e.target.closest?.('[data-slot]')?.dataset.slot,shift:e.shiftKey,types:[...(e.dataTransfer?.types||[])],effect:e.dataTransfer?.effectAllowed,prevented:e.defaultPrevented});
      });
      document.querySelector('#quickbar>div').textContent='OFFLINE / SYNTHETIC · 背包拖放 · 零实服请求';
      const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 合成背包 · 零实服请求';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('bag-panel').prepend(banner);
    }''')
    page.locator('[data-panel-target="bag-panel"]').click()
    def drag(source,target,shift=False):
        a=page.locator(f'#bag-grid [data-slot="{source}"]');b=page.locator(f'#bag-grid [data-slot="{target}"]')
        r.setdefault('gesture_sources',[]).append(a.evaluate('(n)=>({slot:n.dataset.slot,draggable:n.draggable,disabled:n.disabled})'))
        if shift:page.keyboard.down('Shift')
        try:
            a.scroll_into_view_if_needed();box=a.bounding_box()
            page.mouse.move(box['x']+20,box['y']+box['height']/2);page.mouse.down()
            page.mouse.move(box['x']+37,box['y']+box['height']/2+3,steps=4)
            b.scroll_into_view_if_needed();box=b.bounding_box()
            page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2,steps=12)
            page.mouse.move(box['x']+box['width']/2+1,box['y']+box['height']/2,steps=2);page.mouse.up()
        finally:
            if shift:page.keyboard.up('Shift')
    check('inventoryDragUI.allowed() && document.querySelector("#bag-grid [data-slot=\\"0\\"]").draggable','plain non-shortcut item is draggable in normal bag')
    drag(0,4)
    check('gameplay.inventorySelection?.source_slot===0 && gameplay.inventoryDestination===4 && inventoryDragUI.preview?.mode==="move"','native plain item drop creates guarded whole-stack preview')
    check('!document.getElementById("inventory-move").disabled','existing explicit move button available')
    page.locator('#bag-panel').screenshot(path=str(out/'whole-stack-preview.png'))
    page.locator('#inventory-cancel').click()
    check('!inventoryDragUI.preview && !gameplay.inventorySelection','normal cancel clears unsent drag preview')
    drag(1,4,True)
    check('inventoryDragUI.preview?.mode==="split" && inventoryTransferUI.source===1 && inventoryTransferUI.target===4 && !inventoryTransferUI.choice','Shift drag opens empty quantity split preview')
    page.locator('#inventory-transfer-count').fill('2')
    check('inventoryTransferUI.choice?.count===2 && !document.getElementById("inventory-transfer-confirm").disabled','quantity input enables existing split confirmation')
    page.locator('#inventory-transfer-cancel').click()
    drag(1,2)
    check('inventoryDragUI.preview?.mode==="merge" && !inventoryTransferUI.choice','compatible stack drop opens merge quantity')
    page.locator('#inventory-transfer-count').fill('2')
    page.locator('#inventory-transfer-cancel').click()
    drag(0,3)
    check('inventoryDragUI.preview?.mode==="swap" && inventoryTransferUI.choice?.mode==="swap" && inventoryTransferUI.choice.count===1','plain single item drop opens original exchange confirmation')
    page.locator('#bag-panel').screenshot(path=str(out/'swap-preview.png'))
    page.locator('[data-panel-close="bag-panel"]').click()
    check('!inventoryDragUI.preview && !inventoryTransferUI.choice && document.getElementById("bag-panel").hidden','folding bag clears unsent preview synchronously')
    page.locator('[data-panel-target="bag-panel"]').click()
    drag(0,4)
    page.keyboard.press('Escape')
    check('!inventoryDragUI.preview && !gameplay.inventorySelection','Escape cancels preview with no request')
    drag(0,4)
    page.evaluate('()=>{gameplay.world.inventory.pocket[0].count=2;gameplay.paint()}')
    check('!inventoryDragUI.preview && !gameplay.inventorySelection','source quantity update invalidates pending preview')
    page.evaluate('()=>{gameplay.world.inventory.pocket[0].count=1;gameplay.paint()}')
    check('!inventoryDragUI.preview','restoring old source does not revive preview')
    # Both drag MIME formats survive from a supported medicine into quickbar.
    source=page.locator('#bag-grid [data-slot="1"]');target=page.locator('[data-quickbar-slot="0"]')
    source.scroll_into_view_if_needed();box=source.bounding_box()
    page.mouse.move(box['x']+20,box['y']+box['height']/2);page.mouse.down()
    page.mouse.move(box['x']+37,box['y']+box['height']/2+3,steps=4)
    target.scroll_into_view_if_needed();box=target.bounding_box()
    page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2,steps=12)
    page.mouse.move(box['x']+box['width']/2+1,box['y']+box['height']/2,steps=2);page.mouse.up()
    check('quickbarIntegration.ui.bindings[0]?.id===3704 && !inventoryDragUI.preview','medicine drag still binds quickbar without a bag operation')
    check('__dragEvents.some(e=>e.type==="dragstart"&&e.types.includes(InventoryDragUI.MIME)&&e.types.includes("application/x-lrmm-quickslot")&&e.effect==="copyMove")','native medicine gesture carries both MIME formats')
    r['native_drag_events']=page.evaluate('__dragEvents')
    check('JSON.stringify(gameplay.world.inventory)===__bagBefore','all gestures preserve authoritative inventory')
    drag(0,4)
    page.evaluate('__quickSeed()')
    check('!inventoryDragUI.preview && !gameplay.inventorySelection','same-epoch refresh does not restore drag intent')
    page.set_viewport_size({'width':390,'height':900})
    page.locator('#bag-panel').screenshot(path=str(out/'bag-mobile.png'))
    check('document.getElementById("bag-panel").getBoundingClientRect().right<=innerWidth','mobile bag and existing selection controls remain reachable')
    page.evaluate('window.dispatchEvent(new Event("pagehide"))')
    check('inventoryDragUI.world===null && !inventoryDragUI.preview','page exit clears drag context')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    return run_page(a.output,'t744-drag-browser-',[str(Path(__file__).relative_to(ROOT)),'tests/browser/test_quickbar_offline.py',HISTORY],verify)
if __name__=='__main__':raise SystemExit(main())
