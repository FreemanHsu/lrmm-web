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
