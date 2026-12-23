'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs');
const {appearance}=require('../../web/src/world/view.js');
const {current,command,bookRows,parts,detail,Workshop}=require('../../web/src/gameplay/collection.js');
const now=()=>Date.now()+35000;
function trial(){
 const p={kind:230,fee:72,next:8,chance:40,code:''};
 const q={version:22,npc:'57',near:true,quote:'q',expires:now(),enhance:{hat:p},craft:{'230':{...p,next:0,fee:51}}};
 const sent=[];
 const game={clockOffset:0,net:{connected:true,game:(...args)=>sent.push(args)},w:{game:{economy:{shop:{near:true,npc:'57'}},version:22}}};
 const w=Object.assign(Object.create(Workshop.prototype),{game,q,choice:{value:'hat'},panel:{open:true},mode:{value:'enhance'},show(){}});
 return {game,w,q,p,sent};
}
test('workshop confirms the reviewed price, action and exact step only once',()=>{
 const {w,q,sent}=trial();
 w.pay();assert.equal(sent.length,0);
 w.review();w.pay();w.pay();
 assert.deepEqual(sent,[['enhance',{target:'hat',price:'72',amount:8,confirm:true,npc:'57',quote:'q'}]]);
 assert.equal(command(q,'craft','230').amount,0);
 assert.equal(command(q,'sell','230'),undefined);
});
test('invalidated review cannot spend after a movement, reconnect, new quote, or bag change',()=>{
 for(const invalidate of [
  ({game})=>game.w.game.version++,({game})=>game.w.game.economy.shop.near=false,
  ({game})=>game.net.connected=false,({q})=>q.expires=Date.now()-1,
  ({game})=>game.net.gameOp={id:'busy'},({q})=>q.quote='other',({p})=>p.fee++,
  ({p})=>p.next++,({p})=>p.code='FULL',({w})=>w.panel.open=false,
  ({w})=>w.choice.value='elsewhere',({game})=>game.w.game.economy.shop.npc='50']){
  const x=trial();assert.ok(current(x.q,x.game));x.w.review();invalidate(x);x.w.pay();
  assert.equal(x.sent.length,0);
 }
});
test('collection searches only discovered rows and preserves order of parents',()=>{
 const d={names:{2:'甲',85:'乙',53:'丙'},dex:{pets:[{kind:2,role:'防卫',level:1,affinity:'火',core_pity:15,core_rate:80}],
  recipes:[{main:2,sub:85,kind:53,main_level:3,sub_level:2,cost:100}]}};
 assert.equal(bookRows(d,'pets','丙').length,0);
 assert.match(bookRows(d,'pets','防卫')[0][1],/第 15 次保底/);
 assert.equal(bookRows(d,'recipes','85+2').length,0);
 assert.match(bookRows(d,'recipes','丙')[0][1],/主 甲 Lv.3.*副 乙 Lv.2.*100 GP/);
});
test('every crafted weapon and armor uses its verified profession image, preserving the true kind',()=>{
 const data=JSON.parse(fs.readFileSync(__dirname+'/../../server/content/equipment.json'));
 assert.equal(data.gear.length,310);
 for(const x of data.gear){
  assert.ok(parts[x.part]);
  if(!x.appearance)continue;
  const actor={type:Math.max(0,x.template),head:8569,[x.part]:x.id};
  const mapped=appearance(actor).inventory.equipment;
  assert.equal(mapped[x.part==='armor'?3:1].item,x.appearance);
  assert.equal(actor[x.part],x.id);
 }
 assert.equal(detail({upgrade:8,misses:3}),' +8 · 连败 3');
});