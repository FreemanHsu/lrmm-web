"""Normal page F-key item route with synthetic authority; no game network."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import HISTORY,SETUP
from experience_controls import SOURCE, front, close, focus_source

def bind_item(page,item):
 front(page,'system-panel')
 page.locator('#quickbar-source').select_option(f'item:{item}:0')
 page.locator('#quickbar-target').select_option('0')
 page.locator('#quickbar-bind').click()
 close(page,'system-panel')

SETUP_ITEMS=SETUP.replace('OFFLINE FIREBALL','OFFLINE QUICK ITEM').replace('1725','2051').replace('await __seedFire();', '''
 w.inventory_operation=null;w.inventory_previous=null;w.pet_operation=null;w.combat.target=null;
 w.inventory.pocket[79]={slot:79,item:3705,count:2,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 for(const [slot,row] of Object.entries(w.inventory.pocket))if(row.item===3705&&slot!=='79')delete w.inventory.pocket[slot];
 w.consumable_capabilities={profiles:[{profile_id:'ordinary-character-stat-zero-delay-v1',item:3705,name:'合成测试MP药',target:3,quantity:1,stat:'mp',stat_index:11,maximum_stat:'max_mp',amount:65535}]};
 w.pet_consumable_capabilities={profiles:[{profile_id:'ordinary-own-active-pet-stat-zero-delay-v1',item:3705,name:'合成测试MP药',target:'own_active_pet',quantity:1,stat:'mp',stat_index:11,maximum_stat:'max_mp',amount:65535}]};
 await __seedFire();''',1)

def verify(page,out,r):
 r.update(synthetic_authority=True,actual_game_server=False,limits=['Synthetic owner/pet item results only; no actual84/85/BD or persistence claim.'])
 state=next(q['state'] for q in json.loads((ROOT/HISTORY).read_text())['steps'] if q['step']=='recovered')
 def check(js,label):
  if not page.evaluate(js):
   r['failure_context']=page.evaluate("()=>({selection:memberSelectionUI.snapshot(),roster:worldPreview.memberContext(),note:document.getElementById('quickbar-status').textContent,itemNote:document.getElementById('inventory-status').textContent,calls:__calls.map(q=>({path:q.path,body:q.body})),directBusy:gameplay.statItemBusy,gate:quickbarIntegration.gate()})")
   raise AssertionError(label)
  r['checks'].append(label)
 def seed():
  page.evaluate(SETUP_ITEMS,state);page.wait_for_load_state('networkidle');page.evaluate('worldPreview.render();quickbarIntegration.paint()')
 def key(k):page.evaluate('document.activeElement?.blur()');page.keyboard.press(k)
 def bind():
  bind_item(page,3705)
 seed();bind();key('1')
 check("memberSelectionUI.snapshot().actors.length===1&&memberSelectionUI.snapshot().actors[0].slot===0",'normal digit selects sole owner')
 page.locator('[data-quickbar-slot="0"]').click(modifiers=['Shift']);check('gameplay.inventorySelection?.source_slot===79&&__calls.length===0','pointer previews item with zero request')
 page.locator('#inventory-cancel').click();check('!gameplay.inventorySelection&&__calls.length===0','normal cancel zero request')
 key('F1');check("__calls.length===1&&__calls[0].path==='/api/inventory/use-stat'&&__calls[0].body.source_slot===79&&gameplay.statItemBusy",'normal F1 submits one current owner item through production sender')
 check('worldPreview.liveWorld.inventory.pocket[79].count===2&&worldPreview.liveWorld.player.stats[11]===130','no optimistic inventory or MP')
 page.evaluate("async()=>{__calls[0].resolve({status:'pending',request_id:__calls[0].body.request_id});await Promise.resolve();await Promise.resolve()}");page.wait_for_function('!gameplay.busy')
 key('F1');check('__calls.length===1&&gameplay.statItemBusy','HTTP before SSE preserves local unresolved lock')
 page.evaluate("""async()=>{const q=__calls[0].body;await __fireEvent({type:'inventory_delta',slot:79,item:{...q.expected,count:1}});await __fireEvent({type:'vitals',actor_kind:3,index:11,value:worldPreview.liveWorld.player.stats[13]});await __fireEvent({type:'inventory_operation',operation:{kind:'use_stat',request_id:q.request_id,source_slot:79,item:q.expected,profile_id:'ordinary-character-stat-zero-delay-v1',stat:'mp',stat_index:11,status:'confirmed',state_before:{before:130,maximum:worldPreview.liveWorld.player.stats[13],expected_after:worldPreview.liveWorld.player.stats[13]},observed:{source:true,stat:true,value:worldPreview.liveWorld.player.stats[13]}}})}""")
 check('!gameplay.statItemBusy&&__calls.length===1&&worldPreview.liveWorld.inventory.pocket[79].count===1','only current synthetic two-part authority releases local lock')
 check("document.querySelector('#field-log').textContent.includes('本格药品 2→1，MP 130→'+gameplay.world.player.stats[13])",'in-world log shows stack and actual MP observation')
 page.locator('#bag-panel').screenshot(path=str(out/'owner-confirmed-synthetic.png'))
 seed();bind();key('Backquote');key('F1');check('__calls.length===0&&!gameplay.inventorySelection','multiple selected members do not default to owner')
 seed();bind();key('1');page.evaluate('memberSelectionUI.toggle(0)');key('F1');check('__calls.length===0&&!gameplay.inventorySelection','none remains zero request')
 seed();bind();key('2');key('F1')
 check("__calls.length===1&&__calls[0].path==='/api/inventory/use-pet-stat'&&__calls[0].body.target.slot===0&&__calls[0].body.target.generation===worldPreview.liveWorld.pets['0:0'].generation",'normal F1 maps member slot1 to current active pet0')
 key('F1');check('__calls.length===1&&petStatItemUI.busy','pet direct flight prevents repeated F')
 page.evaluate("async()=>{__calls[0].reject(Error('synthetic transport loss'));await Promise.resolve();await Promise.resolve()}");page.wait_for_function('__reads===1')
 key('F1');check('__calls.length===1&&petStatItemUI.busy','pet unknown remains owned without resend')
 page.locator('#quickbar').screenshot(path=str(out/'pet-unknown-synthetic.png'))
 seed();bind();key('1');focus_source(page);page.keyboard.press('F1');check('__calls.length===0','editing focus does not consume F')
 close(page,'system-panel');page.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'F1',repeat:true,bubbles:true}))");check('__calls.length===0','repeated key event zero request')
 page.set_viewport_size({'width':430,'height':932});page.locator('#quickbar').screenshot(path=str(out/'quick-item-mobile-synthetic.png'))
 check("document.getElementById('key-settings').textContent.includes('满值仍消耗')",'normal pre-action help states consumption at full vitals')

 # Desktop portrait choices use an explicit recipient while preserving the movement group.
 page.set_viewport_size({'width':1280,'height':720})
 slot=page.locator('[data-quickbar-slot="0"]')
 faces=page.locator('.native-face')
 def aim():
  slot.click()
  check('!document.getElementById("field-medicine").hidden && !gameplay.inventorySelection && !__calls.length','selecting the medicine does not send or open the bag')
 seed();bind();key('Backquote');slot.click()
 check('document.getElementById("field-medicine").hidden && !__calls.length && petStatItemUI.busy','unresolved earlier pet request blocks portrait reuse even after same-entry sync')
 def fresh_page():
  assert not page.evaluate('__offlineForbidden')
  page.reload(wait_until='networkidle')
  page.wait_for_function('!!window.worldPreview && !!window.gameplay')
  seed();bind()
 fresh_page();key('Backquote');aim()
 check("!document.getElementById('field-target').textContent.includes('undefined')",'unknown target level is shown as missing')
 page.screenshot(path=out/'choose-recipient-synthetic.png')
 page.keyboard.press('Escape')
 check('document.getElementById("field-medicine").hidden && document.getElementById("system-panel").hidden && !__calls.length','Escape cancels only the recipient prompt')
 aim();page.evaluate("window.dispatchEvent(new Event('blur'))");faces.nth(1).click()
 check('!__calls.length','loss of focus revokes recipient mode')
 key('Backquote');aim()
 page.evaluate('gameplay.world.inventory.pocket[79]=structuredClone(gameplay.world.inventory.pocket[79])')
 faces.first.click()
 check('!__calls.length','an identical replacement stack cannot inherit the held potion')
 aim()
 box=faces.nth(1).bounding_box()
 page.mouse.move(box['x']+25,box['y']+26);page.mouse.down()
 page.evaluate("gameplay.world.pets['0:0'].generation++")
 page.mouse.up()
 check('!__calls.length','pet replacement between press and release does not use medicine')
 # Place synthetic party members apart, then project two onto one another.
 mark=page.locator('[data-recipient="0"]')
 def spread():
  page.evaluate("""()=>{const {sim}=worldPreview;
    sim.pets.forEach((a,i)=>{a.pos={x:sim.player.pos.x+100+i*70,y:sim.player.pos.y}});
    worldPreview.render()}""")
 seed();bind();key('Backquote');spread();aim()
 check('!document.querySelector(".field-recipients button").hidden','owner has a separate scene medicine marker')
 page.evaluate("()=>{const {sim}=worldPreview;sim.pets[0].pos={...sim.player.pos};worldPreview.render()}")
 check("document.querySelectorAll('.field-recipients button:not([hidden])').length===worldPreview.sim.pets.length-1",'overlapping scene marks both disappear')
 page.mouse.click(540,455)
 check('!__calls.length && document.querySelector(".field-recipients").hidden','missing a marker consumes neither a potion nor a movement request')
 spread();aim()
 box=mark.bounding_box()
 page.mouse.move(box['x']+23,box['y']+13);page.mouse.down()
 page.evaluate("gameplay.world.inventory.pocket[79].count--")
 page.mouse.up()
 check('!__calls.length','stack changed during scene gesture cannot be used')
 seed();bind();key('Backquote');spread();aim()
 pet_mark=page.locator('[data-recipient="1"]')
 box=pet_mark.bounding_box()
 page.mouse.move(box['x']+20,box['y']+15);page.mouse.down()
 page.evaluate("()=>{const {sim}=worldPreview;sim.pets[0].pos.x+=60;worldPreview.render()}")
 page.mouse.up()
 check('!__calls.length','a pet moving out from under the cursor cannot receive an unintended dose')
 spread();aim()
 page.screenshot(path=out/'scene-recipient-synthetic.png')
 mark.dblclick()
 check("__calls.length===1 && __calls[0].path==='/api/inventory/use-stat' && memberSelectionUI.snapshot().mode==='all'",'a double click on the owner marker consumes once with no ground click or selection change')
 page.evaluate("()=>__calls[0].reject(Object.assign(Error('synthetic refusal'),{serverRejected:true}))")
 page.wait_for_function('!gameplay.busy && !gameplay.statItemBusy')
 seed();bind();key('2');aim()
 faces.first.dblclick()
 check("__calls.length===1 && __calls[0].path==='/api/inventory/use-stat' && __calls[0].body.source_slot===79 && memberSelectionUI.snapshot().actors[0].slot===1",'owner portrait dispatches once even on double click')
 page.evaluate("()=>__calls[0].reject(Object.assign(Error('synthetic refusal'),{serverRejected:true}))")
 page.wait_for_function('!gameplay.busy && !gameplay.statItemBusy')
 seed();bind();key('Backquote');key('F1')
 check('!document.getElementById("field-medicine").hidden && !__calls.length','F1 with a group waits for an explicit recipient')
 faces.nth(1).click()
 check("__calls.length===1 && __calls[0].path==='/api/inventory/use-pet-stat' && __calls[0].body.target.slot===0 && memberSelectionUI.snapshot().mode==='all'",'group F1 then portrait uses one current pet potion without changing selection')


# Same normal page and isolation harness, with a fixed already-approved profile.
SETUP_DELAYED=SETUP_ITEMS.replace('3705','4376').replace('stat-zero-delay-v1','stat-delayed-v1').replace('amount:65535','amount:20,client_delay_ms:231').replace('await __seedFire();', "w.consumable_delay_state={profile_id:'same-item-client-delay-v1',epoch:s.epoch,blocked_ms:0,capacity_remaining_ms:0,remaining_ms:{}};await __seedFire();",1).replace('火球术','延迟药 F 入口')

def verify_delayed(page,out,r):
 r.update(synthetic_authority=True,actual_game_server=False,delayed=True,item=4376,
          limits=['Only synthetic owner/pet 4376 MP20/231ms authority; no actual84/85/BD, game server, save or Windows timing proof.',
                  'Post-callback shared-delay boundaries are verified separately with production-class dispatch tests.',
                  'Refresh coverage here is production sync hydration of synthetic state, not live HTTP hard reload.'])
 state=next(q['state'] for q in json.loads((ROOT/HISTORY).read_text())['steps'] if q['step']=='recovered')
 def check(js,label):
  if not page.evaluate(js):
   r['failure_context']=page.evaluate("()=>({selection:memberSelectionUI.snapshot(),note:document.getElementById('quickbar-status').textContent,itemNote:document.getElementById('inventory-status').textContent,petNote:document.getElementById('pet-stat-item-status').textContent,calls:__delayedPosts,delay:gameplay.consumableDelay,gate:quickbarIntegration.gate()})")
   raise AssertionError(label)
  r['checks'].append(label)
 def key(k):page.evaluate('document.activeElement?.blur()');page.keyboard.press(k)
 def seed():
  page.evaluate(SETUP_DELAYED,state);page.wait_for_load_state('networkidle')
  page.evaluate("""()=>{
   window.__delayedPosts??=[];
   for(const id of ['bag-panel','quickbar']){document.getElementById('t1100-'+id)?.remove();const badge=document.createElement('div');badge.id='t1100-'+id;badge.textContent='OFFLINE / SYNTHETIC · 4376 延迟药 · 零实服请求';badge.style='background:#8b1616;color:white;padding:8px';document.getElementById(id).prepend(badge)}
   const live=worldPreview.live;
   live.post=(path,body)=>{
    live.beforePost(path);
    const expectedPath=__delayedPosts.length===0?'/api/inventory/use-stat':'/api/inventory/use-pet-stat';
    if(__delayedPosts.length>=2||path!==expectedPath||body.expected?.item!==4376||body.source_slot!==79)throw Error('Unexpected synthetic delayed intent');
    __delayedPosts.push({path,body:structuredClone(body)});
    return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}));
   };
   window.__delay=remaining=>__fireEvent({type:'consumable_delay_state',state:{profile_id:'same-item-client-delay-v1',epoch:live.epoch,blocked_ms:0,capacity_remaining_ms:0,remaining_ms:{4376:remaining}}});
   worldPreview.render();quickbarIntegration.paint();
  }""")
  bind_item(page,4376)
 seed();key('1')
 check("gameplay.consumableDelayRemaining(worldPreview.liveWorld.consumable_capabilities.profiles[0])===0",'normal hydrate retains fixed delayed capability and shared ready state')
 page.locator('[data-quickbar-slot="0"]').click(modifiers=['Shift'])
 check('gameplay.inventorySelection?.source_slot===79&&__delayedPosts.length===0','delayed pointer selects source with zero POST')
 check("document.getElementById('inventory-use-hp').title.includes('231')",'normal inventory exposes original 231ms interval')
 page.locator('#inventory-cancel').click();check('!gameplay.inventorySelection&&__delayedPosts.length===0','delayed normal cancel zero POST')
 page.evaluate('gameplay.resetConsumableDelay()');key('F1');check('__delayedPosts.length===0','unknown shared delay rejects owner F')
 key('2');key('F1');check('__delayedPosts.length===0','unknown shared delay rejects pet F')
 page.evaluate('__delay(967)');key('1');key('F1');key('2');key('F1')
 check('__delayedPosts.length===0','same-ID positive interval blocks owner and pet F')
 page.wait_for_function('gameplay.consumableDelayRemaining(worldPreview.liveWorld.consumable_capabilities.profiles[0])===0')
 check('__delayedPosts.length===0','interval expiry does not queue or automatically resend')
 key('1');key('F1')
 check("__delayedPosts.length===1&&__calls.length===1&&__calls[0].path==='/api/inventory/use-stat'&&__calls[0].body.expected.item===4376&&gameplay.statItemBusy",'new normal F1 submits one delayed owner intent')
 check('worldPreview.liveWorld.inventory.pocket[79].count===2&&worldPreview.liveWorld.player.stats[11]===130','delayed owner dispatch has no optimistic quantity or MP')
 page.evaluate("async()=>{__calls[0].resolve({status:'pending',request_id:__calls[0].body.request_id});await Promise.resolve();await Promise.resolve()}");page.wait_for_function('!gameplay.busy')
 page.evaluate('__delay(0)');key('F1');check('__delayedPosts.length===1&&gameplay.statItemBusy','expired interval and HTTP pending do not release unresolved owner intent')
 page.evaluate("""async()=>{const q=__calls[0].body,w=worldPreview.liveWorld,value=Math.min(w.player.stats[13],130+20);
  await __fireEvent({type:'inventory_delta',slot:79,item:{...q.expected,count:1}});
  await __fireEvent({type:'vitals',actor_kind:3,index:11,value});
  await __fireEvent({type:'inventory_operation',operation:{kind:'use_stat',request_id:q.request_id,source_slot:79,item:q.expected,profile_id:'ordinary-character-stat-delayed-v1',stat:'mp',stat_index:11,status:'confirmed',state_before:{before:130,maximum:w.player.stats[13],expected_after:value},observed:{source:true,stat:true,value}}});
 }""")
 check('!gameplay.statItemBusy&&worldPreview.liveWorld.inventory.pocket[79].count===1&&__delayedPosts.length===1','matching synthetic source/stat authority confirms delayed owner once')
 page.locator('#bag-panel').screenshot(path=str(out/'delayed-owner-confirmed-synthetic.png'))
 seed();key('2')
 # Normal bag bridge/select/cancel remains local, not a shortcut submit.
 page.locator('[data-quickbar-slot="0"]').click(modifiers=['Shift']);page.locator('#inventory-use-pet').click()
 page.locator('#pet-stat-item-target').select_option('0');page.locator('#pet-stat-item-select').click()
 check('!!petStatItemUI.preview&&__calls.length===0&&__delayedPosts.length===1','normal delayed pet preview zero POST')
 page.locator('#pet-stat-item-cancel').click();check('!petStatItemUI.busy&&__delayedPosts.length===1','normal delayed pet cancel zero POST')
 key('F1')
 check("__calls.length===1&&__delayedPosts.length===2&&__calls[0].path==='/api/inventory/use-pet-stat'&&__calls[0].body.target.slot===0&&__calls[0].body.target.generation===worldPreview.liveWorld.pets['0:0'].generation",'normal delayed F1 maps sole member1 to exact active pet0')
 check('worldPreview.liveWorld.inventory.pocket[79].count===2','delayed pet dispatch has no optimistic decrement')
 page.evaluate('__delay(0)');key('F1');check('__calls.length===1&&petStatItemUI.busy','ready interval does not unlock pending pet intent')
 page.evaluate("""async()=>{const q=__calls[0].body,pr=petStatItemUI.profile(4376),before=q.expected_pet.mp,maximum=q.expected_pet.max_mp,value=Math.min(maximum,before+20),pets=structuredClone(gameplay.world.pets);
  window.__delayedPetReceipt={kind:'use_pet_stat',request_id:q.request_id,source_slot:79,item:q.expected,target:q.target,pet_before:q.expected_pet,profile_id:pr.profile_id,stat:'mp',stat_index:11,status:'confirmed',state_before:{before,maximum,expected_after:value},observed:{source:true,stat:true,value}};
  await __fireEvent({type:'inventory_delta',slot:79,item:{...q.expected,count:1}});
  pets['0:0'].stats[11]=value;
  await __fireEvent({type:'owner_pets',revision:(gameplay.world.pet_roster_revision||0)+1,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
  await __fireEvent({type:'inventory_operation',operation:__delayedPetReceipt});
  __calls[0].resolve({...__delayedPetReceipt,status:'pending',observed:{source:false,stat:false,value:null}});
 }""")
 page.wait_for_function('petStatItemUI.operation?.status==="confirmed"&&!petStatItemUI.busy')
 check('__delayedPosts.length===2&&worldPreview.liveWorld.inventory.pocket[79].count===1','synthetic pet two-part authority wins over late pending HTTP')
 check("Array.from(document.querySelectorAll('#field-log .quickbar-status')).at(-1).textContent.includes('出战槽 1 MP · 服务器已确认，本格药品 2→1，MP '+__delayedPetReceipt.state_before.before)",'current pet stack and observed MP reach player chat')
 page.set_viewport_size({'width':430,'height':932})
 page.locator('#bag-panel').screenshot(path=str(out/'delayed-pet-mobile-synthetic.png'))
 page.locator('#quickbar').screenshot(path=str(out/'delayed-quickbar-mobile-synthetic.png'))
 check("document.getElementById('quickbar').getBoundingClientRect().right<=innerWidth&&document.getElementById('pet-stat-item-panel').getBoundingClientRect().right<=innerWidth",'normal quickbar and pet panel containers fit narrow viewport')
 r['narrow_control_bounds']=page.evaluate("()=>['pet-stat-item-source','pet-stat-item-target','equipment-source','equipment-worn'].map(id=>{const b=document.getElementById(id).getBoundingClientRect();return {id,left:b.left,right:b.right,width:b.width,viewport:innerWidth,fits:b.left>=0&&b.right<=innerWidth}})")
 r['narrow_controls_fit']=all(q['fits'] for q in r['narrow_control_bounds'])
 r['synthetic_pet_result_text']=page.evaluate("()=>({inventory:document.getElementById('inventory-status').textContent,pet:document.getElementById('pet-stat-item-status').textContent})")
 check("document.getElementById('inventory-status').textContent.includes('给宠物使用1件')&&!document.getElementById('inventory-status').textContent.includes('整堆移动')",'normal inventory receipt identifies pet use instead of inventory movement')
 page.evaluate("()=>{const l=worldPreview.live;return l.event({id:l.lastId+1,type:'consumable_delay_state',epoch:l.epoch-1,state:{profile_id:'same-item-client-delay-v1',epoch:l.epoch-1,blocked_ms:967,capacity_remaining_ms:0,remaining_ms:{4376:967}}},l.generation)}")
 check('gameplay.consumableDelay.state.epoch===worldPreview.live.epoch&&__delayedPosts.length===2','old epoch interval event does not replace current anchor or resend')
 page.evaluate('__seedFire()');check('__delayedPosts.length===2&&!gameplay.statItemBusy&&!petStatItemUI.busy','normal synthetic sync hydration restores capability without replay')
 close(page,'bag-panel')
 focus_source(page);page.keyboard.press('F1');check('__delayedPosts.length===2','editing focus remains zero additional POST')
 close(page,'system-panel');page.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'F1',repeat:true,bubbles:true}))");check('__delayedPosts.length===2','repeat key remains zero additional POST')
 r['synthetic_posts']=page.evaluate('__delayedPosts');r['synthetic_refresh_reads']=page.evaluate('__reads')
 if not r['narrow_controls_fit']:raise AssertionError('Normal narrow pet target control overflows viewport; public CSS fix belongs to root')
 # The same pet slots and generations may return with lower HP/MP. Exercise
 # the actual phase/ready sequence without a live realm or a backend edit.
 page.set_viewport_size({'width':1280,'height':720})
 front(page,'pets-panel')
 for phase in ('transitioning','reconnecting'):
  page.evaluate("phase=>__fireEvent({type:'phase',phase})",phase)
  check("""(()=>{const slots=[...document.querySelectorAll('[data-summon-slot]')];
    return slots.length===3&&slots.every(n=>n.textContent.includes('待同步')&&!/HP [0-9]/.test(n.textContent))
      &&document.querySelector('#pet-recall-source').disabled
      &&[...document.querySelectorAll('.native-face')].every(n=>n.disabled&&!/HP [0-9]/.test(n.title));
  })()""",phase+' clears old owner/pet bars and all deployment slot readings')
  page.evaluate("""async phase=>{
    const w=__fireState.world,base=phase==='transitioning'?280:170;
    [w.player,...[0,1,2].map(i=>w.pets['0:'+i])].forEach((actor,index)=>{
      actor.hp=actor.stats[10]=base+index;actor.stats[11]=base-40+index;
    });
    await __seedFire();
  }""",phase)
  check("""(()=>{const faces=[...document.querySelectorAll('.native-face')],w=__fireState.world;
    return faces.length===4&&faces.every((face,index)=>{
      const p=index?w.pets['0:'+(index-1)]:w.player;
      const slot=index&&document.querySelector('[data-summon-slot="'+(index-1)+'"]');
      return face.title.includes('HP '+p.hp+' / ')&&face.title.includes('MP '+p.stats[11]+' / ')&&
       (!index||slot.textContent.includes('HP '+p.hp+'/')&&slot.textContent.includes('MP '+p.stats[11]+'/'));
    })&&__delayedPosts.length===2;
  })()""",phase+' presents fresh readings for the owner and three unchanged pet identities, no resend')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--delayed',action='store_true');a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1100-delayed-quick-item-' if a.delayed else 't1051-quick-item-browser-',(__file__,SOURCE,HISTORY,'web/experience.js','web/experience.css','tests/browser/test_fireball_offline.py','web/quickbar-ui.js','web/quickbar-integration.js','web/member-selection-ui.js','web/gameplay-ui.js','web/pet-stat-item-ui.js','web/world-player.js'),verify_delayed if a.delayed else verify))
