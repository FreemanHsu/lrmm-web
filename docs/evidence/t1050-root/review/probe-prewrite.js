'use strict';
const fs=require('node:fs'),vm=require('node:vm'),{createRequire}=require('node:module'),assert=require('node:assert/strict');
const file='/Users/jun/Repos/lrmm-web/tests/js/test_quickbar_item_dispatch.js',context={require:createRequire(file),__dirname:require('node:path').dirname(file),structuredClone,console};vm.createContext(context);vm.runInContext(fs.readFileSync(file,'utf8').split('(async()=>{')[0],context);const owner=vm.runInContext('owner',context);
(async()=>{
 const results=[];
 for(const gate of ['questActionUI','equipmentUI','shopSaleUI','storageUI','starterRewardUI']){
  const x=owner();x.sandbox.window[gate]={busy:true};const original=x.u.post;let sent;
  x.u.post=async function(...args){try{return await original.apply(this,args)}catch(e){sent=!!this.statItemFlight?.mayHaveSent;throw e}};
  await assert.rejects(x.u.useStat(()=>true));assert.equal(sent,false);assert.equal(x.u.statItemBusy,false);assert.equal(x.posts.length,0);
  results.push({gate,mayHaveSent:sent,statItemBusy:x.u.statItemBusy,posts:x.posts.length});
 }
 console.log(JSON.stringify(results,null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
