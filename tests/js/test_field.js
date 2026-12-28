'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {Field,clearRay,approach,nearestDrop}=require('../../web/src/gameplay/field.js');
const {fieldKey}=require('../../web/src/ui/shortcuts.js');
const {RemakeGame,dropFrame,hitAt}=require('../../web/src/gameplay/panel.js');
const {Navigation}=require('../../web/src/world/navigation.js');
const {spriteHit}=require('../../web/src/world/npcs.js');

function fixture(){
 const moves=[],orders=[],errors=[];
 const m={id:'m1',kind:9,hp:8,state:'patrol',cell:[24,12]};
 const d={id:'d1',kind:100009,locked:false,expires:300,cell:[18,12]};
 const p={id:'p1',hp:5,slot:0,cell:[13,12]};
 const w={game:{},map:'003',player:{id:'a',cell:[12,12],stats:{hp:1}},clock:{server_tick:100},
  motion:{moving:false,input_seq:0},monsters:[m],drops:[d],pets:[p]};
 const net={state:{ready:true,epoch:2,entry_generation:4,world:w},generation:1,
  connected:true,inputSeq:0,game:(...order)=>orders.push(order)};
 const nav=new Navigation(48,48,new Uint8Array(48*48));
 const game=Object.create(RemakeGame.prototype);
 Object.assign(game,{w,net,world:{assets:{nav},error:s=>errors.push(s),move:(a,f,keep)=>{
  net.inputSeq++;
  return new Promise(resolve=>moves.push({a,f,keep,resolve}));
 }},pets:{cancel(){},list:{onchange(){}},name:()=>''},paint(){},adventure:{assist:{disarm(){}}},
 monsters:{value:m.id,options:[{value:m.id}]},drops:{value:d.id,options:[{value:d.id}]}});
 const field=game.field=new Field(game);
 return {field,nav,w,net,m,d,p,moves,orders,errors};
}
test('scene approach needs an accepted move and the exact authoritative input before issuing one attack',async()=>{
 for(const first of ['ack','snapshot','rejected']){
  const {field,w,m,moves,orders}=fixture();
  field.begin(m,false);
  assert.equal(moves.length,1);
  assert.equal(moves[0].a,'move');assert.equal(moves[0].keep,true);
  assert.deepEqual(moves[0].f,{x:20,y:12});
  w.player.cell=[20,12];
  if(first==='ack'){moves[0].resolve(true);await Promise.resolve()}
  else w.motion.input_seq=1;
  field.step();assert.equal(orders.length,0);
  w.motion.input_seq=1;
  moves[0].resolve(first!=='rejected');await Promise.resolve();
  field.step();field.step();
  assert.deepEqual(orders,first==='rejected'?[]:[['attack',{target:m.id}]]);
  assert.equal(field.pending,null);
 }
});
test('never retarget on loss of identity, movement override, transition, disconnection or lock',async t=>{
 global.document={hidden:false};t.after(()=>delete global.document);
 for(const change of [
  x=>x.field.cancel(),x=>x.net.generation++,x=>x.net.state.epoch++,x=>x.net.state.entry_generation++,
  x=>x.net.connected=false,x=>x.net.busy=true,x=>x.net.gameOp={id:'unconfirmed'},x=>x.net.inputSeq++,
  x=>x.w.map='006',x=>x.w.motion.input_seq++,x=>x.w.player.id='b',x=>x.w.player.stats.hp=0,
  x=>x.p.id='replacement',x=>x.p.slot=1,x=>x.p.hp=0,x=>x.m.hp=0,x=>x.m.state='dead',
  x=>x.m.id='next',x=>x.m.kind=8,x=>x.field.mode='hero',()=>global.document.hidden=true
 ]){
  const x=fixture();
  x.field.begin(x.m,false);
  x.w.motion.input_seq=1;x.w.player.cell=[20,12];
  change(x);x.moves[0].resolve(true);await Promise.resolve();x.field.step();
  assert.equal(x.field.pending,null,String(change));
  assert.deepEqual(x.orders,[],String(change));
 }
});
test('hero, single pet and team walk and attack from the selected body only',async()=>{
 for(const [slot,action,attack] of [[0,'hero_move','hero_attack'],[1,'pet_move','pet_attack'],[-1,'move','attack']]){
  const {field,w,m,p,moves,orders,errors}=fixture();
  field.select(slot);field.begin(m,false);
  assert.equal(moves[0].a,action);
  assert.equal(moves[0].f.target,slot===1?p.id:undefined);
  moves[0].resolve(true);await Promise.resolve();
  w.motion.input_seq=1;
  const body=slot===1?p:w.player;
  assert.equal(moves[0].f.x,20);
  body.cell=[19,12];
  if(slot===1)p.moving=true;else w.motion.moving=true;
  field.step();
  assert.equal(orders.length,0);assert.equal(moves.length,1);
  body.cell=[20,12];
  if(slot===1)assert.deepEqual(w.player.cell,[12,12]);
  field.step();
  assert.deepEqual(orders,[[attack,slot===1?{target:p.id,other:m.id}:{target:m.id}]]);
  field.select(3);field.begin(m,false);
  assert.match(errors.at(-1),/重新选择/);assert.equal(orders.length,1);
 }
});
test('a fresh click at exactly five tiles attacks immediately without a move',()=>{
 for(const [slot,action] of [[-1,'attack'],[0,'hero_attack'],[1,'pet_attack']]){
  const {field,p,m,moves,orders}=fixture();
  field.select(slot);
  m.cell=[slot===1?18:17,12];field.begin(m,false);field.step();
  assert.deepEqual(moves,[]);
  assert.deepEqual(orders,[[action,slot===1?{target:p.id,other:m.id}:{target:m.id}]]);
 }
});
test('a pet can still attack at five if a detour exhausts its twelve step leash',async()=>{
 const {field,nav,w,m,p,moves,orders}=fixture();
 m.cell=[28,12];p.cell=[12,12];
 nav.flags[nav.id({x:13,y:12})]=7;
 assert.equal(approach(nav,w.player.cell,m.cell,p,4),undefined);
 field.select(1);field.begin(m,false);
 assert.deepEqual(moves[0].f,{x:23,y:12,target:p.id});
 moves[0].resolve(true);await Promise.resolve();
 w.motion.input_seq=1;p.cell=[23,12];p.moving=false;
 field.step();field.step();
 assert.equal(moves.length,1);
 assert.deepEqual(orders,[['pet_attack',{target:p.id,other:m.id}]]);
});
test('a patrol step at arrival permits another move but never a second attack',async()=>{
 const {field,w,m,moves,orders}=fixture();
 field.begin(m,false);moves[0].resolve(true);await Promise.resolve();
 w.motion.input_seq=1;w.player.cell=[20,12];m.cell=[25,12];
 field.step();
 assert.equal(orders.length,0);
 assert.deepEqual(moves[1].f,{x:21,y:12});
 moves[1].resolve(true);await Promise.resolve();
 w.motion.input_seq=2;w.player.cell=[21,12];field.step();
 m.cell=[26,12];field.step();field.step();
 assert.equal(moves.length,2);
 assert.deepEqual(orders,[['attack',{target:m.id}]]);
});
test('patrol replan waits for the end of the current move and never fires after stop',async()=>{
 const {field,w,net,m,moves,orders}=fixture();
 field.begin(m,false);moves[0].resolve(true);await Promise.resolve();
 w.motion.input_seq=1;w.motion.moving=true;w.player.cell=[18,12];m.cell=[25,13];
 field.step();assert.equal(moves.length,1);
 w.motion.moving=false;field.step();assert.equal(moves.length,2);
 field.stop();assert.equal(moves[2].a,'stop');assert.equal(net.inputSeq,3);
 moves[1].resolve(true);await Promise.resolve();
 assert.equal(field.pending,null);assert.deepEqual(orders,[]);
});
test('walls, diagonal shoulders, exit tiles and the pet leash restrict approach',()=>{
 const {field,nav,p,m,w,moves,orders}=fixture();
 assert.equal(clearRay(nav,[10,10],[15,15],5),true);
 assert.equal(clearRay(nav,[10,10],[16,15],5),false);
 nav.flags[nav.id({x:11,y:10})]=7;
 assert.equal(clearRay(nav,[10,10],[11,11],1),false);
 assert.equal(approach(nav,[12,12],[30,12],p,5),undefined);
 w.exits=[{exit:[14,12],to:'057'}];m.cell=[16,12];
 field.begin(m,false);
 assert.equal(orders.length,0);assert.equal(moves.length,1);
 assert.notDeepEqual(moves[0].f,{x:14,y:12});
});
test('Z picks one nearby unlocked item, waits for distance one, and never retries a lost drop',async()=>{
 for(const lost of [false,true]){
  const {field,w,d,moves,orders}=fixture();
  w.drops.unshift({...d,id:'expired',cell:[12,12],expires:90},{...d,id:'locked',cell:[13,12],locked:true});
  assert.equal(nearestDrop(w),d);
  field.pick();assert.deepEqual(moves[0].f,{x:17,y:12});
  moves[0].resolve(true);await Promise.resolve();
  w.motion.input_seq=1;w.motion.moving=true;w.player.cell=[16,12];field.step();
  assert.equal(orders.length,0);
  w.player.cell=[17,12];w.motion.moving=false;
  if(lost)w.drops.pop();
  field.step();field.step();
  assert.deepEqual(orders,lost?[]:[['pickup',{target:d.id}]]);
 }
});
test('member keys preserve custom numeric slots, modifiers, held keys, text and IME input',()=>{
 const e={target:{},key:'3',code:'Digit3'};
 for(const [n,slot] of [[1,0],[2,1],[3,2],[4,3],[5,4],[6,5],[7,6],[8,-1],[9,undefined]]){
  const key={...e,code:'Digit'+n,key:String(n)};
  assert.equal(fieldKey(key,true),slot);
  assert.equal(fieldKey(key,false),undefined);
 }
 assert.equal(fieldKey({...e,code:'Backquote',key:'`'},false),-1);
 assert.equal(fieldKey({...e,key:'z',code:'KeyZ'},false),'pick');
 for(const patch of [{repeat:true},{defaultPrevented:true},{keyCode:229},{isComposing:true},{shiftKey:true},
    {ctrlKey:true},{altKey:true},{metaKey:true},{target:{closest:()=>true}}])
  assert.equal(fieldKey({...e,...patch},true),undefined);
});
test('grey ground cores start at it001 frame 8, independent of the ordinary 32px item sheet',()=>{
 const f={sx:0,sy:40,dx:4,dy:4,w:32,h:31};
 const cores={atlas:'gameplay/cores.png',frames:Array(8).fill({}).concat(f),races:{9:0}};
 assert.deepEqual(dropFrame(100009,cores),{...f,atlas:cores.atlas,dx:-16,dy:-16});
 assert.equal(dropFrame(100006,cores),undefined);
 assert.equal(dropFrame(434,cores,'-32px -100%'),undefined);
 assert.deepEqual(dropFrame(357,cores,'-64px 0px'),{atlas:'ui/items.png',sx:64,sy:0,w:32,h:32,dx:-16,dy:-16});
});
test('dense sprite picks skip alpha holes and opaque scenery at front depth',()=>{
 const f={w:2,h:1},cache=new WeakMap([[f,new Uint8Array([0,0,0,0,255,0,0,255])]]);
 const frame={covered:(p,y)=>y<1};
 const hit={action:'attack',x:0,y:0,w:2,h:1};
 const back={...hit,id:'back'},front={...hit,id:'front',contains:spriteHit(cache,null,f,0,0,2,frame)};
 assert.equal(hitAt([back,front],{x:0,y:0}),back);
 assert.equal(hitAt([back,front],{x:1,y:0}),front);
 front.contains=spriteHit(cache,null,f,0,0,0,frame);
 assert.equal(hitAt([front],{x:1,y:0}),undefined);
});
test('sprite rectangles cover large creatures at the edge without permanent passive labels',t=>{
 const game=Object.create(RemakeGame.prototype),calls=[];
 const f={sx:0,sy:0,w:304,h:220,dx:-152,dy:-220},clip={duration:500,steps:[{texture:0,ms:500}]};
 const pack={source:'mh001',atlas:'gameplay/1.png',textures:[f],clips:{'0:0':clip,'1:0':clip}};
 global.GAMEPLAY_ASSETS={1:pack,2:{...pack,atlas:'gameplay/2.png'}};
 global.WorldNPC={spriteHit};
 global.Image=class {naturalWidth=304};
 t.after(()=>{delete global.GAMEPLAY_ASSETS;delete global.WorldNPC;delete global.Image});
 const ctx={canvas:{width:640,height:480},drawImage:(...a)=>calls.push(a)};
 Object.assign(game,{world:{camera:{x:0,y:0},ctx},w:{game:{}},images:new Map(),hits:[],tags:[],field:{}});
 assert.equal(game.sprite(1),game.sprite(2));
 const pos={x:780,y:620},row={id:'m',kind:1,hp:4,max_hp:8,level:3,name:'野怪',state:'patrol'};
 const actor={row,from:pos,to:pos,direction:0,at:0},frame={queue:[]};
 game.queueActors([actor],frame,500,false);
 assert.equal(frame.queue.length,1);frame.queue[0].draw();
 assert.equal(calls.length,1);
 assert.equal(game.hits[0].x,628);assert.equal(game.hits[0].y,400);
 assert.equal(game.hits[0].health,.5);
 assert.deepEqual(game.tags,[]);
 frame.queue=[];
 pos.x+=12;
 game.queueActors([actor],frame,600,false);
 assert.equal(frame.queue.length,0);
});
test('hover health belongs to the topmost instance and is removed after leaving the canvas',()=>{
 const {Layer}=require('../../web/src/world/npcs.js'),layer=new Layer({},'003');
 const target={action:'attack',id:'m',title:'Lv.1 野怪',health:.75};
 const names=[],field={},game={field,hit:()=>target,npcs:{identify:(...args)=>names.push(args)}};
 const view={game,canvas:{dataset:{},style:{}},pointer:{x:14,y:7}};
 layer.overlay(view);
 assert.equal(field.hover,'m');assert.equal(view.canvas.dataset.aim,'attack');
 view.pointer=null;layer.overlay(view);
 assert.equal(field.hover,undefined);assert.equal(view.canvas.dataset.aim,undefined);
 assert.deepEqual(names,[[target.title,.75],['',undefined]]);
});

test('keys 5–7 issue one movement and one attack with stable IDs in slot order',async()=>{
 for(const [slot,action,ids] of [[4,'group_move',['hero','p1']],[5,'group_move',['hero','p1','p2']],
    [6,'pet_group_move',['p1','p2','p3']]]){
  const {field,w,p,m,moves,orders}=fixture();
  w.pets.unshift({...p,id:'p3',slot:2},{...p,id:'p2',slot:1});
  field.select(slot);
  assert.deepEqual([moves,orders],[[],[]]);
  field.begin(m,false);
  assert.equal(moves.length,1);
  assert.equal(moves[0].a,action);
  assert.deepEqual(moves[0].f.members,ids);
  moves[0].resolve(true);await Promise.resolve();
  w.motion.input_seq=1;
  (slot===6?p:w.player).cell=[20,12];
  field.step();field.step();
  assert.deepEqual(orders,[['group_attack',{target:m.id,members:ids}]]);
 }
});
test('a pet-only box binds the selected subset and cannot recruit a dead or replaced pet',()=>{
 const {field,w,p,m,orders}=fixture();
 w.pets.push({...p,id:'p2',slot:1},{...p,id:'p3',slot:2});
 field.combine(['p3','p1']);
 field.attack();
 assert.deepEqual(orders,[['group_attack',{target:m.id,members:['p1','p3']}]]);
 w.pets[2].id='replacement';
 field.attack();assert.equal(orders.length,1);
 field.combine(['p1','replacement']);w.pets[2].hp=0;
 field.attack();assert.equal(orders.length,1);
 field.select(0);field.attack();
 assert.deepEqual(orders[1],['hero_attack',{target:m.id}]);
});
test('a different combination with the same leader cancels a pending approach',async()=>{
 const {field,w,p,m,moves,orders}=fixture();
 w.pets.push({...p,id:'p2',slot:1});
 field.select(5);field.begin(m,false);
 field.select(4);w.motion.input_seq=1;w.player.cell=[20,12];
 moves[0].resolve(true);await Promise.resolve();field.step();
 assert.deepEqual(orders,[]);
});

test('scene orders use the lead instance range for mixed and independent pet attacks',()=>{
 for(const [reach,group,hero] of [[2,false,false],[8,false,false],[2,true,false],[8,true,false],[8,true,true]]){
  const {field,w,p,m,moves,orders}=fixture();
  const q={...p,id:'p2',slot:1};
  w.pets.push(q);
  w.game.pets={list:[{id:q.id,place:'team',attributes:{reach:10-reach}},
                     {id:p.id,place:'team',attributes:{reach}}]};
  if(group)field.combine([q.id,p.id],hero);
  else field.select(1);
  m.cell=[21,12];field.begin(m,false);
  if(hero||reach===2){
   assert.equal(orders.length,0);
   assert.equal(moves.length,1);
   assert.equal(moves[0].f.x,hero?17:20);
  }else{
   assert.equal(moves.length,0);
   assert.deepEqual(orders,group?[['group_attack',{target:m.id,members:[p.id,q.id]}]]:
    [['pet_attack',{target:p.id,other:m.id}]]);
  }
 }
});
