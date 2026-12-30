'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {advance,checkState,RemakeConnection}=require('../../web/src/core/connection.js');
const {distance,nearest,dropText,hitAt,live,RemakeGame}=require('../../web/src/gameplay/panel.js');
const {Field}=require('../../web/src/gameplay/field.js');
const {Navigation}=require('../../web/src/world/navigation.js');

const hero={id:'5001',slot:1,head:8569,type:0,name:'小雪',level:1,map:'003',cell:[100,90],
 stats:{str:6,dex:5,aim:5,luck:5,hp:100,mp:50},gold:'1000',experience:'9007199254740993'};
const mob={id:'m1',kind:2,name:'黑球球',state:'patrol',cell:[105,85],hp:18,max_hp:25,level:1};
test('selected enemy and current attack use instance identity, including solo orders',()=>{
 const {targetLabel}=require('../../web/src/gameplay/panel.js');
 const other={...mob,id:'m2',hp:7};
 assert.equal(targetLabel(null,null),'附近没有可攻击的目标。');
 assert.equal(targetLabel(mob,null),'选中 黑球球 · 巡逻 · HP 18 / 25');
 assert.equal(targetLabel(mob,other),'预选 黑球球 · 巡逻 · HP 18 / 25\n普攻目标仍是另一只黑球球，点普通攻击切换');
 assert.match(targetLabel(mob,{...other,name:'天使蜜蜂'},'pet1'),/单宠目标仍是天使蜜蜂，选宠后点单宠攻击$/);
 assert.equal(targetLabel(other,{...other}),'普攻目标 黑球球 · 巡逻 · HP 7 / 25');
 assert.equal(targetLabel(other,other,'pet1'),'单宠目标 黑球球 · 巡逻 · HP 7 / 25');
});
const drop={id:'d1',kind:357,name:'恢复之叶',mine:false,cell:[101,90],qty:1,protected:15000,expires:120000};
const game={version:4,points:3,max_hp:100,max_mp:50,bag:[{id:'i1',slot:0,qty:2,kind:357}],grants:{gold:true}};
const world={game,monsters:[mob],drops:[drop],player:hero,map:'003',entities:{},maps:[{map:'003'}],
 motion:{direction:0,input_seq:0,target:hero.cell,moving:false}};
const snapshot={epoch:10,version:20,selection_id:2,last_event_id:20,entry_generation:3,phase:'online',
 ready:true,features:['move','game','logout'],world,characters:[hero]};
function fixture(t){
 const storage=new Map(),prior=global.sessionStorage;
 global.sessionStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)};
 t.after(()=>{global.sessionStorage=prior});
 function connect(request,s=snapshot){
  const c=new RemakeConnection({show(){},lock(){}});
  c.request=request;c.connected=true;c.publish(s);
  t.after(()=>c.stop());
  return c;
 }
 return {connect,storage};
}

test('asset revision cannot regress, integer strings survive, instance IDs cannot collide',()=>{
 assert.equal(checkState(snapshot).world.player.experience,'9007199254740993');
 const next={...snapshot,version:21,last_event_id:21,world:{...world,game:{...game,version:3}}};
 assert.throws(()=>advance(snapshot,{lastEventId:'21',data:JSON.stringify({type:'world',id:21,
  epoch:10,entry_generation:3,version:21,state:next})}),/assets/);
 for(const patch of [{monsters:[mob,mob]},{drops:[{...drop,qty:0}]},{game:{...game,points:-1}},
  {game:{...game,bag:[{...game.bag[0],id:''}]}},{player:{...hero,gold:1000}}]){
  assert.throws(()=>checkState({...snapshot,world:{...world,...patch}}));
 }
});
test('operation locks further clicks and sends exactly the current lease, map and asset version',async t=>{
 const {connect,storage}=fixture(t);
 const calls=[];
 const c=connect((path,body)=>new Promise(resolve=>calls.push({path,body,resolve})));
 const posting=c.game('stat',{target:'str',amount:1});
 await c.game('stat',{target:'dex',amount:1});
 assert.equal(calls.length,1);
 const {body,resolve,path}=calls[0];
 assert.equal(path,'game');
 assert.deepEqual(body,{action:'stat',target:'str',amount:1,request_id:c.gameOp.id,version:20,epoch:10,asset_version:4,entry_generation:3});
 assert.deepEqual(JSON.parse(storage.get(c.gameOp.key)),body);
 resolve({request_id:body.request_id,version:5,result:'已加点'});
 await posting;
 assert.equal(c.gameOp.note,'已加点');assert.equal(storage.size,0);
 assert.equal(c.state.world.game.points,3,'HTTP acknowledgment never speculates about a new snapshot');
});
test('lost POST and tab reload only query the original id, never replay, 404 remains locked',async t=>{
 const {connect,storage}=fixture(t),calls=[];
 const c=connect(async(path,body)=>{
  calls.push(path);
  if(body)throw Error('lost');
  throw {status:404};
 });
 await c.game('pickup',{target:'d1'});
 const id=c.gameOp.id;
 assert.ok(c.gameOp.absent&&id);
 await c.game('pickup',{target:'d1'});
 assert.deepEqual(calls,['game','operations/'+id]);
 c.stop();
 const other={...snapshot,world:{...world,player:{...hero,id:'5002'}}};
 const stranger=connect(async()=>assert.fail('lookup for wrong character'),other);
 assert.equal(stranger.gameOp.id,null);
 const after=connect(async path=>{calls.push(path);return {request_id:id,result:'已拾取',version:5}});
 await Promise.resolve();
 assert.deepEqual(calls,['game','operations/'+id,'operations/'+id]);
 assert.equal(storage.size,0);assert.match(after.gameOp.note,/已核对.*已拾取/);
});
test('stale stream callbacks cannot release a newer lock, mismatched receipts stay unconfirmed',async t=>{
 const {connect,storage}=fixture(t),calls=[];
 const c=connect((path,body)=>new Promise(resolve=>calls.push({path,body,resolve})));
 const old=c.game('grant',{target:'gold'}),id=c.gameOp.id;
 c.stop();c.connected=true;c.publish(snapshot);
 calls[0].resolve({request_id:id,version:5,result:'old'});await old;
 assert.ok(c.gameOp.waiting);
 calls[1].resolve({request_id:'other',version:5,result:'foreign'});
 await Promise.resolve();
 assert.equal(c.gameOp.id,id);assert.equal(storage.size,1);
 assert.doesNotMatch(c.gameOp.note,/foreign|old/);
});
test('rejected attacks explain the range of the first attacker',async t=>{
 const {connect}=fixture(t);
 const c=connect(async()=>{throw {status:409,code:'INVALID_TARGET'}});
 for(const [action,members,who] of [['pet_attack',undefined,'pet'],['group_attack',['p1','p2'],'pet'],
      ['group_attack',['hero','p1'],'hero'],['attack',undefined,'hero'],['hero_attack',undefined,'hero']]){
  await c.game(action,{target:mob.id,members});
  assert.match(c.gameOp.note,who==='hero'?/至 5 格/:/首位宠物的射程/);
  if(who==='pet')assert.doesNotMatch(c.gameOp.note,/5 格/);
 }
});

test('definitive rejection clears only game state, storage failure blocks unsafe writes',async t=>{
 const {connect,storage}=fixture(t),calls=[];
 const c=connect(async path=>{calls.push(path);throw {status:409,code:'FULL'}});
 await c.game('pickup',{target:drop.id});
 assert.match(c.gameOp.note,/背包已满/);
 assert.equal(storage.size,0);assert.equal(c.gameOp.id,null);
 global.sessionStorage.setItem=()=>{throw Error('unavailable')};
 await c.game('grant',{target:'gold'});
 assert.deepEqual(calls,['game']);assert.match(c.gameOp.note,/保存操作号/);
});
test('visible, living targets only, top sprite wins overlap, five-cell clicks use normal controls',()=>{
 const far={...mob,id:'m2',cell:[106,90]},dead={...mob,id:'m3',cell:[101,90],hp:0};
 assert.equal(nearest(hero,[dead,far,mob].filter(live)),mob);
 assert.equal(distance(hero.cell,mob.cell),5);
 const hit={action:'attack',id:mob.id,x:0,y:0,w:44,h:50};
 assert.equal(hitAt([{...hit,id:'other'},hit],{x:3,y:5}),hit);
 assert.equal(hitAt([hit],{x:44,y:5}),undefined);
 const ui=Object.create(RemakeGame.prototype),calls=[];
 ui.w={...world,monsters:[mob,far,dead]};
 ui.monsters={options:ui.w.monsters.map(m=>({value:m.id}))};
 ui.drops={options:[{value:drop.id}]};
 ui.field=new Field(ui);
 ui.world={assets:{nav:new Navigation(120,100,new Uint8Array(120*100))},
  move(){calls.push('approach '+ui.field.pending.id);ui.net.inputSeq++;return true}};
 ui.net={connected:true,state:{...snapshot,world:ui.w},inputSeq:0,game:action=>calls.push(action)};
 ui.adventure={assist:{disarm(){}}};
 ui.paint=()=>{};
 ui.click(hit,true);ui.click({...hit,id:dead.id});ui.click({...hit,id:'stale'});
 assert.deepEqual(calls,[]);
 ui.click(hit);ui.click({...hit,id:far.id});ui.click({action:'pickup',id:drop.id});
 assert.deepEqual(calls,['attack','approach m2','pickup']);
 assert.match(dropText(drop,5000),/保护 10 秒.*115 秒/);
 assert.match(dropText(drop,15000),/公开/);
 assert.match(dropText({...drop,mine:true},1000),/本人/);
});
test('only an explicit retry after 404 may resubmit, exact original body survives reload and new selections',async t=>{
 const {connect,storage}=fixture(t),calls=[];
 const request=async(path,body)=>{
  calls.push({path,body});
  if(path!=='game')throw {status:404};
  if(calls.length===1)throw Error('timeout');
  return {request_id:body.request_id,version:5,result:'确认'};
 };
 const c=connect(request);
 await c.game('stat',{target:'str',amount:1});
 c.stop();
 const after=connect(request,{...snapshot,version:28,world:{...world,game:{...game,version:7}}});
 await after.retryGame();
 assert.equal(calls.length,3);
 assert.equal(after.gameOp.absent,true);
 await after.game('auto');
 assert.equal(calls.length,3);
 await after.retryGame();
 assert.equal(calls.length,4);
 assert.deepEqual(calls[3],calls[0]);
 assert.equal(storage.size,0);
});
test('a new lease only queries an old body, a definitive 404 retires it without writing',async t=>{
 const {connect,storage}=fixture(t),calls=[];
 const request=async path=>{calls.push(path);throw path==='game'?Error('timeout'):{status:404}};
 const c=connect(request);
 await c.game('auto');
 const id=c.gameOp.id;
 c.stop();
 const after=connect(request,{...snapshot,epoch:11});
 await Promise.resolve();
 await after.retryGame();
 assert.equal(after.gameOp.id,null);
 assert.equal(storage.size,0);
 assert.deepEqual(calls,['game','operations/'+id,'operations/'+id]);
});

test('economy projection rejects duplicated instances, ambiguous shelves and numeric balances',()=>{
 const service={npc:'57',cell:[89,110],near:true,quote:'q',expires:10000};
 const line={kind:357,price:'12',slot:0};
 const economy={bank:'0',effective:hero.stats,items:{357:{name:'恢复之叶',limit:999,sell:'0'}},gear:{},vault:[],
  shop:{...service,lines:[line]},storage:{...service,npc:'84'}};
 const read=patch=>checkState({...snapshot,world:{...world,game:{...game,economy:{...economy,...patch}}}});
 assert.ok(read({}));
 for(const patch of [{bank:0},{vault:game.bag},{gear:{weapon:game.bag[0]}},
  {vault:[{...game.bag[0],id:'i2',qty:1000}]},{shop:{...service,lines:[line,line]}},
  {shop:{...service,lines:[{...line,price:5}]}}])assert.throws(()=>read(patch));
});

test('portrait swaps are instance-bound, including same species, late load and slot removal',t=>{
 const {showFace,clearFace}=require('../../web/src/gameplay/panel.js');
 const old=global.document;
 t.after(()=>{if(old)global.document=old;else delete global.document});
 const draws=[],cards=[];
 global.document={createElement:tag=>{
  assert.equal(tag,'canvas');
  return {dataset:{},setAttribute(){},getContext:()=>({drawImage:(...args)=>draws.push(args)}),
   remove(){cards.splice(cards.indexOf(this),1)}};
 }};
 const c={hp:{},card:{insertBefore(n,ref){assert.equal(ref,c.hp);cards.push(n)},removeAttribute(k){delete this[k]}}};
 const image=new EventTarget(),frame={sx:2,sy:5,w:24,h:48};
 showFace(c,'a',85,image,frame,'宠1');
 const first=c.face;
 showFace(c,'b',85,image,frame,'宠2');
 assert.equal(cards.length,1);
 assert.equal(cards[0].dataset.actor,'b');
 assert.equal(c.card.title,'宠2');
 image.naturalWidth=60;
 first.draw();
 assert.equal(draws.length,0);
 image.dispatchEvent(new Event('load'));
 assert.deepEqual(draws[0].slice(1),[2,5,24,48,8,0,16,32]);
 showFace(c,'b',85,image,frame,'宠2 · 新经验');
 assert.equal(c.card.title,'宠2 · 新经验');
 assert.equal(draws.length,1);
 clearFace(c);
 assert.equal(cards.length,0);
 assert.equal(c.card.title,undefined);
 showFace(c,'a','hero',Object.assign(new EventTarget(),{naturalWidth:41,naturalHeight:95}),null,'主人');
 assert.deepEqual(draws[1].slice(1),[0,0,41,41,0,0,32,32]);
});
