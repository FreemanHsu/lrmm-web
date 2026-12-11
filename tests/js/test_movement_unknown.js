'use strict';
// Real transport/post boundaries with synthetic fetch/storage only; no network.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),key='lrmm.movement-pending.1707.v1';
const clone=x=>JSON.parse(JSON.stringify(x));
function storage(){const values=new Map();return {values,getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,v),removeItem:k=>values.delete(k)}}
const response=(value,ok=true)=>({ok,json:async()=>value});
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
function snapshot(epoch=7){return {ready:true,phase:'online',mode:'standalone',epoch,entry_generation:epoch,metrics:[],world:{player:{entity_id:42,hp:10,status:0},clock:{server_tick:1,received_ms:0},pet_roster_revision:1,pets:{'0:0':{storage:0,slot:0,generation:11,variant:0,hp:20}}},latest:[0,1].map(slot=>({slot,generation:slot?11:0,motion_revision:0,cell:[10,10],target:[10,10]}))}}
function fixture(store=storage()){
 const calls=[],statuses=[],scope={window:{sessionStorage:store},performance:{now:()=>0},clearTimeout,setTimeout};
 let handle=(path,body)=>response(path==='/api/move-members'?{request_id:1,epoch:body.epoch,written_slots:body.actors.map(a=>a.slot),waiting_slots:body.actors.map(a=>a.slot),atomic:false}:{request_id:1,epoch:body?.epoch});
 scope.fetch=async(path,options={})=>{const body=options.body?JSON.parse(options.body):null;calls.push({path,method:options.method||'GET',body});return handle(path,body)};
 vm.createContext(scope);vm.runInContext(source,scope);
 const c=new scope.window.LiveConnection(async()=>{},()=>{},s=>statuses.push(s));
 Object.assign(c,{ready:true,epoch:7,generation:0,mode:'standalone',ownerRevision:1,ownerPets:snapshot().world.pets,slots:[0,1],targets:new Map([[0,[10,10]],[1,[10,10]]]),motion:new Map(snapshot().latest.map(a=>[a.slot,a]))});
 return {c,calls,statuses,scope,store,set handle(fn){handle=fn}};
}
const targets=[[11,10],[12,10]],actor=slot=>({slot,generation:slot?11:0,target:targets[slot]});
const send=(f,kind)=>kind==='party'?f.c.move(targets):kind==='single'?f.c.moveActor(actor(0)):f.c.moveMembers([actor(0),actor(1)]);
let count=0;async function test(name,fn){await fn();count++;console.log('PASS '+name)}
(async()=>{
 for(const kind of ['party','single','subset'])await test(kind+' unknown blocks all movement entries and direct business posts',async()=>{
  const f=fixture();f.handle=async()=>{assert.equal(f.store.getItem(key),'7');throw Error('unknown transport')};await assert.rejects(send(f,kind),/正常退出并重新登录/);
  assert.deepEqual(clone(f.c.movementUncertain),{epoch:7});assert.equal(f.store.getItem(key),'7');
  for(const retry of ['party','single','subset'])await assert.rejects(send(f,retry),/移动结果待核对/);
  for(const path of ['/api/move','/api/move-actor','/api/move-members','/api/attack','/api/stop','/api/pickup','/api/inventory/use-stat'])await assert.rejects(f.c.post(path,{epoch:7}),/移动结果待核对/);
  assert.equal(f.calls.length,1);assert.equal(f.c.pending.size,0);assert.equal(f.c.movingPost,null);
 });
 await test('normal logout, read-only GET, resync and recovery remain available',async()=>{
  const f=fixture();f.handle=async()=>{throw Error('unknown')};await assert.rejects(send(f,'party'));f.handle=()=>response({});
  await f.c.get('/api/state');for(const path of ['/api/logout','/api/characters/cancel','/api/resync','/api/login','/api/characters/select','/api/characters/templates'])await f.c.post(path,{});
  assert.equal(f.calls.length,8);assert.ok(f.c.movementUncertain);assert.equal(f.store.getItem(key),'7');
 });
 await test('local parameter, beforePost and serialization refusals register no possible send',async()=>{
  const f=fixture();await assert.rejects(f.c.moveActor({...actor(0),generation:99}));assert.equal(f.store.getItem(key),null);
  let hooks=0;const hook=()=>{hooks++;assert.equal(f.store.getItem(key),null);throw Error('local beforePost refusal')};f.c.beforePost=hook;
  await assert.rejects(send(f,'party'),/local beforePost/);assert.equal(f.c.beforePost,hook);assert.equal(hooks,1);assert.equal(f.c.movementUncertain,null);assert.equal(f.calls.length,0);
  f.c.beforePost=null;const circular={epoch:7};circular.circular=circular;await assert.rejects(f.c.post('/api/move',circular));assert.equal(f.store.getItem(key),null);assert.equal(f.calls.length,0);
 });
 for(const status of [400,500])await test('movement HTTP '+status+' is not proof no packet was sent',async()=>{
  const f=fixture();f.handle=()=>({...response({error:'write/drain failed'},false),status});let error;try{await send(f,'party')}catch(e){error=e}
  assert.ok(error);assert.notEqual(error.serverRejected,true);assert.ok(f.c.movementUncertain);assert.equal(f.store.getItem(key),'7');
 });
 for(const kind of ['party','single','subset'])await test(kind+' exact success clears HTTP marker but keeps normal confirmation barrier',async()=>{
  const f=fixture();await send(f,kind);assert.equal(f.c.movementUncertain,null);assert.equal(f.store.getItem(key),null);assert.ok(f.c.pending.size>0);await assert.rejects(send(f,kind),/等待上一条/);assert.equal(f.calls.length,1);
 });
 await test('legacy bridge success accepts request_id without standalone epoch',async()=>{
  const f=fixture();f.c.mode='legacy';f.c.ownerRevision=null;f.handle=()=>response({request_id:2});await send(f,'party');assert.equal(f.c.movementUncertain,null);assert.equal(f.store.getItem(key),null);assert.equal(f.c.pending.size,2);
 });
 for(const value of [{},{request_id:3,epoch:8}])await test('missing or wrong-epoch movement receipt keeps marker',async()=>{
  const f=fixture();f.handle=()=>response(value);await assert.rejects(send(f,'party'),/回执不完整/);assert.ok(f.c.movementUncertain);assert.equal(f.store.getItem(key),'7');
 });
 await test('subset partial or incomplete success body remains uncertain',async()=>{
  const f=fixture();f.handle=()=>response({request_id:3,epoch:7,written_slots:[0],waiting_slots:[0],atomic:false});await assert.rejects(send(f,'subset'),/可能部分发送/);assert.ok(f.c.movementUncertain);
 });
 await test('same epoch stream replacement and repeated snapshots never release unknown',async()=>{
  const f=fixture();f.handle=async()=>{throw Error('unknown')};await assert.rejects(send(f,'party'));f.c.close();await f.c.sync(snapshot(),f.c.generation);await f.c.sync(snapshot(),f.c.generation);
  assert.ok(f.c.movementUncertain);assert.equal(f.store.getItem(key),'7');await assert.rejects(send(f,'party'));assert.equal(f.calls.length,1);
 });
 await test('hard reload restores minimal epoch only; valid new epoch releases it',async()=>{
  const store=storage(),first=fixture(store);first.handle=async()=>{throw Error('unknown')};await assert.rejects(send(first,'party'));assert.deepEqual([...store.values],[[key,'7']]);
  const f=fixture(store);await f.c.sync(snapshot(),f.c.generation);await assert.rejects(send(f,'party'));assert.equal(f.calls.length,0);
  await f.c.sync(snapshot(8),f.c.generation);assert.equal(f.c.movementUncertain,null);assert.equal(store.getItem(key),null);assert.equal(f.calls.length,0);
 });
 await test('stale or rejected new snapshot cannot release a marker',async()=>{
  const f=fixture();f.c.markMovementPending(7);await f.c.sync(snapshot(8),99);assert.ok(f.c.movementUncertain);
  const bad=snapshot(8);bad.latest[1].generation=99;await assert.rejects(f.c.sync(bad,0));assert.ok(f.c.movementUncertain);
  f.c.onState=async()=>{throw Error('hydrate failed')};await assert.rejects(f.c.sync(snapshot(8),0));assert.ok(f.c.movementUncertain);assert.equal(f.store.getItem(key),'7');
 });
 for(const outcome of ['success','failure'])await test('late old '+outcome+' cannot erase a newer epoch in-flight marker',async()=>{
  const f=fixture(),old=deferred(),next=deferred();let n=0;f.handle=()=>++n===1?old.promise:next.promise;
  const previous=send(f,'party');await f.c.sync(snapshot(8),f.c.generation);const current=send(f,'party');assert.equal(f.store.getItem(key),'8');
  if(outcome==='success')old.resolve(response({request_id:1,epoch:7}));else old.reject(Error('old unknown'));
  await previous.catch(()=>{});assert.equal(f.c.movementUncertain.epoch,8);assert.equal(f.store.getItem(key),'8');next.reject(Error('new unknown'));await assert.rejects(current);assert.equal(f.c.movementUncertain.epoch,8);assert.equal(f.calls.length,2);
 });
 await test('partial-write SSE remains uncertain even if its HTTP later says success',async()=>{
  const f=fixture(),gate=deferred();f.handle=()=>gate.promise;const pending=send(f,'subset');await f.c.event({id:1,type:'members_move_unconfirmed',epoch:7});
  gate.resolve(response({request_id:1,epoch:7,written_slots:[0,1],waiting_slots:[0,1],atomic:false}));await pending;assert.ok(f.c.movementUncertain);assert.equal(f.store.getItem(key),'7');
 });
 for(const store of [null,{getItem(){return null},setItem(){throw Error('storage full')},removeItem(){}}])await test('storage failure keeps page lock and instructs normal exit before reload',async()=>{
  const f=fixture(store);f.handle=async()=>{assert.match(f.statuses.at(-1),/刷新前请先正常退出/);throw Error('unknown')};await assert.rejects(send(f,'party'));assert.ok(f.c.movementUncertain);assert.match(f.c.movementRecoveryMessage(),/刷新前请先正常退出/);await f.c.sync(snapshot(),0);await assert.rejects(send(f,'party'));assert.equal(f.calls.length,1);
 });
 await test('attack and stop HTTP errors are unknown; economic endpoint classification remains',async()=>{
  const f=fixture();f.handle=()=>response({error:'write may already have occurred'},false);
  for(const path of ['/api/attack','/api/stop']){let error;try{await f.c.post(path,{epoch:7})}catch(e){error=e}assert.ok(error);assert.notEqual(error.serverRejected,true);assert.equal(f.c.movementUncertain,null)}
  await assert.rejects(f.c.post('/api/pickup',{epoch:7}),e=>e.serverRejected===true);f.handle=()=>response({sent:true});assert.deepEqual(clone(await f.c.post('/api/attack',{epoch:7})),{sent:true});assert.equal(f.store.getItem(key),null);
 });
 await test('real GameplayUI retains attack marker after real post returns non-2xx',async()=>{
  const f=fixture();f.scope.document={getElementById:id=>({checked:id==='owner-attack'})};vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),f.scope);
  const ui=Object.create(f.scope.window.GameplayUI.prototype);Object.assign(ui,{v:{live:f.c},generation:0,selected:'4:9',world:{player:{entity_id:42,hp:10,status:0},pets:{},entities:{'4:9':{kind:4,id:9,resource:197,entry_generation:1,hp:10,status:0}}},attackFlight:null,attackUncertain:null,attackStorageAvailable:true,paint(){},note(){}});
  f.handle=()=>response({error:'移动或攻击发送结果不明'},false);await assert.rejects(ui.attack(),/普通攻击结果待核对/);assert.ok(ui.attackUncertain);assert.equal(f.store.getItem('lrmm.attack-pending.1707.v1'),'7');assert.equal(f.c.movementUncertain,null);await assert.rejects(ui.attack());assert.equal(f.calls.length,1);
 });
 console.log(`Movement unknown: ${count} synthetic transport/storage/epoch/error classification groups passed; zero real network`);
})().catch(e=>{console.error(e);process.exitCode=1});
