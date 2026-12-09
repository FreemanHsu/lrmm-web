'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const window={},events=[];
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),{window,performance:{now:()=>0},setTimeout,clearTimeout});
(async()=>{
 for(const type of ['quest_action','quest_handoff']){
 events.length=0;
 const live=new window.LiveConnection(()=>{},()=>{},()=>{},e=>events.push(e));
 live.epoch=4;live.generation=7;live.ready=true;
 const state={candidate:null,operation:{kind:'quest_action',request_id:'a',epoch:4,status:'pending'}};
 for(const [id,epoch,generation] of [[1,3,7],[2,5,7],[3,undefined,7],[4,4,6]])await live.event({id,type,epoch,state},generation);
 assert.equal(events.length,0);
 await live.event({id:5,type,epoch:4,state},7);
 assert.equal(events.length,1);assert.equal(events[0].state,state);
 await live.event({id:5,type,epoch:4,state},7);assert.equal(events.length,1);
 live.ready=false;
 await live.event({id:6,type,epoch:4,state},7);assert.equal(events.length,1);
 live.ready=true;live.close();
 await live.event({id:7,type,epoch:4,state},7);assert.equal(events.length,1);
 }
 console.log('PASS quest action/handoff candidates and receipts require current stream/epoch/ready and increasing event ID; synthetic transport only.');
})().catch(e=>{console.error(e);process.exitCode=1});
