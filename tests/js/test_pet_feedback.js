'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {PetSlots,RemakePets}=require('../../web/src/gameplay/pets.js');

function fixture(){
 const a={id:'a',kind:2,place:'pocket',slot:0,hp:0,level:4};
 const b={...a,id:'b',slot:1,hp:5};
 const make=()=>({dataset:{},append(){},setAttribute(k,v){this[k]=v},getAttribute(k){return this[k]},
  removeAttribute(k){delete this[k]}});
 const ui={make,showFace(){},clearFace(){},set(node,text){node.textContent=text}};
 const state={epoch:1,entry_generation:2,ready:true,world:{game:{version:3},player:{id:'10'}}};
 const calls=[],net={connected:true,state,game:(...args)=>calls.push(args)};
 const pets=Object.assign(Object.create(RemakePets.prototype),{
  ui,game:{net},list:{value:'',onchange(){slots.highlight()}},version:3,
  data:{near:true,list:[a,b],names:{2:'小龙'}}});
 const slots=new PetSlots(pets);
 slots.sections.pocket.section.open=true;
 slots.refresh();
 const cell=(i,place='pocket')=>slots.sections[place].cells[i].card;
 const click=i=>{const c=cell(i);c.onpointerdown();c.onclick({detail:1})};
 return {a,b,pets,slots,click,cell,calls,note:()=>slots.note.textContent};
}

test('selection remains identifiable without copying mutable status, levels or slot into the announcement',()=>{
 const {a,click,slots,cell,note,calls}=fixture();
 click(0);
 assert.match(cell(0).title,/待复活/);
 a.hp=22;a.level++;
 slots.refresh();
 assert.doesNotMatch(cell(0).title,/待复活/);
 assert.equal(note(),'已选择 小龙');
 a.hp=0;a.slot=2;
 slots.refresh();
 assert.match(cell(2).title,/口袋3 .*待复活/);
 assert.equal(cell(2)['aria-pressed'],'true');
 assert.equal(cell(0)['aria-pressed'],'false');
 assert.equal(note(),'已选择 小龙');
 assert.deepEqual(calls,[]);
});

test('another instance of the same kind, loss of the selection and character reset clear only the old selection',()=>{
 const {a,click,pets,slots,note}=fixture();
 click(0);
 pets.list.value='b';pets.list.onchange();
 assert.equal(note(),'');
 click(1);
 assert.equal(note(),'已选择 小龙');
 for(const {section} of Object.values(slots.sections))section.open=false;
 pets.data.list=[a];pets.list.value='';
 slots.refresh();
 assert.equal(note(),'');
 click(0);
 slots.clear();
 assert.equal(note(),'');
});

test('drag, cancel, refusal, swap, move and stale gesture announcements survive refresh and selection changes',()=>{
 const {click,pets,slots,cell,note,calls}=fixture();
 function check(expected){
  pets.list.value='';pets.list.onchange();slots.refresh();
  assert.match(note(),expected);
 }
 function drag(){
  click(0);cell(1).onpointerdown();
  cell(1).ondragstart({dataTransfer:{setData(){}}});
 }
 drag();check(/拖动中/);
 cell(1).ondragend();check(/已取消/);
 click(0);cell(0,'team').onclick({detail:0});check(/这只宠物无法出战，请先复活/);
 drag();cell(0).ondrop({preventDefault(){}});check(/交换至口袋1/);
 click(1);click(2);check(/移至口袋3/);
 click(0);cell(1).onpointerdown();pets.version++;cell(1).onclick({detail:1});
 check(/状态已改变/);
 assert.deepEqual(calls,[['pet_pocket',{target:'b',slot:0}],['pet_pocket',{target:'b',slot:2}]]);
});

test('the last move request is retired when synthesis replaces the parents with a new instance',()=>{
 const {a,b,click,slots,pets,note,calls}=fixture();
 a.hp=5;b.slot=2;
 slots.refresh();
 click(2);click(1);
 b.slot=1;slots.refresh();
 const request=note();
 pets.list.value=a.id;pets.list.onchange();
 slots.refresh();
 assert.equal(note(),request);
 pets.data.list=[{...a,id:'result'}];pets.list.value='';
 slots.refresh();
 assert.equal(note(),'');
 assert.match(request,/上次请求.*移至口袋2.*请核对操作回执/);
 assert.deepEqual(calls,[['pet_pocket',{target:'b',slot:1}]]);
});

test('the last swap request belongs to both instances and cannot clear newer feedback',()=>{
 for(const lost of ['a','b']){
  const {a,b,click,slots,pets,cell,note}=fixture();
  cell(1).onpointerdown();
  cell(1).ondragstart({dataTransfer:{setData(){}}});
  cell(0).ondrop({preventDefault(){}});
  a.slot=1;b.slot=0;
  slots.refresh();
  assert.match(note(),/上次请求.*交换至口袋1/);
  pets.data.list=pets.data.list.map(p=>p.id===lost?{...p,id:'replacement'}:p);
  slots.refresh();
  assert.equal(note(),'');
  click(0);click(2);
  click(1);cell(0,'team').onclick({detail:0});
  pets.data.list=pets.data.list.filter(p=>p.slot!==0);
  slots.refresh();
  assert.match(note(),/这只宠物无法出战，请先复活/);
 }
});

test('a full HP stone remains selectable but cannot be fielded or exchanged into a team',()=>{
 const {a,click,slots,cell,calls,note}=fixture();
 Object.assign(a,{hp:46,state:'石化',petrified:true,sex:'雄',focus:'敏'});
 slots.refresh();click(0);
 assert.match(cell(0).title,/\[敏\]小龙 雄 .*石化/);
 cell(0).onpointerdown();cell(0).onclick({detail:2});
 assert.match(note(),/复活/);
 cell(0,'team').onclick({detail:0});
 assert.match(note(),/复活/);
 assert.deepEqual(calls,[]);
});
