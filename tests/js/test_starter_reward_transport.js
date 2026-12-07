const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const root={},events=[];
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),{window:root,performance:{now:()=>0}});
(async()=>{
 const live=new root.LiveConnection(()=>{},()=>{throw Error('No world updates expected')},()=>{},e=>events.push(e));
 live.epoch=4;live.generation=7;live.ready=false;
 const state={operations:[{original_epoch:2,request_id:'old-intent'}]};
 await live.event({id:1,type:'starter_reward',epoch:4,state},7);
 assert.equal(events.length,1);assert.equal(events[0].state,state);assert.equal(live.epoch,4);assert.equal(live.ready,false);
 for(const [id,epoch,generation] of [[2,3,7],[3,5,7],[4,undefined,7],[5,4,6]]){
  await live.event({id,type:'starter_reward',epoch,state},generation);
 }
 assert.equal(events.length,1);
 await live.event({id:6,type:'phase',epoch:5,phase:'transitioning'},7);
 await live.event({id:7,type:'starter_reward',epoch:5,state},7);
 assert.equal(events.length,3);assert.equal(events[2].type,'starter_reward');assert.equal(live.ready,false);
 assert.equal(live.epoch,5);assert.equal(live.motion.size,0);
 console.log('PASS starter history uses current stream/epoch while world is not ready; no asset projection');
})().catch(e=>{console.error(e);process.exitCode=1});
