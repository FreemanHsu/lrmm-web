'use strict';
// Exercise all three production controllers together, without a socket or browser.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const clone=x=>JSON.parse(JSON.stringify(x));
class Node{
 constructor(){this.value='';this.textContent='';this.children=[];this.disabled=false}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 before(n){this.previous=n}
 after(n){this.next=n}
 focus(){this.focused=true}
 set innerHTML(_){throw Error('unsafe HTML')}
}
const item=(slot,id=9004)=>({slot,item:id,count:1,duration:id===3709?36000:0,option:0,option_level:0,synergy:0,synergy_level:0});
const profile=item=>({item,required_level:5,allowed_slots:[6],ordinary:true,can_equip_type:true});
function setup(){
 const nodes=new Map(),posts=[];
 const $=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)};
 const window={GAME_CATALOG:{items:{9004:{name:'<新项链>'},5910:{name:'旧项链'},3709:{name:'徽章'}}}};
 let count=0;
 const context=vm.createContext({window,document:{getElementById:$,createElement:()=>new Node()},
  crypto:{randomUUID(){window.onUUID?.();return 'request-'+(++count)}}});
 for(const file of ['growth-ui','equipment-ui','pet-equipment-ui','pet-unequip-ui'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),context);
 const live={ready:true,generation:1,epoch:7,pending:new Set(),post(path,body){return new Promise(resolve=>posts.push({path,body:clone(body),resolve}))}};
 const stats=[0,11,9,8,7,3,3,3,4,1,5,6,10,10];
 const origin={storage:1,slot:0,record_hex:'0'.repeat(240),raw_hash:'0'.repeat(64)};
 const pet={...origin,origin,generation:2,resource:269,variant:0,projection_revision:1,stats_current:true,
  name:'小白',level:16,hp:5,max_hp:10,stats:[...stats],synergy:0,equipment_slots:1,equipment_items:[3709,0,0],
  equipment_durations:[200,0,0],sex:0,budget:3,record91:0,provenance:'packet',experience:'1',base_experience:'0',next_experience:'2'};
 const world={map:'057',pets_snapshot_complete:true,skills_snapshot_complete:true,pets:{'1:0':pet},
  player:{entity_id:42,name:'角色',level:8,type:0,hp:5,max_hp:10,stats},
  inventory:{pocket:{0:item(0,311),1:item(1),2:item(2,3709)},equipment:{6:item(6,5910)}}};
 const cap={item:3709,profile_id:'test',source_count:1,duration_type:1};
 const state={epoch:7,entry_generation:2,world,equipment_capabilities:{items:{9004:profile(9004),5910:profile(5910)}},
  pet_equipment_capabilities:{items:{3709:{...cap,required_level:10}}},pet_unequip_capabilities:{items:{3709:cap}}};
 window.gameplay={world,inventoryDestination:null};
 const hero=window.equipmentUI=new window.EquipmentUI({live});
 const view={live,getEntry:()=>2,itemName:id=>window.GAME_CATALOG.items[id]?.name||String(id)};
 const equip=window.petEquipmentUI=new window.PetEquipmentUI({...view,externalBusy:()=>hero.busy||!!window.petUnequipUI?.busy});
 const remove=window.petUnequipUI=new window.PetUnequipUI({...view,externalBusy:()=>hero.busy||equip.busy});
 for(const ui of [hero,equip,remove])ui.sync(state);
 const choose=(id,value)=>{$(id).value=value;$(id).onchange()};
 function pick(slot){
  window.gameplay.inventorySelection={source_slot:slot,expected:clone(world.inventory.pocket[slot])};
  hero.paint();return $('inventory-status').next.children.at(-1);
 }
 return {window,$,posts,state,world,hero,equip,remove,pet,choose,pick};
}
async function heroFlow(){
 const x=setup(),{$,hero,world,posts}=x;
 const action=x.pick(1);
 assert.match(action.textContent,/<新项链>/);
 action.onclick();
 assert.match($('equipment-preview').textContent,/已占用.*\n.*5 级.*当前 8 级.*角色类型符合/);
 assert.equal($('equipment-confirm').disabled,true);
 const slot=$('equipment-preview').next.children[0];
 assert.match(slot.children[0].textContent,/旧项链/);
 slot.children.at(-1).onclick();
 assert.equal(hero.choice.kind,'unequip');
 assert.equal(posts.length,0);
 const pending=hero.confirm(),call=posts[0];
 assert.equal(call.path,'/api/equipment/unequip');
 assert.ok(!Object.hasOwn(call.body,'pocket_slot'));
 assert.equal(world.inventory.equipment[6].item,5910);
 assert.ok(x.equip.gate());
 const op={kind:'unequip',actor:42,epoch:7,request_id:call.body.request_id,item:call.body.expected_item,pocket_slot:3,
  equipment_slot:6,status:'pending',assets_status:'pending',inventory_observed:true,equipment_observed:false,assets_confirmed:false,stats_observed:false};
 const emit=operation=>hero.event({type:'equipment_operation',epoch:7,operation});
 emit(op);
 call.resolve({status:'pending'});await pending;
 assert.ok(hero.busy);
 emit({...op,inventory_observed:false});
 assert.match($('equipment-status').textContent,/背包已确认.*装备待确认/);
 world.inventory.pocket[3]=item(3,5910);
 delete world.inventory.equipment[6];
 world.player.stats[1]=9;world.player.stats[5]=2;
 hero.event({type:'player_stats',epoch:7,actor_kind:3,stats:world.player.stats});
 assert.doesNotMatch($('equipment-status').textContent,/力量/);
 emit({...op,status:'confirmed',assets_status:'assets_confirmed',equipment_observed:true,assets_confirmed:true,stats_observed:true});
 assert.match($('equipment-status').textContent,/返还到背包槽 3.*力量 11 → 9.*攻击力 8~9 → 7~8.*命中率 11 → 10/);
 assert.doesNotMatch($('equipment-status').textContent,/属性\[/);
 await hero.confirm();
 assert.equal(posts.length,1);
 x.pick(1).onclick();
 assert.equal(hero.choice.kind,'equip');assert.equal(posts.length,1);
 const second=hero.confirm();assert.equal(posts[1].path,'/api/equipment/equip');
 emit({...op,kind:'equip',request_id:posts[1].body.request_id,pocket_slot:1,item:posts[1].body.expected_item,
  status:'confirmed',assets_status:'assets_confirmed',equipment_observed:true,assets_confirmed:true,stats_observed:true});
 posts[1].resolve({});await second;
 assert.doesNotMatch($('equipment-status').textContent,/力量|数值相同/);
}
async function petFlow(){
 const x=setup(),{$,world,equip,remove,pet,posts}=x;
 x.pick(2).onclick();
 assert.match($('pet-equipment-preview').textContent,/宠物需 10 级.*\n.*满槽/);
 assert.equal($('pet-equipment-source').children.length,2);
 const slot=$('pet-unequip-preview').previous.children[0];
 assert.match(slot.children[1].textContent,/实际时长 200/);
 slot.children.at(-1).onclick();
 assert.equal(posts.length,0);
 const pending=remove.confirm(),call=posts[0];
 assert.equal(call.path,'/api/pets/equipment/unequip');
 assert.equal(call.body.expected_bag_slot,3);
 assert.ok(x.hero.gate());assert.ok(equip.gate());
 const stats=[...pet.stats];stats[12]=9;
 const returned={...item(3,3709),duration:200};
 const op={...call.body,kind:'pet_equipment_unequip',item:3709,duration:200,source_generation:2,profile_id:'test',
  status:'confirmed',inventory_observed:true,stats_before_observed:true,removal_observed:true,stats_after_observed:true,
  hidden_source_fields_verified:false,partial_observed:false,observations:{inventory:{sequence:1,item:returned},
   stats_before:{sequence:2,stats:pet.stats,synergy:0},removal:{sequence:3,storage:1,slot:0,equipment_slot:0,reason:0},
   stats_after:{sequence:4,stats,synergy:0},rejection:null}};
 world.inventory.pocket[3]=returned;
 Object.assign(pet,{equipment_items:[0,0,0],equipment_durations:[0,0,0],projection_revision:2,max_hp:9,stats});
 call.resolve(op);await pending;equip.paint();
 assert.match($('pet-unequip-status').textContent,/HP 上限 10 → 9/);
 await equip.confirm();assert.equal(posts.length,1);
 x.pick(2).onclick();x.choose('pet-equipment-target','0');
 assert.match($('pet-equipment-preview').textContent,/HP 5\/9.*\n.*首空装备槽 0/);
 assert.equal(posts.length,1);
 const next=equip.confirm(),second=posts[1];
 assert.equal(second.path,'/api/pets/equipment/equip');
 assert.deepEqual(second.body.expected_pet,pet);
 const after=[...stats];after[12]=10;
 second.resolve({...second.body,kind:'pet_equipment',source_generation:2,profile_id:'test',status:'confirmed',
  inventory_observed:true,equipment_observed:true,stats_observed:true,partial_observed:false,
  observations:{inventory:{sequence:5,source_after:null},equipment:{sequence:6,item:3709,duration:36000},stats:{sequence:7,stats:after,synergy:0},rejection:null}});
 await next;
 assert.match($('pet-equipment-status').textContent,/HP 上限 9 → 10/);
 assert.equal(posts.length,2);
}
const goggles={item:3306,profile_id:'t1802-f7e6f5d68461127d2c080924bbf0e4a6429b26937f1c945bf181d28d00c27781',source_count:1,duration_type:1};
function withGoggles(change=()=>{}){
 const x=setup(),{pet,state,world,window}=x;
 window.GAME_CATALOG.items[3306]={name:'精确护镜(1阶)'};
 world.inventory.pocket[28]={...item(28,3306),duration:54000};
 Object.assign(pet,{equipment_slots:3,equipment_items:[0,0,0],equipment_durations:[0,0,0]});
 state.pet_equipment_capabilities.items[3306]={...goggles,required_level:0};
 state.pet_unequip_capabilities.items[3306]={...goggles};
 change(x);
 for(const ui of [x.hero,x.equip,x.remove])ui.sync(state);
 return x;
}
async function gogglesFlow(){
 const x=withGoggles(),{$,pet,world,equip,remove,posts}=x;
 x.pick(2).onclick();x.choose('pet-equipment-target','0');
 assert.equal(equip.choice.data.profile.item,3709);
 x.pick(28).onclick();
 assert.equal(equip.choice,null);assert.equal(equip.target,'');
 assert.match($('pet-equipment-preview').textContent,/精确护镜.*单独穿戴/);
 x.choose('pet-equipment-target','0');
 assert.match($('pet-equipment-preview').textContent,/精确护镜.*54000.*小白.*首空装备槽 0/);
 assert.equal(posts.length,0);
 const pending=equip.confirm(),call=posts[0];
 assert.equal(call.path,'/api/pets/equipment/equip');
 assert.deepEqual(call.body.expected_item,world.inventory.pocket[28]);
 assert.deepEqual(call.body.expected_pet,pet);
 assert.ok(remove.gate());assert.ok(x.hero.gate());
 const stats=[...pet.stats];stats[3]+=7;
 const op={...call.body,kind:'pet_equipment',source_generation:2,profile_id:goggles.profile_id,status:'confirmed',
  inventory_observed:true,equipment_observed:true,stats_observed:true,partial_observed:false,
  observations:{inventory:{sequence:1,source_after:null},equipment:{sequence:2,item:3306,duration:54000},stats:{sequence:3,stats,synergy:0},rejection:null}};
 const emit=(ui,operation)=>ui.event({epoch:7,type:'pet_equipment_operation',operation});
 for(const mutate of [o=>o.profile_id='test',o=>o.observations.equipment.item=3709,o=>o.observations.equipment.duration--,
  o=>o.expected_pet.generation++,o=>o.observations.stats.sequence=2]){
  const bad=clone(op);mutate(bad);emit(equip,bad);assert.ok(equip.busy);assert.equal(equip.operation,null);
 }
 delete world.inventory.pocket[28];
 Object.assign(pet,{projection_revision:2,stats,equipment_items:[3306,0,0],equipment_durations:[54000,0,0]});
 call.resolve(op);await pending;remove.paint();
 assert.equal(equip.operation.status,'confirmed');
 assert.match($('pet-equipment-status').textContent,/精确护镜.*服务器已确认/);
 x.pick(2).onclick();x.choose('pet-equipment-target','0');
 assert.equal(equip.choice,null);assert.equal(posts.length,1);
 // A later projection has the actual remaining duration. Never replace it with the catalog maximum.
 pet.equipment_durations[0]=53617;remove.paint();
 $('pet-unequip-preview').previous.children[0].children.at(-1).onclick();
 assert.match($('pet-unequip-preview').textContent,/精确护镜.*53617.*首空背包 3/);
 assert.equal(posts.length,1);
 const removing=remove.confirm(),second=posts[1];
 assert.equal(second.path,'/api/pets/equipment/unequip');
 assert.equal(second.body.expected_bag_slot,3);
 assert.deepEqual(second.body.expected_pet,pet);
 assert.equal(remove.request.item,3306);assert.equal(remove.request.duration,53617);
 const returned={...item(3,3306),duration:53617};
 const removed={...second.body,kind:'pet_equipment_unequip',item:3306,duration:53617,source_generation:2,profile_id:goggles.profile_id,
  status:'confirmed',inventory_observed:true,stats_before_observed:true,removal_observed:true,stats_after_observed:true,
  hidden_source_fields_verified:false,partial_observed:false,observations:{inventory:{sequence:4,item:returned},
   stats_before:{sequence:5,stats,synergy:0},removal:{sequence:6,storage:1,slot:0,equipment_slot:0,reason:0},
   stats_after:{sequence:7,stats:op.expected_pet.stats,synergy:0},rejection:null}};
 for(const change of [{slot:28},{item:3709},{duration:54000},{option:1},{option_level:1},{synergy:1},{synergy_level:1},{count:2}]){
  const bad=clone(removed);Object.assign(bad.observations.inventory.item,change);emit(remove,bad);
  assert.equal(remove.operation,null);assert.ok(remove.busy);
 }
 emit(remove,{...removed,profile_id:'test'});assert.equal(remove.operation,null);
 remove.cancel();await remove.confirm();assert.equal(posts.length,2);
 world.inventory.pocket[3]=returned;
 Object.assign(pet,{equipment_items:[0,0,0],equipment_durations:[0,0,0],projection_revision:3,stats:op.expected_pet.stats});
 emit(remove,removed);second.resolve({});await removing;
 assert.equal(remove.operation.status,'confirmed');assert.equal(remove.busy,false);
 assert.match($('pet-unequip-status').textContent,/实际返还.*背包 3.*精确护镜.*53617.*附加 0\/0.*协同 0\/0/);
 assert.equal(posts.length,2);
}
async function gogglesGates(){
 for(const change of [
  x=>delete x.state.pet_equipment_capabilities.items[3306],
  x=>x.state.pet_equipment_capabilities.items[3306].item=3709,
  x=>x.state.pet_equipment_capabilities.items[3306].profile_id='test',
  x=>x.state.pet_equipment_capabilities.items[3306].required_level=1,
  x=>x.state.pet_equipment_capabilities.items[3306].extra=true,
  x=>delete x.pet.provenance,
  x=>delete x.pet.budget,
  x=>x.pet.experience='18446744073709551616',
  x=>x.pet.equipment_durations[1]=1,
  x=>{x.pet.equipment_items[1]=3709;x.pet.equipment_durations[1]=1},
  ...[{duration:0},{duration:54001},{count:2},{option:1},{option_level:1},{synergy:1},{synergy_level:1},{extra:0}].map(fields=>x=>Object.assign(x.world.inventory.pocket[28],fields))
 ]){
  const x=withGoggles(change);
  x.choose('pet-equipment-source','28');x.choose('pet-equipment-target','0');
  assert.equal(x.equip.choice,null);await x.equip.confirm();assert.equal(x.posts.length,0);
 }
 for(const change of [
  x=>delete x.state.pet_unequip_capabilities.items[3306],
  x=>x.state.pet_unequip_capabilities.items[3306].item=3709,
  x=>x.state.pet_unequip_capabilities.items[3306].profile_id='test',
  x=>x.pet.equipment_durations[0]=54001,
  x=>{x.pet.equipment_items[1]=3709;x.pet.equipment_durations[1]=1},
  x=>{x.pet.equipment_items[1]=3306;x.pet.equipment_durations[1]=1}
 ]){
  const x=withGoggles(x=>{x.pet.equipment_items[0]=3306;x.pet.equipment_durations[0]=1;change(x)});
  x.choose('pet-unequip-source','0:0');
  assert.equal(x.remove.choice,null);await x.remove.confirm();assert.equal(x.posts.length,0);
 }
 const x=withGoggles(x=>{x.pet.equipment_items[1]=3306;x.pet.equipment_durations[1]=1});
 const old=x.$('pet-unequip-preview').previous.children[0].children.at(-1);
 x.pet.equipment_items[1]=3709;old.onclick();assert.equal(x.remove.choice,null);
 x.pet.equipment_items[1]=3306;x.choose('pet-unequip-source','0:1');
 assert.equal(x.remove.choice.data.profile.item,3306);
 x.window.onUUID=()=>{x.pet.equipment_items[1]=3709};
 await x.remove.confirm();assert.equal(x.posts.length,0);
}
async function staleAndBusy(){
 const invalid=setup();
 invalid.world.inventory.equipment[6]=null;
 invalid.choose('equipment-source','1');
 await invalid.hero.confirm();assert.equal(invalid.posts.length,0);
 const x=setup(),action=x.pick(1);
 x.world.inventory.pocket[1].option_level++;
 action.onclick();assert.equal(x.hero.choice,null);
 x.pick(2).onclick();
 x.world.inventory.pocket[2].duration--;
 x.choose('pet-equipment-target','0');
 assert.equal(x.equip.source,'');
 assert.match(x.$('pet-equipment-status').textContent,/已变化/);
 x.pet.equipment_items[0]=x.pet.equipment_durations[0]=0;
 x.pick(2).onclick();x.choose('pet-equipment-target','0');
 assert.ok(x.equip.choice);
 x.world.inventory.pocket[0].count++;
 await x.equip.confirm();assert.equal(x.equip.choice,null);
 delete x.world.inventory.equipment[6];
 x.pick(1).onclick();
 x.window.onUUID=()=>{void x.hero.confirm();x.world.inventory.pocket[1].option++};
 await x.hero.confirm();assert.equal(x.posts.length,0);
 x.pick(1).onclick();x.window.onUUID=null;
 const paint=x.hero.paint.bind(x.hero);
 x.hero.paint=()=>{paint();if(x.hero.flight)x.window.synergyUpgradeUI={busy:true}};
 await x.hero.confirm();assert.equal(x.posts.length,0);assert.equal(x.hero.busy,false);
 assert.ok(x.hero.gate());
}
(async()=>{
 for(const test of [heroFlow,petFlow,gogglesFlow,gogglesGates,staleAndBusy]){await test();console.log('PASS',test.name)}
})().catch(error=>{console.error(error);process.exitCode=1});
