'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakePets,destination,preview}=require('../../web/remake-pets.js');
const {RemakeGame}=require('../../web/remake-game.js');
const {RemakeConnection}=require('../../web/remake-connection.js');

const first={id:'a',kind:2,place:'team',slot:0,hp:40};
const other={id:'b',kind:2,place:'team',slot:2,hp:40};
const core={id:'c',kind:85,place:'pocket',slot:0,hp:0};
const input=n=>({validity:{},value:String(n),valueAsNumber:Number(n)});

test('first free slot, swaps, dead cores, range and capacity use server slot numbering',()=>{
 const list=[first,other,core];
 const next=(p,key,n='',near=false)=>destination(list,p,key,input(n),near);
 assert.equal(next(first,'team').slot,1);
 assert.equal(next(first,'team',3).other.id,'b');
 assert.equal(next(first,'team',1),undefined);
 assert.equal(next(first,'pocket',1),undefined);
 assert.equal(next(core,'team'),undefined);
 assert.equal(next(core,'vault',80),undefined);
 assert.equal(next(core,'vault',80,true).slot,79);
 assert.equal(next({...core,place:'vault'},'pocket'),undefined);
 for(const n of [0,1.5,-1,4,NaN])assert.equal(next(first,'team',n),undefined);
 assert.equal(destination([...list,{...other,id:'d',slot:1}],first,'team',input(''),true),undefined);
});

function fixture(){
 const ui=Object.create(RemakePets.prototype),calls=[];
 ui.data={list:[first,other,core],near:true,mix_skill:1,previews:[{main:'a',sub:'c',kind:53,allowed:true,cost:200,chance:80}]};
 ui.list={value:'a'};ui.main={value:'a'};ui.sub={value:'c'};ui.slot=input(3);
 ui.version=2;
 const els={'pet-confirm':{focus(){}},'pet-review':{}};
 ui.ui={el:key=>els[key]};
 ui.game={net:{game:(...args)=>calls.push(args)},enemy:()=>({id:'m1'}),
  world:{canvas:{dataset:{}},move:(...args)=>calls.push(args)}};
 ui.paint=()=>{};
 return {ui,calls};
}

test('mix requires a directed preview, fresh review, exact instances and unlocked operation',()=>{
 const {ui,calls}=fixture();
 const r=ui.data.previews[0];
 assert.equal(preview(ui.data,'c','a'),undefined);
 assert.equal(preview(ui.data,'a','a'),undefined);
 ui.mix(true);ui.mix(false);ui.cancel();ui.mix(true);
 ui.mix(false);ui.main.value='b';ui.mix(true);ui.main.value='a';
 ui.mix(false);ui.version++;ui.mix(true);
 ui.mix(false);r.chance--;ui.mix(true);
 ui.mix(false);ui.data.near=false;ui.mix(true);ui.data.near=true;
 ui.mix(false);r.allowed=false;ui.mix(true);r.allowed=true;
 ui.mix(false);ui.game.net.gameOp={id:'pending'};ui.mix(true);ui.game.net.gameOp=null;
 assert.deepEqual(calls,[]);
 ui.mix(false);ui.mix(true);ui.mix(true);
 assert.deepEqual(calls,[['pet_mix',{target:'a',other:'c',confirm:true}]]);
});

test('a stale pointer cannot move a replacement pet or fall through to owner movement',()=>{
 const {ui,calls}=fixture();
 ui.act('move');const old=ui.walk;
 ui.list.value='b';ui.point(old,{x:5,y:9});
 ui.cancel();ui.act('move');ui.point(old,{x:5,y:9});
 assert.deepEqual(calls,[]);
 ui.point(ui.walk,{x:5,y:9});ui.act('attack');ui.act('follow');
 ui.list.value='a';ui.act('team');
 ui.list.value='c';ui.act('attack');ui.act('move');ui.act('follow');
 assert.deepEqual(calls,[['pet_move',{target:'b',x:5,y:9}],['pet_attack',{target:'b',other:'m1'}],
  ['pet_follow',{target:'b'}],['pet_team',{target:'a',slot:2}]]);
});

test('public companions interpolate by instance and disappear on the first absent snapshot',t=>{
 const game=Object.create(RemakeGame.prototype);
 game.images=new Map();
 const actors=new Map();
 global.GAMEPLAY_ASSETS={};global.WorldNavigation={gridToWorld:(x,y)=>({x,y})};
 t.after(()=>{delete global.GAMEPLAY_ASSETS;delete global.WorldNavigation});
 game.syncActors(actors,[{...first,cell:[1,2]},{...other,cell:[1,3]}],1000);
 game.syncActors(actors,[{...other,cell:[2,3]}],1100);
 assert.equal(actors.size,1);
 assert.deepEqual(actors.get('b').from,{x:1,y:3});
 assert.deepEqual(actors.get('b').to,{x:2,y:3});
 game.syncActors(actors,[],1200);
 assert.equal(actors.size,0);
});

test('lost synthesis response queries the same request without a second charge attempt',async t=>{
 const prior=global.sessionStorage,calls=[];
 global.sessionStorage={setItem(){},removeItem(){}};
 t.after(()=>{global.sessionStorage=prior});
 const c=new RemakeConnection({gameChanged(){}});
 c.gameOp={key:'hero'};c.connected=true;
 c.state={ready:true,world:{game:{version:12}},version:40,entry_generation:2,epoch:5};
 c.request=async(path,body)=>{
  calls.push([path,body]);
  if(body)throw Error('lost');
  return {request_id:c.gameOp.id,version:13,result:'随机失败，保留双宠'};
 };
 await c.game('pet_mix',{target:'a',other:'c',confirm:true});
 assert.equal(calls.length,2);
 assert.equal(calls[1][0],'operations/'+calls[0][1].request_id);
 assert.match(c.gameOp.note,/已核对.*保留双宠/);
});

test('private pet ownership, visible slots and recipe direction reject inconsistent snapshots',()=>{
 const {validPets}=require('../../web/remake-connection.js');
 const p={...first,level:1,xp:0,mp:10,max_hp:50,max_mp:20,bonus:0};
 const d={list:[p],previews:[],mix_skill:0,revive_cost:30};
 const w={game:{pets:d},pets:[{...p,cell:[90,90]}]};
 assert.ok(validPets(w));
 assert.ok(!validPets({...w,entities:{other:{pets:w.pets}}}));
 assert.ok(!validPets({...w,pets:[{...w.pets[0],slot:1}]}));
 for(const list of [[p,{...p,id:'another'}],[p,{...p,slot:2}],[{...p,hp:51}],[{...p,place:'pocket'}]]){
  assert.ok(!validPets({...w,game:{pets:{...d,list}}}));
 }
 assert.ok(!validPets({...w,game:{pets:{...d,previews:[{main:p.id,sub:'missing',allowed:true,cost:10,chance:100}]}}}));
});

test('companions and monster labels avoid the hero and stack without obscuring each other',()=>{
 const game=Object.create(RemakeGame.prototype),ys=[];
 const tag={m:{hp:1,max_hp:1},x:150,top:160,name:'黑球球'};
 game.w={};game.tags=[tag,tag];
 game.world={camera:{x:0,y:0},ctx:{measureText:()=>({width:70}),fillRect(){}}};
 game.drawTags([{pos:{x:150,y:200},shift:0}],(ctx,name,x,y)=>ys.push(y));
 assert.ok(ys[0]<105);
 assert.ok(ys[0]-ys[1]>=36);
});
