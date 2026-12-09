'use strict';
// Production senders, synthetic transport only. Never connect to a gateway.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const pet=require('./test_pet_stat_item_ui.js');
function owner(){
 const posts=[],notes=[],sandbox={window:{},structuredClone,crypto:{randomUUID:()=> 'quick-item-1'}};
 vm.createContext(sandbox);vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),sandbox);
 const u=Object.create(sandbox.window.GameplayUI.prototype),source={slot:0,item:3705,count:2,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 const world={player:{name:'owner',type:0,entity_id:7,hp:10,max_hp:10,stats:[0,0,0,0,0,0,0,0,0,0,10,10,10,20]},inventory:{pocket:{0:source},equipment:{}},consumable_capabilities:{profiles:[{profile_id:'ordinary-character-stat-zero-delay-v1',item:3705,target:3,quantity:1,stat:'mp',stat_index:11,maximum_stat:'max_mp',amount:65535}]},inventory_operation:null};
 const live={ready:true,epoch:1,generation:2,post:(path,body)=>new Promise((resolve,reject)=>posts.push({path,body,resolve,reject}))};
 Object.assign(u,{v:{live},world,generation:3,busy:false,inventorySelection:{source_slot:0,expected:structuredClone(source)},inventoryDestination:null,paint(){},inventoryNote:s=>notes.push(s),note:s=>notes.push(s)});
 return {u,live,posts,notes,sandbox};
}
(async()=>{
 for(const guard of [()=>false,()=>1,()=>{throw Error('changed')},true]){
  const x=owner();await assert.rejects(x.u.useStat(guard));assert.equal(x.posts.length,0);assert.equal(x.u.world.inventory_operation,null);
 }
 const changes=[x=>x.live.epoch++,x=>x.live.generation++,x=>x.live.ready=false,x=>x.u.generation++,x=>x.u.world=structuredClone(x.u.world),x=>x.u.world.player.entity_id++,x=>x.u.world.player.stats[11]++,x=>x.u.world.inventory.pocket[0].count--,x=>x.u.inventorySelection.expected.count--,x=>x.u.world.consumable_capabilities.profiles[0].amount--];
 for(const change of changes){const x=owner();await assert.rejects(x.u.useStat(()=>{change(x);return true}));assert.equal(x.posts.length,0)}
 for(const status of ['pending','unknown','conflict','unconfirmed']){const x=owner();await assert.rejects(x.u.useStat(()=>{x.u.world.inventory_operation={status};return true}));assert.equal(x.posts.length,0,'callback cannot open a competing unresolved operation')}
 {
  const x=owner();let checks=0;const before=structuredClone(x.u.world),p=x.u.run(()=>x.u.useStat(()=>{checks++;return true}));
  assert.equal(checks,1);assert.equal(x.posts.length,1);assert.equal(x.u.busy,true);await x.u.run(()=>x.u.useStat(()=>true));assert.equal(x.posts.length,1);assert.deepEqual(x.u.world,before);
  const q=x.posts[0];assert.equal(q.path,'/api/inventory/use-stat');assert.equal(q.body.epoch,1);assert.equal(q.body.expected.count,2);
  x.u.world.inventory_operation={request_id:q.body.request_id,status:'confirmed'};q.resolve({request_id:q.body.request_id,status:'pending'});await p;assert.equal(x.notes.length,0);assert.equal(x.u.busy,false);
 }
 {
  const x=owner();x.sandbox.window.questActionUI={busy:true};await assert.rejects(x.u.useStat(()=>true));assert.equal(x.posts.length,0,'original shared gate retained');
 }
 for(const guard of [()=>false,()=>1,()=>{throw Error('changed')},true]){
  const x=pet.setup();x.select();assert.equal(await x.ui.confirm(guard),false);assert.equal(x.calls.length,0);assert.equal(x.ui.flight,null);assert.equal(x.ui.operation,null);
 }
 const petChanges=[x=>x.live.epoch++,x=>x.live.generation++,x=>x.live.ready=false,x=>x.ui.world.player.entity_id++,x=>x.ui.world.inventory.pocket[0].count--,x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].resource++,x=>x.ui.world.pets['0:0'].stats[11]++,x=>x.ui.world.pet_consumable_capabilities.profiles[0].amount--,x=>x.shared='other action'];
 for(const change of petChanges){const x=pet.setup();x.select();assert.equal(await x.ui.confirm(()=>{change(x);return true}),false);assert.equal(x.calls.length,0);assert.equal(x.ui.flight,null)}
 {
  const x=pet.setup();x.select();const order=[],paint=x.ui.paint.bind(x.ui),post=x.live.post;
  x.ui.paint=()=>{order.push('paint');return paint()};x.live.post=(...args)=>{order.push('post');return post(...args)};
  const p=x.ui.confirm(()=>{order.push('check');return true});assert.equal(x.calls.length,1);assert.equal(order[order.indexOf('check')+1],'post','no repaint between final guard and dispatch');
  await x.ui.confirm(()=>true);assert.equal(x.calls.length,1);
  const q=x.calls[0];x.event(pet.receipt(q.body,'confirmed'));q.resolve({status:'pending'});await p;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.flight,null);assert.equal(x.refreshes,0);
 }
 for(const kind of ['pending','transport']){
  const x=owner();const pending=x.u.run(()=>x.u.useStat(()=>true)),q=x.posts[0];
  if(kind==='pending')q.resolve({request_id:q.body.request_id,status:'pending'});else q.reject(Error('transport unknown'));
  await pending;assert.equal(x.u.statItemBusy,true);assert.equal(x.u.busy,false);
  await x.u.run(()=>x.u.useStat(()=>true));assert.equal(x.posts.length,1);
  await assert.rejects(x.u.post('/api/inventory/move',{request_id:'other'}));assert.equal(x.posts.length,1);
  const op={kind:'use_stat',request_id:q.body.request_id,source_slot:0,item:structuredClone(q.body.expected),profile_id:'ordinary-character-stat-zero-delay-v1',stat:'mp',stat_index:11,status:'confirmed',observed:{source:true,stat:true,value:20}};
  x.u.world.inventory_operation={...op,request_id:'different'};assert.equal(x.u.statItemBusy,true);
  x.u.world.inventory_operation={...op,observed:{source:true,stat:false,value:null}};assert.equal(x.u.statItemBusy,true);
  x.u.world.inventory_operation=op;assert.equal(x.u.statItemBusy,false);
 }
 {
  const x=owner();x.sandbox.window.questActionUI={busy:true};await assert.rejects(x.u.useStat(()=>true));assert.equal(x.u.statItemBusy,false,'known local prewrite refusal releases token');assert.equal(x.posts.length,0);
 }
 {
  const x=owner();const p=x.u.run(()=>x.u.useStat(()=>true));x.u.generation++;x.posts[0].reject(Error('old generation'));await p;assert.equal(x.notes.length,0,'old generation errors do not reach run note');assert.equal(x.u.statItemBusy,true,'still unresolved same-epoch write');x.live.epoch++;assert.equal(x.u.statItemBusy,false,'new epoch cannot own old lock');
 }
 {
  const x=owner();x.u.world.inventory_operation={request_id:'old',status:'confirmed'};const p=x.u.run(()=>x.u.useStat(()=>true));x.posts[0].reject({serverRejected:true,message:'not submitted'});await p;assert.equal(x.u.statItemBusy,false);
 }
 // Exercise the production delayed senders after the final external callback.
 for(const changed of [231,null]){
  const x=owner();let remaining=0;
  x.u.world.inventory.pocket[0].item=4376;x.u.inventorySelection.expected.item=4376;
  Object.assign(x.u.world.consumable_capabilities.profiles[0],{item:4376,profile_id:'ordinary-character-stat-delayed-v1',amount:20,client_delay_ms:231});
  x.u.consumableDelayRemaining=()=>remaining;
  await assert.rejects(x.u.useStat(()=>{remaining=changed;return true}));assert.equal(x.posts.length,0);
 }
 for(const changed of [231,null,'missing','throws',0]){
  const state=pet.state();state.world.inventory.pocket={0:pet.item(4376,0)};
  state.world.pet_consumable_capabilities.profiles=[{profile_id:'ordinary-own-active-pet-stat-delayed-v1',item:4376,name:'MP药',target:'own_active_pet',quantity:1,stat_index:11,stat:'mp',maximum_stat:'max_mp',amount:20,client_delay_ms:231}];
  let remaining=0;
  const x=pet.setup(state,{runtime:{setTimeout:()=>1,clearTimeout(){}},view:{consumableDelayRemaining:()=>remaining}});
  x.select();const done=x.ui.confirm(()=>{
   if(changed==='missing')delete x.view.consumableDelayRemaining;
   else if(changed==='throws')x.view.consumableDelayRemaining=()=>{throw Error('unknown shared delay')};
   else remaining=changed;
   return true;
  });
  if(changed===0){assert.equal(x.calls.length,1);x.calls[0].resolve({status:'pending'});assert.equal(await done,true)}
  else{
   assert.equal(await done,false);assert.equal(x.calls.length,0);assert.equal(x.ui.flight,null);assert.equal(x.ui.operation,null);
   // Becoming available only repaints; a new explicit confirmation is required.
   x.view.consumableDelayRemaining=()=>0;x.ui.paint();await Promise.resolve();assert.equal(x.calls.length,0);
   const next=x.ui.confirm(()=>true);assert.equal(x.calls.length,1);x.calls[0].resolve({status:'pending'});await next;
  }
 }
 console.log('Delayed final callback: 2 owner and 5 pet cases passed with production classes; no expiry dispatch');
 console.log('Quickbar dispatch: production owner/pet final guard, context/source drift, zero-write rejection, shared locks, one flight and SSE-before-HTTP verified offline');
})().catch(e=>{console.error(e);process.exitCode=1});
