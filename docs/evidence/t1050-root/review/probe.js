'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const file='/Users/jun/Repos/lrmm-web/tests/js/test_quickbar_item_dispatch.js';
const context={require:createRequire(file),__dirname:require('node:path').dirname(file),structuredClone,console};vm.createContext(context);
vm.runInContext(fs.readFileSync(file,'utf8').split('(async()=>{')[0],context);
const owner=vm.runInContext('owner',context),pet=require('/Users/jun/Repos/lrmm-web/tests/js/test_pet_stat_item_ui.js');
(async()=>{
 const results=[];
 for(const status of ['pending','unknown','conflict','unconfirmed']){
  const x=owner();let error=null;const done=x.u.run(()=>x.u.useStat(()=>{x.u.world.inventory_operation={request_id:'other',status};return true}));
  results.push({case:'owner_guard_new_'+status,posts:x.posts.length});for(const p of x.posts)p.resolve({status:'pending',request_id:p.body.request_id});await done;
 }
 {
  const x=owner();let nested;const done=x.u.run(()=>x.u.useStat(()=>{nested=x.u.run(()=>x.u.useStat(()=>true));return true}));assert.equal(x.posts.length,1);x.posts[0].resolve({status:'pending',request_id:x.posts[0].body.request_id});await Promise.all([done,nested]);results.push({case:'owner_synchronous_reentry',posts:x.posts.length});
 }
 {
  const x=pet.setup();x.select();let nested;const done=x.ui.confirm(()=>{nested=x.ui.confirm(()=>true);return true});assert.equal(x.calls.length,1);const q=x.calls[0];x.event(pet.receipt(q.body,'confirmed'));q.resolve({status:'pending'});await Promise.all([done,nested]);assert.equal(x.ui.operation.status,'confirmed');results.push({case:'pet_synchronous_reentry',posts:x.calls.length});
 }
 for(const kind of ['world','stream','epoch','generation']){
  const x=owner();const done=x.u.run(()=>x.u.useStat(()=>true));if(kind==='world')x.u.world=structuredClone(x.u.world);else if(kind==='generation')x.u.generation++;else if(kind==='epoch')x.live.epoch++;else x.live.generation++;
  x.posts[0].resolve({status:'pending',request_id:x.posts[0].body.request_id});await done;assert.equal(x.notes.length,0);results.push({case:'old_owner_http_'+kind,notes:x.notes.length});
 }
 {
  const x=owner();const first=x.u.run(()=>x.u.useStat(()=>true));x.posts[0].reject(Error('synthetic transport unknown'));await first;
  const second=x.u.run(()=>x.u.useStat(()=>true));results.push({case:'owner_transport_unknown_repeat',posts:x.posts.length,busy:x.u.busy,operation:x.u.world.inventory_operation});for(const p of x.posts.slice(1))p.resolve({status:'pending',request_id:p.body.request_id});await second;
 }
 {
  const x=owner();const p=x.u.run(()=>x.u.useStat(()=>true));x.u.generation++;x.posts[0].reject(Error('synthetic old-generation failure'));await p;results.push({case:'owner_late_error_generation',notes:x.notes});
 }
 console.log(JSON.stringify(results,null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
