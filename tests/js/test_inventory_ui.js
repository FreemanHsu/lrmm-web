const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};global.crypto={randomUUID:()=> 'intent-1'};
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'));
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
 const u=Object.create(window.GameplayUI.prototype),notes=[];
 Object.assign(u,{v:{live:{epoch:1,ready:true}},generation:1,world:{inventory_operation:null},busy:false,
   inventorySelection:{source_slot:18,expected:{item:3704,count:3}},inventoryDestination:79,
   paint(){},note(s){notes.push(s)},inventoryNote(s){notes.push(s)}});
 for(const method of ['useHp','moveInventory']){
   let resolve;u.post=()=>new Promise(r=>resolve=r);
   const pending=u[method]();u.world.inventory_operation={request_id:'intent-1',status:'confirmed'};
   notes.length=0;resolve({request_id:'intent-1',status:'pending'});await pending;
   assert.equal(notes.length,0,'late HTTP pending must not overwrite SSE confirmation');
 }
 let reject;const pending=u.run(()=>new Promise((_,r)=>reject=r));
 u.v.live.epoch=2;u.world={};u.busy=true;notes.length=0;
 reject(Error('old epoch failure'));await pending;
 assert.equal(notes.length,0,'old failure cannot alter the replacement session');
 assert.equal(u.busy,true,'old finally cannot unlock a newer request');
 const delivered=[],live=new window.LiveConnection(()=>{},()=>{},()=>{},e=>delivered.push(e));
 live.ready=true;live.epoch=2;
 await live.event({id:1,epoch:2,type:'system_message',message_id:5,message:'server message'});
 assert.equal(delivered.length,1,'system messages must reach gameplay UI');
 console.log('Inventory UI: stale HTTP pending/error isolation and server-message routing passed');
})().catch(e=>{console.error(e);process.exitCode=1});
