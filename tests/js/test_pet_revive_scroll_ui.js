'use strict';
// Production UI with synthetic DOM, transport and authority; no live consumption.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.children=[];this.textContent='';this.value='';this.disabled=false;this.hidden=false;this.dataset={};this.style={};this.classList={toggle(){}}}replaceChildren(...nodes){this.children=nodes}append(...nodes){this.children.push(...nodes)}setAttribute(){}set innerHTML(_){throw Error('Unsafe HTML')}}
const item=()=>({slot:23,item:8115,count:10,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const state=()=>({epoch:3,world:{map:'057',entities:{},player:{hp:16,max_hp:16,gold:0},pets_snapshot_complete:true,skills_snapshot_complete:true,pets:{'1:1':{storage:1,slot:1,generation:7,variant:1,stats_current:true,level:16,equipment_slots:0,resource:208,name:'<img onerror=bad>',hp:136,max_hp:136,projection_revision:0,origin:{record_hex:'00'.repeat(120),raw_hash:'synthetic'}}},inventory:{pocket:{23:item()},equipment:{}},drops:{},pickup_pending:{},combat:{target:null}},pet_revive_scroll_operation:null});
const receipt=(body,status='pending')=>({kind:'pet_revive_scroll',request_id:body.request_id,epoch:body.epoch,item_slot:body.item_slot,pocket_slot:body.pocket_slot,source_generation:body.expected_source.generation,item_count_before:body.expected_item.count,gold_before:body.expected_gold,status});
function setup(s=state(),siblings=false){
 const nodes=new Map(),calls=[];let refreshes=0,id=0;
 const $=k=>{if(!nodes.has(k))nodes.set(k,new Element);return nodes.get(k)};
 const w={},context=vm.createContext({window:w,document:{getElementById:$,createElement:()=>new Element},crypto:{randomUUID:()=>`scroll-${++id}`},Image:class{},Option:function(text,value){const n=new Element;n.textContent=text;n.value=value;return n},GAMEPLAY_ASSETS:{},GAME_CATALOG:{items:{8115:{name:'宠物复活卷轴'}},monsters:{}}});
 const live={ready:true,epoch:3,generation:1,pending:new Set,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}))},refresh(){refreshes++;return Promise.resolve()}};
 const view={live,$};
 if(siblings){
  for(const file of ['gameplay-ui.js','npc-ui.js','shop-ui.js','inventory-transfer-ui.js','pet-ui.js','pet-revive-ui.js'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),context);
  w.gameplay=new w.GameplayUI(view,{});w.npcUI=new w.NpcUI(view);w.shopUI=new w.ShopUI(view);w.inventoryTransferUI=new w.InventoryTransferUI(view);w.petUI=new w.PetUI(view);w.petReviveUI=new w.PetReviveUI(view);
 }
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-revive-scroll-ui.js','utf8'),context);
 const ui=w.petReviveScrollUI=new w.PetReviveScrollUI(view);
 if(siblings){w.gameplay.sync(s.world);w.npcUI.sync(s);w.shopUI.sync(s);w.inventoryTransferUI.sync(s);w.petUI.sync(s);w.petReviveUI.sync(s)}
 ui.sync(s);
 const node=k=>$('pet-revive-scroll-'+k),choose=()=>{node('item').value='23';node('item').onchange();node('source').value='1';node('source').onchange()};
 const event=op=>ui.event({type:'pet_revive_scroll_operation',epoch:live.epoch,operation:op});
 return {ui,w,live,node,calls,choose,event,context,get refreshes(){return refreshes}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('normal controls select any ordinary item slot and a full-HP variant1 pet at zero gold',async()=>{
 const x=setup();assert.equal(x.node('item').disabled,false);assert.equal(x.node('source').disabled,true);assert.match(x.node('item').children[1].textContent,/23.*宠物复活卷轴 × 10/);
 x.choose();assert.equal(x.node('source').disabled,false);assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/10 → 9/);assert.match(x.node('preview').textContent,/无需金币（当前 0 GP）/);assert.match(x.node('preview').textContent,/<img onerror=bad>/);assert.match(x.node('preview').textContent,/满HP/);
 x.node('cancel').onclick();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);assert.equal(x.ui.itemSelection,null);assert.match(x.node('status').textContent,/未发送/);
 x.choose();const before=copy(x.ui.world),p=x.ui.confirm(),r=x.calls[0];
 assert.equal(r.path,'/api/pets/revive/scroll');assert.deepEqual(Object.keys(r.body).sort(),['epoch','expected_gold','expected_item','expected_source','item_slot','pocket_slot','request_id']);assert.deepEqual(r.body.expected_item,before.inventory.pocket[23]);assert.deepEqual(r.body.expected_source,before.pets['1:1']);assert.equal(r.body.expected_gold,0);
 x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/不能撤销/);assert.deepEqual(copy(x.ui.world),before);
 x.event(receipt(r.body,'confirmed'));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
});
test('single last scroll previews zero and every legal equipment count is selectable',()=>{
 for(const slots of [0,1,2,3]){const s=state();s.world.inventory.pocket[23].count=1;s.world.pets['1:1'].equipment_slots=slots;const x=setup(s);x.choose();assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/1 → 0/)}
});
test('unsupported ordinary item fields, source and complete-state guards block requests',async()=>{
 const edits=[s=>s.world.player.gold='0',s=>s.world.player.gold=-1,s=>s.world.player.gold=4294967296,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>s.world.player.hp=0,s=>s.world.player.status=1,s=>s.world.pets['1:1'].variant=0,s=>s.world.pets['1:1'].storage=0,s=>s.world.pets['1:1'].slot=2,s=>s.world.pets['1:1'].generation=0,s=>s.world.pets['1:1'].stats_current=false,s=>s.world.pets['1:1'].equipment_slots=4];
 for(const [key,val] of [['slot',24],['item',8116],['count',0],['count',1000],['count',true],['option',1],['option_level',1],['duration',1],['synergy',1],['synergy_level',1],['option',false],['extra',0]])edits.push(s=>s.world.inventory.pocket[23][key]=val);
 edits.push(s=>delete s.world.inventory.pocket[23].duration);
 for(const edit of edits){const s=state();edit(s);const x=setup(s);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('full source, item, gold and stream changes invalidate preview before send',async()=>{
 for(const edit of [x=>x.ui.world.pets['1:1'].hp--,x=>x.ui.world.pets['1:1'].origin.raw_hash='changed',x=>x.ui.world.pets['1:1'].generation++,x=>x.ui.world.inventory.pocket[23].count--,x=>x.ui.world.inventory.pocket[23].duration++,x=>x.ui.world.player.gold++,x=>x.live.generation++]){
  const x=setup();x.choose();edit(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);assert.match(x.node('status').textContent,/已变化/);
 }
 const x=setup();x.choose();x.ui.world.pets['1:2']={slot:2};x.ui.paint();assert.notEqual(x.ui.choice,null);
});
test('synthetic A4/85 and unchanged gold never infer a result; receipt alone confirms',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));r.resolve({status:'confirmed'});await p;
 x.ui.world.pets['1:1'].variant=0;x.ui.event({type:'owner_pets',epoch:3});x.ui.world.inventory.pocket[23].count=9;x.ui.event({type:'inventory_delta',epoch:3});x.ui.event({type:'gold',epoch:3,gold:0});
 assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);
});
test('HTTP confirmed is transport only and causes one read refresh',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];r.resolve(receipt(r.body,'confirmed'));await p;
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 const s=state();s.pet_revive_scroll_operation=receipt(r.body,'confirmed');x.live.generation++;x.ui.sync(s);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
});
test('authoritative terminal latches against delayed HTTP and contradictory SSE',async()=>{
 for(const status of ['confirmed','conflict','unconfirmed'])for(const late of ['error','pending']){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));
  if(late==='error')r.reject(Object.assign(Error('late'),{serverRejected:true}));else r.resolve(receipt(r.body));await p;
  x.event(receipt(r.body,status==='confirmed'?'unconfirmed':'confirmed'));assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.refreshes,0);
 }
});
test('unknown transport refreshes once, retains lock and never resends even if refresh fails',async()=>{
 for(const fail of [false,true]){const x=setup();if(fail)x.live.refresh=()=>Promise.reject(Error('unavailable'));x.choose();const p=x.ui.confirm();x.calls[0].reject(Error('lost'));await p;
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);if(!fail)assert.equal(x.refreshes,1);else assert.match(x.node('status').textContent,/同步未完成/);
 x.choose();await x.ui.confirm();x.live.generation++;x.ui.sync(state());assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1)}
});
test('explicit pre-submit rejection releases only before any authority receipt',async()=>{
 for(const seen of [false,true]){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];if(seen)x.event(receipt(r.body));r.reject(Object.assign(Error('guard'),{serverRejected:true}));await p;assert.equal(x.ui.busy,seen);assert.equal(x.ui.operation?.status,seen?'pending':undefined);assert.equal(x.refreshes,0)}
});
test('same-epoch refresh and phase clear retain request until exact authoritative result',async()=>{
 for(const clear of [false,true]){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];if(clear)x.ui.event({type:'phase',epoch:3,phase:'offline'});x.live.generation++;x.ui.sync(state());x.choose();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);
 r.reject(Object.assign(Error('old stream'),{serverRejected:true}));await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 const s=state();s.pet_revive_scroll_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false)}
});
test('multi-tab snapshot first recovers own missed A terminal then latest B',async()=>{
 for(const status of ['pending','confirmed']){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));const own=receipt(r.body,'confirmed'),other={...own,request_id:'another-tab',status};
 const s=state();s.pet_revive_scroll_operations=[own,other];s.pet_revive_scroll_operation=other;x.live.generation++;x.ui.sync(s);
 assert.equal(x.ui.operation.request_id,'another-tab');assert.equal(x.ui.busy,status==='pending');assert.equal(x.ui.request,null);x.event(own);assert.equal(x.ui.operation.request_id,'another-tab');r.reject(Object.assign(Error('late'),{serverRejected:true}));await p;assert.equal(x.refreshes,0);assert.equal(x.calls.length,1)}
});
test('bad receipt lists never release current request for another tab',async()=>{
 const edits=[r=>[],r=>[{...r[0],status:'pending'},r[1]],r=>[{...r[0],item_count_before:9},r[1]],r=>[{...r[0],epoch:2},r[1]],r=>[r[0],r[0],r[1]],r=>[{...r[0],prior_session:true},r[1]],r=>[{...r[0],status:'rejected'},r[1]],r=>Array(257).fill(r[0])];
 for(const edit of edits){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));const own=receipt(r.body,'confirmed'),other={...own,request_id:'another-tab'};const s=state();s.pet_revive_scroll_operations=edit([own,other]);s.pet_revive_scroll_operation=other;x.ui.sync(s);assert.equal(x.ui.operation.request_id,r.body.request_id);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);r.resolve({});await p}
});
test('old epoch and old stream cannot affect replacement state or issue refresh',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.live.epoch=4;x.live.generation++;const s=state();s.epoch=4;x.ui.sync(s);
 x.ui.event({type:'pet_revive_scroll_operation',epoch:3,operation:receipt(r.body,'confirmed')});r.reject(Error('old'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
 const y=setup();y.live.generation++;y.event({...receipt({epoch:3,request_id:'external',item_slot:23,pocket_slot:1,expected_source:{generation:7},expected_item:{count:10},expected_gold:0}),'status':'confirmed'});assert.equal(y.ui.operation,null);
});
test('receipt metadata and unsupported status cannot spoof current operation',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];
 for(const delta of [{request_id:'other'},{item_slot:2},{pocket_slot:2},{source_generation:8},{epoch:4},{kind:'pet_revive'},{item_count_before:9},{gold_before:1},{status:'rejected'},{status:'success'},{status:['confirmed']},{item_count_before:true},{prior_session:true}]){x.event({...receipt(r.body,'confirmed'),...delta});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('superseded receipt cannot overwrite a newer request',async()=>{
 const x=setup();x.choose();const a=x.ui.confirm(),ra=x.calls[0];x.event(receipt(ra.body,'confirmed'));x.choose();const b=x.ui.confirm(),rb=x.calls[1];x.event(receipt(rb.body));x.event(receipt(ra.body,'confirmed'));assert.equal(x.ui.operation.request_id,rb.body.request_id);
 x.event(receipt(rb.body,'confirmed'));ra.reject(Error('late A'));rb.resolve({});await Promise.all([a,b]);x.event(receipt(ra.body,'unconfirmed'));assert.equal(x.ui.operation.request_id,rb.body.request_id);assert.equal(x.refreshes,0);
});
test('prior-session snapshot is read-only and cannot acknowledge current request',async()=>{
 const body={epoch:2,request_id:'previous',item_slot:23,pocket_slot:1,expected_source:{generation:7},expected_item:{count:10},expected_gold:0};
 for(const status of ['confirmed','conflict','unconfirmed']){const s=state();s.pet_revive_scroll_operation={...receipt(body,status),prior_session:true};const x=setup(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/上次操作记录/);x.choose();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.equal(x.ui.request.request_id,r.body.request_id);x.event({...receipt(r.body,'confirmed'),prior_session:true});assert.equal(x.ui.operation,null);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false)}
 for(const delta of [{epoch:3},{epoch:4},{status:'pending'},{status:'rejected'},{item_count_before:true},{prior_session:false}]){const s=state();s.pet_revive_scroll_operation={...receipt(body,'unconfirmed'),prior_session:true,...delta};assert.equal(setup(s).ui.previousOperation,null)}
 const x=setup();x.choose();x.ui.event({type:'phase',epoch:2,phase:'offline'});assert.notEqual(x.ui.choice,null);const s=state();s.epoch=2;x.ui.sync(s);assert.notEqual(x.ui.choice,null);
});
test('all existing shared locks block; own busy getter never recurses through shared lock',async()=>{
 const locks=[x=>x.w.gameplay.busy=true,x=>x.w.petUI.sending=true,x=>x.w.petReviveUI.localUnknown=true,x=>x.w.starterRewardUI={busy:true},x=>x.ui.world.inventory_operation={status:'unconfirmed'},x=>x.ui.world.shop_operation={status:'conflict'},x=>x.ui.world.skill_operation={status:'pending'},x=>x.ui.world.pet_operation={status:'unconfirmed'},x=>x.live.pending.add(0),x=>x.ui.world.combat.target='2:1',x=>x.ui.world.pickup_pending[0]=true,x=>x.w.npcUI.flow.uncertain=true,x=>x.w.shopUI.flow.pending={},x=>x.w.inventoryTransferUI.uncertain=true];
 for(const lock of locks){const x=setup(state(),true);lock(x);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup(state(),true);const proto=Object.getPrototypeOf(x.w.petReviveUI),getBusy=Object.getOwnPropertyDescriptor(proto,'busy').get;
 Object.defineProperty(x.w.petReviveUI,'busy',{get(){return getBusy.call(this)||x.ui.busy}});
 x.choose();assert.equal(x.node('confirm').disabled,false);const p=x.ui.confirm(),r=x.calls[0];assert.equal(x.ui.busy,true);assert.equal(x.w.petReviveUI.busy,true);assert.equal(x.w.shopUI.locked(),true);assert.equal(x.w.inventoryTransferUI.locked(),true);x.ui.paint();x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('production sibling paint propagation releases scroll controls after late HTTP completion',()=>{
 const x=setup(state(),true),source=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');
 x.w.starterRewardUI={paint(){}};
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/shop-sale-ui.js','utf8'),x.context);
 x.w.shopSaleUI=new x.w.ShopSaleUI(x.ui.v);x.w.shopSaleUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/equipment-ui.js','utf8'),x.context);
 x.w.equipmentUI=new x.w.EquipmentUI(x.ui.v);x.w.equipmentUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/growth-ui.js','utf8'),x.context);
 x.w.growthUI=new x.w.GrowthUI(x.ui.v);x.w.growthUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/skill-allocation-ui.js','utf8'),x.context);
 x.w.skillAllocationUI=new x.w.SkillAllocationUI(x.ui.v);x.w.skillAllocationUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/skill-learning-ui.js','utf8'),x.context);
 x.w.skillLearningUI=new x.w.SkillLearningUI(x.ui.v);x.w.skillLearningUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/quest-action-ui.js','utf8'),x.context);
 x.w.questActionUI=new x.w.QuestActionUI(x.ui.v);x.w.questActionUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/self-evasion-ui.js','utf8'),x.context);
 x.w.selfEvasionUI=new x.w.SelfEvasionUI(x.ui.v);x.w.selfEvasionUI.sync(state());
 x.w.storageUI={paint(){}};x.w.petSynthesisUI={paint(){}};
 // The page paint group calls this production helper defined above the slice.
 const dyeStart=source.indexOf('function paintDyeSource(){'),dyeEnd=source.indexOf("if(el('inventory-use-dye'))",dyeStart);
 assert.ok(dyeStart>=0&&dyeEnd>dyeStart);
 vm.runInContext(source.slice(dyeStart,dyeEnd),x.context);
 const returnStart=source.indexOf('function paintReturnScrollSource(){'),returnEnd=source.indexOf("if(el('inventory-use-return-scroll'))",returnStart);
 assert.ok(returnStart>=0&&returnEnd>returnStart);
 vm.runInContext(source.slice(returnStart,returnEnd),x.context);
 const helperStart=source.indexOf('function paintPetStatSource(){'),helperEnd=source.indexOf("el('inventory-use-pet').onclick",helperStart);
 assert.ok(helperStart>=0&&helperEnd>helperStart);
 vm.runInContext('const el=id=>document.getElementById(id);\n'+source.slice(helperStart,helperEnd),x.context);
 const paintStart=source.indexOf('const actionUIs='),paintEnd=source.indexOf('function loop(time)');
 assert.ok(paintStart>=0&&paintEnd>paintStart);
 vm.runInContext(source.slice(paintStart,paintEnd),x.context);
 for(const [ui,key] of [[x.w.npcUI,'busy'],[x.w.shopUI,'openFlight'],[x.w.petUI,'sending'],[x.w.gameplay,'busy'],[x.w.inventoryTransferUI,'uncertain']]){
  ui[key]=true;x.ui.event({type:'npc_session',epoch:3});assert.equal(x.node('item').disabled,true);
  // The actual HTTP finally path paints only its own module.
  ui[key]=false;ui.paint();assert.equal(x.ui.gate(),'');assert.equal(x.node('item').disabled,false);
 }
 assert.equal(x.calls.length,0);
});
test('normal HTML owns controls inside pets panel and loads module before world integration',()=>{
 const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8');const start=html.indexOf('id="pets-panel"'),end=html.indexOf('id="npc-panel"');
 for(const id of ['panel','item','source','preview','confirm','cancel','status'])assert.ok(html.indexOf(`id="pet-revive-scroll-${id}"`,start)<end);
 assert.ok(html.indexOf('src="pet-revive-scroll-ui.js"')<html.indexOf('src="world-player.js"'));
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} scroll UI groups passed; synthetic state/transport only, no live consumption.`)})().catch(e=>{console.error(e);process.exitCode=1});
