'use strict';
// Real pet/pos/sprite and actorDraw methods; synthetic assets, no DOM or network.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const context={window:{},petHeal:null,performance:{now:()=>1000},GAMEPLAY_ASSETS:{},WorldNavigation:{gridToWorld:(x,y)=>({x:x*48,y:y*24})},fetch(){throw Error('HTTP forbidden')},EventSource:class{constructor(){throw Error('SSE forbidden')}}};
vm.createContext(context);
vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),context,{filename:'gameplay-ui.js'});
// Exercise the production fallback contract without booting world-player or a browser.
const playerSource=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');
context.healContext=null;
const bindingsStart=playerSource.indexOf('function petTargetBinding('),bindingsEnd=playerSource.indexOf('\nfunction currentAreaDamageBindings(',bindingsStart);
assert.ok(bindingsStart>=0&&bindingsEnd>bindingsStart);
vm.runInContext(playerSource.slice(bindingsStart,bindingsEnd),context,{filename:'world-player.petBindings.js'});
const start=playerSource.indexOf('function actorDraw('),end=playerSource.indexOf('\nfunction anchor(',start);
assert.ok(start>=0&&end>start);
const actorDraw=playerSource.slice(start,end);
assert.ok(actorDraw,'production actorDraw harness anchor');
vm.runInContext(actorDraw,context,{filename:'world-player.actorDraw.js'});
function setup(slots){
 const calls=[],ui=Object.create(context.window.GameplayUI.prototype),player={pos:{x:91,y:92}},pets=slots.map(slot=>({serverSlot:slot,pos:{x:slot*137,y:slot*211},action:0,direction:0,elapsed:1}));
 ui.v={sim:{player,pets},remoteActors:new Map(),camera:{x:7,y:11}};ui.ctx={drawImage(...args){calls.push(args)}};ui.attacks=new Map();ui.images={};
 ui.world={player:{entity_id:22},pets:{},entities:{}};
 for(let active=0;active<3;active++){
  const resource=401+active,clips={},textures={};
  for(const action of [0,2,5]){const texture=active*10+action;clips[`${action}:0`]={duration:100,steps:[{ms:100,texture}]};textures[texture]={sx:texture,sy:0,w:31,h:41,dx:active+1,dy:active+2}}
  context.GAMEPLAY_ASSETS[resource]={clips,textures};ui.images[resource]={resource,complete:true,naturalWidth:31};
  if(slots.includes(active+1))ui.world.pets[`0:${active}`]={resource,status:active===1?1:0};
 }
 // Only active2 is attacking: wrong combat keys must select a visibly different frame.
 ui.attacks.set('2:22',999);
 Object.assign(context,{sim:ui.v.sim,liveWorld:ui.world,ctx:ui.ctx,camera:ui.v.camera,clips:{pet:{clips:[{action:0,direction:0,duration_ms:100,steps:[{ms:100,tile:0}]}]}},el:()=>({checked:false})});context.window.gameplay=ui;
 return {ui,calls,pets,draw(a){context.actorDraw(a,'pet',{resource:'generic'})}};
}
function permutations(values){if(!values.length)return [[]];return values.flatMap((value,index)=>permutations(values.filter((_,i)=>i!==index)).map(tail=>[value,...tail]))}
let arrangements=0;
for(let mask=0;mask<8;mask++)for(const slots of permutations([1,2,3].filter(slot=>mask&(1<<(slot-1))))){
 arrangements++;const s=setup(slots),{ui,calls,pets}=s;
 for(let active=0;active<3;active++)assert.equal(ui.pos(`${active}:22`),pets.find(a=>a.serverSlot===active+1)?.pos??null,`mask ${mask}, order ${slots}, active ${active}`);
 for(const a of pets){
  const active=a.serverSlot-1,expectedAction=active===1?5:active===2?2:0;
  // Even a deliberately unusable array index must have no influence.
  assert.equal(ui.pet(a,Symbol('ignored index')),true);
  const call=calls.pop();assert.equal(call[0],ui.images[401+active]);assert.equal(call[1],active*10+expectedAction);assert.equal(call[5],a.pos.x+active+1-7);assert.equal(call[6],a.pos.y+active+2-11);
  s.draw(a);assert.equal(calls.length,1);assert.equal(calls.pop()[0].resource,401+active);
 }
 assert.equal(ui.pos('3:22'),ui.v.sim.player.pos);
}
assert.equal(arrangements,16,'all eight subsets and all actor orderings');
const badSlots=[undefined,null,0,-1,4,1.5,NaN,Infinity,-Infinity,'1','2','3',true,{},[]];
for(const slot of badSlots){
 const s=setup([1,2,3]),a=s.pets[1];a.serverSlot=slot;
 assert.equal(s.ui.pet(a,0),true);s.draw(a);assert.equal(s.calls.length,0,`invalid slot ${String(slot)} draws nothing including fallback`);
 assert.equal(s.ui.pos('1:22'),null,'bad slot cannot borrow array index 1');
}
for(const duplicateSlot of [1,2,3]){
 const s=setup([1,2,3]),duplicate={...s.pets[duplicateSlot-1],pos:{x:900,y:901}};s.pets.push(duplicate);
 for(const a of [s.pets[duplicateSlot-1],duplicate]){assert.equal(s.ui.pet(a,0),true);s.draw(a)}
 assert.equal(s.calls.length,0);assert.equal(s.ui.pos(`${duplicateSlot-1}:22`),null,'duplicate motion slot is ambiguous');
 const unaffected=s.pets.find(a=>a.serverSlot!==duplicateSlot);assert.equal(s.ui.pos(`${unaffected.serverSlot-1}:22`),unaffected.pos);s.draw(unaffected);assert.equal(s.calls.length,1);
}
{
 const s=setup([1,3]);delete s.ui.world.pets['0:2'];s.ui.world.pets['1:2']={resource:403,status:0};
 s.draw(s.pets[1]);assert.equal(s.calls.length,0);assert.equal(s.ui.pos('2:22'),null,'pocket pet is not active');
 s.ui.world.pets['0:1']={resource:402,status:0};assert.equal(s.ui.pos('1:22'),null,'world pet without motion actor has no position');
 const detached={...s.pets[0]};assert.equal(s.ui.pet(detached,0),true);s.draw(detached);assert.equal(s.calls.length,0,'unregistered actor cannot impersonate same slot');
 assert.equal(s.ui.pet(null,0),true);assert.equal(s.ui.pet(undefined,0),true);
}
{
 const s=setup([1]);delete s.ui.images[401];assert.equal(s.ui.pet(s.pets[0],0),false,'valid pet with absent image preserves sprite failure');
 s.draw(s.pets[0]);assert.equal(s.calls.pop()[0].resource,'generic','existing valid-actor resource fallback remains');
 s.ui.world=null;context.liveWorld=null;assert.equal(s.ui.pet(s.pets[0],0),null);assert.equal(s.ui.pos('0:22'),null);s.draw(s.pets[0]);assert.equal(s.calls.pop()[0].resource,'generic','no-world demo fallback remains');
}
{
 const {ui}=setup([3]),remote={pos:{x:1200,y:1500}};
 ui.v.remoteActors.set('0:23',{player:remote});ui.world.entities['0:23']={cell:[4,5]};assert.equal(ui.pos('0:23'),remote.pos,'remote simulated position wins');
 ui.world.entities['3:23']={cell:[6,7]};assert.deepEqual(ui.pos('3:23'),{x:288,y:168},'remote grid fallback unchanged');
 ui.world.entities['4:22']={cell:[8,9]};assert.deepEqual(ui.pos('4:22'),{x:384,y:216},'monster with owner numeric id remains remote');
 assert.equal(ui.pos('5:99'),undefined,'missing remote remains undefined');
 for(const key of ['-1:22','0.5:22','NaN:22'])assert.ok(!ui.pos(key),'invalid own pet kind has no position');
 // Own pet absence must not fall through to stale remote representations.
 ui.v.remoteActors.set('0:22',{player:remote});ui.world.entities['0:22']={cell:[4,5]};assert.equal(ui.pos('0:22'),null);
}
console.log('Pet actor slots: all 8 subsets / 16 orders, resource/status/combat keys, invalid/duplicate/missing slots, zero-draw fallback and player/remote paths passed');

// Lazy atlas reads must retain one Image per URL, separate NPC and pet keys
// and let the old map's images go without losing the atlas definitions.
{
 const ui=Object.create(context.window.GameplayUI.prototype),requests=[];
 context.Image=class{set src(v){requests.push(v)}};
 ui.actorAssets={'29':{atlas:'dragon.png'},'npc:29':{atlas:'merchant.png'},'60':{atlas:'dragon.png'}};
 ui.createActorImages();
 assert.equal(Object.keys(ui.images).length,3);
 assert.equal(ui.images[214],undefined);
 assert.deepEqual(requests,[]);
 const first=ui.images[29];
 assert.equal(first,ui.images[29]);
 assert.equal(first,ui.images[60]);
 assert.notEqual(first,ui.images['npc:29']);
 assert.deepEqual(requests,['dragon.png','merchant.png']);
 ui.actorImages.clear();
 assert.notEqual(first,ui.images[29]);
 assert.deepEqual(requests,['dragon.png','merchant.png','dragon.png']);
}
