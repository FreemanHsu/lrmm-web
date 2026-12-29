'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {PetSlots,RemakePets}=require('../../web/src/gameplay/pets.js');

function slotFixture(){
 const list=[{id:'a',place:'team',slot:2,hp:42},{id:'b',place:'pocket',slot:0,hp:12},
  {id:'c',place:'pocket',slot:1,hp:0},{id:'d',place:'vault',slot:79,hp:20}];
 const calls=[];
 const state={epoch:2,entry_generation:7,ready:true,world:{game:{version:1},player:{id:'1'}}};
 const net={connected:true,state,game:(...args)=>calls.push(args)};
 const make=()=>({dataset:{},append(){},setAttribute(){},getAttribute(){}});
 const pets={ui:{make},game:{net,npcs:{authorized:()=>true}},vaultReady:RemakePets.prototype.vaultReady,version:1,data:{list,near:true,vault_near:true},list:{value:'',onchange(){}},
  selected:()=>list.find(p=>p.id===pets.list.value),label:p=>p.id};
 const slots=new PetSlots(pets);
 const cell=(place,i)=>slots.sections[place].cells[i].card;
 const click=(place,i)=>{const c=cell(place,i);c.onpointerdown();c.onclick({detail:1})};
 const drag=(place,i)=>{
  const c=cell(place,i);
  c.onpointerdown();
  c.ondragstart({dataTransfer:{setData(){}},preventDefault(){}});
  return (to,j)=>cell(to,j).ondrop({preventDefault(){}});
 };
 return {calls,slots,cell,click,drag,net,pets,state};
}

test('slot clicks select a particular pet, then send a single zero-indexed move to an empty cell',()=>{
 const {calls,click,pets}=slotFixture();
 click('pocket',0);
 assert.equal(pets.list.value,'b');
 assert.deepEqual(calls,[]);
 click('team',1);
 assert.deepEqual(calls,[['pet_team',{target:'b',slot:1}]]);
});

test('drag swap targets both original instances through the asset version, consuming the gesture once',()=>{
 const {calls,drag}=slotFixture();
 const drop=drag('vault',79);
 drop('team',2);drop('pocket',0);
 assert.deepEqual(calls,[['pet_team',{target:'d',slot:2}]]);
});

test('a stale gesture cannot issue an action for a replacement, another owner or a disconnected viewer',()=>{
 for(const change of [
  ({pets})=>pets.version++,({state})=>state.world.game.version++,({state})=>state.epoch++,
  ({state})=>state.entry_generation++,({state})=>state.world.player.id='other',
  ({net})=>net.gameOp={id:'pending'},({net})=>net.connected=false,({net})=>net.busy=true,
  ({pets})=>pets.data.list[1].id='other',({pets})=>pets.list.value='d'
 ]){
  const f=slotFixture(),drop=f.drag('pocket',0);
  change(f);drop('vault',79);assert.deepEqual(f.calls,[]);
 }
});

test('dead pets cannot enter the team through swaps and remote vault operations stay disabled',()=>{
 const {calls,pets,drag,slots}=slotFixture();
 drag('team',2)('pocket',1);
 drag('pocket',1)('team',0);
 drag('pocket',0)('pocket',0);
 pets.data.vault_near=false;
 drag('pocket',0)('vault',0);
 drag('vault',79)('pocket',0);
 for(const i of [-1,3,0.5,NaN])slots.transfer(slots.capture('pocket',0),'team',i);
 assert.deepEqual(calls,[]);
});

test('double click recalls or deploys into a free slot, never a swap or vault transfer',()=>{
 function double(f,place,slot){
  f.click(place,slot);
  const c=f.cell(place,slot);c.onpointerdown();c.onclick({detail:2});
 }
 const f=slotFixture();
 double(f,'team',2);double(f,'pocket',0);double(f,'pocket',1);double(f,'vault',79);
 assert.deepEqual(f.calls,[['pet_pocket',{target:'a',slot:2}],['pet_team',{target:'b',slot:0}]]);
 f.pets.data.list.push({id:'e',place:'team',slot:0,hp:3},{id:'f',place:'team',slot:1,hp:7});
 double(f,'pocket',0);
 assert.equal(f.calls.length,2);
 assert.match(f.slots.note.textContent,/已满/);
});

function draft(){
 const f=slotFixture(),{pets,slots}=f;
 Object.setPrototypeOf(pets,RemakePets.prototype);
 delete pets.label;
 pets.game.world={canvas:{dataset:{}}};
 pets.slots=slots;pets.ui.el=()=>({});
 pets.main={value:''};pets.sub={value:''};pets.paint=()=>{};
 pets.careCancel={focus(){}};pets.careNote={};
 pets.unlockReview={hidden:true};pets.unlockDetail={};
 pets.data.revive_cost=30;
 return f;
}

test('a parent drop uses the dragged identity and consumes no item, currency or move',()=>{
 const {pets,slots,drag,click,calls}=draft();
 click('pocket',1);
 const repeat=drag('pocket',0);
 slots.parentDrop(pets.main);
 repeat('team',0);
 assert.equal(pets.main.value,'b');
 assert.equal(pets.list.value,'c');
 pets.data.list[2].hp=1;
 drag('pocket',1);slots.parentDrop(pets.sub);
 assert.deepEqual([pets.main.value,pets.sub.value],['b','c']);
 drag('pocket',0);slots.parentDrop(pets.sub);
 assert.deepEqual([pets.main.value,pets.sub.value],['','b']);
 assert.deepEqual(calls,[]);
});

test('invalid, cancelled or stale drags cannot replace an existing draft',()=>{
 for(const edit of [
  f=>f.net.generation=12,f=>f.net.connected=false,f=>f.state.world.game.version++,
  f=>f.pets.data.list[1].protected=true,f=>f.pets.data.list[1].petrified=true,
  f=>f.pets.data.list[1].gear={kind:1330},f=>f.pets.data.list[1].id='new',
  f=>f.cell('pocket',0).ondragend(),f=>f.pets.cancel()
 ]){
  const f=draft();
  f.pets.main.value='c';f.drag('pocket',0);
  edit(f);f.slots.parentDrop(f.pets.main);
  assert.equal(f.pets.main.value,'c');assert.deepEqual(f.calls,[]);
 }
 for(const [place,index] of [['team',2],['pocket',1],['vault',79]]){
  const f=draft();f.drag(place,index);f.slots.parentDrop(f.pets.main);
  assert.equal(f.pets.main.value,'');assert.deepEqual(f.calls,[]);
 }
});

test('double click at a caretaker opens care only, an old session or price cannot pay',()=>{
 for(const edit of [f=>f.net.contact={revision:6},f=>f.pets.version++,f=>f.pets.data.revive_cost++,f=>f.pets.data.near=false]){
  const f=draft(),{pets,click,cell,calls}=f;
  pets.data.list[1].petrified=true;
  click('pocket',0);
  const c=cell('pocket',0);c.onpointerdown();c.onclick({detail:2});
  assert.equal(pets.careCancel.hidden,false);
  assert.match(pets.careNote.textContent,/口袋1/);
  assert.deepEqual(calls,[]);
  edit(f);pets.act('revive');
  assert.equal(pets.careCancel.hidden,true);assert.deepEqual(calls,[]);
 }
 const {pets,calls,click,cell}=draft();
 pets.data.list[0].hp=0;
 click('team',2);const c=cell('team',2);c.onpointerdown();c.onclick({detail:2});
 assert.equal(pets.careCancel.hidden,false);
 assert.deepEqual(calls,[]);
 pets.act('revive');
 assert.deepEqual(calls,[['pet_revive',{target:'a',price:'30'}]]);
});

test('protection is independent of comparison, binding and storage, and unlocking is explicit',()=>{
 const {pets,calls,click}=draft();
 click('vault',79);pets.reference='c';
 const p=pets.selected();p.bound=true;
 pets.protect(false);
 assert.deepEqual(calls,[['pet_protect',{target:'d'}]]);
 p.protected=true;
 pets.protect(false);assert.equal(pets.unlockReview.hidden,false);
 pets.cancel();pets.protect(true);
 assert.equal(calls.length,1);
 pets.protect(false);pets.protect(true);pets.protect(true);
 assert.deepEqual(calls[1],['pet_unprotect',{target:'d',confirm:true}]);
 assert.equal(calls.length,2);assert.equal(pets.reference,'c');assert.equal(p.bound,true);
});

test('an unlock cannot survive a changed owner, stale asset version or replaced instance',()=>{
 for(const edit of [f=>f.state.epoch++,f=>f.net.generation=10,f=>f.state.world.player.id='2',
  f=>f.pets.version++,f=>f.net.gameOp={id:'pending'},f=>f.pets.selected().slot++,
  f=>f.pets.selected().id='new',f=>f.pets.list.value='c',f=>f.net.connected=false]){
  const f=draft();f.click('pocket',0);
  f.pets.selected().protected=true;f.pets.protect(false);
  edit(f);f.pets.protect(true);
  assert.deepEqual(f.calls,[]);assert.equal(f.pets.unlockReview.hidden,true);
 }
});
