'use strict';
// Synthetic transport only; exercise the production connection module.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),window={};
vm.runInNewContext(fs.readFileSync(path.join(root,'web/live-connection.js'),'utf8'),{window,performance,setTimeout,clearTimeout});
(async()=>{
 const received=[];
 const live=new window.LiveConnection(()=>{},()=>{},()=>{},e=>{if(e.type==='update')received.push({id:e.id,pending:[...live.pending],revision:live.motion.get(e.slot).motion_revision})});
 await live.sync({epoch:276,ready:true,phase:'online',metrics:[],world:{clock:{source:'map_entry',server_tick:1,received_ms:0}},latest:[{slot:0,generation:0,motion_revision:0,cell:[10,10],target:[10,10]}]},live.generation);
 live.post=async()=>({synthetic:true});await live.move([[11,10]]);
 const event={type:'update',id:1,epoch:276,slot:0,generation:0,motion_revision:1,cell:[10,10],target:[11,10]};
 await live.event({...event,epoch:275});assert.equal(received.length,0);assert.equal(live.pending.size,1);
 await live.event({...event,id:2,generation:1});assert.equal(received.length,0);assert.equal(live.pending.size,1);
 await live.event({...event,id:3});assert.deepEqual(received,[{id:3,pending:[],revision:1}]);
 await live.event({...event,id:4});assert.equal(received.length,1,'stale revision does not emit a repaint event');
 live.close();await live.event({...event,id:5,motion_revision:2});assert.equal(received.length,1,'closed connection does not emit update');
 console.log('PASS current ACK notifies after pending removal; old epoch/generation/revision and closed connection do not notify. Synthetic only.');
})().catch(e=>{console.error(e);process.exitCode=1});
