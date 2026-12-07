'use strict';
// T368: production PetUI, LiveConnection and dispatcher; offline DOM/transport.
// Receipt ordering here is synthetic and is not new real-server evidence.
const assert=require('node:assert/strict');
const {setup,clone}=require('./test_pet_ui_review.js');
const rows=require('./pet_pocket_move_rows.json');
const tests=[],test=(name,run)=>tests.push({name,run});
const profiles=[['pet_summon','summon'],['pet_recall','recall'],['pet_pocket_move','move'],['pet_pocket_move','move',19]];
const statuses=kind=>kind==='pet_pocket_move'?['confirmed']:['confirmed','rejected'];
const receipt=(kind,body,status)=>({kind,epoch:body.epoch,request_id:body.request_id,source_generation:body.expected_source.generation,status,...(kind==='pet_pocket_move'?{source_slot:body.source_slot,target_slot:body.target_slot,target_generation:body.expected_target?.generation??null}:{active_slot:body.active_slot,pocket_slot:body.pocket_slot??1})});
async function seed([kind,panel,target=1]){
 const x=await setup(),state=clone(x.state);
 state.world.pets=clone(rows);
 state.world.pets['0:1']={...clone(rows['1:0']),storage:0,slot:1,generation:99};
 state.latest.push({slot:2,generation:99,motion_revision:0,cell:[1,1],target:[1,1],budget:4,deadline:0});
 await x.snapshot(state);
 x.choose=()=>{
  if(kind==='pet_summon'){x.$('pet-summon-source').value='19';x.$('pet-summon-target').value='2'}
  else if(kind==='pet_recall')x.$('pet-recall-source').value='1';
  else{x.$('pet-move-source').value='0';x.$('pet-move-target').value=String(target)}
  x.w.petUI.select(kind);
 };
 x.send=()=>x.w.petUI.submit(kind);
 x.result=(r,status)=>receipt(kind,r.body,status);
 x.text=()=>x.$(`pet-${panel}-status`).textContent;
 x.cancel=()=>x.$(`pet-${panel}-cancel`).onclick();
 return x;
}
test('direct HTTP known terminal removes only submitted choice feedback for all actions',async()=>{
 for(const profile of profiles)for(const status of statuses(profile[0])){
  const x=await seed(profile);x.choose();const choice=x.w.petUI.message,assets=clone(x.w.petUI.world.pets),f=x.send(),r=x.requests[0];
  r.resolve(x.result(r,status));await f;
  assert.equal(x.w.petUI.selection,null);assert.equal(x.w.petUI.busy,false);
  assert.match(x.text(),status==='confirmed'?/服务器已确认/:/服务器拒绝/);
  assert.ok(!x.text().includes(choice));assert.equal(x.w.petUI.message,'');
  assert.deepEqual(clone(x.w.petUI.world.pets),assets);assert.equal(x.requests.length,1);
 }
});
test('SSE before HTTP clears old choice immediately; duplicate/late results retain new same-text choice',async()=>{
 for(const profile of profiles)for(const status of statuses(profile[0]))for(const late of ['pending','confirmed','error']){
  const x=await seed(profile);x.choose();const f=x.send(),r=x.requests[0];
  await x.emit('pet_operation',{operation:x.result(r,status)});
  assert.equal(x.w.petUI.message,'');assert.equal(x.w.petUI.busy,false);
  x.choose();const selected=x.w.petUI.selection,message=x.w.petUI.message;
  assert.ok(selected);assert.ok(message);
  await x.emit('pet_operation',{operation:x.result(r,status)});
  if(late==='error')r.reject(Error('late'));else r.resolve(x.result(r,late));await f;
  assert.equal(x.w.petUI.selection,selected);assert.equal(x.w.petUI.message,message);
  assert.ok(x.text().includes(message));assert.equal(x.w.petUI.world.pet_operation.status,status);assert.equal(x.sources.length,0);
 }
});
test('pending HTTP releases flight but later known SSE clears its choice, cancel or blocked-submit feedback',async()=>{
 for(const profile of profiles)for(const status of statuses(profile[0]))for(const change of ['owner','cancel','submit']){
  const x=await seed(profile);x.choose();const f=x.send(),r=x.requests[0];
  if(change==='owner'){
   const pets=clone(x.w.petUI.world.pets);pets[profile[0]==='pet_recall'?'0:1':profile[0]==='pet_summon'?'1:19':'1:0'].hp--;
   await x.emit('owner_pets',{revision:2,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
   assert.equal(x.w.petUI.selection,null);
  }
  r.resolve(x.result(r,'pending'));await f;assert.equal(x.w.petUI.flight,null);assert.equal(x.w.petUI.busy,true);
  if(change==='cancel')x.cancel();else if(change==='submit')await x.send();
  await x.emit('pet_operation',{operation:x.result(r,status)});
  assert.equal(x.w.petUI.message,'');assert.equal(x.w.petUI.busy,false);assert.equal(x.requests.length,1);
  assert.doesNotMatch(x.text(),/请确认|再确认|请重新选择|仍等待服务器结果/);
 }
});
test('superseded old SSE and old HTTP cannot clear newer request feedback after its pending HTTP',async()=>{
 for(const profile of profiles){
  const x=await seed(profile);x.choose();const old=x.send(),a=x.requests[0];
  await x.emit('pet_operation',{operation:x.result(a,'confirmed')});
  x.choose();const next=x.send(),b=x.requests[1],message=x.w.petUI.message;
  b.resolve(x.result(b,'pending'));await next;
  await x.emit('pet_operation',{operation:x.result(a,'confirmed')});a.resolve(x.result(a,'pending'));await old;
  assert.equal(x.w.petUI.message,message);assert.equal(x.w.petUI.world.pet_operation.request_id,b.body.request_id);
  await x.emit('pet_operation',{operation:x.result(b,'confirmed')});assert.equal(x.w.petUI.message,'');assert.equal(x.sources.length,0);
 }
});
test('unknown and conflict outcomes keep recovery lock; unknown transport preserves explicit sync guidance',async()=>{
 for(const profile of profiles)for(const status of ['conflict','unconfirmed']){
  const x=await seed(profile);x.choose();const f=x.send(),r=x.requests[0];
  await x.emit('pet_operation',{operation:x.result(r,status)});r.resolve(x.result(r,'pending'));await f;
  assert.equal(x.w.petUI.busy,true);assert.match(x.text(),/请同步/);assert.doesNotMatch(x.text(),/请确认|再确认/);
 }
 for(const profile of profiles)for(const failure of [false,true]){
  const x=await seed(profile);let refreshes=0;x.live.refresh=async()=>{refreshes++;if(failure)throw Error('offline')};
  x.choose();const f=x.send(),r=x.requests[0];r.reject(Error('network'));await f;
  const message=x.w.petUI.message;
  assert.match(message,failure?/同步未完成/:/正在同步当前状态/);
  await x.emit('pet_operation',{operation:x.result(r,'confirmed')});
  assert.equal(x.w.petUI.message,message);assert.equal(x.w.petUI.world.pet_operation.status,'unconfirmed');
  assert.equal(x.w.petUI.busy,true);assert.equal(refreshes,1);assert.equal(x.requests.length,1);
 }
});
test('explicit gateway non-submission keeps its reason instead of old choice text',async()=>{
 for(const profile of profiles){
  const x=await seed(profile);let refreshes=0;x.live.refresh=async()=>{refreshes++};x.choose();const f=x.send();
  x.requests[0].resolve({error:'source changed'},false);await f;
  assert.match(x.text(),/网关未提交.*source changed/);assert.doesNotMatch(x.text(),/请确认|再确认/);
  assert.equal(x.w.petUI.busy,false);assert.equal(refreshes,1);assert.equal(x.requests.length,1);
 }
});
test('old epoch or stream HTTP/SSE cannot remove a fresh selection',async()=>{
 for(const profile of profiles)for(const newEpoch of [false,true]){
  const x=await seed(profile);x.choose();const f=x.send(),r=x.requests[0],stream=x.live.generation;
  x.live.close();x.w.petUI.clear();await x.snapshot({epoch:newEpoch?6:5});x.choose();
  const selection=x.w.petUI.selection,message=x.w.petUI.message;assert.ok(selection);
  r.resolve(x.result(r,'confirmed'));await f;
  await x.emit('pet_operation',{operation:x.result(r,'confirmed')},stream);
  if(newEpoch)await x.emit('pet_operation',{epoch:r.body.epoch,operation:x.result(r,'confirmed')});
  assert.equal(x.w.petUI.selection,selection);assert.equal(x.w.petUI.message,message);assert.equal(x.requests.length,1);
 }
});
(async()=>{let failures=0;for(const {name,run}of tests){try{await run();console.log('PASS '+name)}catch(error){failures++;console.error('FAIL '+name+': '+error.stack)}}console.log(`T368: ${tests.length-failures}/${tests.length} passed`);if(failures)process.exitCode=1})().catch(error=>{console.error(error);process.exitCode=1});
