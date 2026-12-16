"""Normal-page native backpack dragging; historical world plus synthetic items.

Shared static-only Chrome harness forbids API/external network operations.
T835 adds bounded 319/3705 representatives, mocked transfer calls and synthetic
parsed authority, never real 83/85 packets or economic acceptance.
"""
import argparse,json
from pathlib import Path
from offline_page import ROOT,run_page
from test_quickbar_offline import SETUP,HISTORY

def verify(page,out,r):
    state=json.loads((ROOT/HISTORY).read_text())['steps'][-1]['state']
    r.update(historical_state_replay=True,synthetic_inventory=True,synthetic_transfer_events=True,limits=['No real economic operation, game packet, gateway/session/save or original Windows/touch drag comparison.','Shift split and explicit confirmation are documented web adaptations.','319/3705 are bounded browser representatives; the complete 13-item enumeration belongs to JS unit tests.','Mock post and synthetic parsed inventory/operation events exercise normal UI reducers, not server acknowledgements.'])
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
      window.__stackPosts=[];window.__stackRefreshes=0;
      worldPreview.live.post=async(path,body)=>{
        __stackPosts.push({path,body:structuredClone(body),offline:true,synthetic:true});
        if(path!=='/api/inventory/transfer')throw Error('Unexpected OFFLINE command: '+path);
        return {status:'pending'};
      };
      worldPreview.live.refresh=async()=>{__stackRefreshes++};
      window.__dragEvents=[];
      for(const type of ['dragstart','dragover','drop','dragend'])document.addEventListener(type,e=>{
        if(type!=='dragover')__dragEvents.push({type,slot:e.target.closest?.('[data-slot]')?.dataset.slot,shift:e.shiftKey,types:[...(e.dataTransfer?.types||[])],effect:e.dataTransfer?.effectAllowed,prevented:e.defaultPrevented});
      });
      // The first div now owns the ten live buttons. Never replace its content.
      if(document.querySelectorAll('#quickbar [data-quickbar-slot]').length!==10)throw Error('quickbar slots missing');
      const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 合成背包 · 零实服请求';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('bag-panel').prepend(banner);
    }''')
    page.locator('[data-panel-target="bag-panel"]').click()
    def drag(source,target,shift=False):
        a=page.locator(f'#bag-grid [data-slot="{source}"]');b=page.locator(f'#bag-grid [data-slot="{target}"]')
        a.wait_for(state='visible')
        page.wait_for_function("""slot=>inventoryDragUI.allowed() && document.querySelector('#bag-grid [data-slot="'+slot+'"]')?.draggable""",arg=str(source))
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
    check('__stackPosts.length===0 && __stackRefreshes===0','original drag/cancel/quickbar group sends no mocked commands or refresh')

    # T835 uses the SAME native gesture and static harness. These are explicitly
    # synthetic snapshots/events, reusing the existing transfer browser contract.
    page.evaluate('''()=>{
      window.__stackCapability={profile_id:'ordinary-stack-transfer-v1',items:[311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391],max_count:999};
      window.__stackRecord=(slot,item,count)=>({slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
      window.__stackSeed=async(capability,previous=null)=>{
        __quickState.world.inventory.pocket={};
        for(const [slot,item,count]of [[0,319,3],[1,319,2],[2,3705,4],[3,3705,2],[5,3704,6],[6,3704,2]])
          __quickState.world.inventory.pocket[slot]=__stackRecord(slot,item,count);
        for(const key of ['inventory_operation','skill_operation','shop_operation'])__quickState.world[key]=null;
        __quickState.world.inventory_previous=previous;
        if(capability===null)delete __quickState.inventory_transfer_capability;
        else __quickState.inventory_transfer_capability=structuredClone(capability);
        __quickState.last_event_id=worldPreview.live.lastId;
        await __quickSeed('OFFLINE STACK FAMILY',worldPreview.live.epoch+1);
        // The quickbar-only fixture ends with its private source paint, unlike
        // normal shared repaint (quickbar then bag drag); restore that order.
        inventoryDragUI.paint();
        window.__stackBefore=JSON.stringify(gameplay.world.inventory);
      };
      window.__stackEmit=patch=>worldPreview.live.event({id:worldPreview.live.lastId+1,epoch:worldPreview.live.epoch,...patch});
      window.__stackReceipt=status=>__stackEmit({type:'inventory_operation',operation:{...structuredClone(inventoryTransferUI.operation),status}});
      window.__stackCapSync=async capability=>{
        const state=structuredClone(__quickState);state.world=structuredClone(gameplay.world);
        state.epoch=worldPreview.live.epoch;state.last_event_id=worldPreview.live.lastId;
        state.world.clock.received_ms=performance.now();for(const u of state.latest)u.received_ms=performance.now();
        if(capability===null)delete state.inventory_transfer_capability;
        else state.inventory_transfer_capability=structuredClone(capability);
        await worldPreview.live.sync(state,worldPreview.live.generation);worldPreview.setPaused(true);
      };
    }''')
    def posts():return page.evaluate('__stackPosts.length')
    def exact_submit(source,target,count):
        expected=page.evaluate('''([source,target,count])=>({epoch:worldPreview.live.epoch,source_slot:source,target_slot:target,count,expected_source:structuredClone(gameplay.world.inventory.pocket[source]),expected_target:structuredClone(gameplay.world.inventory.pocket[target]??null)})''',[source,target,count])
        before=page.evaluate('JSON.stringify(gameplay.world.inventory)');n=posts()
        page.locator('#inventory-transfer-confirm').click()
        page.wait_for_function('inventoryTransferUI.flight===null')
        sent=page.evaluate('__stackPosts.at(-1)');body=sent['body']
        assert sent['path']=='/api/inventory/transfer' and sent['offline'] and sent['synthetic']
        assert isinstance(body.get('request_id'),str) and len(body['request_id'])==36
        assert body==dict(expected,request_id=body['request_id']) and posts()==n+1
        assert page.evaluate('JSON.stringify(gameplay.world.inventory)')==before
        check('inventoryTransferUI.operation?.status==="pending"','one exact seven-field mocked transfer leaves inventory unchanged and pending')
    for item,source,count in [(319,0,3),(3705,2,4)]:
        page.evaluate('__stackSeed(__stackCapability)');n=posts()
        drag(source,4,True)
        check(f'inventoryDragUI.preview?.mode==="split" && inventoryTransferUI.source==={source} && inventoryTransferUI.target===4 && !inventoryTransferUI.choice',f'{item}: native Shift drag opens quantity split with no implicit count')
        page.locator('#inventory-transfer-count').fill('1')
        check('inventoryTransferUI.choice?.count===1 && inventoryTransferUI.choice.mode==="split" && !document.getElementById("inventory-transfer-confirm").disabled',f'{item}: split one is explicitly confirmable')
        assert posts()==n
        page.locator('#inventory-transfer-cancel').click()
        check('!inventoryDragUI.preview && !inventoryTransferUI.choice && JSON.stringify(gameplay.world.inventory)===__stackBefore',f'{item}: cancelling split preserves authority')
        assert posts()==n
        drag(source,4,True);page.locator('#inventory-transfer-count').fill('1')
        exact_submit(source,4,1)
        page.evaluate('([slot,item,count])=>__stackEmit({type:"inventory_delta",slot,item:__stackRecord(slot,item,count)})',[source,item,count-1])
        check('inventoryTransferUI.operation.status==="pending" && !gameplay.world.inventory.pocket[4]',f'{item}: first synthetic parsed85 changes source only and does not confirm')
        page.evaluate('item=>__stackEmit({type:"inventory_delta",slot:4,item:__stackRecord(4,item,1)})',item)
        check('inventoryTransferUI.operation.status==="pending"',f'{item}: both synthetic slot deltas still require the operation receipt')
        page.evaluate('__stackReceipt("confirmed")')
        check(f'inventoryTransferUI.operation.status==="confirmed" && gameplay.world.inventory.pocket[{source}].count==={count-1} && gameplay.world.inventory.pocket[4].item==={item} && gameplay.world.inventory.pocket[4].count===1',f'{item}: synthetic receipt shows precise split result')
        page.locator('#bag-panel').screenshot(path=str(out/f'stack-{item}-split-offline-synthetic.png'))
        n=posts();drag(4,source)
        check('inventoryDragUI.preview?.mode==="merge" && !inventoryTransferUI.choice',f'{item}: same-item drop opens merge quantity without implicit count')
        page.locator('#inventory-transfer-count').fill('1');page.locator('#inventory-transfer-cancel').click()
        assert posts()==n
        check('!inventoryDragUI.preview && !inventoryTransferUI.choice && gameplay.world.inventory.pocket[4].count===1',f'{item}: merge cancel sends nothing and preserves split stack')
        drag(4,source);page.locator('#inventory-transfer-count').fill('1');exact_submit(4,source,1)
        page.evaluate('__stackEmit({type:"inventory_delta",slot:4,item:null})')
        page.evaluate('([slot,item,count])=>__stackEmit({type:"inventory_delta",slot,item:__stackRecord(slot,item,count)})',[source,item,count])
        check('inventoryTransferUI.operation.status==="pending"',f'{item}: synthetic merge deltas alone cannot confirm')
        page.evaluate('__stackReceipt("confirmed")')
        check('inventoryTransferUI.operation.status==="confirmed" && !gameplay.world.inventory.pocket[4] && JSON.stringify(gameplay.world.inventory)===__stackBefore',f'{item}: exact synthetic merge clears source and restores original inventory')
        page.locator('#bag-panel').screenshot(path=str(out/f'stack-{item}-merged-offline-synthetic.png'))

    page.evaluate('__stackSeed(__stackCapability)');n=posts()
    drag(0,2)
    check('!inventoryDragUI.preview && !inventoryTransferUI.choice && inventoryTransferUI.target===null && JSON.stringify(gameplay.world.inventory)===__stackBefore','different-ID ordinary stacks cannot create a merge preview')
    assert posts()==n
    # Capability-only sync keeps the current epoch/world inventory; it must
    # invalidate an unsent selection without reviving it when capability returns.
    drag(0,4,True);page.locator('#inventory-transfer-count').fill('1')
    check('inventoryTransferUI.choice?.mode==="split"','new-family preview exists before capability removal')
    page.evaluate('__stackCapSync(null)')
    check('!inventoryDragUI.preview && !inventoryTransferUI.choice && inventoryTransferUI.source===null && document.getElementById("inventory-transfer-confirm").disabled','capability disappearance cancels unsent drag preview')
    page.evaluate('__stackCapSync(__stackCapability)')
    check('!inventoryDragUI.preview && !inventoryTransferUI.choice && JSON.stringify(gameplay.world.inventory)===__stackBefore','restored capability does not revive cancelled selection or change assets')
    assert posts()==n

    for capability,label in [('null','missing'),('{...__stackCapability,max_count:998}','malformed')]:
        page.evaluate(f'__stackSeed({capability})');n=posts()
        for source,target,shift in [(0,4,True),(0,1,False),(2,4,True),(2,3,False)]:
            drag(source,target,shift)
            check('!inventoryDragUI.preview && !inventoryTransferUI.choice && inventoryTransferUI.target===null',f'{label} capability: new-family {"split" if shift else "merge"} stays closed at slot {source}')
        drag(5,4,True);page.locator('#inventory-transfer-count').fill('1')
        check('inventoryDragUI.preview?.mode==="split" && inventoryTransferUI.choice?.count===1',f'{label} capability: old 3704 split stays available')
        page.locator('#inventory-transfer-cancel').click();drag(5,6)
        page.locator('#inventory-transfer-count').fill('1')
        check('inventoryDragUI.preview?.mode==="merge" && inventoryTransferUI.choice?.count===1',f'{label} capability: old 3704 merge stays available')
        page.locator('#inventory-transfer-cancel').click()
        check('JSON.stringify(gameplay.world.inventory)===__stackBefore',f'{label} capability fallback preserves inventory')
        assert posts()==n

    page.evaluate('''async()=>{
      window.__stackHistory={original_epoch:worldPreview.live.epoch,prior_session:true,operation:{kind:'transfer',request_id:'t835-offline-old-319',epoch:worldPreview.live.epoch,source_slot:0,target_slot:4,count:1,item:__stackRecord(0,319,3),target_item:null,mode:'split',status:'unconfirmed'}};
      await __stackSeed(null,__stackHistory);
    }''');n=posts()
    check('JSON.stringify(inventoryTransferUI.previous)===JSON.stringify(__stackHistory) && inventoryTransferUI.operation===null && !inventoryTransferUI.locked() && !inventoryTransferUI.choice','missing capability preserves new-family prior-session receipt without a current intent or lock')
    check('document.getElementById("inventory-transfer-status").textContent.includes("不表示操作成功") && !document.getElementById("inventory-transfer-status").textContent.includes("服务器已确认数量转移")','old synthetic history remains visibly unconfirmed instead of gaining an ACK')
    page.evaluate('__stackCapSync(__stackCapability)')
    drag(0,4,True);page.locator('#inventory-transfer-count').fill('1')
    page.evaluate('__stackCapSync(null)')
    check('!inventoryDragUI.preview && !inventoryTransferUI.choice && JSON.stringify(inventoryTransferUI.previous)===JSON.stringify(__stackHistory) && JSON.stringify(gameplay.world.inventory)===__stackBefore','capability removal cancels new preview while preserving old unconfirmed receipt and assets')
    assert posts()==n
    page.locator('#bag-panel').screenshot(path=str(out/'stack-history-no-cap-offline-synthetic.png'))
    check('__stackPosts.length===4 && __stackRefreshes===0 && new Set(__stackPosts.map(p=>p.body.request_id)).size===4','bounded new-family group sends exactly four distinct mocked transfers and zero refresh/retry')
    r['mocked_transfer_calls']=page.evaluate('__stackPosts')
    r['synthetic_previous']=page.evaluate('__stackHistory')
    r['native_drag_events']=page.evaluate('__dragEvents')
    page.set_viewport_size({'width':390,'height':900})
    page.locator('#bag-panel').screenshot(path=str(out/'bag-mobile.png'))
    check('document.getElementById("bag-panel").getBoundingClientRect().right<=innerWidth','mobile bag and existing selection controls remain reachable')
    page.evaluate('window.dispatchEvent(new Event("pagehide"))')
    check('inventoryDragUI.world===null && !inventoryDragUI.preview','page exit clears drag context')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    return run_page(a.output,'t744-drag-browser-',[str(Path(__file__).relative_to(ROOT)),'tests/browser/test_quickbar_offline.py',HISTORY],verify)
if __name__=='__main__':raise SystemExit(main())
