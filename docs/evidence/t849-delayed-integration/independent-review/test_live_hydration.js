'use strict';
// Exercise the actual LiveConnection.sync/event -> GameplayUI.sync/event path.
// No DOM browser, HTTP, EventSource, or external state is created.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
let now=1000,next=0,posts=0;
const timers=new Map();
const sandbox={window:{},performance:{now:()=>now},structuredClone,
 setTimeout:(fn,ms)=>{const id=++next;timers.set(id,{fn,due:now+ms});return id},clearTimeout:id=>timers.delete(id)};
vm.createContext(sandbox);
for(const file of ['gameplay-ui.js','live-connection.js'])vm.runInContext(fs.readFileSync(path.join(__dirname,'../../../../web',file),'utf8'),sandbox);
const profile={profile_id:'ordinary-character-stat-delayed-v1',item:299,target:3,quantity:1,stat:'hp',stat_index:10,maximum_stat:'max_hp',amount:5,client_delay_ms:105};
const delay=(epoch,remaining)=>({profile_id:'same-item-client-delay-v1',epoch,blocked_ms:0,capacity_remaining_ms:0,remaining_ms:{'299':remaining}});
const world=(epoch,remaining)=>({player:{entity_id:7,hp:10,max_hp:10,stats:[0,0,0,0,0,0,0,0,0,0,10,0,10,100]},
 inventory:{pocket:{3:{slot:3,item:299,count:2,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}},equipment:{}},
 consumable_capabilities:{profiles:[profile]},consumable_delay_state:delay(epoch,remaining),
 entities:{},drops:{},pets:{},pickup_pending:{},inventory_operation:null,
 clock:{server_tick:100,received_ms:0,source:'map_entry'}});
const button={},u=Object.create(sandbox.window.GameplayUI.prototype);
let live,hydrates=0;
Object.assign(u,{generation:0,attacks:new Map(),fighting:new Set(),hits:[],log:[],note(){},inventoryNote(){},
 paint(){this.paintConsumableDelay(button,this.consumableSelection(true),!!this.world&&live.ready,['pending','unknown','conflict','unconfirmed'].includes(this.world?.inventory_operation?.status))}});
live=new sandbox.window.LiveConnection(async state=>{
 assert.equal(live.ready,false,'production hydrate receives ready=false');
 u.sync(state.world);assert.ok(u.consumableDelay,'fresh state anchors before ready');hydrates++;
},()=>{},()=>{},event=>{u.event(event);u.paint()});
live.post=async()=>{posts++;throw Error('probe must never POST')};u.v={live};
const snapshot=(epoch,remaining)=>({mode:'standalone',phase:'online',ready:true,epoch,world:world(epoch,remaining),metrics:[],latest:[]});
function choose(){u.inventorySelection={source_slot:3,expected:structuredClone(u.world.inventory.pocket[3])};u.paint()}
function tick(n){now+=n;for(const [id,t]of [...timers])if(t.due<=now){timers.delete(id);t.fn()}}
(async()=>{
 await live.sync(snapshot(1,106),live.generation);choose();
 assert.equal(live.ready,true);assert.equal(button.disabled,true);assert.equal(u.consumableDelayRemaining(profile),106);
 tick(105);assert.equal(u.consumableSelection(),null);tick(1);assert.ok(u.consumableSelection());assert.equal(button.disabled,false);
 assert.equal(posts,0);assert.equal(timers.size,0);
 await live.event({id:1,type:'consumable_delay_state',epoch:1,state:delay(1,31)});
 assert.equal(u.consumableDelayRemaining(profile),31);
 await live.event({id:2,type:'consumable_delay_state',epoch:2,state:delay(2,0)});
 await live.event({id:3,type:'consumable_delay_state',epoch:0,state:delay(0,0)});
 await live.event({id:4,type:'consumable_delay_state',state:delay(1,0)});
 assert.equal(u.consumableDelayRemaining(profile),31,'wrong or missing outer epoch cannot release current delay');
 u.world.inventory_operation={status:'unconfirmed'};tick(31);
 assert.equal(button.disabled,true);assert.equal(u.world.inventory_operation.status,'unconfirmed');assert.equal(posts,0);
 live.close();u.event({type:'phase',phase:'reconnecting'});
 assert.equal(u.consumableDelay,null);assert.equal(timers.size,0);
 await live.sync(snapshot(2,18),live.generation);choose();
 assert.equal(u.consumableDelay.epoch,2);assert.equal(u.consumableDelay.stream,live.generation);
 assert.equal(u.consumableDelayRemaining(profile),18);tick(18);assert.equal(button.disabled,false);
 await live.event({id:5,type:'consumable_delay_state',epoch:1,state:delay(1,106)});
 assert.equal(u.consumableDelayRemaining(profile),0,'prior epoch cannot overwrite fresh anchor');
 assert.equal(hydrates,2);assert.equal(posts,0);assert.equal(timers.size,0);
 console.log('PASS: real LiveConnection hydration while not ready; exact-epoch SSE; unknown lock survives expiry; refresh anchors new epoch/stream; zero POST');
})().catch(error=>{console.error(error);process.exitCode=1});
