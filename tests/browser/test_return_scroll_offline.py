"""Normal return-scroll controls with explicit synthetic authority; no API/game."""
import argparse,json,sys
from pathlib import Path
from offline_page import ROOT,run_page
sys.path.insert(0,str(ROOT/'gateway'))
from return_scroll_profiles import return_scroll_profile
HISTORY='docs/evidence/t891-equipment-root/finish/report.json'
SETUP=r'''async state=>{
 const live=worldPreview.live;window.__returnSeed=structuredClone(state);
 const s=__returnSeed,w=s.world;s.epoch=1895;s.last_event_id=0;
 w.player.name='OFFLINE8593';w.entities={};w.drops={};w.combat.target=null;
 w.skill_operation=null;w.inventory_operation=null;w.inventory_previous=null;
 s.equipment_operation=null;s.return_scroll_operation=null;
 const data=MAP_WORLDS[w.map];
 w.map_collision={schema:1,status:'active',map:w.map,epoch:s.epoch,entry_generation:1,
  revision:0,profile:MapCollision.PROFILE,map_sha256:MapCollision.resource(data),
  width:data.width,height:data.height,flags_b64:data.flags_b64,metadata_b64:data.metadata_b64,
  initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
 window.__returnSync=async s=>{
  s=structuredClone(s);s.world.map_collision.epoch=s.epoch;s.world.skill_effects.epoch=s.epoch;
  s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();
  await live.sync(s,live.generation);worldPreview.setPaused(true);
 };
 live.close();await __returnSync(s);window.__calls=[];
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 window.__returnEvent=e=>live.event({epoch:live.epoch,id:Math.max(live.lastId,returnScrollUI.eventId||0)+1,...e},live.generation);
 window.__returnReceipt=()=>{
  const b=__calls.at(-1).body;
  return {kind:'use_return_scroll',request_id:b.request_id,epoch:b.epoch,source_slot:b.source_slot,
   item:structuredClone(b.expected),profile_id:'ordinary-return-scroll-8593-v1',status:'pending',
   character:s.world.player.name,from:{map:w.map,cell:[...w.player.cell]},
   expected_after:{source:{...b.expected,count:b.expected.count-1}},
   observed:{source85:false,transition:false,entry_inventory:false},to:null,consumption_evidence:null};
 };
 const banner=document.createElement('p');banner.textContent='OFFLINE / SYNTHETIC · 回城卷轴 · 无实服消费';
 banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('return-scroll-panel').prepend(banner);
}'''

def verify(page,out,report):
    history=json.loads((ROOT/HISTORY).read_text())
    state=next(x['state']for x in history['steps']if x['step']=='final_assets')
    state['return_scroll_capabilities']={'profiles':[return_scroll_profile()]}
    report.update(history_step='final_assets',synthetic_return_receipts=True,limits=[
        'Historical T891 is only an offline seed; all return-item actions and authority are synthetic.',
        'Real normal-page controls and LiveConnection event/snapshot routing; no server protocol/live acceptance.'])
    def check(js,label):
        assert page.evaluate(js),label
        report['checks'].append(label)
    def preview():
        page.locator('#bag-grid [data-slot="1"]').click()
        page.locator('#inventory-use-return-scroll').click()
    page.evaluate(SETUP,state)
    page.locator('[data-panel-target="bag-panel"]').click()
    preview()
    check('__calls.length===0 && returnScrollUI.busy && gameplay.world.inventory.pocket[1].count===99',
          'normal bag selection previews actual supported source without consumption')
    check('!document.getElementById("return-scroll-confirm").disabled && worldPreview.returnScrollGate()===""',
          'preview does not block its own confirmation')
    check('!!worldPreview.storageGate() && !!worldPreview.selfEvasionGate() && !inventoryDragUI.allowed()',
          'preview blocks sibling actions')
    check('document.getElementById("return-scroll-preview").textContent.includes("消耗")',
          'normal preview discloses consumption')
    page.locator('#return-scroll-panel').screenshot(path=str(out/'preview.png'))
    page.locator('#return-scroll-cancel').click()
    check('__calls.length===0 && !returnScrollUI.busy','cancel sends no request')
    preview();page.locator('[data-panel-close="bag-panel"]').click()
    check('__calls.length===0 && !returnScrollUI.busy','folding bag cancels unsent return preview')
    page.locator('[data-panel-target="bag-panel"]').click();preview()
    page.locator('#return-scroll-confirm').click()
    check('__calls.length===1 && __calls[0].path==="/api/inventory/use-return-scroll" && __calls[0].body.source_slot===1 && __calls[0].body.expected.count===99',
          'one normal confirmation sends complete frozen intent')
    check('gameplay.world.inventory.pocket[1].count===99 && document.getElementById("return-scroll-confirm").disabled',
          'no local decrement and repeated confirmation disabled')
    page.evaluate('''async()=>{
      window.__receipt=__returnReceipt();await __returnEvent({type:'return_scroll_operation',operation:__receipt});
      await __returnEvent({type:'phase',phase:'transitioning',epoch:1896});
      __receipt.status='transitioning';__receipt.observed.transition=true;
      await __returnEvent({type:'return_scroll_operation',operation:structuredClone(__receipt)});
    }''')
    check('!worldPreview.live.ready && returnScrollUI.operation?.status==="transitioning"',
          'receipt remains visible during unready new-epoch transition')
    check('gameplay.world===null && __returnSeed.world.inventory.pocket[1].count===99 && returnScrollUI.operation?.status!=="confirmed"','B0 clears the old world without decrement or confirmation')
    page.evaluate('''async()=>{
      __receipt.status='confirmed';__receipt.observed.entry_inventory=true;
      __receipt.to={epoch:1896,map:__returnSeed.world.map,cell:[...__returnSeed.world.player.cell]};
      __receipt.consumption_evidence='normal_entry_inventory';
      const s=structuredClone(__returnSeed);s.epoch=1896;s.last_event_id=worldPreview.live.lastId+1;
      s.world.inventory.pocket[1].count=98;s.return_scroll_operation=structuredClone(__receipt);
      await __returnSync(s);
    }''')
    check('worldPreview.live.ready && gameplay.world.inventory.pocket[1].count===98 && returnScrollUI.operation?.status==="confirmed" && returnScrollUI.operation.observed.source85===false',
          'same-map normal new-entry authority confirms poststate without inventing85')
    page.evaluate('''async()=>{const old={...structuredClone(__receipt),status:'pending',observed:{source85:false,transition:false,entry_inventory:false},to:null,consumption_evidence:null};__calls[0].resolve(old);await Promise.resolve();await Promise.resolve()}''')
    check('returnScrollUI.operation?.status==="confirmed" && __calls.length===1',
          'late pending HTTP cannot roll back new-entry confirmation or replay')
    page.locator('#return-scroll-panel').screenshot(path=str(out/'confirmed.png'))
    report['synthetic_posts']=page.evaluate('__calls.map(({path,body})=>({path,body}))')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    return run_page(a.output,'t895-return-scroll-browser-',
                    [str(Path(__file__).relative_to(ROOT)),HISTORY,'gateway/return_scroll_profiles.py'],verify)
if __name__=='__main__':raise SystemExit(main())
