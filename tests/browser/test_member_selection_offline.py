"""Normal page member controls with synthetic authority; zero game/API access."""
import argparse,json
from experience_controls import SOURCE, front, close, focus_source
from offline_page import ROOT,run_page
from test_fireball_offline import HISTORY,SETUP

def verify(page,out,r):
 r.update(synthetic_authority=True,limits=['No actual73/74/75/76 server movement or combat acceptance','Original custom groups, Windows and skill/item selection integration remain open'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 setup=SETUP.replace('OFFLINE FIREBALL','OFFLINE MEMBER SELECTION').replace('1725','1987')
 def check(js,label):
  if not page.evaluate(js):
   r['failure_context']=page.evaluate("()=>({selection:memberSelectionUI.snapshot(),context:worldPreview.memberContext(),entry:worldPreview.live.entryGeneration,progress:worldPreview.moveProgress(),calls:__calls.map(c=>({path:c.path,body:c.body})),status:document.getElementById('status').textContent,battle:document.getElementById('battle-status').textContent})")
   raise AssertionError(label)
  r['checks'].append(label)
 def seed():
  page.evaluate(setup,state);page.wait_for_load_state('networkidle');page.evaluate('worldPreview.render()');front(page,'command-panel')
 def select(code):
  page.evaluate('document.activeElement?.blur()');page.keyboard.press(code)
 def move():
  return page.evaluate('''()=>{const v=worldPreview,s=memberSelectionUI.snapshot(),a=[v.sim.player,...v.sim.pets].find(a=>a.serverSlot===s.actors[0]?.slot);for(const[dx,dy]of [[-1,0],[0,-1],[1,0],[0,1]]){const g={x:a.cell.x+dx,y:a.cell.y+dy},p=v.planSelectedMove(g,s,{route:'astar',maxSteps:1,maxNativeSteps:1});if(p.status==='ok'&&p.path.length===2)return v.commandSelected(g,{route:'astar',maxSteps:1,maxNativeSteps:1})}throw Error('No one-step fixture route')}''')
 def ack(plan):
  page.evaluate('''async p=>{__calls.at(-1).resolve({sent:true});await Promise.resolve();await Promise.resolve();const v=worldPreview;for(const a of p.actors){const m=v.live.motion.get(a.slot);await __fireEvent({...m,type:'update',target:a.target,motion_revision:(m.motion_revision||0)+1,received_ms:performance.now(),deadline:v.live.serverNow(),budget:5})}for(let i=0;i<300&&v.moveProgress()!=='reached';i++)v.advance(25);v.render()}''',plan)
 seed();check("memberSelectionUI.snapshot().mode==='all'&&memberSelectionUI.snapshot().actors.length===4&&__calls.length===0",'initial current entry exposes four members with zero intent')
 close(page,'command-panel')
 portraits=page.locator('.native-portraits .native-face')
 portraits.nth(0).click()
 portraits.nth(3).click(modifiers=['Shift'])
 check("JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'&&__calls.length===0",
       'field portraits select owner plus third pet without opening a window or sending a request')
 check("document.querySelectorAll('.native-face[aria-pressed=true]').length===2",
       'portrait selection indicators mirror the selected group')
 portraits.nth(3).click()
 point=page.evaluate("""()=>{
  const canvas=document.getElementById('world'),box=canvas.getBoundingClientRect(),v=worldPreview;
  const p=gameplay.pos('4:23');
  return {x:(p.x-v.camera.x)*box.width/canvas.width,y:(p.y-v.camera.y-22)*box.height/canvas.height}
 }""")
 page.locator('#world').click(position=point)
 # This historical snapshot predates the top-level entry generation. First
 # verify it cannot authorize pursuit. Then project the fresh entry shape
 # from the fixture's collision authority for the positive synthetic case.
 check("worldPreview.live.entryGeneration===undefined&&__calls.length===0",
       'missing entry identity prevents a direct field request')
 state['entry_generation']=state['world']['map_collision']['entry_generation']
 r['synthetic_entry_generation']=state['entry_generation']
 seed()
 close(page,'command-panel')
 portraits.nth(3).click()
 page.locator('#world').click(position=point)
 check("__calls.length===1&&__calls[0].path==='/api/attack'&&__calls[0].body.actor===2&&__calls[0].body.expected_target.entry_generation===900001",
       'one direct field click issues a single selected pet request for the current nearby monster')
 page.evaluate('__calls[0].resolve({sent:true})')
 page.wait_for_function('!gameplay.busy')
 # The ordinary field route must wait for both local transport and the
 # projected full-party stop. These are synthetic events, never live writes.
 other=page.evaluate("""async()=>{
  await __fireEvent({type:'attack_requested',target:'4:23',actor:2});
  const v=worldPreview,c=v.sim.player.cell,m={...gameplay.world.entities['4:23'],key:'4:24',id:24,
     entry_generation:900002,cell:[c.x-2,c.y]};
  await __fireEvent({type:'entity',entity:m});
  const canvas=document.getElementById('world'),box=canvas.getBoundingClientRect(),p=gameplay.pos(m.key);
  return {x:(p.x-v.camera.x)*box.width/canvas.width,y:(p.y-v.camera.y-22)*box.height/canvas.height}
 }""")
 canvas=page.locator('#world')
 canvas.click(position=other)
 check("__calls.length===2&&__calls[1].path==='/api/stop'&&gameplay.world.combat.target==='4:23'",
       'clicking the second monster requests only a stop while the first is active')
 page.evaluate('__calls[1].resolve({sent:true})')
 page.wait_for_function('!gameplay.busy')
 page.evaluate("__fireEvent({type:'attack_stopped',actor:2})")
 check("__calls.length===2&&gameplay.world.combat.target==='4:23'",
       'local stop response and individual member stop do not release a target switch')
 page.evaluate("__fireEvent({type:'attack_stopped'})")
 page.wait_for_function('__calls.length===3')
 check("__calls[2].path==='/api/attack'&&__calls[2].body.target==='4:24'&&__calls[2].body.actor===2&&__calls[2].body.expected_target.entry_generation===900002",
       'confirmed team stop releases one attack on the clicked identity by the original selected pet')
 page.evaluate("""async()=>{
  await __fireEvent({type:'attack_requested',target:'4:24',actor:2});
  __calls[2].resolve({sent:true});
 }""")
 page.wait_for_function('!gameplay.busy')
 page.locator('#field-stop').click()
 check("__calls.length===4&&__calls[3].path==='/api/stop'",'field stop sends one request')
 drop=page.evaluate("""async()=>{
  await __fireEvent({type:'attack_stopped'});
  __calls[3].resolve({sent:true});
  const v=worldPreview,c=v.sim.player.cell;
  await __fireEvent({type:'drop',drop:{id:7,item:3704,count:2,kind:0,cell:[c.x,c.y],generation:44}});
  const canvas=document.getElementById('world'),box=canvas.getBoundingClientRect(),p=v.screen(c);
  return {x:(p.x-8)*box.width/canvas.width,y:p.y*box.height/canvas.height}
 }""")
 page.wait_for_function('!gameplay.busy')
 canvas.click(position=drop)
 check("__calls.length===5&&__calls[4].path==='/api/pickup'",'one field click begins a synthetic pickup')
 page.evaluate("""async()=>{
  const b=__calls[4].body;
  window.__pickupResult={kind:'pickup_item',request_id:b.request_id,drop:b.expected,status:'pending'};
  await __fireEvent({type:'pickup_requested',drop_id:7});
  __calls[4].resolve(__pickupResult);
 }""")
 page.wait_for_function('!gameplay.busy')
 canvas.click(position=other)
 check("__calls.length===5&&!!combatApproachUI.intent?.afterPickup&&document.getElementById('battle-attack').disabled",
       'one new field target is held while its own pickup is pending, with no attack or movement')
 page.evaluate("""async()=>{
  await __fireEvent({type:'pickup',drop_id:7,actor_kind:3,actor_id:gameplay.world.player.entity_id});
  await __fireEvent({type:'inventory_operation',operation:{...__pickupResult,status:'confirmed'}});
 }""")
 page.wait_for_function('__calls.length===6')
 check("__calls[5].path==='/api/attack'&&__calls[5].body.target==='4:24'&&__calls[5].body.actor===2",
       'matching synthetic confirmation releases exactly one attack with no reselection')
 page.evaluate('__calls[5].resolve({sent:true})')
 page.wait_for_function('!gameplay.busy')
 seed()
 front(page,'command-panel')
 # T1535: normal button clicks; both Shift keys are explicit web compatibility.
 member_buttons=page.locator('#member-selection [aria-label="选择移动与普通攻击成员"] button')
 for shift in ('ShiftLeft','ShiftRight'):
  member_buttons.nth(1).click()
  check("memberSelectionUI.snapshot().mode==='single'&&memberSelectionUI.snapshot().actors[0].slot===0&&__calls.length===0",shift+' starts from normal owner button with zero POST')
  page.evaluate('window.__shiftBefore=memberSelectionUI.snapshot()')
  page.keyboard.down(shift)
  try:
   member_buttons.nth(2).click()
   check("(()=>{const s=memberSelectionUI.snapshot();return s.mode==='subset'&&JSON.stringify(s.actors.map(a=>a.slot))==='[0,1]'&&s.revision===__shiftBefore.revision+1&&__calls.length===0})()",shift+' normal pet button adds one current member with zero POST')
   page.evaluate('window.__shiftAdded=memberSelectionUI.snapshot()')
   member_buttons.nth(2).click()
   check("JSON.stringify(memberSelectionUI.snapshot())===JSON.stringify(__shiftAdded)&&__calls.length===0",shift+' repeated normal click preserves selection and revision without POST')
  finally:
   page.keyboard.up(shift)
 member_buttons.nth(0).click()
 page.evaluate('window.__shiftAll=memberSelectionUI.snapshot()')
 page.keyboard.down('ShiftLeft')
 try:
  member_buttons.nth(2).click()
  check("JSON.stringify(memberSelectionUI.snapshot())===JSON.stringify(__shiftAll)&&memberSelectionUI.snapshot().mode==='all'&&__calls.length===0",'Shift click on already-all retains dynamic all mode with zero POST')
 finally:
  page.keyboard.up('ShiftLeft')
 member_buttons.nth(1).click()
 check("memberSelectionUI.snapshot().mode==='single'&&memberSelectionUI.snapshot().actors[0].slot===0&&__calls.length===0",'plain button after Shift still replaces selection')
 select('2');check("memberSelectionUI.snapshot().mode==='single'&&memberSelectionUI.snapshot().actors[0].slot===1&&__calls.length===0",'upper-row2 selects only first active pet without request')
 focus_source(page);page.keyboard.press('1');check("memberSelectionUI.snapshot().actors[0].slot===1",'select input focus does not steal digit')
 close(page,'system-panel');front(page,'command-panel');page.keyboard.press('Control+1');check("memberSelectionUI.snapshot().actors[0].slot===1",'Ctrl group shortcut is not claimed')
 before=page.evaluate('worldPreview.live.motion.get(0)');plan=move();check("__calls.length===1&&__calls[0].path==='/api/move-actor'&&__calls[0].body.actor.slot===1&&worldPreview.live.pending.size===1&&worldPreview.live.pending.has(1)",'pet normal command captures one versioned selected member intent')
 assert page.evaluate('worldPreview.live.motion.get(0)')==before;r['checks'].append('pet intent does not optimistically move owner')
 ack(plan);check("worldPreview.moveProgress()==='reached'&&worldPreview.live.pending.size===0",'only selected synthetic76 completes local pet segment')
 assert page.evaluate('worldPreview.live.motion.get(0)')==before;r['checks'].append('owner authoritative motion unchanged after pet confirmation')
 page.locator('#member-selection').screenshot(path=str(out/'pet-selected-moved.png'))
 seed();select('1');plan=move();check("__calls.length===1&&__calls[0].path==='/api/move-actor'&&__calls[0].body.actor.slot===0",'digit1 normal movement submits only owner')
 ack(plan);check("worldPreview.moveProgress()==='reached'",'owner synthetic75 independently reaches locally')
 seed();select('Backquote');plan=move();check("__calls.length===1&&__calls[0].path==='/api/move'&&__calls[0].body.actors.length===4",'backquote all preserves original full72 interface')
 ack(plan)
 seed();select('4');page.locator('#battle-attack').click();check("__calls.length===1&&__calls[0].path==='/api/attack'&&__calls[0].body.actor===2&&__calls[0].body.generation===worldPreview.live.ownerPets['0:2'].generation",'normal attack button sends only selected third pet')
 page.evaluate('async()=>{__calls[0].resolve({sent:true});await Promise.resolve();await Promise.resolve()}');page.wait_for_function('!gameplay.busy')
 # The exact current roster source changes; no server event or real removal is claimed.
 page.evaluate("()=>{delete worldPreview.live.ownerPets['0:2'];memberSelectionUI.sync()}")
 check("memberSelectionUI.snapshot().mode==='none'",'incomplete current roster invalidates selection instead of selecting replacement')
 check("worldPreview.commandSelected({x:1,y:1}).status==='invalid-selection'&&__calls.length===1",'none cannot fall back to whole party movement')
 seed();select('3');page.set_viewport_size({'width':430,'height':932});page.locator('#member-selection').screenshot(path=str(out/'member-mobile.png'))
 check("memberSelectionUI.snapshot().actors[0].slot===2&&document.querySelector('#member-selection button[aria-pressed=true]').textContent.includes('宠物2')",'mobile normal panel retains chosen identity')
 # Real pointer route through the normal canvas, with a deliberately empty fixture scene.
 seed();select('1');page.set_viewport_size({'width':1440,'height':1100})
 close(page,'command-panel')
 point=page.evaluate('''()=>{const v=worldPreview;v.liveWorld.entities={};gameplay.world.entities={};gameplay.selected=null;const c=v.sim.player.cell,g={x:c.x-1,y:c.y};if(v.planSelectedMove(g,memberSelectionUI.snapshot(),{route:'native'}).status!=='ok')throw Error('Pointer route unavailable');const p=v.screen(g),box=document.getElementById('world').getBoundingClientRect();return {x:box.x+p.x*box.width/document.getElementById('world').width,y:box.y+p.y*box.height/document.getElementById('world').height}}''')
 page.mouse.click(point['x'],point['y']);check("__calls.length===1&&__calls[0].path==='/api/move-actor'&&__calls[0].body.actor.slot===0",'actual normal canvas click respects owner-only selection')
 front(page,'command-panel');page.locator('#member-selection').screenshot(path=str(out/'owner-selected.png'))
 # T1012: exercise actual public refresh + full normal-page hydration. The
 # existing setup replaces refresh; call its prototype explicitly and suppress
 # only openEvents so this never creates a transport connection.
 seed();select('2')
 page.evaluate("""()=>{const l=worldPreview.live;window.__memberBeforeRefresh=memberSelectionUI.snapshot();const open=l.openEvents;l.openEvents=()=>{};try{LiveConnection.prototype.refresh.call(l)}finally{l.openEvents=open}worldPreview.render()}""")
 check("!worldPreview.live.ready&&memberSelectionUI.snapshot().mode==='none'&&Array.from(document.querySelectorAll('#member-selection button')).every(b=>b.disabled)&&__calls.length===0",'actual refresh exposes disabled none without business request')
 check("worldPreview.commandSelected({x:1,y:1}).status==='invalid-selection'&&__calls.length===0",'refresh none cannot issue selected or full-party movement')
 page.evaluate("async()=>{await worldPreview.live.sync(structuredClone(__fireState),worldPreview.live.generation);worldPreview.setPaused(true);worldPreview.render()}")
 check("worldPreview.live.ready&&memberSelectionUI.snapshot().epoch===__memberBeforeRefresh.epoch&&memberSelectionUI.snapshot().entry_generation===__memberBeforeRefresh.entry_generation&&memberSelectionUI.snapshot().mode==='none'&&__calls.length===0",'same-entry normal hydration conservatively retains none')
 # Hydration clears the combat target independently of member selection.
 # Re-select through the ordinary dropdown so attack reaches the none guard.
 page.locator('#monster-list').select_option('4:23')
 check("gameplay.selected==='4:23'&&gameplay.world.entities[gameplay.selected].kind===4&&gameplay.world.entities[gameplay.selected].hp>0&&gameplay.world.entities[gameplay.selected].status!==1&&memberSelectionUI.snapshot().mode==='none'&&__calls.length===0",'normal dropdown selects current living fixture target while members remain none')
 page.locator('#battle-attack').click()
 check("memberSelectionUI.snapshot().mode==='none'&&document.getElementById('battle-status').textContent==='请先选择要普通攻击的角色或出战宠物；未发送请求。'&&worldPreview.commandSelected({x:1,y:1}).status==='invalid-selection'&&__calls.length===0",'recovered none with valid target cannot send ordinary attack or whole-party fallback')
 page.locator('#member-selection').screenshot(path=str(out/'same-entry-refresh-none.png'))
 select('2');check("memberSelectionUI.snapshot().mode==='single'&&memberSelectionUI.snapshot().actors[0].slot===1&&__calls.length===0",'explicit reselection restores current member with zero request')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t987-member-browser-',(__file__,SOURCE,HISTORY,'tests/browser/test_fireball_offline.py','web/member-selection-ui.js','web/navigation.js','web/live-connection.js','web/world-player.js','web/gameplay-ui.js'),verify))
