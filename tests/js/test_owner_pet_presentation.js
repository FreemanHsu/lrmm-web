'use strict';
// Production handlers + real Navigation, synthetic authority, no browser/server.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const context={window:{},petHeal:null,petHealTarget:null,performance:{now:()=>1000},structuredClone,document:{getElementById:()=>({checked:true})}};
vm.createContext(context);
for(const file of ['navigation.js','gameplay-ui.js'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),context);
const source=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');
vm.runInContext(source.slice(source.indexOf('function liveUpdate(u){'),source.indexOf('function upsertRemote(')),context);
const N=context.window.WorldNavigation||context.WorldNavigation;
assert.ok(N);
const nav={findNative:(from,to)=>({status:'ok',path:[from,to]}),flags:new Uint8Array(65536),id:p=>p.x*256+p.y,edge:()=>true};
const sim=new N.Simulation(nav,{x:10,y:10},{x:10,y:10},{petCount:0});
sim.player.serverSlot=0;sim.player.generation=0;sim.player.motionRevision=0;sim.player.pos={x:451,y:209};
const row=(slot,generation)=>({storage:0,slot:slot-1,generation,hp:100,resource:419});
const motion=(slot,generation)=>({slot,generation,motion_revision:0,cell:[10,10],target:[10,10],budget:5,deadline:null,position_source:'owner_projection'});
const live={ready:true,epoch:4,generation:1},world={player:{entity_id:22},pets:{},pet_roster_revision:0,entities:{'4:27':{kind:4,id:27,resource:1,entry_generation:1,status:0,hp:100}}};
const ui=Object.create(context.window.GameplayUI.prototype);Object.assign(ui,{v:{live,sim},world,selectedPet:null,fighting:new Set(),attacks:new Map(),hits:[],generation:0,selected:'4:27',paint(){},petDetail(){},note(){}});
Object.assign(context,{N,nav,sim,live,liveMode:true,liveWorld:world,selfHeal:{cancelPose(){}},el:()=>({})});
function receive(event){context.ownerPetActors(event);ui.event(event)}
const event=(revision,pets,actors_added=[],actors_removed=[],pending_cancelled_slots=[])=>({type:'owner_pets',epoch:4,revision,pets,actors_added,actors_removed,pending_cancelled_slots});
receive(event(1,{'0:2':row(3,7)},[motion(3,7)]));
assert.equal(sim.pets.length,1);let old=sim.pets[0];assert.equal(old.serverSlot,3);assert.equal(old.generation,7);assert.deepEqual(JSON.parse(JSON.stringify(old.pos)),sim.player.pos);assert.notEqual(old.pos,sim.player.pos);assert.equal(old.deadline,null);
old.route=[{x:11,y:10}];old.segment={x:11,y:10};old.carry=3;
ui.selectedPet='0:2';ui.fighting.add(2);ui.attacks.set('2:22',1000);ui.hits=[{source:'2:22',target:'4:27'},{source:'3:22',target:'4:27'}];
receive(event(2,{'0:2':{...row(3,7),hp:90}}));
assert.equal(sim.pets[0],old);assert.equal(old.carry,3);assert.equal(old.route.length,1);assert.equal(ui.selectedPet,'0:2');
ui.attacks.set('4:27',{time:1000,target:'2:22'});
receive(event(3,{'0:0':row(1,8)},[motion(1,8)],[{slot:3,generation:7}]));
assert.equal(sim.pets.length,1);assert.equal(sim.pet.serverSlot,1);assert.notEqual(sim.pet,old);assert.equal(ui.selectedPet,null);assert.equal(ui.fighting.size,0);assert.equal(ui.attacks.size,0);assert.equal(ui.hits.length,1);
receive(event(3,{},[],[{slot:1,generation:8}]));assert.equal(sim.pet.serverSlot,1,'stale revision ignored');
receive({...event(4,{},[],[{slot:1,generation:8}]),epoch:3});assert.equal(sim.pet.serverSlot,1,'old epoch ignored');
receive(event(4,{'0:0':row(1,9)},[motion(1,9)],[{slot:1,generation:8}]));
const actor=sim.pet,before=JSON.stringify(actor);
for(const u of [motion(3,7),{...motion(1,8),motion_revision:4},{...motion(1,9),motion_revision:0}])context.liveUpdate(u);
assert.equal(JSON.stringify(actor),before,'unknown/old/same revision cannot update another actor');
context.liveUpdate({...motion(1,9),motion_revision:1,target:[12,10],delay_ms:0});assert.equal(actor.motionRevision,1);assert.equal(actor.target.x,12);
(async()=>{
 // Capture each pet before the first await: a reused slot cannot join an old attack.
 let calls=[];ui.post=async(path,data)=>{calls.push(data);if(calls.length===1)world.pets['0:0']={...row(1,10)}};
 await assert.rejects(ui.attack(),/出战宠物已变化/);assert.equal(calls.length,1);
 calls=[];ui.post=async(path,data)=>{calls.push(data);if(calls.length===1)live.epoch++};
 await assert.rejects(ui.attack(),/会话或目标/);assert.equal(calls.length,1);live.epoch=4;
 calls=[];ui.post=async(path,data)=>{calls.push(data)};
 await ui.attack();assert.deepEqual(calls.map(c=>[c.actor,c.generation]),[[3,undefined],[0,10]]);
 console.log('owner pet presentation: dynamic sparse actors, preserved motion, cleanup, stale updates and awaited attacks passed');
})().catch(error=>{console.error(error);process.exitCode=1});
