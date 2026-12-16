'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'));
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
 const world={player:{entity_id:22,type:0,color:8569,appearance:17,stats:[]},inventory:{pocket:{5:{slot:5,item:6162,count:1}},equipment:{1:{slot:1,item:9315,count:1}}},entities:{'3:23':{kind:3,key:'3:23',cell:[10,10]},'4:24':{kind:4,key:'4:24'}},inventory_operation:null};
 const u=Object.create(window.GameplayUI.prototype);let posts=0;
 const c=new window.LiveConnection(()=>{},()=>{},()=>{},e=>u.event(e));c.ready=true;c.epoch=7;c.post=()=>posts++;
 Object.assign(u,{world,v:{live:c},paint(){}});
 const pocket=JSON.stringify(world.inventory.pocket),remote=world.entities['3:23'];
 let id=0;const send=patch=>c.event({id:++id,epoch:7,type:'equipment_delta',scope:'own',actor:22,key:null,slot:1,item:{slot:1,item:9001,count:1},appearance:18,opcode:138,reason:null,...patch});
 await send();assert.equal(world.inventory.equipment[1].item,9001);assert.equal(world.player.appearance,18);
 await send({item:null,reason:2,opcode:139,appearance:0});assert.equal(world.inventory.equipment[1],undefined);assert.equal(world.player.appearance,0);assert.equal(JSON.stringify(world.inventory.pocket),pocket);
 await send({item:null,reason:2,opcode:139,appearance:0});assert.equal(world.inventory_operation,null,'expiry is no local operation success');
 await send({scope:'remote',actor:23,key:'3:23',slot:3});assert.equal(remote.equipment_observed[3].item,9001);assert.deepEqual(remote.cell,[10,10]);assert.equal(world.player.appearance,0);
 for(const patch of [{scope:'remote',actor:24,key:'3:24'},{scope:'remote',actor:0xe017,key:'3:23'},{scope:'own',actor:23},{epoch:6},{epoch:8}])await send(patch);
 assert.deepEqual(world.inventory.equipment,{});assert.equal(world.entities['3:24'],undefined);
 await c.event({id:++id,epoch:7,type:'player_stats',actor_kind:3,stats:Array.from({length:14},(_,i)=>i),free_points:123,budget:5,hp:10,max_hp:12});
 assert.equal(world.player.free_points,123);assert.equal(world.player.stats.length,14);assert.equal(world.player.budget,5);assert.equal(world.player.hp,10);
 const before=JSON.stringify(world);await c.event({id:++id,epoch:8,type:'player_stats',actor_kind:3,stats:[],hp:0});assert.equal(JSON.stringify(world),before);
 await c.event({id:++id,epoch:7,type:'equipment_delta',scope:'own',actor:22,slot:1,item:null,appearance:999},c.generation-1);assert.equal(JSON.stringify(world),before);
 assert.equal(posts,0);
 console.log('Equipment UI: passive own/remote updates, expiry without pocket credit, raw actor identity, full stats and old/future epoch isolation passed');
})().catch(error=>{console.error(error);process.exitCode=1});

// T388: production intent UI + production LiveConnection, synthetic DOM/authority.
// Module cases use direct envelopes; root integration cases below also exercise
// the production dispatcher and actual shared page paint group.
{
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.children=[];this.textContent='';this.value='';this.disabled=false;this.hidden=false;this.dataset={};this.style={};this.classList={toggle(){}}}replaceChildren(...nodes){this.children=nodes}append(...nodes){this.children.push(...nodes)}setAttribute(){}set innerHTML(_){throw Error('Unsafe HTML')}}
const item=(slot=23,id=6162)=>({slot,item:id,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const profile=(id=6162,level=102,slots=[6])=>({item:id,required_level:level,allowed_slots:slots,ordinary:true,can_equip_type:true});
const state=()=>({epoch:3,ready:true,mode:'standalone',metrics:[{server_tick:0,received_ms:0,rtt_ms:0}],latest:[],world:{map:'057',entities:{},player:{entity_id:22,type:0,level:200,hp:16,max_hp:16,gold:0,stats:[1,2,3]},pets_snapshot_complete:true,skills_snapshot_complete:true,pets:{},inventory:{pocket:{23:item()},equipment:{}},drops:{},pickup_pending:{},combat:{target:null}},equipment_capabilities:{items:{6162:profile()}},equipment_operation:null,equipment_operations:[]});
const receipt=(body,status='pending',kind='equip',pocket=0)=>({kind,request_id:body.request_id,epoch:body.epoch,actor:22,pocket_slot:kind==='equip'?body.pocket_slot:pocket,equipment_slot:body.equipment_slot,item:copy(body.expected_item),status,assets_status:status==='confirmed'?'assets_confirmed':status,inventory_observed:status==='confirmed',equipment_observed:status==='confirmed',assets_confirmed:status==='confirmed',stats_observed:status==='confirmed'});
function setup(s=state(),siblings=false){
 const nodes=new Map(),calls=[];let refreshes=0,id=0;
 const $=k=>{if(!nodes.has(k))nodes.set(k,new Element);return nodes.get(k)};
 const w={GAME_CATALOG:{items:{6162:{name:'<装备>佩斯项链'},9004:{name:'原有项链'},5910:{name:'奇卡项链'}}}},context=vm.createContext({window:w,document:{getElementById:$,createElement:()=>new Element},crypto:{randomUUID:()=>`equipment-${++id}`},performance,clearTimeout,Image:class{},Option:function(text,value){const n=new Element;n.textContent=text;n.value=value;return n},GAMEPLAY_ASSETS:{},GAME_CATALOG:w.GAME_CATALOG});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);
 let ui;const live=new w.LiveConnection(s=>ui.sync(s),()=>{},()=>{},e=>{if(w.gameplay)w.gameplay.event(e);ui?.event(e)});
 live.epoch=3;live.generation=1;live.ready=true;
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,$};
 if(siblings){
  for(const file of ['gameplay-ui.js','npc-ui.js','shop-ui.js','inventory-transfer-ui.js','pet-ui.js','pet-revive-ui.js','pet-revive-scroll-ui.js','shop-sale-ui.js'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),context);
  w.gameplay=new w.GameplayUI(view,{});w.npcUI=new w.NpcUI(view);w.shopUI=new w.ShopUI(view);w.inventoryTransferUI=new w.InventoryTransferUI(view);w.petUI=new w.PetUI(view);w.petReviveUI=new w.PetReviveUI(view);w.petReviveScrollUI=new w.PetReviveScrollUI(view);w.shopSaleUI=new w.ShopSaleUI(view);
 }
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/equipment-ui.js','utf8'),context);
 ui=w.equipmentUI=new w.EquipmentUI(view);
 if(siblings){w.gameplay.sync(s.world);for(const key of ['npcUI','shopUI','inventoryTransferUI','petUI','petReviveUI','petReviveScrollUI','shopSaleUI'])w[key].sync(s)}
 ui.sync(s);
 const node=k=>$('equipment-'+k),choose=(kind='equip',slot=23)=>{node(kind==='equip'?'source':'worn').value=String(slot);node(kind==='equip'?'source':'worn').onchange()};
 return {ui,w,live,node,calls,choose,context,event:op=>ui.event({type:'equipment_operation',epoch:live.epoch,operation:op}),get refreshes(){return refreshes}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
// Real HUD gate, click handler and per-epoch lock. The synthetic game only
// records the request, without opening a connection.
function positionSetup(){
 const x=setup(),{ui,w,live,context}=x,doc=context.document,$=doc.getElementById;
 const s={...state(),entry_generation:17},panel=$('bag-panel'),requests=[],listeners={};
 live.entryGeneration=s.entry_generation;live.movementUncertain=false;
 const motion={cell:[129,98],target:[123,104],position_valid:true};live.motion.set(0,motion);
 Object.assign(ui.v,{equipmentStationary:()=>w.EquipmentUI.stationary(live.motion.get(0)),
  sim:{player:{route:[]},pets:[],updates:[]},quickbarConsumableGate:()=>'',fireballGate:()=>''});
 const game=w.gameplay={v:ui.v,world:s.world,fighting:new Set(),dropHintState:()=>null,attackBlock:()=>'',
  note(){},run:fn=>fn(),post:async(path,body)=>{requests.push([path,copy(body)]);return {resyncing:true}},
  inventorySelection:{source_slot:23,expected:item()},cancelInventoryPreview(){this.inventorySelection=null}};
 doc.hasFocus=()=>true;
 w.addEventListener=doc.addEventListener=(key,fn)=>{listeners[key]=fn};
 doc.createElement=()=>Object.assign(new Element,{style:{getPropertyValue(){},setProperty(){}}});
 let notify,links,source;
 const observed=new Map();
 context.MutationObserver=class {
  constructor(fn){notify=fn}
  observe(node,options){observed.set(node,options.attributeFilter)}
  disconnect(){observed.clear()}
 };
 doc.getElementById=id=>id==='battle-position'?source:$(id);
 $('inventory-status').after=node=>{links=node};
 ui.mount();ui.sync(s);
 const control=links.children.find(n=>n.id==='equipment-position');
 assert(control.hidden&&control.disabled,'HUD not mounted');
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/battle-hud.js','utf8'),context);
 const hud=w.BattleHUD.mount(game);
 source=$('battle-focus').children.find(n=>n.id==='battle-position');
 source.isConnected=true;source.click=()=>{if(!source.disabled)source.onclick()};
 // When hidden/disabled are both false, only the title assignment produces
 // a DOM mutation on a HUD motion repaint.
 Object.defineProperty(source,'title',{set(){if(observed.get(source)?.includes('title'))notify([{target:source}])}});
 hud.paint();ui.paint();
 assert(!control.hidden&&!control.disabled);assert.match(control.title,/不会代为穿脱.*重新选择/);
 const press=()=>control.onpointerdown({isPrimary:true,button:0});
 const click=(detail=1)=>control.onclick({detail});
 return {...x,doc,game,panel,motion,control,source,requests,listeners,press,click,s,hud,
  replace:()=>{source={...source}},notify:(target=source)=>notify([{target}])};
}
test('finishing a successful walk releases gear even without another world update',()=>{
 const x=positionSetup();
 x.motion.cell=[...x.motion.target];x.hud.motionChanged(x.game.v.sim);x.choose();
 assert(!x.node('confirm').disabled);
 x.live.movingPost={};x.live.movementUncertain={epoch:x.live.epoch};
 x.hud.motionChanged(x.game.v.sim);
 assert(x.node('confirm').disabled);assert.doesNotMatch(x.node('status').textContent,/重新登录/);
 x.live.movingPost=null;x.live.movementUncertain=null;
 x.hud.motionChanged(x.game.v.sim);assert(!x.node('confirm').disabled);
});
test('lost move response blocks gear changes even after a stationary projection',async()=>{
 const x=positionSetup();
 x.choose();x.press();
 x.live.movementUncertain={epoch:x.live.epoch};
 x.hud.paint();x.click();
 assert(x.control.disabled);assert.match(x.control.textContent,/重新登录/);
 assert.match(x.control.title,/正常退出/);
 assert.doesNotMatch(x.node('preview').textContent,/重新入图/);
 assert.equal(x.requests.length,0);
 x.motion.cell=[...x.motion.target];x.hud.paint();x.ui.paint();
 assert(x.node('confirm').disabled);assert.match(x.ui.gate(),/重新登录/);
 await x.ui.confirm();assert.equal(x.calls.length,0);
 x.live.movementUncertain=null;x.motion.position_requires_resync=true;x.hud.paint();
 assert.match(x.control.textContent,/重新入图/);assert(!x.control.disabled);
});
test('bag position shortcut delegates only to the HUD and discards previous gear selection',async()=>{
 const x=positionSetup();
 x.choose();assert(x.ui.choice);assert(x.node('confirm').disabled);
 x.ui.gesture={second:true};x.press();x.click();x.click();x.press();x.click();
 assert.deepEqual(x.requests,[['/api/resync',{}]]);
 assert(x.source.disabled&&x.control.disabled);
 assert.equal(x.ui.choice,null);assert.equal(x.ui.gesture,null);assert.equal(x.game.inventorySelection,null);
 assert.match(x.node('status').textContent,/不会代为穿脱/);
 x.live.epoch++;x.live.generation++;x.live.entryGeneration++;x.motion.cell=[...x.motion.target];
 x.ui.sync({...x.s,epoch:x.live.epoch,entry_generation:x.live.entryGeneration});
 assert(x.control.hidden&&x.control.disabled);await x.ui.confirm();
 assert.equal(x.calls.length,0);assert(x.node('confirm').disabled);
 x.choose();assert.equal(x.node('confirm').disabled,false);
});
test('bag position requires a fresh press in the same panel, stream, actor and movement record',()=>{
 for(const invalidate of [
  x=>x.live.epoch++,x=>x.live.generation++,x=>x.live.entryGeneration++,x=>x.ui.world.player.entity_id++,
  x=>x.ui.world.map='058',x=>x.game.world=state().world,x=>x.ui.sync(x.s),
  x=>x.live.motion.set(0,copy(x.motion)),x=>x.live.motion.clear(),x=>x.motion.cell=x.motion.target,x=>x.motion.target[0]++,
  x=>x.source.hidden=true,x=>x.source.disabled=true,x=>x.source.isConnected=false,x=>x.replace(),
  x=>x.panel.hidden=true,x=>x.notify(x.panel),x=>x.doc.hidden=true,x=>x.doc.hasFocus=()=>false,
  x=>x.listeners.blur(),x=>x.listeners.visibilitychange(),x=>x.control.onpointercancel(),
  x=>x.control.onblur(),x=>x.control.onpointerdown({isPrimary:true,button:2}),
 ]){
  const x=positionSetup();x.press();invalidate(x);x.click();
  assert.equal(x.requests.length,0,String(invalidate));assert.equal(x.calls.length,0);
 }
 const x=positionSetup();x.click();x.press();x.click(2);x.click();assert.equal(x.requests.length,0);
 x.control.onkeydown({key:'Enter',repeat:true});x.click(0);assert.equal(x.requests.length,0);
 x.control.onkeydown({key:' '});x.click(0);assert.equal(x.requests.length,1);
});
test('bag position rechecks equipment and HUD locks on click and unlocks on walk completion',()=>{
 for(const block of [
  x=>x.live.ready=false,x=>x.live.movementUncertain=true,x=>x.live.pending.add(0),
  x=>x.live.movingPost={},x=>x.game.v.sim.player.segment={},x=>x.game.v.sim.updates.push({}),
  x=>x.game.attackFlight={},x=>x.game.attackUncertain=true,x=>x.game.fighting.add(3),
  x=>x.game.world.combat.target='4:8',x=>x.game.v.fireballGate=()=>'忙',
  x=>x.ui.request={},x=>x.ui.unknown=true,x=>x.ui.operation={status:'conflict'},
  x=>x.w.storageUI={busy:true},x=>x.w.npcUI={flow:{uncertain:true}},
  x=>x.game.world.pet_operation={status:'pending'},x=>x.game.world.inventory_operation={status:'unconfirmed'}
 ]){
  const x=positionSetup();x.press();block(x);x.click();
  assert(x.control.disabled,String(block));assert.equal(x.requests.length,0);assert.equal(x.calls.length,0);
 }
 const x=positionSetup(),sim=x.game.v.sim;
 sim.player.route.push([123,104]);x.hud.motionChanged(sim);assert(x.control.disabled);
 sim.player.route=[];x.hud.motionChanged(sim);assert(!x.control.disabled);
 x.motion.cell=x.motion.target;x.notify();assert(x.control.hidden);
 x.motion.position_requires_resync=true;x.notify();assert(!x.control.hidden&&!x.control.disabled);
});
test('idle after walking can preview but not submit an unsettled equipment change',async()=>{
 const x=setup(),m={cell:[129,98],target:[123,104],position_valid:true};
 x.ui.v.equipmentStationary=()=>x.w.EquipmentUI.stationary(m);
 x.choose();assert.match(x.node('preview').textContent,/重新入图核对位置/);
 assert(x.node('confirm').disabled);await x.ui.confirm();assert.equal(x.calls.length,0);
 m.cell=[123,104];x.ui.paint();assert(!x.node('confirm').disabled);
 for(const change of [{position_valid:false},{position_requires_resync:true},{target:null},{cell:[123]}]){
  assert(!x.w.EquipmentUI.stationary({...m,...change}));
 }
 m.position_requires_resync=true;await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('ordinary controls cancel without POST, confirm once, preserve authority and exact request fields',async()=>{
 const x=setup();x.choose();assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/<装备>佩斯项链.*23 → 装备槽 6/);
 x.node('cancel').onclick();await x.ui.confirm();assert.equal(x.calls.length,0);assert.match(x.node('status').textContent,/未发送/);
 x.choose();const before=copy(x.ui.world),pending=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();await x.ui.confirm();
 assert.equal(x.calls.length,1);assert.equal(r.path,'/api/equipment/equip');assert.deepEqual(Object.keys(r.body).sort(),['epoch','equipment_slot','expected_item','pocket_slot','request_id']);assert.equal(r.body.equipment_slot,6);assert.equal(r.body.pocket_slot,23);assert.deepEqual(r.body.expected_item,before.inventory.pocket[23]);assert.deepEqual(copy(x.ui.world),before);assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/不能撤销/);
 x.event(receipt(r.body,'confirmed'));r.resolve({status:'unconfirmed'});await pending;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);assert.match(x.node('status').textContent,/装备资产与角色状态同步/);assert.doesNotMatch(x.node('status').textContent,/全部宠物|存档/);
});
test('9004 nonzero option and synergy survive both paths; unequip has no pocket destination',async()=>{
 for(const kind of ['equip','unequip']){
  const s=state(),i={...item(kind==='equip'?79:6,9004),option:8,option_level:10,synergy:194,synergy_level:24};s.equipment_capabilities.items={9004:profile(9004,140)};s.world.inventory.pocket={};s.world.inventory[kind==='equip'?'pocket':'equipment'][i.slot]=i;
  if(kind==='unequip'){s.world.player.level=1;s.equipment_capabilities.items[9004].can_equip_type=false}
  const x=setup(s);x.choose(kind,i.slot);assert.equal(x.node('confirm').disabled,false);
  assert.equal(x.node('confirm').textContent,kind==='equip'?'确认角色穿上1件':'确认角色脱下1件');assert.match(x.node('preview').textContent,/附加 8\/10，协同 194\/24/);if(kind==='unequip')assert.match(x.node('preview').textContent,/服务器选择首个空背包格/);
  const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.path,'/api/equipment/'+kind);assert.deepEqual(r.body.expected_item,i);assert.equal(Object.hasOwn(r.body,'pocket_slot'),kind==='equip');x.event(receipt(r.body,'confirmed',kind,7));r.resolve({});await p;assert.equal(x.ui.operation.pocket_slot,kind==='equip'?79:7);
 }
});
test('level, type, occupied candidates and full pocket explain restrictions without sending',async()=>{
 for(const [edit,kind,slot,reason] of [
  [s=>{s.equipment_capabilities.items={5910:profile(5910,5)};s.world.inventory.pocket[23]=item(23,5910);s.world.player.level=1},'equip',23,/需要 5 级，当前 1 级/],
  [s=>s.equipment_capabilities.items[6162].can_equip_type=false,'equip',23,/角色类型不能/],
  [s=>s.world.inventory.equipment[6]=item(6,9004),'equip',23,/已占用.*不会自动交换/],
  [s=>{s.world.inventory.equipment[6]=item(6);s.world.inventory.pocket=Object.fromEntries(Array.from({length:80},(_,n)=>[n,item(n)]))},'unequip',6,/背包已满/]
 ]){const s=state();edit(s);const x=setup(s);x.choose(kind,slot);assert.ok(x.ui.choice);assert.match(x.node('preview').textContent,reason);assert.equal(x.node('confirm').disabled,true);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('server profiles select first empty candidate in advertised order and support future slots',async()=>{
 const s=state();s.equipment_capabilities.items[6162].allowed_slots=[8,7,6];s.world.inventory.equipment[8]=item(8,9004);const x=setup(s);x.choose();assert.match(x.node('preview').textContent,/装备槽 7/);const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.equipment_slot,7);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
 const t=state();t.equipment_capabilities.items={12345:profile(12345,1,[10])};t.world.inventory.pocket={0:item(0,12345)};const y=setup(t);y.choose('equip',0);const q=y.ui.confirm(),v=y.calls[0];assert.equal(v.body.equipment_slot,10);assert.equal(v.body.expected_item.item,12345);y.event(receipt(v.body,'confirmed'));v.resolve({});await q;
});
test('full bag still allows equip because the source leaves its own slot',async()=>{
 const s=state();s.world.inventory.pocket=Object.fromEntries(Array.from({length:80},(_,n)=>[n,item(n)]));const x=setup(s);x.choose();assert.equal(x.node('confirm').disabled,false);const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.pocket_slot,23);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.calls.length,1);
});
test('complete readiness, death, malformed item/profile and unsupported capabilities fail closed',async()=>{
 const edits=[s=>s.world.player.hp=0,s=>s.world.player.status=1,s=>s.world.player.hp=17,s=>s.world.player.entity_id='22',s=>s.world.player.level='200',s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>delete s.world.inventory.equipment,s=>delete s.equipment_capabilities,s=>s.equipment_capabilities.items={},s=>s.equipment_capabilities.extra=true];
 for(const [key,value] of [['count',2],['count',true],['duration',1],['option',256],['synergy',-1],['option_level',false],['synergy_level','24'],['slot',22],['item',0],['extra',0]])edits.push(s=>s.world.inventory.pocket[23][key]=value);
 edits.push(s=>delete s.world.inventory.pocket[23].duration);
 for(const [key,value] of [['item',5910],['required_level',false],['allowed_slots',[0]],['allowed_slots',[11]],['allowed_slots',[6,6]],['allowed_slots',[]],['ordinary',false],['can_equip_type',1],['extra',true]])edits.push(s=>s.equipment_capabilities.items[6162][key]=value);
 for(const edit of edits){const s=state();edit(s);const x=setup(s);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.live.ready=false;x.choose();await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('any new inventory slot, source details, profile, actor, map or stream change invalidates preview',async()=>{
 const edits=[x=>x.ui.world.inventory.pocket[79]=item(79),x=>x.ui.world.inventory.equipment[10]=item(10),x=>x.ui.world.inventory.pocket[23].option=8,x=>x.ui.world.inventory.pocket[23].count=2,x=>x.ui.profiles[6162].allowed_slots=[7],x=>x.ui.world.player.level--,x=>x.ui.world.player.stats.push(4),x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.generation++];
 for(const edit of edits){const x=setup();x.choose();edit(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);assert.match(x.node('status').textContent,/已变化/)}
});
test('HTTP success never confirms; asset-only receipt waits for role stats and no client stats changes',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);x.event({...receipt(r.body),assets_status:'assets_confirmed',inventory_observed:true,equipment_observed:true,assets_confirmed:true});r.resolve({status:'confirmed'});await p;
 assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);assert.match(x.node('status').textContent,/仍等待角色状态/);
 x.ui.event({type:'equipment_delta',epoch:3,scope:'own',actor:22,slot:6,item:{...item(6)}});x.ui.event({type:'player_stats',epoch:3,actor_kind:3,stats:before.player.stats});assert.equal(x.ui.operation.status,'pending');assert.deepEqual(copy(x.ui.world),before);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);
});
test('no receipt and unknown HTTP each refresh once without replay even if read fails',async()=>{
 for(const outcome of ['success','lost','failed-refresh']){const x=setup();if(outcome==='failed-refresh')x.live.refresh=()=>Promise.reject(Error('read failed'));x.choose();const p=x.ui.confirm(),r=x.calls[0];if(outcome==='success')r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));await p;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);if(outcome==='failed-refresh')assert.match(x.node('status').textContent,/同步未完成/);else assert.equal(x.refreshes,1);
  await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});x.choose();await x.ui.confirm();assert.equal(x.calls.length,1);if(outcome!=='failed-refresh')assert.equal(x.refreshes,1);
 }
});
test('authoritative terminals latch against contradictory receipts and delayed HTTP',async()=>{
 for(const status of ['confirmed','unconfirmed','conflict'])for(const outcome of ['success','rejection','lost']){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body,status));
  if(outcome==='success')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),outcome==='rejection'?{serverRejected:true}:{}));await p;
  x.event(receipt(r.body,status==='confirmed'?'conflict':'confirmed'));assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.refreshes,status==='confirmed'?0:1);assert.equal(x.calls.length,1);
 }
});
test('pre-submit rejection releases only without any receipt and retired ID stays rejected',async()=>{
 for(const seen of [false,true]){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];if(seen)x.event(receipt(r.body));r.reject(Object.assign(Error('source changed'),{serverRejected:true}));await p;assert.equal(x.ui.busy,seen);assert.equal(x.refreshes,0);if(!seen){assert.match(x.node('status').textContent,/网关未提交/);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null)}}
});
test('receipt identity, full source and evidence flags cannot spoof confirmation',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];
 for(const delta of [{request_id:'other'},{actor:23},{epoch:4},{pocket_slot:22},{equipment_slot:7},{kind:'unequip'},{item:{...r.body.expected_item,synergy:1}},{status:'assets_confirmed'},{status:['confirmed']},{assets_status:'pending'},{inventory_observed:false},{equipment_observed:false},{assets_confirmed:false},{stats_observed:false},{prior_session:true}]){x.event({...receipt(r.body,'confirmed'),...delta});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
 const s=state();s.world.inventory.equipment[6]=item(6);const y=setup(s);y.choose('unequip',6);const q=y.ui.confirm(),v=y.calls[0];y.event(receipt(v.body,'pending','unequip',2));y.event(receipt(v.body,'confirmed','unequip',3));assert.equal(y.ui.operation.status,'pending');y.event(receipt(v.body,'confirmed','unequip',2));v.resolve({});await q;assert.equal(y.ui.busy,false);
});
test('same-epoch multi-tab history resolves own request before accepting latest other-tab receipt',async()=>{
 for(const status of ['pending','confirmed']){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));const own=receipt(r.body,'confirmed'),other={...own,request_id:'tab-b',status,assets_status:status==='pending'?'pending':'assets_confirmed'};const s=state();s.equipment_operations=[own,other];s.equipment_operation=other;x.live.generation++;await x.live.sync(s,x.live.generation);
  assert.equal(x.ui.operation.request_id,'tab-b');assert.equal(x.ui.busy,status==='pending');assert.equal(x.ui.request,null);x.event(own);assert.equal(x.ui.operation.request_id,'tab-b');r.reject(Error('old HTTP'));await p;assert.equal(x.refreshes,0);
 }
});
test('invalid, duplicate, prior and mismatched history never releases the current request',async()=>{
 const edits=[r=>[],r=>[r[0],r[0],r[1]],r=>[{...r[0],epoch:2},r[1]],r=>[{...r[0],prior_session:true},r[1]],r=>[{...r[0],actor:23},r[1]],r=>[{...r[0],item:{...r[0].item,option:1}},r[1]],r=>[{...r[0],stats_observed:false},r[1]],r=>Array(257).fill(r[0])];
 for(const edit of edits){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));const own=receipt(r.body,'confirmed'),other={...own,request_id:'tab-b'},s=state();s.equipment_operations=edit([own,other]);s.equipment_operation=other;x.ui.sync(s);assert.equal(x.ui.operation.request_id,r.body.request_id);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);r.resolve({});await p}
});
test('phase clear and same-epoch refresh retain lock; late old-stream rejection cannot settle it',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.ui.event({type:'phase',phase:'reconnecting',epoch:3});x.live.generation++;await x.live.sync(state(),x.live.generation);x.choose();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);r.reject(Object.assign(Error('old stream'),{serverRejected:true}));await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 const s=state();s.equipment_operation=receipt(r.body,'confirmed');await x.live.sync(s,x.live.generation);assert.equal(x.ui.busy,false);
});
test('new entry isolates old HTTP and readonly prior-session receipt; unknown terminal is not a recovered ACK',async()=>{
 for(const status of ['confirmed','unconfirmed','conflict']){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],old={...receipt(r.body,status),prior_session:true};x.live.generation++;const s=state();s.epoch=4;s.equipment_operation=old;await x.live.sync(s,x.live.generation);
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/上次操作记录.*不确认当前操作/);x.ui.event({type:'equipment_operation',epoch:3,operation:receipt(r.body,'confirmed')});r.reject(Error('old request'));await p;assert.equal(x.refreshes,0);
  x.choose();const q=x.ui.confirm(),v=x.calls[1];x.ui.sync(s);assert.equal(x.ui.request.request_id,v.body.request_id);x.event({...receipt(v.body,'confirmed'),prior_session:true});assert.equal(x.ui.operation,null);x.event(receipt(v.body,'confirmed'));v.resolve({});await q;
 }
 const s=state();s.equipment_operation={...receipt({epoch:3,request_id:'old',pocket_slot:23,equipment_slot:6,expected_item:item()},'confirmed'),prior_session:true};assert.equal(setup(s).ui.previousOperation,null);
});
test('same-epoch unknown terminal remains latched even when later snapshot resembles success',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'unconfirmed'));r.resolve({});await p;const s=state();s.equipment_operation=receipt(r.body,'confirmed');s.world.inventory.pocket={};s.world.inventory.equipment[6]=item(6);await x.live.sync(s,x.live.generation);assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);
});
test('older and future epochs, stream generation and duplicate IDs use existing LiveConnection guards',async()=>{
 const x=setup();x.choose();const choice=x.ui.choice;x.ui.event({type:'phase',epoch:2,phase:'offline'});const s=state();s.epoch=4;x.ui.sync(s);assert.equal(x.ui.choice,choice);
 x.live.generation++;x.event(receipt({epoch:3,request_id:'external',pocket_slot:23,equipment_slot:6,expected_item:item()},'confirmed'));assert.equal(x.ui.operation,null);
 // Existing forwarded events exercise the real dispatcher. New intent events
 // are direct above because adding its whitelist belongs to root integration.
 let forwards=0;x.live.onEvent=()=>forwards++;x.live.ready=true;
 let eventId=0;for(const epoch of [2,4])await x.live.event({id:++eventId,epoch,type:'player_stats'});
 assert.equal(forwards,0);await x.live.event({id:10,epoch:3,type:'equipment_delta'},x.live.generation-1);assert.equal(forwards,0);
 await x.live.event({id:11,epoch:3,type:'player_stats'});await x.live.event({id:11,epoch:3,type:'player_stats'});assert.equal(forwards,1);
});
test('newer intent cannot be overwritten by late earlier terminal or HTTP',async()=>{
 const x=setup();x.choose();const a=x.ui.confirm(),ra=x.calls[0];x.event(receipt(ra.body,'confirmed'));x.choose();const b=x.ui.confirm(),rb=x.calls[1];x.event(receipt(rb.body));x.event(receipt(ra.body,'conflict'));assert.equal(x.ui.operation.request_id,rb.body.request_id);x.event(receipt(rb.body,'confirmed'));ra.reject(Error('late A'));rb.resolve({});await Promise.all([a,b]);assert.equal(x.ui.operation.request_id,rb.body.request_id);assert.equal(x.refreshes,0);
});
test('all shared asset, combat and movement locks block; own busy remains non-recursive',async()=>{
 const locks=[x=>x.w.shopSaleUI.unknown=true,x=>x.w.petReviveScrollUI.unknown=true,x=>x.w.petReviveUI.localUnknown=true,x=>x.w.starterRewardUI={busy:true},x=>x.w.petUI.sending=true,x=>x.w.gameplay.busy=true,x=>x.w.inventoryTransferUI.uncertain=true,x=>x.w.shopUI.openFlight={},x=>x.w.npcUI.flow.uncertain=true,x=>x.ui.world.inventory_operation={request_id:'inventory-other',status:'unconfirmed'},x=>x.ui.world.pet_operation={request_id:'pet-other',status:'conflict'},x=>x.ui.world.shop_operation={request_id:'shop-other',status:'pending'},x=>x.ui.world.skill_operation={request_id:'skill-other',status:'pending'},x=>x.live.pending.add(0),x=>x.ui.world.combat.target='2:1',x=>x.ui.world.pickup_pending[0]=true];
 for(const lock of locks){const x=setup(state(),true);lock(x);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false)}
 const x=setup(state(),true),original=x.w.shopUI.locked.bind(x.w.shopUI);x.w.shopUI.locked=()=>original()||x.ui.busy;x.choose();assert.equal(x.node('confirm').disabled,false);const p=x.ui.confirm(),r=x.calls[0];assert.equal(x.w.shopUI.locked(),true);x.ui.paint();x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.w.shopUI.locked(),false);
});
test('one-way bound paint integration pattern updates sibling locks without recursive notifications',async()=>{
 const x=setup(state(),true),own=x.ui.paint.bind(x.ui),sibling=x.w.shopSaleUI.paint.bind(x.w.shopSaleUI);let count=0;
 x.ui.paint=()=>{count++;own();sibling()};x.w.shopSaleUI.paint=()=>{sibling();own()};
 x.w.shopSaleUI.unknown=true;x.w.shopSaleUI.paint();assert.equal(x.node('source').disabled,true);x.w.shopSaleUI.unknown=false;x.w.shopSaleUI.paint();assert.equal(x.node('source').disabled,false);x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.ok(count<20);
});
test('production equipment dispatcher rejects stale future duplicate and unready receipts',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const epoch of [2,4])await x.live.event({id:epoch,epoch,type:'equipment_operation',operation:op});
 await x.live.event({id:10,epoch:3,type:'equipment_operation',operation:op},x.live.generation-1);
 x.live.ready=false;await x.live.event({id:11,epoch:3,type:'equipment_operation',operation:op});
 assert.equal(x.ui.operation,null);x.live.ready=true;
 await x.live.event({id:12,epoch:3,type:'equipment_operation',operation:receipt(r.body)});
 await x.live.event({id:12,epoch:3,type:'equipment_operation',operation:op});assert.equal(x.ui.operation.status,'pending');
 await x.live.event({id:13,epoch:3,type:'equipment_operation',operation:op});assert.equal(x.ui.operation.status,'confirmed');r.resolve({});await p;assert.equal(x.calls.length,1);
});
test('actual page paint group releases equipment and sibling locks without legacy recursion',async()=>{
 const x=setup(state(),true),source=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');x.w.starterRewardUI={paint(){}};
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/growth-ui.js','utf8'),x.context);
 x.w.growthUI=new x.w.GrowthUI(x.ui.v);x.w.growthUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/skill-allocation-ui.js','utf8'),x.context);
 x.w.skillAllocationUI=new x.w.SkillAllocationUI(x.ui.v);x.w.skillAllocationUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/skill-learning-ui.js','utf8'),x.context);
 x.w.skillLearningUI=new x.w.SkillLearningUI(x.ui.v);x.w.skillLearningUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/quest-action-ui.js','utf8'),x.context);
 x.w.questActionUI=new x.w.QuestActionUI(x.ui.v);x.w.questActionUI.sync(state());
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/self-evasion-ui.js','utf8'),x.context);
 x.w.selfEvasionUI=new x.w.SelfEvasionUI(x.ui.v);x.w.selfEvasionUI.sync(state());
 x.w.storageUI={paint(){}};x.w.petSynthesisUI={paint(){}};
 // The page paint group calls this production helper defined above the slice.
 const dyeStart=source.indexOf('function paintDyeSource(){'),dyeEnd=source.indexOf("if(el('inventory-use-dye'))",dyeStart);
 assert.ok(dyeStart>=0&&dyeEnd>dyeStart);
 vm.runInContext(source.slice(dyeStart,dyeEnd),x.context);
 const returnStart=source.indexOf('function paintReturnScrollSource(){'),returnEnd=source.indexOf("if(el('inventory-use-return-scroll'))",returnStart);
 assert.ok(returnStart>=0&&returnEnd>returnStart);
 vm.runInContext(source.slice(returnStart,returnEnd),x.context);
 const helperStart=source.indexOf('function paintPetStatSource(){'),helperEnd=source.indexOf("el('inventory-use-pet').onclick",helperStart);
 assert.ok(helperStart>=0&&helperEnd>helperStart);
 vm.runInContext('const el=id=>document.getElementById(id);\n'+source.slice(helperStart,helperEnd),x.context);
 const start=source.indexOf('const actionUIs='),end=source.indexOf('function loop(time)');assert.ok(start>=0&&end>start);
 vm.runInContext(source.slice(start,end),x.context);
 for(const [ui,key] of [[x.w.npcUI,'busy'],[x.w.shopUI,'openFlight'],[x.w.petUI,'sending'],[x.w.gameplay,'busy'],[x.w.inventoryTransferUI,'uncertain'],[x.w.shopSaleUI,'unknown'],[x.w.petReviveScrollUI,'unknown'],[x.w.growthUI,'unknown'],[x.w.skillAllocationUI,'unknown'],[x.w.skillLearningUI,'unknown'],[x.w.questActionUI,'unknown'],[x.w.selfEvasionUI,'flight']]){
  ui[key]=true;ui.paint();assert.equal(x.node('source').disabled,true);ui[key]=false;ui.paint();assert.equal(x.node('source').disabled,false);
 }
 x.choose();const p=x.ui.confirm(),r=x.calls[0];assert.equal(x.w.shopUI.locked(),true);assert.equal(x.w.inventoryTransferUI.locked(),true);assert.match(x.w.petUI.gate(),/装备/);
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.w.shopUI.locked(),false);assert.equal(x.w.inventoryTransferUI.locked(),false);
 const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8'),bag=html.indexOf('id="bag-panel"'),next=html.indexOf('id="pets-panel"');
 for(const id of ['panel','source','worn','preview','confirm','cancel','status']){const offset=html.indexOf(`id="equipment-${id}"`,bag);assert.ok(offset>bag&&offset<next)}
 assert.ok(html.indexOf('src="equipment-ui.js"')<html.indexOf('src="world-player.js"'));
});
test('real read-only refresh clears stream and never posts a second equipment intent',async()=>{
 const x=setup();let opened=0;x.live.openEvents=()=>opened++;x.live.refresh=x.w.LiveConnection.prototype.refresh;x.choose();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('connection lost'));await p;assert.equal(opened,1);assert.equal(x.live.generation,2);assert.equal(x.ui.world,null);assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);
 const s=state();s.equipment_operation=receipt(r.body,'unconfirmed');await x.live.sync(s,x.live.generation);x.choose();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(opened,1);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} EquipmentUI intent groups passed; synthetic DOM/transport only, no live equipment changes.`)})().catch(error=>{console.error(error);process.exitCode=1});
}
