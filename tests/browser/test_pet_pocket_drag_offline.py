"""T812 native pocket gestures on the normal page; synthetic authority only.

Root alone runs this shared static-only browser harness. No API, live game,
accounts, protocol parser, persistence or original Windows/touch acceptance.
"""
import argparse
import json
from pathlib import Path
from offline_page import ROOT, run_page

HISTORY = 'docs/evidence/t774-area-stun-actual01/report.json'
ROWS = 'tests/js/pet_pocket_move_rows.json'
SETUP = r'''async s=>{
 const live=worldPreview.live,w=s.world,data=MAP_WORLDS[s.map];
 if(w.map!==s.map||!data?.region_metadata)throw Error('Missing matching map seed');
 w.player.name='OFFLINE SYNTHETIC PET DRAG';w.entities={};w.drops={};
 w.combat.target=null;w.pickup_pending={};w.pet_operation=null;
 w.inventory_operation=null;w.inventory_previous=null;w.skill_operation=null;w.shop_operation=null;
 w.pet_roster_revision=1;s.latest=s.latest.filter(u=>u.slot===0);
 // Full current same-map resource bytes; no historical hash relabelling.
 w.map_collision={schema:1,status:'active',map:w.map,epoch:s.epoch,entry_generation:1,
  revision:0,profile:MapCollision.PROFILE,map_sha256:MapCollision.resource(data),
  width:data.width,height:data.height,flags_b64:data.flags_b64,metadata_b64:data.metadata_b64,
  initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
 window.__petSeed=structuredClone(s);window.__petPosts=[];window.__petReads=0;
 window.__petSync=async(epoch=1812)=>{
  const s=structuredClone(__petSeed);s.epoch=epoch;s.world.map_collision.epoch=epoch;
  s.world.skill_effects.epoch=epoch;s.world.clock.received_ms=performance.now();
  for(const u of s.latest)u.received_ms=performance.now();
  live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 };
 await __petSync();
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__petPosts.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__petReads++;return Promise.resolve()};
 window.__petEvent=e=>live.event({epoch:live.epoch,id:live.lastId+1,...e},live.generation);
 window.__petOwner=pets=>__petEvent({type:'owner_pets',revision:live.ownerRevision+1,
  pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
 window.__petReceipt=(i,status='pending')=>{
  const b=__petPosts[i].body;return {kind:'pet_pocket_move',epoch:b.epoch,request_id:b.request_id,
   source_slot:b.source_slot,target_slot:b.target_slot,source_generation:b.expected_source.generation,
   target_generation:b.expected_target?.generation??null,status};
 };
 window.__petDragEvents=[];
 for(const type of ['dragstart','drop','dragend'])document.addEventListener(type,e=>{
  if(e.target.closest?.('#pet-pocket-grid'))__petDragEvents.push({type,slot:e.target.closest?.('[data-slot]')?.dataset.slot,
   types:[...(e.dataTransfer?.types||[])],effect:e.dataTransfer?.effectAllowed});
 });
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 宠物口袋拖放 · 无实服操作';
 banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('pets-panel').prepend(banner);
}'''


def verify(page, out, report):
    state = next(x['state'] for x in json.loads((ROOT / HISTORY).read_text())['steps']
                 if x['step'] == 'pre_logout')
    state['world']['pets'] = json.loads((ROOT / ROWS).read_text())
    report.update(historical_state_replay=True, synthetic_pets_and_authority=True,
                  limits=['Normal production DOM and native mouse drag; no replacement UI or injected drag handlers.',
                          'Archived complete synthetic pet records; same-map collision rebuilt from current static resources.',
                          'Only in-memory POST and authority events; no wire parsing, real asset move, save/relogin or Windows/touch comparison.'])

    def check(js, label):
        if not page.evaluate(js):
            report['failed_view'] = page.evaluate('''()=>({ready:worldPreview.live.ready,gate:petUI.gate(),
              shared:petUI.pocketDragOptions?.gate(),selection:petUI.selection,
              preview:!!petUI.pocketPreview,drag:!!petUI.pocketDrag,posts:__petPosts.length,events:__petDragEvents})''')
            page.locator('#pets-panel').screenshot(path=str(out / 'failure.png'))
            raise AssertionError(label)
        report['checks'].append(label)

    def open_pets():
        if page.locator('#pets-panel').is_hidden():
            page.locator('[data-panel-target="pets-panel"]').click()

    def drag(source, target):
        a = page.locator(f'#pet-pocket-grid [data-slot="{source}"]')
        b = page.locator(f'#pet-pocket-grid [data-slot="{target}"]')
        a.scroll_into_view_if_needed()
        box = a.bounding_box()
        page.mouse.move(box['x'] + 20, box['y'] + box['height'] / 2)
        page.mouse.down()
        page.mouse.move(box['x'] + 37, box['y'] + box['height'] / 2 + 3, steps=4)
        b.scroll_into_view_if_needed()
        box = b.bounding_box()
        page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2, steps=12)
        page.mouse.move(box['x'] + box['width'] / 2 + 1, box['y'] + box['height'] / 2, steps=2)
        page.mouse.up()

    page.evaluate(SETUP, state)
    open_pets()
    check('petUI.pocketDragOptions && petUI.world===gameplay.world && document.querySelectorAll("#pet-pocket-grid [data-slot]").length===20 && petUI.pocketDragAllowed()',
          'production root wiring enables original twenty-slot pocket grid on the shared world')
    page.evaluate('window.__petBefore=JSON.stringify(gameplay.world.pets)')
    drag(0, 1)
    check('petUI.selection?.kind==="pet_pocket_move" && petUI.selection.source.slot===0 && petUI.selection.targetSlot===1 && petUI.selection.target===null && !!petUI.pocketPreview && document.getElementById("pet-move-preview").textContent.includes("整只移动") && __petPosts.length===0',
          'native empty-slot drop stages existing whole-pet move preview with zero POST')
    check('document.activeElement===document.getElementById("pet-move-confirm") && !document.getElementById("pet-move-confirm").disabled',
          'root preview callback focuses the existing explicit confirm control')
    page.locator('#pets-panel').screenshot(path=str(out / 'empty-move-preview-synthetic.png'))
    page.locator('#pet-move-cancel').click()
    check('!petUI.selection && !petUI.pocketPreview && __petPosts.length===0', 'normal cancel clears unsent drag intent')
    drag(0, 19)
    check('petUI.selection?.targetSlot===19 && petUI.selection.target.name==="Synthetic B" && ["Synthetic A","Synthetic B"].every(n=>document.getElementById("pet-move-preview").textContent.includes(n)) && __petPosts.length===0',
          'native occupied-slot drop previews both complete pet names and exchange')
    page.locator('#pets-panel').screenshot(path=str(out / 'swap-preview-synthetic.png'))
    page.locator('[data-panel-close="pets-panel"]').click()
    check('!petUI.selection && !petUI.pocketPreview && document.getElementById("pets-panel").hidden && __petPosts.length===0',
          'folding normal pet panel cancels only unsent preview')
    open_pets()
    drag(0, 1)
    page.keyboard.press('Escape')
    check('!petUI.selection && !petUI.pocketPreview && __petPosts.length===0', 'Escape cancels native preview without POST')
    for target, changed in ((1, '1:0'), (19, '1:19')):
        drag(0, target)
        page.evaluate('key=>{const p=structuredClone(gameplay.world.pets);p[key].projection_revision++;__petOwner(p)}', changed)
        check('!petUI.selection && !petUI.pocketPreview && document.getElementById("pet-move-confirm").disabled && __petPosts.length===0',
              f'authoritative change to {changed} invalidates unsent native preview')
        page.evaluate('__petOwner(structuredClone(__petSeed.world.pets))')
        check('!petUI.selection && !petUI.pocketPreview', 'restoring the old pet record does not revive drag intent')
    drag(0, 1)
    page.evaluate('__petSync()')
    check('!petUI.selection && !petUI.pocketPreview && __petPosts.length===0', 'same-epoch full synchronization discards unsent drag selection')
    check('JSON.stringify(gameplay.world.pets)===__petBefore', 'all cancelled gestures leave authoritative pet roster unchanged')
    drag(0, 19)
    page.locator('#pet-move-confirm').click(click_count=2, delay=30)
    check('''(()=>{const b=__petPosts[0]?.body;return __petPosts.length===1&&__petPosts[0].path==='/api/pets/move'&&
      Object.keys(b).sort().join(',')==='epoch,expected_source,expected_target,request_id,source_slot,target_slot'&&
      b.epoch===worldPreview.live.epoch&&/^[A-Za-z0-9_-]{1,80}$/.test(b.request_id)&&b.source_slot===0&&b.target_slot===19&&
      JSON.stringify(b.expected_source)===JSON.stringify(__petSeed.world.pets['1:0'])&&
      JSON.stringify(b.expected_target)===JSON.stringify(__petSeed.world.pets['1:19'])&&
      JSON.stringify(gameplay.world.pets)===__petBefore&&petUI.busy})()''',
          'only explicit double-click confirmation sends one exact six-field request with full sources and no optimistic pet changes')
    page.locator('[data-panel-close="pets-panel"]').click()
    check('petUI.busy && petUI.flight && gameplay.world.pet_operation.status==="pending" && __petPosts.length===1',
          'folding submitted panel preserves pending flight and economic ownership')
    open_pets()
    page.keyboard.press('Escape')
    check('petUI.busy && __petPosts.length===1', 'Escape cannot undo or resend submitted request')
    page.evaluate('''()=>{
      const p=structuredClone(__petSeed.world.pets),a=p['1:0'],b=p['1:19'];
      const moved=(row,slot,generation)=>{row.slot=row.origin.slot=slot;row.generation=generation;
        row.record_hex=row.origin.record_hex='01'+slot.toString(16).padStart(2,'0')+row.record_hex.slice(4);return row};
      __petOwner({'1:0':moved(b,0,100),'1:19':moved(a,19,101)});
    }''')
    check('gameplay.world.pets["1:0"].name==="Synthetic B" && gameplay.world.pets["1:19"].name==="Synthetic A" && petUI.busy && gameplay.world.pet_operation.status==="pending"',
          'owner roster authority moves pets without synthesizing a successful operation receipt')
    page.evaluate('__petEvent({type:"pet_operation",operation:__petReceipt(0,"confirmed")})')
    check('!petUI.busy && gameplay.world.pet_operation.status==="confirmed" && document.getElementById("pet-move-status").textContent.includes("已确认") && __petPosts.length===1',
          'current explicit authority receipt confirms the swap and releases ownership')
    page.evaluate('async()=>{__petPosts[0].resolve(__petReceipt(0));await Promise.resolve();await Promise.resolve()}')
    check('!petUI.busy && gameplay.world.pet_operation.status==="confirmed" && __petPosts.length===1 && __petReads===0',
          'late HTTP pending cannot regress completed authority or resend')
    check('__petDragEvents.some(e=>e.type==="dragstart"&&e.types.includes("application/x-lrmm-pet-pocket-preview")&&e.effect==="move") && __petDragEvents.some(e=>e.type==="drop")',
          'browser native events carry the production one-use pet-pocket MIME token')
    page.locator('#pets-panel').screenshot(path=str(out / 'confirmed-swap-synthetic.png'))
    report['native_drag_events'] = page.evaluate('__petDragEvents')
    report['synthetic_posts'] = page.evaluate('__petPosts.map(({path,body})=>({path,body}))')
    report['synthetic_refreshes'] = page.evaluate('__petReads')
    page.evaluate('window.dispatchEvent(new Event("pagehide"))')
    check('!petUI.pocketDrag && !petUI.pocketPreview', 'normal page exit clears native drag context')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    return run_page(args.output, 't812-pet-drag-browser-',
                    [str(Path(__file__).relative_to(ROOT)), HISTORY, ROWS], verify)


if __name__ == '__main__':
    raise SystemExit(main())
