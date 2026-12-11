'use strict';
// Synthetic DOM/authority only. Replays the pinned pre-fix GameplayUI baseline.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../../..');
const original=require('node:child_process').execFileSync('git',['show','1dc5f096bd1f3801ac7511a0d4fea96c19d4b023:web/gameplay-ui.js'],{cwd:root,encoding:'utf8'});
const oldRemoval="  if(e.type==='entity_removed'&&e.key===this.selected){this.generation++;this.selected=null;w.combat.target=null;this.fighting.clear()}";
const newRemoval="  if(e.type==='entity_removed'){\n   if(e.key===this.selected){this.generation++;this.selected=null}\n   if(e.key===w.combat.target){w.combat.target=null;this.fighting.clear();this.note('战斗目标已离开视野，攻击结束；请选择当前目标。')}\n  }";
const candidate=process.argv.includes('--candidate');
assert.ok(original.includes(oldRemoval),'baseline source changed; review before rerunning');
const source=candidate?original.replace(oldRemoval,newRemoval):original;
const clone=x=>JSON.parse(JSON.stringify(x));
class Element{
 constructor(){this.children=[];this.dataset={};this.style={};this.classList={toggle(){}};this.textContent='';this.checked=false}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this[k]=v}
}
function fixture(){
 const nodes=new Map(),$=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)};
 const calls=[],commands=[],waits=[];let onWait=()=>{};
 const context={window:{},document:{getElementById:$,createElement:()=>new Element()},Image:class{},Option:class extends Element{constructor(text,value){super();this.textContent=text;this.value=value}},crypto,structuredClone,GAMEPLAY_ASSETS:{},GAME_CATALOG:{monsters:{},items:{}},performance:{now:()=>0},setTimeout(fn,ms){waits.push(ms);onWait();fn()},fetch(){throw Error('network forbidden')},EventSource:class{constructor(){throw Error('network forbidden')}}};
 vm.createContext(context);vm.runInContext(source,context);
 const live={ready:true,epoch:7,generation:1,pending:new Set(),motion:new Map([[0,{cell:[10,10],target:[10,10],position_valid:true}]]),refresh:async()=>{},post:async(url,data)=>{calls.push({url,data:clone(data)});return {sent:true}}};
 const view={live,sim:{player:{cell:{x:10,y:10},route:[]}},nav:{walkable:()=>true,find:()=>({status:'ok',path:[{x:10,y:10},{x:11,y:10}]}),findNative:()=>({status:'ok',path:[{},{}]})},command(target){commands.push(clone(target))}};
 const monster=id=>({key:`4:${id}`,id,kind:4,resource:197,entry_generation:id,hp:52,max_hp:52,status:0,cell:[15,10],target:[15,10]});
 const world={player:{hp:22,max_hp:22,entity_id:22,status:0},pets:{'0:0':{storage:0,slot:0,generation:9,resource:208,hp:50,status:0}},pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}},entities:{'4:1':monster(1),'4:2':monster(2)},drops:{4:{id:4,kind:0,item:354,count:1,cell:[10,10],generation:3}},pickup_pending:{},inventory_operation:null,combat:{target:null}};
 $('owner-attack').checked=true;
 const ui=new context.window.GameplayUI(view,{});ui.sync(world);ui.selected='4:1';ui.paint();
 // world-player owns entity projection and invokes GameplayUI after that mutation.
 function event(e){if(e.type==='entity_removed')delete world.entities[e.key];if(e.type==='entity')world.entities[e.entity.key]=e.entity;ui.event({epoch:7,...e})}
 return {ui,world,view,live,calls,commands,waits,$,event,set wait(fn){onWait=fn}};
}
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
const results=[];
async function test(name,fn){const evidence=await fn();results.push({name,status:'passed',...evidence})}
(async()=>{
 await test('D1a removed combat target after selecting another monster',async()=>{
  const f=fixture();f.event({type:'attack_requested',actor:3,target:'4:1'});f.$('monster-list').onchange({target:{value:'4:2'}});f.event({type:'entity_removed',key:'4:1'});
  assert.equal(f.ui.selected,'4:2');assert.equal(f.world.combat.target,candidate?null:'4:1');assert.equal(f.ui.fighting.size,candidate?0:1);assert.equal(Boolean(f.ui.ordinaryPickupBlocked()),!candidate);
  return {defectPresent:!candidate,combatTarget:f.world.combat.target,pickupBlocked:f.ui.ordinaryPickupBlocked(),httpCount:f.calls.length};
 });
 await test('D1b removed inspected target must not clear another active combat target',async()=>{
  const f=fixture();f.event({type:'attack_requested',actor:3,target:'4:1'});f.$('monster-list').onchange({target:{value:'4:2'}});f.event({type:'entity_removed',key:'4:2'});
  assert.equal(f.ui.selected,null);assert.equal(f.world.combat.target,candidate?'4:1':null);assert.equal(f.ui.fighting.size,candidate?1:0);assert.equal(Boolean(f.ui.ordinaryPickupBlocked()),candidate);
  return {defectPresent:!candidate,combatTarget:f.world.combat.target,pickupBlocked:f.ui.ordinaryPickupBlocked(),httpCount:f.calls.length};
 });
 await test('D2 unknown attack response allows same manual attack again',async()=>{
  const f=fixture();f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});throw Error('synthetic unknown HTTP result')};
  await f.$('battle-attack').onclick();assert.equal(f.calls.length,1);assert.equal(f.$('battle-attack').disabled,false);
  await f.$('battle-attack').onclick();assert.equal(f.calls.length,2);assert.deepEqual(f.calls[0],f.calls[1]);
  return {defectPresent:true,attackButtonEnabledAfterUnknown:true,httpCount:f.calls.length,note:f.$('battle-status').textContent};
 });
 await test('D3 pending first member attack disables stop and ignores stop handler',async()=>{
  const f=fixture(),flight=deferred();f.$('pets-attack').checked=true;
  f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});if(f.calls.length===1)await flight.promise;return {sent:true}};
  const pending=f.$('battle-attack').onclick();assert.equal(f.calls.length,1);assert.equal(f.$('battle-stop').disabled,true);
  const generation=f.ui.generation;await f.$('battle-stop').onclick();assert.equal(f.ui.generation,generation);assert.equal(f.calls.length,1);
  flight.resolve();await pending;assert.deepEqual(f.calls.map(x=>x.data.actor),[3,0]);
  return {defectPresent:true,stopDisabledWhileWaiting:true,stopHandlerInvalidatesBatch:false,actorsAfterIgnoredStop:f.calls.map(x=>x.data.actor)};
 });
 await test('ordinary attack sends one reservation per selected member, without frontend path planning',async()=>{
  const f=fixture();f.view.nav.find=()=>{throw Error('unexpected frontend approach')};f.view.nav.findNative=f.view.nav.find;
  await f.$('battle-attack').onclick();assert.equal(f.calls.length,1);assert.equal(f.commands.length,0);assert.equal(f.waits.length,0);
  return {httpCount:1,moveCommands:0,frontendApproach:false,note:f.$('battle-status').textContent};
 });
 await test('pickup unreachable path exits with no asset HTTP',async()=>{
  const f=fixture();f.world.drops[4].cell=[20,10];f.ui.selectDrop('4');f.view.nav.find=()=>({status:'blocked',path:[]});
  await f.$('drop-pickup').onclick();assert.equal(f.calls.length,0);assert.equal(f.ui.busy,false);assert.match(f.$('battle-status').textContent,/无法走到物品旁/);
  return {httpCount:0,note:f.$('battle-status').textContent};
 });
 await test('pickup disappeared during approach exits with no pickup HTTP',async()=>{
  const f=fixture();f.world.drops[4].cell=[20,10];f.ui.selectDrop('4');f.wait=()=>f.event({type:'drop_removed',drop_id:4});
  await f.$('drop-pickup').onclick();assert.equal(f.calls.length,0);assert.equal(f.commands.length,1);assert.equal(f.ui.selectedDrop,null);assert.match(f.$('battle-status').textContent,/物品已离开地面/);
  return {httpCount:0,moveCommands:1,note:f.$('battle-status').textContent};
 });
 await test('pickup cancel while approaching issues no pickup HTTP',async()=>{
  const f=fixture();f.world.drops[4].cell=[20,10];f.ui.selectDrop('4');f.wait=()=>f.$('drop-cancel').onclick();
  await f.$('drop-pickup').onclick();assert.equal(f.calls.length,0);assert.equal(f.commands.length,1);assert.equal(f.ui.selectedDrop,null);
  return {httpCount:0,moveCommands:1,note:f.$('battle-status').textContent};
 });
 await test('authoritative same-target death ends combat',async()=>{
  const f=fixture();f.event({type:'attack_requested',actor:3,target:'4:1'});f.event({type:'entity',entity:{...f.world.entities['4:1'],status:1,hp:0}});
  assert.equal(f.world.combat.target,null);assert.equal(f.ui.fighting.size,0);assert.equal(f.$('battle-attack').disabled,true);
  return {httpCount:0,note:f.$('battle-status').textContent};
 });
 await test('sync clears old monster/drop/pet selections and late attack result',async()=>{
  const f=fixture(),flight=deferred();f.ui.selectDrop('4');f.ui.selectedPet='0:0';f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});return flight.promise};
  const pending=f.$('battle-attack').onclick();const rebuilt=clone(f.world);f.ui.sync(rebuilt);const note=f.$('battle-status').textContent;
  assert.equal(f.ui.selected,null);assert.equal(f.ui.selectedDrop,null);assert.equal(f.ui.selectedDropSnapshot,null);assert.equal(f.ui.selectedPet,null);
  flight.resolve({sent:true});await pending;assert.equal(f.$('battle-status').textContent,note);assert.equal(f.calls.length,1);
  return {httpCount:1,oldSelectionCleared:true,lateResponseIgnored:true};
 });
 console.log(JSON.stringify({task:'T1796',mode:candidate?'in-memory-removal-candidate':'baseline',syntheticOnly:true,network:false,sourceSha256:crypto.createHash('sha256').update(original).digest('hex'),count:results.length,results},null,2));
})().catch(error=>{console.error(error);process.exitCode=1});
