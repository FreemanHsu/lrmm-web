'use strict';
// T207 offline review: real UI and LiveConnection methods; only DOM/transport are doubles.
// This is not Chrome, a gateway observer, or evidence of a real summon.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
class Element {
 constructor(tag='div'){this.tagName=tag;this.children=[];this.dataset={};this.style={};this.classList={toggle(){}};this.value='';this.textContent='';this.disabled=false}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(){}
}
const clone = value => JSON.parse(JSON.stringify(value));
const receipt = (body,status) => ({kind:'pet_summon',request_id:body.request_id,pocket_slot:body.pocket_slot,active_slot:body.active_slot,source_generation:body.expected_source.generation,epoch:body.epoch,status});
const tests=[];
function test(name,run){tests.push({name,run})}
async function setup(){
 const nodes=new Map(),$=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)},requests=[],sources=[];
 const globals={window:{},document:{getElementById:$,createElement:tag=>new Element(tag)},Option:function(text,value){const n=new Element('option');n.textContent=text;n.value=value;return n},Image:class{},GAMEPLAY_ASSETS:{},GAME_CATALOG:{items:{},monsters:{}},structuredClone:clone,performance:{now:()=>1},crypto:{randomUUID:()=>`review-${requests.length}`},clearTimeout(){},setTimeout(){throw Error('Unexpected retry timer')},EventSource:class{constructor(url){this.url=url;sources.push(this)}close(){this.closed=true}},fetch:async(url,options)=>{
  if(!options?.method){assert.equal(url,'/api/state');return {ok:true,json:async()=>clone(nextState)}}
  const request={url,body:JSON.parse(options.body)};requests.push(request);
  return new Promise((resolve,reject)=>{request.resolve=(body,ok=true)=>resolve({ok,json:async()=>body});request.reject=reject});
 }};
 const context=vm.createContext(globals);
 for(const file of ['live-connection.js','gameplay-ui.js','npc-ui.js','shop-ui.js','inventory-transfer-ui.js','pet-ui.js'])vm.runInContext(fs.readFileSync(path.join(__dirname,'../../web',file),'utf8'),context,{filename:file});
 const w=globals.window;
 // Execute the production dispatcher itself; visual actor/effect hooks are inert.
 const playerSource=fs.readFileSync(path.join(__dirname,'../../web/world-player.js'),'utf8');
 const eventStart=playerSource.indexOf('function liveEvent(e){'),eventEnd=playerSource.indexOf('\nlive=new window.LiveConnection',eventStart);
 assert.ok(eventStart>=0&&eventEnd>eventStart,'production liveEvent boundary changed');
 Object.assign(globals,{el:$,liveWorld:null,liveMode:true,characterSelectionPhase:'online',healContext:null,healSnapshotTerminal:null,petHeal:null,counter:null,petHealTarget:null,fireball:null,fireballTarget:null,lowFireball:null,travelGeneration:0,paused:false,accumulator:0,remoteActors:new Map(),ownerPetActors(){},selfHeal:{reset(){},cancelPose(){}},selfEvasion:{reset(){},cancelPose(){}},effects:{active(){}},avatar:{clear(){}}});
 vm.runInContext(playerSource.slice(eventStart,eventEnd),context,{filename:'world-player.js:liveEvent'});
 let nextState={epoch:5,ready:true,phase:'online',last_event_id:0,metrics:[],latest:[{slot:0,cell:[1,1],target:[1,1],generation:0}],world:{map:111,clock:{server_tick:1,received_ms:1,source:'map_entry'},player:{entity_id:9,hp:10,max_hp:10,gold:1000},pets_snapshot_complete:true,skills_snapshot_complete:true,pet_roster_revision:1,pets:{'1:0':{storage:1,slot:0,generation:7,variant:0,equipment_slots:3,hp:4,max_hp:4,level:1,resource:208,origin:{hash:'fixture'},projection_revision:0}},inventory:{pocket:{0:{slot:0,item:3704,count:3,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}},equipment:{}},entities:{'5:1':{key:'5:1',id:1,kind:5,resource:66,cell:[1,1]}},drops:{},pickup_pending:{},combat:{target:null}},shop_capabilities:{66:{open:true,map:111}},npc_capabilities:{66:{open:true}}};
 const live=new w.LiveConnection(async state=>{
  globals.liveWorld=state.world;
  // hydrateLive's actual component sync order.
  w.gameplay.sync(state.world);w.npcUI.sync(state);w.shopUI.sync(state);w.inventoryTransferUI.sync(state);w.petUI.sync(state);
 },()=>{},()=>{},e=>globals.liveEvent(e));
 globals.live=live;
 const view={live,$};
 w.gameplay=new w.GameplayUI(view,{});w.npcUI=new w.NpcUI(view);w.shopUI=new w.ShopUI(view);w.inventoryTransferUI=new w.InventoryTransferUI(view);w.petUI=new w.PetUI(view);
 await live.sync(clone(nextState),live.generation);
 let eventId=0;
 const emit=(type,body={},generation=live.generation)=>live.event({id:++eventId,epoch:live.epoch,type,...body},generation);
 const select=()=>{$('pet-summon-source').value='0';$('pet-summon-target').value='2';w.petUI.select()};
 const snapshot=async(overrides={})=>{nextState={...clone(nextState),...overrides};await live.sync(clone(nextState),live.generation)};
 const refresh=async()=>{live.refresh();await sources.at(-1).onopen()};
 return {w,live,$,requests,sources,emit,select,snapshot,refresh,get state(){return nextState}};
}
test('unsent cancel sends nothing and source full body stays immutable',async()=>{
 const x=await setup();x.select();x.$('pet-summon-cancel').onclick();assert.equal(x.requests.length,0);assert.equal(x.w.petUI.selection,null);
 x.select();const source=clone(x.w.petUI.world.pets['1:0']);const flight=x.w.petUI.submit();assert.deepEqual(x.requests[0].body.expected_source,source);assert.equal(x.requests[0].body.expected_target,null);x.requests[0].resolve(receipt(x.requests[0].body,'pending'));await flight;assert.deepEqual(clone(x.w.petUI.world.pets['1:0']),source);
});
test('real owner_pets reducer clears same-slot generation selection',async()=>{
 const x=await setup();x.select();const pets=clone(x.w.petUI.world.pets);pets['1:0'].generation++;
 await x.emit('owner_pets',{revision:2,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
 assert.equal(x.w.petUI.world.pets['1:0'].generation,8);assert.equal(x.w.petUI.selection,null);assert.equal(x.$('pet-summon-confirm').disabled,true);
});
test('source projection changes clear choice while unrelated pet changes preserve it',async()=>{
 const x=await setup();x.select();const pets=clone(x.w.petUI.world.pets);pets['1:1']={...clone(pets['1:0']),slot:1,generation:8};
 await x.emit('owner_pets',{revision:2,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});assert.notEqual(x.w.petUI.selection,null);
 pets['1:0'].projection_revision++;pets['1:0'].hp--;
 await x.emit('owner_pets',{revision:3,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});assert.equal(x.w.petUI.selection,null);
});
test('SSE terminal outranks late HTTP pending and HTTP error',async()=>{
 for(const result of ['pending','error']){
  const x=await setup();x.select();const flight=x.w.petUI.submit(),request=x.requests[0];
  await x.emit('pet_operation',{operation:receipt(request.body,'confirmed')});
  if(result==='error')request.reject(Error('late network error'));else request.resolve(receipt(request.body,'pending'));
  await flight;assert.equal(x.w.petUI.world.pet_operation.status,'confirmed');assert.equal(x.sources.length,0);assert.equal(x.w.petUI.busy,false);
 }
});
test('old epoch HTTP and old stream SSE cannot affect new world',async()=>{
 const x=await setup();x.select();const oldStream=x.live.generation,flight=x.w.petUI.submit(),request=x.requests[0];
 x.live.close();await x.snapshot({epoch:6});request.resolve(receipt(request.body,'confirmed'));await flight;
 await x.emit('pet_operation',{operation:{...receipt(request.body,'confirmed'),epoch:6}},oldStream);
 assert.equal(x.w.petUI.world.pet_operation,undefined);assert.equal(x.w.petUI.busy,false);
});
test('network error uses read refresh and never re-POSTs automatically',async()=>{
 const x=await setup();x.select();const flight=x.w.petUI.submit();x.requests[0].reject(Error('network'));await flight;
 assert.equal(x.requests.length,1);assert.equal(x.sources.length,1);assert.equal(x.live.ready,false);assert.equal(x.w.petUI.world.pet_operation.status,'unconfirmed');
});
test('6E recovery projection is unconfirmed and non-online disables selection',async()=>{
 const x=await setup();x.select();const flight=x.w.petUI.submit(),request=x.requests[0];
 await x.emit('pet_operation',{operation:receipt(request.body,'unconfirmed')});await x.emit('phase',{phase:'reconnecting'});
 request.resolve(receipt(request.body,'pending'));await flight;
 assert.equal(x.w.petUI.world.pet_operation.status,'unconfirmed');assert.equal(x.w.petUI.selection,null);assert.equal(x.$('pet-summon-confirm').disabled,true);assert.equal(x.requests.length,1);
});
test('pet flight blocks actual sibling buttons before authoritative pending',async()=>{
 const x=await setup();x.w.shopUI.selected={key:'5:1',resource:66};x.w.npcUI.selected='5:1';x.select();
 const flight=x.w.petUI.submit();
 assert.equal(x.w.shopUI.locked(),true);assert.equal(x.w.inventoryTransferUI.locked(),true);assert.equal(x.$('npc-open').disabled,true);assert.equal(x.$('battle-stop').disabled,true);
 x.requests[0].resolve(receipt(x.requests[0].body,'pending'));await flight;
});
test('same epoch refresh without receipt retains unresolved HTTP lock',async()=>{
 const x=await setup();x.select();const flight=x.w.petUI.submit(),request=x.requests[0];
 await x.refresh();const stillBusy=x.w.petUI.busy;
 x.select();const second=x.w.petUI.submit();const count=x.requests.length;
 for(const r of x.requests)r.resolve(receipt(r.body,'pending'));await Promise.all([flight,second]);
 assert.equal(stillBusy,true,'read refresh must not cancel an unresolved POST');assert.equal(count,1,'must not submit another summon while old HTTP unresolved');
});
test('shop open HTTP blocks summon before its SSE arrives',async()=>{
 const x=await setup();x.select();x.w.shopUI.selected={key:'5:1',resource:66};const shop=x.w.shopUI.open();
 assert.equal(x.requests[0].url,'/api/shop/open');const reason=x.w.petUI.gate();
 x.requests[0].resolve({status:'pending'});await shop;assert.notEqual(reason,'','actual openFlight/intent must block summon');
});
test('shop pending SSE blocks summon after HTTP completes',async()=>{
 const x=await setup();x.select();
 await x.emit('shop_session',{state:{pending:{request_id:'catalog',npc:1,resource:66}},status:'pending'});
 assert.notEqual(x.w.petUI.gate(),'','actual flow.pending must block summon');
});
test('shop pending SSE repaints the summon confirm button immediately',async()=>{
 const x=await setup();x.select();assert.equal(x.$('pet-summon-confirm').disabled,false);
 await x.emit('shop_session',{state:{pending:{request_id:'catalog',npc:1,resource:66}},status:'pending'});
 assert.equal(x.$('pet-summon-confirm').disabled,true,'world-player dispatch paints PetUI before updating ShopUI flow');
});
test('gameplay HTTP blocks summon before its server event arrives',async()=>{
 const x=await setup();x.select();const gameplay=x.w.gameplay.run(()=>x.w.gameplay.post('/api/stop',{}));
 assert.equal(x.requests[0].url,'/api/stop');const reason=x.w.petUI.gate();x.requests[0].resolve({status:'pending'});await gameplay;
 assert.notEqual(reason,'','actual gameplay busy must block summon');
});
test('NPC open HTTP blocks summon before its SSE arrives',async()=>{
 const x=await setup();x.select();x.w.npcUI.selected='5:1';const npc=x.w.npcUI.run(()=>x.w.npcUI.open());
 assert.equal(x.requests[0].url,'/api/npc/open');const reason=x.w.petUI.gate();x.requests[0].resolve({status:'pending'});await npc;
 assert.notEqual(reason,'','actual npcUI.busy must block summon');
});
test('quantity-transfer HTTP blocks summon before its SSE arrives',async()=>{
 const x=await setup();x.select();const transfer=x.w.inventoryTransferUI;
 transfer.selectSource('0');transfer.selectTarget('1');transfer.setQuantity('1');const flight=transfer.confirm();
 assert.equal(x.requests[0].url,'/api/inventory/transfer');const reason=x.w.petUI.gate();
 // No gateway observer is simulated: close transport using the real pending receipt.
 x.requests[0].resolve(clone(transfer.operation));await flight;
 assert.notEqual(reason,'','actual transfer flight/operation must block summon');
});
module.exports={setup,receipt,clone};
if(require.main===module)(async()=>{let failures=0;for(const {name,run} of tests){try{await run();console.log(`PASS ${name}`)}catch(error){failures++;console.error(`FAIL ${name}: ${error.message}`)}}console.log(`T207: ${tests.length-failures}/${tests.length} passed`);if(failures)process.exitCode=1})().catch(error=>{console.error(error);process.exitCode=1});
