'use strict';
// Real quickbar adapter, shared page gates and owner sender; synthetic DOM/HTTP only.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const setupSource=fs.readFileSync(__dirname+'/test_quickbar_member_item.js','utf8');
const helpers={require,__dirname,structuredClone,TextEncoder,setImmediate};
vm.runInNewContext(setupSource.slice(0,setupSource.indexOf('let count=0;'))+'\nglobalThis.fixture=fixture;',helpers);
const page=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8'),start=page.indexOf('const allocationSharedGate='),end=page.indexOf('window.worldPreview.heroRevivalGate=',start);
const gateCode=page.slice(start,end)+'\n'+['selfEvasionGate','petStatItemGate'].map(name=>page.split('\n').find(line=>line.startsWith('window.worldPreview.'+name+'='))).join('\n');
function fixture(slot=0,id=3704){
 const f=helpers.fixture(slot,id);f.w.combat={target:'4:77'};f.w.pickup_pending={};f.view.live.pending=new Set();f.window.worldPreview={};
 vm.runInNewContext(gateCode,{window:f.window,live:f.view.live,liveWorld:f.w});
 Object.assign(f.view,{selfEvasionGate:f.window.worldPreview.selfEvasionGate,quickbarConsumableGate:f.window.worldPreview.quickbarConsumableGate});
 const posts=[],notes=[],scope={window:f.window,structuredClone,crypto:{randomUUID:()=>`combat-potion-${posts.length+1}`}};
 vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),scope);
 Object.setPrototypeOf(f.game,f.window.GameplayUI.prototype);
 for(const method of ['run','useStat','consumableSelection'])delete f.game[method];
 Object.assign(f.game,{v:{live:f.view.live},paint(){},note:s=>notes.push(s),inventoryNote:s=>notes.push(s)});
 f.view.live.post=(path,body)=>new Promise((resolve,reject)=>posts.push({path,body:structuredClone(body),resolve,reject}));
 return Object.assign(f,{posts,notes,settle(){const r=posts.at(-1);f.w.inventory_operation={kind:'use_stat',request_id:r.body.request_id,source_slot:r.body.source_slot,item:structuredClone(r.body.expected),profile_id:f.profile.profile_id,stat:f.profile.stat,stat_index:f.profile.stat_index,status:'confirmed',observed:{source:true,stat:true,value:f.profile.stat==='hp'?f.w.player.hp:f.w.player.stats[11]}};r.resolve({status:'pending',request_id:r.body.request_id})}});
}
const flush=async()=>{for(let i=0;i<10;i++)await Promise.resolve()};
let count=0;async function test(name,fn){await fn();count++;console.log('PASS '+name)}
(async()=>{
 await test('confirmed ongoing combat permits one owner potion through the real sender; skill/pet gates remain closed',async()=>{
  const f=fixture();f.w.player.hp=f.w.player.stats[10]=17;assert.equal(f.view.quickbarConsumableGate(),'');assert.match(f.view.selfEvasionGate(),/停止移动、战斗/);assert.match(f.window.worldPreview.petStatItemGate(),/停止移动、战斗/);
  const result=f.go();assert.equal(result.ok,true);assert.equal(f.posts.length,1);assert.equal(f.posts[0].path,'/api/inventory/use-stat');assert.equal(f.posts[0].body.expected.item,3704);assert.equal(f.posts[0].body.epoch,3);assert.equal(f.w.combat.target,'4:77');assert.equal(f.game.statItemBusy,true);
  f.go();assert.equal(f.posts.length,1);f.settle();await flush();assert.equal(f.game.statItemBusy,false);assert.equal(f.w.combat.target,'4:77');
 });
 await test('pet medicine and pointer activation never inherit the owner combat exception',async()=>{
  const pet=fixture(1);assert.equal(pet.go().ok,false);assert.equal(pet.posts.length,0);assert.equal(pet.sent().length,0);
  const owner=fixture();assert.equal(owner.go('pointer').ok,false);assert.equal(owner.posts.length,0);
 });
 await test('missing owner gate fails closed instead of silently using a permissive skill callback',()=>{
  const f=fixture();delete f.view.quickbarConsumableGate;f.view.selfEvasionGate=()=>'';assert.equal(f.go().ok,false);assert.equal(f.posts.length,0);
 });
 for(const [name,change]of [
  ['movement ACK pending',f=>f.view.live.pending.add(0)],['movement HTTP in flight',f=>f.view.live.movingPost={epoch:3}],['movement unknown',f=>f.view.live.movementUncertain={epoch:3}],
  ['attack HTTP in flight',f=>f.game.attackFlight={}],['attack unknown',f=>f.game.attackUncertain={epoch:3}],['self effect preview',f=>f.window.selfEvasionUI={busy:true}],
  ['skill selected',f=>f.game.skillPanel.selected=true],['economic pending',f=>f.w.inventory_operation={status:'pending'}],['economic unknown',f=>f.game.statItemFlight={epoch:3,owner:{name:f.w.player.name,type:f.w.player.type,entity_id:f.w.player.entity_id}}],
  ['shop pending',f=>f.window.shopUI={flow:{pending:{}}}],['pickup pending',f=>f.w.pickup_pending['1']={}]
 ])await test(name+' still refuses with zero requests',()=>{const f=fixture();change(f);assert.equal(f.go().ok,false);assert.equal(f.posts.length,0)});
 for(const [name,change]of [
  ['dead owner',f=>{f.w.player.hp=f.w.player.stats[10]=0;f.w.player.status=1}],['no selection',f=>f.choose({...f.selection,mode:'none',actors:[]})],['multiple selected',f=>f.selection.actors.push({slot:1,generation:5})],
  ['new entry',f=>f.selection.entry_generation++],['changed member',f=>f.selection.actors[0].generation++],['empty source',f=>f.w.inventory.pocket[2].count=0],['changed world',f=>f.view.liveWorld=structuredClone(f.w)]
 ])await test(name+' never defaults to owner or bypasses current-source checks',()=>{const f=fixture();change(f);assert.equal(f.go().ok,false);assert.equal(f.posts.length,0)});
 await test('source/HP change during direct selection is refused by the final owner pipeline',async()=>{
  for(const change of [f=>f.w.inventory.pocket[2].count--,f=>{f.w.player.hp=f.w.player.stats[10]=0;f.w.player.status=1}]){const f=fixture();f.hooks.source=()=>change(f);assert.equal(f.go().ok,false);await flush();assert.equal(f.posts.length,0)}
 });
 for(const [name,change]of [['attack flight',f=>f.game.attackFlight={}],['attack unknown',f=>f.game.attackUncertain={epoch:3}],['movement unknown',f=>f.view.live.movementUncertain={epoch:3}],['movement HTTP',f=>f.view.live.movingPost={epoch:3}],['movement ACK',f=>f.view.live.pending.add(0)]])await test(name+' appearing inside game.run paint is refused at final prewrite without self-locking',async()=>{
  const f=fixture();let injected=false;f.game.paint=()=>{if(f.game.busy&&!injected){injected=true;change(f)}};
  f.go();await flush();assert.equal(injected,true);assert.equal(f.posts.length,0);assert.equal(f.game.statItemBusy,false);assert.match(f.notes.join(' '),/未发送请求/);
 });
 await test('delayed owner medicine retains its cooldown and needs another explicit key after expiry',async()=>{
  const f=fixture(0,164);f.delay.remaining[164]=252;assert.equal(f.go().ok,false);assert.equal(f.posts.length,0);f.delay.remaining[164]=0;f.adapter.ui.paint();assert.equal(f.posts.length,0);assert.equal(f.go().ok,true);assert.equal(f.posts.length,1);f.settle();await flush();
 });
 await test('ACK completed movement is not mistaken for a pending request',async()=>{
  const f=fixture();f.view.sim={player:{action:1,route:[{x:2,y:2}]}};assert.equal(f.go().ok,true);assert.equal(f.posts.length,1);f.settle();await flush();
 });
 await test('unknown potion HTTP remains locked and no repeated key resends it',async()=>{
  const f=fixture();assert.equal(f.go().ok,true);f.posts[0].reject(Error('synthetic transport unknown'));await flush();assert.equal(f.game.statItemBusy,true);assert.equal(f.go().ok,false);assert.equal(f.posts.length,1);
 });
 console.log(`${count} owner combat potion groups passed; real production gates/sender with synthetic transport, no service traffic.`);
})().catch(error=>{console.error(error);process.exitCode=1});
