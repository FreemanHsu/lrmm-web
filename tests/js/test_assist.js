'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {Assist,order}=require('../../web/src/gameplay/assist.js');
class Node extends EventTarget{
 constructor(){super();this.value='';this.children=[]}
 append(...args){this.children.push(...args)}
 setAttribute(k,v){this[k]=v}
 replaceChildren(...args){this.children=args;this.value=args[0]?.value??''}
}
function setup(t){
 global.document=new Node();
 global.Option=class{constructor(label,value){Object.assign(this,{label,value})}};
 const pet={place:'team',id:'pet1',hp:20,max_hp:50,mp:12};
 const player={stats:{hp:40}};
 const skill={key:'bite',name:'猛咬',level:1,pet:true,enemy:true,mp:4};
 const g={target:'a',version:3,max_hp:100,skills:{rows:[skill]},bag:[
  {id:'small',kind:8344,qty:1},{id:'other',kind:4339,qty:1},{id:'big',kind:4338,qty:1}]};
 const w={player,game:g,map:'003'};
 const sent=[];
 const net={connected:true,generation:7,gameOp:{},state:{world:w,entry_generation:9,ready:true},game:(...args)=>sent.push(args)};
 const game={w,net,panel:new Node(),pets:{selected:()=>pet,list:new Node()},enemy:()=>({id:'a'}),monsters:new Node()};
 const assist=new Assist(game,{make:()=>new Node(),line:()=>new Node()},new Node());
 t.after(()=>assist.clear());
 assist.sync();
 function arm(){assist.med.checked=true;assist.pet.checked=true;assist.arm()}
 return {game,net,sent,w,g,player,pet,skill,assist,arm};
}

test('disabled until opt-in during active attack, strict threshold and large-first',t=>{
 const {assist,player,g,arm,sent}=setup(t);
 assist.send();assert.equal(sent.length,0);
 g.target='';arm();assist.send();assert.equal(sent.length,0);
 g.target='a';arm();
 assert.equal(assist.skill.value,'bite');
 player.stats.hp=39;
 assist.send();assert.deepEqual(sent,[['use',{mode:'auto',target:'big'}]]);
 assist.until=0;assist.send();assert.equal(sent.length,1);
 g.version++;g.bag[2].qty=0;assist.send();
 assert.deepEqual(sent[1],['use',{mode:'auto',target:'small'}]);
 g.version++;assist.until=0;player.stats.hp=40;assist.send();
 assert.deepEqual(sent[2],['cast',{mode:'auto',key:'bite',other:'pet1',target:'a'}]);
});

test('never resends unresolved requests and yields to manual casts',t=>{
 const {assist,net,g,arm,sent}=setup(t);arm();
 net.gameOp.id='pending';assist.send();net.gameOp.id=null;
 g.skills.casting='heal';assist.send();g.skills.casting='';
 net.busy=true;assist.send();net.busy=false;
 assist.manual();assist.send();
 assert.deepEqual(sent,[]);
 assist.until=0;net.state.world={game:{...g,version:4}};assist.send();
 assert.deepEqual(sent,[]);
});

test('automatic healing leaves new medicines alone and waits while a target or confirmation is open',t=>{
 const {game,g,assist,player,sent}=setup(t);
 assist.med.checked=true;assist.arm();player.stats.hp=9;
 game.npcs={desk:{modal:{}}};
 assist.send();assert.deepEqual(sent,[]);
 game.npcs.desk.modal=null;
 g.bag=[4368,8620,3704,4376,8115].map(kind=>({id:String(kind),kind,qty:2}));
 assist.send();assert.deepEqual(sent,[]);
 g.bag.push({kind:8344,id:'classic',qty:1});assist.send();
 assert.deepEqual(sent,[['use',{target:'classic',mode:'auto'}]]);
});

test('stop conditions disarm without reopening another target',t=>{
 const {assist,game,net,pet,g,arm,sent}=setup(t);
 for(const [obj,key,value] of [[net,'connected',false],[net,'generation',8],[g,'target','b'],[g,'target',''],
  [g,'rest',true],[g,'solo','other'],[pet,'id','other'],[pet,'hp',0],[document,'hidden',true]]){
  const before=obj[key];arm();assert.ok(assist.lock);
  obj[key]=value;assist.send();obj[key]=before;
  assert.equal(assist.lock,null,key);assist.sync();assist.send();
 }
 arm();game.monsters.dispatchEvent(new Event('change'));assist.send();
 arm();game.pets.list.dispatchEvent(new Event('change'));assist.send();
 arm();assist.med.checked=assist.pet.checked=false;assist.arm();assist.send();
 assert.deepEqual(sent,[]);
});

test('effective pet MP, cooldown, injured pet only, no enemy for self-cast',t=>{
 const {w,pet,skill}=setup(t);
 pet.effective_mp=1;assert.equal(order(w,pet,'bite',false),null);
 pet.effective_mp=5;skill.remaining_ms=50;assert.equal(order(w,pet,'bite',false),null);
 Object.assign(skill,{key:'pet_mend',enemy:false,remaining_ms:0});
 assert.deepEqual(order(w,pet,'pet_mend',false),['cast',{mode:'auto',key:'pet_mend',other:'pet1'}]);
 pet.hp=pet.max_hp;assert.equal(order(w,pet,'pet_mend',false),null);
});

test('potion works independently without a pet, never buys stock or uses MP items',t=>{
 const {g,game,assist,player,sent}=setup(t);
 game.pets.selected=()=>null;
 assist.med.checked=true;assist.arm();player.stats.hp=9;assist.send();
 assert.deepEqual(sent,[['use',{target:'big',mode:'auto'}]]);
 g.version++;assist.until=0;g.bag=g.bag.filter(i=>i.kind===4339);assist.send();
 assert.equal(sent.length,1);
});

test('manual stop and replacement orders disarm before any ACK, including rejected orders',t=>{
 const {assist,arm,sent,g,game}=setup(t);
 for(const id of ['battle-stop','battle-attack','game-rest','pet-attack','pet-follow']){
  arm();assert.ok(assist.timer);
  game.panel.closest=()=>({id});
  game.panel.dispatchEvent(new Event('click'));
  assert.equal(assist.timer,null);assert.equal(assist.lock,null);assert.equal(assist.med.checked,false);
  assert.match(assist.note.textContent,/已关闭/);
  g.version++;assist.sync();assist.send();
  assert.deepEqual(sent,[]);
 }
});
test('another login at an equal version has no pending preference or prior send watermark',t=>{
 const {assist,arm,net,sent}=setup(t);
 arm();assist.send();assert.equal(sent.length,1);
 assist.clear(true);net.generation++;
 assert.equal(assist.lock,null);assert.equal(assist.skill.value,'');assert.equal(assist.until,0);
 assist.sync();assert.equal(assist.timer,null);assert.equal(assist.pet.checked,false);
 arm();assist.send();assert.equal(sent.length,2);
});
