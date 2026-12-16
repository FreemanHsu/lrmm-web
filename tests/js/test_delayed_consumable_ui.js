'use strict';
// Offline synthetic capabilities use T846 values; no server or original client run.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let now=1000,nextTimer=0,paints=0,uuid=0;
const timers=new Map(),listeners=new Map();
const sandbox={window:{addEventListener:(name,fn)=>listeners.set(name,fn)},performance:{now:()=>now},structuredClone,
 crypto:{randomUUID:()=>`delay-${++uuid}`},
 setTimeout:(fn,ms)=>{const id=++nextTimer;timers.set(id,{fn,ms,due:now+ms});return id},clearTimeout:id=>timers.delete(id)};
vm.createContext(sandbox);vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),sandbox);
const proto=sandbox.window.GameplayUI.prototype;
const item=(id=299,slot=3)=>({slot,item:id,count:2,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const profile=(id=299)=>({profile_id:'ordinary-character-stat-delayed-v1',item:id,target:3,quantity:1,stat:'hp',stat_index:10,maximum_stat:'max_hp',amount:id===299?5:10,client_delay_ms:id===299?105:210});
const state=(rows={},extra={})=>({profile_id:'same-item-client-delay-v1',epoch:1,blocked_ms:0,capacity_remaining_ms:0,remaining_ms:rows,...extra});
function world(){return {player:{entity_id:7,hp:10,max_hp:10,stats:[0,0,0,0,0,0,0,0,0,0,10,0,10,100]},inventory:{pocket:{3:item(),4:item(299,4),5:item(301,5)},equipment:{}},consumable_capabilities:{profiles:[profile(),profile(301)]},consumable_delay_state:state(),entities:{},drops:{},pets:{},pickup_pending:{},inventory_operation:null}}
function fixture(){
 const u=Object.create(proto),notes=[],posts=[],button={};
 Object.assign(u,{v:{live:{epoch:1,generation:10,ready:true}},world:world(),generation:1,attacks:new Map(),fighting:new Set(),hits:[],log:[],inventorySelection:{source_slot:3,expected:item()},inventoryDestination:null,
  note:s=>notes.push(s),inventoryNote:s=>notes.push(s),
  paint(){paints++;this.paintConsumableDelay(button,this.consumableSelection(true),!!this.world&&this.v.live.ready,!this.world?.inventory_operation?.prior_session&&['pending','unknown','conflict','unconfirmed'].includes(this.world?.inventory_operation?.status))},
  post:async(path,body)=>{posts.push({path,body});return {status:'pending',request_id:body.request_id}}
 });
 u.installConsumableDelayLifecycle();u.receiveConsumableDelay(u.world.consumable_delay_state);
 return {u,notes,posts,button};
}
function choose(u,slot){u.inventorySelection={source_slot:slot,expected:structuredClone(u.world.inventory.pocket[slot])};u.paint()}
function tick(ms){now+=ms;for(const [id,t] of [...timers])if(t.due<=now){timers.delete(id);t.fn()}}
function stop(u){u.resetConsumableDelay();assert.equal(timers.size,0)}
(async()=>{
 let {u,posts,button,notes}=fixture();
 u.itemName=()=>'普通药';
 u.selectInventory(3);u.selectInventory(3);
 assert.match(notes.at(-1),/点「使用1件」.*满值仍消耗.*双击不会用药/);
 assert.equal(posts.length,0);
 u.receiveConsumableDelay(state({'299':106}));u.paint();
 assert.equal(u.consumableSelection(),null);assert.equal(button.disabled,true);assert.match(button.title,/105.*跨背包槽/);assert.match(button.textContent,/106/);
 const firstTimer=u.consumableDelayTimer;for(let i=0;i<20;i++)u.paint();assert.equal(timers.size,1);assert.equal(u.consumableDelayTimer,firstTimer,'unrelated paints do not postpone expiry');
 choose(u,4);assert.equal(u.consumableSelection(),null,'same ID in another slot shares delay');assert.equal(timers.size,1);
 choose(u,5);assert.ok(u.consumableSelection(),'different HP item is independent');assert.equal(timers.size,0);
 choose(u,3);await assert.rejects(()=>u.useStat());assert.equal(posts.length,0);
 const assets=JSON.stringify(u.world);tick(105);assert.equal(u.consumableSelection(),null,'original elapsed ==105 remains blocked by received remaining106');
 tick(1);assert.ok(u.consumableSelection());assert.equal(button.disabled,false);assert.equal(timers.size,0);assert.equal(posts.length,0,'expiry sends nothing');assert.equal(JSON.stringify(u.world),assets,'expiry does not change assets or receipts');
 await u.useStat();assert.equal(posts.length,1);assert.equal(posts[0].path,'/api/inventory/use-stat');assert.deepEqual(Object.keys(posts[0].body).sort(),['expected','request_id','source_slot']);assert.match(notes.at(-1),/服务器HP和数量/);assert.equal(JSON.stringify(u.world),assets);
 for(const status of ['pending','unknown','unconfirmed','conflict']){
  u.world.inventory_operation={kind:'use_stat',status,request_id:'pending-old'};u.receiveConsumableDelay(state({'299':106}));u.paint();tick(106);
  assert.equal(button.disabled,true,`${status} stays locked after timer`);await assert.rejects(()=>u.useStat());assert.equal(posts.length,1);assert.equal(u.world.inventory_operation.status,status);
 }
 u.world.inventory_operation=null;
 u.receiveConsumableDelay(state({'301':211},{capacity_remaining_ms:33,blocked_ms:12}));u.paint();assert.equal(u.consumableDelayRemaining(profile()),33);tick(33);assert.equal(button.disabled,false,'capacity waits even for another ID but only until capacity available');
 u.receiveConsumableDelay(state({},{blocked_ms:967}));u.paint();assert.equal(timers.size,1);u.cancelInventoryPreview();assert.equal(timers.size,0);assert.equal(posts.length,1);tick(100);choose(u,3);assert.equal(u.consumableDelayRemaining(profile()),867,'cancel does not erase same-session remaining time');stop(u);

 // Production LiveConnection hydrates while ready=false, then marks ready.
 ({u,button}=fixture());u.v.live.ready=false;u.sync(world());choose(u,3);assert.equal(button.disabled,true);assert.ok(u.consumableDelay);u.v.live.ready=true;u.paint();assert.equal(button.disabled,false);stop(u);

 // Invalid advertised capabilities fail closed, including absence/unknown family.
 for(const edit of [p=>delete p.client_delay_ms,p=>p.client_delay_ms=104,p=>p.client_delay_ms=967,p=>p.client_delay_ms=true,p=>p.client_delay_ms=105.5,p=>p.profile_id='bad',p=>delete p.profile_id,p=>p.maximum_stat='max_mp',p=>p.amount=0,p=>p.target=0,p=>p.stat_index=11]){
  ({u}=fixture());edit(u.world.consumable_capabilities.profiles[0]);assert.equal(u.consumableSelection(),null);stop(u);
 }
 ({u}=fixture());u.world.consumable_capabilities.profiles.push(profile());assert.equal(u.consumableSelection(),null);u.world.consumable_capabilities.profiles={};assert.equal(u.consumableSelection(),null);stop(u);
 ({u}=fixture());u.world.inventory.pocket[3].count--;assert.equal(u.consumableSelection(),null,'changed source invalidates preview');stop(u);

 for(const invalid of [undefined,null,{},state({}, {epoch:0}),state({}, {epoch:'1'}),state({}, {profile_id:'bad'}),state({}, {blocked_ms:-1}),state({}, {capacity_remaining_ms:968}),state({}, {blocked_ms:0.1}),state({}, {capacity_remaining_ms:true}),state({'0299':1}),state({'0':1}),state({'65536':1}),state({'299':-1}),state({'299':true}),state({'299':968}),state({'299':0.5}),state([]),state(Object.fromEntries(Array.from({length:21},(_,i)=>[i+1,1])))]){
  ({u,button}=fixture());u.receiveConsumableDelay(state({'299':106}));u.paint();assert.equal(timers.size,1);u.receiveConsumableDelay(invalid);u.paint();assert.equal(u.consumableSelection(),null);assert.equal(button.disabled,true);assert.match(button.textContent,/同步/);stop(u);
 }

 // Lifecycle, replacement epoch/stream, stale events, immutable reception anchor.
 ({u,button}=fixture());const incoming=state({'299':106});u.event({type:'consumable_delay_state',epoch:1,state:incoming});incoming.remaining_ms['299']=0;assert.equal(u.consumableDelayRemaining(profile()),106);
 assert.equal(u.world.consumable_delay_state.remaining_ms['299'],106,'SSE snapshot is a separate authoritative copy');
 u.event({type:'consumable_delay_state',epoch:0,state:state()});assert.equal(u.consumableDelayRemaining(profile()),106,'old outer epoch ignored');
 u.event({type:'consumable_delay_state',epoch:1,state:state({}, {epoch:0})});assert.equal(u.consumableSelection(),null,'bad inner epoch invalidates current anchor');assert.equal(timers.size,0);
 assert.equal(u.world.consumable_delay_state.remaining_ms['299'],106,'invalid event does not overwrite last authority');
 u.receiveConsumableDelay(state({'299':106}));u.paint();u.v.live.generation++;u.paint();assert.equal(button.disabled,true);assert.equal(timers.size,0);u.v.live.generation--;
 u.receiveConsumableDelay(state({'299':106}));u.paint();u.v.live.epoch++;u.paint();assert.equal(button.disabled,true);assert.equal(timers.size,0);
 const oldWorld=u.world;u.sync(oldWorld);choose(u,3);assert.equal(button.disabled,true,'old snapshot epoch cannot open new family');u.v.live.epoch--;
 const refreshed=world();refreshed.consumable_delay_state=state({'299':25});u.sync(refreshed);assert.equal(u.inventorySelection,null);assert.equal(timers.size,0);choose(u,3);assert.equal(u.consumableDelayRemaining(profile()),25);tick(25);assert.equal(button.disabled,false);
 u.receiveConsumableDelay(state({'299':106}));u.paint();u.event({type:'phase',epoch:1,phase:'offline'});assert.equal(timers.size,0);assert.equal(u.consumableDelay,null);assert.equal(u.world,null);
 u.sync(world());choose(u,3);u.receiveConsumableDelay(state({'299':106}));u.paint();listeners.get('pagehide')();assert.equal(timers.size,0);assert.equal(u.consumableDelay,null);assert.equal(u.inventorySelection,null);
 u.sync(world());choose(u,3);u.receiveConsumableDelay(state({'299':106}));u.paint();u.sync(null);assert.equal(timers.size,0);assert.equal(u.consumableDelay,null);

 // Cleared callback cannot disarm a newer timer or repaint another context.
 ({u}=fixture());u.receiveConsumableDelay(state({'299':106}));u.paint();const stale=timers.get(u.consumableDelayTimer).fn;
 u.receiveConsumableDelay(state({'299':80}));u.paint();const freshTimer=u.consumableDelayTimer,beforePaints=paints;stale();assert.equal(u.consumableDelayTimer,freshTimer);assert.equal(paints,beforePaints);assert.equal(timers.size,1);stop(u);

 // Repeated and late HTTP results are notices only, never authoritative assets.
 ({u,posts,notes}=fixture());let resolve;u.post=(_path,body)=>{posts.push(body);return new Promise(r=>resolve=r)};
 let flight=u.useStat();const snapshot=JSON.stringify(u.world);resolve({status:'confirmed',request_id:'x',item:{count:0},hp:0});await flight;assert.equal(JSON.stringify(u.world),snapshot);
 flight=u.useStat();u.world.inventory_operation={kind:'use_stat',status:'confirmed',request_id:posts.at(-1).request_id};notes.length=0;const confirmed=JSON.stringify(u.world);resolve({status:'pending',request_id:posts.at(-1).request_id});await flight;assert.equal(JSON.stringify(u.world),confirmed);assert.equal(notes.length,0);
 flight=u.useStat();u.v.live.generation++;notes.length=0;resolve({status:'pending',request_id:posts.at(-1).request_id});await flight;assert.equal(notes.length,0,'old stream HTTP cannot publish a notice');u.v.live.generation--;
 flight=u.useStat();u.sync(world());notes.length=0;const replacement=JSON.stringify(u.world);resolve({status:'pending',request_id:posts.at(-1).request_id});await flight;assert.equal(JSON.stringify(u.world),replacement);assert.equal(notes.length,0);stop(u);

 // Legacy 10 items do not acquire a dependency on the new state field.
 ({u,button}=fixture());u.world.inventory.pocket[3]=item(3704);u.world.consumable_capabilities.profiles=[{item:3704,target:3,quantity:1,stat:'hp',stat_index:10,amount:65535}];u.receiveConsumableDelay(null);choose(u,3);assert.ok(u.consumableSelection());assert.equal(button.disabled,false);assert.equal(button.textContent,'使用1件');stop(u);

 // Exercise actual GameplayUI.paint wiring, with only unrelated renderers stubbed.
 const nodes=new Map();sandbox.document={getElementById:id=>{if(!nodes.has(id))nodes.set(id,{dataset:{},replaceChildren(){}});return nodes.get(id)}};sandbox.Option=function(text,value){this.text=text;this.value=value};
 ({u}=fixture());u.inventory=()=>{};u.petPocket=()=>{};u.paint=()=>proto.paint.call(u);
 u.receiveConsumableDelay(state({'299':106}));u.paint();const actualButton=nodes.get('inventory-use-hp');assert.equal(actualButton.disabled,true);assert.match(actualButton.textContent,/106/);
 tick(106);assert.equal(actualButton.disabled,false);
 u.world.inventory_operation={status:'unconfirmed'};u.paint();assert.equal(actualButton.disabled,true);assert.equal(nodes.get('inventory-move').disabled,true);
 u.world.inventory_operation=null;sandbox.window.equipmentUI={busy:true};u.paint();assert.equal(actualButton.disabled,true,'shared equipment lock remains');delete sandbox.window.equipmentUI;
 u.v.live.ready=false;u.paint();assert.equal(actualButton.disabled,true);assert.equal(timers.size,0);stop(u);
 console.log('Delayed consumable UI: offline capability/state validation, cross-slot ID delay, exact expiry, single timer, lifecycle/cancel, no auto-send/assets, preserved unknown locks, late HTTP and legacy compatibility passed');
})().catch(error=>{console.error(error);process.exitCode=1});
