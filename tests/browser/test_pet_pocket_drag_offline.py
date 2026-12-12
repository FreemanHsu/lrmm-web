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


def summon_fixture():
    """Pure production lifecycle/intent, with explicitly synthetic input packets."""
    import sys
    import struct
    from copy import copy
    sys.path.insert(0, str(ROOT / 'gateway'))
    from owner_pet_session import _rows
    from pet_lifecycle import PetLifecycle
    from pet_summon import PetSummon
    records = json.loads((ROOT / ROWS).read_text())
    life = PetLifecycle(1812)
    for sequence, row in enumerate(records.values(), 1):
        life.apply(b'\x67' + bytes.fromhex(row['origin']['record_hex']), 1812, sequence)
    initial = _rows(life.snapshot()['records'])
    # Use the existing ordinary variant0 B source; A remains variant1 and is
    # deliberately eligible for pocket movement but not for summon.
    assert initial['1:19']['variant'] == 0 and initial['1:0']['variant'] == 1
    intent = PetSummon('synthetic-template', 19, 2, life)
    pending = dict(intent.public(), status='pending')
    stages = []
    source = initial['1:19']
    packets = [struct.pack('<BBB3I', 0x8f, 19, 2, *source['equipment_durations']),
               struct.pack('<BB14HB', 0xbc, 2, *source['stats'], source['synergy'])]
    for sequence, body in enumerate(packets, 3):
        before = copy(life)
        life.apply(body, 1812, sequence)
        status = intent.observe(body, before, life, 1812, sequence)
        stages.append({'pets': _rows(life.snapshot()['records']),
                       'operation': dict(intent.public(), status=status or 'pending'),
                       'synthetic_body_hex': body.hex()})
    assert stages[0]['operation']['status'] == 'pending'
    assert stages[1]['operation']['status'] == 'confirmed'
    occupied = PetLifecycle(1812)
    for sequence, row in enumerate(records.values(), 1):
        occupied.apply(b'\x67' + bytes.fromhex(row['origin']['record_hex']), 1812, sequence)
    for slot in range(3):
        raw = bytearray.fromhex(records['1:19']['origin']['record_hex'])
        raw[:2] = bytes((0, slot))
        occupied.apply(b'\x67' + raw, 1812, slot + 3)
    return {'synthetic': True, 'initial': initial, 'pending': pending,
            'stages': stages, 'full': _rows(occupied.snapshot()['records'])}


SUMMON_SETUP = r'''fixture=>{
 window.__summonFixture=fixture;window.__summonBase=structuredClone(__petSeed);
 window.__summonReceipt=(i,stage=-1)=>{
  const op=structuredClone(stage<0?fixture.pending:fixture.stages[stage].operation),b=__petPosts[i].body;
  if(b.pocket_slot!==19||b.active_slot!==2||b.expected_source.generation!==op.source_generation)throw Error('Fixture request binding');
  return {...op,epoch:b.epoch,request_id:b.request_id};
 };
 window.__summonActor=(p)=>{const m=worldPreview.live.motion.get(0);return {
  slot:p.slot+1,active_slot:p.slot,generation:p.generation,motion_revision:0,
  cell:[...m.cell],target:[...m.cell],budget:p.budget,deadline:0,
  position_source:'owner_projection',received_ms:performance.now()};};
 window.__summonOwner=async pets=>{
  const live=worldPreview.live,added=[],removed=[];
  for(const [slot,actor]of live.motion){if(slot===0)continue;const next=pets[`0:${slot-1}`];
   if(!next||next.generation!==actor.generation)removed.push({slot,generation:actor.generation});}
  for(const p of Object.values(pets)){if(p.storage===0&&live.motion.get(p.slot+1)?.generation!==p.generation)added.push(__summonActor(p));}
  await __petEvent({type:'owner_pets',revision:live.ownerRevision+1,pets,
   actors_added:added,actors_removed:removed,pending_cancelled_slots:[]});
 };
 window.__summonSeed=async(pets=fixture.initial,epoch=1812)=>{
  window.__petSeed=structuredClone(__summonBase);__petSeed.world.pets=structuredClone(pets);
  const owner=__petSeed.latest[0];__petSeed.latest=[owner,...Object.values(pets).filter(p=>p.storage===0).map(p=>({
   slot:p.slot+1,active_slot:p.slot,generation:p.generation,motion_revision:0,cell:[...owner.cell],target:[...owner.cell],
   budget:p.budget,deadline:0,position_source:'owner_projection',received_ms:performance.now()}))];
  await __petSync(epoch);
 };
 const banner=document.querySelector('#pets-panel>div');
 if(banner?.textContent.includes('OFFLINE'))banner.textContent='OFFLINE / SYNTHETIC · 口袋拖入空出战槽 · 非真实召唤';
 for(const type of ['dragstart','drop','dragend'])document.getElementById('pet-summon-slots').addEventListener(type,e=>{
  __petDragEvents.push({type,active:e.target.closest?.('[data-summon-slot]')?.dataset.summonSlot,synthetic_authority:true});
 });
}'''


def verify_summon(page, out, report):
    """Same normal page and native mouse harness; no replacement UI/drag code."""
    state = next(x['state'] for x in json.loads((ROOT / HISTORY).read_text())['steps']
                 if x['step'] == 'pre_logout')
    fixture = summon_fixture()
    state['world']['pets'] = fixture['initial']
    report.update(historical_state_replay=True, synthetic_pets_and_authority=True,
                  actual_summon=False, production_pure_model='PetSummon + PetLifecycle',
                  limits=['Native mouse on production normal page, synthetic authority only.',
                          '8F/BC fixtures use real pure reducer and intent; no actual protocol transport or game acceptance.',
                          'Foreign-token rejection uses one deliberately synthetic DragEvent; all successful gestures use native mouse.',
                          'No live accounts, persistence, reload into real service, Windows or touch claim.'])
    (out / 'synthetic-model-fixture.json').write_text(json.dumps(fixture, ensure_ascii=False, indent=2)+'\n')

    def check(js, label):
        if not page.evaluate(js):
            report['failed_view'] = page.evaluate('''()=>({ready:worldPreview.live.ready,gate:petUI.gate(),
              shared:petUI.pocketDragOptions?.gate(),selection:petUI.selection,preview:!!petUI.pocketPreview,
              posts:__petPosts.map(({path,body})=>({path,body})),events:__petDragEvents})''')
            page.locator('#pets-panel').screenshot(path=str(out / 'failure.png'))
            raise AssertionError(label)
        report['checks'].append(label)

    def open_pets():
        if page.locator('#pets-panel').is_hidden():
            page.locator('[data-panel-target="pets-panel"]').click()

    def drag(source=19, active=2):
        a = page.locator(f'#pet-pocket-grid [data-slot="{source}"]')
        b = page.locator(f'#pet-summon-slots [data-summon-slot="{active}"]')
        a.scroll_into_view_if_needed();box = a.bounding_box()
        page.mouse.move(box['x']+20, box['y']+box['height']/2);page.mouse.down()
        page.mouse.move(box['x']+37, box['y']+box['height']/2+3, steps=4)
        b.scroll_into_view_if_needed();box = b.bounding_box()
        page.mouse.move(box['x']+box['width']/2, box['y']+box['height']/2, steps=12)
        page.mouse.move(box['x']+box['width']/2+1, box['y']+box['height']/2, steps=2)
        page.mouse.up()

    def preview(active=2):
        page.locator('#pet-pocket-grid [data-slot="19"]').click()
        page.locator('#pet-care button').nth(active).click()

    page.evaluate(SETUP, state)
    page.evaluate(SUMMON_SETUP, fixture)
    open_pets()
    check('petUI.pocketDragOptions?.summonElement===document.getElementById("pet-summon-slots") && document.querySelectorAll("#pet-summon-slots [data-summon-slot]").length===3 && petUI.pocketDragAllowed()',
          'normal production host exposes three summon destinations with the existing pocket drag controller')
    page.evaluate('window.__summonBefore=JSON.stringify(gameplay.world.pets)')
    for active in range(3):
        preview(active)
        check(f'petUI.selection?.kind==="pet_summon" && petUI.selection.pocket===19 && petUI.selection.active==={active} && !!petUI.selection.dragGuard && __petPosts.length===0',
              f'detail button for empty active {active} creates only the existing summon preview')
        check('document.activeElement===document.getElementById("pet-summon-confirm") && !document.getElementById("pet-summon-confirm").disabled',
              'normal root callback focuses explicit summon confirmation')
        if active == 2:
            page.locator('#pets-panel').screenshot(path=str(out / 'summon-desktop-preview-synthetic.png'))
        page.locator('#pet-summon-cancel').click()
    check('!petUI.selection && __petPosts.length===0 && JSON.stringify(gameplay.world.pets)===__summonBefore',
          'all three cancelled detail previews preserve the complete authoritative roster')
    preview();page.keyboard.press('Escape')
    check('!petUI.selection && __petPosts.length===0', 'Escape cancels unsent summon preview with zero POST')
    preview();page.locator('[data-panel-close="pets-panel"]').click();open_pets()
    check('!petUI.selection && __petPosts.length===0', 'normal panel close discards only unsent summon preview')
    drag(source=0)
    check('!petUI.selection && __petPosts.length===0', 'variant1 pocket source cannot be dragged into summon')
    preview()
    page.evaluate('async()=>{const p=structuredClone(gameplay.world.pets);p["1:19"].projection_revision++;await __summonOwner(p)}')
    check('!petUI.selection && document.getElementById("pet-summon-confirm").disabled && __petPosts.length===0',
          'authoritative full source change revokes unsent summon preview')
    page.evaluate('__summonSeed()');preview()
    page.evaluate('async()=>{const p=structuredClone(gameplay.world.pets);p["1:19"].generation++;await __summonOwner(p)}')
    check('!petUI.selection && __petPosts.length===0', 'same-slot replacement generation cancels the old source preview')
    page.evaluate('__summonSeed()');preview()
    page.evaluate('__summonSeed(undefined,1813)')
    check('!petUI.selection && __petPosts.length===0', 'new epoch/full sync cancels old drag choice without replay')
    page.evaluate('__summonSeed()');preview()
    page.evaluate('__summonOwner(__summonFixture.stages[0].pets)')
    check('!petUI.selection && __petPosts.length===0', 'authoritative source conversion and target occupation invalidate preview')
    page.evaluate('__summonSeed(__summonFixture.full)');drag()
    check('!petUI.selection && __petPosts.length===0', 'full active roster cannot swap or auto-recall through summon drop')
    page.evaluate('__summonSeed()')
    page.evaluate('()=>{worldPreview.live.pending.add(0);petUI.paint()}');drag()
    check('!petUI.selection && __petPosts.length===0', 'shared movement pending blocks drag with zero POST')
    page.evaluate('()=>{worldPreview.live.pending.clear();petUI.paint()}')
    page.evaluate('''()=>{const d=new DataTransfer();d.setData('application/x-lrmm-pet-pocket-preview','foreign');
      document.querySelector('#pet-summon-slots [data-summon-slot="2"]').dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:d}));}''')
    check('!petUI.selection && __petPosts.length===0', 'external synthetic MIME token cannot create an internal drag intent')
    for active in range(3):
        drag(active=active)
        check(f'__petPosts.length==={active+1} && __petPosts[{active}].body.active_slot==={active} && petUI.busy',
              f'desktop native drag to slot {active} sends immediately')
        page.evaluate("""async()=>{
          const b=__petPosts.at(-1).body;
          __petPosts.at(-1).resolve({kind:'pet_summon',epoch:b.epoch,request_id:b.request_id,
            pocket_slot:b.pocket_slot,active_slot:b.active_slot,source_generation:b.expected_source.generation,status:'rejected'});
          await Promise.resolve();
        }""")
        check('!petUI.busy && JSON.stringify(gameplay.world.pets)===__summonBefore',
              'synthetic refusal leaves the roster unchanged')
    report['synthetic_refusals']=page.evaluate('__petPosts.splice(0).map(({path,body})=>({path,body}))')
    page.set_viewport_size({'width':430,'height':900})
    drag()
    check('petUI.flight?.kind==="pet_summon" && petUI.flight.active===2 && __petPosts.length===1',
          'native narrow viewport drop sends directly')
    page.locator('#pets-panel').screenshot(path=str(out / 'summon-narrow-pending-synthetic.png'))
    drag()
    check('''(()=>{const b=__petPosts[0]?.body;return __petPosts.length===1&&__petPosts[0].path==='/api/pets/summon'&&
      Object.keys(b).sort().join(',')==='active_slot,epoch,expected_source,expected_target,pocket_slot,request_id'&&
      b.epoch===worldPreview.live.epoch&&b.pocket_slot===19&&b.active_slot===2&&b.expected_target===null&&
      /^[A-Za-z0-9_-]{1,80}$/.test(b.request_id)&&JSON.stringify(b.expected_source)===JSON.stringify(__summonFixture.initial['1:19'])&&
      JSON.stringify(gameplay.world.pets)===__summonBefore&&petUI.busy})()''',
          'repeated drop while pending sends exactly one original six-field summon request and never optimistically changes pets')
    page.keyboard.press('Escape')
    check('petUI.busy && __petPosts.length===1', 'Escape after dispatch cannot cancel pending authority or resend')
    page.evaluate('''async()=>{await __summonOwner(__summonFixture.stages[0].pets);
      await __petEvent({type:'pet_operation',operation:__summonReceipt(0,0)});}''')
    check('petUI.busy && gameplay.world.pet_operation.status==="pending" && !gameplay.world.pets["1:19"] && !!gameplay.world.pets["0:2"]',
          'actual-model synthetic 8F conversion alone remains pending')
    page.evaluate('''async()=>{await __summonOwner(__summonFixture.stages[1].pets);
      await __petEvent({type:'pet_operation',operation:__summonReceipt(0,1)});}''')
    check('!petUI.busy && gameplay.world.pet_operation.status==="confirmed" && document.getElementById("pet-summon-status").textContent.includes("已确认") && __petPosts.length===1',
          'actual-model synthetic BC completes the existing public receipt through normal LiveConnection dispatch')
    page.evaluate('async()=>{__petPosts[0].resolve(__summonReceipt(0));await Promise.resolve();await Promise.resolve()}')
    check('!petUI.busy && gameplay.world.pet_operation.status==="confirmed" && __petPosts.length===1 && __petReads===0',
          'late HTTP pending cannot downgrade confirmed SSE or repeat summon')
    page.locator('#pets-panel').screenshot(path=str(out / 'summon-narrow-confirmed-synthetic.png'))
    check('__petDragEvents.some(e=>e.type==="dragstart"&&e.types?.includes("application/x-lrmm-pet-pocket-preview")) && __petDragEvents.some(e=>e.type==="drop"&&e.active==="2")',
          'successful path used production native dragstart and real destination drop')
    report['native_drag_events']=page.evaluate('__petDragEvents')
    report['synthetic_posts']=page.evaluate('__petPosts.map(({path,body})=>({path,body}))')
    report['synthetic_refreshes']=page.evaluate('__petReads')
    page.evaluate('window.dispatchEvent(new Event("pagehide"))')
    check('!petUI.pocketDrag && !petUI.pocketPreview', 'normal page exit clears native drag context')


SUMMON_SOURCES = [
    'gateway/pet_summon.py','gateway/pet_lifecycle.py','gateway/pet_view.py',
    'gateway/pet_control.py','gateway/pet_growth.py','gateway/pet_equipment.py',
    'gateway/owner_pet_session.py','gateway/entry.py','gateway/protocol.py','gateway/npc.py','gateway/skill_effects.py',
    'docs/tasks/T1550-pet-summon-drag-contract.md',
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--summon', action='store_true', help='Direct native summons and detail previews; synthetic authority only')
    args = parser.parse_args()
    sources = [str(Path(__file__).relative_to(ROOT)), HISTORY, ROWS]
    if args.summon:
        return run_page(args.output, 't1553-pet-summon-drag-browser-',
                        sources + SUMMON_SOURCES, verify_summon)
    return run_page(args.output, 't812-pet-drag-browser-', sources, verify)


if __name__ == '__main__':
    raise SystemExit(main())
