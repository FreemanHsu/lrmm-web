'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {constrain,position,editing,shortcut,petGroup,origin,idleKey}=require('../../web/src/ui/windows.js');

test('idle Enter and Escape defer to text input, active movement and selection',()=>{
 const body={},canvas={ownerDocument:{body}},motion={moving:false},pets={};
 const world={canvas,state:{world:{motion}},game:{pets},menu:{hidden:true}};
 const escape={target:body,key:'Escape'},enter={target:body,key:'Enter'};
 assert.equal(idleKey(escape,world),'open-system');
 assert.equal(idleKey(enter,world),'chat-compose');
 assert.equal(idleKey({...enter,target:{}},world),undefined);
 for(const e of [enter,escape]){
  assert.equal(idleKey({...e,isComposing:true},world),undefined);
  assert.equal(idleKey({...e,target:{closest:()=>true}},world),undefined);
  assert.equal(idleKey(e,{...world,press:{}}),undefined);
  assert.equal(idleKey(e,{...world,menu:{hidden:false}}),undefined);
 }
 motion.moving=true;
 assert.equal(idleKey(escape,world),undefined);
 motion.moving=false;pets.walk=true;
 assert.equal(idleKey(escape,world),undefined);
});

test('native anchors adapt to the viewport and default bag moves aside for the counter',()=>{
 assert.deepEqual(origin('bag',false,292,486,1024,768),[684,5]);
 assert.deepEqual(origin('bag',false,292,486,1024,768,true),[2,5]);
 assert.deepEqual(origin('role',false,329,334,1024,768),[647,115]);
 assert.deepEqual(origin('pets',false,304,597,1024,768),[672,39]);
 assert.deepEqual(origin('skills',false,261,417,1024,768),[715,115]);
 assert.deepEqual(origin('skills',false,261,609,1024,768,false,659),[715,50]);
 assert.deepEqual(origin('skills',false,261,417,1024,768,false,659),[715,115]);
 for(const [width,height] of [[1280,720],[1366,768],[1440,900],[1920,1080],[1024,576],[320,420]]){
  const w=Math.min(356,width-12),h=Math.min(597,height-60);
  for(const id of ['npc','storage','shop','role','pets','skills','quest','bag']){
   const [x,y]=origin(id,false,w,h,width,height);
   assert.ok(x>=0&&x+w<=width&&y>=0&&y+h<=height-55);
  }
 }
});

test('window clamp keeps all edges inside a resized CSS viewport',()=>{
 for(const [w,h] of [[1280,720],[1366,768],[1440,900],[1920,1080],[1024,576],[320,420]]){
  const width=Math.min(420,w-12),height=Math.min(680,h-20);
  for(const p of [[-200,-100],[2020,2000],[100,180],[.5,.5]]){
   const [x,y]=constrain(p,width,height,w,h);
   assert.ok(x>=6&&x+width<=w-6&&y>=6&&y+height<=h-6);
   assert.deepEqual(constrain([x,y],width,height,w,h),[x,y]);
  }
 }
});
test('discard malformed storage without accepting arbitrary objects',()=>{
 for(const p of [null,NaN,{},[1],[1,2,3],[Infinity,0],['4',1],[1,2.4]])assert.equal(position(p),null);
 assert.deepEqual(position([0,40]),[0,40]);
});
test('composition, focus, held and modified keys never toggle a window',()=>{
 const event={target:{},key:'P'};
 assert.equal(shortcut(event),'pets');
 assert.equal(shortcut({...event,key:'b'}),'bag');
 for(const [key,id] of Object.entries({y:'role',t:'pets',u:'bag',i:'skills',j:'collection',q:'quest',o:'chat',r:'guild',m:'map',n:'radar'})){
  assert.equal(shortcut({...event,key}),id);
  assert.equal(shortcut({...event,key,isComposing:true}),undefined);
 }
 for(const x of [{target:{closest:()=>true}},{isComposing:true},{keyCode:229}]){
  assert.ok(editing({...event,...x}));
  assert.equal(shortcut({...event,...x}),undefined);
 }
 for(const flag of ['repeat','defaultPrevented','ctrlKey','metaKey','altKey','shiftKey']){
  assert.equal(shortcut({...event,[flag]:true}),undefined);
 }
});

test('group keys use physical digits without competing with typing or held keys',()=>{
 const e={target:{},altKey:true,key:'¡',code:'Digit1'};
 assert.deepEqual(petGroup(e),[1,false]);
 assert.deepEqual(petGroup({...e,ctrlKey:true,code:'Digit3'}),[3,true]);
 for(const patch of [{altKey:false},{metaKey:true},{code:'Digit4'},{shiftKey:true},{repeat:true},
                     {defaultPrevented:true},{isComposing:true},{target:{closest:()=>true}}]){
  assert.equal(petGroup({...e,...patch}),undefined);
 }
});

test('accessory preview binds both item ids and displayed stats to the current entry and asset version',()=>{
 const {replacement}=require('../../web/src/ui/windows.js');
 const w={player:{id:'1'},game:{version:4,bag:[{id:'incoming',kind:270,slot:3}],
  economy:{items:{270:{name:'戒指',part:'ring'}},gear:{ring:{id:'old',kind:270,upgrade:3}},
   effective:{str:7,dex:5,aim:5,luck:5},replacements:{incoming:{str:6,dex:5,aim:5,luck:5}}}}};
 const net={connected:true,state:{ready:true,entry_generation:2,epoch:1,world:w}};
 const game={net,w,economy:{selection:'incoming'}};
 const first=replacement(game);
 assert.ok(first.valid);
 assert.match(first.text,/力量　7 → 6/);
 assert.match(first.text,/戒指 \+3/);
 net.state.entry_generation++;
 assert.notEqual(replacement(game).id,first.id);
 net.state.entry_generation--;
 w.game.version++;
 assert.notEqual(replacement(game).id,first.id);
 w.game.version--;
 w.game.economy.gear.ring.id='replaced';
 assert.notEqual(replacement(game).id,first.id);
 delete w.game.economy.replacements;
 assert.equal(replacement(game).valid,false);
 delete w.game.economy.gear.ring;
 assert.equal(replacement(game),undefined);
});
