'use strict';
const fs=require('node:fs'),vm=require('node:vm'),{createRequire}=require('node:module');
const file='/Users/jun/Repos/lrmm-web/tests/js/test_quickbar_item_dispatch.js',context={require:createRequire(file),__dirname:require('node:path').dirname(file),structuredClone,console};vm.createContext(context);vm.runInContext(fs.readFileSync(file,'utf8').split('(async()=>{')[0],context);const owner=vm.runInContext('owner',context);
(async()=>{
 const x=owner();x.u.world.inventory_operation={kind:'use_stat',request_id:'previous-confirmed',status:'confirmed'};
 const p=x.u.run(()=>x.u.useStat(()=>true));x.posts[0].reject({serverRejected:true,message:'not submitted'});await p;
 console.log(JSON.stringify({case:'prior_confirmed_then_new_explicit_rejection',posts:x.posts.length,statItemBusy:x.u.statItemBusy,operation:x.u.world.inventory_operation,notes:x.notes},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
