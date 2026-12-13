'use strict';
// Real GameplayUI constructor/bindings; synthetic DOM and transport, no network.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const source=fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8');
const clone=x=>JSON.parse(JSON.stringify(x));
class Element{
 constructor(){this.children=[];this.dataset={};this.style={};this.classList={toggle(){}};this.textContent='';this.checked=false}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this[k]=v}
}
const marker='lrmm.attack-pending.1707.v1';
function storage(){const values=new Map();return {values,getItem:key=>values.get(key)??null,setItem:(key,value)=>values.set(key,value),removeItem:key=>values.delete(key)}}
function fixture(sessionStorage=storage()){
 const nodes=new Map(),$=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)};
 const calls=[],commands=[],waits=[];let onWait=()=>{};
 const context={window:{sessionStorage},document:{getElementById:$,createElement:()=>new Element()},Image:class{},Option:class extends Element{constructor(text,value){super();this.textContent=text;this.value=value}},crypto,structuredClone,GAMEPLAY_ASSETS:{},GAME_CATALOG:{monsters:{},items:{}},performance:{now:()=>0},setTimeout(fn,ms){waits.push(ms);onWait();fn()},fetch(){throw Error('network forbidden')},EventSource:class{constructor(){throw Error('network forbidden')}}};
 vm.createContext(context);vm.runInContext(source,context);
 const live={ready:true,epoch:7,generation:1,pending:new Set(),motion:new Map([[0,{cell:[10,10],target:[10,10],position_valid:true}]]),refresh:async()=>{},post:async(url,data)=>{calls.push({url,data:clone(data)});return {sent:true}}};
 const view={live,sim:{player:{cell:{x:10,y:10},route:[]}},nav:{walkable:()=>true,find:()=>({status:'ok',path:[{x:10,y:10},{x:11,y:10}]}),findNative:()=>({status:'ok',path:[{},{}]})},command(target){commands.push(clone(target))}};
 const monster=id=>({key:`4:${id}`,id,kind:4,resource:197,entry_generation:id,hp:52,max_hp:52,status:0,cell:[15,10],target:[15,10]});
 const world={player:{hp:22,max_hp:22,entity_id:22,status:0},pets:{'0:0':{storage:0,slot:0,generation:9,resource:208,hp:50,status:0}},pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}},entities:{'4:1':monster(1),'4:2':monster(2)},drops:{4:{id:4,kind:0,item:354,count:1,cell:[10,10],generation:3}},pickup_pending:{},inventory_operation:null,combat:{target:null}};
 $('owner-attack').checked=true;
 const ui=new context.window.GameplayUI(view,{});ui.sync(world);ui.selected='4:1';ui.paint();
 // world-player owns entity projection and invokes GameplayUI after that mutation.
 function event(e){if(e.type==='entity_removed')delete world.entities[e.key];if(e.type==='entity')world.entities[e.entity.key]=e.entity;ui.event({epoch:7,...e})}
 return {ui,world,view,live,calls,commands,waits,$,event,context,sessionStorage,set wait(fn){onWait=fn}};
}
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
let count=0;
async function test(name,fn){await fn();count++;console.log('PASS '+name)}
function waiting(f){const gate=deferred();f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});await gate.promise;return {sent:true}};return gate}
(async()=>{
 await test('removed active target clears combat despite inspecting another target',async()=>{
  const f=fixture();f.event({type:'attack_requested',actor:3,target:'4:1'});f.$('monster-list').onchange({target:{value:'4:2'}});f.event({type:'entity_removed',key:'4:1'});
  assert.equal(f.ui.selected,'4:2');assert.equal(f.world.combat.target,null);assert.equal(f.ui.fighting.size,0);assert.equal(f.ui.ordinaryPickupBlocked(),'');assert.equal(f.calls.length,0);
 });
 await test('removed inspected target cannot clear another active target',async()=>{
  const f=fixture();f.event({type:'attack_requested',actor:3,target:'4:1'});f.$('monster-list').onchange({target:{value:'4:2'}});f.event({type:'entity_removed',key:'4:2'});
  assert.equal(f.ui.selected,null);assert.equal(f.world.combat.target,'4:1');assert.equal(f.ui.fighting.size,1);assert.match(f.ui.ordinaryPickupBlocked(),/停止战斗/);
 });
 await test('removal does not manufacture death or alter unrelated health',async()=>{
  const f=fixture(),before=clone(f.world.player);f.event({type:'attack_requested',actor:3,target:'4:1'});f.event({type:'entity_removed',key:'4:1'});
  assert.equal(f.ui.selected,null);assert.equal(f.world.combat.target,null);assert.deepEqual(f.world.player,before);assert.equal(f.ui.log.length,0);assert.equal(f.calls.length,0);
 });
 await test('out of sight pet hits stay in the log without reselecting the target',async()=>{
  const f=fixture();
  f.event({type:'attack_requested',actor:0,target:'4:1'});
  f.event({type:'entity_removed',key:'4:1'});
  const note=f.$('battle-status').textContent;
  assert.match(note,/仍可能收到战斗结果/);
  assert.doesNotMatch(note,/攻击结束|已死亡/);
  f.$('monster-list').onchange({target:{value:'4:2'}});
  f.event({type:'combat',source:'0:22',target:'4:1',damage:37});
  assert.equal(f.ui.log.at(-1),'宠物 1 → 视野外的怪物：-37');
  assert.equal(f.ui.selected,'4:2');assert.equal(f.world.combat.target,null);
  assert.equal(f.world.entities['4:2'].hp,52);assert.equal(f.calls.length,0);
 });
 await test('unknown HTTP blocks second normal attack and stop until new epoch',async()=>{
  const f=fixture();f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});throw Error('unknown result')};
  await f.$('battle-attack').onclick();assert.ok(f.ui.attackUncertain);assert.equal(f.$('battle-attack').disabled,true);assert.equal(f.$('battle-stop').disabled,true);
  await f.$('battle-attack').onclick();await f.$('battle-stop').onclick();assert.equal(f.calls.length,1);assert.match(f.$('battle-status').textContent,/正常退出并重新登录/);
  f.ui.selectDrop('4');assert.equal(f.$('drop-pickup').disabled,true);await assert.rejects(f.ui.pickup(),/结果待核对/);assert.equal(f.commands.length,0);await assert.rejects(f.ui.post('/api/stop',{}),/结果待核对/);assert.equal(f.calls.length,1);
 });
 await test('target reselection and event hints never release unknown HTTP lock',async()=>{
  const f=fixture();f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});throw Error('unknown')};await f.$('battle-attack').onclick();
  f.$('monster-list').onchange({target:{value:'4:2'}});f.event({type:'attack_requested',actor:3,target:'4:1'});f.event({type:'attack_stopped'});f.event({type:'entity_removed',key:'4:1'});
  await f.$('battle-attack').onclick();assert.equal(f.calls.length,1);assert.ok(f.ui.attackUncertain);
 });
 await test('known rejection permits deliberate retry without resubmitting automatically',async()=>{
  const f=fixture();f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});throw Object.assign(Error('rejected'),{serverRejected:true})};
  await f.$('battle-attack').onclick();assert.equal(f.ui.attackUncertain,null);assert.equal(f.$('battle-attack').disabled,false);assert.equal(f.calls.length,1);
  await f.$('battle-attack').onclick();assert.equal(f.calls.length,2);
 });
 await test('local pre-dispatch gate failure does not create an unknown lock',async()=>{
  const f=fixture();f.context.window.growthUI={busy:true};await f.$('battle-attack').onclick();assert.equal(f.calls.length,0);assert.equal(f.ui.attackUncertain,null);f.context.window.growthUI.busy=false;
  await f.$('battle-attack').onclick();assert.equal(f.calls.length,1);
 });
 await test('second-member unknown retains first send and prevents later member',async()=>{
  const f=fixture();f.$('pets-attack').checked=true;f.world.pets['0:1']={...f.world.pets['0:0'],slot:1,generation:10};
  f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});if(f.calls.length===2)throw Error('unknown pet');return {sent:true}};
  await f.$('battle-attack').onclick();assert.deepEqual(f.calls.map(c=>c.data.actor),[3,0]);assert.equal(f.ui.attackUncertain.actor,0);
  await f.$('battle-attack').onclick();assert.equal(f.calls.length,2);
 });
 await test('known later rejection permits explicit stop of earlier sent member',async()=>{
  const f=fixture();f.$('pets-attack').checked=true;f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});if(f.calls.length===2)throw Object.assign(Error('rejected'),{serverRejected:true});return {sent:true}};
  await f.$('battle-attack').onclick();assert.equal(f.ui.attackUncertain,null);await f.$('battle-stop').onclick();assert.deepEqual(f.calls.map(c=>c.url),['/api/attack','/api/attack','/api/stop']);
 });
 await test('stop during first pending request cancels future members, not the submitted one',async()=>{
  const f=fixture();f.$('pets-attack').checked=true;const gate=waiting(f),pending=f.$('battle-attack').onclick();
  assert.equal(f.$('battle-stop').disabled,false);assert.equal(f.$('battle-stop').textContent,'取消后续攻击');await f.$('battle-stop').onclick();await f.$('battle-stop').onclick();assert.equal(f.calls.length,1);
  gate.resolve();await pending;assert.deepEqual(f.calls.map(c=>c.data.actor),[3]);assert.equal(f.ui.attackFlight,null);assert.equal(f.$('battle-stop').textContent,'停止攻击');assert.match(f.$('battle-status').textContent,/已取消后续攻击/);
  await f.$('battle-stop').onclick();assert.deepEqual(f.calls.map(c=>c.url),['/api/attack','/api/stop']);
 });
 await test('cancel then unknown result sends neither later attack nor blind stop',async()=>{
  const f=fixture();f.$('pets-attack').checked=true;const gate=waiting(f),pending=f.$('battle-attack').onclick();await f.$('battle-stop').onclick();gate.reject(Error('unknown'));
  await pending;assert.equal(f.calls.length,1);assert.ok(f.ui.attackUncertain);await f.$('battle-stop').onclick();assert.equal(f.calls.length,1);
 });
 await test('cancel does not bypass unrelated busy operation gate',async()=>{
  const f=fixture();f.ui.busy=true;f.ui.paint();assert.equal(f.$('battle-stop').disabled,true);await f.$('battle-stop').onclick();assert.equal(f.calls.length,0);
 });
 await test('phase clear and same-epoch snapshot keep unknown without replay',async()=>{
  const f=fixture();f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});throw Error('unknown')};await f.$('battle-attack').onclick();
  f.live.ready=false;f.ui.clear();assert.ok(f.ui.attackUncertain);f.live.ready=true;const fresh=clone(f.world);fresh.combat.target='4:1';f.ui.sync(fresh);
  assert.ok(f.ui.attackUncertain);assert.equal(f.ui.selected,null);assert.equal(f.world.combat.target,null);assert.equal(f.ui.world.combat.target,'4:1');assert.equal(f.calls.length,1);assert.match(f.ui.ordinaryPickupBlocked(),/结果待核对/);
 });
 for(const outcome of ['success','unknown'])await test('same-epoch snapshot before pending '+outcome+' cannot release lock early',async()=>{
  const f=fixture(),gate=waiting(f),pending=f.$('battle-attack').onclick();f.live.generation++;f.ui.sync(clone(f.world));assert.ok(f.ui.attackUncertain);assert.equal(f.ui.attackFlight,null);
  const note=f.$('battle-status').textContent;f.ui.selected='4:1';await f.$('battle-attack').onclick();assert.equal(f.calls.length,1);
  if(outcome==='success')gate.resolve();else gate.reject(Error('old unknown'));await pending;assert.ok(f.ui.attackUncertain);assert.equal(f.calls.length,1);
  f.ui.sync(clone(f.world));assert.ok(f.ui.attackUncertain);assert.equal(f.ui.selected,null);assert.equal(f.calls.length,1);
 });
 await test('new epoch snapshot retires old pending flight; old error cannot lock new UI',async()=>{
  const f=fixture(),gate=waiting(f),pending=f.$('battle-attack').onclick();f.live.epoch++;f.live.generation++;f.ui.sync(clone(f.world));assert.equal(f.ui.attackUncertain,null);
  f.ui.busy=true;f.$('battle-status').textContent='new operation';gate.reject(Error('old unknown'));await pending;assert.equal(f.ui.busy,true);assert.equal(f.$('battle-status').textContent,'new operation');assert.equal(f.ui.attackUncertain,null);
 });
 await test('new-epoch snapshot allows a new explicit selection and request',async()=>{
  const f=fixture();f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});if(f.calls.length===1)throw Error('unknown');return {sent:true}};
  await f.$('battle-attack').onclick();f.live.epoch++;f.ui.sync(clone(f.world));assert.equal(f.calls.length,1);f.$('monster-list').onchange({target:{value:'4:2'}});await f.$('battle-attack').onclick();assert.equal(f.calls.length,2);assert.equal(f.calls[1].data.target,'4:2');
 });
 await test('minimal epoch marker is written before dispatch and cleared on explicit sent',async()=>{
  const f=fixture();f.live.post=async(url,data)=>{assert.deepEqual([...f.sessionStorage.values],[[marker,'7']]);f.calls.push({url,data:clone(data)});return {sent:true}};
  await f.$('battle-attack').onclick();assert.equal(f.calls.length,1);assert.equal(f.sessionStorage.getItem(marker),null);assert.equal(f.ui.attackUncertain,null);
 });
 await test('explicit pre-send rejection clears marker, malformed success keeps it',async()=>{
  const f=fixture();f.live.post=async()=>{throw Object.assign(Error('rejected'),{serverRejected:true})};await f.$('battle-attack').onclick();assert.equal(f.sessionStorage.getItem(marker),null);
  f.live.post=async()=>({});await f.$('battle-attack').onclick();assert.equal(f.sessionStorage.getItem(marker),'7');assert.ok(f.ui.attackUncertain);assert.match(f.$('battle-status').textContent,/回执不完整/);
 });
 await test('hard reload reads same-epoch pending marker and cannot resend',async()=>{
  const store=storage(),f=fixture(store);f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});throw Error('unknown')};await f.$('battle-attack').onclick();assert.equal(store.getItem(marker),'7');
  const reloaded=fixture(store);assert.ok(reloaded.ui.attackUncertain);await reloaded.$('battle-attack').onclick();await reloaded.$('battle-stop').onclick();assert.equal(reloaded.calls.length,0);
  reloaded.ui.sync(clone(reloaded.world));assert.ok(reloaded.ui.attackUncertain);assert.equal(store.getItem(marker),'7');reloaded.live.epoch++;reloaded.ui.sync(clone(reloaded.world));assert.equal(reloaded.ui.attackUncertain,null);assert.equal(store.getItem(marker),null);assert.equal(reloaded.calls.length,0);
 });
 await test('unknown fetch may precede delayed gateway write; repeated same-epoch reads stay locked',async()=>{
  const f=fixture();f.live.post=async(url,data)=>{f.calls.push({url,data:clone(data)});throw Error('transport ended before gateway handled request')};await f.$('battle-attack').onclick();
  for(let i=0;i<3;i++){f.ui.sync(clone(f.world));f.ui.selected='4:1';await f.$('battle-attack').onclick()}
  f.event({type:'attack_requested',actor:3,target:'4:1'});await f.$('battle-stop').onclick();assert.equal(f.calls.length,1);assert.ok(f.ui.attackUncertain);assert.equal(f.sessionStorage.getItem(marker),'7');
 });
 for(const store of [null,{getItem(){return null},setItem(){throw Error('quota')},removeItem(){}}])await test('unavailable storage retains page lock and warns before reload',async()=>{
  const f=fixture(store);f.live.post=async(url,data)=>{assert.match(f.$('battle-status').textContent,/刷新前请先正常退出/);f.calls.push({url,data:clone(data)});throw Error('unknown')};
  await f.$('battle-attack').onclick();assert.ok(f.ui.attackUncertain);assert.equal(f.ui.attackStorageAvailable,false);assert.match(f.$('battle-status').textContent,/刷新前请先正常退出/);f.ui.sync(clone(f.world));await f.$('battle-attack').onclick();assert.equal(f.calls.length,1);
 });
 await test('late old success cannot erase a newer epoch pending marker or unlock its unknown',async()=>{
  const f=fixture(),old=waiting(f),pending=f.$('battle-attack').onclick();f.live.epoch++;f.live.generation++;f.ui.sync(clone(f.world));f.ui.selected='4:2';const next=waiting(f),running=f.$('battle-attack').onclick();assert.equal(f.sessionStorage.getItem(marker),'8');
  old.resolve();await pending;assert.equal(f.sessionStorage.getItem(marker),'8');next.reject(Error('new unknown'));await running;assert.equal(f.ui.attackUncertain.epoch,8);assert.equal(f.sessionStorage.getItem(marker),'8');assert.equal(f.calls.length,2);
 });
 console.log(`Daily combat safety: ${count} synthetic groups passed; zero real network`);
})().catch(error=>{console.error(error);process.exitCode=1});
