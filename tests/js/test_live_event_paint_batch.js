'use strict';
// Production dispatcher, paint group, Gameplay/NPC/Equipment handlers and
// Equipment intent codec. Existing synthetic Equipment fixture reused read-only.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const R=path.resolve(__dirname,'../..'),read=p=>fs.readFileSync(path.join(R,p),'utf8');
const source=read('web/world-player.js');
const fixture=read('tests/js/test_equipment_ui.js');
const defs=fixture.slice(fixture.indexOf('const copy=x=>'),fixture.indexOf('const tests=[];'));
const fixtureContext={fs,vm,assert,performance,clearTimeout,__dirname:path.join(R,'tests/js')};
vm.createContext(fixtureContext);vm.runInContext(defs+'\nglobalThis.fixture={setup,state,receipt};',fixtureContext);
const action=source.slice(source.indexOf('const actionUIs='),source.indexOf('function loop(time)'));
const dispatch=source.slice(source.indexOf('function liveEvent(e){'),source.indexOf('\nlive=new window.LiveConnection'));
function setup(siblings=false){
 const x=fixtureContext.fixture.setup(undefined,siblings),w=x.w,c=x.context,painted={};
 const names=[...new Set([...action.matchAll(/window\.([A-Za-z]+UI|gameplay)/g)].map(m=>m[1]))];
 const equipPaint=x.ui.paint.bind(x.ui);
 for(const name of names)if(!w[name])w[name]={paint(){painted[name]=(painted[name]||0)+1;this.sawEquipmentLock=x.ui.busy},event(){}};
 for(const name of ['chatUI','npc300GuidanceUI'])w[name]={paint(){},event(){}};
 w.inventoryDragUI={paints:0,paint(){this.paints++},event(e){this.lastId=e.id;this.paint()}};
 w.quickbarIntegration={paint(){}};
 x.ui.paint=()=>{painted.equipmentUI=(painted.equipmentUI||0)+1;equipPaint()};
 if(!siblings)for(const p of ['web/gameplay-ui.js','web/npc-ui.js'])vm.runInContext(read(p),c,{filename:p});
 Object.assign(w.gameplay,{world:x.ui.world,v:{live:x.live},hits:[],attacks:new Map(),log:[],fighting:new Set(),event:w.GameplayUI.prototype.event});
 w.npcUI.event=w.NpcUI.prototype.event;
 Object.assign(c,{live:x.live,liveWorld:x.ui.world,fireballTarget:null,petHealTarget:null,
   upsertRemote:e=>{x.ui.world.entities[e.key]=e},el:id=>c.document.getElementById(id),
   paintPetStatSource(){},paintDyeSource(){},paintReturnScrollSource(){}});
 vm.runInContext(source.slice(source.indexOf('function validOwnerMotionProof('),source.indexOf('let ownerEnvelopeCache=')),c);
 vm.runInContext(dispatch,c);vm.runInContext(action,c);
 let id=0;
 const emit=(type='entity',body={})=>c.liveEvent({id:++id,epoch:3,type,...(type==='entity'?{entity:{kind:4,id:1,key:'4:1',resource:197,cell:[1,1],hp:50,max_hp:50}}:{}),...body});
 return {...x,c,w,painted,emit};
}
function frames(x){
 const queue=[];
 x.w.requestAnimationFrame=draw=>{queue.push(draw);assert.equal(queue.length,1)};
 return ()=>{for(const draw of queue.splice(0))draw()};
}
const proof=revision=>({epoch:3,entry_generation:1,generation:1,kind:'move',confirmed:true,target:[12,12],motion_revision:revision});
// Optional trace-shaped stress case. No game data or transport. One simulated
// frame per four-member group. Timing is diagnostic, assertions are on work.
async function stress(shared){
 const x=setup(true),{live,w,c}=x,draw=shared?frames(x):()=>{};
 const actors=[0,1,2,3].map(slot=>({serverSlot:slot,generation:slot,motionRevision:0}));
 const pets=Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{slot,storage:0,generation:slot+1}]));
 let applied=0,dispatched=0,id=0;
 Object.assign(c,{structuredClone,liveMode:true,sim:{player:actors[0],pets:actors.slice(1),applyUpdate(){applied++}},
  cancelSkillPose(){},remoteActors:new Map()});
 vm.runInContext(source.slice(source.indexOf('function liveUpdate('),source.indexOf('function upsertRemote(')),c);
 w.GAME_CATALOG.monsters={};
 Object.assign(live,{ownerRevision:0,ownerPets:pets,targets:new Map(),onUpdate:c.liveUpdate,
  onEvent(e){dispatched++;c.liveEvent(e)}});
 for(const a of actors)live.motion.set(a.serverSlot,{generation:a.generation,motion_revision:0});
 const send=(type,body)=>live.event({id:++id,epoch:3,type,...body});
 const start=performance.now();
 for(let t=1;t<=3887;t++){
  for(let slot=0;slot<4&&applied<15546;slot++){
   const u={slot,generation:slot,motion_revision:t,cell:[11,11],target:[12,12],budget:5};
   await send('wire_update',u);await send('update',u);
  }
  if(t<=3875)await send('owner_motion_eligibility',{state:proof(t)});
  if(t%8===0&&t<=3680)await send('entity',{entity:{kind:4,key:'4:1',resource:197,entry_generation:1}});
  if(t%64===0&&t<=3648)await send('entity_removed',{key:'4:2'});
  if(t%600===0)await send('owner_pets',{revision:t/600,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
  if(t<=4)await send('attack_requested',{actor:t-1,target:'4:1'});
  if(t%1800===0)await send('quest_handoff',{});
  draw();
 }
 const ms=Math.round(performance.now()-start);
 assert.equal(id,35496);assert.equal(live.lastId,id);assert.equal(dispatched,19950);assert.equal(applied,15546);
 assert.deepEqual(actors.map(a=>a.motionRevision),[3887,3887,3886,3886]);
 assert.equal(x.ui.world.pet_roster_revision,6);assert.equal(x.ui.world.owner_motion_eligibility.motion_revision,3875);
 assert.equal(x.calls.length,0);
 return {shared,ms,id,applied,dispatched,groups:x.painted.storageUI,equipment:x.painted.equipmentUI};
}
const passes=[];
function test(name,fn){return Promise.resolve().then(fn).then(()=>passes.push(name))}
(async()=>{
 await test('motion reducers run in order, revoke bad proof immediately, share one frame with no previews',()=>{
  const x=setup(true),draw=frames(x),seen=[];
  x.ui.bagPreview={disabled:true}; // The mounted button is not a pending preview.
  x.w.storageUI.event=e=>{seen.push(e.id);x.w.storageUI.paint()};
  x.emit('update');x.emit('owner_motion_eligibility',{state:proof(1)});
  assert.equal(x.ui.world.owner_motion_eligibility.motion_revision,1);
  x.emit('owner_motion_eligibility',{state:{}});assert.equal(x.ui.world.owner_motion_eligibility,null);
  x.emit('update');assert.deepEqual(seen,[1,2,3,4]);assert.equal(x.painted.storageUI,undefined);
  draw();assert.equal(x.painted.storageUI,1);assert.equal(x.painted.equipmentUI,1);assert.equal(x.calls.length,0);
 });
 await test('current attack keeps the lock and every movement, but draws once until a receipt',()=>{
  const x=setup(),draw=frames(x),g=x.w.gameplay;
  g.busy=true;g.selected='4:1';g.attackFlight={world:g.world,epoch:3,stream:x.live.generation,target:g.selected};
  for(let i=1;i<=200;i++)x.emit('owner_motion_eligibility',{state:proof(i)});
  assert.equal(g.world.owner_motion_eligibility.motion_revision,200);
  assert.equal(x.painted.storageUI,undefined);assert(g.busy);
  draw();assert.equal(x.painted.storageUI,1);
  x.emit('update');x.emit('entity');assert.equal(x.painted.storageUI,2);
  draw();assert.equal(x.painted.storageUI,2);
  g.attackUncertain={};x.emit('update');assert.equal(x.painted.storageUI,3);
  g.attackUncertain=null;g.attackFlight.cancelled=true;x.emit('update');assert.equal(x.painted.storageUI,4);
  g.attackFlight.cancelled=false;g.attackFlight.epoch=2;x.emit('update');assert.equal(x.painted.storageUI,5);
  g.attackFlight.epoch=3;x.w.shopUI.choice={};x.emit('update');assert.equal(x.painted.storageUI,6);
  assert.equal(x.calls.length,0);
 });
 await test('motion during hidden preview, unknown lock and user input stays synchronous',()=>{
  const x=setup(),draw=frames(x);
  x.choose();x.node('panel').hidden=true;x.ui.world.inventory.pocket[23].count=2;
  x.emit('update');assert.equal(x.ui.choice,null);assert.equal(x.node('confirm').disabled,true);
  x.ui.unknown=true;x.emit('update');assert.equal(x.w.storageUI.sawEquipmentLock,true);
  x.ui.unknown=false;x.emit('update');x.ui.paint();assert.equal(x.w.storageUI.sawEquipmentLock,false);
  const count=x.painted.storageUI;draw();assert.equal(x.painted.storageUI,count);
 });
 await test('idle bag drag affordances share a frame, active gesture still checks each update',()=>{
  const x=setup(),draw=frames(x),drag=x.w.inventoryDragUI,n=drag.paints;
  x.emit('update');x.emit('update');assert.equal(drag.lastId,2);assert.equal(drag.paints,n);
  draw();assert.equal(drag.paints,n+1);
  drag.drag={};x.emit('update');assert.equal(drag.lastId,3);assert(drag.paints>n+1);
  const painted=drag.paints;draw();assert.equal(drag.paints,painted);
 });
 await test('receipt supersedes a motion paint and stale frames cannot cross world, stream or epoch',()=>{
  const x=setup(),draw=frames(x);
  x.emit('update');x.emit();assert.equal(x.painted.storageUI,1);draw();
  x.emit('update');x.live.generation++;draw();x.live.generation--;
  x.emit('update');x.live.epoch++;draw();x.live.epoch--;
  x.emit('update');x.c.liveWorld={};draw();x.c.liveWorld=x.ui.world;
  x.emit('update');x.live.ready=false;draw();x.live.ready=true;
  assert.equal(x.painted.storageUI,1);x.emit('update');draw();assert.equal(x.painted.storageUI,2);
 });
 if(process.env.LRMM_MOTION_STRESS==='1')await test('35496 synthetic events preserve all revisions and reducers',async()=>{
  const before=await stress(false),after=await stress(true);
  assert(after.groups<before.groups/4);console.log(JSON.stringify({before,after}));
 });
 await test('real source preview invalidation remains synchronous; hidden panel qualification preserved',()=>{
  const x=setup();x.choose();assert(x.ui.choice);x.node('panel').hidden=true;
  x.ui.world.inventory.pocket[23].count=2;
  const event=x.ui.event.bind(x.ui);let observed=false;
  x.ui.event=e=>{event(e);observed=true;assert.equal(x.ui.choice,null);assert.equal(x.node('confirm').disabled,true)};
  x.emit();assert(observed);assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);
 });
 await test('unknown lock and outside-event sibling refresh complete before return',()=>{
  const x=setup();x.ui.unknown=true;x.emit();assert.equal(x.node('source').disabled,true);
  for(const n of ['storageUI','shopSaleUI','petUI'])assert.equal(x.w[n].sawEquipmentLock,true);
  x.ui.unknown=false;x.ui.paint();assert.equal(x.node('source').disabled,false);
  for(const n of ['storageUI','shopSaleUI','petUI'])assert.equal(x.w[n].sawEquipmentLock,false);
 });
 await test('current pending/confirmed receipt retains one request and releases sibling lock in same stack; stale ignored',async()=>{
  const x=setup();x.choose();const flight=x.ui.confirm();assert.equal(x.calls.length,1);const r=x.calls[0];
  x.emit('equipment_operation',{operation:fixtureContext.fixture.receipt(r.body,'pending')});
  assert.equal(x.ui.busy,true);assert.equal(x.w.storageUI.sawEquipmentLock,true);
  x.emit('equipment_operation',{operation:fixtureContext.fixture.receipt(r.body,'confirmed')});
  assert.equal(x.ui.busy,false);assert.equal(x.w.storageUI.sawEquipmentLock,false);assert.equal(x.ui.operation.status,'confirmed');
  x.emit('equipment_operation',{epoch:2,operation:fixtureContext.fixture.receipt(r.body,'pending')});
  assert.equal(x.ui.operation.status,'confirmed');r.resolve({status:'pending'});await flight;assert.equal(x.calls.length,1);
 });
 await test('handler exception flushes final synchronous state and restores batch/paint guards',()=>{
  const x=setup(),old=x.w.npcUI.event;x.w.npcUI.event=()=>{x.ui.unknown=true;throw Error('synthetic-handler-failure')};
  assert.throws(()=>x.emit(),/synthetic-handler-failure/);
  assert.equal(x.w.storageUI.sawEquipmentLock,true);assert.equal(x.node('source').disabled,true);assert.equal(x.c.liveEvent.paintBatch,undefined);
  x.w.npcUI.event=old;x.ui.unknown=false;x.emit();assert.equal(x.node('source').disabled,false);
 });
 await test('source paint exception resets guard and final flush retries without losing error',()=>{
  const x=setup();vm.runInContext('globalThis.originalTestPaint=actionPaints[0];globalThis.testPaintThrows=true;actionPaints[0]=()=>{if(globalThis.testPaintThrows){globalThis.testPaintThrows=false;throw Error("synthetic-paint-failure")}globalThis.originalTestPaint()}',x.c);
  // storage has a direct event only for this fixture, using the production wrapper.
  x.w.storageUI.event=()=>x.w.storageUI.paint();
  assert.throws(()=>x.emit(),/synthetic-paint-failure/);assert.equal(x.c.liveEvent.paintBatch,undefined);
  x.ui.unknown=true;x.emit();assert.equal(x.w.storageUI.sawEquipmentLock,true);
 });
 await test('nested liveEvent has its own final flush; no cross-event deferred work',()=>{
  const x=setup(),old=x.w.npcUI.event;let entered=false,nested=false;
  x.w.npcUI.event=e=>{old.call(x.w.npcUI,e);if(!entered){entered=true;x.ui.unknown=true;x.emit();nested=true;assert.equal(x.w.storageUI.sawEquipmentLock,true);x.ui.unknown=false}};
  x.emit();assert(nested);assert.equal(x.w.storageUI.sawEquipmentLock,false);assert.equal(x.c.liveEvent.paintBatch,undefined);assert.equal(x.calls.length,0);
 });
 await test('paint reentry remains suppressed and does not recursively fanout',()=>{
  const x=setup();vm.runInContext('globalThis.reentryPaint=actionPaints[0];globalThis.reentryCount=0;actionPaints[0]=()=>{globalThis.reentryCount++;window.equipmentUI.paint();globalThis.reentryPaint()}',x.c);
  x.emit();assert.equal(x.c.reentryCount,1);assert.equal(x.c.liveEvent.paintBatch,undefined);assert.equal(x.calls.length,0);
 });
 console.log(JSON.stringify({status:'passed',groups:passes.length,passes,scope:'Pure synthetic DOM/transport; real source paint/intent checks; no browser/live network.'},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
