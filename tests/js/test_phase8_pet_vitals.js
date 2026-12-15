'use strict';
// Synthetic snapshots and SSE through the actual adapters. No browser or network.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const window={},context=vm.createContext({window,structuredClone,performance,GAME_CATALOG:{monsters:{}}});
for(const name of ['live-connection','pet-ui','gameplay-ui','battle-hud']){
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+name+'.js','utf8'),context);
}
const actor=(generation=1)=>({slot:3,generation,motion_revision:0,cell:[9,10],target:[9,10],
 position_source:'owner_stationary_report',position_valid:true});
const pet=(hp,mp,max_hp,max_mp)=>({slot:2,storage:0,generation:1,resource:208,level:8,
 stats_current:true,stats:[...Array(10).fill(0),hp,mp,max_hp,max_mp],hp,max_hp,
 projection_revision:0,variant:0});
const snapshot=(epoch,entry,p)=>({ready:true,phase:'online',epoch,entry_generation:entry,mode:'standalone',
 world:{map:'057',player:{entity_id:13,hp:81,max_hp:99},pets_snapshot_complete:true,
  pet_roster_revision:1,pets:{'0:2':p},combat:{target:null},clock:{server_tick:10}},
 latest:[{slot:0,generation:0,target:[9,10]},actor()],metrics:[]});
let serial=0,moves=0;
const live=new window.LiveConnection(state=>{
 game.world=ui.world=state.world;
 Object.assign(ui,{growthStream:live.generation,receiptEpoch:live.epoch,rosterEntry:live.entryGeneration});
},()=>moves++,()=>{},e=>{
 if(!['phase','ready'].includes(e.type))game.event(e);
});
live.post=()=>{throw Error('no action was requested')};
const game=window.gameplay=Object.assign(Object.create(window.GameplayUI.prototype),{
 v:{live},paint(){},petDetail(){},fighting:new Set(),observedActors:new Set(),hits:[],attacks:new Map()
});
const ui=window.petUI=Object.assign(Object.create(window.PetUI.prototype),{v:{live}});
const current=()=>game.world.pets['0:2'];
const status=()=>window.PetUI.vitals(current());
const read=(entry=live.entryGeneration)=>window.BattleHUD.project(game,{epoch:live.epoch,entry_generation:entry,
 actors:[{slot:3,generation:1}]})[1];
const check=(values,text)=>{
 const r=read();
 assert.deepEqual([r.hp,r.mp,r.maxHP,r.maxMP],values);
 assert.match(status(),text);
};
const unknown=()=>check(['?','?','?','?'],/HP \/ MP 待同步/);
const emit=(type,data)=>live.event({type,epoch:live.epoch,id:++serial,...data});
const roster=(p,changes={})=>emit('owner_pets',{opcode:0xbc,revision:live.ownerRevision+1,
 pets:{'0:2':p},actors_added:[],actors_removed:[],pending_cancelled_slots:[],...changes});
(async()=>{
 await live.sync(snapshot(7,10,pet(90,50,100,70)),live.generation);
 const result={...pet(0,0,157,31),storage:1,slot:3,resource:263,level:18};
 game.world.pets['1:3']=result;
 assert.match(window.PetUI.vitals(result),/HP 0\/157 · MP 0\/31 · 无需复活/);
 result.variant=1;
 assert.equal(window.PetUI.vitals(result),'核心待复活');
 delete game.world.pets['1:3'];
 const old=current();
 check([90,50,100,70],/HP 90\/100 · MP 50\/70/);
 assert.equal(read().chosen,true);assert.equal(read(9).chosen,false);
 await emit('phase',{phase:'transitioning',epoch:8});
 assert.equal(window.BattleHUD.project(game).length,0);assert.match(status(),/待同步/);
 await live.sync(snapshot(8,11,pet(41,11,80,45)),live.generation);
 assert.match(window.PetUI.vitals(old),/待同步/);
 check([41,11,80,45],/HP 41\/80 · MP 11\/45/);
 await roster(old,{epoch:7,revision:5});
 check([41,11,80,45],/41\/80/);
 await assert.rejects(roster({...current(),resource:333}),/Invalid owner pet state/);
 check([41,11,80,45],/41\/80/);
 for(const change of [{hp:40},{max_hp:82},{stats_current:false},
  {stats:[...Array(10).fill(0),41,51,80,45]},{stats:[...Array(10).fill(0),41,11,80,true]}]){
  await roster({...pet(41,11,80,45),...change});
  unknown();
 }
 await roster(pet(35,14,75,29));
 check([35,14,75,29],/HP 35\/75 · MP 14\/29/);
 await emit('vitals',{actor_kind:2,index:11,value:500});
 await emit('entity_state',{key:'2:13',status:1});
 assert.equal(current().hp,35);
 assert.equal(current().stats[11],14);
 const orig=live.motion.get(3);
 live.motion.set(3,actor(99));unknown();
 live.motion.set(3,{...orig,position_valid:false,position_source:'owner_projection'});
 check([35,14,75,29],/位置待确认/);
 live.motion.set(3,orig);
 ui.rosterEntry--;unknown();ui.rosterEntry++;
 ui.growthStream--;unknown();ui.growthStream++;
 live.pending.add(3);
 game.selected='4:2';game.generation=1;
 game.world.entities={'4:2':{kind:4,status:0,hp:15,resource:20,entry_generation:6}};
 window.memberSelectionUI={snapshot:()=>({mode:'all',epoch:live.epoch,entry_generation:11,
  actors:[{slot:0},{slot:3,generation:1}]})};
 await assert.rejects(game.attack(),/等待出战宠物的移动确认/);
 assert.ok(live.pending.has(3));assert.equal(live.motion.get(3),orig);
 delete window.memberSelectionUI;
 const revoke={slot:3,generation:1,entry_generation:11,motion_revision:3};
 for(const bad of [{epoch:7},{entry_generation:10},{generation:2},{motion_revision:0},{slot:2}]){
  await emit('pet_position_uncertain',{...revoke,...bad});
  assert.equal(live.motion.get(3),orig);
 }
 await emit('pet_position_uncertain',revoke);
 check([35,14,75,29],/位置待确认/);
 assert.equal(read().state,'位置待确认');
 assert.ok(live.pending.has(3));assert.equal(moves,0);
 const wire={...actor(),position_source:'wire_76',motion_revision:4,position_requires_resync:false};
 for(const stale of [{motion_revision:2},{generation:2},{epoch:7},{position_source:'owner_projection'},{target:[10,11]}]){
  await emit('update',{...wire,...stale});
  assert.equal(read().state,'位置待确认');assert.ok(live.pending.has(3));assert.equal(moves,0);
 }
 await emit('update',{...wire,target:[10,11],position_valid:false});
 assert.match(status(),/位置待确认/);
 await emit('update',{...wire,motion_revision:5});
 assert.equal(read().state,'待命');assert.doesNotMatch(status(),/位置待确认/);
 assert.equal(moves,2);
 await emit('pet_position_uncertain',revoke);
 assert.equal(read().state,'待命');
 await roster({...pet(27,5,60,16),generation:2,resource:333},
  {actors_added:[actor(2)],actors_removed:[{slot:3,generation:1}]});
 await emit('pet_position_uncertain',{...revoke,motion_revision:8});
 check([27,5,60,16],/HP 27\/60 · MP 5\/16/);
 assert.equal(read().state,'待命');assert.equal(read().chosen,false);
 // The owner is stationary. Only the pet attacked. Mount the real HUD
 // against minimal DOM nodes and trace the manual recovery operation.
 const element=()=>({children:[],append(n){this.children.push(n)},setAttribute(){},
  classList:{toggle(k,v){this[k]=v}},style:{getPropertyValue(k){return this[k]},setProperty(k,v){this[k]=v}}});
 const focus=element(),dom={'battle-focus':focus,'battle-hud':element(),'battle-stop':element()};
 context.document={createElement:element,getElementById:id=>dom[id]};
 // The shared party panel paints its own rows without mounting the local HUD.
 const team=element(),{createCard,paintCard,meter}=window.BattleHUD;
 const card=createCard(team);
 assert.equal(team.children[0],card.card);
 paintCard(card,read());
 assert.match(card.name.textContent,/^宠3 /);
 assert.equal(card.hp.textContent,'HP 27 / 60');
 assert.equal(card.mp.style['--fill'],'31.25%');
 assert.equal(card.card.classList.selected,false);
 paintCard(card,{slot:0,name:'队友',level:8,state:'在线',hp:3,maxHP:9,mp:'?',maxMP:'?',chosen:true});
 assert.equal(card.name.textContent,'队友 Lv.8');
 assert.equal(card.state.textContent,'选中 · 在线');
 assert.equal(card.card.classList.danger,true);
 assert.equal(card.mp.textContent,'MP 待同步');
 assert.equal(card.mp.style['--fill'],'0%');
 meter(card.hp,'HP',12,10);assert.equal(card.hp.style['--fill'],'100%');
 paintCard(card,{...read(),hp:'?',maxHP:'?'});
 assert.equal(card.card.classList.danger,false);
 assert.equal(card.hp.style['--fill'],'0%');
 Object.assign(game.v,{sim:{player:{route:[]},pets:[]},quickbarConsumableGate:()=>'',fireballGate:()=>''});
 ui.growthRows=[];
 const calls=[],notes=[];
 Object.assign(game,{dropHintState:()=>null,note:s=>notes.push(s)});
 live.post=async(path,data)=>{calls.push([path,data.epoch]);return {resyncing:true}};
 Object.assign(live.motion.get(0),{cell:[9,10],position_valid:true});
 const hud=window.BattleHUD.mount(game),button=focus.children.find(n=>n.id==='battle-position');
 hud.paint();assert.equal(button.hidden,true);
 live.movementUncertain={epoch:live.epoch};live.movingPost={};
 hud.motionChanged(game.v.sim);assert(button.hidden);
 live.movingPost=null;hud.motionChanged(game.v.sim);
 assert(!button.hidden&&button.disabled);assert.match(button.textContent,/重新登录/);
 assert.match(button.title,/正常退出/);button.onclick();assert.equal(calls.length,0);
 live.movementUncertain=null;hud.motionChanged(game.v.sim);assert(button.hidden);
 await emit('pet_position_uncertain',{...revoke,generation:2});
 hud.paint();assert.equal(button.hidden,false);assert.match(button.textContent,/宠3位置待确认/);
 live.movementUncertain={epoch:live.epoch};
 button.onclick();assert.match(notes.at(-1),/重新登录/);
 hud.motionChanged(game.v.sim);assert(button.disabled);
 live.movementUncertain=null;hud.motionChanged(game.v.sim);assert(!button.disabled);
 assert.equal(calls.length,0);
 for(const dead of [{hp:0},{hp:81,status:1}]){
  Object.assign(game.world.player,dead);
  button.onclick(); // death can arrive between paint and click
  hud.paint();assert.equal(button.hidden,true);assert.equal(calls.length,0);
  assert.match(window.BattleHUD.positionGate(game),/复活点/);
  Object.assign(game.world.player,{hp:81,status:0});hud.paint();
  assert.equal(button.hidden,false);
 }
 game.world.combat.target='4:2';hud.paint();assert.equal(button.hidden,true);
 game.world.combat.target=null;hud.paint();
 live.pending.add(3);button.onclick();assert.match(notes.at(-1),/等待操作确认/);live.pending.clear();
 await emit('update',{...wire,generation:2,motion_revision:4});
 button.onclick();assert.equal(calls.length,0);hud.paint();assert.equal(button.hidden,true);
 await emit('pet_position_uncertain',{...revoke,generation:2,motion_revision:5});
 hud.paint();button.onclick();button.onclick();
 assert.deepEqual(calls,[['/api/resync',8]]);
 assert.equal(button.disabled,true);
 console.log('Active pet vitals and motion lifetime passed, including stale identities and late delivery.');
})().catch(error=>{console.error(error);process.exitCode=1});
