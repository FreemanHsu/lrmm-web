'use strict';
// Exercise production hydration + dispatcher + projection + transport offline.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const nodes=new Map(),el=id=>{if(!nodes.has(id))nodes.set(id,{textContent:'',checked:true});return nodes.get(id)};
const noop=()=>{},presentation={reset:noop,select:noop,active:noop};
const context={window:{},performance:{now:()=>0},setTimeout,clearTimeout,el,
 data:{map:'003',label:'测试地图'},worlds:{'003':{}},nav:{},remoteActors:new Map(),
 selfHeal:presentation,selfEvasion:presentation,counter:null,petHeal:null,petHealTarget:null,
 fireball:null,fireballTarget:null,lowFireball:null,effects:presentation,
 avatar:{select:async()=>{},reason:''},applyMapCollision:noop,render:noop,
 soundSettings:noop,liveUI:noop,sim:null,liveWorld:null,live:null,
 N:{gridToWorld:(x,y)=>({x,y}),Simulation:class{
  constructor(){this.player={};this.pets=[]}plan(){}move(){}
 }}};
vm.createContext(context);
for(const file of ['gameplay-ui.js','live-connection.js'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),context);
const source=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');
function section(start,end){const a=source.indexOf(start),b=source.indexOf(end,a);assert.ok(a>=0&&b>a);return source.slice(a,b)}
// Keep the real functions intact; stub only unrelated rendering dependencies.
vm.runInContext(section('function networkStatus(', 'function applyMapCollision(')+section('function liveEvent(', 'live=new window.LiveConnection('),context);
{
 const still={slot:0,generation:0,position_valid:true,cell:[12,12],target:[12,12],motion_revision:8};
 const actor={serverSlot:0,generation:0,cell:{x:12,y:12},motionRevision:8,action:0,route:[]};
 const world={player:{hp:5},combat:{target:null}};
 const label=(patch={},client={},player={},state=world)=>context.ownerPositionLabel(
  {ready:true,motion:new Map([[0,{...still,...patch}]]),...client},{...actor,...player},state);
 assert.equal(label(),'静止位置已确认');
 for(const patch of [{cell:[9,9]},{target:[13,12]},{position_valid:false},{position_valid:undefined}]){
  assert.equal(label(patch),'已停步 · 位置待确认');
 }
 for(const patch of [{generation:7},{motion_revision:9},{slot:1}])assert.equal(label(patch),'位置同步中');
 assert.equal(label({position_requires_resync:true}),'战后位置待核对');
 assert.equal(label({position_requires_resync:true},{},{},{...world,combat:{target:'4:9'}}),'战斗中');
 assert.equal(label({},{},{segment:{}}),'行走中');
 assert.equal(label({},{pending:new Set([0])}),'等待移动回执');
 assert.equal(label({},{movingPost:{},movementUncertain:{}}),'移动发送中');
 assert.equal(label({},{movementUncertain:{}}),'移动结果未明');
 assert.equal(label({},{ready:false}),'位置同步中');
 assert.equal(label({},{},{},{player:{hp:0}}),'等待复活');
}
(async()=>{
 const live=context.live=new context.window.LiveConnection(context.hydrateLive,noop,noop,context.liveEvent);
 const ui=context.window.gameplay=Object.create(context.window.GameplayUI.prototype);
 Object.assign(ui,{v:{live},attacks:new Map(),fighting:new Set(),paint:noop,note:noop,inventoryNote:noop});
 let posts=0;live.post=()=>{posts++;throw Error('HUD must not send requests')};
 const snapshot=(epoch,level)=>({epoch,phase:'online',ready:true,map:'003',delay_ms:0,metrics:[],
  world:{player:{name:'1707120702',entity_id:22,level,stats:Array(14).fill(5)},entities:{},
   clock:{source:'map_entry',server_tick:1,received_ms:0}},
  latest:[{slot:0,cell:[148,156],target:[148,156],budget:0,deadline:1,received_ms:0}]});
 const hud=()=>el('session-status').textContent;
 // Normal HUD shows player information; runtime diagnostics moved to the debug panel in eaa491d.
 const expected=level=>`1707120702 · Lv.${level} · 地图 003`;
 let id=0;
 const growth=level=>({level,free_points:34,base_experience:'1400',next_experience:'2100',stats:Array(14).fill(25)});
 const send=(patch={},stream=live.generation,valid)=>live.event({id:++id,epoch:175,type:'player_growth',actor_kind:3,...patch},stream,valid);
 await live.sync(snapshot(175,6),live.generation);
 assert.equal(hud(),expected(6,175),'first entry renders snapshot level');
 for(const level of [7,8]){await send(growth(level));assert.equal(ui.world.player.level,level);assert.equal(hud(),expected(level,175),'same-epoch growth repaints the existing header')}
 await send({experience:'1900'});assert.equal(ui.world.player.experience,'1900');assert.equal(hud(),expected(8,175),'experience-only update retains level');
 const before=JSON.stringify(ui.world);
 for(const epoch of [174,176,undefined])await send({...growth(99),epoch});
 await send(growth(99),live.generation-1);await send(growth(99),live.generation,()=>false);
 await send({...growth(99),stats:[1]});await send({...growth(99),actor_kind:0});
 live.ready=false;await send(growth(99));live.ready=true;
 assert.equal(JSON.stringify(ui.world),before);assert.equal(hud(),expected(8,175),'rejected events cannot overwrite projected header');
 const oldStream=live.generation;live.close();
 await live.sync(snapshot(177,8),live.generation);assert.equal(hud(),expected(8,177),'re-entry uses fresh epoch and snapshot');
 await send({...growth(99),epoch:177},oldStream);await send(growth(99));
 assert.equal(hud(),expected(8,177),'old stream and previous epoch cannot affect fresh header');
 await send({...growth(9),epoch:177});assert.equal(hud(),expected(9,177));
 assert.equal(posts,0);
 console.log('PASS growth HUD: initial/re-entry snapshot, 6→7→8, experience-only updates, validated projection and epoch/stream/ready isolation; offline synthetic only.');
})().catch(error=>{console.error(error);process.exitCode=1});
