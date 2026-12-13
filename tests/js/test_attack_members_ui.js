'use strict';
// T617: real constructor bindings, run/attack/post/sync/event; synthetic authority only.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8');
const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8');
assert.match(html,/<input id="owner-attack" type="checkbox" checked>/);
assert.match(html,/<input id="pets-attack" type="checkbox">/);
const plain=value=>JSON.parse(JSON.stringify(value));
const pet=(slot,generation=10+slot)=>({storage:0,slot,generation,resource:208,hp:50,status:0});
const world=()=>({player:{entity_id:42,hp:10,status:0},pets:{'0:2':pet(2),'0:0':pet(0),'0:1':pet(1)},entities:{'4:176':{key:'4:176',id:176,kind:4,entry_generation:8,resource:197,hp:52,status:0}},combat:{target:null}});
function fixture(owner=true,pets=false){
 const nodes=new Map();
 const node=id=>{if(!nodes.has(id))nodes.set(id,{checked:false,textContent:''});return nodes.get(id)};
 node('owner-attack').checked=owner;node('pets-attack').checked=pets;
 const context={window:{},GAMEPLAY_ASSETS:{},GAME_CATALOG:{monsters:{}},Image:class{},document:{getElementById:node},performance:{now:()=>0},structuredClone};
 vm.createContext(context);vm.runInContext(source,context);
 const UI=context.window.GameplayUI;UI.prototype.paint=function(){};
 const calls=[],live={ready:true,epoch:5,generation:9,post:async(path,data)=>{calls.push({path,...plain(data)});return {sent:true}}};
 const ui=new UI({live},{});ui.world=world();ui.selected='4:176';
 return {ui,live,node,calls};
}
const gate=()=>{let resolve;const promise=new Promise(r=>{resolve=r});return {promise,resolve}};
let count=0;
async function test(name,fn){await fn();count++;console.log('ok '+name)}
(async()=>{
 for(const [owner,pets,actors] of [[true,false,[3]],[true,true,[3,0,1,2]],[false,true,[0,1,2]],[false,false,[]]])await test(`members owner=${owner} pets=${pets}`,async()=>{
  const f=fixture(owner,pets),before=plain(f.ui.world);await f.node('battle-attack').onclick();
  assert.deepEqual(f.calls.map(c=>c.actor),actors);
  for(const call of f.calls){assert.equal(call.path,'/api/attack');assert.equal(call.epoch,5);assert.equal(call.target,'4:176');assert.deepEqual(call.expected_target,{resource:197,entry_generation:8});assert.deepEqual(Object.keys(call).sort(),['path','epoch','target','expected_target','actor',...(call.actor===3?[]:['generation'])].sort());if(call.actor!==3)assert.equal(call.generation,10+call.actor)}
  assert.deepEqual(plain(f.ui.world),before,'no predicted combat/HP outcomes');
  assert.equal(f.ui.busy,false);assert.match(f.node('battle-status').textContent,actors.length?/由服务器决定/:/请选择主人或出战宠物.*未发送/);
 });
 await test('pet-only sparse slot, no owner POST',async()=>{
  const f=fixture(false,true);f.ui.world.pets={'0:2':pet(2),'1:0':{...pet(0),storage:1}};
  await f.ui.attack();assert.deepEqual(f.calls.map(c=>[c.actor,c.generation]),[[2,12]]);
 });
 await test('no active living pets has clear feedback and zero POST',async()=>{
  for(const pets of [{},{'0:0':{...pet(0),hp:0}},{'0:0':{...pet(0),status:1}}]){
   const f=fixture(false,true);f.ui.world.pets=pets;await f.node('battle-attack').onclick();assert.equal(f.calls.length,0);assert.match(f.node('battle-status').textContent,/没有存活的出战宠物.*未发送/);
  }
 });
 await test('unknown generation cannot reuse legacy pet slot',async()=>{
  const f=fixture(false,true);delete f.ui.world.pets['0:0'].generation;
  await assert.rejects(f.ui.attack(),/出战宠物已变化/);assert.equal(f.calls.length,0);
 });
 const changes=[
  ['epoch',f=>f.live.epoch++],['stream',f=>f.live.generation++],['ready',f=>f.live.ready=false],
  ['world',f=>f.ui.world=world()],['selection',f=>f.ui.selected=null],['operation cancellation',f=>f.ui.generation++],
  ['target removed',f=>delete f.ui.world.entities['4:176']],['target resource',f=>f.ui.world.entities['4:176'].resource++],
  ['target entry generation',f=>f.ui.world.entities['4:176'].entry_generation++],['target kind',f=>f.ui.world.entities['4:176'].kind=3],
  ['target death HP',f=>f.ui.world.entities['4:176'].hp=0],['target death status',f=>f.ui.world.entities['4:176'].status=1],
  ['owner death HP',f=>f.ui.world.player.hp=0],['owner death status',f=>f.ui.world.player.status=1],['owner identity',f=>f.ui.world.player.entity_id++],
  ['first pet replaced',f=>f.ui.world.pets['0:0']=pet(0,20)],['last pet replaced',f=>f.ui.world.pets['0:2']=pet(2,20)],
  ['pet removed',f=>delete f.ui.world.pets['0:1']],['pet death HP',f=>f.ui.world.pets['0:0'].hp=0],['pet death status',f=>f.ui.world.pets['0:0'].status=1],
  ['pet resource',f=>f.ui.world.pets['0:0'].resource++],['pet moved storage',f=>f.ui.world.pets['0:0'].storage=1],
  ['pet slot mismatch',f=>f.ui.world.pets['0:0'].slot=1],['owner checkbox',f=>f.node('owner-attack').checked=false],['pets checkbox',f=>f.node('pets-attack').checked=false],
 ];
 for(const [name,change] of changes)await test(`${name} during await stops remaining members`,async()=>{
  const f=fixture(true,true),pending=gate();f.live.post=async(path,data)=>{f.calls.push({path,...plain(data)});await pending.promise;return {sent:true}};
  const result=assert.rejects(f.ui.attack(),/已变化.*后续攻击已取消/);assert.equal(f.calls.length,1);change(f);pending.resolve();await result;assert.equal(f.calls.length,1);
 });
 await test('already-sent pet death stops later pet-only members',async()=>{
  const f=fixture(false,true);f.live.post=async(path,data)=>{f.calls.push(plain(data));f.ui.world.pets['0:0'].hp=0;return {sent:true}};
  await assert.rejects(f.ui.attack(),/出战宠物已变化/);assert.deepEqual(f.calls.map(c=>c.actor),[0]);
 });
 await test('pet-only owner death also cancels remaining members',async()=>{
  const f=fixture(false,true);f.live.post=async(path,data)=>{f.calls.push(plain(data));f.ui.world.player.hp=0;return {sent:true}};
  await assert.rejects(f.ui.attack(),/主人状态已变化/);assert.deepEqual(f.calls.map(c=>c.actor),[0]);
 });
 await test('same target and pet generation ordinary HP updates continue',async()=>{
  const f=fixture(true,true);f.live.post=async(path,data)=>{f.calls.push(plain(data));f.ui.world.entities['4:176']={...f.ui.world.entities['4:176'],hp:51};f.ui.world.pets['0:0']={...f.ui.world.pets['0:0'],hp:49};f.ui.world.player.hp=9;return {sent:true}};
  await f.ui.attack();assert.deepEqual(f.calls.map(c=>c.actor),[3,0,1,2]);
 });
 await test('new pet cannot join a captured member batch',async()=>{
  const f=fixture(false,true);f.ui.world.pets={'0:0':pet(0)};f.live.post=async(path,data)=>{f.calls.push(plain(data));f.ui.world.pets['0:1']=pet(1);return {sent:true}};
  await f.ui.attack();assert.deepEqual(f.calls.map(c=>c.actor),[0]);
 });
 await test('toggle off then back still cancels captured batch',async()=>{
  const f=fixture(true,true),pending=gate();f.live.post=async(path,data)=>{f.calls.push(plain(data));await pending.promise;return {sent:true}};
  const running=f.node('battle-attack').onclick();assert.equal(f.calls.length,1);
  for(const checked of [false,true]){f.node('pets-attack').checked=checked;f.node('pets-attack').onchange()}
  pending.resolve();await running;assert.equal(f.calls.length,1);assert.match(f.node('battle-status').textContent,/后续攻击已取消/);
 });
 await test('death observed before the HTTP reply ends the batch without a connection alarm',async()=>{
  const f=fixture(true,true);
  f.live.post=async(path,data)=>{
   f.calls.push(plain(data));Object.assign(f.ui.world.entities['4:176'],{status:1,hp:0});return {sent:true};
  };
  await f.ui.attack();assert.equal(f.calls.length,1);
  assert.match(f.node('battle-status').textContent,/已死亡，攻击结束/);
 });
 await test('two members sent then a proven stale target rejection does not lock the next fight',async()=>{
  const f=fixture(true,true);
  f.live.post=async(path,data)=>{
   f.calls.push(plain(data));
   if(f.calls.length===3)throw Object.assign(Error('target changed'),{serverRejected:true,attackTargetChanged:true});
   return {sent:true};
  };
  await f.ui.attack();assert.deepEqual(f.calls.map(c=>c.actor),[3,0,1]);
  assert.match(f.node('battle-status').textContent,/已发送 2 .*已取消剩余攻击/);
  assert.equal(f.ui.attackUncertain,null);
  f.ui.world.entities['4:176'].entry_generation++;
  await f.ui.attack();assert.deepEqual(f.calls.slice(3).map(c=>c.actor),[3,0,1,2]);
 });
 await test('target removal and same-key reselect cannot resume old batch',async()=>{
  const f=fixture(true,true);f.live.post=async(path,data)=>{f.calls.push(plain(data));f.ui.event({type:'entity_removed',epoch:5,key:'4:176'});f.ui.world.entities['4:176']=world().entities['4:176'];f.ui.selected='4:176';return {sent:true}};
  await assert.rejects(f.ui.attack(),/会话或目标已变化/);assert.equal(f.calls.length,1);
 });
 await test('HTTP failure surfaces without retry or later member POST',async()=>{
  const f=fixture(true,true);f.live.post=async(path,data)=>{f.calls.push(plain(data));throw Error('发送结果不明')};
  await f.node('battle-attack').onclick();assert.equal(f.calls.length,1);assert.match(f.node('battle-status').textContent,/发送结果不明.*正常退出并重新登录/);assert.ok(f.ui.attackUncertain);
 });
 await test('late response after resync cannot write new UI or clear new busy',async()=>{
  const f=fixture(true,true),pending=gate();f.live.post=async(path,data)=>{f.calls.push(plain(data));await pending.promise;return {sent:true}};
  const running=f.node('battle-attack').onclick();assert.equal(f.calls.length,1);
  f.live.epoch++;f.live.generation++;f.ui.sync(world());f.ui.busy=true;f.node('battle-status').textContent='新会话操作';
  pending.resolve();await running;assert.equal(f.calls.length,1);assert.equal(f.ui.busy,true);assert.equal(f.node('battle-status').textContent,'新会话操作');
 });
 console.log(`T617 attack member UI: ${count} scenarios passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
