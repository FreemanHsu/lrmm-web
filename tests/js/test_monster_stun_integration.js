'use strict';
// Production constructors, gates, dispatcher, keyboard and quickbar; DOM/transport
// are synthetic. No browser, server, account, or original assets are exercised.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const read=file=>fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),source=read('world-player.js'),html=read('index.html'),copy=x=>JSON.parse(JSON.stringify(x));
class Element {
 constructor(tag='div'){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.style={};this.classList={toggle(){}};this.value='';this.textContent='';this.disabled=false;this.hidden=false;this.listeners={}}
 append(...nodes){this.children.push(...nodes)} appendChild(n){this.append(n)} insertBefore(n){this.append(n)} replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this[k]=v} addEventListener(k,fn){this.listeners[k]=fn} removeEventListener(){} querySelector(){return null} querySelectorAll(selector){return selector==='[data-slot]'?this.children.filter(n=>n.dataset?.slot!==undefined):[]} closest(){return null}
 set innerHTML(_){throw Error('Unsafe HTML')}
}
const monster=(id=17)=>({kind:4,id,key:'4:'+id,resource:208,entry_generation:7,name:'测试怪物',hp:40,max_hp:120,status:0,motion_revision:0,cell:[101,100],target:[101,100],received_ms:1234.5678});
const state=()=>({epoch:3,last_event_id:5,monster_stun_capability:{skill:4,level:6,target:'monster',mp_cost:90,max_distance:8,cooldown_ms:6500,duration_ms:5500},fireball_capability:{skill:8,level:5,target:'monster',mp_cost:65,max_distance:8,cooldown_ms:3500},world:{map:'057',player:{entity_id:22,name:'TEST',type:0,level:200,hp:50,max_hp:60,status:0,stats:[1,2,3,4,5,6,7,8,9,10,50,140,60,200]},skills_snapshot_complete:true,skills:[{skill:4,level:6},{skill:6,level:5},{skill:8,level:5}],entities:{'4:17':monster(),'4:18':monster(18)},combat:{target:null},pets:{},pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}},drops:{},pickup_pending:{},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'monster_stun',epoch:body.epoch,request_id:body.request_id,skill:4,level:6,target:copy(body.target),expected:{mp:body.expected.mp,cost:90},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:false,...(status==='confirmed'?{raw_result:1}:{})});
function setup(){
 const nodes=new Map(),calls=[],listeners={},windowEvents={},stored=new Map();let eventId=5,uuid=0,refreshes=0;
 const document={getElementById:id=>{if(!nodes.has(id)){const n=new Element;n.id=id;n.ownerDocument=document;nodes.set(id,n)}return nodes.get(id)},createElement:tag=>{const n=new Element(tag);n.ownerDocument=document;return n},addEventListener:(k,f)=>(listeners[k]??=[]).push(f),removeEventListener(){},querySelectorAll:()=>[]};
 const $=document.getElementById;
 // The production constructor now composes the scoped handoff component.
 const handoff=$('quest-handoff');
 for(const name of ['candidate','select','preview','confirm','cancel','status','details']){
  const node=document.createElement(name==='select'?'select':'div');node.dataset.role='quest-handoff-'+name;handoff.appendChild(node);
 }
 handoff.querySelector=selector=>handoff.children.find(n=>selector===`[data-role="${n.dataset.role}"]`)||null;
 const w={addEventListener:(k,f)=>windowEvents[k]=f,localStorage:{getItem:k=>stored.get(k)??null,setItem:(k,v)=>stored.set(k,v)},GAME_CATALOG:{items:{},monsters:{}}};
 const globals={window:w,document,location:{origin:'http://127.0.0.1:18800'},structuredClone,TextEncoder,performance:{now:()=>1},crypto:{randomUUID:()=>`t740-${++uuid}`},Image:class{},Option:function(text,value){const n=new Element('option');n.textContent=text;n.value=value;return n},GAMEPLAY_ASSETS:{},GAME_CATALOG:w.GAME_CATALOG,fetch:async(path,options)=>new Promise((resolve,reject)=>calls.push({path,body:JSON.parse(options.body),resolve:data=>resolve({ok:true,json:async()=>data}),reject})),clearTimeout(){},setTimeout(){throw Error('Unexpected timer')}};
 const context=vm.createContext(globals),run=s=>vm.runInContext(s,context);
 for(const f of ['live-connection','skill-ui','gameplay-ui','npc-ui','shop-ui','storage-ui','shop-sale-ui','equipment-ui','inventory-transfer-ui','pet-ui','pet-revive-ui','pet-revive-scroll-ui','pet-synthesis-ui','starter-reward-ui','quest-action-ui','quest-handoff-ui','npc300-guidance-ui','growth-ui','skill-allocation-ui','skill-learning-ui','self-evasion-ui','pet-heal-ui','owner-pet-positive-ui','fireball-ui','monster-stun-ui','quickbar-ui','quickbar-integration'])run(read(f+'.js'));
 const live=new w.LiveConnection(()=>{},()=>{},()=>{},e=>globals.liveEvent(e));Object.assign(live,{ready:true,epoch:3,generation:1,lastId:5});live.motion.set(0,{slot:0,generation:0,cell:[100,100],target:[100,100],position_valid:true});live.refresh=async()=>{refreshes++};
 const s=state(),view={live,$,get liveWorld(){return globals.liveWorld}};w.worldPreview=view;
 Object.assign(globals,{live,liveWorld:s.world,el:$,liveMode:true,characterSelectionPhase:'online',healContext:null,healSnapshotTerminal:null,petHeal:null,counter:null,petHealTarget:null,fireball:null,lowFireball:null,fireballTarget:null,travelGeneration:0,paused:false,accumulator:0,remoteActors:new Map(),ownerPetActors(){},selfHeal:{reset(){},cancelPose(){}},selfEvasion:{reset(){},cancelPose(){}},effects:{active(){}},avatar:{clear(){}},sim:{player:{},pets:[]},nav:{},N:{Simulation:class{constructor(){this.player={route:[]}}plan(){}move(){}}}});
 for(const [name,klass] of [['gameplay','GameplayUI'],['npcUI','NpcUI'],['shopUI','ShopUI'],['storageUI','StorageUI'],['shopSaleUI','ShopSaleUI'],['equipmentUI','EquipmentUI'],['inventoryTransferUI','InventoryTransferUI'],['petUI','PetUI'],['petReviveUI','PetReviveUI'],['petReviveScrollUI','PetReviveScrollUI'],['petSynthesisUI','PetSynthesisUI'],['starterRewardUI','StarterRewardUI']])w[name]=new w[klass](view,{});
 run(source.slice(source.indexOf('function validOwnerMotionProof(p){'),source.indexOf('function moveSegmentMessage(plan)')));
 run(source.slice(source.indexOf('const allocationSharedGate='),source.indexOf('function loop(time)')));
 run(source.slice(source.indexOf('function upsertRemote(e){'),source.indexOf('\nlive=new window.LiveConnection')));
 run(source.match(/live\.beforePost=\(path\)=>\{[\s\S]*?\n\};/)[0]);
 run(source.match(/window\.addEventListener\('pagehide',[^\n]+/)[0]);
 const sync=next=>{globals.liveWorld=next.world;w.gameplay.sync(next.world);for(const key of ['npcUI','shopUI','storageUI','shopSaleUI','equipmentUI','inventoryTransferUI','petUI','petReviveUI','petReviveScrollUI','petSynthesisUI','starterRewardUI','questActionUI','growthUI','skillAllocationUI','skillLearningUI','selfEvasionUI','petHealUI','ownerPetPositiveUI','fireballUI','monsterStunUI','ownerWeakenUI','ownerBindUI'])w[key].sync(next,live.generation);w.gameplay.paint()};
 sync(s);
 const choose=(id='4:17')=>$('monster-list').onchange({target:{value:id}}),emit=(type,patch={},generation=live.generation)=>live.event({id:++eventId,epoch:live.epoch,type,...patch},generation);
 choose();
 return {w,live,view,s,$,calls,choose,emit,sync,run,context,globals,windowEvents,listeners,get refreshes(){return refreshes}};
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('normal constructors reference real HTML; I panel and F1 select/cancel send zero POST',()=>{
 const x=setup(),ui=x.w.monsterStunUI;
 for(const id of ['target','state','select','confirm','cancel','preview','status'])assert.equal((html.match(new RegExp(`id="monster-stun-${id}"`,'g'))||[]).length,1);
 assert.ok(html.indexOf('src="monster-stun-ui.js"')<html.indexOf('src="world-player.js"'));
 x.$('skills-panel').hidden=true;
 for(const fn of x.listeners.keydown)fn({key:'i',target:new Element('body'),preventDefault(){}});
 assert.equal(x.$('skills-panel').hidden,false);x.$('monster-stun-select').onclick();assert.ok(ui.preview);x.$('monster-stun-cancel').onclick();assert.equal(ui.preview,null);
 const q=x.w.quickbarIntegration.ui;assert.equal(q.bind(0,{kind:'skill',id:4,caster:0}),true);
 for(const fn of x.listeners.keydown)fn({key:'F1',target:new Element('body'),preventDefault(){}});
 assert.ok(ui.preview);assert.equal(x.$('monster-stun-confirm').disabled,false);
 x.w.gameplay.skillPanel.open(false);assert.equal(ui.preview,null);assert.equal(x.calls.length,0);
 x.s.world.skills[0].level=5;x.w.gameplay.paint();assert.equal(q.activate(0),false);assert.equal(q.bindings[0].id,4);
});
test('list/map use the same target; changing target cancels preview',()=>{
 const x=setup(),ui=x.w.monsterStunUI;assert.equal(ui.select(),true);x.choose('4:18');assert.equal(ui.preview,null);assert.equal(ui.selected().key,'4:18');
 // Production map picker consumes the normal monster sprite hit region.
 x.w.gameplay.hits=[];x.w.gameplay.pos=key=>key==='4:17'?{x:20,y:20}:null;x.view.camera={x:0,y:0};
 assert.equal(x.w.gameplay.pickAt(20,20),true);assert.equal(ui.selected().key,'4:17');assert.equal(ui.select(),true);assert.equal(x.calls.length,0);
});
test('preview and flight lock old skills, NPC, items, pets, economic and movement paths without recursion',async()=>{
 const x=setup(),ui=x.w.monsterStunUI;assert.equal(ui.select(),true);
 for(const phase of ['preview','flight']){
  if(phase==='flight'){x.pending=ui.confirm();assert.equal(x.calls.length,1)}
  for(const gate of ['storageGate','growthGate','skillAllocationGate','selfEvasionGate','skillLearningGate','questActionGate','petHealGate','fireballGate'])assert.notEqual(x.view[gate](),'',gate);
  assert.equal(x.$('skill-self-select').disabled,true);assert.equal(x.$('fireball-select').disabled,true);assert.equal(x.$('pet-heal-select').disabled,true);assert.equal(x.$('battle-attack').disabled,true);assert.equal(x.$('npc-open').disabled,true);
  for(const key of ['shopSaleUI','equipmentUI','petReviveUI','petReviveScrollUI','petSynthesisUI','starterRewardUI'])assert.equal(x.w[key].externalBusy(),true,key);
  assert.equal(x.w.shopUI.locked(),true);assert.equal(x.w.inventoryTransferUI.locked(),true);assert.notEqual(x.w.petUI.gate(),'');
  for(const path of ['/api/skill/self-heal','/api/skill/heal-pet','/api/skill/fireball','/api/skill/self-effect','/api/attack','/api/move','/api/move-actor','/api/inventory/use-stat','/api/npc/open','/api/pets/synthesis/execute'])await assert.rejects(x.live.post(path,{}),e=>e.serverRejected===true,path);
  await x.w.gameplay.selfHeal();assert.equal(x.w.gameplay.skillPanel.selectSelf(),false);
  for(const path of ['/api/logout','/api/resync','/api/fault','/api/chat/whisper','/api/skill/monster-stun'])assert.doesNotThrow(()=>x.live.beforePost(path));
  x.run(source.slice(source.indexOf('function command('),source.indexOf('\ncanvas.',source.indexOf('function command('))).split('\nfunction ')[0]);
  assert.equal(x.globals.command({x:101,y:100}).status,'pending');
 }
 const r=x.calls[0];await x.emit('skill_operation',{operation:receipt(r.body)});r.resolve({status:'pending'});await x.pending;assert.equal(ui.busy,true);assert.equal(x.calls.length,1);
 await x.emit('skill_operation',{operation:receipt(r.body,'confirmed')});assert.equal(ui.busy,false);assert.equal(x.$('skill-self-select').disabled,false);
});
test('all sibling local locks block new stun selection; target owners exempt only their own endpoint',()=>{
 const x=setup();
 for(const [key,field] of [['gameplay','busy'],['npcUI','busy'],['shopUI','openFlight'],['storageUI','flight'],['shopSaleUI','unknown'],['equipmentUI','unknown'],['inventoryTransferUI','uncertain'],['petUI','sending'],['petReviveUI','flight'],['petReviveScrollUI','flight'],['petSynthesisUI','flight'],['starterRewardUI','flight'],['questActionUI','flight'],['growthUI','flight'],['skillAllocationUI','flight'],['skillLearningUI','flight'],['selfEvasionUI','flight'],['petHealUI','flight'],['ownerPetPositiveUI','flight'],['fireballUI','flight']]){
  x.w[key][field]=true;assert.equal(x.w.monsterStunUI.select(),false,key);x.w[key][field]=false;
 }
 for(const [key,path] of [['petHealUI','/api/skill/heal-pet'],['ownerPetPositiveUI','/api/skill/owner-pet-positive'],['fireballUI','/api/skill/fireball']]){x.w[key].flight=true;assert.throws(()=>x.live.beforePost('/api/skill/monster-stun'));assert.doesNotThrow(()=>x.live.beforePost(path));x.w[key].flight=false}
 assert.equal(x.w.monsterStunUI.select(),true);assert.equal(x.calls.length,0);
});
test('complete entity is projected before component event; observation-only updates preserve actor movement',async()=>{
 const x=setup(),ui=x.w.monsterStunUI,m=x.s.world.entities['4:17'],actor={player:{route:['still moving']}};x.globals.remoteActors.set(m.key,actor);
 const observation={epoch:3,target:{key:m.key,resource:m.resource,entry_generation:m.entry_generation},complete:false,active_skills:[4],ended_skills:[],sequence:8};
 const event=ui.event.bind(ui);let seen;
 ui.event=(e,g)=>{if(e.type==='entity')seen=ui.selected()?.skill_observations;event(e,g)};
 await x.emit('entity',{entity:{...copy(m),skill_observations:observation}});
 assert.deepEqual(copy(seen),observation);assert.match(x.$('monster-stun-state').textContent,/已观察昏迷活动/);assert.equal(ui.select(),false);assert.equal(x.globals.remoteActors.get(m.key),actor);assert.deepEqual(actor.player.route,['still moving']);
 const ended={...observation,active_skills:[],ended_skills:[4],sequence:9};await x.emit('entity',{entity:{...copy(m),skill_observations:ended}});assert.match(x.$('monster-stun-state').textContent,/已观察昏迷结束/);assert.equal(ui.select(),true);
 const samePlayer=actor.player;await x.emit('entity',{entity:{...copy(m),cell:[102,100],target:[102,100],direction:5,skill_observations:ended}});assert.equal(x.globals.remoteActors.get(m.key).player,samePlayer);assert.equal(samePlayer.direction,5);assert.deepEqual(copy(samePlayer.route),[]);
 const before=copy(x.s.world.entities[m.key]);await x.emit('entity',{epoch:2,entity:{...copy(m),entry_generation:99}});await x.emit('entity',{entity:{...copy(m),entry_generation:99}},0);assert.deepEqual(copy(x.s.world.entities[m.key]),before);
 await x.emit('entity',{entity:{...copy(m),entry_generation:8}});assert.equal(ui.selected(),null);assert.equal(ui.preview,null);assert.match(x.$('monster-stun-state').textContent,/未知/);assert.notEqual(x.globals.remoteActors.get(m.key),actor);
 await x.emit('entity_removed',{key:m.key});assert.equal(ui.selected(),null);assert.equal(x.globals.remoteActors.has(m.key),false);
});
test('new entry, phase, pagehide and late HTTP cannot restore old preview or apply receipts',async()=>{
 const x=setup(),ui=x.w.monsterStunUI;ui.select();const p=ui.confirm(),r=x.calls[0];
 x.live.epoch=4;x.live.generation=2;const next=state();next.epoch=4;x.sync(next);x.choose();
 r.resolve({status:'confirmed'});await p;assert.equal(ui.operation,null);assert.equal(ui.busy,false);assert.equal(x.calls.length,1);
 await x.emit('skill_operation',{epoch:3,operation:receipt(r.body,'confirmed')});assert.equal(ui.operation,null);
 assert.equal(ui.select(),true);x.windowEvents.pagehide();assert.equal(ui.preview,null);assert.equal(ui.world,null);
 x.sync(next);x.choose();assert.equal(ui.select(),true);await x.emit('phase',{phase:'offline'});assert.equal(ui.preview,null);assert.equal(ui.world,null);assert.equal(x.calls.length,1);
});
module.exports={setup,state,receipt,Element,source,html,copy};
if(require.main===module)(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} production monster-stun integration groups passed (synthetic DOM/transport only).`)})().catch(e=>{console.error(e);process.exitCode=1});
