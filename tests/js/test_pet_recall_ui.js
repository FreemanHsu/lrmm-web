'use strict';
// Real PetUI, LiveConnection and world-player dispatcher; synthetic DOM/transport only.
const assert=require('node:assert/strict');
const {setup,clone}=require('./test_pet_ui_review.js');
const tests=[];
const test=(name,run)=>tests.push({name,run});
const receipt=(body,status='pending',pocket=1)=>({kind:'pet_recall',epoch:body.epoch,request_id:body.request_id,active_slot:body.active_slot,pocket_slot:pocket,source_generation:body.expected_source.generation,status});
async function seed({variant=0,count=3,hp=4,slot=1}={}){
 const x=await setup(),state=clone(x.state),source={...clone(state.world.pets['1:0']),storage:0,slot,generation:9,variant,status:variant,equipment_slots:count,hp};
 state.world.pets[`0:${slot}`]=source;
 state.latest.push({slot:slot+1,generation:9,motion_revision:0,cell:[1,1],target:[1,1],budget:4,deadline:0});
 await x.snapshot(state);
 x.choose=()=>{x.$('pet-recall-source').value=String(slot);x.w.petUI.select('pet_recall')};
 x.submit=()=>x.w.petUI.submit('pet_recall');
 x.complete=async(status='pending',pocket=1)=>{const flight=x.submit();const r=x.requests.at(-1);r.resolve(receipt(r.body,status,pocket));await flight;return r};
 return x;
}
test('variant 0/1, four equipment counts, all active slots and dead pets use strict four-field request',async()=>{
 for(const variant of [0,1])for(const count of [0,1,2,3])for(const hp of [0,4])for(const slot of [0,1,2]){
  const x=await seed({variant,count,hp,slot});x.choose();assert.equal(x.$('pet-recall-confirm').disabled,false);
  const before=clone(x.w.petUI.world.pets),r=await x.complete();
  assert.equal(r.url,'/api/pets/recall');assert.deepEqual(Object.keys(r.body).sort(),['active_slot','epoch','expected_source','request_id']);
  assert.equal(r.body.active_slot,slot);assert.deepEqual(r.body.expected_source,before[`0:${slot}`]);assert.deepEqual(clone(x.w.petUI.world.pets),before);
 }
});
test('unsupported source profile, missing source and incomplete or dead player block submission',async()=>{
 for(const edit of [w=>delete w.pets['0:1'],w=>w.pets['0:1'].variant=2,w=>w.pets['0:1'].slot=2,w=>w.pets['0:1'].variant=true,w=>w.pets['0:1'].generation=true,w=>w.pets['0:1'].generation=0,...[-1,4,true,null,'0',0.5].map(v=>w=>w.pets['0:1'].equipment_slots=v),w=>w.pets_snapshot_complete=false,w=>w.skills_snapshot_complete=false,w=>w.player.hp=0,w=>w.player.status=1]){
  const x=await seed();edit(x.w.petUI.world);x.choose();await x.submit();assert.equal(x.requests.length,0);
 }
});
test('full twenty pockets block before or after choice; every first empty position is preview only',async()=>{
 for(let first=0;first<20;first++){
  const x=await seed(),w=x.w.petUI.world;
  w.pets=Object.fromEntries(Object.entries(w.pets).filter(([k])=>k.startsWith('0:')));
  for(let i=0;i<first;i++)w.pets[`1:${i}`]={...clone(x.state.world.pets['1:0']),slot:i};
  x.choose();assert.equal(x.w.petUI.selection.pocket,first);assert.match(x.$('pet-recall-preview').textContent,new RegExp(`槽 ${first}（预览）`));
 }
 for(const before of [false,true]){
  const x=await seed();if(!before)x.choose();for(let i=0;i<20;i++)x.w.petUI.world.pets[`1:${i}`]={slot:i};
  if(before)x.choose();await x.submit();assert.equal(x.requests.length,0);assert.equal(x.$('pet-recall-source').disabled,true);assert.match(x.$('pet-recall-preview').textContent,/已满/);
 }
});
test('single shared selection, unsent cancel and switching action preserve summon behavior',async()=>{
 const x=await seed();x.choose();assert.equal(x.$('pet-summon-confirm').disabled,true);x.$('pet-recall-cancel').onclick();assert.equal(x.requests.length,0);assert.equal(x.w.petUI.selection,null);
 x.choose();x.select();assert.equal(x.w.petUI.selection.kind,'pet_summon');assert.equal(x.$('pet-recall-confirm').disabled,true);
 const flight=x.w.petUI.submit();const r=x.requests[0];assert.equal(r.url,'/api/pets/summon');assert.equal(r.body.expected_target,null);
 r.resolve({kind:'pet_summon',epoch:r.body.epoch,request_id:r.body.request_id,active_slot:2,pocket_slot:0,source_generation:7,status:'pending'});await flight;
 x.choose();await x.submit();assert.equal(x.requests.length,1);
});
test('recall flight and pending lock all actions and cancel never revokes or resends',async()=>{
 const x=await seed();x.choose();const f=x.submit(),r=x.requests[0];
 assert.equal(x.$('pet-summon-source').disabled,true);assert.equal(x.$('pet-recall-source').disabled,true);
 assert.ok(x.w.gameplay.busy===false);assert.equal(x.w.inventoryTransferUI.locked(),true);
 x.$('pet-recall-cancel').onclick();x.select();await x.w.petUI.submit();await x.submit();assert.equal(x.requests.length,1);assert.equal(x.w.petUI.busy,true);
 r.resolve(receipt(r.body));await f;assert.equal(x.w.petUI.busy,true);assert.equal(x.requests.length,1);
});
test('full source or generation change clears choice; unrelated pocket change retains full immutable selection',async()=>{
 for(const field of ['generation','projection_revision','hp','equipment_slots']){
  const x=await seed();x.choose();const pets=clone(x.w.petUI.world.pets);pets['0:1'][field]++;
  await x.emit('owner_pets',{revision:2,pets,actors_added:field==='generation'?[{slot:2,generation:pets['0:1'].generation,motion_revision:0,cell:[1,1],target:[1,1],budget:4,deadline:0,position_source:'owner_projection'}]:[],actors_removed:field==='generation'?[{slot:2,generation:9}]:[],pending_cancelled_slots:[]});
  assert.equal(x.w.petUI.selection,null);await x.submit();assert.equal(x.requests.length,0);
 }
 const x=await seed();x.choose();const selected=clone(x.w.petUI.selection.source),pets=clone(x.w.petUI.world.pets);delete pets['1:0'];
 await x.emit('owner_pets',{revision:2,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
 assert.deepEqual(clone(x.w.petUI.selection.source),selected);assert.equal(x.w.petUI.firstPocket(),0);
 const r=await x.complete('confirmed',0);assert.equal(x.w.petUI.world.pet_operation.pocket_slot,0);assert.equal(r.body.pocket_slot,undefined);
});
test('53 source removal and 8E pocket projection never imply success; server terminal alone unlocks',async()=>{
 const x=await seed();x.choose();const r=await x.complete();let pets=clone(x.w.petUI.world.pets),p=pets['0:1'];delete pets['0:1'];
 await x.emit('owner_pets',{revision:2,pets,actors_added:[],actors_removed:[{slot:2,generation:9}],pending_cancelled_slots:[]});
 assert.equal(x.w.petUI.selection,null);assert.equal(x.w.petUI.world.pet_operation.status,'pending');assert.equal(x.w.petUI.busy,true);
 pets['1:1']={...p,storage:1,slot:1,generation:10,stats_current:false};
 await x.emit('owner_pets',{revision:3,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
 assert.equal(x.w.petUI.world.pet_operation.status,'pending');assert.equal(x.w.petUI.busy,true);
 await x.emit('pet_notice',{notice:{pocket_slot:1}});assert.equal(x.w.petUI.world.pet_operation.status,'pending');
 await x.emit('pet_operation',{operation:receipt(r.body,'confirmed')});assert.equal(x.w.petUI.busy,false);assert.match(x.$('pet-recall-status').textContent,/服务器已确认收回/);
});
test('all server terminal statuses have kind-specific messages and terminal precedence',async()=>{
 for(const status of ['confirmed','rejected','conflict','unconfirmed'])for(const late of ['pending','error']){
  const x=await seed();x.choose();const f=x.submit(),r=x.requests[0];
  await x.emit('pet_operation',{operation:receipt(r.body,status)});
  if(late==='error')r.reject(Error('late'));else r.resolve(receipt(r.body));await f;
  assert.equal(x.w.petUI.world.pet_operation.status,status);assert.equal(x.sources.length,0);
  assert.equal(x.w.petUI.busy,['conflict','unconfirmed'].includes(status));assert.doesNotMatch(x.$('pet-recall-status').textContent,/确认召唤|拒绝了本次召唤|召唤结果/);
 }
});
test('malformed receipts and same ID cross-kind or source mutation cannot become confirmed',async()=>{
 for(const delta of [{kind:'other'},{kind:['pet_recall']},{kind:'pet_summon'},{epoch:6},{epoch:true},{request_id:''},{request_id:'bad id'},{pocket_slot:20},{pocket_slot:true},{active_slot:3},{active_slot:true},{source_generation:0},{source_generation:true},{source_generation:8},{status:'success'},{status:['confirmed']}]){
  const x=await seed();x.choose();const r=await x.complete();const before=clone(x.w.petUI.world.pet_operation);
  await x.emit('pet_operation',{operation:{...receipt(r.body,'confirmed'),...delta}});assert.deepEqual(clone(x.w.petUI.world.pet_operation),before);
 }
});
test('server first-empty receipt replaces preview once then destination is immutable',async()=>{
 for(const late of ['pending','error']){
  const x=await seed();x.choose();const f=x.submit(),r=x.requests[0];
  await x.emit('pet_operation',{operation:receipt(r.body,'pending',0)});
  assert.equal(x.w.petUI.world.pet_operation.pocket_slot,0);
  await x.emit('pet_operation',{operation:receipt(r.body,'confirmed',2)});
  assert.equal(x.w.petUI.world.pet_operation.status,'pending');
  if(late==='error')r.reject(Error('network'));else r.resolve(receipt(r.body,'pending',0));await f;
  assert.equal(x.w.petUI.world.pet_operation.pocket_slot,0);
  assert.equal(x.w.petUI.world.pet_operation.status,late==='error'?'unconfirmed':'pending');
  if(late==='pending'){
   await x.emit('pet_operation',{operation:receipt(r.body,'confirmed',2)});assert.equal(x.w.petUI.world.pet_operation.status,'pending');
   await x.emit('pet_operation',{operation:receipt(r.body,'confirmed',0)});assert.equal(x.w.petUI.world.pet_operation.status,'confirmed');
  }
 }
});
test('unknown error refreshes once, never login or re-POST; explicit reject is not reported as submitted',async()=>{
 for(const known of [false,true]){
  const x=await seed();x.choose();const f=x.submit(),r=x.requests[0];r.reject(known?Object.assign(Error('source changed'),{serverRejected:true}):Error('network'));await f;
  assert.equal(x.requests.length,1);assert.equal(x.sources.length,1);assert.equal(x.requests[0].url,'/api/pets/recall');
  assert.equal(x.w.petUI.world.pet_operation?.status,known?undefined:'unconfirmed');
  assert.match(x.$('pet-recall-status').textContent,known?/网关未提交收回/:/收回结果未确认/);
 }
});
test('malformed HTTP fails closed and failed read refresh keeps recovery guidance without retry',async()=>{
 for(const delta of [{kind:'pet_summon'},{active_slot:0},{request_id:'wrong-id'},{pocket_slot:20},{source_generation:8}]){
  const x=await seed();x.choose();const f=x.submit(),r=x.requests[0];r.resolve({...receipt(r.body,'confirmed'),...delta});await f;
  assert.equal(x.w.petUI.world.pet_operation.status,'unconfirmed');assert.equal(x.sources.length,1);assert.equal(x.requests.length,1);
 }
 const x=await seed();let refreshes=0;x.live.refresh=async()=>{refreshes++;throw Error('offline')};x.choose();const f=x.submit();x.requests[0].reject(Error('network'));await f;
 assert.equal(refreshes,1);assert.equal(x.requests.length,1);assert.equal(x.w.petUI.busy,true);assert.match(x.$('pet-recall-status').textContent,/同步未完成/);
});
test('late summon HTTP cannot replace a newer recall receipt',async()=>{
 const x=await seed();x.select();const f=x.w.petUI.submit(),r=x.requests[0];
 const recall={kind:'pet_recall',epoch:x.live.epoch,request_id:'other-recall',active_slot:1,pocket_slot:1,source_generation:9,status:'pending'};
 await x.emit('pet_operation',{operation:recall});
 r.resolve({kind:'pet_summon',epoch:r.body.epoch,request_id:r.body.request_id,active_slot:2,pocket_slot:0,source_generation:7,status:'confirmed'});await f;
 assert.deepEqual(clone(x.w.petUI.world.pet_operation),recall);assert.equal(x.sources.length,0);
});
test('new epoch or stream fences late recall HTTP and events',async()=>{
 for(const newEpoch of [false,true]){
  const x=await seed();x.choose();const stream=x.live.generation,f=x.submit(),r=x.requests[0];x.live.close();
  await x.snapshot({...clone(x.state),epoch:newEpoch?6:5});r.resolve(receipt(r.body,'confirmed'));await f;
  const before=clone(x.w.petUI.world.pet_operation||null);
  await x.emit('pet_operation',{operation:receipt(r.body,'confirmed')},stream);
  if(newEpoch)await x.emit('pet_operation',{epoch:5,operation:receipt(r.body,'confirmed')});
  assert.deepEqual(clone(x.w.petUI.world.pet_operation||null),before);assert.notEqual(x.w.petUI.world.pet_operation?.status,'confirmed');
 }
});
test('same epoch refresh retains in-flight lock and missing receipt becomes unconfirmed with one refresh',async()=>{
 const x=await seed();x.choose();const f=x.submit(),r=x.requests[0];await x.snapshot();
 assert.equal(x.w.petUI.sending,true);assert.equal(x.w.petUI.busy,true);x.choose();await x.submit();assert.equal(x.requests.length,1);
 r.resolve(receipt(r.body,'confirmed'));await f;assert.equal(x.w.petUI.world.pet_operation.status,'unconfirmed');assert.equal(x.sources.length,1);
});
test('existing shared world and local locks block recall',async()=>{
 for(const edit of [x=>x.w.petUI.world.inventory_operation={request_id:'inventory',status:'unconfirmed'},x=>x.w.petUI.world.skill_operation={request_id:'other',status:'pending'},x=>x.w.petUI.world.shop_operation={request_id:'other',status:'pending'},x=>x.w.petUI.world.pickup_pending.a=1,x=>x.w.petUI.world.combat.target='4:8',x=>x.live.pending.add(1),x=>x.w.npcUI.busy=true,x=>x.w.gameplay.busy=true]){
  const x=await seed();edit(x);x.choose();await x.submit();assert.equal(x.requests.length,0);
 }
});
(async()=>{let failures=0;for(const {name,run}of tests){try{await run();console.log('PASS '+name)}catch(e){failures++;console.error('FAIL '+name+': '+e.stack)}}console.log(`T282: ${tests.length-failures}/${tests.length} passed`);if(failures)process.exitCode=1})().catch(e=>{console.error(e);process.exitCode=1});
