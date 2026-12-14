'use strict';
// Production roster reducer + PetUI. Synthetic DOM and transport, no network.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element {
 constructor(tag='div'){
  this.tagName=tag;this.dataset={};this.children=[];this.handlers={};this.textContent='';this.value='';
  this.classList={toggle:(name,on)=>{this[name]=on}};
  this.style={setProperty:(key,value)=>{this.style[key]=value}};
 }
 set innerHTML(_){throw Error('pet and species names must be literal text')}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 after(node){this.next=node}
 addEventListener(type,fn){this.handlers[type]=fn}
 removeEventListener(type){delete this.handlers[type]}
 querySelectorAll(){return this.children}
 setAttribute(key,value){this[key]=value}
}
const nodes=new Map(),document=new Element(),window={},sent=[];
const $=document.getElementById=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)};
document.createElement=tag=>new Element(tag);
const context=vm.createContext({document,window,structuredClone,Image:class{},GAMEPLAY_ASSETS:{},
 GAME_CATALOG:{items:{},monsters:{208:{name:'<邦迪>'}}},Option:Element,crypto:{randomUUID:()=>'sample'}});
for(const file of ['gameplay-ui','pet-ui'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),context);
const live={ready:true,epoch:1,generation:2,pending:new Set(),post(path,body){
 sent.push({path,body});return new Promise(()=>{});
}};
const game=window.gameplay=new window.GameplayUI({live},{}),pet=window.petUI=new window.PetUI({live});
const grid=$('pet-pocket-grid'),slots=$('pet-summon-slots');
for(let n=0;n<3;n++){const cell=new Element();cell.dataset.summonSlot=String(n);slots.append(cell)}
let previews=0;
pet.configurePocketDrag({gate:()=>'',summonElement:slots,onSummonPreview:()=>previews++});
const care=$('pet-detail').next,guide=$('pet-pocket-status').next,active=slots.children[0];
const row={storage:1,slot:0,resource:208,name:'<script>测试</script>',level:18,generation:4,
 hp:0,max_hp:100,stats:[...Array(10).fill(1),0,22,100,60],stats_current:true,
 experience:'18446744073709551612',base_experience:'18446744073709551611',next_experience:'18446744073709551615',
 projection_revision:0,variant:0,equipment_slots:0};
const world={player:{hp:12,max_hp:12},pet_roster_revision:1,pets_snapshot_complete:true,skills_snapshot_complete:true,
 inventory:{pocket:{},equipment:{}},pickup_pending:{},combat:{},entities:{},drops:{},
 pets:{'1:0':row,'0:0':{...row,storage:0,generation:5}}};
function sync(){game.sync(world);pet.sync({world})}
function owner(opcode,patch){
 const pets=structuredClone(world.pets),p=pets['0:0'];
 p.projection_revision++;Object.assign(p,patch);
 const e={type:'owner_pets',epoch:1,revision:world.pet_roster_revision+1,opcode,pets,actors_removed:[],actors_added:[]};
 game.event(e);pet.event(e);
}
const stats=(hp,mp,provenance='stats')=>({hp,stats:[...Array(10).fill(1),hp,mp,100,60],provenance});
function level(){owner(0xb8,{level:world.pets['0:0'].level+1,...stats(100,60,'level')})}
function select(){grid.children[0].onclick();grid.handlers.click()}
sync();
assert.match(active.textContent,/Lv\.18[\s\S]*HP 0\/100 · MP 22\/60[\s\S]*25% · 升级还需 3 经验/);
assert.equal(active.style['--pet-xp'],'25%');
// Full party plus full pocket cannot be solved by recalling first.
const savedPets=world.pets;
world.pets={...savedPets};
for(let i=1;i<3;i++)world.pets['0:'+i]={...row,storage:0,slot:i};
for(let i=1;i<20;i++)world.pets['1:'+i]={...row,slot:i};
sync();select();
assert.match(care.children[1].textContent,/口袋和出战槽都已满.*仓库寄存/);
assert.equal($('pet-recall-source').disabled,true);
delete world.pets['1:6'];pet.paint();
assert.match(care.children[1].textContent,/出战槽已满，请先收回/);
assert.equal(sent.length,0);
world.pets=savedPets;sync();
// The roster survives a transport transition in memory. Never use it as
// current HP/MP, including if the same slot and generation reappear.
select();
for(const phase of ['transitioning','reconnecting']){
 live.ready=false;pet.event({type:'phase',phase});
 assert.match(active.textContent,/待同步/);assert.doesNotMatch(active.textContent,/HP 0\/100/);
 assert.match($('pet-detail').children[0].textContent,/HP \/ MP 待同步/);
 assert.match($('pet-recall-source').children[1].textContent,/HP \/ MP 待同步/);
 assert.match($('actor-health').textContent,/HP \/ MP 待同步/);
 if(phase==='transitioning')live.entryGeneration=7;else live.generation++;
 live.ready=true;pet.paint();
 assert.match(active.textContent,/待同步/);
 assert.equal($('pet-recall-source').disabled,true);
 const previous=world.pets['0:0'];
 world.pets['0:0']={...previous,...stats(37,19)};sync();
 assert.match(active.textContent,/HP 37\/100 · MP 19\/60/);
 assert.match(window.PetUI.vitals(previous),/待同步/);
 select();
}
owner(0xbc,{...stats(31,17),stats_current:false});
assert.match(active.textContent,/HP \/ MP 待同步/);
owner(0xbc,{...stats(30,17),hp:31,stats_current:true});
assert.match(active.textContent,/HP \/ MP 待同步/);
owner(0xbc,stats(31,17));
assert.match(active.textContent,/HP 31\/100 · MP 17\/60/);
for(const experience of [null,30,'01','18446744073709551616','18446744073709551615','123']){
 owner(0xb6,{provenance:'experience',experience});assert.match(active.textContent,/待同步/);
 assert.doesNotMatch(active.textContent,/%/);assert.equal(active.style['--pet-xp'],'0%');
}
owner(0xb6,{provenance:'experience',experience:row.experience});
level();assert.equal(pet.growthWarning(0),'');
owner(0xbc,stats(41,20));
assert.match(pet.growthWarning(0),/HP、MP 回落/);assert.equal(pet.growthWarning(1),'');
assert.match(active.textContent,/HP 41\/100 · MP 20\/60/);
assert.equal(active['pet-warning'],true);
owner(0xbd,stats(100,30,'stat_delta'));assert.match(pet.growthWarning(0),/升级后 MP 回落/);
owner(0xbd,stats(100,60,'stat_delta'));assert.equal(pet.growthWarning(0),'');
owner(0xbc,stats(1,0));assert.equal(pet.growthWarning(0),'','ordinary lower stats are not a level rollback');
level();owner(0xbc,{...stats(40,20),generation:6});assert.equal(pet.growthWarning(0),'');
level();owner(0xbd,stats(80,60,'stat_delta'));owner(0xbc,stats(70,40));assert.equal(pet.growthWarning(0),'');
// Observed 1131 order, including the intervening B6. Synthetic values.
level();owner(0xb6,{provenance:'experience',experience:'156969'});owner(0xbc,stats(88,36));
assert.match(pet.growthWarning(0),/HP、MP 回落/);
owner(0xbd,stats(100,60,'stat_delta'));assert.equal(pet.growthWarning(0),'');
level();owner(0xb6,stats(90,60,'experience'));owner(0xbc,stats(75,36));
assert.equal(pet.growthWarning(0),'','an inconsistent XP update breaks the chain');
level();owner(0xbc,stats(30,60));assert.match(pet.growthWarning(0),/HP 回落/);
sync();assert.equal(pet.growthWarning(0),'','snapshots never replay warnings');
level();owner(0xbc,stats(40,60));owner(0x6e,{variant:1,status:1});assert.equal(pet.growthWarning(0),'');
assert.match(active.textContent,/待复活/);
select();assert.match(care.children[0].textContent,/<script>测试<\/script>.*升级还需 3/);
assert.equal(grid.children[0].selected,true);assert.equal(care.children.length,3,'only two free slots');
const stale=care.children[1];
game.localPickupRequest={epoch:live.epoch,world,request_id:'core'};
world.inventory_operation={kind:'pickup_core',request_id:'core',drop:{kind:1,resource:208},status:'pending'};pet.paint();
assert.match(guide.textContent,/<邦迪>核心拾取中/);assert.doesNotMatch(guide.textContent,/已确认/);
stale.onclick();assert.equal(pet.selection,null);
for(const status of ['conflict','unconfirmed']){
 world.inventory_operation.status=status;pet.paint();assert.match(guide.textContent,/勿重复拾取/);
 assert.equal(care.children.filter(n=>n.tagName==='button').length,0);
}
world.pets['1:1']={...row,slot:1,generation:12};pet.paint();
assert.doesNotMatch(grid.children[1].dataset.petCare,/同种/,'the roster alone cannot confirm a pickup');
world.inventory_operation.status='confirmed';pet.paint();assert.match(guide.textContent,/已确认拾取<邦迪>核心/);
for(const slot of [0,1])assert.match(grid.children[slot].dataset.petCare,/同种/);
game.localPickupRequest=null;pet.paint();assert.match(guide.textContent,/恢复的核心拾取记录/);
world.inventory_operation.prior_session=true;pet.paint();assert.doesNotMatch(guide.textContent,/已确认拾取/);
assert.doesNotMatch(grid.children[0].dataset.petCare,/同种/);
world.inventory_operation=null;pet.paint();
const old=care.children[1];world.pets['1:0'].generation++;old.onclick();assert.equal(pet.selection,null);
world.pets['1:0'].variant=1;pet.paint();assert.match(care.children[1].textContent,/需先复活/);
world.pets['1:0'].variant=0;pet.paint();
care.children[1].onclick();game.selectedPet=null;grid.handlers.click();
assert.equal(pet.selection,null);assert.equal($('pet-summon-confirm').disabled,true);
select();care.children[2].onclick();$('pets-panel').hidden=true;pet.closePocketDrag();
assert.equal(pet.selection,null);$('pets-panel').hidden=false;pet.paint();
care.children[2].onclick();sync();assert.equal(pet.selection,null);select();
const before=JSON.stringify(world.pets);
care.children[1].onclick();assert.equal(previews,4);assert.equal(pet.selection.active,1);
$('pet-summon-cancel').onclick();assert.equal(pet.selection,null);assert.equal(sent.length,0);
care.children[2].onclick();assert.equal(pet.selection.active,2);assert.equal(sent.length,0);
$('pet-summon-confirm').onclick();$('pet-summon-confirm').onclick();
assert.equal(sent.length,1);assert.equal(sent[0].path,'/api/pets/summon');
assert.equal(sent[0].body.active_slot,2);assert.equal(sent[0].body.expected_source.hp,0);
assert.equal(JSON.stringify(world.pets),before);
console.log('Pet care: exact XP, current HP/MP, scoped level warnings, core receipts and explicit summon preview passed.');
