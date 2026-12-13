'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'));
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
 const world={player:{nickname:0},quests:{},quests_snapshot_complete:false};
 const ui=Object.create(window.GameplayUI.prototype);let posts=0,notes=0;
 const live=new window.LiveConnection(()=>{},()=>{},()=>{},e=>ui.event(e));
 live.ready=true;live.epoch=7;live.post=()=>posts++;
 Object.assign(ui,{world,v:{live},generation:0,attacks:new Map(),fighting:new Set(),paint(){},note(){notes++},inventoryNote(){}});
 let id=0;const send=(data,stream=live.generation,valid)=>live.event({id:++id,epoch:7,...data},stream,valid);
 const partial={type:'quests_state',quests:{'161':1,'65535':255,'0':0},complete:false};
 await send(partial);assert.deepEqual(world.quests,partial.quests);assert.equal(world.quests_snapshot_complete,false);
 partial.quests['161']=99;assert.equal(world.quests['161'],1,'incoming mutable objects are not retained');
 await send({type:'quests_state',quests:{'162':2},complete:true});assert.deepEqual(world.quests,{'162':2});assert.equal(world.quests_snapshot_complete,true);
 for(const nickname of [65535,1,1,0]){await send({type:'nickname',nickname});assert.equal(world.player.nickname,nickname)}
 const before=JSON.stringify(world);
 for(const quests of [null,[],{'01':1},{'-1':1},{'65536':1},{'__proto__':null,'bad':1},{'161':256},{'161':-1},{'161':true},{'161':1.5}])await send({type:'quests_state',quests,complete:true});
 for(const complete of [null,0,1,'true',undefined])await send({type:'quests_state',quests:{},complete});
 for(const nickname of [-1,65536,1.5,NaN,Infinity,true,null,'1'])await send({type:'nickname',nickname});
 for(const epoch of [6,8,undefined]){await send({type:'quests_state',epoch,quests:{},complete:false});await send({type:'nickname',epoch,nickname:5})}
 for(const data of [{type:'quests_state',quests:{},complete:false},{type:'nickname',nickname:5}]){
  await send(data,live.generation-1);await send(data,live.generation,()=>false);
  live.ready=false;await send(data);live.ready=true;
 }
 assert.equal(JSON.stringify(world),before);assert.equal(posts,0);assert.equal(notes,0,'state projection never announces reward completion');
 await send({type:'phase',phase:'reconnecting'});assert.equal(ui.world,null);
 live.ready=true;live.epoch=8;ui.sync({player:{nickname:9},quests:{},quests_snapshot_complete:false});
 await send({type:'nickname',nickname:8});assert.equal(ui.world.player.nickname,9);
 await send({type:'quests_state',epoch:8,quests:{},complete:true});assert.equal(ui.world.quests_snapshot_complete,true);
 assert.equal(posts,0);
 console.log('Quest/nickname: absolute server projection, complete barrier, strict epoch/stream, malformed isolation, no requests or reward claims passed');
})().catch(e=>{console.error(e);process.exitCode=1});

{
 const {entries,caption}=require('../../web/quest-journal.js');
 const catalog={1:{group:0,name:'开端',sheet:true},104:{group:1,name:'同名',sheet:true},105:{group:1,name:'同名'},106:{group:1,name:'未接'}};
 const rows=entries({1:2,104:1,105:1,65535:255,0:0},catalog);
 assert.deepEqual(rows.map(r=>r.id),['104','105','1','0','65535']);
 assert.deepEqual(rows.map(r=>r.status),['进行中','进行中','已完成','状态待核对','状态待核对']);
 assert.deepEqual(rows.map(r=>r.category),['一般','一般','世界','其他','其他']);
 assert.deepEqual(rows.map(r=>r.sheet),[true,false,true,false,false]);
 assert.equal(rows.at(-1).title,'未收录任务');
 assert.match(caption('106'),/1000 GP 在本服未启用/);
 assert.match(caption('141',1),/回贝乐/);
 assert.match(caption('141',2),/已完成/);
 assert.match(caption('139'),/消耗 10 张/);
}
