'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {offer,show,homes}=require('../../web/src/gameplay/itinerary.js');
const {catalog}=require('../../server/content/v010.json');
const town=Object.fromEntries(catalog.town.map(n=>[n.target,n]));
const pass={id:'pass',bound:true,kind:8178,qty:1,expires_at:51,slot:2};
function world(n){
 return {player:{id:'14',level:1},map:n.map,
  game:{version:1,home:catalog.homes['057'],economy:{vault:[]},bag:[pass]}};
}
test('home menu names all six published cells and refuses redundant writes',()=>{
 assert.equal(Object.keys(homes).length,6);
 for(const [map,p] of Object.entries(catalog.homes)){
  const [label,...cell]=homes[map];
  assert.ok(label);assert.deepEqual(cell,p.cell);
 }
 let count=0;
 for(const n of catalog.town.filter(n=>n.branches.includes('home'))){
  count++;
  const w=world(n);
  w.game.home=catalog.homes[n.map];
  assert.ok(!offer(w,n,'home',1).order);
  w.game.home=catalog.homes[n.map==='057'?'060':'057'];
  const form=offer(w,n,'home',1);
  assert.equal(form.action,'set_home');
  assert.ok(form.text.includes(n.map)&&form.text.includes(w.game.home.map));
  assert.deepEqual(form.order,{target:n.map,npc:n.target,confirm:true});
  assert.equal(offer(w,n,'to:060',1),null);
 }
 assert.equal(count,7);
});
test('each original service confirms only a published destination without supplying its coordinates',()=>{
 let seen=0,tickets=0;
 for(const n of catalog.town)for(const d of n.choices||[]){
  const w=world(n),branch='to:'+d.map;
  const form=offer(w,n,branch,50);
  assert.equal(form.action,'journey');seen++;
  assert.ok(form.text.includes(d.map)&&form.text.includes(d.cell.join(',')));
  assert.deepEqual(form.order,{npc:n.target,target:d.map,confirm:true,key:n.item?'pass':'',price:'0'});
  if(n.item){
   tickets++;
   assert.match(offer(w,n,branch,51).text,/过期/);
   w.game.bag=[];w.game.economy.vault=[pass];
   assert.match(offer(w,n,branch,50).text,/仓库/);
   w.game.bag=[{...pass,bound:false}];
   assert.equal(offer(w,n,branch,50).order,undefined);
  }
  if(n.id===283){
   for(const lvl of [0,201]){w.player.level=lvl;assert.ok(!offer(w,n,branch,50).order)}
   w.player.level=200;assert.ok(offer(w,n,branch,50).order);
  }
  w.map='000';
  assert.equal(offer(w,n,branch,50),null);
 }
 assert.deepEqual([seen,tickets],[70,57]);
});
test('a late, expired, replaced or cancelled offer cannot be used to depart',async t=>{
 const initial=globalThis.NPC_ASSETS;
 t.after(()=>{if(initial===undefined)delete globalThis.NPC_ASSETS;else globalThis.NPC_ASSETS=initial});
 globalThis.NPC_ASSETS={town};
 const key='guide:1149',n=town[key],branch='to:096';
 for(const why of ['cancel','replace','expired','late','far','busy','valid']){
  const buttons=[],orders=[],person={name:n.name},w=world(n);
  w.game.bag=[{...pass,expires_at:Date.now()+60000}];
  const net={contact:{near:why!=='far'},game:async(...x)=>orders.push(x)};
  const dialog={person,game:{w,net,clockOffset:0},owner:'npc',revision:11,
   option(label,onclick){const b={label,onclick};buttons.push(b);return b},
   options:{replaceChildren(){}},text:{},authorized:()=>true,tell(){},end(){this.owner=null}};
  show(dialog,person,key,branch);
  assert.deepEqual(orders,[]);
  const submit=buttons.find(b=>b.id==='journey-submit');
  if(why==='far'){
   assert.ok(!submit);assert.ok(buttons.find(b=>b.label==='走近交谈'));continue;
  }
  if(why==='cancel')buttons.find(b=>b.id==='town-cancel').onclick();
  if(why==='replace')w.game.bag[0].id='other';
  if(why==='expired')dialog.game.clockOffset=60000;
  if(why==='late')dialog.revision++;
  if(why==='busy')net.gameOp={id:'waiting'};
  await Promise.all([submit.onclick(),submit.onclick()]);
  await submit.onclick(); // same stale scene after the HTTP acknowledgement
  assert.equal(orders.length,why==='valid'?1:0,why);
 }
});
test('a set-home receipt cannot reactivate the same question before the stream updates',async t=>{
 const initial=globalThis.NPC_ASSETS;
 t.after(()=>{if(initial===undefined)delete globalThis.NPC_ASSETS;else globalThis.NPC_ASSETS=initial});
 globalThis.NPC_ASSETS={town};
 const person={},buttons=[],orders=[],key='home:4';
 const net={contact:{near:true},game:async(...v)=>orders.push(v)};
 const dialog={owner:'npc',revision:3,person,game:{w:world(town[key]),clockOffset:0,net},
  text:{},options:{replaceChildren(){}},option(label,onclick){const b={label,onclick};buttons.push(b);return b},
  authorized:()=>true};
 show(dialog,person,key,'home');
 const button=buttons.find(b=>b.id==='set-home-submit');
 await button.onclick();
 assert.equal(button.disabled,true);
 await button.onclick();
 assert.deepEqual(orders,[['set_home',{npc:key,target:'059',confirm:true}]]);
 assert.ok(buttons.some(b=>b.id==='town-cancel'));
});
