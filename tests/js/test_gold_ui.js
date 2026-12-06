'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};const nodes=new Map();
global.document={getElementById(id){if(!nodes.has(id))nodes.set(id,{dataset:{},replaceChildren(){},textContent:''});return nodes.get(id)}};
global.Option=class{};
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'));
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
 const world={player:{entity_id:22,hp:400,max_hp:400,gold:4172224935},pets:{},entities:{},drops:{},pickup_pending:{},inventory:{pocket:{},equipment:{}},inventory_operation:{status:'pending'},skill_operation:null};
 const ui=Object.create(window.GameplayUI.prototype);let posts=0;
 const live=new window.LiveConnection(()=>{},()=>{},()=>{},e=>ui.event(e));live.ready=true;live.epoch=7;live.post=()=>posts++;
 Object.assign(ui,{world,v:{live},fighting:new Set(),log:[],inventory(){},petPocket(){},note(){},inventoryNote(){},attacks:new Map()});
 let id=0;const send=(patch={},stream=live.generation,valid)=>live.event({id:++id,epoch:7,type:'gold',gold:123,...patch},stream,valid);
 const gold=()=>document.getElementById('gold-balance').textContent;
 ui.paint();assert.equal(gold(),'金币 4,172,224,935 GP');
 for(const value of [0,4294967295,123,123,1]){await send({gold:value});assert.equal(world.player.gold,value);assert.equal(gold(),`金币 ${value.toLocaleString('zh-CN')} GP`)}
 const before=JSON.stringify(world);
 for(const value of [-1,4294967296,1.5,NaN,Infinity,null,true,'123'])await send({gold:value});
 for(const epoch of [6,8,undefined])await send({epoch});
 await send({},live.generation-1);await send({},live.generation,()=>false);
 live.ready=false;await send();ui.paint();assert.equal(gold(),'金币等待服务器同步');live.ready=true;
 assert.equal(JSON.stringify(world),before);assert.equal(world.inventory_operation.status,'pending');assert.equal(posts,0);
 await send({type:'phase',phase:'reconnecting'});assert.equal(ui.world,null);assert.equal(gold(),'金币等待服务器同步');
 live.ready=true;live.epoch=8;ui.sync({...world,player:{...world.player,gold:900}});assert.equal(gold(),'金币 900 GP');
 await send({epoch:7,gold:999});assert.equal(ui.world.player.gold,900);
 await send({epoch:8,gold:800});assert.equal(gold(),'金币 800 GP');
 assert.equal(posts,0);console.log('Gold UI: unsigned absolute balances, pending operations unchanged, exact epoch/stream/ready guards and fresh snapshot display passed');
})().catch(e=>{console.error(e);process.exitCode=1});
