'use strict';
// Production dispatcher, paint group, Gameplay/NPC/Equipment handlers and
// Equipment intent codec. Existing synthetic Equipment fixture reused read-only.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const R=path.resolve(__dirname,'../../../..'),read=p=>fs.readFileSync(path.join(R,p),'utf8');
const source=read('var/daily-loop/paint-candidate/web/world-player.js');
const fixture=read('tests/js/test_equipment_ui.js');
const defs=fixture.slice(fixture.indexOf('const copy=x=>'),fixture.indexOf('const tests=[];'));
const fixtureContext={fs,vm,assert,performance,clearTimeout,__dirname:path.join(R,'tests/js')};
vm.createContext(fixtureContext);vm.runInContext(defs+'\nglobalThis.fixture={setup,state,receipt};',fixtureContext);
const action=source.slice(source.indexOf('const actionUIs='),source.indexOf('function loop(time)'));
const dispatch=source.slice(source.indexOf('function liveEvent(e){'),source.indexOf('\nlive=new window.LiveConnection'));
function setup(){
 const x=fixtureContext.fixture.setup(),w=x.w,c=x.context,painted={};
 const names=[...new Set([...action.matchAll(/window\.([A-Za-z]+UI|gameplay)/g)].map(m=>m[1]))];
 const equipPaint=x.ui.paint.bind(x.ui);
 for(const name of names)if(!w[name])w[name]={paint(){painted[name]=(painted[name]||0)+1;this.sawEquipmentLock=x.ui.busy},event(){}};
 for(const name of ['chatUI','npc300GuidanceUI','inventoryDragUI'])w[name]={paint(){},event(){}};
 w.quickbarIntegration={paint(){}};
 x.ui.paint=()=>{painted.equipmentUI=(painted.equipmentUI||0)+1;equipPaint()};
 for(const p of ['web/gameplay-ui.js','web/npc-ui.js'])vm.runInContext(read(p),c,{filename:p});
 Object.assign(w.gameplay,{world:x.ui.world,v:{live:x.live},hits:[],attacks:new Map(),log:[],fighting:new Set(),event:w.GameplayUI.prototype.event});
 w.npcUI.event=w.NpcUI.prototype.event;
 Object.assign(c,{live:x.live,liveWorld:x.ui.world,fireballTarget:null,petHealTarget:null,
   upsertRemote:e=>{x.ui.world.entities[e.key]=e},el:id=>c.document.getElementById(id),
   paintPetStatSource(){},paintDyeSource(){},paintReturnScrollSource(){}});
 vm.runInContext(dispatch,c);vm.runInContext(action,c);
 let id=0;
 const emit=(type='entity',body={})=>c.liveEvent({id:++id,epoch:3,type,...(type==='entity'?{entity:{kind:4,id:1,key:'4:1',resource:197,cell:[1,1],hp:50,max_hp:50}}:{}),...body});
 return {...x,c,w,painted,emit};
}
const passes=[];
function test(name,fn){return Promise.resolve().then(fn).then(()=>passes.push(name))}
(async()=>{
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
